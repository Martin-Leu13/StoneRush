"""
Skins und Dash-Spuren des Steins (Menü: screens/skin_screen.py, Bilder: entities/stone_look.py).

Skins (wie der Stein aussieht):
- STANDARD  der graue Stein
- MOSSY     der Stein mit Moos (mossy.png) - erst, wenn der 3. Boss (Wall Demon) besiegt ist
- PAINTED   der Stein blau-gelb angemalt (painted.png) - erst, wenn der 4. Boss (Mumien-Sphere)
            besiegt ist (oder Level 40 geschafft, siehe progress.py: has_defeated)
- VEXTAIL   der Stein gelb-orange (vextail.png) - gehört Martin (Spieler VEXTAIL). Jeder, dem er
            folgt, hat ihn auch ("gift", siehe gifts.py)

Spuren (was der Stein beim Dash hinter sich lässt):
- STANDARD   weiße Speed-Linien und Steinstaub
- LIGHTNING  rote Blitz-Laser-Spur (animiert) - erst, wenn der 1. Boss (Lord Slimer) besiegt ist
- LEAVES     schießt nur Blätter heraus - erst, wenn der 2. Boss (Wild Empress) besiegt ist
- MAGIC DUST babyblauer, glitzernder Staub (wie bei den Wächtern der Zauberberge) - erst, wenn
             Level 50 geschafft ist ("level")

Was man gewählt hat, steht im Spielstand (progress.py: "skin" und "trail"). Das Spiel merkt es sich
hier, sobald es startet (choose_from) - jeder neue Stein (entities/player.py) sieht dann so aus.
"""
import gifts

SKINS = [
    {"id": "standard", "name": "STANDARD", "image": None, "boss": None},
    {"id": "mossy", "name": "MOSSY", "image": "mossy.png", "boss": "demon"},
    {"id": "painted", "name": "PAINTED", "image": "painted.png", "boss": "sphere"},
    {"id": "vextail", "name": "VEXTAIL", "image": "vextail.png", "boss": None, "gift": True},
]

TRAILS = [
    {"id": "standard", "name": "STANDARD", "boss": None},
    {"id": "lightning", "name": "LIGHTNING", "boss": "slimer"},
    {"id": "leaves", "name": "LEAVES", "boss": "empress"},
    {"id": "magic_dust", "name": "MAGIC DUST", "boss": None, "level": 50},
]

BOSS_NAMES = {"slimer": "LORD SLIMER", "empress": "WILD EMPRESS", "demon": "WALL DEMON",
              "sphere": "MUMMIFIED SPHERE", "crystal": "SUPER CRYSTAL"}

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


def is_unlocked(item, progress):
    """Freigeschaltet? Mit "level": dieses Level muss geschafft sein. Mit Boss: er muss besiegt sein.
    Mit "gift": nur Martin und wem er folgt (gifts.py). Sonst immer."""
    if item.get("gift"):
        return gifts.has_skin(progress)
    level = item.get("level")
    if level is not None:
        return level in getattr(progress, "completed", ())
    boss = item["boss"]
    if boss is None:
        return True
    has_defeated = getattr(progress, "has_defeated", None)
    return has_defeated is not None and has_defeated(boss)


def unlock_text(item):
    """Was man tun muss, damit es freigeschaltet wird (für das Skin-Menü)"""
    if item.get("gift"):
        return f"ONLY PLAYERS {GIFT_OWNER} FOLLOWS GET IT"
    if item.get("level") is not None:
        return f"BEAT LEVEL {item['level']} TO UNLOCK"
    return f"DEFEAT {BOSS_NAMES[item['boss']]} TO UNLOCK"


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
