"""
Spielfortschritt: welche Level freigeschaltet und abgeschlossen sind.
Wird in save.json gespeichert und bleibt auch nach Game Over und Neustart erhalten.
"""
import json
import os
import config

SAVE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "save.json")


class Progress:
    """Freigeschaltete und abgeschlossene Level"""

    def __init__(self, path=SAVE_PATH):
        self.path = path
        self.unlocked_level = 1  # höchstes freigeschaltetes Level
        self.completed = set()
        self.load()

    def load(self):
        """Fortschritt laden (fehlt die Datei oder ist sie kaputt -> von vorne)"""
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                data = json.load(f)
            unlocked = int(data.get("unlocked_level", 1))
            self.unlocked_level = max(1, min(config.LEVEL_COUNT, unlocked))
            self.completed = {int(n) for n in data.get("completed", [])
                              if 1 <= int(n) <= config.LEVEL_COUNT}
        except (OSError, ValueError, TypeError, AttributeError):
            self.unlocked_level = 1
            self.completed = set()

    def save(self):
        data = {"unlocked_level": self.unlocked_level, "completed": sorted(self.completed)}
        try:
            with open(self.path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
        except OSError as e:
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
