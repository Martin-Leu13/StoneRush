"""
Wie gefährlich die Sprünge in einem Level sind (für die Schwierigkeit in community.py: difficulty).

Gesucht wird der leichteste Weg vom Start zum Ziel (bzw. zum Boss). Der Stein kann laufen, fallen,
schwimmen, rissige Blöcke wegrammen und springen. Jeder Sprung kostet Gefahr-Punkte:
- über einen Abgrund (fällt man dort hinein, ist ein Leben weg): je weiter, desto mehr - geht es nur
  noch mit Dash im Sprung, besonders viel
- hoch hinauf: 2 Blöcke etwas, 3 Blöcke (gerade noch zu schaffen) viel
Laufen, Fallen und kleine Hüpfer ohne Abgrund kosten nichts. Die Summe der Punkte auf dem leichtesten
Weg ist die Sprung-Gefahr. Findet die Suche keinen Weg (z.B. weil man einen Gleitstein braucht),
zählen einfach alle Abgründe im Level.

Die Sprungweiten kommen aus der Physik des Steins (config.py): Er springt gut 3 Blöcke hoch, beim
Laufen gut 6 Blöcke weit, mit Dash (500 statt 200 px/s) etwa 15.
"""
import heapq
import math
import config
from world.level_file import GROUND, CRACKED, SHOOTER, WATER_CHARS

SOLID = (GROUND, CRACKED, SHOOTER)  # (auf einem Shooter kann man stehen)
MAX_UP = 3  # so viele Blöcke hoch springt der Stein höchstens (100 px, ein Block = 32 px)
MAX_DROP = 12  # so tief schauen wir beim Springen nach unten nach einem Landeplatz
UP_COST = {0: 0.0, 1: 0.0, 2: 0.4, 3: 1.2}  # hoch hinauf springen
GAP_EASY = 0.4  # ein ganz kurzer Sprung über einen Abgrund ...
GAP_WALK = 2.0  # ... einer, der beim Laufen gerade noch reicht ...
GAP_DASH = 4.0  # ... und einer, der nur mit Dash im Sprung gerade noch reicht


def air_time(rise):
    """So lange (s) ist der Stein in der Luft, bis er rise Blöcke höher (negativ: tiefer) landet -
    None, wenn er so hoch nicht kommt"""
    v, g, size = -config.PLAYER_JUMP_VELOCITY, config.GRAVITY, config.BLOCK_SIZE
    root = v * v - 2 * g * rise * size
    if root < 0:
        return None
    return (v + math.sqrt(root)) / g


def reach(rise, speed):
    """So viele Blöcke weit kommt der Stein im Sprung (mit dieser Geschwindigkeit in px/s)"""
    t = air_time(rise)
    return 0.0 if t is None else speed * t / config.BLOCK_SIZE


def flight(blocks):
    """So weit (Blöcke) fliegt der Stein über eine Lücke von blocks Spalten wirklich: Er kann an der
    Kante fast einen ganzen Block überstehen und landet, sobald er den Rand drüben berührt"""
    return max(0.1, blocks - 0.9)


def gap_cost(blocks, rise=0):
    """Gefahr eines Sprungs über einen Abgrund, der blocks Blöcke weit ist - None, wenn es nicht geht"""
    walk, dash = reach(rise, config.PLAYER_SPEED), reach(rise, config.PLAYER_RAM_SPEED)
    distance = flight(blocks)
    if distance <= walk:
        return GAP_EASY + (GAP_WALK - GAP_EASY) * (distance / max(walk, 0.1)) ** 2
    if distance <= dash:
        return GAP_WALK + (GAP_DASH - GAP_WALK) * (distance - walk) / max(dash - walk, 0.1)
    return None


class _Grid:
    """Das Level als Raster für die Suche (einmal vorberechnet, damit es auch bei 2000 Blöcken schnell geht)"""

    def __init__(self, layout):
        self.width, self.height = layout.width, layout.height
        w, h = self.width, self.height
        self.cells = [[layout.cells[r][c] for r in range(h)] for c in range(w)]  # [Spalte][Zeile]
        self.wet = [[layout.water[r][c] in WATER_CHARS for r in range(h)] for c in range(w)]
        # deadly[c][r]: fällt man in Spalte c ab Zeile r aus dem Level? (kein Block, kein Wasser darunter)
        self.deadly_from = []
        for c in range(w):
            column = [False] * (h + 1)
            column[h] = True
            for r in range(h - 1, -1, -1):
                column[r] = column[r + 1] and self.cells[c][r] not in SOLID and not self.wet[c][r]
            self.deadly_from.append(column)
        self.rest_rows = [[r for r in range(h) if self.resting(c, r)] for c in range(w)]

    def solid(self, col, row):
        """Darauf kann man stehen, dagegen stößt man den Kopf (Block oder rissiger Block)"""
        if not 0 <= col < self.width:
            return True
        if row < 0 or row >= self.height:
            return False
        return self.cells[col][row] in SOLID

    def wall(self, col, row):
        """Hält den Stein seitlich auf (rissige Blöcke rammt er weg)"""
        if not 0 <= col < self.width:
            return True
        return 0 <= row < self.height and self.cells[col][row] == GROUND

    def water(self, col, row):
        return 0 <= col < self.width and 0 <= row < self.height and self.wet[col][row]

    def resting(self, col, row):
        """Kann der Stein hier bleiben? (steht auf einem Block oder schwimmt)"""
        return not self.solid(col, row) and (self.solid(col, row + 1) or self.water(col, row))

    def settle(self, col, row):
        """Wo der Stein landet, wenn er hier losfällt - None, wenn er aus dem Level fällt"""
        while not self.resting(col, row):
            row += 1
            if row >= self.height or self.solid(col, row):
                return None
        return row

    def deadly(self, col, row):
        """Fällt man in dieser Spalte ab hier aus dem Level?"""
        return self.deadly_from[col][max(0, min(self.height, row))]


def _target(layout):
    """Ziel der Suche: (erste Spalte, letzte Spalte)"""
    if layout.boss is not None:
        col = layout.boss[0]
        return col - 3, col + 3
    col = layout.goal[0]
    return col, col + 1


MAX_DX = int(reach(0, config.PLAYER_RAM_SPEED)) + 2  # so weit (Spalten) schauen wir beim Springen


def jump_danger(layout):
    """Sprung-Gefahr auf dem leichtesten Weg vom Start zum Ziel (Summe der Punkte, siehe oben)"""
    grid = _Grid(layout)
    col, row = layout.player
    start = grid.settle(col, row) if 0 <= col < grid.width and not grid.solid(col, row) else None
    if start is None:
        return _all_gaps(grid)
    first, last = _target(layout)
    best = {(col, start): 0.0}
    queue = [(0.0, col, start)]
    while queue:
        cost, col, row = heapq.heappop(queue)
        if cost > best.get((col, row), math.inf):
            continue
        if first <= col <= last:
            return cost
        for target, step in _moves(grid, col, row):
            total = cost + step
            if total < best.get(target, math.inf) - 1e-9:
                best[target] = total
                heapq.heappush(queue, (total, *target))
    return _all_gaps(grid)


def _moves(grid, col, row):
    """Wohin der Stein von hier kommt: [((Spalte, Zeile), Gefahr), ...]"""
    moves = []
    edge = {}
    for d in (-1, 1):  # laufen (rissige Blöcke wegrammen) und herunterfallen
        land = None if grid.wall(col + d, row) else grid.settle(col + d, row)
        if land is not None:
            moves.append(((col + d, land), 0.0))
        edge[d] = land != row  # hier geht es nicht eben weiter: Wand, Stufe hinunter oder Abgrund
    if grid.water(col, row - 1) and not grid.solid(col, row - 1):
        moves.append(((col, row - 1), 0.0))  # nach oben schwimmen
    if grid.solid(col, row - 1):
        return moves  # kein Platz zum Springen
    for d in (-1, 1):
        for dist in range(1, MAX_DX + 1):
            new_col = col + d * dist
            if not 0 <= new_col < grid.width:
                break
            for new_row in grid.rest_rows[new_col]:
                rise = row - new_row
                if rise > MAX_UP or -rise > MAX_DROP:
                    continue
                if rise <= 0 and (dist == 1 or not edge[d]):
                    continue  # eben oder hinunter springt man nur an einer Kante (sonst einfach laufen)
                step = _jump(grid, col, row, new_col, new_row, rise, d)
                if step is not None:
                    moves.append(((new_col, new_row), step))
    return moves


def _jump(grid, col, row, new_col, new_row, rise, d):
    """Gefahr eines Sprungs von (col, row) nach (new_col, new_row) - None, wenn es nicht geht"""
    blocks = abs(new_col - col) - 1  # so viele Spalten liegen dazwischen
    if flight(blocks) > reach(rise, config.PLAYER_RAM_SPEED):
        return None  # so weit kommt er nicht einmal mit Dash
    high = min(row, new_row)  # auf dieser Höhe muss der Weg frei sein
    deadly = False
    for x in range(col + d, new_col, d):
        if grid.wall(x, high) or grid.wall(x, high - 1):
            return None  # eine Wand im Weg
        if grid.deadly(x, high):
            deadly = True
    if rise > 0 and grid.solid(new_col, new_row - 1):
        return None
    cost = UP_COST.get(max(0, rise), 0.0)
    if deadly:
        gap = gap_cost(blocks, rise)
        if gap is None:
            return None
        cost += gap
    return cost


def _all_gaps(grid):
    """Ohne Weg: alle Abgründe (Spalten ohne Block und Wasser) zählen, als Sprünge auf gleicher Höhe"""
    total, run = 0.0, 0
    for col in range(grid.width + 1):
        if col < grid.width and grid.deadly(col, 0):
            run += 1
            continue
        if run:
            total += gap_cost(run) or GAP_DASH
            run = 0
    return total
