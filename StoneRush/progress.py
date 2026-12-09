"""
Spielfortschritt: welche Level freigeschaltet und abgeschlossen sind.
Wird in save.json gespeichert und bleibt auch nach Game Over und Neustart erhalten.
In der Browser-Version steht er stattdessen im localStorage des Browsers.
"""
import json
import os
import config

SAVE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "save.json")
BROWSER_SAVE_KEY = "stonerush_save"


def _browser_storage():
    """localStorage des Browsers (nur in der Web-Version), sonst None"""
    if not config.IS_WEB:
        return None
    try:
        import platform  # in der Web-Version (pygbag) kommt man hierüber an den Browser
        return platform.window.localStorage
    except Exception:
        return None


class Progress:
    """Freigeschaltete und abgeschlossene Level"""

    def __init__(self, path=SAVE_PATH):
        self.path = path
        self.unlocked_level = 1  # höchstes freigeschaltetes Level
        self.completed = set()
        self.load()

    def _read_text(self):
        storage = _browser_storage()
        if storage is not None:
            text = storage.getItem(BROWSER_SAVE_KEY)
            if not text:
                raise ValueError("noch kein Spielstand im Browser")
            return str(text)
        with open(self.path, "r", encoding="utf-8") as f:
            return f.read()

    def _write_text(self, text):
        storage = _browser_storage()
        if storage is not None:
            storage.setItem(BROWSER_SAVE_KEY, text)
            return
        with open(self.path, "w", encoding="utf-8") as f:
            f.write(text)

    def load(self):
        """Fortschritt laden (fehlt die Datei oder ist sie kaputt -> von vorne)"""
        try:
            data = json.loads(self._read_text())
            unlocked = int(data.get("unlocked_level", 1))
            self.unlocked_level = max(1, min(config.LEVEL_COUNT, unlocked))
            self.completed = {int(n) for n in data.get("completed", [])
                              if 1 <= int(n) <= config.LEVEL_COUNT}
            # Ein geschafftes Level schaltet das nächste frei - auch wenn es das nächste damals
            # noch nicht gab (z.B. Welt 2, wenn der Boss in Level 10 schon besiegt ist)
            for n in self.completed:
                if n < config.LEVEL_COUNT:
                    self.unlocked_level = max(self.unlocked_level, n + 1)
        except Exception:
            self.unlocked_level = 1
            self.completed = set()

    def save(self):
        data = {"unlocked_level": self.unlocked_level, "completed": sorted(self.completed)}
        try:
            self._write_text(json.dumps(data, indent=2))
        except Exception as e:
            print(f"[WARNUNG] Fortschritt konnte nicht gespeichert werden: {e}")

    def is_unlocked(self, level_number):
        return 1 <= level_number <= self.unlocked_level

    def is_completed(self, level_number):
        return level_number in self.completed

    def complete_level(self, level_number):
        """Level als geschafft markieren und das nächste freischalten"""
        self.completed.add(level_number)
        if level_number < config.LEVEL_COUNT:
            self.unlocked_level = max(self.unlocked_level, level_number + 1)
        self.save()
