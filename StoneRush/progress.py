"""
Spielfortschritt: welche Level freigeschaltet und abgeschlossen sind, welche Bosse besiegt sind
und welchen Skin / welche Dash-Spur man gewählt hat (skins.py). Bei Martin steht dazu "owner": er
ist der Besitzer des Spiels und verschenkt den Skin VEXTAIL (gifts.py).
Dazu wird mitgezählt, wie oft man gestorben ist ("deaths": 100 -> Skin FAILURE) und wie oft man auf
gesperrte Level geklickt hat ("locked_clicks": 100 -> Spur WRONG LEVEL). "seen": die Skins und Spuren,
die man im Skin-Menü schon angeschaut hat - alles andere Freigeschaltete ist NEU (roter Punkt).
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
import skins
from world.biome import BIOMES

SAVE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "save.json")
BROWSER_SAVE_KEY = "stonerush_save"


def _number(value):
    """Zähler aus dem Spielstand (Kaputtes zählt als 0 - der Rest des Spielstands bleibt)"""
    try:
        return max(0, int(value))
    except (TypeError, ValueError):
        return 0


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
        self.bosses = set()  # besiegte Bosse ("slimer", "empress", "demon", "sphere", "crystal")
        self.skin = "standard"  # gewählter Skin und gewählte Dash-Spur (skins.py)
        self.trail = "standard"
        self.owner = False  # Martin, der Besitzer des Spiels (gifts.py)
        self.deaths = 0  # so oft gestorben (in normalen Leveln)
        self.locked_clicks = 0  # so oft auf gesperrte Level geklickt
        self.seen = set()  # schon angeschaute Skins und Spuren ("skin:mossy", siehe skins.key)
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
            self.owner = bool(data.get("owner", False))
            self.deaths = _number(data.get("deaths", 0))
            self.locked_clicks = _number(data.get("locked_clicks", 0))
            seen = data.get("seen")
            self.seen = {str(k) for k in seen} if isinstance(seen, list) else None
        except Exception:
            self.unlocked_level = 1
            self.completed = set()
            self.bosses = set()
            self.skin = self.trail = "standard"
            self.owner = False
            self.deaths = self.locked_clicks = 0
            self.seen = None
        gifts.claim(self)  # Martins Spieler auf seinem PC wird der Besitzer
        if self.seen is None:  # Spielstand von früher: was man da schon hatte, ist nicht neu
            self.seen = skins.unlocked_keys(self)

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
        if self.owner:
            data["owner"] = True
        data["deaths"] = self.deaths
        data["locked_clicks"] = self.locked_clicks
        if self.seen is not None:  # (beim Laden noch nicht fertig, siehe load)
            data["seen"] = sorted(self.seen)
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
        if boss_id == "corruptor":  # der Endboss: im Level FINAL
            return config.FINAL_LEVEL in self.completed
        for world, biome in enumerate(BIOMES, start=1):
            if biome["boss"] == boss_id and world * config.LEVELS_PER_WORLD in self.completed:
                return True
        return False

    def add_death(self):
        """Gestorben (in einem normalen Level) - nach 100 Mal: Skin FAILURE (skins.py)"""
        self.deaths += 1
        self.save()

    def add_locked_click(self):
        """Auf ein gesperrtes Level geklickt - nach 100 Mal: Spur WRONG LEVEL (skins.py)"""
        self.locked_clicks += 1
        self.save()

    def mark_seen(self, keys):
        """Diese Skins / Spuren hat man im Skin-Menü angeschaut: nicht mehr NEU (kein roter Punkt)"""
        keys = set(keys) - self.seen
        if keys:
            self.seen |= keys
            self.save()

    def choose_look(self, skin=None, trail=None):
        """Skin / Dash-Spur gewählt (im Skin-Menü) - wird gleich gespeichert"""
        if skin is not None:
            self.skin = skin
        if trail is not None:
            self.trail = trail
        self.save()
