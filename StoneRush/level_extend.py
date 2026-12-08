"""
Level verlängern: schiebt kurz vor dem Ziel einen automatisch erzeugten Abschnitt ein.
Der Anfang des Levels und das Ende mit dem Ziel bleiben, wie sie sind - der neue Teil
beginnt genau dort, wo man bisher auf der Plattform vor dem Ziel gelandet ist.

Starten:   .venv\\Scripts\\python level_extend.py           alle Level auf ihre Länge bringen
                                                            (Level 1: 155 Blöcke ... Level 10: 200)
           .venv\\Scripts\\python level_extend.py 3 40      Level 3 um 40 Blöcke verlängern

Der neue Abschnitt besteht aus Bausteinen: Lücken, Stufen, Riss-Wände (mit Hintergrund-
Steinen dahinter), Säulen, Höhlen, schwebende Plattformen und Treppen. Je höher das Level,
desto breiter die Lücken und desto mehr Schleime. Alles ist mit normalem Springen
(Lücken bis 4 Blöcke, Stufen bis 2 Blöcke hoch) und Rammen zu schaffen.
Danach kann man alles im Level-Editor weiter verändern.
"""
import random
import sys
import config
from world import level_file
from world.level_file import EMPTY, GROUND, CRACKED, BACK_ROCK, LevelLayout

HEIGHT = config.LEVEL_HEIGHT_BLOCKS
MIN_TOP = 11  # höchste Bodenhöhe im neuen Abschnitt (Zeile, 0 = oben)
MAX_TOP = 17  # tiefste Bodenhöhe (darunter mindestens 3 Zeilen Boden)


def target_width(level_number):
    """So lang soll ein Level werden: Level 1 155 Blöcke, jedes Level 5 mehr (Level 10: 200)"""
    return 150 + 5 * level_number


# ------------------------------------------------------------------ Einfügestelle

def ground_top(layout, col):
    """Oberste feste Zeile, wenn die Spalte ab da bis ganz unten fest und darüber leer ist - sonst None"""
    top = next((r for r in range(HEIGHT) if layout.get(col, r) != EMPTY), None)
    if top is None or any(layout.get(col, r) == EMPTY for r in range(top, HEIGHT)):
        return None
    return top


def _empty_column(layout, col):
    return all(layout.get(col, r) == EMPTY and layout.get_back(col, r) == EMPTY for r in range(HEIGHT))


def goal_tower(layout):
    """Spalten eines schmalen Sockels (Turm), auf dem das Ziel steht - sonst leer.
    Steht das Ziel auf normalem, breitem Boden, gibt es keinen Turm."""
    goal_col, goal_row = layout.goal
    top = ground_top(layout, goal_col)
    if top is None or top < goal_row:
        return range(0)
    left = right = goal_col
    while left - 1 >= 0 and ground_top(layout, left - 1) == top:
        left -= 1
    while right + 1 < layout.width and ground_top(layout, right + 1) == top:
        right += 1
    if right - left + 1 > 8:
        return range(0)
    # nur ein Turm, wenn er deutlich höher ist als der Boden links davor
    before = next((t for t in (ground_top(layout, c) for c in range(left - 1, -1, -1)) if t is not None), None)
    if before is None or before - top < 3:
        return range(0)
    return range(left, right + 1)


def find_seam(layout):
    """Stelle (Spalte, Bodenhöhe), an der der neue Abschnitt eingeschoben wird - oder None.

    Gesucht wird von der Ziel-Spalte aus nach links eine Spalte mit ganz normalem Boden,
    links davon ebenso hoher Boden oder eine Lücke. So wird nichts zerschnitten
    (z.B. eine Burg oder ein Turm mit dem Ziel), und wer bisher an dieser Stelle gelandet ist,
    landet jetzt auf dem Anfang des neuen Abschnitts."""
    goal_col = layout.goal[0]
    tower = goal_tower(layout)
    busy = set(layout.enemies) | {layout.player}
    for seam in range(goal_col, max(goal_col - 40, 2), -1):
        if seam in tower:
            continue  # der Turm mit dem Ziel bleibt ganz und am Ende
        top = ground_top(layout, seam)
        if top is None or top < 6:
            continue
        left = seam - 1
        if not (ground_top(layout, left) == top or _empty_column(layout, left)):
            continue
        if any(c in (left, seam) for c, _ in busy):
            continue
        return seam, top
    return None


# ------------------------------------------------------------------ neuer Abschnitt

class Section:
    """Der neue Abschnitt als Raster (Spalte 0 = gleich rechts von der Einfügestelle)"""

    def __init__(self, width):
        self.width = width
        self.cells = [[EMPTY] * width for _ in range(HEIGHT)]
        self.back = [[EMPTY] * width for _ in range(HEIGHT)]
        self.enemies = set()
        self.tops = [None] * width  # Bodenhöhe pro Spalte (None = Lücke/Abgrund)

    def ground(self, col, top, char=GROUND, depth=None):
        """Boden ab Zeile 'top' - bis ganz unten oder nur 'depth' Zeilen dick (schwebend)"""
        if 0 <= col < self.width:
            bottom = HEIGHT if depth is None else min(HEIGHT, top + depth)
            for r in range(top, bottom):
                self.cells[r][col] = char
            self.tops[col] = top

    def block(self, col, row, char=GROUND):
        if 0 <= col < self.width and 0 <= row < HEIGHT:
            self.cells[row][col] = char

    def stone(self, col, row):
        """Hintergrund-Stein"""
        if 0 <= col < self.width and 0 <= row < HEIGHT:
            self.back[row][col] = BACK_ROCK


class Generator:
    """Baut den Abschnitt aus Bausteinen, von links nach rechts"""

    def __init__(self, width, seam_top, level_number, style, rng):
        self.s = Section(width)
        self.x = 0
        self.top = seam_top
        self.seam_top = seam_top
        # Liegt die Einfügestelle hoch oben (z.B. Ziel auf einem Turm), wird der ganze Abschnitt
        # ein schwebender Weg in dieser Höhe statt eines riesigen Felsklotzes bis zum Boden
        self.floating = seam_top < MIN_TOP
        if self.floating:
            self.min_top, self.max_top, self.depth = max(4, seam_top - 3), seam_top + 3, 2
        else:
            self.min_top, self.max_top, self.depth = MIN_TOP, max(MAX_TOP, seam_top), None
        self.rng = rng
        self.difficulty = (level_number - 1) / max(1, config.LEVEL_COUNT - 1)  # 0 ... 1
        self.style = style

    # --- Bausteine (jeder beginnt bei self.x auf Bodenhöhe self.top)

    def flat(self, length, enemies=None, safe_start=0):
        """Ebener Boden, eventuell mit Schleimen"""
        start = self.x
        for i in range(length):
            self.s.ground(self.x + i, self.top, depth=self.depth)
        self.x += length
        if enemies is None:
            enemies = self._enemy_count(length)
        spots = list(range(start + 1 + safe_start, start + length - 1))
        self.rng.shuffle(spots)
        placed = []
        for col in spots:
            if len(placed) >= enemies:
                break
            if all(abs(col - other) >= 2 for other in placed):
                placed.append(col)
                self.s.enemies.add((col, self.top - 1))

    def plain(self):
        """Ein Stück ebener Boden"""
        self.flat(self.rng.randint(4, 8))

    def gap(self):
        """Lücke im Boden, dahinter gleich hoch, eine Stufe höher oder tiefer"""
        width = self.rng.choice([2, 3] if self.difficulty < 0.4 else [2, 3, 3, 4])
        change = self.rng.choice([0, 0, -1, 1, 2])
        new_top = self.top + change
        if not self.min_top <= new_top <= self.max_top:
            change, new_top = 0, self.top
        if change < 0:
            width = min(width, 3)  # nach oben springt man nicht so weit
        self.x += width  # Abgrund
        self.top = new_top
        self.flat(self.rng.randint(3, 6), safe_start=1)

    def step(self):
        """Stufe hoch oder runter (höchstens 2 Blöcke)"""
        change = self.rng.choice([-2, -1, -1, 1, 1, 2])
        new_top = self.top + change
        if not self.min_top <= new_top <= self.max_top:
            new_top = self.top - change
        if not self.min_top <= new_top <= self.max_top:
            new_top = self.top
        self.top = new_top
        self.flat(self.rng.randint(3, 6))

    def cracked_wall(self):
        """Wand aus rissigen Blöcken: zu hoch zum Drüberspringen -> rammen.
        Dahinter Hintergrund-Steine (sieht man, wenn die Wand kaputt ist)"""
        height = self.rng.choice([3, 4, 4, 5])
        thick = self.rng.choice([1, 1, 2])
        self.flat(2, enemies=0)
        for i in range(thick):
            col = self.x + i
            self.s.ground(col, self.top, depth=self.depth)
            for r in range(self.top - height, self.top):
                self.s.block(col, r, CRACKED)
                self.s.stone(col, r)
        self.x += thick
        self.flat(self.rng.randint(3, 5), safe_start=1)

    def pillar(self):
        """Säule aus festem Boden, 2 Blöcke hoch - drüberspringen"""
        width = self.rng.choice([1, 2])
        self.flat(2, enemies=0)
        for i in range(width):
            self.s.ground(self.x + i, self.top - 2, depth=None if self.depth is None else self.depth + 2)
        self.x += width
        self.flat(self.rng.randint(3, 5), safe_start=1)

    def cave(self):
        """Höhle: ein Felsdach über einem 2 Blöcke hohen Gang, drin Hintergrund-Steine
        und vielleicht eine rissige Sperre zum Rammen"""
        length = self.rng.randint(8, 13)
        thick = self.rng.randint(2, 3)
        roof = CRACKED if self.style == "cracked" and self.rng.random() < 0.5 else GROUND
        start = self.x
        self.flat(length, enemies=1 if self.rng.random() < 0.3 + 0.5 * self.difficulty else 0, safe_start=2)
        for col in range(start, start + length):
            for r in range(self.top - 2 - thick, self.top - 2):
                self.s.block(col, r, roof)
            for r in range(self.top - 2, self.top):
                self.s.stone(col, r)
            # Dach oben etwas unregelmäßig, damit es nach Fels aussieht
            if 0 < col - start < length - 1 and self.rng.random() < 0.35:
                self.s.block(col, self.top - 3 - thick, roof)
        if self.rng.random() < 0.6:
            gate = start + self.rng.randint(3, length - 3)
            for r in range(self.top - 2, self.top):
                self.s.block(gate, r, CRACKED)
            self.s.enemies.discard((gate, self.top - 1))
        self.flat(3, enemies=0)  # Ausgang ohne Dach: von hier kann man wieder hochspringen

    def platforms(self):
        """Schwebende Plattformen über dem Abgrund"""
        count = self.rng.randint(2, 4)
        height = self.top
        for i in range(count):
            gap = self.rng.choice([2, 2, 3])
            change = self.rng.choice([-1, 0, 1]) if i else -1
            height = max(self.min_top, min(self.max_top, height + change))
            if change < 0:
                gap = min(gap, 3)
            self.x += gap
            width = self.rng.randint(3, 5)
            for col in range(self.x, self.x + width):
                self.s.block(col, height)
            if width >= 4 and self.rng.random() < self.difficulty:
                self.s.enemies.add((self.x + width // 2, height - 1))
            self.x += width
        # weiter auf festem Boden, höchstens eine Stufe unter der letzten Plattform
        self.x += 2
        self.top = max(self.min_top, min(self.max_top, height + self.rng.choice([0, 1])))
        self.flat(self.rng.randint(3, 5), safe_start=1)

    def stairs(self):
        """Treppe hoch und wieder runter"""
        steps = self.rng.randint(2, 3)
        base = self.top
        for i in range(1, steps + 1):
            self.top = max(self.min_top, base - i)
            self.flat(2, enemies=0)
        for i in range(steps - 1, -1, -1):
            self.top = max(self.min_top, base - i)
            self.flat(2, enemies=0)

    # --- Planung

    def _enemy_count(self, length):
        per_block = 0.06 + 0.10 * self.difficulty  # Level 1: ca. 1 Schleim pro 16 Blöcke, Level 10: pro 6
        expected = length * per_block
        count = int(expected)
        if self.rng.random() < expected - count:
            count += 1
        return count

    CHUNKS = {
        # Name: (Gewicht, Platzbedarf in Spalten)
        "plain": (2.0, 8),
        "gap": (3.0, 10),
        "step": (2.0, 6),
        "cracked_wall": (2.0, 9),
        "pillar": (1.0, 9),
        "cave": (1.5, 16),
        "platforms": (1.0, 39),
        "stairs": (1.0, 12),
    }

    def _weights(self):
        weights = {name: w for name, (w, _) in self.CHUNKS.items()}
        weights["cave"] *= 0.5 + self.difficulty
        if self.floating:
            weights["cave"] = 0  # Höhlen brauchen Fels bis unten
            weights["platforms"] *= 3
        weights["platforms"] *= 0.3 + self.difficulty
        if self.style == "platforms":
            weights["platforms"] *= 4
            weights["gap"] *= 1.5
        elif self.style == "cracked":
            weights["cracked_wall"] *= 2.5
            weights["cave"] *= 1.5
        elif self.style == "caves":
            weights["cave"] *= 2.5
        return weights

    def _return_cost(self):
        """Spalten, die man schlimmstenfalls braucht, um wieder auf die Höhe der Einfügestelle
        zu kommen (Stufen von 2 Blöcken, je 3 Spalten breit)"""
        worst = max(abs(self.min_top - self.seam_top), abs(self.max_top - self.seam_top))
        return 3 * ((worst + 1) // 2)

    def build(self):
        width = self.s.width
        end_length = 5  # am Ende ebener Boden auf der Höhe der Einfügestelle
        self.flat(4, enemies=0)  # sichere Landung am Anfang
        last = None
        while True:
            weights = self._weights()
            if last in weights:
                weights[last] *= 0.3  # nicht zweimal dasselbe hintereinander
            names = [n for n in weights
                     if self.x + self.CHUNKS[n][1] + self._return_cost() + end_length <= width]
            if not names:
                break
            name = self.rng.choices(names, [weights[n] for n in names])[0]
            getattr(self, name)()
            last = name
        # zurück auf die Höhe der Einfügestelle (Stufen von höchstens 2)
        while self.top != self.seam_top:
            change = max(-2, min(2, self.seam_top - self.top))
            self.top += change
            self.flat(3, enemies=0)
        self.flat(width - self.x, enemies=0)  # Rest bis zum alten Level-Ende: ebener Boden
        return self.s


def level_style(layout, seam):
    """Grober Stil von Martins Teil: viele Plattformen, viele Risse, viele Höhlen - oder normal"""
    cols = range(seam)
    solid = sum(1 for r in range(HEIGHT) for c in cols if layout.get(c, r) != EMPTY)
    cracked = sum(1 for r in range(HEIGHT) for c in cols if layout.get(c, r) == CRACKED)
    back = sum(1 for r in range(HEIGHT) for c in cols if layout.get_back(c, r) == BACK_ROCK)
    floor = sum(1 for c in cols if layout.get(c, HEIGHT - 1) != EMPTY) / max(1, seam)
    if floor < 0.4:
        return "platforms"
    if solid and cracked / solid > 0.2:
        return "cracked"
    if back > 150:
        return "caves"
    return "normal"


def _background_pattern(layout, seam, top):
    """Deko im Hintergrund direkt über dem Boden (z.B. Zinnen) als Muster, das sich wiederholt:
    {Zeile: Liste der Zeichen einer Wiederholung} - nur für Zeilen, die eins haben"""
    # nur die Spalten direkt links der Einfügestelle, über deren Boden vorne nichts steht
    # (eine Säule o.ä. unterbricht das Muster)
    cols = []
    col = seam - 1
    while col >= 0 and len(cols) < 13 and all(layout.get(col, r) == EMPTY for r in range(top)):
        cols.insert(0, col)
        col -= 1
    patterns = {}
    for row in range(max(0, top - 3), top):
        values = [layout.get_back(c, row) for c in cols]
        if BACK_ROCK not in values:
            continue
        for period in range(1, 7):
            if len(values) >= 2 * period and all(values[-1 - k] == values[-1 - k - period]
                                                 for k in range(len(values) - period)):
                patterns[row] = values[-period:]
                break
    return patterns


def _gaps_have_back_rocks(layout, seam):
    """Hat Martin die Lücken in seinem Teil meist mit Hintergrund-Steinen aufgefüllt?"""
    gaps = [c for c in range(seam) if layout.get(c, HEIGHT - 1) == EMPTY]
    filled = [c for c in gaps if layout.get_back(c, HEIGHT - 1) == BACK_ROCK]
    return len(gaps) >= 5 and len(filled) >= 0.5 * len(gaps)


def _fill_gaps_with_back_rocks(section, seam_top):
    """Lücken im neuen Abschnitt unten mit Hintergrund-Steinen füllen, ab der Höhe des
    tieferen Bodens daneben (so wie in Martins Teil)"""
    tops = section.tops
    for col in range(section.width):
        if tops[col] is not None:
            continue
        left = next((tops[c] for c in range(col - 1, -1, -1) if tops[c] is not None), seam_top)
        right = next((tops[c] for c in range(col + 1, section.width) if tops[c] is not None), seam_top)
        for row in range(max(left, right), HEIGHT):
            if section.cells[row][col] == EMPTY:
                section.back[row][col] = BACK_ROCK


# ------------------------------------------------------------------ zusammensetzen

def extend_layout(layout, extra, level_number, seed=None):
    """Neues, um 'extra' Spalten längeres Level - oder None, wenn es keine gute Einfügestelle gibt"""
    extra = min(extra, level_file.MAX_WIDTH - layout.width)
    seam_info = find_seam(layout)
    if seam_info is None or extra < 20:
        return None
    seam, top = seam_info
    rng = random.Random(seed if seed is not None else 1000 + level_number)
    section = Generator(extra, top, level_number, level_style(layout, seam), rng).build()
    if _gaps_have_back_rocks(layout, seam):
        _fill_gaps_with_back_rocks(section, top)
    patterns = _background_pattern(layout, seam, top)

    new = LevelLayout(layout.width + extra)

    def shift(col):
        return col if col < seam else col + extra

    for r in range(HEIGHT):
        for c in range(layout.width):
            new.cells[r][shift(c)] = layout.cells[r][c]
            new.back[r][shift(c)] = layout.back[r][c]
        for i in range(extra):
            new.cells[r][seam + i] = section.cells[r][i]
            new.back[r][seam + i] = section.back[r][i]
    # Hintergrund-Muster (Zinnen o.ä.) über dem Boden in Höhe der Einfügestelle fortsetzen
    for row, pattern in patterns.items():
        for i in range(extra):
            if section.tops[i] == top and new.cells[row][seam + i] == EMPTY:
                new.back[row][seam + i] = pattern[i % len(pattern)]
    new.player = (shift(layout.player[0]), layout.player[1])
    new.goal = (shift(layout.goal[0]), layout.goal[1])
    new.enemies = {(shift(c), r) for c, r in layout.enemies}
    new.enemies |= {(seam + c, r) for c, r in section.enemies}
    new.seam = (seam, extra)  # nur zur Info (wird nicht gespeichert)
    return new


def main(args):
    if len(args) >= 2:
        jobs = [(int(args[0]), int(args[1]))]
    else:
        jobs = []
        for n in range(1, config.LEVEL_COUNT + 1):
            layout = level_file.load_layout(n)
            if layout is not None and layout.width < target_width(n):
                jobs.append((n, target_width(n) - layout.width))
    if not jobs:
        print("Alle Level haben schon ihre Länge - nichts zu tun.")
    for n, extra in jobs:
        layout = level_file.load_layout(n)
        if layout is None:
            print(f"Level {n}: keine Level-Datei (erst im Editor speichern)")
            continue
        longer = extend_layout(layout, extra, n)
        if longer is None:
            print(f"Level {n}: keine passende Stelle zum Einfügen gefunden - bleibt, wie es ist")
            continue
        level_file.save_layout(n, longer)
        seam, extra = longer.seam
        print(f"Level {n}: {layout.width} -> {longer.width} Blöcke "
              f"(neuer Abschnitt ab Spalte {seam}, {extra} Blöcke, "
              f"{sum(1 for c, _ in longer.enemies if seam <= c < seam + extra)} Schleime)")


if __name__ == "__main__":
    main(sys.argv[1:])
