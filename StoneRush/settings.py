"""
Einstellungen (SETTINGS auf dem Titelbildschirm, screens/settings_screen.py): die Sprache und die
Steuerung. Sie gelten für das ganze Gerät (für alle Spieler) und stehen in settings.json - in der
Browser-Version im localStorage des Browsers.

Sprachen: Englisch, Deutsch, Spanisch, Italienisch, Rumänisch und Japanisch (die Texte stehen in
texts.py, übersetzt wird in lang.py).

Steuerung: jede Aktion (nach links, nach rechts, springen, Dash, Pause) hat bis zu SLOTS Tasten.
Eine Taste gehört immer nur zu einer Aktion. ESC ist fest (Pause / zurück) und lässt sich nicht
belegen. Die Touch-Knöpfe auf dem Handy bleiben, wie sie sind.

settings.json:
{
  "language": "de",
  "keys": {"left": [1073741904, 97], "right": [...], "jump": [...], "dash": [...], "pause": [...]}
}
"""
import json
import os
import pygame
import config
import lang

SETTINGS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "settings.json")
BROWSER_KEY = "rockrush_settings"

# (Kürzel, Name in der eigenen Sprache - so findet jeder seine Sprache)
LANGUAGES = [("en", "ENGLISH"), ("de", "DEUTSCH"), ("es", "ESPAÑOL"), ("it", "ITALIANO"),
             ("ro", "ROMÂNĂ"), ("ja", "にほんご")]

# Aktionen (Kürzel, Name auf Englisch - übersetzt wird beim Zeichnen)
ACTIONS = [("left", "MOVE LEFT"), ("right", "MOVE RIGHT"), ("jump", "JUMP"), ("dash", "DASH"),
           ("pause", "PAUSE")]
SLOTS = 3  # so viele Tasten pro Aktion
DEFAULT_KEYS = {
    "left": [pygame.K_LEFT, pygame.K_a],
    "right": [pygame.K_RIGHT, pygame.K_d],
    "jump": [pygame.K_SPACE, pygame.K_UP, pygame.K_w],
    "dash": [pygame.K_LSHIFT, pygame.K_RSHIFT],
    "pause": [pygame.K_p],
}
FIXED_KEYS = (pygame.K_ESCAPE,)  # nicht belegbar (ESC: Pause / zurück / Abbrechen)
# Die Touch-Knöpfe (Handy) melden immer diese Tasten - sie gelten, egal wie die Tastatur belegt ist
TOUCH_KEYS = {"left": pygame.K_LEFT, "right": pygame.K_RIGHT, "jump": pygame.K_SPACE, "dash": pygame.K_LSHIFT}

# Kurze Namen für Tasten (sonst der Name von pygame in Großbuchstaben)
KEY_NAMES = {
    pygame.K_LEFT: "LEFT", pygame.K_RIGHT: "RIGHT", pygame.K_UP: "UP", pygame.K_DOWN: "DOWN",
    pygame.K_SPACE: "SPACE", pygame.K_LSHIFT: "L-SHIFT", pygame.K_RSHIFT: "R-SHIFT",
    pygame.K_LCTRL: "L-CTRL", pygame.K_RCTRL: "R-CTRL", pygame.K_LALT: "L-ALT", pygame.K_RALT: "R-ALT",
    pygame.K_RETURN: "ENTER", pygame.K_KP_ENTER: "ENTER", pygame.K_BACKSPACE: "BACKSPACE",
    pygame.K_TAB: "TAB", pygame.K_CAPSLOCK: "CAPS", pygame.K_DELETE: "DEL", pygame.K_INSERT: "INS",
    pygame.K_HOME: "HOME", pygame.K_END: "END", pygame.K_PAGEUP: "PG UP", pygame.K_PAGEDOWN: "PG DOWN",
}


def key_name(key):
    """Name der Taste zum Anzeigen (z.B. "SPACE", "A", "L-SHIFT")"""
    if key in KEY_NAMES:
        return KEY_NAMES[key]
    try:
        name = pygame.key.name(key)
    except pygame.error:
        name = ""
    return name.upper() if name else f"KEY {key}"


def _browser_storage():
    """localStorage des Browsers (nur in der Web-Version), sonst None"""
    if not config.IS_WEB:
        return None
    try:
        import platform  # in der Web-Version (pygbag) kommt man hierüber an den Browser
        return platform.window.localStorage
    except Exception:
        return None


class Settings:
    """Sprache und Tasten. Ändern -> save() schreibt sie gleich weg."""

    def __init__(self, path=None):
        self.path = path or SETTINGS_PATH
        self.language = "en"
        self.keys = {action: list(keys) for action, keys in DEFAULT_KEYS.items()}
        self.load()

    # ------------------------------------------------------------ Laden / Speichern

    def load(self):
        try:
            data = json.loads(self._read_text())
        except (OSError, ValueError, TypeError):
            data = {}  # noch keine Einstellungen (oder kaputt): alles wie am Anfang
        self.from_dict(data if isinstance(data, dict) else {})
        lang.set_language(self.language)

    def from_dict(self, data):
        codes = [code for code, _ in LANGUAGES]
        self.language = data.get("language") if data.get("language") in codes else "en"
        keys = data.get("keys")
        if isinstance(keys, dict):
            taken = set()
            for action, _ in ACTIONS:
                values = keys.get(action)
                if not isinstance(values, list):
                    continue  # (fehlt: Standard-Tasten)
                clean = []
                for value in values[:SLOTS]:
                    if isinstance(value, int) and value not in taken and value not in FIXED_KEYS:
                        clean.append(value)
                        taken.add(value)
                self.keys[action] = clean
            # Standard-Tasten der fehlenden Aktionen dürfen keine schon belegte Taste doppelt haben
            for action, _ in ACTIONS:
                if not isinstance(keys.get(action), list):
                    self.keys[action] = [k for k in DEFAULT_KEYS[action] if k not in taken]
                    taken.update(self.keys[action])

    def to_dict(self):
        return {"language": self.language, "keys": {action: list(self.keys[action]) for action, _ in ACTIONS}}

    def save(self):
        try:
            self._write_text(json.dumps(self.to_dict(), indent=2))
        except OSError as e:
            print(f"[WARNUNG] Einstellungen konnten nicht gespeichert werden: {e}")

    def _read_text(self):
        storage = _browser_storage()
        if storage is not None:
            text = storage.getItem(BROWSER_KEY)
            if not text:
                raise ValueError("noch keine Einstellungen im Browser")
            return str(text)
        with open(self.path, "r", encoding="utf-8") as f:
            return f.read()

    def _write_text(self, text):
        storage = _browser_storage()
        if storage is not None:
            storage.setItem(BROWSER_KEY, text)
            return
        with open(self.path, "w", encoding="utf-8") as f:
            f.write(text)

    # ------------------------------------------------------------ Sprache

    def set_language(self, code):
        if code == self.language or code not in [c for c, _ in LANGUAGES]:
            return
        self.language = code
        lang.set_language(code)
        self.save()

    # ------------------------------------------------------------ Tasten

    def keys_for(self, action):
        return self.keys.get(action, [])

    def set_key(self, action, slot, key):
        """Taste key auf Platz slot der Aktion legen - woanders wird sie dafür frei. False: geht nicht (ESC)"""
        if key in FIXED_KEYS or action not in self.keys:
            return False
        for other in self.keys.values():
            if key in other:
                other.remove(key)
        keys = self.keys[action]
        if slot < len(keys):
            keys[slot] = key
        else:
            keys.append(key)
        del keys[SLOTS:]
        self.save()
        return True

    def clear_key(self, action, slot):
        keys = self.keys.get(action, [])
        if slot < len(keys):
            del keys[slot]
            self.save()

    def reset_keys(self):
        self.keys = {action: list(keys) for action, keys in DEFAULT_KEYS.items()}
        self.save()

    def is_default_keys(self):
        return all(self.keys[action] == DEFAULT_KEYS[action] for action, _ in ACTIONS)

    def pressed(self, keys, action):
        """Ist eine Taste der Aktion gedrückt? keys: wie pygame.key.get_pressed() - oder Tastatur + Touch
        (systems/touch_controls.py): dann zählt die Tastatur nach dieser Belegung, der Touch-Knopf immer"""
        touch = getattr(keys, "_touch_keys", None)
        if touch is not None:
            if TOUCH_KEYS.get(action) in touch:
                return True
            keys = keys._keys
        for key in self.keys.get(action, []):
            try:
                if keys[key]:
                    return True
            except (IndexError, KeyError):
                pass
        return False

    def is_key(self, key, action):
        """Gehört diese Taste (KEYDOWN) zur Aktion?"""
        return key in self.keys.get(action, [])


_current = []


def current():
    """Die Einstellungen dieses Geräts (beim ersten Aufruf geladen)"""
    if not _current:
        _current.append(Settings())
    return _current[0]


def use(settings):
    """Andere Einstellungen benutzen (Tests: mit einer eigenen Datei)"""
    _current[:] = [settings]
    lang.set_language(settings.language)
