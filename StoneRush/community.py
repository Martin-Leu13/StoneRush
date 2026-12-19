"""
CUSTOM LEVELS: Level, die Spieler selbst bauen (CREATE) und veröffentlichen, dazu Likes und Folgen
(wie in Geometry Dash). Die Bildschirme dazu: screens/custom_*.py, der Editor im Spiel:
screens/level_maker.py.

Wo die Level liegen, entscheidet der "Speicher" (Backend):
  LocalBackend   - auf diesem Gerät (community.json, im Browser im localStorage). Alle Spieler-Profile
                   dieses Geräts sehen gegenseitig ihre Level, können sie liken und sich folgen.
  (später)       - ein Server im Internet: dann sieht jeder die Level von allen. Er muss nur dieselben
                   Funktionen haben wie LocalBackend.
Jede Funktion gibt eine Anfrage (Request) zurück - beim Server dauert die Antwort etwas, die
Bildschirme fragen jedes Bild nach (request.done) und zeigen solange "LOADING".

Ein veröffentlichtes Level (dict):
  id, name, creator, biome ("stone"...), width, layout (wie eine Level-Datei, world/level_file.py),
  created (Zeit), likes, plays, difficulty ("EASY" ... "DEMON" - sucht der Ersteller beim Veröffentlichen
  aus, das Spiel schlägt eine vor: difficulty)
Ein Creator (Spieler) in Listen (dict): name, skin, trail, levels (Zahl), followers (Zahl),
  joined (Zeit, seit er dabei ist - zum Anzeigen: time_ago)

Listen: NEWEST, MOST PLAYED, MOST LIKED (Level) - MOST FOLLOWED, NEW CREATORS (Creator) - Suche.

Freischalten (unlocks): CUSTOM LEVELS gibt es ab dem geschafften Level 10. In CREATE kann man nur die
Stile benutzen, deren Welt man im normalen Spiel geschafft hat (WORLD_TOOLS).
"""
import json
import random
import time
import config
from progress import _browser_storage
from world.biome import BIOMES
from world.level_file import LevelLayout, SUSPICIOUS_WATER, SHOOTER
from world.jump_danger import jump_danger
import os

COMMUNITY_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "community.json")
BROWSER_KEY = "stonerush_community"
UNLOCK_LEVEL = 10  # CUSTOM LEVELS gibt es, sobald dieses Level geschafft ist
LEVEL_NAME_LENGTH = 18
LEVEL_NAME_CHARS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-!?. "
PAGE_SIZE = 12  # so viele Einträge schickt eine Anfrage (scrollt man weiter, kommen die nächsten)

# Werkzeuge in CREATE und welche Welt sie freischaltet (None = immer da)
WORLD_TOOLS = {
    "ground": None, "cracked": None, "background": None, "player": None, "goal": None,
    "eraser": None, "move": None,
    "enemy": 0, "slimer": 0,  # Welt 1 ROCK HILLS: Schleim, Lord Slimer
    "guard": 1, "water": 1, "suspicious": 1, "empress": 1,  # Welt 2 FOREST: Fee, Wasser, Lotus, Wild Empress
    "slider": 2, "demon": 2,  # Welt 3 MOSSY RUINS: Gleitstein, Wall Demon
    "alpha": 3, "desert": 3, "sphere": 3,  # Welt 4 HOT DESERT: Alpha-Gleitstein, Wüstenschleim, Mumien-Sphere
    "killer": 4, "crystal": 4,  # Welt 5 MAGIC MOUNTAINS: Killer Crystal, Super Crystal
    "shooter": 5, "minion": 5,  # Welt 6 SPACE STATION: Shooter, SLIMERS MINION
    "invincible": None,  # Power-up INVINCIBLE: gibt es gleich
    "heart": 1,  # Power-up HEART (heilt ein Leben): sobald Welt 2 FOREST geschafft ist
}


# ------------------------------------------------------------------ Freischalten


def custom_unlocked(progress):
    return progress is not None and UNLOCK_LEVEL in getattr(progress, "completed", ())


def world_done(progress, world):
    """Ist Welt world (0 = ROCK HILLS) im normalen Spiel geschafft?"""
    return progress is not None and (world + 1) * config.LEVELS_PER_WORLD in getattr(progress, "completed", ())


def unlocked_worlds(progress):
    return [w for w in range(len(BIOMES)) if world_done(progress, w)]


def tool_unlocked(tool, progress):
    world = WORLD_TOOLS.get(tool)
    return world is None or world_done(progress, world)


# ------------------------------------------------------------------ Level-Steckbrief


def clean_level_name(text):
    text = "".join(c for c in str(text).upper() if c in LEVEL_NAME_CHARS)
    return " ".join(text.split())[:LEVEL_NAME_LENGTH].strip()


_ADJECTIVES = ["SNEAKY", "WILD", "CRAZY", "EPIC", "SPOOKY", "SLIMY", "TINY", "GOLDEN", "DARK", "FAST",
               "SECRET", "ANGRY", "LOST", "MEGA", "SILENT", "BOUNCY"]
_NOUNS = {
    "stone": ["HILLS", "CLIFFS", "ROCKS", "PEAKS", "CAVES"],
    "forest": ["WOODS", "GROVE", "LEAVES", "JUNGLE", "ROOTS"],
    "ruins": ["RUINS", "TUNNELS", "SEWERS", "HALLS", "PIPES"],
    "desert": ["DUNES", "SANDS", "OASIS", "MIRAGE", "CANYON"],
}


def generated_name(biome_id, rng=random):
    """Name für ein Level ohne Namen, z.B. "SNEAKY DUNES 42" (passt zur Welt)"""
    nouns = _NOUNS.get(biome_id, _NOUNS["stone"])
    return clean_level_name(f"{rng.choice(_ADJECTIVES)} {rng.choice(nouns)} {rng.randint(1, 99)}")


DIFFICULTIES = [  # (Name, ab wie viel Gefahr, Farbe)
    ("EASY", 0.0, (90, 220, 90)),
    ("NORMAL", 3.0, (255, 214, 60)),
    ("HARD", 6.0, (255, 140, 40)),
    ("INSANE", 10.0, (255, 70, 160)),
    ("DEMON", 15.0, (230, 40, 40)),
]


def danger_points(layout):
    """Wie gefährlich ein Level ist, pro 100 Blöcke: die Gegner und die Sprünge über Abgründe und hoch
    hinauf auf dem leichtesten Weg zum Ziel (world/jump_danger.py) - ein Boss macht es mindestens HARD"""
    lotuses = sum(row.count(SUSPICIOUS_WATER) for row in layout.water)
    crystals = sum(1 for cell in layout.guards if layout.is_crystal(cell))  # (schlauer als ein Wächter)
    minions = sum(1 for cell in layout.guards if layout.is_minion(cell))  # (schießen von weitem)
    shooters = sum(row.count(SHOOTER) for row in layout.cells)  # (schießen von weitem, unzerstörbar)
    enemies = (len(layout.enemies) + 0.5 * len(layout.desert_slimes) + 1.5 * len(layout.guards) + 0.5 * crystals
               + 0.5 * minions
               + len(layout.sliders) + 0.5 * len(layout.alpha_sliders) + lotuses + 1.5 * shooters)
    danger = (enemies + jump_danger(layout)) * 100.0 / max(1, layout.width)
    if layout.boss is not None:
        danger = max(danger + 4.0, DIFFICULTIES[2][1])
    return danger


def difficulty(layout):
    """Die Schwierigkeit, die das Spiel für ein Level vorschlägt ("EASY" ... "DEMON")"""
    danger = danger_points(layout)
    name = DIFFICULTIES[0][0]
    for entry_name, threshold, _ in DIFFICULTIES:
        if danger >= threshold:
            name = entry_name
    return name


def is_difficulty(name):
    return any(entry == name for entry, _, _ in DIFFICULTIES)


def difficulty_color(name):
    return next((color for entry, _, color in DIFFICULTIES if entry == name), (255, 255, 255))


def length_name(width):
    """Wie lang ein Level ist (wie in Geometry Dash)"""
    if width <= 100:
        return "SHORT"
    if width <= 150:
        return "MEDIUM"
    if width <= 250:
        return "LONG"
    return "XL"


def biome_index_of(biome_id):
    return next((i for i, b in enumerate(BIOMES) if b["id"] == biome_id), 0)


def empty_layout(width=config.LEVEL_WIDTH_BLOCKS, biome_id="stone"):
    """Neues Level für CREATE: ganz leer - nur Start links und Ziel rechts"""
    layout = LevelLayout(width)
    floor = layout.height - 3
    layout.player = (3, floor - 1)
    layout.goal = layout.clamp_goal(width - 4, floor - 1)
    layout.biome = biome_id
    return layout


def layout_from(level):
    return LevelLayout.from_dict(level["layout"])


# ------------------------------------------------------------------ Wie lange her

# (so viele Sekunden, Name): die größte Einheit, die passt, wird genommen
TIME_UNITS = [(365 * 86400, "YEAR"), (30 * 86400, "MONTH"), (7 * 86400, "WEEK"), (86400, "DAY"),
              (3600, "HOUR"), (60, "MINUTE")]


def time_ago(then, now=None):
    """Wie lange etwas her ist, zum Anzeigen: "JUST NOW" (unter einer Minute), "1 MINUTE AGO",
    "5 MINUTES AGO" - dann Stunden, Tage, Wochen, Monate und Jahre ("2 YEARS AGO").
    then, now: Sekunden wie time.time(). Ohne then: "" """
    if then is None:
        return ""
    try:
        seconds = (time.time() if now is None else float(now)) - float(then)
    except (TypeError, ValueError):
        return ""
    for size, unit in TIME_UNITS:
        if seconds >= size:
            count = int(seconds // size)
            return f"{count} {unit}{'' if count == 1 else 'S'} AGO"
    return "JUST NOW"


# ------------------------------------------------------------------ Anfragen


class Request:
    """Antwort, die (beim Server später) erst nach einer Weile da ist"""

    def __init__(self):
        self.done = False
        self.result = None
        self.error = None
        self._then = []

    def finish(self, result=None, error=None):
        self.result, self.error, self.done = result, error, True
        callbacks, self._then = self._then, []
        for callback in callbacks:
            callback(self)
        return self

    def then(self, callback):
        """callback(request) aufrufen, sobald die Antwort da ist (ist sie schon da: sofort)"""
        if self.done:
            callback(self)
        else:
            self._then.append(callback)
        return self

    @classmethod
    def now(cls, func, *args):
        """Gleich ausführen (Speicher auf dem Gerät)"""
        request = cls()
        try:
            return request.finish(func(*args))
        except CommunityError as e:
            return request.finish(error=str(e))


class CommunityError(Exception):
    """Fehler, den der Spieler sehen soll (in Großbuchstaben, englisch)"""


# ------------------------------------------------------------- Speicher: das Gerät


class LocalBackend:
    """Alle Level, Likes und Folgen auf diesem Gerät (community.json bzw. localStorage)"""

    ONLINE = False

    def __init__(self, path=COMMUNITY_PATH):
        self.path = path
        self.data = self._load()

    # Datei
    def _load(self):
        try:
            storage = _browser_storage()
            if storage is not None:
                text = storage.getItem(BROWSER_KEY)
                data = json.loads(str(text)) if text else {}
            else:
                with open(self.path, "r", encoding="utf-8") as f:
                    data = json.load(f)
        except Exception:
            data = {}
        if not isinstance(data, dict):
            data = {}
        data.setdefault("players", {})
        data.setdefault("levels", [])
        data.setdefault("likes", [])
        data.setdefault("follows", [])
        data.setdefault("next_id", 1)
        return data

    def _save(self):
        text = json.dumps(self.data)
        try:
            storage = _browser_storage()
            if storage is not None:
                storage.setItem(BROWSER_KEY, text)
            else:
                with open(self.path, "w", encoding="utf-8") as f:
                    f.write(text)
        except Exception as e:
            print(f"[WARNUNG] Custom Levels konnten nicht gespeichert werden: {e}")

    # Hilfen
    def _level(self, level_id):
        level = next((l for l in self.data["levels"] if l["id"] == level_id), None)
        if level is None:
            raise CommunityError("LEVEL NOT FOUND")
        return level

    def _summary(self, level):
        return dict(level)  # (auf dem Gerät: alles - der Server schickt später vielleicht weniger)

    def _player_card(self, name):
        """Kurz-Steckbrief für Listen: Name, Skin, Dash-Spur, Zahl der Level und Follower, seit wann dabei"""
        player = self.data["players"].get(name, {})
        return {"name": name, "skin": player.get("skin", "standard"), "trail": player.get("trail", "standard"),
                "levels": sum(1 for l in self.data["levels"] if l["creator"] == name),
                "followers": self._followers_of(name), "joined": player.get("joined")}

    def _followers_of(self, name):
        return sum(1 for a, b in self.data["follows"] if b == name)

    def _sorted(self, levels):
        return [self._summary(l) for l in sorted(levels, key=lambda l: l["created"], reverse=True)]

    # Spieler
    def _register(self, name, skin, trail):
        player = self.data["players"].setdefault(name, {"joined": time.time()})
        player["skin"], player["trail"] = skin, trail
        self._save()
        return True

    def register(self, name, skin="standard", trail="standard"):
        """Spieler bekannt machen (bzw. seinen Skin und seine Dash-Spur auffrischen)"""
        return Request.now(self._register, name, skin, trail)

    def _rename_player(self, old, new):
        players = self.data["players"]
        if new in players:
            raise CommunityError("THIS NAME IS TAKEN")
        if old in players:
            players[new] = players.pop(old)
        for level in self.data["levels"]:
            if level["creator"] == old:
                level["creator"] = new
        self.data["likes"] = [[new if n == old else n, i] for n, i in self.data["likes"]]
        self.data["follows"] = [[new if a == old else a, new if b == old else b] for a, b in self.data["follows"]]
        self._save()
        return new

    def rename_player(self, old, new):
        """Spieler umbenennen - seine Level, Likes und Folgen gehen mit"""
        return Request.now(self._rename_player, old, new)

    def _delete_player(self, name):
        gone = {l["id"] for l in self.data["levels"] if l["creator"] == name}
        self.data["players"].pop(name, None)
        self.data["levels"] = [l for l in self.data["levels"] if l["creator"] != name]
        for n, i in self.data["likes"]:  # seine Likes zählen nicht mehr
            if n == name and i not in gone:
                level = next((l for l in self.data["levels"] if l["id"] == i), None)
                if level is not None:
                    level["likes"] = max(0, level["likes"] - 1)
        self.data["likes"] = [[n, i] for n, i in self.data["likes"] if n != name and i not in gone]
        self.data["follows"] = [[a, b] for a, b in self.data["follows"] if name not in (a, b)]
        self._save()
        return True

    def delete_player(self, name):
        """Spieler mit allen seinen Leveln, Likes und Folgen löschen"""
        return Request.now(self._delete_player, name)

    def _creator(self, name):
        player = self.data["players"].get(name)
        if player is None:
            raise CommunityError("PLAYER NOT FOUND")
        levels = [l for l in self.data["levels"] if l["creator"] == name]
        return {
            "name": name, "skin": player.get("skin", "standard"), "trail": player.get("trail", "standard"),
            "levels": len(levels), "likes": sum(l["likes"] for l in levels),
            "followers": self._followers_of(name),
            "following": sum(1 for a, b in self.data["follows"] if a == name),
            "joined": player.get("joined"),  # seit wann er dabei ist (Zeit)
        }

    def creator(self, name):
        return Request.now(self._creator, name)

    # Level
    def _publish(self, name, layout_dict, level_name, difficulty_name=None):
        layout = LevelLayout.from_dict(layout_dict)
        if not is_difficulty(difficulty_name):
            difficulty_name = difficulty(layout)  # nichts ausgesucht: der Vorschlag des Spiels
        level = {
            "id": f"L{self.data['next_id']}", "name": clean_level_name(level_name) or generated_name(layout.biome),
            "creator": name, "biome": layout.biome or "stone", "width": layout.width, "layout": layout_dict,
            "created": time.time(), "likes": 0, "plays": 0, "difficulty": difficulty_name,
        }
        self.data["next_id"] += 1
        self.data["levels"].append(level)
        self._save()
        return self._summary(level)

    def publish(self, name, layout_dict, level_name, difficulty_name=None):
        """difficulty_name: die Schwierigkeit, die der Ersteller ausgesucht hat (sonst der Vorschlag)"""
        return Request.now(self._publish, name, layout_dict, level_name, difficulty_name)

    def _delete_level(self, name, level_id):
        level = self._level(level_id)
        if level["creator"] != name:
            raise CommunityError("NOT YOUR LEVEL")
        self.data["levels"].remove(level)
        self.data["likes"] = [like for like in self.data["likes"] if like[1] != level_id]
        self._save()
        return True

    def delete_level(self, name, level_id):
        return Request.now(self._delete_level, name, level_id)

    def level(self, level_id):
        return Request.now(lambda: self._summary(self._level(level_id)))

    def _played(self, level_id):
        level = self._level(level_id)
        level["plays"] += 1
        self._save()
        return level["plays"]

    def played(self, level_id):
        return Request.now(self._played, level_id)

    def newest(self, page=0, size=PAGE_SIZE):
        return Request.now(lambda: self._page(self._sorted(self.data["levels"]), page, size))

    def most_played(self, page=0, size=PAGE_SIZE):
        """Die meistgespielten Level (gleich oft gespielt: mehr Likes zuerst, dann das neuere)"""
        levels = sorted(self.data["levels"], key=lambda l: (-l["plays"], -l["likes"], -l["created"]))
        return Request.now(lambda: self._page([self._summary(l) for l in levels], page, size))

    def most_liked(self, page=0, size=PAGE_SIZE):
        """Die Level mit den meisten Likes (gleich viele: öfter gespielt zuerst, dann das neuere)"""
        levels = sorted(self.data["levels"], key=lambda l: (-l["likes"], -l["plays"], -l["created"]))
        return Request.now(lambda: self._page([self._summary(l) for l in levels], page, size))

    def most_followed(self, page=0, size=PAGE_SIZE):
        """Die Creator mit den meisten Followern (gleich viele: mehr Level zuerst, dann nach Namen)"""
        cards = sorted((self._player_card(n) for n in self.data["players"]),
                       key=lambda c: (-c["followers"], -c["levels"], c["name"]))
        return Request.now(lambda: self._page(cards, page, size))

    def new_creators(self, page=0, size=PAGE_SIZE):
        """Wer zuletzt dazugekommen ist (der neueste zuerst)"""
        players = self.data["players"]
        names = sorted(players, key=lambda n: -float(players[n].get("joined") or 0))
        return Request.now(lambda: self._page([self._player_card(n) for n in names], page, size))

    @staticmethod
    def _page(levels, page, size=PAGE_SIZE):
        """Eine Seite: (Einträge dieser Seite, gibt es noch mehr?)"""
        start = page * size
        return levels[start:start + size], len(levels) > start + size

    def search_levels(self, text, page=0, size=PAGE_SIZE):
        text = clean_level_name(text)
        found = [l for l in self.data["levels"] if text and text in l["name"]]
        return Request.now(lambda: self._page(self._sorted(found), page, size))

    def search_creators(self, text, page=0, size=PAGE_SIZE):
        text = str(text).upper().strip()
        names = sorted(n for n in self.data["players"] if text and text in n)
        return Request.now(lambda: self._page([self._player_card(n) for n in names], page, size))

    def levels_by(self, name, page=0, size=PAGE_SIZE):
        mine = [l for l in self.data["levels"] if l["creator"] == name]
        return Request.now(lambda: self._page(self._sorted(mine), page, size))

    # Likes
    def _set_like(self, name, level_id, like):
        level = self._level(level_id)
        entry = [name, level_id]
        has = entry in self.data["likes"]
        if like and not has:
            self.data["likes"].append(entry)
            level["likes"] += 1
        elif not like and has:
            self.data["likes"].remove(entry)
            level["likes"] = max(0, level["likes"] - 1)
        self._save()
        return level["likes"]

    def like(self, name, level_id, like=True):
        return Request.now(self._set_like, name, level_id, like)

    def likes(self, name, level_id):
        return Request.now(lambda: [name, level_id] in self.data["likes"])

    def liked_by(self, name, page=0, size=PAGE_SIZE):
        ids = [i for n, i in reversed(self.data["likes"]) if n == name]
        levels = [self._summary(l) for i in ids for l in self.data["levels"] if l["id"] == i]
        return Request.now(lambda: self._page(levels, page, size))

    # Folgen
    def _set_follow(self, name, other, follow):
        if name == other:
            raise CommunityError("YOU CAN'T FOLLOW YOURSELF")
        if other not in self.data["players"]:
            raise CommunityError("PLAYER NOT FOUND")
        entry = [name, other]
        if follow and entry not in self.data["follows"]:
            self.data["follows"].append(entry)
        elif not follow and entry in self.data["follows"]:
            self.data["follows"].remove(entry)
        self._save()
        return follow

    def follow(self, name, other, follow=True):
        return Request.now(self._set_follow, name, other, follow)

    def follows(self, name, other):
        return Request.now(lambda: [name, other] in self.data["follows"])

    def follower_count(self, name):
        """Wie viele Spieler diesem folgen (für den Skin POTATO, skins.py)"""
        return Request.now(self._followers_of, name)

    def followers(self, name, page=0, size=PAGE_SIZE):
        names = [a for a, b in reversed(self.data["follows"]) if b == name]
        return Request.now(lambda: self._page([self._player_card(n) for n in names], page, size))

    def following(self, name, page=0, size=PAGE_SIZE):
        names = [b for a, b in reversed(self.data["follows"]) if a == name]
        return Request.now(lambda: self._page([self._player_card(n) for n in names], page, size))
