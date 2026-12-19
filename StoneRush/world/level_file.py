"""
Level-Dateien für den Level-Editor (levels/level_01.json ... level_20.json).
Gibt es für ein Level eine Datei, lädt das Spiel sie statt des automatisch erzeugten Levels.

Format (Zeile 0 = oben, Spalte 0 = links, ein Feld = ein 32x32-Block):
{
  "rows": ["....", ...],          20 Zeilen, alle gleich lang (= Breite des Levels, mindestens 100):
                                  "." leer, "#" Boden, "C" rissiger Block, "T" Shooter (unzerstörbares
                                  Geschütz, fest wie ein Block, schießt rote Laserkugeln - entities/shooter.py)
  "background": ["....", ...],    Hintergrund-Ebene, genauso aufgebaut: "." leer, "B" Hintergrund-Stein
                                  (ohne Hitbox, liegt hinter den Blöcken; fehlt in älteren Dateien)
  "water": ["....", ...],         Wasser-Ebene, genauso aufgebaut: "." leer, "W" Wasser (ohne Hitbox,
                                  macht langsamer), "S" verdächtiges Wasser (wie Wasser, aber darin
                                  wohnt ein Lotus). Eigene Ebene: ein Hintergrund-Stein kann unter
                                  Wasser liegen. (Dateien vom 8.12. hatten W/S noch im "background".)
  "player": [spalte, zeile],      Startfeld des Spielers
  "goal": [spalte, zeile],        Feld unten links des Ziels (Ziel ist 2 Felder breit, 3 hoch)
  "escape_pod": true              optional: statt des Portals steht dort eine Rettungskapsel - der Stein
                                  muss in config.ESCAPE_POD_TIME (120) Sekunden drin sein, sonst fliegt
                                  sie ohne ihn weg: GAME OVER (entities/escape_pod.py, Editor: Taste P)
  "enemies": [[spalte, zeile]]    ein Schleim pro Feld - steht dahinter "desert" ([spalte, zeile, "desert"]),
                                  ist es ein Wüstenschleim (sein Treffer dreht den Bildschirm)
  "guards": [[spalte, zeile]]     optional: ein Waldwächter pro Feld (schwebt in der Mitte des Felds
                                  und fliegt dem Stein hinterher, siehe entities/forest_guard.py) - steht
                                  dahinter "crystal" ([spalte, zeile, "crystal"]), ist es ein Killer Crystal
                                  (entities/killer_crystal.py), mit "minion" ein SLIMERS MINION
                                  (entities/slimer_minion.py)
  "sliders": [[spalte, zeile, "right"]]
                                  optional: ein Gleitstein pro Feld mit seiner Richtung ("right", "down",
                                  "left", "up") - gleitet bis zum nächsten festen Block und zurück
                                  (siehe entities/sliding_block.py). Steht dahinter "alpha"
                                  ([spalte, zeile, "right", "alpha"]), ist es ein Alpha-Gleitstein
                                  (schneller, gleitet erst los, wenn er den Stein sieht).
  "powerups": [[spalte, zeile, "invincible"]]
                                  optional: ein Power-up pro Feld mit seiner Art (steht unten mittig im
                                  Feld, siehe entities/power_up.py) - "invincible": rosa Smiley, macht
                                  den Stein unschlagbar, wenn er ihn rammt
  "boss": [spalte, zeile]         optional: Feld, auf dem die Mitte des Bosses liegt. Mit Boss gibt es
                                  kein Ziel - das Level ist geschafft, wenn der Boss besiegt ist.
                                  ("goal" bleibt trotzdem gespeichert.)
  "boss_type": "slimer"           optional: welcher Boss ("slimer" = Lord Slimer, "empress" = Wild Empress, "demon" = Wall Demon,
                                  "sphere" = Mumien-Sphere, "crystal" = Super Crystal).
                                  Fehlt es, kommt der Boss des Bioms.
  "biome": "forest"               optional: Aussehen, Musik und Boss einer anderen Welt ("stone" = Steinberge,
                                  "forest" = Wald, "ruins" = Ruinen, "desert" = Wüste, "magic" = Zauberberge,
                                  "space" = Raumstation - dort bewegt sich alles wie im Wasser).
                                  Fehlt es, gilt die Welt des Levels (1-10 Steinberge, 11-20 Wald, 21-30 Ruinen,
                                  31-40 Wüste, 41-50 Zauberberge, 51-60 Raumstation).
}
"""
import json
import os
from enums import BlockType
from world.biome import BIOMES, BOSS_IDS
from entities.sliding_block import DIRECTIONS as SLIDER_DIRECTIONS
import config

BIOME_IDS = [entry["id"] for entry in BIOMES]
POWERUP_KINDS = ("invincible", "heart")  # Arten von Power-ups (entities/power_up.py: KINDS)

LEVELS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "levels")

EMPTY = "."
GROUND = "#"
CRACKED = "C"
SHOOTER = "T"  # Shooter: ein Block, der schießt (entities/shooter.py)
CHAR_TO_BLOCK = {GROUND: BlockType.GROUND, CRACKED: BlockType.CRACKED, SHOOTER: BlockType.SHOOTER}
BLOCK_TO_CHAR = {BlockType.GROUND: GROUND, BlockType.CRACKED: CRACKED, BlockType.SHOOTER: SHOOTER}

# Hintergrund-Ebene: Steine ohne Hitbox, die hinter den normalen Blöcken liegen
BACK_ROCK = "B"
BACK_CHARS = {BACK_ROCK}

# Wasser-Ebene: liegt über allem (halb durchsichtig), ohne Hitbox
WATER = "W"  # Wasser: macht den Stein und die Schleime langsamer
SUSPICIOUS_WATER = "S"  # verdächtiges Wasser: wie Wasser, aber ein Lotus springt heraus
WATER_CHARS = {WATER, SUSPICIOUS_WATER}

GOAL_WIDTH_CELLS = 2
GOAL_HEIGHT_CELLS = 3
BOSS_MARGIN_COLS = 2  # so weit muss die Mitte des Bosses vom Levelrand weg sein (er ist ca. 3 x 4 Felder groß)
BOSS_MARGIN_ROWS = 2


MIN_WIDTH = config.LEVEL_WIDTH_BLOCKS  # kürzer als 100 Blöcke wird kein Level
MAX_WIDTH = 2000  # länger wird kein Level


class LevelLayout:
    """Ein Level als Raster: Blöcke, Startfeld, Ziel, Schleime, Waldwächter und Gleitsteine"""

    def __init__(self, width=config.LEVEL_WIDTH_BLOCKS):
        self.width = max(MIN_WIDTH, min(MAX_WIDTH, int(width)))
        self.height = config.LEVEL_HEIGHT_BLOCKS
        self.cells = [[EMPTY] * self.width for _ in range(self.height)]  # cells[zeile][spalte]
        self.back = [[EMPTY] * self.width for _ in range(self.height)]   # Hintergrund-Ebene, genauso
        self.water = [[EMPTY] * self.width for _ in range(self.height)]  # Wasser-Ebene, genauso
        self.player = (2, self.height - 4)
        self.goal = (self.width - 4, self.height - 4)
        self.escape_pod = False  # True: das Ziel ist eine Rettungskapsel (mit Countdown)
        self.enemies = set()
        self.guards = set()  # Waldwächter: (Spalte, Zeile) des Felds, in dem er schwebt
        self.crystals = set()  # Felder aus guards, in denen statt des Waldwächters ein Killer Crystal schwebt
        self.minions = set()  # Felder aus guards, in denen statt des Waldwächters ein SLIMERS MINION schwebt
        self.sliders = {}  # Gleitsteine: (Spalte, Zeile) -> Richtung ("right", "down", "left", "up")
        # Felder der Gleitsteine, die Alpha-Gleitsteine sind (zählt nur, wo auch in sliders einer steht)
        self.alpha_sliders = set()
        self.desert_slimes = set()  # Felder aus enemies, auf denen ein Wüstenschleim sitzt
        self.powerups = {}  # Power-ups: (Spalte, Zeile) -> Art ("invincible")
        self.boss = None  # (Spalte, Zeile) der Mitte des Bosses - mit Boss gibt es kein Ziel
        self.boss_type = None  # "slimer" / "empress" / "demon" / "sphere" / "crystal" - None: der Boss des Bioms
        self.biome = None  # "stone" / "forest" - None: die Welt des Levels

    def copy(self):
        other = LevelLayout(self.width)
        other.cells = [row[:] for row in self.cells]
        other.back = [row[:] for row in self.back]
        other.water = [row[:] for row in self.water]
        other.player = self.player
        other.goal = self.goal
        other.escape_pod = self.escape_pod
        other.enemies = set(self.enemies)
        other.guards = set(self.guards)
        other.crystals = set(self.crystals)
        other.minions = set(self.minions)
        other.sliders = dict(self.sliders)
        other.alpha_sliders = set(self.alpha_sliders)
        other.desert_slimes = set(self.desert_slimes)
        other.powerups = dict(self.powerups)
        other.boss = self.boss
        other.boss_type = self.boss_type
        other.biome = self.biome
        return other

    def resize(self, width):
        """Level länger oder kürzer machen (rechts Spalten anhängen oder abschneiden).
        Was abgeschnitten wird, ist weg; Start und Ziel rücken notfalls nach links."""
        width = max(MIN_WIDTH, min(MAX_WIDTH, int(width)))
        for grid in (self.cells, self.back, self.water):
            for r, row in enumerate(grid):
                grid[r] = row[:width] + [EMPTY] * (width - len(row))
        self.width = width
        self.enemies = {(c, r) for c, r in self.enemies if c < width}
        self.desert_slimes = {cell for cell in self.desert_slimes if cell in self.enemies}
        self.guards = {(c, r) for c, r in self.guards if c < width}
        self.crystals = {cell for cell in self.crystals if cell in self.guards}
        self.minions = {cell for cell in self.minions if cell in self.guards}
        self.sliders = {(c, r): d for (c, r), d in self.sliders.items() if c < width}
        self.alpha_sliders = {cell for cell in self.alpha_sliders if cell in self.sliders}
        self.powerups = {(c, r): kind for (c, r), kind in self.powerups.items() if c < width}
        self.player = (min(self.player[0], width - 1), self.player[1])
        self.goal = self.clamp_goal(*self.goal)
        if self.boss is not None:
            self.boss = self.clamp_boss(*self.boss)

    def in_bounds(self, col, row):
        return 0 <= col < self.width and 0 <= row < self.height

    def is_desert_slime(self, cell):
        """Sitzt auf diesem Feld ein Wüstenschleim?"""
        return cell in self.enemies and cell in self.desert_slimes

    def is_crystal(self, cell):
        """Schwebt auf diesem Feld ein Killer Crystal (statt eines Waldwächters)?"""
        return cell in self.guards and cell in self.crystals

    def is_minion(self, cell):
        """Schwebt auf diesem Feld ein SLIMERS MINION (statt eines Waldwächters)?"""
        return cell in self.guards and cell in self.minions and cell not in self.crystals

    def guard_kind(self, cell):
        """Was auf diesem Wächter-Feld schwebt: "guard" (Waldwächter), "crystal" oder "minion" - None: nichts"""
        if cell not in self.guards:
            return None
        return "crystal" if self.is_crystal(cell) else "minion" if self.is_minion(cell) else "guard"

    def set_guard_kind(self, cell, kind):
        """Auf diesem Feld schwebt ab jetzt ein Wächter dieser Art ("guard", "crystal", "minion")"""
        self.guards.add(cell)
        (self.crystals.add if kind == "crystal" else self.crystals.discard)(cell)
        (self.minions.add if kind == "minion" else self.minions.discard)(cell)

    def remove_guard(self, cell):
        self.guards.discard(cell)
        self.crystals.discard(cell)
        self.minions.discard(cell)

    def is_alpha_slider(self, cell):
        """Steht auf diesem Feld ein Alpha-Gleitstein?"""
        return cell in self.sliders and cell in self.alpha_sliders

    def get(self, col, row):
        return self.cells[row][col] if self.in_bounds(col, row) else EMPTY

    def set(self, col, row, char):
        if self.in_bounds(col, row):
            self.cells[row][col] = char

    def get_back(self, col, row):
        return self.back[row][col] if self.in_bounds(col, row) else EMPTY

    def set_back(self, col, row, char):
        if self.in_bounds(col, row):
            self.back[row][col] = char

    def get_water(self, col, row):
        return self.water[row][col] if self.in_bounds(col, row) else EMPTY

    def set_water(self, col, row, char):
        if self.in_bounds(col, row):
            self.water[row][col] = char

    def clamp_goal(self, col, row):
        """Ziel-Feld (unten links) so begrenzen, dass das ganze Ziel im Level liegt"""
        col = max(0, min(self.width - GOAL_WIDTH_CELLS, col))
        row = max(GOAL_HEIGHT_CELLS - 1, min(self.height - 1, row))
        return col, row

    def clamp_boss(self, col, row):
        """Boss-Feld so begrenzen, dass der ganze Boss im Level liegt"""
        col = max(BOSS_MARGIN_COLS, min(self.width - 1 - BOSS_MARGIN_COLS, col))
        row = max(BOSS_MARGIN_ROWS, min(self.height - 1 - BOSS_MARGIN_ROWS, row))
        return col, row

    def drop_to_floor(self, col, row, width_cells=1):
        """Feld direkt über dem ersten Block unterhalb von (col, row). Ohne Boden: unverändert."""
        for r in range(max(0, row), self.height):
            if any(self.get(c, r) != EMPTY for c in range(col, col + width_cells)):
                return max(0, r - 1)
        return row

    # ------------------------------------------------------------ JSON

    def to_dict(self):
        data = {
            "rows": ["".join(row) for row in self.cells],
            "background": ["".join(row) for row in self.back],
            "water": ["".join(row) for row in self.water],
            "player": list(self.player),
            "goal": list(self.goal),
            "enemies": [list(cell) + (["desert"] if self.is_desert_slime(cell) else [])
                        for cell in sorted(self.enemies)],
        }
        if self.guards:  # (nur wenn es welche gibt - ältere Level bleiben beim Speichern gleich)
            data["guards"] = [list(cell) + ([] if self.guard_kind(cell) == "guard" else [self.guard_kind(cell)])
                              for cell in sorted(self.guards)]
        if self.sliders:  # (genauso)
            data["sliders"] = [[col, row, direction] + (["alpha"] if self.is_alpha_slider((col, row)) else [])
                               for (col, row), direction in sorted(self.sliders.items())]
        if self.powerups:  # (genauso)
            data["powerups"] = [[col, row, kind] for (col, row), kind in sorted(self.powerups.items())]
        if self.boss is not None:
            data["boss"] = list(self.boss)
            if self.boss_type is not None:
                data["boss_type"] = self.boss_type
        if self.biome is not None:  # (nur wenn es anders ist - ältere Level bleiben gleich)
            data["biome"] = self.biome
        if self.escape_pod:  # (genauso)
            data["escape_pod"] = True
        return data

    @classmethod
    def from_dict(cls, data):
        rows = data["rows"]
        layout = cls(max((len(row) for row in rows), default=config.LEVEL_WIDTH_BLOCKS))
        for r in range(min(len(rows), layout.height)):
            for c, char in enumerate(rows[r][:layout.width]):
                if char in CHAR_TO_BLOCK:
                    layout.cells[r][c] = char
        water_rows = data.get("water", [])  # ältere Level-Dateien haben keine Wasser-Ebene
        for r in range(min(len(water_rows), layout.height)):
            for c, char in enumerate(water_rows[r][:layout.width]):
                if char in WATER_CHARS:
                    layout.water[r][c] = char
        back_rows = data.get("background", [])  # ältere Level-Dateien haben keine Hintergrund-Ebene
        for r in range(min(len(back_rows), layout.height)):
            for c, char in enumerate(back_rows[r][:layout.width]):
                if char in BACK_CHARS:
                    layout.back[r][c] = char
                elif char in WATER_CHARS:
                    # Wasser lag am 8.12. kurz in der Hintergrund-Ebene (das ist dann das neuere)
                    layout.water[r][c] = char
        col, row = (int(v) for v in data["player"])
        if layout.in_bounds(col, row):
            layout.player = (col, row)
        layout.goal = layout.clamp_goal(*(int(v) for v in data["goal"]))
        for cell in data.get("enemies", []):
            col, row = int(cell[0]), int(cell[1])
            if layout.in_bounds(col, row):
                layout.enemies.add((col, row))
                if len(cell) > 2 and cell[2] == "desert":
                    layout.desert_slimes.add((col, row))  # Wüstenschleim
        for cell in data.get("guards", []):  # (ältere Level-Dateien haben keine Waldwächter)
            col, row = int(cell[0]), int(cell[1])
            if layout.in_bounds(col, row):
                layout.guards.add((col, row))
                if len(cell) > 2 and cell[2] == "crystal":
                    layout.crystals.add((col, row))  # Killer Crystal
                elif len(cell) > 2 and cell[2] == "minion":
                    layout.minions.add((col, row))  # SLIMERS MINION
        for entry in data.get("sliders", []):  # (ältere Level-Dateien haben keine Gleitsteine)
            col, row = int(entry[0]), int(entry[1])
            direction = entry[2] if len(entry) > 2 and entry[2] in SLIDER_DIRECTIONS else "right"
            if layout.in_bounds(col, row):
                layout.sliders[(col, row)] = direction
                if len(entry) > 3 and entry[3] == "alpha":
                    layout.alpha_sliders.add((col, row))  # Alpha-Gleitstein
        for entry in data.get("powerups", []):  # (ältere Level-Dateien haben keine Power-ups)
            col, row = int(entry[0]), int(entry[1])
            kind = entry[2] if len(entry) > 2 else POWERUP_KINDS[0]
            if layout.in_bounds(col, row) and kind in POWERUP_KINDS:
                layout.powerups[(col, row)] = kind
        if data.get("boss") is not None:
            layout.boss = layout.clamp_boss(*(int(v) for v in data["boss"]))
        if data.get("boss_type") in BOSS_IDS:
            layout.boss_type = data["boss_type"]
        if data.get("biome") in BIOME_IDS:
            layout.biome = data["biome"]
        layout.escape_pod = data.get("escape_pod") is True
        return layout


def level_path(level_number):
    return os.path.join(LEVELS_DIR, f"level_{level_number:02d}.json")


def load_layout(level_number):
    """Level aus der Datei laden. None, wenn es keine (gültige) Datei gibt."""
    path = level_path(level_number)
    if not os.path.exists(path):
        return None
    try:
        with open(path, "r", encoding="utf-8") as f:
            return LevelLayout.from_dict(json.load(f))
    except (OSError, ValueError, KeyError, TypeError, IndexError) as e:
        print(f"[WARNUNG] {path} ist fehlerhaft, nehme das erzeugte Level: {e}")
        return None


def save_layout(level_number, layout):
    os.makedirs(LEVELS_DIR, exist_ok=True)
    with open(level_path(level_number), "w", encoding="utf-8") as f:
        json.dump(layout.to_dict(), f, indent=1)


def generated_layout(level_number):
    """Das automatisch erzeugte Level als Raster (Startpunkt für den Editor)"""
    if level_number == config.FINAL_LEVEL:
        from world.final_level import final_layout  # Welt 7: das Level FINAL (hier importiert: Import-Kreis)
        return final_layout()
    if level_number > config.LEVELS_PER_WORLD:
        # Welt 2 und weiter: Level aus den Bausteinen von level_extend.py
        # (das Skript gibt es nur am PC - im Browser liegen die Level als Dateien bei)
        try:
            import level_extend
            return level_extend.new_level(level_number)
        except ImportError:
            level_number = (level_number - 1) % config.LEVELS_PER_WORLD + 1
    from world.level import Level  # hier importiert, sonst gibt es einen Import-Kreis
    data = Level._create_level_data(level_number)
    layout = LevelLayout()
    size = config.BLOCK_SIZE

    for x in range(data.get_width()):
        for y in range(data.get_height()):
            char = BLOCK_TO_CHAR.get(data.get_block(x, y))
            if char:
                layout.set(x, data.get_height() - 1 - y, char)  # LibGDX: y=0 unten

    # Spawn-Punkte sind LibGDX-Pixel (y von unten) -> Felder, dann auf den Boden fallen lassen
    spawn = data.get_player_spawn()
    col = int(spawn.x // size)
    pixel_y = config.WINDOW_HEIGHT - spawn.y - config.PLAYER_SIZE
    layout.player = (col, layout.drop_to_floor(col, int(pixel_y // size)))

    for spawn in data.get_enemy_spawns():
        col = int(spawn.x // size)
        pixel_y = config.WINDOW_HEIGHT - spawn.y - config.ENEMY_SIZE
        layout.enemies.add((col, layout.drop_to_floor(col, int(pixel_y // size))))

    # Ziel: Unterkante im Spiel liegt bei WINDOW_HEIGHT - goal.y -> auf den Boden stellen
    goal = data.get_goal_position()
    bottom_row = int((config.WINDOW_HEIGHT - goal.y - 1) // size)
    col, row = layout.clamp_goal(int(goal.x // size), bottom_row)
    layout.goal = layout.clamp_goal(col, layout.drop_to_floor(col, row, GOAL_WIDTH_CELLS))
    return layout
