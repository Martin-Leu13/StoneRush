"""
Werkzeuge zum Bauen eines Levels (LevelLayout, world/level_file.py) - für den Level-Maker im Spiel
(screens/level_maker.py, CUSTOM LEVELS -> CREATE). Dieselben Regeln wie in Martins Level-Editor
(level_editor.py): ein Block verdrängt Schleime und Gleitsteine, der Start steht nie in einem Block,
ein Boss ersetzt das Ziel, Hintergrund und Wasser sind eigene Ebenen ohne Hitbox.

Werkzeuge (ids wie in community.WORLD_TOOLS):
  ground, cracked          Boden, rissiger Block
  shooter                  Shooter (ein Block, der rote Laserkugeln schießt)
  enemy, desert            Schleim, Wüstenschleim
  guard, killer            Waldwächter, Killer Crystal
  slider, alpha            Gleitstein, Alpha-Gleitstein (nochmal antippen = drehen)
  player, goal             Start, Ziel
  slimer, empress, demon,  die Bosse
  sphere, crystal
  background               Hintergrund-Stein
  water, suspicious        Wasser, verdächtiges Wasser (mit Lotus)
  invincible               Power-up INVINCIBLE (rosa Smiley, macht unschlagbar)
  eraser                   Radierer
"""
from world.level_file import EMPTY, GROUND, CRACKED, SHOOTER, BACK_ROCK, WATER, SUSPICIOUS_WATER
from entities.sliding_block import next_direction

BLOCK_TOOLS = {"ground": GROUND, "cracked": CRACKED, "shooter": SHOOTER}  # (der Shooter ist ein Block)
SLIME_TOOLS = ("enemy", "desert")
GUARD_TOOLS = ("guard", "killer")  # Waldwächter und Killer Crystal
SLIDER_TOOLS = ("slider", "alpha")
BOSS_TOOLS = {"slimer": "slimer", "empress": "empress", "demon": "demon", "sphere": "sphere", "crystal": "crystal"}
BACK_TOOLS = {"background": BACK_ROCK}
WATER_TOOLS = {"water": WATER, "suspicious": SUSPICIOUS_WATER}
POWERUP_TOOLS = {"invincible": "invincible"}  # Werkzeug -> Art des Power-ups (entities/power_up.py)


def boss_cells(center):
    """Die Felder, die ein Boss (Mitte auf center) ungefähr bedeckt: 3 breit, 4 hoch"""
    col, row = center
    return [(c, r) for c in range(col - 1, col + 2) for r in range(row - 2, row + 2)]


class Placer:
    """Setzt und löscht Dinge in einem Level. Ein "Strich" ist ein Druck mit Maus oder Finger
    (begin_stroke, dann apply/erase für jedes Feld, über das man zieht)."""

    def __init__(self, layout):
        self.layout = layout
        self.slider_direction = "right"  # so gleitet der nächste Gleitstein
        self.erase_layer = None  # was dieser Strich löscht: "front", "back", "water", "boss" (None: noch offen)
        self.stroke_start = False  # erstes Feld des Strichs (Gleitstein drehen geht nur mit Antippen)

    def begin_stroke(self, tool):
        """Neuer Strich. Mit Hintergrund- oder Wasser-Werkzeug löscht man nur diese Ebene"""
        self.erase_layer = ("back" if tool in BACK_TOOLS else "water" if tool in WATER_TOOLS
                            else "boss" if tool in BOSS_TOOLS else None)
        self.stroke_start = True

    def _clear_figures(self, cell):
        layout = self.layout
        layout.enemies.discard(cell)
        layout.desert_slimes.discard(cell)
        layout.guards.discard(cell)
        layout.crystals.discard(cell)
        layout.sliders.pop(cell, None)
        layout.alpha_sliders.discard(cell)
        layout.powerups.pop(cell, None)

    def _occupied(self, cell):
        layout = self.layout
        return (layout.get(*cell) != EMPTY or cell == layout.player or cell in layout.enemies
                or cell in layout.guards or cell in layout.sliders or cell in layout.powerups)

    def apply(self, tool, col, row):
        """Werkzeug auf ein Feld anwenden. Gibt True zurück, wenn sich etwas geändert hat"""
        layout = self.layout
        cell = (col, row)
        if not layout.in_bounds(col, row):
            return False
        first, self.stroke_start = self.stroke_start, False
        if tool in BLOCK_TOOLS:
            char = BLOCK_TOOLS[tool]
            if cell == layout.player or layout.get(col, row) == char:
                return False
            layout.set(col, row, char)
            self._clear_figures(cell)
            return True
        if tool in SLIME_TOOLS:
            desert = tool == "desert"
            if cell in layout.enemies:  # ein Schleim der anderen Art wird zu dieser Art
                if layout.is_desert_slime(cell) == desert:
                    return False
                (layout.desert_slimes.add if desert else layout.desert_slimes.discard)(cell)
                return True
            if self._occupied(cell):
                return False
            layout.enemies.add(cell)
            if desert:
                layout.desert_slimes.add(cell)
            return True
        if tool in GUARD_TOOLS:
            crystal = tool == "killer"
            if cell in layout.guards:  # ein Wächter der anderen Art wird zu dieser Art
                if layout.is_crystal(cell) == crystal:
                    return False
                (layout.crystals.add if crystal else layout.crystals.discard)(cell)
                return True
            if self._occupied(cell):
                return False
            layout.guards.add(cell)
            (layout.crystals.add if crystal else layout.crystals.discard)(cell)
            return True
        if tool in SLIDER_TOOLS:
            alpha = tool == "alpha"
            if cell in layout.sliders:
                if not first:
                    return False
                if layout.is_alpha_slider(cell) != alpha:  # andere Art: wird zu dieser Art
                    (layout.alpha_sliders.add if alpha else layout.alpha_sliders.discard)(cell)
                    return True
                layout.sliders[cell] = self.slider_direction = next_direction(layout.sliders[cell])
                return True
            if self._occupied(cell):
                return False
            layout.sliders[cell] = self.slider_direction
            if alpha:
                layout.alpha_sliders.add(cell)
            return True
        if tool in POWERUP_TOOLS:
            kind = POWERUP_TOOLS[tool]
            if cell in layout.powerups:  # ein anderes Power-up wird zu diesem
                if layout.powerups[cell] == kind:
                    return False
                layout.powerups[cell] = kind
                return True
            if self._occupied(cell):
                return False
            layout.powerups[cell] = kind
            return True
        if tool == "player":
            if layout.get(col, row) != EMPTY or cell == layout.player:
                return False
            self._clear_figures(cell)
            layout.player = cell
            return True
        if tool == "goal":
            goal = layout.clamp_goal(col, row)
            if goal == layout.goal and layout.boss is None:
                return False
            layout.goal, layout.boss = goal, None  # Ziel statt Boss
            return True
        if tool in BOSS_TOOLS:
            boss = layout.clamp_boss(col, row)
            if boss == layout.boss and layout.boss_type == BOSS_TOOLS[tool]:
                return False
            layout.boss, layout.boss_type = boss, BOSS_TOOLS[tool]
            return True
        if tool in BACK_TOOLS:  # darf überall hin: hinter Blöcke, Figuren und unter Wasser
            if layout.get_back(col, row) == BACK_TOOLS[tool]:
                return False
            layout.set_back(col, row, BACK_TOOLS[tool])
            return True
        if tool in WATER_TOOLS:
            if layout.get_water(col, row) == WATER_TOOLS[tool]:
                return False
            layout.set_water(col, row, WATER_TOOLS[tool])
            return True
        return self.erase(col, row)  # Radierer

    def boss_at(self, col, row):
        boss = self.layout.boss
        return boss is not None and (col, row) in boss_cells(boss)

    def erase(self, col, row):
        """Das Vorderste auf dem Feld löschen (der ganze Strich bleibt bei derselben Ebene)"""
        layout = self.layout
        cell = (col, row)
        if not layout.in_bounds(col, row):
            return False
        self.stroke_start = False
        if self.erase_layer in (None, "boss") and self.boss_at(col, row):
            self.erase_layer = "boss"
            layout.boss = None  # das Ziel ist wieder da
            return True
        if self.erase_layer == "boss":
            return False
        has_front = layout.get(col, row) != EMPTY or cell in layout.enemies or cell in layout.guards \
            or cell in layout.sliders or cell in layout.powerups
        has_water = layout.get_water(col, row) != EMPTY
        has_back = layout.get_back(col, row) != EMPTY
        if self.erase_layer is None:
            self.erase_layer = ("front" if has_front else "water" if has_water else "back" if has_back else None)
            if self.erase_layer is None:
                return False
        if self.erase_layer == "water":
            if not has_water:
                return False
            layout.set_water(col, row, EMPTY)
            return True
        if self.erase_layer == "back":
            if not has_back:
                return False
            layout.set_back(col, row, EMPTY)
            return True
        if layout.get(col, row) != EMPTY:
            layout.set(col, row, EMPTY)
            return True
        if cell in layout.enemies or cell in layout.guards or cell in layout.sliders or cell in layout.powerups:
            self._clear_figures(cell)
            return True
        return False
