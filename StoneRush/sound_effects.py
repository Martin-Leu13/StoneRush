"""
Soundeffekte (bisher: die Cutscene von THE CORRUPTOR, entities/corruptor.py).

Die Töne liegen in assets/sounds/ - ausgerechnet von make_sounds.py (nur am PC, braucht numpy).
Am PC spielt pygame sie ab (.wav). Im Browser spielt sie die Webseite ab (.ogg, beim Bauen
umgewandelt - window.rockrushMusic.effect, siehe build_web.py): wie bei der Musik käme pygame dort
oft zu spät.

    play(name)        einmal abspielen (limit: höchstens so viele gleichzeitig)
    preload(names)    schon laden (dann kommt der erste Ton pünktlich)
    stop_all()        alle aus (neues Level, Neustart, anderer Bildschirm)
    set_paused(on)    Pause-Menü: anhalten / weiterspielen

Gibt es keinen Ton (kein Lautsprecher, Tests ohne Mixer), passiert einfach nichts.
"""
import os
import pygame
import config

SOUND_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "sounds")
VOLUME = 0.8  # alle Soundeffekte zusammen (die Musik ist sehr laut abgemischt)
CHANNELS = 16  # so viele Töne können am PC gleichzeitig laufen

_sounds = {}  # Name -> pygame.mixer.Sound (None: fehlt / geht nicht)
_paused = False
_web = None  # Browser: window.rockrushMusic (False: gibt es nicht - dann pygame)
played = []  # die zuletzt gespielten Töne (Namen) - zum Testen


def sound_path(name):
    """Datei des Tons: im Browser die kleinere .ogg (falls da), sonst die .wav"""
    wav = os.path.join(SOUND_DIR, name + ".wav")
    ogg = os.path.join(SOUND_DIR, name + ".ogg")
    return ogg if os.path.exists(ogg) else wav


def _web_player():
    """Der Ton-Spieler der Webseite - oder False (am PC, oder die Webseite hat ihn nicht)"""
    global _web
    if _web is None:
        _web = False
        if config.IS_WEB:
            try:
                import platform
                player = platform.window.rockrushMusic
                if str(player.effectsReady()) == "yes":
                    _web = player
            except Exception as e:
                print(f"[INFO] Soundeffekte über pygame statt über den Browser: {e}")
    return _web


def _web_failed(e):
    global _web
    print(f"[WARNUNG] Browser-Soundeffekte gehen nicht, nehme pygame: {e}")
    _web = False


def _load(name):
    if name in _sounds:
        return _sounds[name]
    if not pygame.mixer.get_init():
        return None  # (noch) kein Ton - später nochmal versuchen
    sound = None
    try:
        if pygame.mixer.get_num_channels() < CHANNELS:
            pygame.mixer.set_num_channels(CHANNELS)
        sound = pygame.mixer.Sound(sound_path(name))
    except (pygame.error, OSError) as e:
        print(f"[WARNUNG] Soundeffekt {name} geht nicht: {e}")
    _sounds[name] = sound
    return sound


def preload(names):
    web = _web_player()
    for name in names:
        if web:
            try:
                web.preloadEffect(sound_path(name))
                continue
            except Exception as e:
                _web_failed(e)
        _load(name)


def play(name, volume=1.0, limit=None):
    """Ton einmal abspielen. volume 0..1; limit: läuft er schon so oft, kommt keiner mehr dazu"""
    played.append(name)
    del played[:-60]
    volume = max(0.0, min(1.0, volume)) * VOLUME
    web = _web_player()
    if web:
        try:
            web.effect(sound_path(name), volume, limit or 0)
            return
        except Exception as e:
            _web_failed(e)
    sound = _load(name)
    if sound is None:
        return
    try:
        if limit is not None and sound.get_num_channels() >= limit:
            return
        channel = sound.play()
        if channel is not None:
            channel.set_volume(volume)
    except pygame.error:
        pass


def stop_all():
    global _paused
    _paused = False
    web = _web_player()
    if web:
        try:
            web.stopEffects()
            return
        except Exception as e:
            _web_failed(e)
    if not pygame.mixer.get_init():
        return
    for sound in _sounds.values():
        if sound is not None:
            sound.stop()
    pygame.mixer.unpause()


def set_paused(on):
    """Pause-Menü auf (on=True) / zu - darf jedes Bild aufgerufen werden"""
    global _paused
    on = bool(on)
    if on == _paused:
        return
    _paused = on
    web = _web_player()
    if web:
        try:
            web.pauseEffects(on)
            return
        except Exception as e:
            _web_failed(e)
    if pygame.mixer.get_init():
        if on:
            pygame.mixer.pause()  # nur die Soundeffekte - die Musik läuft weiter
        else:
            pygame.mixer.unpause()
