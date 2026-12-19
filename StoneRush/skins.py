"""
Skins und Dash-Spuren des Steins (Menü: screens/skin_screen.py, Bilder: entities/rock_look.py).

Skins (wie der Stein aussieht):
- STANDARD  der graue Stein
- MOSSY     der Stein mit Moos (mossy.png) - erst, wenn der 3. Boss (Wall Demon) besiegt ist
- PAINTED   der Stein blau-gelb angemalt (painted.png) - erst, wenn der 4. Boss (Mumien-Sphere)
            besiegt ist (oder Level 40 geschafft, siehe progress.py: has_defeated)
- JUPITER   der Stein als Planet Jupiter (jupiter.png) - erst, wenn Level 60 geschafft ist
- FAILURE   (failure.png) - erst, wenn man 100 Mal gestorben ist ("deaths", nur in normalen Leveln)
- POTATO    der Stein als Kartoffel (potato.png) - erst, wenn einem 10 Spieler folgen ("followers",
            CUSTOM LEVELS: FOLLOW). Folgen einem wieder weniger, ist er wieder gesperrt (wie VEXTAIL)
- VEXTAIL   der Stein gelb-orange (vextail.png) - gehört Martin (Spieler VEXTAIL). Jeder, dem er
            folgt, hat ihn auch ("gift", siehe gifts.py)

Spuren (was der Stein beim Dash hinter sich lässt):
- STANDARD   weiße Speed-Linien und Steinstaub
- LIGHTNING  rote Blitz-Laser-Spur (animiert) - erst, wenn der 1. Boss (Lord Slimer) besiegt ist
- LEAVES     schießt nur Blätter heraus - erst, wenn der 2. Boss (Wild Empress) besiegt ist
- MAGIC DUST babyblauer, glitzernder Staub (wie bei den Wächtern der Zauberberge) - erst, wenn
             der 5. Boss (Super Crystal) besiegt ist (oder Level 50 geschafft, siehe progress.py:
             has_defeated)
- WRONG LEVEL rote Funken - dieselben, die ein gesperrtes Level versprüht, wenn man es anklickt.
             Erst, wenn man 100 Mal auf gesperrte Level geklickt hat ("locked_clicks")
- CORRUPTED  die verseuchte Welt hinter dem Stein: ein schwarz-lila Flammen-Schweif mit lila Blitz,
             flackernde verseuchte Pixel, lila Blitze und Funken, ab und zu ein weißer Splitter von
             THE CUBE - erst, wenn THE CORRUPTOR (der Endboss, Level FINAL) besiegt ist

Was man gewählt hat, steht im Spielstand (progress.py: "skin" und "trail"). Das Spiel merkt es sich
hier, sobald es startet (choose_from) - jeder neue Stein (entities/player.py) sieht dann so aus.

NEU: Was man freigeschaltet, aber im Skin-Menü noch nicht angeschaut hat (progress.py: "seen"), hat
einen roten Punkt - an der Kachel, am SKINS-Knopf und am ACCOUNT-Knopf. Beim Freischalten kommt oben
eine Benachrichtigung (screens/unlock_banner.py).
"""
import gifts

SKINS = [
    {"id": "standard", "name": "STANDARD", "image": None, "boss": None},
    {"id": "mossy", "name": "MOSSY", "image": "mossy.png", "boss": "demon"},
    {"id": "painted", "name": "PAINTED", "image": "painted.png", "boss": "sphere"},
    {"id": "jupiter", "name": "JUPITER", "image": "jupiter.png", "boss": None, "level": 60},
    {"id": "failure", "name": "FAILURE", "image": "failure.png", "boss": None, "deaths": 100},
    {"id": "potato", "name": "POTATO", "image": "potato.png", "boss": None, "followers": 10},
    {"id": "vextail", "name": "VEXTAIL", "image": "vextail.png", "boss": None, "gift": True},
]

TRAILS = [
    {"id": "standard", "name": "STANDARD", "boss": None},
    {"id": "lightning", "name": "LIGHTNING", "boss": "slimer"},
    {"id": "leaves", "name": "LEAVES", "boss": "empress"},
    {"id": "magic_dust", "name": "MAGIC DUST", "boss": "crystal"},
    {"id": "wrong_level", "name": "WRONG LEVEL", "boss": None, "locked_clicks": 100},
    {"id": "corrupted", "name": "CORRUPTED", "boss": "corruptor"},
]

# Belohnungen fürs Durchhalten: so heißt der Zähler im Spielstand (progress.py) - und was man tun muss.
# "followers" steht nicht im Spielstand: Das zählt der Community-Speicher (gifts.follower_count)
COUNTERS = {"deaths": "DIE {} TIMES TO UNLOCK", "locked_clicks": "CLICK LOCKED LEVELS {} TIMES TO UNLOCK",
            "followers": "GET {} FOLLOWERS TO UNLOCK"}

BOSS_NAMES = {"slimer": "LORD SLIMER", "empress": "WILD EMPRESS", "demon": "WALL DEMON",
              "sphere": "MUMMIFIED SPHERE", "crystal": "SUPER CRYSTAL", "corruptor": "THE CORRUPTOR"}

DEFAULT = "standard"
GIFT_OWNER = "VEXTAIL"  # ihm gehören Skins mit "gift" - und jedem, dem er folgt
GIFT_COLORS = ((255, 221, 5), (255, 143, 0))  # Gold und Orange von vextail.png (Schrift, Funken)

_chosen = {"skin": DEFAULT, "trail": DEFAULT}


def find(items, item_id):
    """Den Skin / die Spur mit dieser id (oder den Standard)"""
    for item in items:
        if item["id"] == item_id:
            return item
    return items[0]


def _counter(item):
    """Wird es durch einen Zähler freigeschaltet (COUNTERS)? -> (Zähler, wie oft) - sonst (None, 0)"""
    for counter in COUNTERS:
        if item.get(counter) is not None:
            return counter, item[counter]
    return None, 0


def _count(progress, counter):
    """Wie weit ist dieser Spieler bei dem Zähler? (Follower: aus dem Community-Speicher)"""
    if counter == "followers":
        return gifts.follower_count(getattr(progress, "name", None))
    return getattr(progress, counter, 0)


def is_unlocked(item, progress):
    """Freigeschaltet? Mit "level": dieses Level muss geschafft sein. Mit Boss: er muss besiegt sein.
    Mit "gift": nur Martin und wem er folgt (gifts.py). Mit "deaths" / "locked_clicks": so oft muss es
    passiert sein (progress.py zählt mit). Mit "followers": so vielen Spielern folgen. Sonst immer."""
    if item.get("gift"):
        return gifts.has_skin(progress)
    counter, needed = _counter(item)
    if counter is not None:
        return _count(progress, counter) >= needed
    level = item.get("level")
    if level is not None:
        return level in getattr(progress, "completed", ())
    boss = item["boss"]
    if boss is None:
        return True
    has_defeated = getattr(progress, "has_defeated", None)
    return has_defeated is not None and has_defeated(boss)


def unlock_text(item, progress=None):
    """Was man tun muss, damit es freigeschaltet wird (für das Skin-Menü). Mit progress steht bei
    Zählern dabei, wie weit man schon ist (z.B. "DIE 100 TIMES TO UNLOCK - 37/100")"""
    if item.get("gift"):
        return f"ONLY PLAYERS {GIFT_OWNER} FOLLOWS GET IT"
    counter, needed = _counter(item)
    if counter is not None:
        text = COUNTERS[counter].format(needed)
        if progress is not None:
            text += f" - {min(_count(progress, counter), needed)}/{needed}"
        return text
    if item.get("level") is not None:
        return f"BEAT LEVEL {item['level']} TO UNLOCK"
    return f"DEFEAT {BOSS_NAMES[item['boss']]} TO UNLOCK"


def key(kind, item):
    """Name im Spielstand ("seen"): "skin:mossy", "trail:leaves" (Skins und Spuren heißen teils gleich)"""
    return f"{kind}:{item['id']}"


def rewards():
    """Alles, was man erst freischalten muss: [("skin" / "trail", Skin / Spur)] - STANDARD nicht"""
    return [(kind, item) for kind, items in (("skin", SKINS), ("trail", TRAILS)) for item in items
            if item.get("gift") or item["boss"] is not None or item.get("level") is not None
            or _counter(item)[0] is not None]


def unlocked_keys(progress):
    """Was dieser Spieler schon freigeschaltet hat: {"skin:mossy", ...}"""
    return {key(kind, item) for kind, item in rewards() if is_unlocked(item, progress)}


def new_keys(progress):
    """Freigeschaltet, aber im Skin-Menü noch nicht angeschaut (roter Punkt)"""
    seen = getattr(progress, "seen", None)
    if seen is None:
        return set()
    return unlocked_keys(progress) - seen


def chosen_skin():
    return _chosen["skin"]


def chosen_trail():
    return _chosen["trail"]


def choose(skin=None, trail=None):
    if skin is not None:
        _chosen["skin"] = find(SKINS, skin)["id"]
    if trail is not None:
        _chosen["trail"] = find(TRAILS, trail)["id"]


def choose_from(progress):
    """Die Wahl aus dem Spielstand übernehmen (Gesperrtes zählt nicht - dann Standard)"""
    skin = find(SKINS, getattr(progress, "skin", DEFAULT))
    trail = find(TRAILS, getattr(progress, "trail", DEFAULT))
    choose(skin["id"] if is_unlocked(skin, progress) else DEFAULT,
           trail["id"] if is_unlocked(trail, progress) else DEFAULT)
