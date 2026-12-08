"""
Kleines Gehirn für die Schleime: Wenn ein Schleim nicht direkt zum Stein kommt (Wand zu hoch,
Lücke zu breit, Decke im Weg ...), sucht er sich einen Weg über mehrere Schritte - z.B. erst
zurück zur Treppe, runter in die Grube und auf der anderen Seite wieder hoch.

So denkt er:
- Ein "Feld" ist eine Stelle, an der ein Schleim stehen kann (frei, mit Block darunter,
  nicht im Wasser - im Wasser schwimmt er ohne Plan, siehe Enemy._swim).
- Von jedem Feld aus probiert er im Kopf: nach links/rechts laufen, über die Kante runterfallen
  und Sprünge mit verschiedenen Weiten. Die Sprünge werden genau wie im Spiel Bild für Bild
  vorausberechnet (mit Wänden und Decken), damit er dann auch wirklich dort landet.
- Dann sucht er (A*-Suche) den schnellsten Weg zum Feld des Steins - oder, wenn er da gar
  nicht hinkommt, zu dem Feld, das am nächsten dran ist.

Ein Level hat ein Gehirn für alle Schleime: Was einer schon durchgerechnet hat, wissen dann alle.
Damit das Spiel nie ruckelt, denken alle Schleime zusammen pro Bild höchstens THINK_TIME lang
nach - eine schwere Suche dauert dann eben ein paar Bilder ("er überlegt kurz"), auf einem
langsamen Handy ein paar mehr.
"""
import heapq
import math
import time
import config

DT = 1.0 / 60.0  # Sprünge werden in Schritten wie im Spiel gerechnet (60 Bilder pro Sekunde)
SIZE = config.BLOCK_SIZE
WALK_SPEED = config.ENEMY_CHASE_SPEED
JUMP_SPEEDS = (40.0, 80.0, 120.0)  # mit diesen Weiten (x-Geschwindigkeit) probiert er Sprünge aus
JUMP_PENALTY = 0.2  # s: Springen zählt etwas teurer als Laufen (lieber gehen, wenn es gleich schnell ist)
MIN_SUPPORT = 6  # px: so weit muss er bei einer geplanten Landung mindestens auf dem Block stehen
MAX_FLIGHT_FRAMES = 240
CENTER_EPS = 1e-6  # px: Mitte genau auf einer Feldgrenze zählt immer zum Feld rechts/unten
                   # (sonst entscheiden Rundungsfehler - und die schnelle Rechnung weicht ab)

THINK_TIME = 0.001  # s: so lange dürfen alle Schleime zusammen pro Bild nachdenken
SEARCH_MARGIN = 12  # Spalten: so weit links/rechts von Schleim und Stein wird noch gesucht
MAX_EXPANSIONS = 400  # danach gibt er auf (Weg zu verwinkelt)
FORGET_RANGE = 9  # Spalten: so weit um einen zerstörten Block herum wird neu nachgedacht


class Step:
    """Ein Schritt eines Wegs: von Feld start zu Feld target"""
    __slots__ = ("kind", "start", "target", "vx", "cost")

    def __init__(self, kind, start, target, vx, cost):
        self.kind = kind  # "walk", "drop" (über die Kante fallen lassen) oder "jump"
        self.start = start
        self.target = target
        self.vx = vx  # x-Geschwindigkeit beim Sprung
        self.cost = cost  # Sekunden (ungefähr)

    def __repr__(self):
        return f"{self.kind}{self.start}->{self.target}" + (f" vx={self.vx:+.0f}" if self.kind == "jump" else "")


class SlimeBrain:
    """Wegsuche für alle Schleime eines Levels"""

    def __init__(self, level, width, height):
        self.level = level
        self.width = width  # Größe eines Schleims (Hitbox)
        self.height = height
        self._steps = {}  # Feld -> Liste der möglichen Schritte (schon durchgerechnet)
        self._solid = None
        self._water = level.water_cells  # Wasserfelder (ohne Hitbox, aber da schwimmt er)
        self._templates = {}  # Sprungweite -> vorausberechnete freie Flugbahn (siehe _template)
        self.deadline = None  # bis dahin darf in diesem Bild gedacht werden

    # ------------------------------------------------------------ Verwaltung

    def new_frame(self):
        """Jedes Bild einmal aufrufen: neue Denkzeit für alle Schleime"""
        self.deadline = None

    def out_of_time(self):
        """Ist die Denkzeit für dieses Bild um? (Wer als Erster in einem Bild nachdenkt,
        startet die Uhr - so schafft jede Suche pro Bild mindestens ein Stück.)"""
        now = time.perf_counter()
        if self.deadline is None or now - self.deadline > 0.02:  # (0.02: falls new_frame fehlt)
            self.deadline = now + THINK_TIME
            return False
        return now > self.deadline

    def prepare(self):
        """Alles, was nur einmal gerechnet werden muss, schon beim Laden des Levels erledigen
        (sonst ruckelt das erste Nachdenken)"""
        self.solid(0, 0)
        for speed in JUMP_SPEEDS:
            for vx in (-speed, speed):
                self._template(vx)

    def forget_around(self, col, row):
        """Ein Block wurde zerstört: Felder in der Nähe neu durchdenken"""
        if self._solid is not None:
            self._solid.discard((col, row))
        for node in [n for n in self._steps if abs(n[0] - col) <= FORGET_RANGE]:
            del self._steps[node]

    def solid(self, col, row):
        if self._solid is None:
            self._solid = {cell for cell, block in self.level.block_grid.items() if block.is_solid()}
        return (col, row) in self._solid

    def is_node(self, col, row):
        """Kann ein Schleim hier stehen? (frei, Block darunter, kein Wasser)"""
        return (0 <= col < self.level.width_blocks and 0 <= row < self.level.height_blocks - 1
                and not self.solid(col, row) and self.solid(col, row + 1)
                and (col, row) not in self._water)

    def stand_x(self, col):
        """x-Position eines Schleims, der mittig auf diesem Feld steht"""
        return col * SIZE + (SIZE - self.width) / 2

    def stand_y(self, row):
        return (row + 1) * SIZE - self.height

    def node_at(self, x, y):
        """Feld, auf dem ein (am Boden stehender) Schleim an dieser Position steht - oder None"""
        row = int((y + self.height + 2) // SIZE) - 1
        center = int((x + self.width / 2) // SIZE)
        if self.is_node(center, row):
            return center, row
        # Mitte über einer Lücke, steht aber noch mit einem Teil auf dem Nachbar-Block
        for col in (int(x // SIZE), int((x + self.width - 0.01) // SIZE)):
            if col != center and self.is_node(col, row):
                return col, row
        return None

    def goal_node(self, x, y, width, height):
        """Feld unter einem Objekt (z.B. dem Stein, auch wenn er gerade springt) - oder None"""
        col = int((x + width / 2) // SIZE)
        for row in range(max(0, int((y + height - 1) // SIZE)), self.level.height_blocks - 1):
            if self.solid(col, row):
                return None  # Stein steckt in der Wand (sollte nicht vorkommen)
            if self.solid(col, row + 1):
                return col, row
        return None  # über dem Abgrund

    # ------------------------------------------------------------ Schritte

    def steps_from(self, node):
        """Alle Schritte, die von diesem Feld aus möglich sind (wird gemerkt)"""
        steps = self._steps.get(node)
        if steps is None:
            steps = self._steps[node] = self._compute_steps(node)
        return steps

    def _compute_steps(self, node):
        col, row = node
        best = {}  # Ziel-Feld -> billigster Schritt dorthin

        def add(step):
            old = best.get(step.target)
            if old is None or step.cost < old.cost:
                best[step.target] = step

        walk_time = SIZE / WALK_SPEED
        for side in (-1, 1):
            next_col = col + side
            if not 0 <= next_col < self.level.width_blocks or self.solid(next_col, row):
                continue  # Wand (oder Levelrand) - da hilft nur Springen
            if self.solid(next_col, row + 1):
                add(Step("walk", node, (next_col, row), 0.0, walk_time))
                continue
            # Über die Kante gehen: er fällt im Nachbarfeld senkrecht runter
            # (durch Wasser nicht: da schwimmt er, das lässt sich nicht genau planen)
            for land_row in range(row + 1, self.level.height_blocks - 1):
                if (next_col, land_row - 1) in self._water or (next_col, land_row) in self._water:
                    break
                if self.solid(next_col, land_row + 1):
                    fall = math.sqrt(2 * (land_row - row) * SIZE / config.GRAVITY)
                    add(Step("drop", node, (next_col, land_row), 0.0, walk_time + fall))
                    break
        for speed in JUMP_SPEEDS:
            for vx in (-speed, speed):
                result = self._jump_from(col, row, vx)
                if result is None:
                    continue
                land_x, land_y, time, wet = result
                if wet:
                    continue  # landet im Wasser: kein Schritt für die Wegsuche
                target = self.landing_node(land_x, land_y)
                if target is not None and target != node:
                    add(Step("jump", node, target, vx, time + JUMP_PENALTY))
        return list(best.values())

    def landing_node(self, x, y):
        """Feld, auf dem ein gelandeter Schleim steht - None, wenn er nur knapp auf der Kante hängt"""
        row = int(round((y + self.height) / SIZE)) - 1
        support = 0.0
        for col in (int(x // SIZE), int((x + self.width - 0.01) // SIZE)):
            if self.solid(col, row + 1):
                support = max(support, min(x + self.width, (col + 1) * SIZE) - max(x, col * SIZE))
        if support < MIN_SUPPORT:
            return None
        return self.node_at(x, y)

    def fly(self, x, y, vx, vy=config.ENEMY_JUMP_VELOCITY, others=(), frames_done=0, solid=None):
        """Sprung Bild für Bild genau wie im Spiel berechnen (Bewegen, Schwerkraft, dann Wände
        waagrecht auf der alten Höhe und Boden/Decke senkrecht an der neuen Stelle).
        others: Rechtecke (links, oben, rechts, unten) anderer Schleime, an denen er nicht
        vorbeikommt. solid: Menge der festen Felder (None = die des Levels).
        Ergebnis: (x, y, Flugzeit, False) an der Landestelle - (x, y, Flugzeit, True), wenn er
        (mit seiner Mitte) ins Wasser eintaucht - None bei Absturz oder wenn er dabei einen
        anderen Schleim berührt."""
        if solid is None:
            self.solid(0, 0)  # (baut die Menge der festen Felder, falls nötig)
            solid = self._solid
        water = self._water
        w, h = self.width, self.height
        max_x = self.level.pixel_width - w
        bottom = self.level.pixel_height
        eps, tol = 0.01, 1.0
        for frame in range(frames_done + 1, MAX_FLIGHT_FRAMES + 1):
            new_x = min(max(x + vx * DT, 0.0), max_x)
            new_y = y + vy * DT
            vy = min(vy + config.GRAVITY * DT, 1000.0)
            # 1) waagrecht, auf der alten Höhe
            if new_x != x:
                rows = range(int((y + eps) // SIZE), int((y + h - eps) // SIZE) + 1)
                if new_x > x:
                    col = int((new_x + w - eps) // SIZE)
                    if col * SIZE >= x + w - tol and any((col, r) in solid for r in rows):
                        new_x = col * SIZE - w
                else:
                    col = int((new_x + eps) // SIZE)
                    if (col + 1) * SIZE <= x + tol and any((col, r) in solid for r in rows):
                        new_x = (col + 1) * SIZE
            x = new_x
            # 2) senkrecht, an der neuen Stelle
            cols = range(int((x + eps) // SIZE), int((x + w - eps) // SIZE) + 1)
            if new_y > y:
                row = int((new_y + h - eps) // SIZE)
                if row * SIZE >= y + h - tol and any((c, row) in solid for c in cols):
                    return x, row * SIZE - h, frame * DT, False  # gelandet
            elif new_y < y:
                row = int((new_y + eps) // SIZE)
                if (row + 1) * SIZE <= y + tol and any((c, row) in solid for c in cols):
                    new_y = (row + 1) * SIZE  # Kopf gestoßen
                    vy = 0.0
            y = new_y
            if y > bottom:
                return None  # in den Abgrund
            if water and (int((x + w / 2 + CENTER_EPS) // SIZE), int((y + h / 2 + CENTER_EPS) // SIZE)) in water:
                return x, y, frame * DT, True  # ins Wasser eingetaucht
            for left, top, right, low in others:
                if x < right and x + w > left and y < low and y + h > top:
                    return None  # ein anderer Schleim ist im Weg
        return None

    # Schneller Weg für die Suche: Die Flugbahn ohne Hindernisse ist von jedem Feld aus gleich.
    # Sie wird pro Sprungweite einmal vorausberechnet - und für ein Feld wird dann nur noch
    # nachgeschaut, ob an den Stellen, an denen der Schleim in ein neues Feld kommt, ein Block
    # ist. Erst ab einem Anstoßen an Wand oder Decke wird wieder Bild für Bild gerechnet.
    # Außerdem wird gemerkt, wann die Mitte des Schleims in ein neues Feld kommt (Wasser?).
    HORIZONTAL, DOWN, UP, CENTER = 0, 1, 2, 3

    def _template(self, vx):
        template = self._templates.get(vx)
        if template is not None:
            return template
        w, h = self.width, self.height
        eps, tol = 0.01, 1.0
        x, y, vy = self.stand_x(0), self.stand_y(0), config.ENEMY_JUMP_VELOCITY
        events = []  # (Bild, Art, Felder, x/y/vy davor, x danach) - bei CENTER: x/y danach
        min_x = max_x = x
        center = (int((x + w / 2 + CENTER_EPS) // SIZE), int((y + h / 2 + CENTER_EPS) // SIZE))
        lowest = (self.level.height_blocks + 1) * SIZE  # tiefer kann es von keinem Feld aus gehen
        for frame in range(1, MAX_FLIGHT_FRAMES + 1):
            new_x = x + vx * DT
            new_y = y + vy * DT
            new_vy = min(vy + config.GRAVITY * DT, 1000.0)
            rows = range(int((y + eps) // SIZE), int((y + h - eps) // SIZE) + 1)
            if new_x > x:
                col = int((new_x + w - eps) // SIZE)
                if col * SIZE >= x + w - tol:
                    events.append((frame, self.HORIZONTAL, [(col, r) for r in rows], x, y, vy, new_x))
            elif new_x < x:
                col = int((new_x + eps) // SIZE)
                if (col + 1) * SIZE <= x + tol:
                    events.append((frame, self.HORIZONTAL, [(col, r) for r in rows], x, y, vy, new_x))
            cols = range(int((new_x + eps) // SIZE), int((new_x + w - eps) // SIZE) + 1)
            if new_y > y:
                row = int((new_y + h - eps) // SIZE)
                if row * SIZE >= y + h - tol:
                    events.append((frame, self.DOWN, [(c, row) for c in cols], x, y, vy, new_x))
            elif new_y < y:
                row = int((new_y + eps) // SIZE)
                if (row + 1) * SIZE <= y + tol:
                    events.append((frame, self.UP, [(c, row) for c in cols], x, y, vy, new_x))
            new_center = (int((new_x + w / 2 + CENTER_EPS) // SIZE), int((new_y + h / 2 + CENTER_EPS) // SIZE))
            if new_center != center:
                events.append((frame, self.CENTER, [new_center], new_x, new_y, new_vy, new_x))
                center = new_center
            x, y, vy = new_x, new_y, new_vy
            min_x, max_x = min(min_x, x), max(max_x, x)
            if y > lowest:
                break
        template = self._templates[vx] = (events, min_x, max_x)
        return template

    def _jump_from(self, col, row, vx):
        """Wie fly() für einen Sprung von der Mitte dieses Felds - nur viel schneller"""
        events, min_x, max_x = self._template(vx)
        ox, oy = col * SIZE, row * SIZE
        if ox + min_x < 0 or ox + max_x > self.level.pixel_width - self.width:
            return self.fly(self.stand_x(col), self.stand_y(row), vx)  # Levelrand: genau rechnen
        self.solid(0, 0)
        solid = self._solid
        water = self._water
        for frame, kind, cells, x, y, vy, new_x in events:
            if kind == self.CENTER:
                if water and (col + cells[0][0], row + cells[0][1]) in water:
                    return ox + x, oy + y, frame * DT, True  # ins Wasser eingetaucht
                continue
            for dc, dr in cells:
                if (col + dc, row + dr) in solid:
                    break
            else:
                continue  # hier ist alles frei
            if kind == self.DOWN:
                return ox + new_x, (row + cells[0][1]) * SIZE - self.height, frame * DT, False  # gelandet
            # an Wand oder Decke gestoßen: ab hier Bild für Bild weiterrechnen
            return self.fly(ox + x, oy + y, vx, vy, frames_done=frame - 1, solid=solid)
        return None  # nirgends gelandet: Abgrund

    # ------------------------------------------------------------ Weg suchen

    def search(self, start, target_x, target_y, goal):
        """Weg vom Feld start zum Feld goal suchen (A*). Ist goal nicht erreichbar (oder None),
        geht der Weg zu dem erreichbaren Feld, das am nächsten an (target_x, target_y) liegt.

        Ein Generator: Er macht Pause (yield), wenn das Denk-Budget dieses Bildes aufgebraucht
        ist, und rechnet im nächsten Bild weiter. Ergebnis (return): Liste von Schritten - leer,
        wenn er schon am bestmöglichen Feld steht."""
        lo = max(0, min(start[0], int(target_x // SIZE)) - SEARCH_MARGIN)
        hi = min(self.level.width_blocks - 1, max(start[0], int(target_x // SIZE)) + SEARCH_MARGIN)

        def distance(node):
            return (abs(self.stand_x(node[0]) + self.width / 2 - target_x)
                    + abs(self.stand_y(node[1]) + self.height - target_y))

        def estimate(node):
            # nie zu hoch geschätzt: schneller als WALK_SPEED kommt er waagrecht nicht voran
            return abs(self.stand_x(node[0]) + self.width / 2 - target_x) / WALK_SPEED

        came_from = {start: None}
        cost = {start: 0.0}
        open_list = [(estimate(start), 0, start)]
        counter = 1
        start_distance = distance(start)
        best, best_distance = start, start_distance
        done = set()
        expansions = 0
        while open_list and expansions < MAX_EXPANSIONS:
            _, _, node = heapq.heappop(open_list)
            if node in done:
                continue  # schon auf einem kürzeren Weg erreicht
            done.add(node)
            if node == goal:
                best, best_distance = node, 0.0
                break
            expansions += 1
            d = distance(node)
            if d < best_distance - 0.5 or (abs(d - best_distance) <= 0.5 and cost[node] < cost[best]):
                best, best_distance = node, d
            if self.out_of_time():
                yield  # genug gedacht für dieses Bild, im nächsten geht es hier weiter
                self.out_of_time()  # (startet die Uhr für das neue Bild)
            for step in self.steps_from(node):
                target = step.target
                if not lo <= target[0] <= hi:
                    continue
                new_cost = cost[node] + step.cost
                if new_cost < cost.get(target, math.inf):
                    cost[target] = new_cost
                    came_from[target] = step
                    heapq.heappush(open_list, (new_cost + estimate(target), counter, target))
                    counter += 1
        if best != goal and best_distance > start_distance - SIZE:
            return []  # kommt nirgends wirklich näher heran -> lieber stehen bleiben
        path = []
        node = best
        while came_from[node] is not None:
            step = came_from[node]
            path.append(step)
            node = step.start
        path.reverse()
        return path
