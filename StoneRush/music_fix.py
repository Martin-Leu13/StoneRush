"""
Musik ohne Knacken und ohne lange Pause wiederholen.

Fängt ein Stück nicht leise an (z.B. W2.wav: das erste Sample ist schon bei -57 %), springt
der Lautsprecher beim Start und bei JEDEM Wiederholen der Schleife schlagartig von 0 dorthin -
das hört man als Knacken. Hier werden dann die ersten (bzw. letzten) 3 Millisekunden ganz weich
ein- (bzw. aus-)geblendet. Das hört man nicht, das Knacken ist aber weg.

Hat ein Stück am Ende lange Stille (editor.wav: 12,8 s Musik, dann 38 s nichts), wird die Stille
abgeschnitten - sonst wäre beim Wiederholen eine lange Pause, und es klingt, als käme nichts mehr.

Martins .wav-Dateien bleiben dabei unverändert:
- am PC spielt pygame eine korrigierte Kopie im Speicher ab (loop_safe)
- für den Browser macht build_web.py die .ogg-Dateien gleich aus der korrigierten Fassung
  (diese Datei kommt nicht mit in die Web-Version: das Modul wave gibt es dort nicht)
"""
import array
import io
import math
import sys
import wave

FADE_SECONDS = 0.003  # so lange wird ein- bzw. ausgeblendet
QUIET = 0.01  # leiser als 1 % gilt als "fängt leise an" (dann bleibt alles, wie es ist)
SILENCE = 2  # so leise (von 32768) ist digitale Stille
LONG_SILENCE = 0.5  # s: so lange Stille am Ende wird abgeschnitten (kürzere bleibt, wie sie ist)

_cache = {}  # Pfad -> korrigierte WAV-Datei als Bytes (oder None, wenn nichts zu tun ist)


def _fade(samples, channels, rate):
    """Anfang/Ende von 16-Bit-Samples (alle Kanäle abwechselnd) weich machen. True, wenn geändert."""
    frames = len(samples) // channels
    n = min(frames // 2, max(1, int(rate * FADE_SECONDS)))
    limit = QUIET * 32768
    changed = False
    if any(abs(samples[c]) > limit for c in range(channels)):
        for i in range(n):
            factor = (1 - math.cos(math.pi * i / n)) / 2  # 0 ... 1, weich (Kosinus)
            for c in range(channels):
                samples[i * channels + c] = int(samples[i * channels + c] * factor)
        changed = True
    last = (frames - 1) * channels
    if any(abs(samples[last + c]) > limit for c in range(channels)):
        for i in range(n):
            factor = (1 - math.cos(math.pi * i / n)) / 2
            frame = frames - 1 - i
            for c in range(channels):
                samples[frame * channels + c] = int(samples[frame * channels + c] * factor)
        changed = True
    return changed


def _sound_end(samples, channels, rate):
    """Wie viele Samples bleiben: alles bis zum letzten Ton - nur wenn danach lange Stille kommt
    (LONG_SILENCE), sonst alle. Gesucht wird in Blöcken (max/min sind schnell), dann genau."""
    end = len(samples)
    block = max(channels, rate // 10 * channels)
    while end > 0:
        part = samples[max(0, end - block):end]
        if max(part) > SILENCE or min(part) < -SILENCE:
            break
        end -= block
    end = max(0, end)
    frame = end // channels - 1
    while frame >= 0 and all(-SILENCE <= samples[frame * channels + c] <= SILENCE for c in range(channels)):
        frame -= 1
    keep = (frame + 1) * channels
    if keep <= 0 or (len(samples) - keep) / channels < LONG_SILENCE * rate:
        return len(samples)
    return keep


def _fixed_wav_bytes(path):
    """Korrigierte WAV-Datei als Bytes - oder None, wenn das Stück schon leise anfängt und aufhört
    und keine lange Stille am Ende hat (oder keine normale 16-Bit-WAV ist)"""
    if path in _cache:
        return _cache[path]
    result = None
    try:
        with wave.open(path, "rb") as source:
            params = source.getparams()
            data = source.readframes(params.nframes)
        if params.sampwidth == 2:
            samples = array.array("h")
            samples.frombytes(data)
            if sys.byteorder == "big":
                samples.byteswap()  # WAV ist immer "little endian"
            keep = _sound_end(samples, params.nchannels, params.framerate)
            trimmed = keep < len(samples)
            if trimmed:
                del samples[keep:]  # lange Stille am Ende weg
            if _fade(samples, params.nchannels, params.framerate) or trimmed:
                if sys.byteorder == "big":
                    samples.byteswap()
                buffer = io.BytesIO()
                with wave.open(buffer, "wb") as target:
                    target.setparams(params)
                    target.writeframes(samples.tobytes())
                result = buffer.getvalue()
    except (OSError, EOFError, wave.Error) as e:
        print(f"[WARNUNG] {path}: konnte Anfang/Ende nicht prüfen ({e})")
    _cache[path] = result
    return result


def loop_safe(path):
    """Was pygame.mixer.music.load bekommen soll: der Pfad selbst oder (wenn die WAV nicht leise
    anfängt/aufhört) eine korrigierte Kopie im Speicher. Nur .wav wird geprüft - die .ogg der
    Browser-Version sind schon korrigiert."""
    if not str(path).lower().endswith(".wav"):
        return path
    data = _fixed_wav_bytes(path)
    return path if data is None else io.BytesIO(data)
