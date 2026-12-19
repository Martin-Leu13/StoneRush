"""
Die infizierte Welt (Level FINAL, entities/corruptor.py): Solange THE CORRUPTOR da ist, werden der
Hintergrund und die Blöcke schwarz-lila - als hätte er alles infiziert. Auf den Blöcken glimmen lila
Adern, ihre Oberkante leuchtet lila. Ist er besiegt und THE CUBE aufgesammelt, wird alles wieder normal.

Gezeichnet wird über das fertige Bild aus Himmel und Blöcken (bevor die Figuren kommen): alles wird
dunkel-lila eingefärbt (BLEND_RGB_MULT), dazu ein Hauch Lila (BLEND_RGB_ADD). Kostet nur etwas,
solange die Welt infiziert ist.

Dazu brennt im Hintergrund lila Feuer (PurpleFire): eine lodernde Feuerwand hinter dem Boden, in
Pixeln so groß wie die Pixel der Hintergründe (100 x 100 Pixel auf 800 x 600). Sie bewegt sich langsamer
als der Boden (weiter hinten) und wird dazuaddiert - sie leuchtet in der dunklen Welt.

Und überall schwebt lila Glut (Motes), in zwei Schichten:
  hinten  viele kleine Funken hinter dem Boden (wie das Feuer) - sie bewegen sich langsamer als der
          Boden (weit weg), steigen langsam auf, schwanken und funkeln
  vorne   wenige große, leuchtende Partikel VOR allem (render_front) - sie bewegen sich schneller als
          der Boden (ganz nah), manche als kleines Kreuz
Je infizierter die Welt, desto mehr (und heller) sind es - ist sie wieder gesund, sind sie weg.
"""
import math
import random
import pygame
import config

TINT = (52, 22, 84)  # so dunkel-lila wird alles (ganz infiziert)
GLOW = (34, 0, 52)  # ein Hauch Lila obendrauf
VEIN = (150, 60, 230)  # Adern auf den Blöcken
EDGE = (190, 90, 255)  # Oberkante der Blöcke
VARIANTS = 4  # so viele verschiedene Adern-Muster

# Das lila Feuer im Hintergrund
FIRE_PIXEL = 8  # px: ein Feuer-Pixel (wie ein Pixel der 100x100-Hintergründe)
FIRE_COLS = 104  # Breite (wiederholt sich: rechts geht es links weiter) - 832 px, etwas mehr als der Bildschirm
FIRE_ROWS = 26  # Höhe (208 px)
FIRE_STEP = 1 / 16  # s: so oft lodert es weiter
FIRE_PARALLAX = 0.55  # weiter hinten: bewegt sich langsamer als der Boden
FIRE_HEAT = 20  # so heiß ist die Glut unten (bei voller Stärke) - jede Zeile nach oben kühlt es ab
FIRE_BRIGHTNESS = 0.72  # etwas gedämpft: es ist Hintergrund (Schockwellen und Kugeln davor sieht man gut)
# Farben nach Hitze (werden dazuaddiert: schwarz = nichts), wenige Stufen wie bei Pixel-Art
FIRE_COLORS = [(0, 0, 0), (0, 0, 0), (22, 2, 38), (22, 2, 38), (44, 8, 78), (44, 8, 78), (44, 8, 78),
               (74, 16, 128), (74, 16, 128), (74, 16, 128), (108, 28, 176), (108, 28, 176), (108, 28, 176),
               (146, 46, 214), (146, 46, 214), (184, 84, 238), (184, 84, 238), (214, 140, 250), (214, 140, 250),
               (236, 196, 255)]


# Lila Glut (wird dazuaddiert: schwarz = nichts), wenige Stufen wie bei Pixel-Art
MOTE_COLORS = [(0, 0, 0), (26, 4, 46), (52, 12, 94), (92, 26, 160), (140, 54, 220), (196, 120, 252),
               (236, 196, 255)]


class Motes:
    """Eine Schicht lila Glut. Wo jedes Teilchen gerade ist, wird aus der Zeit ausgerechnet (es gibt
    nichts weiterzuschieben): es steigt auf, schwankt hin und her und funkelt. Pixel-Art: Jedes
    Teilchen ist ein Pixel (pixel x pixel) im Raster des Bildschirms."""

    def __init__(self, count, pixel, parallax, rise, sway, bright, cross=0.0, halo=False, seed=1):
        rng = random.Random(seed)
        self.pixel, self.parallax, self.bright, self.halo = pixel, parallax, bright, halo
        self.motes = []
        for _ in range(count):
            self.motes.append((rng.random(), rng.random(), rng.uniform(*rise), rng.uniform(*sway),
                               rng.uniform(0.35, 1.1), rng.uniform(0, 2 * math.pi), rng.uniform(1.5, 4.5),
                               rng.random() < cross))

    def render(self, surface, amount, camera_offset, time, bottom=None, pulse=0.0):
        """amount: 0..1 (wie infiziert) - so viele der Teilchen sind da; bottom: nur darüber (Bildschirm-px)"""
        visible = int(len(self.motes) * max(0.0, min(1.0, amount)) + 0.5)
        if visible <= 0:
            return
        w, h = surface.get_size()
        p = self.pixel
        span_w, span_h = w + 8 * p, h + 8 * p  # etwas größer als der Bildschirm: sie kommen von außen herein
        ox, oy = camera_offset
        last = len(MOTE_COLORS) - 1
        bright = self.bright * (0.6 + 0.4 * amount) * (1.0 + 0.5 * pulse)
        add = pygame.BLEND_RGB_ADD
        for fx, fy, rise, sway, freq, phase, twinkle, cross in self.motes[:visible]:
            x = (fx * span_w - ox * self.parallax + math.sin(time * freq + phase) * sway) % span_w - 4 * p
            y = (fy * span_h - oy * self.parallax - rise * time) % span_h - 4 * p
            x, y = int(x // p * p), int(y // p * p)  # im Pixel-Raster
            if x < p or y < p or x > w - 2 * p or y > h - 2 * p or (bottom is not None and y + p > bottom):
                continue  # (am Rand nicht: fill() verschiebt Rechtecke, die über den Rand ragen)
            shine = (0.6 + 0.4 * math.sin(time * twinkle + phase)) * bright
            i = min(last, int(shine * last + 0.5))
            if i <= 0:
                continue
            if self.halo and i >= 2 and x >= 2 * p and y >= 2 * p:  # ganz nah: weicher Schein drumherum
                surface.fill(MOTE_COLORS[1], (x - p, y - p, 3 * p, 3 * p), special_flags=add)
            surface.fill(MOTE_COLORS[i], (x, y, p, p), special_flags=add)
            if cross and i >= 3:  # kleines leuchtendes Kreuz
                arm = MOTE_COLORS[i - 2]
                for dx, dy in ((-p, 0), (p, 0), (0, -p), (0, p)):
                    if bottom is None or y + dy + p <= bottom:
                        surface.fill(arm, (x + dx, y + dy, p, p), special_flags=add)


class PurpleFire:
    """Lodernde lila Feuerwand (Pixel-Feuer: jedes Feld nimmt die Hitze von unten, etwas zur Seite
    verweht, und kühlt dabei ab - so entstehen Flammen-Zungen)"""

    def __init__(self, seed=5):
        self.rng = random.Random(seed)
        self.heat = [0] * (FIRE_COLS * FIRE_ROWS)  # Zeile 0 = oben
        self.palette = [bytes(int(c * FIRE_BRIGHTNESS) for c in color) for color in FIRE_COLORS]
        self.image = None
        self.clock = None

    def _step(self, strength, t):
        cols, rows = FIRE_COLS, FIRE_ROWS
        heat = self.heat
        rand = self.rng.getrandbits
        # Glut unten: große Zungen wandern langsam hin und her, dazwischen lodert es schwächer
        top = FIRE_HEAT * strength
        base = (rows - 1) * cols
        for x in range(cols):
            a = x / cols * 2 * math.pi
            wave = 0.55 + 0.25 * math.sin(3 * a + t * 1.1) + 0.2 * math.sin(7 * a - t * 1.9)
            heat[base + x] = max(0, int(top * wave) + rand(2) - 1)
        # nach oben: jedes Feld nimmt die Hitze von unten (etwas daneben) und kühlt ab
        for y in range(rows - 1):
            row = y * cols
            below = row + cols
            for x in range(cols):
                k = rand(2)  # 0..3
                v = heat[below + x] - ((k + 1) >> 1)
                heat[row + (x - k + 1) % cols] = v if v > 0 else 0

    def render(self, surface, strength, camera_offset, floor_y, time):
        """Feuerwand zeichnen: unten steht sie auf floor_y (Welt-px, Oberkante des Bodens)"""
        if strength <= 0.01:
            return
        if self.clock is None or time < self.clock or time - self.clock > 1.0:
            self.clock = time
        changed = self.image is None
        steps = 0
        while time - self.clock >= FIRE_STEP and steps < 3:
            self.clock += FIRE_STEP
            self._step(strength, self.clock)
            steps += 1
            changed = True
        if changed:
            last = len(self.palette) - 1
            palette = self.palette
            data = b"".join([palette[v if v < last else last] for v in self.heat])
            small = pygame.image.frombuffer(data, (FIRE_COLS, FIRE_ROWS), "RGB")
            self.image = pygame.transform.scale(small, (FIRE_COLS * FIRE_PIXEL, FIRE_ROWS * FIRE_PIXEL))
        width = self.image.get_width()
        y = int(floor_y - camera_offset[1]) - self.image.get_height()
        if y >= surface.get_height():
            return
        x = -(int(camera_offset[0] * FIRE_PARALLAX) % width)
        while x < surface.get_width():
            surface.blit(self.image, (x, y), special_flags=pygame.BLEND_RGB_ADD)
            x += width


def _make_veins(seed, size):
    """Lila Adern auf schwarzem Grund (wird dazuaddiert): ein paar verzweigte Pixel-Linien"""
    rng = random.Random(seed)
    pixel = max(2, size // 14)  # Pixel so groß wie die Pixel der Blöcke (14x14)
    cells = size // pixel
    image = pygame.Surface((size, size))
    image.fill((0, 0, 0))
    for _ in range(2):
        x, y = rng.randrange(cells), rng.randrange(cells)
        for _ in range(rng.randint(5, 9)):
            shade = rng.uniform(0.55, 1.0)
            image.fill(tuple(int(c * shade) for c in VEIN), (x * pixel, y * pixel, pixel, pixel))
            x = max(0, min(cells - 1, x + rng.choice((-1, 0, 1))))
            y = max(0, min(cells - 1, y + rng.choice((-1, 1))))
    return image


class Corruption:
    """Zeichnet die Infektion über Himmel und Blöcke (amount: 0 = normal, 1 = ganz infiziert)"""

    def __init__(self):
        size = int(config.BLOCK_SIZE)
        self.veins = [_make_veins(seed, size) for seed in range(VARIANTS)]
        self.edge = pygame.Surface((size, max(2, size // 7)))
        self.edge.fill(EDGE)
        self._lit = {}
        self.fire = PurpleFire()
        # lila Glut: hinten klein und langsam (weit weg), vorne groß und schnell (ganz nah)
        self.back = Motes(100, 4, 0.35, rise=(10, 28), sway=(4, 14), bright=0.72, cross=0.18, seed=11)
        self.front = Motes(22, 8, 1.6, rise=(26, 60), sway=(16, 40), bright=0.88, cross=0.5, halo=True, seed=12)

    def render(self, surface, amount, camera_offset, level, time, pulse=0.0, fire=0.0, floor=None):
        """fire: wie stark das lila Feuer im Hintergrund brennt (0 = gar nicht), floor: worauf es steht
        (Welt-px) - das Feuer ist hinter dem Boden, darum geht es nur bis zu seiner Oberkante"""
        amount = max(0.0, min(1.0, amount))
        if amount <= 0.001:
            return
        k = amount
        tint = tuple(int(255 + (t - 255) * k) for t in TINT)
        surface.fill(tint, special_flags=pygame.BLEND_RGB_MULT)
        glow = 1.0 + 0.6 * pulse + 0.15 * math.sin(time * 2.0)
        surface.fill(tuple(min(255, int(g * k * glow)) for g in GLOW), special_flags=pygame.BLEND_RGB_ADD)
        if fire > 0 and floor is not None:
            self.fire.render(surface, fire, camera_offset, floor, time)
        # lila Glut hinten: hinter dem Boden (nur darüber)
        bottom = None if floor is None else floor - camera_offset[1]
        self.back.render(surface, k, camera_offset, time, bottom=bottom, pulse=pulse)
        if k < 0.25:
            return
        self._render_veins(surface, k, camera_offset, level, time)

    def render_front(self, surface, amount, camera_offset, time, pulse=0.0):
        """Lila Glut VOR allem (nach den Figuren, Kugeln und Partikeln zeichnen)"""
        amount = max(0.0, min(1.0, amount))
        if amount > 0.001:
            self.front.render(surface, amount, camera_offset, time, pulse=pulse)

    def _render_veins(self, surface, k, camera_offset, level, time):
        size = config.BLOCK_SIZE
        ox, oy = camera_offset
        first_col = max(0, int(ox // size))
        last_col = min(level.width_blocks - 1, int((ox + surface.get_width()) // size) + 1)
        first_row = max(0, int(oy // size))
        last_row = min(level.height_blocks - 1, int((oy + surface.get_height()) // size) + 1)
        # Die Adern pulsieren: eine Welle läuft durch den Boden
        steps = 6
        for col in range(first_col, last_col + 1):
            wave = 0.55 + 0.45 * math.sin(time * 2.6 - col * 0.45)
            step = int(wave * k * (steps - 1))
            for row in range(first_row, last_row + 1):
                if (col, row) not in level.block_grid:
                    continue
                x, y = int(col * size - ox), int(row * size - oy)
                variant = (col * 7 + row * 3) % VARIANTS
                surface.blit(self._vein(variant, step, steps), (x, y), special_flags=pygame.BLEND_RGB_ADD)
                if (col, row - 1) not in level.block_grid:  # Oberkante leuchtet lila
                    surface.blit(self._vein(-1, step, steps), (x, y), special_flags=pygame.BLEND_RGB_ADD)

    def _vein(self, variant, step, steps):
        key = (variant, step)
        image = self._lit.get(key)
        if image is None:
            image = (self.edge if variant < 0 else self.veins[variant]).copy()
            v = int(255 * (0.35 + 0.65 * step / (steps - 1)))
            image.fill((v, v, v), special_flags=pygame.BLEND_RGB_MULT)
            self._lit[key] = image
        return image
