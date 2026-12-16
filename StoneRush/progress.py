"""
Spielfortschritt: welche Level freigeschaltet und abgeschlossen sind, welche Bosse besiegt sind
und welchen Skin / welche Dash-Spur man gewählt hat (skins.py). Dazu Geschenk-Codes für den Skin
VEXTAIL (gifts.py: "gift_codes", bei Martin auch "gifts_given" - wie viele er verschenkt hat).
Jeder Spieler hat seinen eigenen (profiles.py: alle stehen in profiles.json). Ohne Profil steht er
wie früher in save.json - in der Browser-Version jeweils im localStorage des Browsers. Er bleibt
auch nach Game Over und Neustart erhalten.

Freigeschaltet wird nur der Reihe nach: Level 1 ist immer offen, jedes geschaffte Level schaltet
das nächste frei. Überspringen geht nicht - auch nicht mit einem Spielstand, in dem mehr Level als
freigeschaltet eingetragen sind (es zählen nur die wirklich geschafften Level).
"""
import json
import os
import config
import gifts
from world.biome import BIOMES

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

    def __init__(self, path=SAVE_PATH, profiles=None, name=None):
        self.path = path
        self.profiles = profiles  # Profiles (profiles.py): dann steht der Spielstand dort beim Spieler name
        self.name = name
        self.unlocked_level = 1  # höchstes freigeschaltetes Level
        self.completed = set()
        self.bosses = set()  # besiegte Bosse ("slimer", "empress", "demon", "sphere")
        self.skin = "standard"  # gewählter Skin und gewählte Dash-Spur (skins.py)
        self.trail = "standard"
        self.gift_codes = []  # eingelöste Geschenk-Codes (gifts.py)
        self.gifts_given = 0  # nur Martin: so viele Codes hat er schon verschenkt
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
            if self.profiles is not None:
                data = self.profiles.progress_data(self.name)
            else:
                data = json.loads(self._read_text())
            # "unlocked_level" aus der Datei zählt nicht (siehe oben) - nur die geschafften Level
            self.completed = {int(n) for n in data.get("completed", [])
                              if 1 <= int(n) <= config.LEVEL_COUNT}
            self._unlock_in_order()
            self.bosses = {str(b) for b in data.get("bosses", [])}
            self.skin = str(data.get("skin", "standard"))
            self.trail = str(data.get("trail", "standard"))
            self.gift_codes = [gifts.clean(c) for c in data.get("gift_codes", []) if gifts.is_valid(c)]
            self.gifts_given = max(0, int(data.get("gifts_given", 0)))
        except Exception:
            self.unlocked_level = 1
            self.completed = set()
            self.bosses = set()
            self.skin = self.trail = "standard"
            self.gift_codes = []
            self.gifts_given = 0
        gifts.claim(self)  # Martins Spieler auf seinem PC: sein eigener VEXTAIL-Code

    def _unlock_in_order(self):
        """Ab Level 1 der Reihe nach: jedes geschaffte Level schaltet das nächste frei - auch wenn
        es das nächste damals noch nicht gab (z.B. Welt 2, wenn der Boss in Level 10 schon besiegt
        ist). Ein "geschafftes" Level hinter einer Lücke war übersprungen und zählt nicht."""
        level = 1
        while level in self.completed and level < config.LEVEL_COUNT:
            level += 1
        self.unlocked_level = level
        self.completed = {n for n in self.completed if n <= level}

    def to_dict(self):
        data = {"unlocked_level": self.unlocked_level, "completed": sorted(self.completed),
                "bosses": sorted(self.bosses), "skin": self.skin, "trail": self.trail}
        if self.gift_codes:
            data["gift_codes"] = list(self.gift_codes)
        if self.gifts_given:
            data["gifts_given"] = self.gifts_given
        return data

    def save(self):
        data = self.to_dict()
        if self.profiles is not None:
            self.profiles.store_progress(self.name, data)  # (speichert profiles.json)
            return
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
        self._unlock_in_order()
        self.save()

    def defeat_boss(self, boss_id):
        """Boss besiegt (schaltet Skins und Dash-Spuren frei, siehe skins.py)"""
        if boss_id not in self.bosses:
            self.bosses.add(boss_id)
            self.save()

    def has_defeated(self, boss_id):
        """Ist dieser Boss besiegt? Auch, wenn das letzte Level seiner Welt geschafft ist (dort ist
        er der Boss) - so zählen auch Bosse, die vor dem Skin-Menü besiegt wurden."""
        if boss_id in self.bosses:
            return True
        for world, biome in enumerate(BIOMES, start=1):
            if biome["boss"] == boss_id and world * config.LEVELS_PER_WORLD in self.completed:
                return True
        return False

    def choose_look(self, skin=None, trail=None):
        """Skin / Dash-Spur gewählt (im Skin-Menü) - wird gleich gespeichert"""
        if skin is not None:
            self.skin = skin
        if trail is not None:
            self.trail = trail
        self.save()
