"""
Musik ohne Knacken wiederholen.

Fängt ein Stück nicht leise an (z.B. forest.wav: das erste Sample ist schon bei -57 %), springt
der Lautsprecher beim Start und bei JEDEM Wiederholen der Schleife schlagartig von 0 dorthin -
das hört man als Knacken. Hier werden dann die ersten (bzw. letzten) 3 Millisekunden ganz weich
ein- (bzw. aus-)geblendet. Das hört man nicht, das Knacken ist aber weg.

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


def _fixed_wav_bytes(path):
    """Korrigierte WAV-Datei als Bytes - oder None, wenn das Stück schon leise anfängt und aufhört
    (oder keine normale 16-Bit-WAV ist)"""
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
            if _fade(samples, params.nchannels, params.framerate):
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
