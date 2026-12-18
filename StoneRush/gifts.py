"""
Der Skin VEXTAIL (vextail.png) gehört Martin, dem Besitzer des Spiels (Spieler VEXTAIL). Jeder, dem
er folgt (CUSTOM LEVELS: auf der Seite eines Creators FOLLOW), hat ihn automatisch - so vielen er
will. Entfolgt er jemandem, ist der Skin bei ihm wieder weg.

Woran das Spiel Martin erkennt:
- Auf seinem PC liegt die geheime Datei GEHEIM_vextail_schluessel.json (SECRET_PATH): nicht in git
  und nicht in der Browser-Version. Ohne sie gibt es keinen Besitzer - ein anderer Spieler, der sich
  VEXTAIL nennt, hat den Skin nicht, und sein Folgen verschenkt nichts.
- Beim ersten Laden bekommt Martins Spieler (Name aus der Datei) im Spielstand "owner" (claim). So
  bleibt er der Besitzer, auch wenn er sich umbenennt.

Wem Martin folgt, steht im Community-Speicher (community.py, siehe connect). Im Moment ist das
LocalBackend - nur auf diesem Gerät: Bis der Online-Speicher da ist, bekommen also nur die anderen
Spieler auf Martins PC den Skin.

Auch der Skin POTATO hängt am Community-Speicher: Den hat jeder, dem mindestens 10 Spieler folgen
(skins.py, follower_count). Auch hier zählen bis dahin nur die Spieler auf demselben Gerät.
"""
import json
import os
import config

SECRET_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "GEHEIM_vextail_schluessel.json")

_secrets = {}  # SECRET_PATH -> Inhalt der geheimen Datei (oder None)
_profiles = None  # alle Spieler dieses Geräts (profiles.py)
_community = None  # wer wem folgt (community.py)


def connect(profiles, community):
    """Beim Start (main.py): wo die Spieler stehen und wer wem folgt"""
    global _profiles, _community
    _profiles, _community = profiles, community


def _secret():
    """Inhalt der geheimen Datei ({"owner": "VEXTAIL", ...}) - nur auf Martins PC, sonst None.
    Das Spiel liest sie nur, es schreibt sie nie."""
    if config.IS_WEB:
        return None
    if SECRET_PATH not in _secrets:
        try:
            with open(SECRET_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
            _secrets[SECRET_PATH] = data if isinstance(data.get("owner"), str) else None
        except Exception:
            _secrets[SECRET_PATH] = None
    return _secrets[SECRET_PATH]


def claim(progress):
    """Beim Laden eines Spielstands: Martins Spieler auf seinem PC wird der Besitzer (gleich gespeichert)"""
    secret = _secret()
    if secret is None or getattr(progress, "name", None) != secret["owner"] or getattr(progress, "owner", True):
        return
    progress.owner = True
    progress.save()


def is_owner(progress):
    """Ist dieser Spieler Martin, der Besitzer? (geheime Datei auf diesem Gerät + "owner" im Spielstand)"""
    return _secret() is not None and bool(getattr(progress, "owner", False))


def owner_name():
    """Wie Martins Spieler auf diesem Gerät gerade heißt - None, wenn es nicht Martins PC ist"""
    if _secret() is None or _profiles is None:
        return None
    for player in _profiles.players:
        if player.get("progress", {}).get("owner"):
            return player["name"]
    return None


def followed_by_owner(name):
    """Folgt Martin diesem Spieler? (Dann hat er VEXTAIL)"""
    owner = owner_name()
    if owner is None or name is None or name == owner or _community is None:
        return False
    request = _community.follows(owner, name)  # (auf dem Gerät gleich fertig)
    return request.done and request.error is None and bool(request.result)


def follower_count(name):
    """Wie viele Spieler diesem Spieler folgen (0, solange es keinen Community-Speicher gibt)"""
    if name is None or _community is None:
        return 0
    request = _community.follower_count(name)  # (auf dem Gerät gleich fertig)
    if not request.done or request.error is not None:
        return 0
    return int(request.result or 0)


def has_skin(progress):
    """Hat dieser Spieler VEXTAIL? Martin selbst und jeder, dem er folgt."""
    return is_owner(progress) or followed_by_owner(getattr(progress, "name", None))
