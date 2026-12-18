"""
Erzeugt die Soundeffekte: assets/sounds/*.wav (gespielt von sound_effects.py).

Alle Töne sind hier ausgerechnet wie mit einem Synthesizer (Rauschen, Sinus- und Sägezahn-Töne,
Filter, Hall) - kein fremdes Material. Alles klingt elektrisch (THE CORRUPTOR ist eine Maschine voller
lila Energie): Teslaspulen-Brummen, Lichtbögen, Kurzschluss-Stottern, FM-Töne, Ringmodulation. Der Zufall ist fest (SEED): jedes Mal kommen genau dieselben
Töne heraus.

Bisher: die Cutscene von THE CORRUPTOR (entities/corruptor.py) - die Längen passen genau zu seinen
Zeiten (ARRIVE_TIME, GRAB_TIME, TRANSFORM_TIME, DEATH_BREAK ...):
  slimer_arrive  Lord Slimer fliegt heran: Düsen kommen näher, bremsen, setzen auf
  cube_grab      THE CUBE wird in ihn hineingesaugt - immer höher, dann ein Plopp
  slimer_laugh   Lord Slimer lacht (HA HA HA HA)
  transform      die Verwandlung: Grollen, ein Dröhnen steigt, alle 0,35 s ein Sog (die Ringe),
                 immer mehr Knistern
  zap            ein Blitz schlägt in den Boden
  emerge_boom    der lila Knall: THE CORRUPTOR ist da
  roar           er brüllt (PHASE 2 / FINAL PHASE)
  biome_shift    er reißt die Welt in ein anderes Biom
  final_hit      der letzte Treffer (Zeitlupe)
  death_rumble   besiegt: die Maschine heult auf, immer mehr Explosionen
  blast          die gewaltige Explosion
  aftershock     ein Nachbeben
  cube_bounce    THE CUBE springt auf den Boden
  cube_collect   THE CUBE aufgesammelt: Glitzern, die Welt wird wieder gesund

Braucht numpy (nur am PC zum Erzeugen - das Spiel lädt nur die fertigen Dateien).
Starten:   .venv\\Scripts\\python make_sounds.py
"""
import os
import wave
import numpy as np

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(ROOT, "assets", "sounds")
RATE = 22050  # Abtastrate (reicht für Spiel-Effekte, halb so groß wie CD)
SEED = 7

rng = np.random.default_rng(SEED)


# ---------------------------------------------------------------- Bausteine

def samples(seconds):
    return int(round(seconds * RATE))


def times(seconds):
    return np.arange(samples(seconds)) / RATE


def noise(seconds):
    return rng.uniform(-1.0, 1.0, samples(seconds))


def line(points, seconds):
    """Verlauf durch Punkte [(Zeit, Wert), ...] (dazwischen gerade)"""
    xs, ys = zip(*points)
    return np.interp(times(seconds), xs, ys)


def glide(start, end, seconds, total=None, power=1.0):
    """Tonhöhe von start nach end (gleichmäßig in Oktaven), danach bleibt sie bei end"""
    total = seconds if total is None else total
    x = np.clip(times(total) / seconds, 0.0, 1.0) ** power
    return start * (end / start) ** x


def decay(seconds, tau, start=0.0):
    """Abklingen ab start (vorher still)"""
    t = times(seconds) - start
    return np.where(t >= 0, np.exp(-np.maximum(t, 0) / tau), 0.0)


def phase(freq):
    return 2 * np.pi * np.cumsum(freq) / RATE


def sine(freq):
    return np.sin(phase(freq))


def saw(freq, harmonics=None):
    """Sägezahn ohne Knirschen (nur Obertöne unter der halben Abtastrate)"""
    ph = phase(freq)
    count = max(1, int(RATE / 2 / max(float(np.max(freq)), 1.0)))
    if harmonics is not None:
        count = min(count, harmonics)
    out = np.zeros_like(ph)
    for k in range(1, count + 1):
        out += np.sin(k * ph) / k
    return out * (2 / np.pi)


def svf(x, cutoff, q=0.707, mode="low"):
    """Filter (Zustandsvariablen-Filter, auch mit wanderndem cutoff stabil):
    low = Tiefpass, band = Bandpass (Mitte bleibt gleich laut), high = Hochpass"""
    n = len(x)
    cutoff = np.broadcast_to(np.asarray(cutoff, dtype=float), (n,))
    g = np.tan(np.pi * np.clip(cutoff, 10.0, RATE * 0.45) / RATE)
    k = 1.0 / q
    a1 = 1.0 / (1.0 + g * (g + k))
    a2 = g * a1
    a3 = g * a2
    band = np.empty(n)
    low = np.empty(n)
    ic1 = ic2 = 0.0
    xs, a1s, a2s, a3s = x.tolist(), a1.tolist(), a2.tolist(), a3.tolist()
    for i in range(n):
        v3 = xs[i] - ic2
        v1 = a1s[i] * ic1 + a2s[i] * v3
        v2 = ic2 + a2s[i] * ic1 + a3s[i] * v3
        ic1 = 2 * v1 - ic1
        ic2 = 2 * v2 - ic2
        band[i] = v1
        low[i] = v2
    if mode == "low":
        return low
    if mode == "band":
        return band * k
    return x - k * band - low


def drive(x, amount):
    """Sanft übersteuern (macht Knalle und Brüllen dreckiger und lauter)"""
    return np.tanh(amount * x) / np.tanh(amount)


def reverb(x, wet=0.3, size=1.0, feedback=0.8, tail=1.0):
    """Hall (vier Kammfilter, zwei Allpässe) - hängt tail Sekunden an"""
    x = np.concatenate([x, np.zeros(samples(tail))])
    n = len(x)
    out = np.zeros(n)
    for delay in (557, 593, 641, 677):
        d = int(delay * size)
        y = np.zeros(n)
        for s in range(0, n, d):
            e = min(s + d, n)
            if s >= d:
                prev = y[s - d:e - d]
                before = y[s - d - 1:e - d - 1] if s - d >= 1 else np.concatenate(([0.0], y[0:e - d - 1]))
                y[s:e] = x[s:e] + feedback * 0.5 * (prev + before)  # gedämpft: Höhen klingen schneller ab
            else:
                y[s:e] = x[s:e]
        out += y
    out /= 4
    for delay, g in ((112, 0.5), (278, 0.5)):  # Allpass: macht den Hall dichter
        d = int(delay * size)
        y = np.zeros(n)
        for s in range(0, n, d):
            e = min(s + d, n)
            u_before = out[s - d:e - d] if s >= d else np.zeros(e - s)
            y_before = y[s - d:e - d] if s >= d else np.zeros(e - s)
            y[s:e] = -g * out[s:e] + u_before + g * y_before
        out = y
    return (1 - wet) * x + wet * out


def place(target, sound, at, gain=1.0):
    """sound bei Sekunde at in target hineinmischen"""
    start = samples(at)
    if start >= len(target):
        return
    end = min(len(target), start + len(sound))
    target[start:end] += gain * sound[:end - start]


def pad(x, seconds):
    """auf genau seconds Länge bringen (anhängen oder abschneiden)"""
    n = samples(seconds)
    return np.concatenate([x, np.zeros(max(0, n - len(x)))])[:n]


def bell(freq, seconds, ratios=(1.0, 2.76, 5.40, 8.93), gains=(1.0, 0.45, 0.25, 0.12),
         taus=(0.5, 0.25, 0.12, 0.06)):
    """Glocke / Kristall: Teiltöne, die verschieden schnell abklingen"""
    out = np.zeros(samples(seconds))
    for ratio, gain, tau in zip(ratios, gains, taus):
        if freq * ratio < RATE * 0.45:
            out += gain * np.sin(2 * np.pi * freq * ratio * times(seconds)) * decay(seconds, tau * 1.0)
    return out


def thump(seconds, start=95.0, end=42.0, sweep=0.12, tau=0.12):
    """dumpfer Schlag: tiefer Sinus, der nach unten rutscht"""
    return sine(glide(start, end, sweep, total=seconds)) * decay(seconds, tau)


def crack(seconds, tau=0.012, cutoff=900.0):
    """Knack am Anfang eines Knalls"""
    return svf(noise(seconds), cutoff, mode="high") * decay(seconds, tau)


def clicks(seconds, rate, cutoff=2500.0, length=(0.006, 0.02), loud=None):
    """Knistern: viele kurze Knackser (rate = wie viele pro Sekunde, darf eine Liste sein)"""
    out = np.zeros(samples(seconds))
    rate_at = (lambda t: rate(t)) if callable(rate) else (lambda t: rate)
    t = 0.0
    while t < seconds:
        t += rng.exponential(1.0 / max(rate_at(t), 0.1))
        if t >= seconds:
            break
        size = rng.uniform(*length)
        click = noise(size) * decay(size, size / 4)
        gain = rng.uniform(0.3, 1.0) * (loud(t) if loud else 1.0)
        place(out, click, t, gain)
    return svf(out, cutoff, mode="high")


def fade(x, fade_in=0.002, fade_out=0.02):
    x = x.copy()
    a, b = samples(fade_in), samples(fade_out)
    if a:
        x[:a] *= np.linspace(0, 1, a)
    if b:
        x[-b:] *= np.linspace(1, 0, b)
    return x


def save(name, x, peak):
    """Gleichanteil weg, auf peak (0..1) bringen, sanft rein/raus, als 16-Bit-WAV speichern"""
    x = svf(x, 25.0, mode="high")
    x = fade(x)
    x = x * (peak / max(1e-9, float(np.max(np.abs(x)))))
    data = (np.clip(x, -1, 1) * 32767).astype("<i2").tobytes()
    os.makedirs(OUT_DIR, exist_ok=True)
    with wave.open(os.path.join(OUT_DIR, name + ".wav"), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(RATE)
        f.writeframes(data)
    print(f"  {name}.wav: {len(x) / RATE:.2f} s")


# ---------------------------------------------------------------- elektrisch

def wobble(seconds, rate):
    """langsam wanderndes Zittern zwischen -1 und 1"""
    x = svf(noise(seconds), rate, mode="low")
    return x / max(1e-9, float(np.max(np.abs(x))))


def tesla(freq, seconds, jitter=0.2, click=0.003, cutoff=700.0):
    """Teslaspule / Lichtbogen: ein Funke pro Schwingung - ein hartes, elektrisches Bzzzz"""
    n = samples(seconds)
    freq = np.broadcast_to(np.asarray(freq, dtype=float), (n,))
    f = freq * (1 + jitter * wobble(seconds, 40.0))
    ticks = (np.diff(np.floor(np.cumsum(f) / RATE), prepend=0.0) > 0).astype(float)
    ticks *= rng.uniform(0.4, 1.0, n)
    k = max(2, samples(click))
    spark = rng.uniform(-1, 1, k) * np.exp(-np.arange(k) / (k / 3))
    out = svf(np.convolve(ticks, spark)[:n], cutoff, mode="high")
    return out / max(1e-9, float(np.max(np.abs(out))))


def square(freq, harmonics=40):
    """Rechteck (nur ungerade Obertöne): brummt wie ein Trafo"""
    ph = phase(freq)
    top = max(1, min(harmonics, int(RATE / 2 / max(float(np.max(freq)), 1.0))))
    out = np.zeros_like(ph)
    for k in range(1, top + 1, 2):
        out += np.sin(k * ph) / k
    return out * (4 / np.pi)


def stutter(seconds, rate, duty=0.6):
    """Kurzschluss: zufällig an und aus (rate = Wechsel pro Sekunde)"""
    n = samples(seconds)
    out = np.zeros(n)
    i = 0
    while i < n:
        length = max(1, int(rng.exponential(1.0 / rate) * RATE))
        if rng.random() < duty:
            out[i:i + length] = 1.0
        i += length
    return svf(out, 400.0, mode="low")


def ring(x, freq):
    """Ringmodulation: macht aus allem etwas Elektrisches, Blechernes"""
    freq = np.broadcast_to(np.asarray(freq, dtype=float), (len(x),))
    return x * np.sin(phase(freq))


def crush(x, bits=7, hold=2):
    """Digital zerhacken (weniger Stufen, Proben doppelt): klingt nach Strom und Maschine"""
    held = np.repeat(x[::hold], hold)[:len(x)]
    steps = 2 ** (bits - 1)
    peak = max(1e-9, float(np.max(np.abs(held))))
    return np.round(held / peak * steps) / steps * peak


def fm(carrier, ratio, index):
    """FM-Ton (wie ein Synthesizer aus den 80ern): je größer index, desto schärfer und elektrischer"""
    return np.sin(phase(carrier) + index * np.sin(phase(carrier * ratio)))


def arcs(seconds, rate, loud=None):
    """Lichtbögen: kurze Bzzt-Stöße (20 - 90 ms) mit zufälliger Tonhöhe"""
    out = np.zeros(samples(seconds))
    rate_at = (lambda s: rate(s)) if callable(rate) else (lambda s: rate)
    at = 0.0
    while True:
        at += rng.exponential(1.0 / max(rate_at(at), 0.1))
        if at >= seconds:
            break
        size = rng.uniform(0.02, 0.09)
        burst = tesla(rng.uniform(150, 700), size, jitter=0.3) * np.sin(np.pi * np.arange(samples(size)) / samples(size))
        place(out, burst, at, rng.uniform(0.4, 1.0) * (loud(at) if loud else 1.0))
    return out


def follow(x, speed=30.0):
    """Lautstärke-Verlauf von x (0..1) - damit Elektrisches genau mitspricht"""
    env = svf(np.abs(x), speed, mode="low")
    return np.clip(env / max(1e-9, float(np.max(env))), 0, 1)


def zap_core(total=0.45):
    """Bzzzrt: Funkenstoß mit Kurzschluss-Stottern, Pfeifen von hoch nach tief, Knack und Schlag"""
    coil = tesla(glide(260, 120, 0.3, total=total), total, jitter=0.35) * stutter(total, 45, 0.7) * decay(total, 0.12)
    chirp = fm(glide(2600, 180, 0.22, total=total), 1.41, 3.0) * decay(total, 0.06)
    sound = (crack(total, 0.006, 1500) + 0.9 * coil + 0.35 * chirp
             + 0.3 * clicks(total, 30, loud=lambda s: np.exp(-s / 0.1)) + 0.45 * thump(total, 75, 40, 0.08, 0.08))
    return drive(sound, 2.0) * np.clip(1 - times(total) / total, 0, 1) ** 0.5


# ---------------------------------------------------------------- die Töne

def slimer_arrive():
    """1,5 s fliegt Lord Slimer im Bogen heran (erst schnell, dann bremst er), dann setzt er auf -
    seine Düsen knistern und brummen elektrisch"""
    total, arrive = 1.8, 1.5
    t = times(total)
    p = np.clip(t / arrive, 0, 1)
    speed = (1 - p) ** 2  # 1 am Anfang, 0 bei der Ankunft
    near = 0.3 + 0.7 * (1 - (1 - p) ** 3)  # je näher, desto lauter
    after = np.where(t > arrive, np.exp(-(t - arrive) / 0.12), 1.0)  # danach leiser (er schwebt)
    jets = svf(noise(total), 450 + 2400 * speed, q=1.8, mode="low")  # Düsenrauschen (Doppler: wird tiefer)
    rumble = svf(noise(total), 140.0, mode="low") * 3
    whine = svf(saw(230 * (1 + 0.35 * speed) * (1 + 0.02 * np.sin(2 * np.pi * 7 * t)), 12), 1400.0)
    buzz = tesla(115 * (1 + 0.45 * speed), total, jitter=0.25)
    sparks = arcs(total, 8, loud=lambda s: 0.4 + 0.6 * min(1.0, s / arrive))
    body = (0.8 * jets + 0.5 * rumble + 0.25 * whine + 0.45 * buzz) * near * (0.55 + 0.45 * speed) * after
    body = (body + 0.35 * sparks * after) * np.clip(t / 0.12, 0, 1)
    landing = np.zeros(samples(total))
    place(landing, thump(0.4, 100, 45, 0.1, 0.11) + 0.35 * crack(0.4, 0.01, 600), arrive)
    place(landing, zap_core(), arrive, 0.6)
    return drive(body + 0.5 * landing, 1.5)


def cube_grab():
    """0,9 s: THE CUBE wird hineingesaugt - er lädt sich auf wie ein Kondensator (immer schneller,
    immer höher, immer mehr Funken), dann ein elektrischer Plopp - weg ist er"""
    total, grab = 1.35, 0.9
    t = times(total)
    p = np.clip(t / grab, 0, 1)
    on = (t < grab).astype(float)
    freq = glide(320, 1500, grab, total=total, power=2.0)
    flutter = 1 - 0.35 * (0.5 + 0.5 * np.sin(phase(6 + 22 * p)))
    charge = fm(freq, 2.01, 0.5 + 3.0 * p) + 0.4 * fm(freq * 1.5, 1.0, 1.5)
    charge *= flutter * (0.2 + 0.8 * p ** 1.5) * on
    buzz = tesla(glide(90, 420, grab, total=total, power=1.5), total, jitter=0.15) * p ** 2 * on
    air = svf(noise(total), glide(500, 4200, grab, total=total, power=2.0), q=2.0, mode="band")
    air *= (0.1 + 0.9 * p ** 2) * on
    sparkle = np.zeros(samples(total))
    for _ in range(10):
        at = grab * rng.uniform(0.05, 0.98) ** 0.6
        place(sparkle, bell(rng.uniform(1800, 3600), 0.25, taus=(0.07, 0.04, 0.02, 0.01)), at, 0.25 + 0.6 * at / grab)
    sparks = arcs(total, lambda s: 3 + 25 * (min(s, grab) / grab) ** 2) * on
    pop = np.zeros(samples(total))
    gulp = sine(glide(280, 70, 0.09, total=0.4)) * decay(0.4, 0.09)
    place(pop, gulp, grab, 1.0)
    place(pop, bell(1568, 0.45, taus=(0.35, 0.2, 0.1, 0.05)), grab, 0.45)  # Kristall-Ton
    place(pop, zap_core(), grab, 0.5)
    mix = 0.6 * charge + 0.45 * buzz + 0.25 * air + 0.35 * sparkle + 0.4 * sparks + pop
    return reverb(mix, wet=0.22, tail=0.3)


def slimer_laugh():
    """HA HA HA HA - tief, wabbelig (ein Schleim) und elektrisch verzerrt wie aus einem Funkgerät
    seiner Maschine. Silben im Takt seines Wackelns"""
    total = 1.05
    out = np.zeros(samples(total))
    starts = [0.03, 0.24, 0.45, 0.66]
    for i, at in enumerate(starts):
        length = 0.17
        t = times(length)
        f0 = (150 - 13 * i) * (1 - 0.12 * t / length) * (1 + 0.03 * np.sin(2 * np.pi * 9 * t))
        voice = saw(f0) + 0.6 * saw(f0 * 0.5)  # eine Oktave tiefer dazu: böser
        breath = noise(length) * np.clip(1 - t / 0.05, 0, 1)  # das "H"
        env = np.clip((t - 0.025) / 0.02, 0, 1) * np.clip((length - t) / 0.05, 0, 1)
        source = voice * env + 0.9 * breath
        formants = (svf(source, 640, q=7, mode="band") + 0.6 * svf(source, 1080, q=9, mode="band")
                    + 0.28 * svf(source, 2450, q=14, mode="band"))
        formants *= 1 - 0.25 * (0.5 + 0.5 * np.sin(2 * np.pi * 34 * t))  # gurgelt
        place(out, formants, at, 1.0 - 0.1 * i)
    out /= np.max(np.abs(out))
    level = follow(out)
    robot = 0.55 * out + 0.6 * ring(out, 72.0)  # blechern wie ein Roboter
    buzz = tesla(110, total, jitter=0.1) * level
    voice = crush(robot + 0.3 * buzz, bits=7, hold=2)
    return reverb(drive(voice / np.max(np.abs(voice)), 1.8), wet=0.28, size=0.8, tail=0.35)


def transform():
    """3,4 s Verwandlung: Grollen, ein Dröhnen steigt, eine Teslaspule lädt sich auf (brummt immer
    höher), alle 0,35 s ein Sog nach innen (die lila Ringe), Lichtbögen und Knistern werden immer
    dichter - am Ende hört es auf dem Höhepunkt auf"""
    length = 3.4
    total = length + 0.05
    t = times(total)
    p = np.clip(t / length, 0, 1)
    rumble = svf(noise(total), 90 + 260 * p, mode="low") * 3 * (0.3 + 0.7 * p)
    base = 55 * 2 ** (1.6 * p ** 1.5)
    drone = saw(base) + saw(base * 1.007) + saw(base * 0.993) + 0.8 * np.sin(phase(base / 2))
    drone = svf(drone, 250 + 3600 * p ** 2, q=2.2, mode="low") * (0.15 + 0.85 * p)
    drone = 0.7 * drone + 0.35 * ring(drone, 60.0)
    pulses = np.zeros(samples(total))
    k = 1
    while k * 0.35 < length:
        at = k * 0.35
        swell = svf(noise(0.4), 300 + 1500 * at / length, mode="low") * (times(0.4) / 0.4) ** 3
        place(pulses, swell * 2.5, at, 0.4 + 0.6 * at / length)
        place(pulses, thump(0.3, 85, 40, 0.08, 0.1), at + 0.4, 0.5 + 0.5 * at / length)
        k += 1
    coil = tesla(glide(60, 320, length, total=total, power=1.4), total, jitter=0.2) * (0.15 + 0.85 * p ** 1.5)
    charge = fm(glide(300, 3600, length, total=total, power=1.5), 1.5, 2.0) * p ** 2
    bolts = arcs(total, lambda s: 2 + 14 * (s / length) ** 2, loud=lambda s: 0.4 + 0.6 * s / length)
    crackle = clicks(total, lambda s: 4 + 55 * (s / length) ** 2, cutoff=2200,
                     loud=lambda s: 0.3 + 0.7 * s / length)
    shake = 1 - 0.35 * p * (0.5 + 0.5 * np.sin(phase(5 + 15 * p)))
    mix = (0.4 * rumble + 0.35 * drone + 0.5 * pulses + 0.3 * crackle + 0.45 * coil + 0.35 * bolts
           + 0.12 * charge) * shake
    mix = drive(mix * 1.2, 1.6)
    return fade(reverb(mix, wet=0.18, tail=0.0), fade_out=0.04)


def zap():
    """Blitz in den Boden: Bzzzrt"""
    return zap_core(0.4)


def emerge_boom():
    """Der lila Knall: tiefer Schlag, Knack, Rauschen, das dumpfer wird, ein dunkler Akkord - und eine
    elektrische Entladung, die nachknistert"""
    total = 2.4
    sub = sine(glide(120, 32, 0.8, total=total)) * decay(total, 0.75)
    body = svf(noise(total), glide(5200, 150, 2.0, total=total, power=0.6), mode="low") * decay(total, 0.55) * 2
    chord_f = [55.0, 77.8, 110.0, 155.6]  # A, Dis (Tritonus - klingt böse), A, Dis
    chord = sum(saw(np.full(samples(total), f * d)) for f in chord_f for d in (1.0, 1.006))
    chord = svf(chord, glide(2600, 280, 1.6, total=total), q=1.6, mode="low") * decay(total, 0.9)
    chord = crush(chord, bits=6, hold=2)
    discharge = tesla(glide(150, 55, 1.2, total=total), total, jitter=0.3) * decay(total, 0.45)
    tail = arcs(total, lambda s: 14 * np.exp(-s / 0.6) + 0.5, loud=lambda s: np.exp(-s / 0.8))
    sizzle = svf(noise(total), 5000.0, mode="high") * stutter(total, 60, 0.5) * decay(total, 0.3)
    mix = (1.1 * sub + 0.55 * crack(total, 0.015, 800) + 0.6 * body + 0.18 * chord + 0.5 * discharge
           + 0.35 * tail + 0.25 * sizzle)
    return reverb(drive(mix, 2.0), wet=0.3, size=1.2, feedback=0.84, tail=1.2)


def roar():
    """THE CORRUPTOR brüllt (2,2 s): tiefe Stimme mit Knurren, blechern und elektrisch (eine Maschine),
    ein Brummen spricht mit, alle 0,3 s ein Stoß (die Ringe aus dem Auge)"""
    length = 2.2
    total = length + 0.1
    t = times(total)
    f0 = line([(0, 56), (0.25, 82), (1.3, 76), (2.2, 48), (total, 46)], total)
    f0 *= 1 + 0.04 * svf(noise(total), 12.0, mode="low") * 8
    source = saw(f0) + 0.7 * saw(f0 * 0.5) + 0.55 * noise(total)
    growl = 1 - 0.45 * (0.5 + 0.5 * np.sin(2 * np.pi * 29 * t))
    f1 = line([(0, 650), (1.2, 600), (total, 430)], total)
    f2 = line([(0, 1050), (1.2, 980), (total, 780)], total)
    voice = (svf(source, f1, q=4, mode="band") + 0.7 * svf(source, f2, q=6, mode="band")
             + 0.35 * svf(source, 2300, q=8, mode="band") + 0.35 * svf(source, 300, mode="low"))
    accents = sum(decay(total, 0.09, k * 0.3) for k in range(1, 8))
    env = np.clip(t / 0.06, 0, 1) * np.clip((length - t) / 0.6, 0, 1)
    voice *= growl * env * (0.8 + 0.35 * accents)
    voice /= np.max(np.abs(voice))
    voice = 0.6 * voice + 0.5 * ring(voice, 55.0)
    coil = tesla(f0 * 2, total, jitter=0.1) * env * growl * (0.8 + 0.35 * accents)
    sparks = arcs(total, lambda s: 4 + 10 * (0.5 + 0.5 * np.sin(s * 2 * np.pi / 0.3)), loud=lambda s: min(1.0, s / 0.1))
    sparks *= env
    mix = crush(voice + 0.4 * coil + 0.25 * sparks, bits=8, hold=1)
    return reverb(svf(drive(mix * 2, 3.0), 4500.0), wet=0.32, size=1.1, tail=0.8)


def biome_shift():
    """Die Welt wird in ein anderes Biom gerissen: Zischen nach unten, Warp-Ton, ein Stromstoß,
    kaputte (zerhackte) Glocken"""
    total = 1.4
    t = times(total)
    whoosh = svf(noise(total), glide(6500, 250, 1.0, total=total), q=1.5, mode="band") * decay(total, 0.4)
    warp = fm(glide(1400, 70, 0.6, total=total), 1.5, 2.5) * decay(total, 0.35)
    chimes = np.zeros(samples(total))
    for i, f in enumerate((1046.5, 1108.7, 1568.0, 1661.2)):  # schief nebeneinander: verdorben
        place(chimes, bell(f, 0.9, taus=(0.45, 0.2, 0.1, 0.05)), 0.03 * i, 0.5)
    chimes = crush(ring(chimes, 37.0), bits=5, hold=3)  # klingt kaputt
    coil = tesla(glide(500, 60, 0.7, total=total), total, jitter=0.25) * decay(total, 0.3)
    sizzle = svf(noise(total), 4500.0, mode="high") * stutter(total, 50, 0.5) * decay(total, 0.25)
    mix = (0.7 * whoosh + 0.5 * warp + 0.35 * chimes + 0.7 * thump(total, 90, 40, 0.1, 0.14) + 0.5 * coil
           + 0.25 * sizzle)
    return reverb(drive(mix, 1.6), wet=0.35, size=1.1, tail=0.6)


def final_hit():
    """Der letzte Treffer in Zeitlupe: tiefer Metall-Schlag, der langsam tiefer wird, ein Kurzschluss
    (Brummen, das stottert und Funken sprüht), großer Hall"""
    total = 2.0
    slow = glide(1.0, 0.82, 1.6, total=total)
    clang = np.zeros(samples(total))
    for ratio, gain, tau in ((1.0, 1.0, 1.2), (2.71, 0.6, 0.9), (4.53, 0.4, 0.6), (6.8, 0.3, 0.4), (9.1, 0.18, 0.3)):
        clang += gain * sine(110 * ratio * slow) * decay(total, tau)
    sub = sine(glide(70, 28, 1.2, total=total)) * decay(total, 0.6)
    whoosh = svf(noise(total), glide(2000, 200, 1.2, total=total), q=1.2, mode="band") * decay(total, 0.5)
    short = svf(square(np.full(samples(total), 100.0) * slow), 3000.0) * stutter(total, 30, 0.5) * decay(total, 0.35)
    sparks = arcs(total, lambda s: 20 * np.exp(-s / 0.4) + 0.3)
    mix = (0.45 * clang + 1.0 * sub + 0.6 * svf(crack(total, 0.025, 200), 3000) + 0.25 * whoosh + 0.35 * short
           + 0.3 * sparks)
    return reverb(drive(mix, 1.8), wet=0.4, size=1.4, feedback=0.86, tail=1.2)


def death_rumble():
    """Besiegt (nach der Zeitlupe, bis zur gewaltigen Explosion): die Maschine heult auf, Kurzschlüsse
    stottern, es knallt immer öfter, Lichtbögen und Funken, alles grollt"""
    length = 2.42
    t = times(length)
    p = t / length
    whine = svf(saw(glide(140, 950, length, power=1.3), 6), 3000.0)
    whine *= (0.2 + 0.8 * p) * (1 - 0.5 * (0.5 + 0.5 * np.sin(phase(7 + 15 * p))))
    pops = []
    for _ in range(6):  # ein paar verschiedene kleine Explosionen
        size = rng.uniform(0.18, 0.3)
        pop = (svf(noise(size), rng.uniform(1200, 3000), mode="low") * 2 * decay(size, rng.uniform(0.05, 0.11))
               + 0.7 * thump(size, 90, 45, 0.06, 0.07))
        pops.append(pop)
    booms = np.zeros(samples(length))
    at = 0.0
    while True:
        at += rng.exponential(1.0 / (5 + 12 * at / length))
        if at >= length:
            break
        place(booms, pops[rng.integers(len(pops))], at, rng.uniform(0.4, 1.0) * (0.5 + 0.5 * at / length))
    coil = tesla(glide(80, 400, length, power=1.2), length, jitter=0.3) * stutter(length, 25, 0.6) * (0.3 + 0.7 * p)
    bolts = arcs(length, lambda s: 4 + 14 * s / length, loud=lambda s: 0.5 + 0.5 * s / length)
    sparks = clicks(length, lambda s: 10 + 30 * s / length, cutoff=3000)
    rumble = svf(noise(length), 120.0, mode="low") * 3 * (0.3 + 0.7 * p)
    mix = 0.3 * whine + 0.7 * booms + 0.2 * sparks + 0.4 * rumble + 0.4 * coil + 0.35 * bolts
    return fade(reverb(drive(mix, 2.0), wet=0.18, tail=0.0), fade_out=0.03)


def blast():
    """Die gewaltige Explosion: elektrische Entladung, tiefer Schlag, Rauschen, das langsam dumpf wird,
    Trümmer - und der Strom geht aus (ein Brummen, das nach unten wegsackt), es knistert nach"""
    total = 3.4
    sub = sine(glide(100, 24, 1.2, total=total)) * decay(total, 1.1)
    body = svf(noise(total), glide(7000, 120, 3.0, total=total, power=0.6), mode="low") * decay(total, 0.95) * 2
    mid = svf(noise(total), 420.0, q=0.8, mode="band") * decay(total, 0.45)
    debris = np.zeros(samples(total))
    for _ in range(42):
        at = rng.uniform(0.15, 2.0)
        size = rng.uniform(0.01, 0.035)
        bit = svf(noise(size), rng.uniform(1500, 4000), q=1.5, mode="band") * decay(size, size / 3)
        place(debris, bit, at, rng.uniform(0.3, 1.0) * np.exp(-at / 0.8))
    power_down = svf(square(glide(900, 30, 2.0, total=total, power=0.7), 25), 3000.0) * decay(total, 0.7)
    tail = arcs(total, lambda s: 10 * np.exp(-s / 0.8) + 0.3, loud=lambda s: np.exp(-s / 1.0))
    discharge = np.zeros(samples(total))
    place(discharge, zap_core(), 0.0)
    mix = (1.2 * sub + 0.6 * crack(total, 0.02, 500) + 0.9 * body + 0.45 * mid + 0.45 * debris + 0.3 * power_down
           + 0.35 * tail + 0.6 * discharge)
    return reverb(drive(mix, 2.5), wet=0.3, size=1.3, feedback=0.85, tail=1.4)


def aftershock():
    total = 1.0
    sub = sine(glide(85, 35, 0.4, total=total)) * decay(total, 0.35)
    body = svf(noise(total), glide(3000, 200, 0.8, total=total), mode="low") * decay(total, 0.3) * 2
    sparks = arcs(total, lambda s: 10 * np.exp(-s / 0.3) + 0.2)
    mix = 1.0 * sub + 0.4 * crack(total, 0.012, 700) + 0.7 * body + 0.35 * sparks
    return reverb(drive(mix, 2.0), wet=0.25, tail=0.5)


def cube_bounce():
    """THE CUBE springt auf den Boden: Kristall-Klirren mit einem kleinen elektrischen Zirpen"""
    total = 0.45
    clink = bell(1320, total, ratios=(1.0, 2.32, 4.25, 6.63), gains=(1.0, 0.5, 0.35, 0.2),
                 taus=(0.25, 0.15, 0.1, 0.06))
    chirp = fm(glide(3200, 1400, 0.08, total=total), 1.5, 2.0) * decay(total, 0.03)
    buzz = tesla(300, total, jitter=0.2) * decay(total, 0.04)
    return clink + 0.3 * crack(total, 0.003, 3000) + 0.4 * thump(total, 150, 80, 0.04, 0.04) + 0.35 * chirp + 0.25 * buzz


def fm_bell(freq, seconds):
    """FM-Glocke (wie ein E-Piano / Synthesizer): am Anfang hell und elektrisch, dann weich"""
    t = times(seconds)
    index = 3.0 * np.exp(-t / 0.15)
    return np.sin(2 * np.pi * freq * t + index * np.sin(2 * np.pi * freq * 3.5 * t)) * decay(seconds, 0.6)


def cube_collect():
    """THE CUBE aufgesammelt: elektrisches Glitzer-Arpeggio nach oben (FM-Glocken, Funken), dann ein
    warmer Dur-Klang, der anschwillt (die Welt wird wieder gesund - RESTORE_TIME 2,2 s)"""
    total = 3.0
    t = times(total)
    out = np.zeros(samples(total))
    for i, f in enumerate((1046.5, 1318.5, 1568.0, 2093.0, 2637.0)):  # C E G C E
        place(out, fm_bell(f, 1.0), 0.07 * i, 0.5)
    for _ in range(18):
        at = rng.uniform(0.0, 1.3)
        place(out, bell(rng.uniform(2500, 5000), 0.2, taus=(0.05, 0.03, 0.02, 0.01)), at, 0.15)
    out += 0.12 * arcs(total, lambda s: 12 * np.exp(-s / 0.6) + 0.2, loud=lambda s: np.exp(-s / 0.8))
    chord = np.zeros(samples(total))
    for f in (261.6, 329.6, 392.0, 523.3):  # C-Dur
        for detune in (0.996, 1.004):
            chord += np.sin(2 * np.pi * f * detune * t)
        chord += 0.3 * svf(saw(np.full(samples(total), f)), 1200.0)
    shimmer = (np.sin(2 * np.pi * 1046.5 * t) + np.sin(2 * np.pi * 1568.0 * t)) * (0.6 + 0.4 * np.sin(2 * np.pi * 6 * t))
    swell = line([(0, 0), (0.2, 0), (1.0, 1), (2.2, 0.9), (total, 0)], total)
    out += 0.11 * chord * swell + 0.05 * shimmer * swell
    return reverb(out, wet=0.4, size=1.2, feedback=0.84, tail=0.9)


SOUNDS = [  # Name, Funktion, wie laut (Spitze 0..1)
    ("slimer_arrive", slimer_arrive, 0.8),
    ("cube_grab", cube_grab, 0.7),
    ("slimer_laugh", slimer_laugh, 0.75),
    ("transform", transform, 0.85),
    ("zap", zap, 0.6),
    ("emerge_boom", emerge_boom, 1.0),
    ("roar", roar, 0.95),
    ("biome_shift", biome_shift, 0.8),
    ("final_hit", final_hit, 0.95),
    ("death_rumble", death_rumble, 0.85),
    ("blast", blast, 1.0),
    ("aftershock", aftershock, 0.85),
    ("cube_bounce", cube_bounce, 0.6),
    ("cube_collect", cube_collect, 0.75),
]


def main():
    print(f"Soundeffekte -> {OUT_DIR}")
    for name, make, peak in SOUNDS:
        save(name, make(), peak)


if __name__ == "__main__":
    main()
