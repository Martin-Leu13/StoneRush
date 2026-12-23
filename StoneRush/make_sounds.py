"""
Erzeugt die Soundeffekte: assets/sounds/*.wav (gespielt von sound_effects.py).

Alle Töne sind hier ausgerechnet wie mit einem Synthesizer (Rauschen, Sinus- und Sägezahn-Töne,
Filter, Hall) - kein fremdes Material. Alles klingt elektrisch (THE CORRUPTOR ist eine Maschine voller
lila Energie): Teslaspulen-Brummen, Lichtbögen, Kurzschluss-Stottern, FM-Töne, Ringmodulation. Der Zufall ist fest (SEED): jedes Mal kommen genau dieselben
Töne heraus.

Die Töne im Spiel klingen wie im Kino (so wie die Rettungskapsel): mehrere Schichten (Knack, Körper,
tiefer Bass, danach Krümel / Tropfen / Funken) und Hall - kurze, häufige Töne in einem kleinen Raum,
große Momente in einer großen Halle (room / hall, weiter unten).

Bisher: die Cutscene von THE CORRUPTOR (entities/corruptor.py) - die Längen passen genau zu seinen
Zeiten (ARRIVE_TIME, GRAB_TIME, TRANSFORM_TIME, DEATH_BREAK ...):
  slimer_arrive  Lord Slimer fliegt heran: Düsen kommen näher, bremsen, setzen auf
  cube_grab      THE CUBE wird in ihn hineingesaugt - immer höher, dann ein Plopp
  heart_heal     Power-up HEART: ein Herz kommt zurück (bumm-bumm, dann helle Glöckchen)
  slimer_laugh   Lord Slimer lacht kräftig und böse (MWA-HA-HA-HA-HA-HA-HAAAA - mit Dämonenstimme)
  transform      die Verwandlung: Grollen, ein Dröhnen steigt, alle 0,35 s ein Sog (die Ringe),
                 immer mehr Knistern
  zap            ein Blitz schlägt in den Boden (Knall, Lichtbogen, Zischen)
  laser_charge   der Laser lädt auf (die Ziel-Linie blinkt weiß): Surren wird immer höher und schneller
  laser_fire     der Laser schießt: PEW, dann brennt der Strahl (hell flirrend, Brummen, Knistern)
  laser_strike   Laser-Regen: ein Strahl schießt herab und schlägt ein (Tsiu, Zischen, Verglühen)
                 (laser_charge und laser_fire auch beim Laser des Wall Demon, entities/wall_demon.py)
  bomb_throw     er wirft Blitzbomben: ein Wusch, sie knistern und sirren im Flug
  bolt_bomb      eine Blitzbombe explodiert: Knall, Blitze schießen in alle Richtungen, es knistert nach
  emerge_boom    der lila Knall: THE CORRUPTOR ist da
  roar           er brüllt (PHASE 2 / FINAL PHASE)
  biome_shift    er reißt die Welt in ein anderes Biom
  final_hit      der letzte Treffer (Zeitlupe)
  death_rumble   besiegt: er glüht weiß - ein helles Heulen steigt, immer mehr, bis zur Explosion
  cube_release   der weiße CUBE schießt aus ihm heraus: Kristall-Klang und ein Sausen nach oben
  page_turn      LORE: eine Seite im alten Buch wird umgeblättert (Papier raschelt)
  pod_beep       Rettungskapsel: die letzten 10 Sekunden piept es jede Sekunde (Alarm-Piep)
  pod_launch     Rettungskapsel: Tür zischt zu, das Triebwerk zündet, sie donnert davon
  blast          die gewaltige Explosion
  aftershock     ein Nachbeben
  cube_bounce    THE CUBE springt auf den Boden
  cube_collect   THE CUBE aufgesammelt: Glitzern, die Welt wird wieder gesund
  chest_crack    die Brust (seine Rüstung) wird aufgerammt: Metall-Schlag, THE CUBE klirrt, Funken
  cube_knockout  THE CUBE fliegt heraus: gewaltiger Schlag, Kristall-Splittern, er saust davon
  weak_hit       ohne THE CUBE getroffen: hohler Blech-Schlag, der Strom stottert
  cube_return    der Strahl saugt THE CUBE zurück, er rastet ein, die Energie lädt sich auf - BUMM

Und die SLIMERS MINIONS (entities/slimer_minion.py, Welt 6):
  minion_shot    ein Minion schießt eine rote Kugel (kurzes, glibberiges Piu)
  minion_boom    ein Minion wird zerstört: Blech-Plopp, Glibber spritzt, die Düse verpufft

Und alles andere im Spiel:
  jump           der Stein springt (weiches Hupp)          swim        Schwimmzug (Blubb)
  dash           Dash / Rammen (Wusch, Stein rumpelt)      hurt        ein Leben weg (Schlag, Bwoww)
  block_break    ein rissiger Block zerbricht (Krachen, Brocken prasseln)
  slime_splat    ein Schleim zerplatzt (schmatzendes Platschen, Blorp, Tropfen)
  slider_thud    ein Gleitstein knallt gegen etwas (schwerer Stein-Schlag)
  shot_fire      rote Kugeln (Shooter, Lord Slimer, Wall Demon)
  spark_shot     elektrische Kugeln (THE CORRUPTOR, Mumien-Sphere)
  leaf_shot      Rasiermesser-Blatt der Wild Empress        crystal_shot  Splitter des Super Crystal
  guard_poof     Waldwächter erledigt (Plopp, Blätter, Zauber-Töne)
  lotus_pop      ein Lotus (die Seerose) wird gerammt: nasses Plopp, der Stängel knackt, Blütenblätter
                 flattern, Wasser tropft, ein letztes Blubb
  crystal_shatter  ein Kristall zerspringt (Glas klirrt)
  boss_hit       ein Boss wird gerammt                     bubble_pop  seine Schutzblase platzt
  shield_up      die Schutzblase baut sich wieder auf      boom_small  kleine Explosion (Boss bricht zusammen)
  powerup        Power-up INVINCIBLE (Tonleiter, Glitzer)  splash      Platsch ins Wasser
  level_complete Level geschafft (Fanfare)                 dizzy       Wüstenschleim: der Bildschirm kippt
  swoosh         ein Waldwächter / Killer Crystal stößt herab
  land           der Stein landet                          wall_bonk   Dash gegen eine Wand (Klonk)
  slime_hop      ein Schleim hüpft                         shot_pop    eine Kugel zerplatzt
  stone_scrape   ein Gleitstein gleitet los                game_over   GAME OVER (traurige Melodie)
  click          Knopf gedrückt     tick  anderer Knopf ausgewählt     locked  gesperrt (nein!)
  place_pop      Level-Maker: etwas gesetzt                portal_open ein Tor öffnet sich
  gravity_shift  Schwerkraft dreht sich                    swirl       der Bildschirm dreht sich
  ground_slam    SLAM-Aufprall                             shockwave   Schockwellen rollen los
  overload       ÜBERLADUNG (lädt sich auf)                crash       überhitzt abgestürzt
  fizzle         liegt überhitzt am Boden                  nova        Kristall-Stern (Super Crystal)
  rumble         Regen vom Himmel kommt (Grollen)          twinkle     ein Herz erscheint
  boss_alert     ein Boss beginnt den Kampf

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
    """MWA-HA-HA-HA-HA-HA-HAAAA: Lord Slimer lacht kräftig und böse - das erste Lachen (_laugh_v1: erst ein
    MWA, dann HA-HA-HA immer schneller, am Ende ein langes HAAAA, das nach unten fällt), aber etwas tiefer,
    mit einer leisen Dämonenstimme eine Oktave darunter und bei jedem HA einem tiefen Stoß aus der Brust.
    Eigener Zufall (LAUGH_SEED); das alte Lachen zieht vorher seine Zufallszahlen wie früher, damit alle
    Sounds danach genau gleich bleiben."""
    global rng
    _laugh_v1()  # (nur wegen der Zufallszahlen - das Ergebnis wird nicht gebraucht)
    shared = rng
    rng = np.random.default_rng(LAUGH_SEED)
    try:
        return _strong_laugh()
    finally:
        rng = shared


LAUGH_SEED = 7  # (so klingt es genau wie die Hörprobe, die Martin ausgesucht hat)


def _strong_laugh():
    """Das erste Lachen, kräftig und böse: Stimme 10 % tiefer, Dämonenstimme, Brust-Stoß, etwas mehr Biss"""
    total = 1.6
    out = np.zeros(samples(total))
    low_voice = np.zeros(samples(total))  # die Dämonenstimme (eine Oktave tiefer, dumpf)
    chest = np.zeros(samples(total))  # bei jedem HA ein tiefer Stoß aus der Brust
    vowels = {"a": (720, 1180, 2500), "e": (560, 1650, 2450), "o": (560, 920, 2400)}
    # Start, Länge, Tonhöhe am Anfang und am Ende, Vokal, Lautstärke
    syllables = [(0.00, 0.26, 112, 150, "a", 1.0),  # MWA
                 (0.30, 0.13, 160, 138, "a", 0.8),
                 (0.45, 0.12, 170, 146, "a", 0.88),
                 (0.59, 0.12, 182, 152, "e", 0.95),
                 (0.72, 0.12, 190, 160, "a", 1.0),
                 (0.85, 0.12, 198, 165, "a", 0.95),
                 (1.00, 0.45, 210, 100, "a", 1.0)]  # HAAAA - fällt nach unten (so endet ein Bösewicht-Lachen)
    syllables = [(at, length, f_start * 0.9, f_end * 0.9, vowel, gain)
                 for at, length, f_start, f_end, vowel, gain in syllables]
    for i, (at, length, f_start, f_end, vowel, gain) in enumerate(syllables):
        t = times(length)
        f0 = f_start * (f_end / f_start) ** (t / length)
        f0 *= (1 + 0.03 * wobble(length, 16.0) + 0.035 * np.sin(2 * np.pi * 7 * t)) * rng.uniform(0.97, 1.03)
        voice = svf(saw(f0), 3800.0) + 0.35 * saw(f0 * 0.5)
        env = np.clip(t / 0.015, 0, 1) * np.clip((length - t) / min(0.07, length * 0.45), 0, 1) ** 1.4
        f1, f2, f3 = (f * rng.uniform(0.95, 1.05) for f in vowels[vowel])
        if i == 0:  # M: erst geschlossener Mund (summen), dann geht er auf
            mouth = np.clip((t - 0.05) / 0.05, 0, 1)
            source = voice * env + 0.08 * noise(length) * env
        else:  # H: erst Hauch, dann Stimme
            mouth = np.ones_like(t)
            h = np.clip(1 - t / 0.04, 0, 1)
            source = voice * env * np.clip((t - 0.02) / 0.02, 0, 1) + noise(length) * (0.9 * h + 0.15 * env)
        sound = (svf(source, f1, q=5, mode="band") + 0.6 * svf(source, f2, q=7, mode="band")
                 + 0.3 * svf(source, f3, q=10, mode="band"))
        hum = svf(source, 320.0)
        sound = sound / max(1e-9, float(np.max(np.abs(sound)))) * mouth
        sound += 0.6 * hum / max(1e-9, float(np.max(np.abs(hum)))) * (1 - mouth)
        sound *= 1 - 0.15 * (0.5 + 0.5 * np.sin(2 * np.pi * 31 * t))  # etwas schleimig
        sound /= max(1e-9, float(np.max(np.abs(sound))))  # jede Silbe gleich laut (dann gain)
        when = max(0.0, at + rng.uniform(-0.01, 0.01))
        place(out, sound, when, gain * rng.uniform(0.9, 1.05))
        demon = svf(saw(f0 * 0.5), 900.0) * env
        place(low_voice, demon / max(1e-9, float(np.max(np.abs(demon)))), when + 0.005, gain)
        if i > 0:
            tt = times(min(length, 0.11))
            thump = (np.sin(2 * np.pi * np.cumsum(f_start * 0.5 * (0.7 + 0.3 * np.exp(-tt / 0.04))) / RATE)
                     * np.exp(-tt / 0.05) * np.clip(tt / 0.004, 0, 1))
            place(chest, thump, when + 0.02, gain)
    out = (out / np.max(np.abs(out)) + 0.3 * low_voice / np.max(np.abs(low_voice))
           + 0.35 * chest / np.max(np.abs(chest)))
    out /= np.max(np.abs(out))
    level = follow(out)
    out = 0.85 * out + 0.2 * ring(out, 90.0) + 0.12 * tesla(110, total, jitter=0.1) * level  # nur ein Hauch Maschine
    return reverb(drive(out / np.max(np.abs(out)), 1.8), wet=0.25, size=0.9, tail=0.35)


def _laugh_v1():
    """Das alte Lachen (MWA-HA-HA-HA-HA-HA-HAAAA): Lord Slimer lacht wie ein echter Bösewicht - erst ein tiefes MWA, dann
    immer schneller und höher (er freut sich), am Ende ein langes HAAAA, das nach unten fällt. Jede Silbe
    ist etwas anders (Tonhöhe, Vokal, Lautstärke, Zeitpunkt), die Stimme zittert und atmet - und klingt
    nur ein bisschen nach Maschine"""
    total = 1.6
    out = np.zeros(samples(total))
    vowels = {"a": (720, 1180, 2500), "e": (560, 1650, 2450), "o": (560, 920, 2400)}
    # Start, Länge, Tonhöhe am Anfang und am Ende, Vokal, Lautstärke
    syllables = [(0.00, 0.26, 112, 150, "a", 1.0),  # MWA
                 (0.30, 0.13, 160, 138, "a", 0.8),
                 (0.45, 0.12, 170, 146, "a", 0.88),
                 (0.59, 0.12, 182, 152, "e", 0.95),
                 (0.72, 0.12, 190, 160, "a", 1.0),
                 (0.85, 0.12, 198, 165, "a", 0.95),
                 (1.00, 0.45, 210, 100, "o", 1.0)]  # HAAAA
    for i, (at, length, f_start, f_end, vowel, gain) in enumerate(syllables):
        t = times(length)
        f0 = f_start * (f_end / f_start) ** (t / length)
        f0 *= (1 + 0.03 * wobble(length, 16.0) + 0.035 * np.sin(2 * np.pi * 7 * t)) * rng.uniform(0.97, 1.03)
        voice = svf(saw(f0), 3800.0) + 0.35 * saw(f0 * 0.5)
        env = np.clip(t / 0.015, 0, 1) * np.clip((length - t) / min(0.07, length * 0.45), 0, 1) ** 1.4
        f1, f2, f3 = (f * rng.uniform(0.95, 1.05) for f in vowels[vowel])
        if i == 0:  # M: erst geschlossener Mund (summen), dann geht er auf
            mouth = np.clip((t - 0.05) / 0.05, 0, 1)
            source = voice * env + 0.08 * noise(length) * env
        else:  # H: erst Hauch, dann Stimme
            mouth = np.ones_like(t)
            h = np.clip(1 - t / 0.04, 0, 1)
            source = voice * env * np.clip((t - 0.02) / 0.02, 0, 1) + noise(length) * (0.9 * h + 0.15 * env)
        sound = (svf(source, f1, q=5, mode="band") + 0.6 * svf(source, f2, q=7, mode="band")
                 + 0.3 * svf(source, f3, q=10, mode="band"))
        hum = svf(source, 320.0)
        sound = sound / max(1e-9, float(np.max(np.abs(sound)))) * mouth
        sound += 0.6 * hum / max(1e-9, float(np.max(np.abs(hum)))) * (1 - mouth)
        sound *= 1 - 0.15 * (0.5 + 0.5 * np.sin(2 * np.pi * 31 * t))  # etwas schleimig
        sound /= max(1e-9, float(np.max(np.abs(sound))))  # jede Silbe gleich laut (dann gain)
        place(out, sound, at + rng.uniform(-0.01, 0.01), gain * rng.uniform(0.9, 1.05))
    out /= np.max(np.abs(out))
    level = follow(out)
    out = 0.85 * out + 0.2 * ring(out, 90.0) + 0.12 * tesla(110, total, jitter=0.1) * level  # nur ein Hauch Maschine
    return reverb(drive(out / np.max(np.abs(out)), 1.4), wet=0.25, size=0.9, tail=0.35)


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
    """Blitz schlägt in den Boden: ein greller Peitschenknall, ein rauer Lichtbogen (Teslaspule, flackert
    schnell), Hochspannungs-Brummen, ein Zing von ganz hoch nach unten, danach zischt und knistert es"""
    total = 0.6
    n = samples(total)
    snap = svf(noise(total), 2500.0, mode="high") * decay(total, 0.004)
    arc = tesla(glide(320, 140, 0.35, total=total), total, jitter=0.5, click=0.0015, cutoff=1200.0)
    arc *= (0.4 + 0.6 * stutter(total, 70, 0.75)) * decay(total, 0.16)
    hum = svf(square(np.full(n, 100.0), 30), 2500.0) * decay(total, 0.2)
    hum = 0.5 * hum + 0.5 * ring(hum, 37.0)
    sizzle = svf(noise(total), 5500.0, mode="high") * stutter(total, 120, 0.4) * decay(total, 0.18)
    crackle = clicks(total, lambda s: 120 * np.exp(-s / 0.12) + 5, cutoff=3500, length=(0.001, 0.004))
    zing = fm(glide(5200, 400, 0.12, total=total), 1.37, 4.0) * decay(total, 0.05)
    knock = thump(total, 140, 70, 0.04, 0.03)
    mix = 0.8 * snap + 1.0 * arc + 0.35 * hum + 0.45 * sizzle + 0.4 * crackle + 0.35 * zing + 0.3 * knock
    return drive(mix, 2.2)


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
    """Besiegt (nach der Zeitlupe, bis zur gewaltigen Explosion): er glüht weiß - ein helles, gläsernes
    Heulen steigt (wie ein Chor aus Licht), dazu ein Herzschlag, der immer schneller wird. Nach dem
    weißen CUBE (bei 2,12 s) heult die Maschine auf, es knallt immer öfter, Lichtbögen, alles grollt"""
    length = 2.92  # DEATH_BREAK - SLOWMO_TIME (entities/corruptor.py): endet genau beim Knall
    release = 2.12  # DEATH_RELEASE - SLOWMO_TIME: der weiße CUBE schießt heraus
    t = times(length)
    q = np.clip(t / release, 0, 1)
    light = np.zeros(samples(length))
    for ratio, gain in ((1.0, 1.0), (1.5, 0.7), (2.0, 0.6), (2.52, 0.4), (3.0, 0.35), (4.0, 0.2)):
        light += gain * sine(glide(220 * ratio, 660 * ratio, release, total=length, power=1.5) *
                             (1 + 0.004 * np.sin(phase(5.5 + ratio))))
    light *= (0.15 + 0.85 * q ** 1.5) * (t < release + 0.05)
    hiss = svf(noise(length), glide(800, 7000, release, total=length, power=1.5), q=1.5, mode="band")
    hiss *= (0.1 + 0.9 * q ** 2) * (t < release + 0.05)
    beats = np.zeros(samples(length))
    at = 0.1
    while at < release:
        place(beats, thump(0.3, 70, 38, 0.06, 0.09), at, 0.5 + 0.5 * at / release)
        at += 0.55 - 0.4 * at / release  # immer schneller
    light = light + 0.6 * hiss + 0.9 * beats
    light = light / max(1e-9, float(np.max(np.abs(light))))
    tail = length - release
    rip = np.zeros(samples(length))
    part = _machine_howl(tail)
    rip[samples(release):samples(release) + len(part)] = part[:samples(length) - samples(release)]
    return fade(reverb(0.8 * light + 1.0 * rip, wet=0.22, tail=0.0), fade_out=0.03)


def _machine_howl(length):
    """Die Maschine heult auf, Kurzschlüsse stottern, es knallt immer öfter, Lichtbögen und Funken"""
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


def cube_release():
    """Der weiße CUBE schießt aus ihm heraus: ein heller Kristall-Akkord, ein Sausen nach oben und
    glitzernde Splitter"""
    total = 1.8
    t = times(total)
    chord = np.zeros(samples(total))
    for freq, gain in ((1046.5, 1.0), (1318.5, 0.8), (1568.0, 0.7), (2093.0, 0.5)):
        chord += gain * fm_bell(freq, total)
    whoosh = svf(noise(total), glide(500, 6000, 0.5, total=total, power=0.7), q=2.5, mode="band")
    whoosh *= np.clip(t / 0.03, 0, 1) * decay(total, 0.35)
    shine = np.zeros(samples(total))
    for _ in range(14):
        place(shine, bell(rng.uniform(2500, 5000), 0.3, taus=(0.1, 0.06, 0.04, 0.02)), rng.uniform(0.0, 0.6),
              rng.uniform(0.2, 0.5))
    hit = crack(total, 0.01, 2500) + 0.6 * thump(total, 120, 60, 0.05, 0.08)
    return reverb(0.5 * chord + 0.5 * whoosh + 0.4 * shine + 0.7 * hit, wet=0.4, size=1.3, tail=0.8)


def page_turn():
    """LORE (screens/lore_screen.py): eine Seite im alten Buch wird umgeblättert - Papier raschelt,
    ein Wusch durch die Luft, dann legt sie sich leise auf die anderen Seiten"""
    total = 0.62
    t = times(total)
    swish = svf(noise(total), glide(700, 2600, 0.28, total=total, power=1.0), q=0.9, mode="band")
    swish *= np.clip(t / 0.14, 0, 1) ** 1.5 * np.exp(-np.clip(t - 0.2, 0, None) / 0.08)
    rustle = np.zeros(samples(total))
    for _ in range(14):  # Papier knistert
        place(rustle, svf(noise(0.025), rng.uniform(2500, 6000), q=2.0, mode="band") * decay(0.025, 0.006),
              rng.uniform(0.0, 0.32), rng.uniform(0.2, 0.6))
    settle = svf(noise(0.1), 900, mode="low") * decay(0.1, 0.025)  # legt sich hin
    out = 0.9 * swish + 0.6 * rustle
    place(out, settle, 0.34, 0.8)
    return fade(reverb(out, wet=0.12, size=0.5, tail=0.15), fade_out=0.04)


def pod_beep():
    """Rettungskapsel: Countdown-Piep (die letzten 10 Sekunden) - zwei kurze helle Töne wie ein Alarm"""
    total = 0.32
    out = np.zeros(samples(total))
    for at, freq in ((0.0, 1760.0), (0.14, 1320.0)):
        tone = sine(np.full(samples(0.11), freq)) + 0.3 * sine(np.full(samples(0.11), freq * 2))
        tone *= np.clip(times(0.11) / 0.004, 0, 1) * np.clip((0.11 - times(0.11)) / 0.02, 0, 1)
        place(out, tone, at, 1.0)
    return fade(reverb(out, wet=0.15, size=0.4, tail=0.1))


def pod_launch():
    """Rettungskapsel (entities/escape_pod.py: Tür 0,55 s, Zünden 0,8 s, dann Abheben): die Tür zischt
    zu und rastet ein, das Triebwerk stottert und zündet, dann donnert sie los und wird leiser"""
    total = 4.2
    t = times(total)
    out = np.zeros(samples(total))
    hiss = svf(noise(0.45), 3500, q=0.8, mode="band") * decay(0.45, 0.18)  # Tür zischt
    place(out, hiss, 0.0, 0.5)
    place(out, thump(0.25, 160, 80, 0.05, 0.06) + 0.5 * crack(0.25, 0.008, 1800), 0.5, 0.7)  # rastet ein
    for k in range(6):  # das Triebwerk stottert
        burst = svf(noise(0.09), 700, mode="low") * decay(0.09, 0.03)
        place(out, burst, 0.6 + k * 0.12 + rng.uniform(-0.02, 0.02), 0.4 + 0.1 * k)
    ignite = 1.35  # dann zündet es: Donnern, das langsam leiser wird (sie fliegt davon)
    rumble = svf(noise(total), glide(200, 900, 1.2, total=total, power=1.0), mode="low") * 1.6
    roar = svf(noise(total), 2200, q=0.7, mode="band") * 0.6
    env = np.clip((t - ignite) / 0.08, 0, 1) * np.exp(-np.clip(t - ignite - 0.6, 0, None) / 1.1)
    out += (rumble + roar) * env
    place(out, thump(0.6, 70, 35, 0.2, 0.25), ignite, 1.0)
    return fade(reverb(out, wet=0.25, size=1.2, tail=0.6), fade_out=0.3)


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


def chest_crack():
    """Die Brust wird aufgerammt: tiefer Metall-Schlag, THE CUBE klirrt und zittert, Funken sprühen"""
    total = 0.7
    clang = bell(180, total, ratios=(1.0, 2.41, 3.87, 5.93), gains=(1.0, 0.6, 0.4, 0.25),
                 taus=(0.3, 0.2, 0.12, 0.07))
    t = times(total)
    rattle = bell(1568, total, taus=(0.3, 0.18, 0.1, 0.05)) * (0.6 + 0.4 * np.sin(2 * np.pi * 38 * t))
    rattle += 0.6 * bell(2093, total, taus=(0.2, 0.12, 0.08, 0.04)) * (0.6 + 0.4 * np.sin(2 * np.pi * 31 * t))
    crunch = svf(noise(total), 1800.0, q=1.5, mode="band") * decay(total, 0.04)
    mix = (0.7 * clang + 0.35 * rattle + 0.8 * crack(total, 0.008, 800) + 0.5 * crunch
           + 0.8 * thump(total, 110, 50, 0.06, 0.08) + 0.4 * zap_core(total))
    return reverb(drive(mix, 1.6), wet=0.25, tail=0.4)


def cube_knockout():
    """THE CUBE fliegt heraus: gewaltiger Schlag, die Brust platzt (Kristall-Splitter), ein
    Kurzschluss - und THE CUBE saust singend davon. Alles mit großem Hall (Zeitlupe)"""
    total = 2.2
    t = times(total)
    boom = thump(total, 90, 30, 0.35, 0.45)
    hit = drive(crack(total, 0.03, 300) + 0.8 * crack(total, 0.006, 2500), 2.0)
    shards = np.zeros(samples(total))
    for _ in range(24):  # Kristall-Splitter
        at = rng.uniform(0.0, 0.35) ** 1.5
        place(shards, bell(rng.uniform(1600, 4200), 0.5, taus=(0.18, 0.1, 0.06, 0.03)), at, rng.uniform(0.2, 0.6))
    flight = svf(noise(total), glide(600, 3200, 0.5, total=total) * glide(1.0, 0.4, 1.6, total=total),
                 q=3.0, mode="band") * np.clip(t / 0.08, 0, 1) * decay(total, 0.7)
    sing = fm(glide(1320, 990, 1.6, total=total), 2.0, 1.2) * decay(total, 0.9) * np.clip((t - 0.05) / 0.2, 0, 1)
    short = svf(square(np.full(samples(total), 92.0)), 2500.0) * stutter(total, 25, 0.55) * decay(total, 0.5)
    sparks = arcs(total, lambda s: 30 * np.exp(-s / 0.5) + 0.5)
    mix = (1.0 * boom + 0.7 * hit + 0.5 * shards + 0.35 * flight + 0.3 * sing + 0.35 * short
           + 0.35 * sparks + 0.5 * zap_core(total))
    return reverb(mix, wet=0.45, size=1.5, feedback=0.86, tail=1.2)


def weak_hit():
    """Ohne THE CUBE getroffen: hohler Blech-Schlag, der Strom stottert und wird leiser (schwach!)"""
    total = 0.55
    bonk = bell(240, total, ratios=(1.0, 1.93, 3.11, 4.7), gains=(1.0, 0.55, 0.3, 0.15), taus=(0.12, 0.08, 0.05, 0.03))
    sag = svf(square(glide(140, 60, 0.4, total=total)), 1800.0) * stutter(total, 35, 0.5) * decay(total, 0.18)
    mix = (0.8 * bonk + 0.6 * thump(total, 140, 70, 0.05, 0.06) + 0.6 * crack(total, 0.005, 1500) + 0.4 * sag
           + 0.3 * arcs(total, lambda s: 25 * np.exp(-s / 0.15)))
    return reverb(drive(mix, 1.5), wet=0.18, tail=0.3)


def cube_return():
    """0,5 s: der Strahl saugt THE CUBE zurück (immer höher) - KLONK, er rastet ein - 1,1 s lädt sich die
    Energie auf (immer schneller, immer mehr Funken) - dann die Energie-Explosion"""
    pull, charged = 0.5, 1.6
    total = 2.3
    t = times(total)
    beam_on = (t < pull).astype(float)
    p = np.clip(t / pull, 0, 1)
    beam = (fm(glide(300, 1400, pull, total=total, power=2.0), 1.5, 2.0) * (0.3 + 0.7 * p) * beam_on
            + 0.5 * ring(svf(square(np.full(samples(total), 80.0)), 1500.0), 23) * beam_on)
    lock = np.zeros(samples(total))
    place(lock, thump(0.5, 160, 60, 0.05, 0.1), pull, 1.0)
    place(lock, bell(1320, 0.6, taus=(0.4, 0.25, 0.12, 0.06)), pull, 0.5)
    place(lock, crack(0.3, 0.006, 1500), pull, 0.8)
    c = np.clip((t - pull) / (charged - pull), 0, 1)
    c_on = ((t >= pull) & (t < charged)).astype(float)
    charge = (fm(glide(200, 1100, charged - pull, total=total - pull, power=2.0), 2.01, 0.5 + 3.0 * c[samples(pull):])
              * (0.2 + 0.8 * c[samples(pull):] ** 1.5))
    charge = np.concatenate([np.zeros(samples(pull)), charge])[:samples(total)] * c_on
    coil = tesla(np.concatenate([np.full(samples(pull), 90.0), glide(90, 380, charged - pull, total=total - pull)])[:samples(total)],
                 total, jitter=0.2) * c ** 2 * c_on
    sparks = arcs(total, lambda s: 4 + 30 * min(1.0, max(0.0, (s - pull) / (charged - pull))) ** 2) * c_on
    burst = np.zeros(samples(total))
    place(burst, thump(0.7, 80, 32, 0.2, 0.25), charged, 1.0)
    place(burst, crack(0.6, 0.02, 400), charged, 0.8)
    place(burst, zap_core(0.6), charged, 0.7)
    mix = 0.45 * beam + 0.6 * lock + 0.45 * charge + 0.35 * coil + 0.35 * sparks + burst
    return reverb(mix, wet=0.3, size=1.2, tail=0.5)


def heart_heal():
    """Power-up HEART: ein Herz kommt zurück - warmes Bumm-bumm (Herzschlag), dann steigen drei helle,
    glockige Töne auf (C - E - G), mit Glitzern und Hall"""
    total = 1.1
    out = np.zeros(samples(total))
    for at, gain in ((0.0, 1.0), (0.16, 0.75)):  # bumm-bumm (weich, ohne Knack: Sinus mit Anschwellen)
        beat = sine(glide(95, 70, 0.12, total=0.18)) * decay(0.18, 0.05) * np.clip(times(0.18) / 0.008, 0, 1)
        place(out, beat, at, 0.6 * gain)
    for i, freq in enumerate((1046.5, 1318.5, 1568.0)):
        length = 0.7 - 0.1 * i
        bell = (sine(np.full(samples(length), freq)) + 0.35 * sine(np.full(samples(length), freq * 2.01))
                + 0.15 * sine(np.full(samples(length), freq * 3.02)))
        bell *= decay(length, 0.18) * np.clip(times(length) / 0.004, 0, 1)
        place(out, bell, 0.26 + 0.08 * i, 0.45)
    sparkle = svf(noise(0.5), 5000.0, mode="high") * decay(0.5, 0.12) * np.clip(times(0.5) / 0.01, 0, 1)
    place(out, sparkle, 0.28, 0.12)
    return reverb(out, wet=0.25, size=0.8, tail=0.4)


# ---------------------------------------------------------------- Laser (THE CORRUPTOR)

def _beam(seconds, freq, vibrato=0.035, rate=34.0):
    """Ein brennender Laserstrahl: heller, schnell flirrender Ton (zwei leicht verstimmte Sägezähne und
    ein Rechteck eine Oktave tiefer) - klingt nach Science-Fiction"""
    n = samples(seconds)
    f = np.full(n, float(freq)) * (1 + vibrato * np.sin(phase(np.full(n, rate))))
    return 0.5 * saw(f, harmonics=10) + 0.35 * saw(f * 1.012, harmonics=10) + 0.2 * square(f * 0.5, 11)


def laser_charge():
    """Der Laser lädt auf (die Ziel-Linie blinkt weiß): ein Surren, das immer höher, schneller und
    lauter wird - genau so lang wie das Blinken, dann schießt er (laser_fire)"""
    total = 0.3
    t = times(total)
    f = glide(230, 1200, total, power=1.4)
    whine = fm(f, 2.0, 0.8 + 2.2 * t / total)  # wird immer schärfer
    flutter = 0.55 + 0.45 * np.sin(phase(glide(16, 55, total)))  # flattert immer schneller
    body = 0.45 * saw(f * 0.5, harmonics=8)
    return (0.8 * whine * flutter + body) * (0.15 + 0.85 * (t / total) ** 1.3)


def laser_fire():
    """Der Laser schießt: ein scharfes PEW (von ganz hoch nach unten), dann brennt der Strahl - ein
    heller, flirrender Ton mit Brummen und Knistern darunter - und verglüht"""
    total = 0.65
    t = times(total)
    pew = fm(glide(2500, 330, 0.15, total=total, power=0.7), 1.5, 2.2) * decay(total, 0.1)
    on = np.clip((t - 0.04) / 0.08, 0, 1) * np.clip((0.62 - t) / 0.2, 0, 1)  # nach dem PEW brennt er, dann verglüht er
    beam = svf(_beam(total, 520), line([(0, 4500), (0.4, 2600), (total, 900)], total)) * on
    hum = svf(square(np.full(samples(total), 70.0), 25), 800.0) * on
    sizzle = svf(noise(total), 6000.0, mode="high") * (0.4 + 0.6 * stutter(total, 90, 0.5)) * on
    return drive(1.0 * pew + 0.5 * beam + 0.18 * hum + 0.18 * sizzle, 1.8)


def laser_strike():
    """Laser-Regen: ein Strahl schießt von oben herab und schlägt ein - ein kurzes, helles Tsiu, es
    zischt und knistert am Einschlag, der Strahl brennt kurz und verglüht"""
    total = 0.45
    t = times(total)
    tsiu = fm(glide(3600, 620, 0.07, total=total, power=0.6), 1.5, 1.8) * decay(total, 0.05)
    hit = svf(noise(total), 1500.0, mode="high") * decay(total, 0.025)
    on = np.clip(t / 0.01, 0, 1) * np.clip((0.4 - t) / 0.18, 0, 1)
    beam = svf(_beam(total, 700, vibrato=0.04, rate=42.0), 3400.0) * on
    crackle = clicks(total, lambda s: 90 * np.exp(-s / 0.1) + 8, cutoff=3500, length=(0.001, 0.004))
    return drive(0.9 * tsiu + 0.5 * hit + 0.45 * beam + 0.3 * crackle, 1.8)


def minion_shot():
    """SLIMERS MINION schießt eine rote Kugel: ein Piu von oben nach unten, darunter ein glibberiges
    Blubb (er ist aus Schleim) und ein Rückstoß-Wumm - es hallt kurz nach"""
    total = 0.3
    piu = fm(glide(1500, 360, 0.13, total=total, power=0.8), 2.0, 1.7) * decay(total, 0.08)
    blob = gloop(total, 280, 90, 1800, 300, rate=30, tau=0.06)
    puff = svf(noise(total), 1200.0, q=1.2, mode="band") * decay(total, 0.03)
    mix = drive(0.8 * piu + 0.7 * blob + 0.35 * puff + 0.5 * sub(total, 150, 60, 0.05, 0.04), 1.5)
    return room(mix, wet=0.16, size=0.7, tail=0.2)


def minion_boom():
    """SLIMERS MINION ist besiegt: seine Blech-Untertasse scheppert, ein Wumm, der Schleim spritzt
    schmatzend und gurgelnd heraus (Blorp), Tropfen klatschen herum"""
    total = 0.8
    clang = bell(520, total, ratios=(1.0, 2.41, 3.87, 5.93), gains=(1.0, 0.5, 0.3, 0.2),
                 taus=(0.16, 0.1, 0.06, 0.03))
    splat = goo(total, 2600, 300, rate=26, depth=0.5, q=4.5) * decay(total, 0.11)
    gulp = pad(gloop(0.35, 420, 100, 2200, 250, rate=28), total)
    drops = scatter(total, 10, lambda: drop(rng.uniform(500, 1400)), start=0.05, spread=0.14, gain=(0.2, 0.5))
    mix = (0.5 * clang + 0.8 * splat + 0.6 * gulp + 0.6 * crack(total, 0.01, 900)
           + 0.8 * sub(total, 120, 40, 0.07, 0.1) + 0.5 * drops)
    return reverb(drive(mix, 1.6), wet=0.25, size=1.0, feedback=0.8, tail=0.45)


def bomb_throw():
    """THE CORRUPTOR wirft Blitzbomben: ein schneller Wusch (Luft), die Bomben sirren und
    knistern im Flug (sie sind voller Strom)"""
    total = 0.5
    t = times(total)
    swoosh = svf(noise(total), line([(0, 500), (0.15, 2400), (total, 900)], total), q=1.5, mode="band")
    swoosh *= np.sin(np.pi * np.clip(t / 0.35, 0, 1)) ** 2
    hum = fm(glide(700, 1100, total), 1.5, 1.2) * (0.5 + 0.5 * np.sin(phase(np.full(len(t), 22.0))))
    hum *= np.clip(t / 0.05, 0, 1) * np.clip((total - t) / 0.2, 0, 1)
    crackle = clicks(total, 70, cutoff=3200, length=(0.001, 0.004)) * np.clip((total - t) / 0.3, 0, 1)
    return 0.8 * swoosh + 0.3 * hum + 0.35 * crackle


def bolt_bomb():
    """Eine Blitzbombe explodiert: harter elektrischer Knall, Blitze schießen in alle Richtungen
    (Bzzzrt-Stöße), es zischt und knistert noch kurz nach"""
    total = 0.9
    t = times(total)
    bang = crack(total, 0.012, 700) + 0.9 * thump(total, 100, 38, 0.08, 0.12)
    bolts = arcs(total, lambda s: 40 * np.exp(-s / 0.18) + 2, loud=lambda s: np.exp(-s / 0.3))
    hiss = svf(noise(total), 4000.0, mode="high") * decay(total, 0.15)
    crackle = clicks(total, lambda s: 120 * np.exp(-s / 0.15) + 6, cutoff=3000, length=(0.001, 0.005))
    mix = drive(1.0 * bang + 0.6 * zap_core(total) + 0.7 * bolts + 0.3 * hiss + 0.35 * crackle, 2.0)
    return reverb(mix * np.clip((total - t) / 0.25, 0, 1) ** 0.5, wet=0.25, tail=0.5)


# ---------------------------------------------------------------- im ganzen Spiel (nicht nur THE CORRUPTOR)

def _on(x, attack=0.004):
    """weicher Anfang (kein Knacksen)"""
    return x * np.clip(times(len(x) / RATE) / attack, 0, 1)


def _off(x, release=0.1):
    """weiches Ende: klingt in release Sekunden aus (sonst hört man, wie der Ton abgehackt wird)"""
    left = (len(x) - np.arange(len(x))) / RATE
    return x * np.clip(left / release, 0, 1)


# Wie im Kino (so wie die Rettungskapsel): jeder Ton hat mehrere Schichten - vorne ein Knack, dann
# ein Körper, darunter ein tiefer Bass (den spürt man), danach Krümel, Tropfen oder Funken - und er
# klingt in einem Raum aus (Hall). Was dauernd kommt (Springen, Landen, Knöpfe), klingt nur in einem
# kleinen Raum, große Momente (Bosse, Explosionen, Level geschafft) in einer großen Halle.

def room(x, wet=0.16, size=0.6, tail=0.2):
    """kleiner Raum: macht kurze Töne voller, ohne dass sie verschmieren"""
    return reverb(x, wet=wet, size=size, feedback=0.72, tail=tail)


def hall(x, wet=0.3, size=1.3, tail=1.0):
    """große Halle (wie bei der Rettungskapsel und der großen Explosion)"""
    return reverb(x, wet=wet, size=size, feedback=0.85, tail=tail)


def sub(seconds, start=90.0, end=38.0, sweep=0.1, tau=0.15):
    """tiefer Bass-Stoß unter einem Schlag (spürt man mehr, als man ihn hört) - mit der Oktave
    darüber, damit man ihn auch aus kleinen Lautsprechern hört"""
    f = glide(start, end, sweep, total=seconds)
    return _off(_on((sine(f) + 0.3 * sine(2 * f)) * decay(seconds, tau), 0.003), min(0.08, seconds / 4))


def whoosh(seconds, f0, f1, f2, peak=None, q=1.4):
    """Luft saust vorbei: rauscht an und wieder ab, die Höhe wandert f0 -> f1 (am lautesten) -> f2"""
    peak = 0.4 * seconds if peak is None else peak
    t = times(seconds)
    air = svf(noise(seconds), line([(0, f0), (peak, f1), (seconds, f2)], seconds), q=q, mode="band")
    env = np.where(t < peak, (t / peak) ** 2, np.exp(-(t - peak) / max(0.01, (seconds - peak) / 3)))
    return air * env


def goo(seconds, f_from, f_to, rate=26.0, depth=0.45, q=4.5):
    """Glibber: Rauschen durch ein enges Filter, das unruhig zittert und wandert - Schmatzen, Gurgeln"""
    cutoff = glide(f_from, f_to, seconds) * (1 + depth * wobble(seconds, rate))
    return svf(noise(seconds), cutoff, q=q, mode="band")


def gloop(seconds, f_from, f_to, cut_from, cut_to, rate=30.0, tau=None):
    """Glibber-Ton: rutscht in der Höhe, ein enges Filter wandert mit, alles zittert - wie eine große
    Blase im Schleim (nach unten: Blorp, nach oben: Boing)"""
    n = samples(seconds)
    shake = 1 + 0.09 * np.sin(phase(np.full(n, rate)))
    f = glide(f_from, f_to, seconds * 0.6, total=seconds) * shake
    tone = 0.6 * saw(f, harmonics=12) + 0.5 * sine(f)
    tone = svf(tone, glide(cut_from, cut_to, seconds * 0.7, total=seconds), q=2.5, mode="low")
    return _off(_on(tone * decay(seconds, tau or seconds / 3), 0.003), min(0.05, seconds / 4))


def drop(freq):
    """ein Tropfen klatscht: ganz kurzer Ton, der nach oben schnippt (so klingen Tropfen und Blasen)"""
    n = rng.uniform(0.02, 0.04)
    return _on(sine(glide(freq, freq * rng.uniform(1.6, 2.4), n * 0.6, total=n)) * decay(n, n / 3), 0.001)


def chunk(f_range=(700, 2600), size=(0.006, 0.025), q=1.5):
    """ein Brocken oder Kiesel schlägt auf"""
    n = rng.uniform(*size)
    return svf(noise(n), rng.uniform(*f_range), q=q, mode="band") * decay(n, n / 3)


def scatter(seconds, count, make, start=0.0, spread=0.15, gain=(0.3, 1.0)):
    """count kleine Töne (make() macht einen) verstreut ab start - erst dicht, dann immer weniger und
    leiser (Tropfen, Brocken, Splitter)"""
    out = np.zeros(samples(seconds))
    for _ in range(count):
        at = start + rng.exponential(spread)
        if at < seconds - 0.05:
            place(out, make(), at, rng.uniform(*gain) * np.exp(-(at - start) / (2 * spread)))
    return out


def brass(freq, seconds, bright=1800.0, attack=0.03, tau=None):
    """Blechbläser wie im Film: drei leicht verstimmte Sägezähne, beim Anblasen öffnet sich das Filter"""
    n = samples(seconds)
    f = np.full(n, float(freq)) if np.isscalar(freq) else np.asarray(freq, dtype=float)[:n]
    tone = saw(f, 16) + saw(f * 1.006, 16) + 0.7 * saw(f * 0.995, 16)
    cut = line([(0, bright * 0.25), (attack * 3, bright), (seconds, bright * 0.5)], seconds)
    tone = svf(tone, cut, q=1.1) / 2.7
    env = np.clip(times(seconds) / attack, 0, 1) * (decay(seconds, tau) if tau else 1.0)
    return _off(tone * env, min(0.2, seconds / 3))


def timpani(seconds, freq=65.0, tau=0.5):
    """Pauke: tiefer, runder Schlag, das Fell rauscht kurz"""
    n = samples(seconds)
    body = sine(glide(freq * 1.25, freq, 0.08, total=seconds)) + 0.4 * sine(np.full(n, freq * 1.5))
    skin = svf(noise(seconds), 400.0, q=0.8, mode="band") * decay(seconds, 0.04)
    return _off(_on(body * decay(seconds, tau) + 0.5 * skin, 0.002), min(0.15, seconds / 4))


def cymbal_swell(seconds):
    """ein Becken schwillt an (das Rauschen wird lauter und heller) - kurz vor dem großen Moment"""
    t = times(seconds)
    return svf(noise(seconds), line([(0, 3000), (seconds, 8000)], seconds), mode="high") * (t / seconds) ** 3


# ---------------------------------------------------------------- die Töne im Spiel

def jump():
    """Der Stein springt: er drückt sich dumpf ab, ein weiches Hupp nach oben, die Luft saust"""
    total = 0.26
    push = sub(total, 130, 60, 0.05, 0.045)
    hop = sine(glide(200, 470, 0.11, total=total, power=0.8)) * decay(total, 0.07)
    air = whoosh(total, 500, 2400, 1100, peak=0.07, q=1.2)
    return room(_on(0.55 * push + 0.75 * hop + 0.5 * air), wet=0.14, size=0.6, tail=0.14)


def swim():
    """Im Wasser: ein Schwimmzug - das Wasser rauscht dumpf, Blasen steigen blubbernd auf (alles
    gedämpft und hallig wie unter Wasser)"""
    total = 0.45
    stroke = whoosh(total, 250, 900, 300, peak=0.12, q=1.0)
    out = np.zeros(samples(total))
    for at, f0, f1 in ((0.0, 240, 600), (0.08, 360, 800), (0.16, 300, 700)):
        blob = sine(glide(f0, f1, 0.07, total=0.14)) * decay(0.14, 0.035)
        place(out, _on(blob, 0.003), at, 0.6)
    bubbles = scatter(total, 6, lambda: drop(rng.uniform(700, 1500)), start=0.1, spread=0.1, gain=(0.15, 0.35))
    mix = 0.6 * stroke + out + bubbles + 0.35 * sub(total, 90, 55, 0.1, 0.1)
    return reverb(svf(mix, 2500.0), wet=0.28, size=0.9, feedback=0.78, tail=0.3)


def dash():
    """Dash (Rammen): ein Ruck (tiefer Stoß), die Luft reißt auf und saust vorbei, darunter rumpelt
    der Stein"""
    total = 0.5
    kick = sub(total, 110, 45, 0.06, 0.07) + 0.4 * crack(total, 0.006, 600)
    air = whoosh(total, 400, 3000, 500, peak=0.1, q=1.6)
    tear = whoosh(total, 2000, 5500, 2500, peak=0.04, q=0.9)  # (das Aufreißen: hell und kurz)
    rumble_ = svf(noise(total), 160.0) * decay(total, 0.15)
    return room(drive(0.7 * kick + 0.9 * air + 0.3 * tear + 0.6 * rumble_, 1.4), wet=0.18, size=0.8, tail=0.25)


def hurt():
    """Der Stein verliert ein Leben: harter Schlag mit tiefem Bass, ein trauriges Bwoww nach unten,
    das immer dumpfer wird - und nachhallt"""
    total = 0.7
    hit = sub(total, 120, 38, 0.08, 0.14) + 0.6 * crack(total, 0.012, 700)
    ow = saw(glide(540, 150, 0.4, total=total), harmonics=10)
    ow = svf(ow, glide(2400, 300, 0.5, total=total), q=1.3) * decay(total, 0.2)
    return reverb(drive(0.9 * hit + 0.7 * _on(ow), 1.6), wet=0.25, size=1.0, feedback=0.8, tail=0.45)


def block_break():
    """Ein rissiger Block zerbricht: Krachen mit tiefem Bass, der Stein knirscht und birst, Brocken
    prasseln herunter und kullern nach, Staub rieselt - wie in einer Höhle"""
    total = 0.85
    hit = 0.8 * crack(total, 0.012, 500) + sub(total, 95, 35, 0.08, 0.12)
    crunch = svf(noise(total), 1000.0, q=1.0, mode="band") * decay(total, 0.07) * (0.6 + 0.4 * stutter(total, 90, 0.6))
    rubble = scatter(total, 40, lambda: chunk((500, 1800), (0.008, 0.03)), spread=0.12)
    pebbles = scatter(total, 25, lambda: chunk((1800, 4200), (0.003, 0.008), q=2.0), start=0.08, spread=0.2,
                      gain=(0.2, 0.6))
    dust = svf(noise(total), 5000.0, mode="high") * np.clip(times(total) / 0.05, 0, 1) * decay(total, 0.25)
    mix = drive(0.9 * hit + 0.7 * crunch + 0.9 * rubble + 0.45 * pebbles + 0.12 * dust, 1.5)
    return reverb(mix, wet=0.22, size=1.0, feedback=0.78, tail=0.35)


def slime_splat():
    """Ein Schleim zerplatzt: ein nasser, dumpfer Klatsch, es schmatzt und gurgelt (das Filter zittert),
    große Glibber-Blasen machen Blorp, es schmatzt zurück, Tropfen klatschen überall herum"""
    total = 0.85
    out = np.zeros(samples(total))
    impact = sub(total, 115, 40, 0.08, 0.1) + 0.35 * svf(crack(total, 0.012, 250), 2200.0)
    squelch = goo(total, 2300, 260, rate=24, depth=0.5, q=5.0) * decay(total, 0.13)
    place(out, goo(0.3, 700, 2300, rate=38, depth=0.5, q=5.5) * decay(0.3, 0.06), 0.11, 0.65)  # schmatzt zurück
    for at, f0, f1, g in ((0.0, 430, 110, 1.0), (0.06, 300, 85, 0.75), (0.17, 560, 190, 0.45), (0.27, 380, 140, 0.3)):
        place(out, gloop(0.32, f0, f1, 2400, 250, rate=rng.uniform(22, 34)), at, g)
    drops = scatter(total, 16, lambda: drop(rng.uniform(450, 1400)), start=0.06, spread=0.16, gain=(0.25, 0.6))
    patter = svf(clicks(total, lambda s: 70 * np.exp(-s / 0.1) + 2, cutoff=700, length=(0.004, 0.012)), 2600.0)
    mix = drive(0.6 * impact + 1.0 * squelch + 1.0 * out + 0.7 * drops + 0.35 * patter, 1.5)
    return reverb(mix, wet=0.25, size=1.0, feedback=0.8, tail=0.5)


def slider_thud():
    """Ein Gleitstein knallt gegen etwas: gewaltiger, tiefer Stein-Schlag (Bass, den man spürt), es
    knackt und knirscht, Kies rieselt, der Schlag hallt durch die Höhle"""
    total = 0.8
    boom = sub(total, 80, 30, 0.1, 0.18)
    knock = crack(total, 0.01, 350) + 0.5 * svf(noise(total), 250.0, q=1.0, mode="band") * decay(total, 0.06)
    grit = svf(noise(total), 800.0, q=1.0, mode="band") * decay(total, 0.06)
    pebbles = scatter(total, 22, lambda: chunk((900, 3000), (0.004, 0.012)), start=0.03, spread=0.15, gain=(0.2, 0.7))
    mix = drive(1.0 * boom + 0.6 * knock + 0.4 * grit + 0.4 * pebbles, 1.7)
    return reverb(mix, wet=0.25, size=1.1, feedback=0.8, tail=0.45)


def shot_fire():
    """Eine rote Kugel wird geschossen (Shooter, Lord Slimer, Wall Demon): ein Rückstoß-Wumm, ein
    heißes Pschiu, das wegzischt und kurz nachhallt"""
    total = 0.3
    zing = fm(glide(1900, 480, 0.12, total=total, power=0.7), 1.5, 2.2) * decay(total, 0.07)
    puff = svf(noise(total), 2200.0, q=0.9, mode="band") * decay(total, 0.025)
    hiss = whoosh(total, 3000, 5000, 2000, peak=0.03, q=0.8)
    mix = drive(0.8 * zing + 0.4 * puff + 0.6 * sub(total, 160, 60, 0.05, 0.04) + 0.25 * hiss, 1.5)
    return room(mix, wet=0.16, size=0.7, tail=0.2)


def spark_shot():
    """Elektrische Kugeln (lila Kugeln von THE CORRUPTOR, Blitzringe der Mumien-Sphere): ein Wumm und
    ein knisterndes Bzzju, Funken sprühen"""
    total = 0.32
    zing = fm(glide(1400, 360, 0.13, total=total, power=0.8), 1.41, 3.2) * decay(total, 0.08)
    buzz = tesla(glide(300, 140, 0.2, total=total), total, jitter=0.3) * decay(total, 0.07)
    sparks = clicks(total, lambda s: 60 * np.exp(-s / 0.08), cutoff=3000, length=(0.001, 0.004))
    mix = drive(0.7 * zing + 0.5 * buzz + 0.5 * sub(total, 140, 55, 0.05, 0.04) + 0.3 * sparks
                + 0.2 * crack(total, 0.004, 2500), 1.6)
    return room(mix, wet=0.16, size=0.7, tail=0.2)


def leaf_shot():
    """Die Wild Empress wirft ein Rasiermesser-Blatt: ein scharfes Ffftt durch die Luft, die Klinge
    blitzt hell (Schiing)"""
    total = 0.32
    t = times(total)
    swish = whoosh(total, 2500, 6000, 2800, peak=0.09, q=2.2)
    shing = bell(2637, total, ratios=(1.0, 1.51, 2.76), gains=(1.0, 0.5, 0.3), taus=(0.09, 0.06, 0.04))
    whistle = sine(glide(2200, 1400, total)) * np.sin(np.pi * np.clip(t / total, 0, 1)) ** 3
    return room(0.9 * swish + 0.25 * _on(shing, 0.01) + 0.12 * whistle, wet=0.2, size=0.8, tail=0.25)


def crystal_shot():
    """Der Super Crystal schießt Splitter: ein heller Glas-Ping, der wegzischt und glitzernd nachhallt"""
    total = 0.42
    ping = bell(1760, total, taus=(0.14, 0.09, 0.05, 0.03))
    zing = fm(glide(2600, 1100, 0.09, total=total), 2.0, 1.3) * decay(total, 0.05)
    shimmer = svf(noise(total), 7000.0, mode="high") * decay(total, 0.08)
    mix = 0.6 * ping + 0.5 * zing + 0.35 * sub(total, 200, 80, 0.04, 0.03) + 0.12 * shimmer
    return reverb(mix, wet=0.25, size=0.9, feedback=0.8, tail=0.35)


def guard_poof():
    """Ein Waldwächter ist erledigt: ein weicher, tiefer Puff, die Luft saust weg, Blätter
    rascheln davon, Zauber-Töne fallen nach unten und funkeln im Hall nach"""
    total = 0.9
    out = 0.8 * sub(total, 180, 60, 0.06, 0.07) + 0.35 * crack(total, 0.006, 1200)
    out += 0.5 * whoosh(total, 600, 2200, 500, peak=0.04, q=1.0)
    out += 0.4 * svf(noise(total), 3000.0, q=0.8, mode="band") * stutter(total, 70, 0.5) * decay(total, 0.18)
    for i, f in enumerate((1568.0, 1318.5, 1046.5, 784.0)):
        place(out, _off(_on(bell(f, 0.45, taus=(0.22, 0.12, 0.06, 0.03))), 0.15), 0.05 + 0.065 * i, 0.25)
    sparkle = svf(noise(total), 7000.0, mode="high") * decay(total, 0.3) * np.clip(times(total) / 0.05, 0, 1)
    return reverb(out + 0.08 * sparkle, wet=0.3, size=1.1, feedback=0.82, tail=0.6)


def lotus_pop():
    """Ein Lotus (die Seerose) wird gerammt: ein saftiges, nasses Plopp, der Stängel knackt, die Blütenblätter
    flattern raschelnd davon, Wasser tropft von ihm herunter - und ein letztes, trauriges Blubb"""
    total = 0.85
    out = np.zeros(samples(total))
    pop = sine(glide(260, 820, 0.035, total=0.25)) * decay(0.25, 0.04)  # das Plopp (wie ein nasser Korken)
    place(out, _on(pop, 0.001), 0.0, 0.9)
    place(out, svf(crack(0.2, 0.008, 2600), 1800.0, q=1.2, mode="band"), 0.008, 0.55)  # der Stängel knackt
    place(out, goo(0.22, 1800, 500, rate=30, depth=0.45, q=4.0) * decay(0.22, 0.06), 0.01, 0.5)  # saftig
    rustle = svf(noise(0.5), glide(4200, 2200, 0.5), q=1.1, mode="band") * stutter(0.5, 46, 0.45)
    place(out, rustle * decay(0.5, 0.13) * np.clip(times(0.5) / 0.02, 0, 1), 0.02, 0.32)  # Blütenblätter flattern
    drops = scatter(total, 12, lambda: drop(rng.uniform(700, 1700)), start=0.07, spread=0.17, gain=(0.2, 0.5))
    place(out, gloop(0.3, 520, 170, 1600, 300, rate=26), 0.2, 0.42)  # das letzte Blubb (nach unten)
    mix = drive(out + 0.6 * drops + 0.45 * sub(total, 150, 60, 0.05, 0.06), 1.3)
    return reverb(mix, wet=0.24, size=0.9, feedback=0.78, tail=0.45)


def crystal_shatter():
    """Ein Kristall zerspringt: ein Schlag, Glas birst in viele Splitter, kleine Stücke klirren noch
    lange nach"""
    total = 1.0
    shards = scatter(total, 26, lambda: bell(rng.uniform(1800, 4600), 0.35, taus=(0.09, 0.05, 0.03, 0.02)),
                     spread=0.12, gain=(0.3, 0.8))
    tinkle = scatter(total, 14, lambda: bell(rng.uniform(3000, 5500), 0.2, taus=(0.05, 0.03, 0.02, 0.01)),
                     start=0.15, spread=0.2, gain=(0.15, 0.4))
    smash = svf(noise(total), 3000.0, mode="high") * decay(total, 0.06)
    mix = drive(0.45 * shards + 0.3 * tinkle + 0.6 * smash + 0.5 * crack(total, 0.006, 2000)
                + 0.55 * sub(total, 150, 50, 0.05, 0.07), 1.3)
    return reverb(mix, wet=0.3, size=1.1, feedback=0.82, tail=0.6)


def boss_hit():
    """Ein Boss wird gerammt: ein gewaltiger Schlag wie im Film-Trailer - tiefer Bass, harter Knack,
    seine Maschine scheppert und dröhnt durch die Halle"""
    total = 0.9
    clang = bell(240, total, ratios=(1.0, 2.41, 3.87, 5.93), gains=(1.0, 0.5, 0.3, 0.2),
                 taus=(0.3, 0.18, 0.1, 0.06))
    body = svf(noise(total), glide(3000, 200, 0.4, total=total), mode="low") * decay(total, 0.12)
    mix = 1.0 * sub(total, 110, 32, 0.12, 0.22) + 0.8 * crack(total, 0.012, 600) + 0.5 * clang + 0.5 * body
    return hall(drive(mix, 1.8), wet=0.28, size=1.2, tail=0.8)


def bubble_pop():
    """Die Schutzblase eines Bosses platzt: großes Plopp, die Luft entweicht, es britzelt und zischt"""
    total = 0.7
    pop = sine(glide(220, 950, 0.05, total=total)) * decay(total, 0.045)
    release = whoosh(total, 1500, 4500, 1200, peak=0.03, q=0.8)
    hiss = svf(noise(total), 4500.0, mode="high") * decay(total, 0.15)
    crackle = clicks(total, lambda s: 80 * np.exp(-s / 0.14) + 2, cutoff=3000, length=(0.001, 0.004))
    mix = (0.9 * _on(pop, 0.002) + 0.4 * release + 0.35 * hiss + 0.4 * crackle
           + 0.5 * sub(total, 140, 50, 0.05, 0.06))
    return reverb(drive(mix, 1.4), wet=0.25, size=1.0, feedback=0.8, tail=0.45)


def shield_up():
    """Die Schutzblase baut sich wieder auf: ein Summen und Rauschen schwillt an - KLONK, sie rastet hoch
    ein und hallt nach"""
    total = 0.7
    t = times(total)
    rise = np.clip(t / 0.4, 0, 1)
    hum = fm(glide(200, 700, 0.42, total=total, power=1.3), 2.0, 1.2) * rise * np.clip((0.48 - t) / 0.08, 0, 1)
    swell = svf(noise(total), glide(800, 5000, 0.42, total=total), q=1.5, mode="band") * rise ** 2
    swell *= np.clip((0.46 - t) / 0.05, 0, 1)
    out = 0.5 * hum + 0.25 * swell
    place(out, _off(bell(1320, 0.28, taus=(0.16, 0.1, 0.05, 0.03))) + 0.6 * sub(0.28, 160, 70, 0.04, 0.05), 0.42, 0.45)
    return reverb(out, wet=0.25, size=1.0, feedback=0.8, tail=0.4)


def boom_small():
    """Eine Explosion (ein Boss bricht zusammen: es knallt hier und da): Knall, tiefer Bass, Feuer
    rauscht und wird dumpfer, Trümmer fliegen - hallt durch die Halle"""
    total = 0.8
    body = svf(noise(total), glide(5000, 150, 0.5, total=total, power=0.6), mode="low") * decay(total, 0.15) * 1.5
    debris_ = scatter(total, 18, lambda: chunk((1200, 3500), (0.006, 0.02)), start=0.04, spread=0.15, gain=(0.2, 0.7))
    mix = crack(total, 0.014, 600) + 1.0 * sub(total, 90, 30, 0.1, 0.16) + 0.6 * body + 0.35 * debris_
    return reverb(drive(mix, 2.0), wet=0.27, size=1.2, feedback=0.83, tail=0.6)


def powerup():
    """Power-up INVINCIBLE gerammt: Luft wird angesaugt, eine schnelle Tonleiter nach oben (C D E G C),
    oben ein strahlender Bläser-Akkord mit Bass, alles glitzert durch die Halle"""
    total = 1.1
    out = np.zeros(samples(total))
    place(out, whoosh(0.35, 800, 5000, 3000, peak=0.25, q=1.0), 0.0, 0.25)
    for i, f in enumerate((523.3, 587.3, 659.3, 784.0, 1046.5)):
        place(out, _off(_on(fm_bell(f, 0.5)), 0.25), 0.055 * i, 0.4)
    place(out, brass(523.3, 0.7, bright=2600, attack=0.02, tau=0.3), 0.22, 0.2)
    place(out, brass(784.0, 0.7, bright=2600, attack=0.02, tau=0.3), 0.22, 0.12)
    place(out, sub(0.6, 70, 50, 0.1, 0.2), 0.22, 0.35)
    sparkle = svf(noise(0.7), 6500.0, mode="high") * decay(0.7, 0.2)
    place(out, _on(sparkle, 0.01), 0.22, 0.15)
    return hall(out, wet=0.3, size=1.0, tail=0.6)


def splash():
    """Platsch ins Wasser: ein dumpfer Klatsch, das Wasser rauscht, Blasen blubbern hoch, Tropfen
    fallen zurück"""
    total = 0.9
    hit = svf(noise(total), line([(0, 3500), (0.1, 900), (total, 400)], total), q=0.9, mode="band") * decay(total, 0.1)
    bubbles = scatter(total, 8, lambda: drop(rng.uniform(350, 900)), start=0.1, spread=0.15, gain=(0.2, 0.45))
    droplets = scatter(total, 14, lambda: drop(rng.uniform(900, 2000)), start=0.2, spread=0.2, gain=(0.15, 0.4))
    mix = 0.9 * _on(hit, 0.003) + 0.6 * sub(total, 120, 45, 0.07, 0.09) + 0.6 * bubbles + 0.5 * droplets
    return reverb(mix, wet=0.25, size=1.0, feedback=0.8, tail=0.45)


def level_complete():
    """Level geschafft: eine Fanfare wie im Film - Blechbläser (G C E G - großes C), ein Becken schwillt
    an, beim letzten Ton Pauke, Bass und ein voller Akkord, alles glitzert durch die Halle
    (höchstens 2 s - dann kommt die Levelauswahl, game_screen.LEVEL_COMPLETE_DELAY)"""
    total = 1.3
    out = np.zeros(samples(total))
    notes = ((392.0, 0.0, 0.14), (523.3, 0.11, 0.14), (659.3, 0.22, 0.14), (784.0, 0.33, 0.14), (1046.5, 0.45, 0.7))
    for f, at, length in notes:
        place(out, brass(f, length + 0.2, bright=2800, attack=0.012, tau=length * 0.9), at, 0.4)
        place(out, _off(_on(fm_bell(f * 2, 0.4)), 0.2), at, 0.12)
    for f, g in ((523.3, 0.28), (392.0, 0.2), (261.6, 0.22)):  # der Akkord unter dem letzten Ton
        place(out, brass(f, 0.8, bright=1500, attack=0.03, tau=0.45), 0.45, g)
    place(out, timpani(0.3, 98.0, 0.1), 0.33, 0.3)
    place(out, timpani(0.8, 65.4, 0.3), 0.45, 0.6)
    place(out, cymbal_swell(0.45), 0.0, 0.08)
    place(out, svf(noise(0.8), 6500.0, mode="high") * decay(0.8, 0.3), 0.45, 0.1)
    return fade(hall(out, wet=0.32, size=1.2, tail=0.6), fade_out=0.35)


def dizzy():
    """Vom Wüstenschleim getroffen, der Bildschirm kippt: ein schwindliges, schwankendes Wuiii-uuu,
    darunter wabert es tief"""
    total = 1.0
    t = times(total)
    lfo = np.sin(phase(np.full(len(t), 4.5)))
    arc = np.sin(np.pi * np.clip(t / total, 0, 1))
    f = 600 + 230 * lfo - 300 * t / total
    tone = (fm(f, 1.5, 0.9) + 0.6 * fm(f * 1.012, 1.5, 0.9)) * arc ** 0.7
    woo = svf(noise(total), 500 + 300 * lfo, q=3.0, mode="band") * arc
    low = sine(80 + 20 * np.sin(phase(np.full(len(t), 2.25)))) * arc ** 0.8
    return reverb(0.55 * _on(tone, 0.02) + 0.3 * woo + 0.12 * low, wet=0.3, size=1.1, feedback=0.82, tail=0.5)


def swoosh():
    """Ein Waldwächter oder Killer Crystal stößt herab: ein schnelles Wusch, das tiefer wird"""
    total = 0.45
    air = whoosh(total, 900, 4200, 900, peak=0.15, q=1.8)
    low = whoosh(total, 200, 600, 150, peak=0.16, q=1.0)
    return room(0.9 * air + 0.5 * low, wet=0.2, size=0.9, tail=0.25)


def land():
    """Der Stein landet: ein dumpfes Plock mit etwas Bass, Kies knirscht"""
    total = 0.22
    knock = sub(total, 150, 55, 0.04, 0.045) + 0.3 * crack(total, 0.004, 500)
    grit = svf(noise(total), 1200.0, q=1.0, mode="band") * decay(total, 0.025)
    dust = scatter(total, 6, lambda: chunk((1500, 3500), (0.002, 0.006)), start=0.01, spread=0.04, gain=(0.15, 0.4))
    return room(drive(0.9 * knock + 0.3 * grit + 0.3 * dust, 1.4), wet=0.12, size=0.55, tail=0.12)


def wall_bonk():
    """Dash gegen eine Wand (oder etwas, das nicht kaputt geht): Stein kracht auf Stein - KLONK, mit
    Bass, ein paar Krümel fallen"""
    total = 0.5
    clonk = bell(180, total, ratios=(1.0, 2.3, 3.9), gains=(1.0, 0.4, 0.2), taus=(0.12, 0.07, 0.04))
    pebbles = scatter(total, 8, lambda: chunk((1200, 3000), (0.003, 0.01)), start=0.02, spread=0.06, gain=(0.2, 0.5))
    mix = 1.0 * sub(total, 130, 45, 0.06, 0.09) + 0.7 * crack(total, 0.007, 700) + 0.5 * clonk + 0.3 * pebbles
    return room(drive(mix, 1.7), wet=0.2, size=0.9, tail=0.3)


def slime_hop():
    """Ein Schleim hüpft: er klebt am Boden und reißt sich schmatzend los (Schlurp), ein glibberiges,
    zitterndes Boing nach oben, ein paar Tropfen fliegen"""
    total = 0.36
    out = np.zeros(samples(total))
    suck = goo(0.16, 500, 1700, rate=36, depth=0.5, q=5.0) * np.sin(np.pi * np.clip(times(0.16) / 0.16, 0, 1)) ** 1.5
    place(out, suck, 0.0, 0.9)
    place(out, gloop(0.3, 150, 380, 500, 2000, rate=30, tau=0.09), 0.05, 1.0)  # Boing
    place(out, sub(0.2, 95, 60, 0.04, 0.04), 0.04, 0.5)
    drops = scatter(total, 4, lambda: drop(rng.uniform(600, 1300)), start=0.07, spread=0.07, gain=(0.2, 0.45))
    return room(drive(out + drops, 1.3), wet=0.16, size=0.6, tail=0.16)


def shot_pop():
    """Eine Kugel zerplatzt (an einer Wand oder im Dash): Plopp mit etwas Bass, es zischt, Funken"""
    total = 0.22
    pop = sine(glide(700, 170, 0.05, total=total)) * decay(total, 0.035)
    fizz = svf(noise(total), 3500.0, mode="high") * decay(total, 0.04)
    sparks = scatter(total, 5, lambda: chunk((2500, 5000), (0.002, 0.005)), start=0.01, spread=0.05, gain=(0.2, 0.5))
    mix = 0.8 * pop + 0.35 * fizz + 0.3 * sparks + 0.3 * sub(total, 120, 60, 0.04, 0.03)
    return room(_on(mix, 0.002), wet=0.15, size=0.6, tail=0.15)


def stone_scrape():
    """Ein Gleitstein gleitet los: Stein schabt über Stein (wird schneller), er ächzt tief und rumpelt"""
    total = 0.6
    t = times(total)
    grind = svf(noise(total), line([(0, 300), (total, 900)], total), q=2.0, mode="band") * (0.6 + 0.4 * stutter(total, 50, 0.7))
    groan = svf(saw(glide(55, 80, total), harmonics=20), 600.0, q=1.5)
    env = np.clip(t / 0.1, 0, 1) * np.clip((total - t) / 0.2, 0, 1)
    return room((1.0 * grind + 0.35 * svf(noise(total), 120.0) + 0.3 * groan) * env, wet=0.2, size=0.9, tail=0.25)


def game_over():
    """GAME OVER: eine traurige Melodie wie am Ende eines Films (G - Es - C ... tiefes C) mit dunklen
    Bläsern über einem tiefen Brummen, beim letzten Ton eine Pauke - lange verhallend"""
    total = 2.6
    out = np.zeros(samples(total))
    for f, at, length in ((392.0, 0.0, 0.28), (311.1, 0.3, 0.28), (261.6, 0.6, 0.28), (196.0, 0.9, 0.3),
                          (130.8, 1.25, 1.1)):
        n_len = length + 0.3
        f_line = np.full(samples(n_len), f) * (1 - 0.03 * times(n_len) / n_len)  # sackt etwas ab
        place(out, brass(f_line, n_len, bright=1300, attack=0.03, tau=length * 0.9), at, 0.45)
    drone = svf(saw(np.full(samples(2.4), 65.4), 20), 300.0) * np.clip(times(2.4) / 0.6, 0, 1) * decay(2.4, 1.0)
    place(out, drone, 0.0, 0.25)
    place(out, timpani(1.0, 65.4, 0.5), 1.25, 0.7)
    return hall(out, wet=0.33, size=1.3, tail=1.2)


def click():
    """Ein Knopf wird gedrückt: ein kurzes, sattes Klick mit etwas Körper"""
    total = 0.1
    blip = sine(glide(1200, 650, 0.03, total=total)) * decay(total, 0.02)
    tap = svf(noise(total), 2500.0, q=1.0, mode="band") * decay(total, 0.006)
    return room(_on(0.7 * blip + 0.55 * tap + 0.4 * sub(total, 220, 110, 0.03, 0.02), 0.001), wet=0.12, size=0.5,
                tail=0.08)


def tick():
    """Ein anderer Knopf ist ausgewählt: ein ganz kurzes, leises Tick"""
    total = 0.06
    tone = sine(np.full(samples(total), 1900.0)) * decay(total, 0.012)
    tone += 0.3 * sine(np.full(samples(total), 950.0)) * decay(total, 0.015)
    return room(_on(tone, 0.001), wet=0.12, size=0.5, tail=0.07)


def locked():
    """Gesperrt (nein!): zweimal ein tiefes, raues Brummen mit Bass"""
    total = 0.4
    out = np.zeros(samples(total))
    for at in (0.0, 0.15):
        n = samples(0.13)
        buzz = svf(square(np.full(n, 130.0), 15) + 0.5 * saw(np.full(n, 131.5), 15), 1300.0) * decay(0.13, 0.08)
        place(out, _off(_on(buzz, 0.004), 0.04) + 0.6 * sub(0.13, 110, 70, 0.03, 0.05), at, 0.6)
    return room(out, wet=0.16, size=0.7, tail=0.18)


def place_pop():
    """Level-Maker: etwas wird gesetzt - ein weiches Plopp"""
    total = 0.11
    pop = sine(glide(400, 780, 0.04, total=total)) * decay(total, 0.03)
    return room(_on(pop + 0.3 * sub(total, 160, 90, 0.03, 0.02), 0.002), wet=0.12, size=0.5, tail=0.08)


def portal_open():
    """Ein Tor öffnet sich (gleich kommt etwas heraus): ein tiefes Dröhnen schwillt an, ein Wirbel dreht
    sich immer schneller, Luft wird angesaugt, es knistert - dann reißt das Tor mit einem Wumm auf"""
    total = 0.85
    t = times(total)
    grow = np.clip(t / total, 0, 1)
    swirl_ = fm(glide(160, 560, total, power=1.2), 1.5, 1.5 + 2.0 * grow)
    swirl_ *= (0.5 + 0.5 * np.sin(phase(glide(5, 20, total)))) * grow ** 1.5
    air = svf(noise(total), glide(400, 3000, total), q=2.0, mode="band") * grow ** 2
    drone = (sine(np.full(len(t), 55.0)) + 0.4 * sine(np.full(len(t), 110.4))) * grow
    crackle = clicks(total, lambda s: 10 + 60 * s, cutoff=3000, length=(0.001, 0.004)) * grow
    out = np.concatenate([0.45 * swirl_ + 0.35 * air + 0.3 * drone + 0.2 * crackle, np.zeros(samples(0.5))])
    place(out, sine(glide(260, 700, 0.06)) * decay(0.06, 0.02), total - 0.07, 0.5)
    place(out, sub(0.5, 90, 40, 0.06, 0.12), total - 0.07, 0.6)
    return hall(out, wet=0.3, size=1.2, tail=0.6)


def gravity_shift():
    """Die Schwerkraft dreht sich: ein tiefes, gewaltiges Wuuumm, das nach unten und wieder hoch kippt,
    Luft rauscht mit"""
    total = 1.2
    t = times(total)
    env = np.sin(np.pi * np.clip(t / total, 0, 1))
    f = 65 + 50 * np.cos(np.pi * t / total) ** 2
    low = (sine(f) + 0.3 * sine(2 * f)) * env ** 0.6
    wob = fm(f * 3, 0.5, 1.5) * env ** 2
    air = svf(noise(total), 300 + 1500 * env, q=1.5, mode="band") * env ** 2
    return hall(drive(0.9 * low + 0.35 * wob + 0.3 * air, 1.5), wet=0.3, size=1.2, tail=0.7)


def swirl():
    """Der Bildschirm dreht sich (VORTEX, Verdrehen): Wind heult im Kreis, auf und ab, darunter dröhnt
    es tief"""
    total = 1.4
    t = times(total)
    lfo = np.sin(phase(np.full(len(t), 2.0)))
    wind = svf(noise(total), 900 + 700 * lfo, q=3.0, mode="band")
    wind2 = 0.5 * svf(noise(total), 1800 - 900 * lfo, q=4.0, mode="band")
    whistle = 0.18 * sine(600 + 250 * lfo)
    drone = 0.3 * sine(np.full(len(t), 60.0))
    env = np.sin(np.pi * np.clip(t / total, 0, 1)) ** 0.8
    return hall((wind + wind2 + whistle + drone) * env, wet=0.3, size=1.2, tail=0.7)


def ground_slam():
    """SLAM: er schlägt mit voller Wucht auf den Boden - gewaltiger Schlag mit tiefem Bass, Feuer und
    Staub rauschen, Brocken fliegen, der Boden bebt lange nach"""
    total = 1.5
    boom = sub(total, 75, 25, 0.2, 0.4) + 0.8 * crack(total, 0.018, 450)
    body = svf(noise(total), glide(4000, 120, 0.6, total=total, power=0.6), mode="low") * decay(total, 0.3) * 1.5
    rubble = scatter(total, 45, lambda: chunk((400, 2200), (0.008, 0.03)), start=0.03, spread=0.25)
    quake = svf(noise(total), 100.0) * decay(total, 0.6) * 2.0
    return hall(drive(1.0 * boom + 0.6 * body + 0.5 * rubble + 0.8 * quake, 2.0), wet=0.3, size=1.3, tail=1.0)


def shockwave():
    """Schockwellen rollen über den Boden: ein tiefer Schlag, ein Rollen und ein Rauschen, das wegfährt,
    es britzelt"""
    total = 1.1
    t = times(total)
    roll = svf(noise(total), 200.0, q=1.5, mode="band") * decay(total, 0.4) * 1.5
    sweep = whoosh(total, 1800, 2500, 300, peak=0.05, q=1.5)
    zap_ = tesla(np.full(len(t), 90.0), total, jitter=0.3) * decay(total, 0.15)
    mix = 0.9 * roll + 0.6 * sweep + 0.35 * zap_ + 0.5 * sub(total, 70, 32, 0.12, 0.25)
    return hall(drive(mix, 1.7), wet=0.28, size=1.2, tail=0.7)


def overload():
    """ÜBERLADUNG: er lädt sich auf - ein elektrisches Heulen steigt immer höher, ein tiefes Dröhnen und
    ein Becken schwellen an, es knistert immer mehr"""
    total = 1.05
    t = times(total)
    up = t / total
    whine = fm(glide(110, 950, total, power=1.6), 2.0, 1.0 + 3.5 * up) * (0.2 + 0.8 * up)
    coil = tesla(glide(55, 240, total), total, jitter=0.3) * (0.3 + 0.7 * up)
    crackle = clicks(total, lambda s: 10 + 140 * s, cutoff=2500, length=(0.001, 0.005))
    drone = (sine(glide(40, 80, total)) + 0.3 * sine(glide(80, 160, total))) * up
    mix = 0.75 * whine + 0.45 * coil + 0.3 * crackle + 0.22 * drone + 0.15 * cymbal_swell(total)
    return hall(drive(mix, 1.6), wet=0.25, size=1.1, tail=0.5)


def crash():
    """Überhitzt stürzt er ab und knallt auf den Boden: gewaltiger Schlag, Metall scheppert und dröhnt,
    Teile fliegen klirrend herum"""
    total = 1.2
    clang = bell(150, total, ratios=(1.0, 2.41, 3.87, 5.93), gains=(1.0, 0.6, 0.4, 0.25), taus=(0.4, 0.25, 0.12, 0.07))
    parts = scatter(total, 30, lambda: bell(rng.uniform(900, 2600), 0.15, ratios=(1.0, 2.41, 3.87),
                                            gains=(1.0, 0.5, 0.3), taus=(0.05, 0.03, 0.02)),
                    start=0.03, spread=0.2, gain=(0.2, 0.7))
    body = svf(noise(total), glide(3500, 150, 0.5, total=total), mode="low") * decay(total, 0.2)
    mix = (1.0 * sub(total, 90, 30, 0.12, 0.25) + 0.7 * crack(total, 0.014, 600) + 0.5 * clang + 0.35 * parts
           + 0.5 * body)
    return hall(drive(mix, 1.8), wet=0.28, size=1.2, tail=0.8)


def fizzle():
    """Er liegt überhitzt am Boden: der Strom stottert, es zischt und qualmt, tief brummt es aus"""
    total = 1.2
    t = times(total)
    sputter = tesla(np.full(len(t), 110.0), total, jitter=0.4) * stutter(total, 18, 0.4)
    steam = svf(noise(total), 5000.0, mode="high") * (0.3 + 0.3 * np.sin(phase(np.full(len(t), 3.0))))
    hum = 0.4 * (sine(glide(60, 40, total)) + 0.3 * sine(glide(120, 80, total)))
    env = np.clip(t / 0.05, 0, 1) * np.clip((total - t) / 0.5, 0, 1)
    return room((0.6 * sputter + 0.35 * steam + hum) * env, wet=0.22, size=1.0, tail=0.4)


def nova():
    """Der Super Crystal macht den Kristall-Stern: 0,7 s schwillt ein Glitzern an (er funkelt auf,
    config.SUPER_CRYSTAL_NOVA_WARN) - dann bricht ein strahlender Kristall-Akkord los (er schießt),
    mit Bass, und funkelt durch die Halle"""
    warn = 0.7
    total = 1.8
    t = times(total)
    out = np.zeros(len(t))
    place(out, whoosh(warn + 0.05, 1000, 6000, 6000, peak=warn, q=1.0), 0.0, 0.3)
    place(out, cymbal_swell(warn), 0.0, 0.12)
    for i, f in enumerate((1046.5, 1318.5, 1568.0, 2093.0)):  # (leise schon vorher: es funkelt)
        place(out, _off(bell(f, 0.3, taus=(0.12, 0.08, 0.05, 0.03))), 0.12 * (i + 1), 0.08)
    for i, f in enumerate((1046.5, 1318.5, 1568.0, 2093.0)):
        place(out, _off(bell(f, total - warn - 0.04 * i, taus=(0.5, 0.3, 0.15, 0.08)), 0.35), warn + 0.03 * i, 0.3)
    place(out, sub(0.8, 90, 45, 0.1, 0.25), warn, 0.5)
    place(out, crack(0.2, 0.01, 2500), warn, 0.3)
    shimmer = svf(noise(total), 6000.0, mode="high") * np.clip((t - warn) / 0.05, 0, 1) * np.exp(-np.clip(t - warn, 0, None) / 0.45)
    return hall(out + 0.15 * shimmer, wet=0.33, size=1.2, tail=0.8)


def rumble():
    """Gleich kommt etwas vom Himmel (Regen aus Gleitsteinen): ein tiefes, unheimliches Grollen wie
    ferner Donner"""
    total = 1.4
    t = times(total)
    env = np.sin(np.pi * np.clip(t / total, 0, 1)) ** 0.7
    low = svf(noise(total), 100.0) * (0.6 + 0.4 * wobble(total, 6.0)) * 2.4
    thunder = svf(noise(total), 500.0, q=1.5, mode="band") * (0.5 + 0.5 * wobble(total, 3.0)) * 1.1
    deep = 0.3 * sine(np.full(len(t), 42.0))
    return hall(drive((low + thunder + deep) * env, 1.4), wet=0.3, size=1.3, tail=0.8)


def twinkle():
    """Ein Herz erscheint: helle, freundliche Glitzer-Töne über einem warmen Ton, die lange funkeln"""
    total = 0.75
    out = np.zeros(samples(total))
    for i, f in enumerate((1568.0, 2093.0, 2637.0, 3136.0)):
        place(out, _off(_on(bell(f, 0.5, taus=(0.25, 0.14, 0.07, 0.03))), 0.2), 0.055 * i, 0.28)
    soft = np.clip(times(total) / 0.05, 0, 1)
    shimmer = svf(noise(total), 7000.0, mode="high") * decay(total, 0.25) * soft
    warm = sine(np.full(samples(total), 523.3)) * decay(total, 0.3) * soft
    return hall(out + 0.08 * shimmer + 0.15 * warm, wet=0.32, size=1.0, tail=0.6)


def boss_alert():
    """Ein Boss beginnt den Kampf: BRAAAM - zwei gewaltige, tiefe Bläser-Stöße wie im Film-Trailer
    (Grundton, Quinte, Oktave), darunter Pauke und Bass, rau und verzerrt, sie dröhnen lange nach"""
    total = 1.6
    out = np.zeros(samples(total))
    for at, f, length in ((0.0, 55.0, 0.6), (0.36, 51.9, 1.1)):
        horn = (brass(f, length, bright=2200, attack=0.04, tau=length * 0.6)
                + 0.6 * brass(f * 1.5, length, bright=2400, attack=0.04, tau=length * 0.6)
                + 1.0 * brass(f * 2, length, bright=2800, attack=0.04, tau=length * 0.6))
        place(out, horn, at, 0.6)
        place(out, timpani(0.8, 49.0, 0.35), at, 0.45)
        place(out, sub(length, 60, 40, 0.1, length * 0.5), at, 0.3)
    return hall(drive(out, 2.0), wet=0.3, size=1.3, tail=1.2)


SOUNDS = [  # Name, Funktion, wie laut (Spitze 0..1)
    ("slimer_arrive", slimer_arrive, 0.8),
    ("cube_grab", cube_grab, 0.7),
    ("slimer_laugh", slimer_laugh, 0.888),  # (das MWA-HA-HA... genau so laut wie in der Hörprobe B)
    ("transform", transform, 0.85),
    ("zap", zap, 0.7),
    ("emerge_boom", emerge_boom, 1.0),
    ("roar", roar, 0.95),
    ("biome_shift", biome_shift, 0.8),
    ("final_hit", final_hit, 0.95),
    ("death_rumble", death_rumble, 0.85),
    ("blast", blast, 1.0),
    ("aftershock", aftershock, 0.85),
    ("cube_bounce", cube_bounce, 0.6),
    ("cube_collect", cube_collect, 0.75),
    ("chest_crack", chest_crack, 0.75),
    ("cube_knockout", cube_knockout, 0.95),
    ("weak_hit", weak_hit, 0.65),
    ("cube_return", cube_return, 0.85),
    ("cube_release", cube_release, 0.85),
    ("page_turn", page_turn, 0.6),
    ("pod_beep", pod_beep, 0.6),
    ("pod_launch", pod_launch, 0.9),
    ("heart_heal", heart_heal, 0.7),
    ("laser_charge", laser_charge, 0.5),  # (neue immer ans Ende: die Töne davor bleiben genau gleich)
    ("laser_fire", laser_fire, 0.75),
    ("laser_strike", laser_strike, 0.6),
    ("minion_shot", minion_shot, 0.55),
    ("minion_boom", minion_boom, 0.8),
    ("bomb_throw", bomb_throw, 0.55),
    ("bolt_bomb", bolt_bomb, 0.95),
    ("jump", jump, 0.6),
    ("swim", swim, 0.5),
    ("dash", dash, 0.6),
    ("hurt", hurt, 0.85),
    ("block_break", block_break, 0.8),
    ("slime_splat", slime_splat, 0.85),
    ("slider_thud", slider_thud, 0.85),
    ("shot_fire", shot_fire, 0.6),
    ("spark_shot", spark_shot, 0.6),
    ("leaf_shot", leaf_shot, 0.55),
    ("crystal_shot", crystal_shot, 0.55),
    ("guard_poof", guard_poof, 0.7),
    ("crystal_shatter", crystal_shatter, 0.9),
    ("boss_hit", boss_hit, 0.9),
    ("bubble_pop", bubble_pop, 0.75),
    ("shield_up", shield_up, 0.55),
    ("boom_small", boom_small, 0.85),
    ("powerup", powerup, 0.8),
    ("splash", splash, 0.7),
    ("level_complete", level_complete, 1.0),
    ("dizzy", dizzy, 0.95),
    ("swoosh", swoosh, 0.55),
    ("land", land, 0.6),
    ("wall_bonk", wall_bonk, 0.8),
    ("slime_hop", slime_hop, 0.6),
    ("shot_pop", shot_pop, 0.5),
    ("stone_scrape", stone_scrape, 0.6),
    ("game_over", game_over, 1.0),
    ("click", click, 0.72),
    ("tick", tick, 0.42),
    ("locked", locked, 0.75),
    ("place_pop", place_pop, 0.5),
    ("portal_open", portal_open, 0.85),
    ("gravity_shift", gravity_shift, 1.0),
    ("swirl", swirl, 0.65),
    ("ground_slam", ground_slam, 1.0),
    ("shockwave", shockwave, 0.85),
    ("overload", overload, 0.95),
    ("crash", crash, 0.9),
    ("fizzle", fizzle, 0.55),
    ("nova", nova, 0.82),
    ("rumble", rumble, 0.92),
    ("twinkle", twinkle, 0.6),
    ("boss_alert", boss_alert, 1.0),
    ("lotus_pop", lotus_pop, 0.7),  # (ganz am Ende: alle Töne davor bleiben genau gleich)
]


def main():
    print(f"Soundeffekte -> {OUT_DIR}")
    for name, make, peak in SOUNDS:
        save(name, make(), peak)


if __name__ == "__main__":
    main()
