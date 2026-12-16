"""
Spieler-Profile: jeder Spieler hat einen Namen und seinen eigenen Spielstand (geschaffte Level,
besiegte Bosse, Skin und Dash-Spur - siehe progress.py). Alle Spieler stehen in profiles.json
(in der Browser-Version im localStorage des Browsers), dazu, wer zuletzt gespielt hat: der ist
beim nächsten Start gleich wieder dran. Auswählen und anlegen: screens/profile_screen.py.

Der alte Spielstand von vor den Profilen (save.json bzw. der alte Browser-Speicher) wird nur
gelesen, nie verändert: der erste Spieler, den man anlegt, bekommt ihn - so geht nichts verloren.

profiles.json:
{
  "current": "MARTIN",                  wer zuletzt gespielt hat
  "old_save_used": true,                der alte Spielstand ist schon an einen Spieler gegangen
  "players": [
    {"name": "MARTIN", "progress": {"completed": [1, 2, 3], "bosses": [], "skin": "standard", ...},
     "drafts": [...],                   eigene Level aus CREATE, noch nicht veröffentlicht
     "custom_done": ["L3", ...]},       geschaffte Custom Levels (Haken in der Liste)
    ...
  ]
}
"""
import json
import os
from progress import Progress, SAVE_PATH, _browser_storage

PROFILES_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "profiles.json")
BROWSER_KEY = "stonerush_profiles"
MAX_PLAYERS = 8  # mehr passen nicht auf den Auswahl-Bildschirm
NAME_LENGTH = 10  # Zeichen
NAME_CHARS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789- "  # was die Pixel-Schrift kann
_REPLACE = {"Ä": "AE", "Ö": "OE", "Ü": "UE", "ß": "SS"}


def clean_name(text):
    """Name so, wie das Spiel ihn schreibt: Großbuchstaben, Ziffern, - und Leerzeichen
    (Umlaute als AE, OE, UE), keine doppelten Leerzeichen, höchstens NAME_LENGTH Zeichen"""
    text = "".join(_REPLACE.get(c, c) for c in str(text).upper())
    text = "".join(c for c in text if c in NAME_CHARS)
    return " ".join(text.split())[:NAME_LENGTH].strip()


def typed_chars(char):
    """Ein getipptes Zeichen, wie es in den Namen kommt ("" = geht nicht, "ä" -> "AE")"""
    char = _REPLACE.get(char.upper(), char.upper())
    return char if char and all(c in NAME_CHARS for c in char) else ""


class Profiles:
    """Alle Spieler mit ihrem Spielstand"""

    def __init__(self, path=PROFILES_PATH, old_save_path=SAVE_PATH):
        self.path = path
        self.old_save_path = old_save_path
        self.players = []  # [{"name": ..., "progress": {...}}] in der Reihenfolge, in der sie dazukamen
        self.current = None  # Name des Spielers, der gerade spielt (None = noch keiner gewählt)
        self.old_save_used = False
        self.load()

    # ---------------------------------------------------------------- Datei

    def _read_text(self):
        storage = _browser_storage()
        if storage is not None:
            text = storage.getItem(BROWSER_KEY)
            if not text:
                raise ValueError("noch keine Spieler im Browser")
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

    def load(self):
        """Spieler laden (fehlt die Datei oder ist sie kaputt -> noch keine Spieler)"""
        try:
            data = json.loads(self._read_text())
        except Exception:
            data = {}
        self.players = []
        for entry in data.get("players", []) if isinstance(data, dict) else []:
            if not isinstance(entry, dict):
                continue
            name = clean_name(entry.get("name", ""))
            if name and self.find(name) is None and len(self.players) < MAX_PLAYERS:
                progress = entry.get("progress")
                drafts = entry.get("drafts")
                done = entry.get("custom_done")
                self.players.append({
                    "name": name, "progress": progress if isinstance(progress, dict) else {},
                    "drafts": [d for d in drafts if isinstance(d, dict) and "layout" in d] if isinstance(drafts, list) else [],
                    "custom_done": [str(i) for i in done] if isinstance(done, list) else [],
                })
        current = data.get("current") if isinstance(data, dict) else None
        self.current = current if self.find(current) is not None else None
        self.old_save_used = bool(data.get("old_save_used")) if isinstance(data, dict) else False

    def save(self):
        data = {"current": self.current, "old_save_used": self.old_save_used, "players": self.players}
        try:
            self._write_text(json.dumps(data, indent=2))
        except Exception as e:
            print(f"[WARNUNG] Spieler konnten nicht gespeichert werden: {e}")

    # -------------------------------------------------------------- Spieler

    def names(self):
        return [player["name"] for player in self.players]

    def find(self, name):
        return next((player for player in self.players if player["name"] == name), None)

    def can_add(self):
        return len(self.players) < MAX_PLAYERS

    def old_progress(self):
        """Der Spielstand von vor den Profilen, falls der nächste neue Spieler ihn bekommt (sonst None)"""
        if self.old_save_used:
            return None
        try:
            old = Progress(self.old_save_path)  # (liest nur - speichert nichts)
        except Exception:
            return None
        return old if old.completed or old.bosses else None

    def add(self, name):
        """Neuen Spieler anlegen und gleich auswählen. Gibt einen Fehler als Text zurück (oder None)"""
        name = clean_name(name)
        if not name:
            return "TYPE YOUR NAME"
        if self.find(name) is not None:
            return "THIS NAME IS TAKEN"
        if not self.can_add():
            return "NO ROOM FOR MORE PLAYERS"
        old = self.old_progress()
        self.players.append({"name": name, "progress": old.to_dict() if old is not None else {},
                             "drafts": [], "custom_done": []})
        self.old_save_used = True  # (nur der allererste Spieler bekommt den alten Spielstand)
        self.current = name
        self.save()
        return None

    def select(self, name):
        if self.find(name) is not None:
            self.current = name
            self.save()

    def rename(self, old, new):
        """Spieler umbenennen (sein Spielstand bleibt). Gibt einen Fehler als Text zurück (oder None)"""
        player = self.find(old)
        new = clean_name(new)
        if player is None:
            return "PLAYER NOT FOUND"
        if not new:
            return "TYPE YOUR NAME"
        if new != old and self.find(new) is not None:
            return "THIS NAME IS TAKEN"
        player["name"] = new
        if self.current == old:
            self.current = new
        self.save()
        return None

    def remove(self, name):
        """Spieler mit seinem Spielstand löschen"""
        self.players = [player for player in self.players if player["name"] != name]
        if self.current == name:
            self.current = None
        self.save()

    # ---------------------------------------------------------- Spielstand

    def progress(self, name=None):
        """Spielstand eines Spielers (ohne Namen: des aktuellen) - speichert beim Spieler"""
        return Progress(profiles=self, name=self.current if name is None else name)

    def progress_data(self, name):
        player = self.find(name)
        return dict(player["progress"]) if player is not None else {}

    # ------------------------------------------- CREATE: eigene Level (Entwürfe)

    def drafts(self, name=None):
        """Eigene Level, die noch nicht veröffentlicht sind (neueste zuerst)"""
        player = self.find(self.current if name is None else name)
        if player is None:
            return []
        return sorted(player["drafts"], key=lambda d: d.get("updated", 0), reverse=True)

    def save_draft(self, draft, name=None):
        """Entwurf speichern (neu oder geändert - erkannt an seiner "id")"""
        player = self.find(self.current if name is None else name)
        if player is None:
            return
        player["drafts"] = [d for d in player["drafts"] if d.get("id") != draft["id"]] + [draft]
        self.save()

    def delete_draft(self, draft_id, name=None):
        player = self.find(self.current if name is None else name)
        if player is not None:
            player["drafts"] = [d for d in player["drafts"] if d.get("id") != draft_id]
            self.save()

    def custom_done(self, level_id, name=None):
        player = self.find(self.current if name is None else name)
        return player is not None and level_id in player["custom_done"]

    def mark_custom_done(self, level_id, name=None):
        player = self.find(self.current if name is None else name)
        if player is not None and level_id not in player["custom_done"]:
            player["custom_done"].append(level_id)
            self.save()

    def store_progress(self, name, data):
        player = self.find(name)
        if player is not None:  # (ohne Spieler wird nichts gespeichert)
            player["progress"] = data
            self.save()
