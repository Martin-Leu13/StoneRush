"""
Licht-Effekte, die das Spiel schöner machen (wie "Shader", aber ohne Grafikkarte):
alles wird einmal klein vorberechnet, weich vergrößert und dann pro Bild nur noch
drübergelegt - so läuft es auch im Browser auf dem Handy flüssig.

- Lichtstrahlen von oben links und Vignette (zu den Ecken hin dunkler) -
  beide fest im Hintergrundbild, siehe world/sky.py
- in der Wüste (Welt 4): Strahlen aus der Sonne, Leuchten um die Sonne und Hitzeflimmern
- grünes Leuchten ums Portal
- weiche Schatten der Blöcke nach rechts unten

Auch in den Editoren (level_editor.py und CUSTOM LEVELS -> CREATE, screens/level_maker.py):
dort derselbe Himmel (world/sky.py), Schatten und Portal-Leuchten wie im Spiel.

Ausschalten: config.EFFECTS = False
"""
import math
import random
import pygame
import config

SHADOW_OFFSET = 6  # so weit fällt der Schatten eines Blocks nach rechts unten
SHADOW_ALPHA = 70


def _smooth(small, size):
    """Klein (wenige Pixel) gerechnetes Bild weich auf die volle Größe ziehen"""
    return pygame.transform.smoothscale(small, size)


def make_light_rays(size):
    """Schräge, weiche Lichtbahnen von oben links, oben hell und nach unten auslaufend.
    Werden einmal fest in den Hintergrund eingerechnet (kosten dann beim Spielen nichts).
    Ergebnis: (Bild, Position) - nur der Bereich, in dem es Strahlen gibt"""
    width, height = size
    k = 8  # klein rechnen, dann weich vergrößern
    w, h = width // k, height // k
    small = pygame.Surface((w, h), pygame.SRCALPHA)
    beams = [(-0.05, 0.10, 58), (0.16, 0.06, 42), (0.30, 0.13, 52), (0.50, 0.05, 34)]  # Lage, Breite, Stärke
    slope = 0.45  # nach rechts unten geneigt (Sonne oben links)
    for y in range(h):
        fade = max(0.0, 1 - y / (h * 0.85)) ** 1.3
        for x in range(w):
            u = x / w - slope * y / w
            alpha = 0.0
            for center, beam_width, strength in beams:
                d = abs(u - center) / beam_width
                if d < 1:
                    alpha += strength * (1 - d * d)
            alpha *= fade
            if alpha > 0.5:
                small.set_at((x, y), (255, 250, 220, min(255, int(alpha))))
    rays = _smooth(small, size)
    area = rays.get_bounding_rect()
    return rays.subsurface(area).copy(), area.topleft


def make_vignette(size, color=(0, 0, 24)):
    """Zu den Ecken hin leicht dunkler. Wird wie die Lichtstrahlen fest in den Hintergrund
    eingerechnet - ein halbdurchsichtiges Bild über dem ganzen Bildschirm wäre pro Bild
    im Browser zu langsam (Handy!). color: Farbe der Ecken (Wüste: warm, wie in Filmen bei Hitze)"""
    width, height = size
    k = 8
    w, h = width // k, height // k
    small = pygame.Surface((w, h), pygame.SRCALPHA)
    for y in range(h):
        for x in range(w):
            dx = (x + 0.5) / w * 2 - 1
            dy = (y + 0.5) / h * 2 - 1
            d = math.hypot(dx * 0.9, dy)
            strength = max(0.0, (d - 0.5) / 0.8)
            small.set_at((x, y), (*color, min(255, int(160 * strength * strength))))
    return _smooth(small, size)


def make_sun_rays(size, center, reach, seed=4):
    """Strahlen, die aus der Sonne herausstrahlen (Wüste): verschieden breite und helle Strahlen
    rundherum, nach außen auslaufend. Wie die Lichtstrahlen fest im Hintergrund.
    center: Mitte der Sonne, reach: so weit reichen die Strahlen (px)"""
    width, height = size
    k = 8  # klein rechnen, dann weich vergrößern
    w, h = width // k, height // k
    # Helligkeit für jede Richtung (360 Stufen) - die Strahlen sind nach außen gleich breite Keile
    rng = random.Random(seed)
    steps = 360
    beams = []
    count = 16
    for i in range(count):
        angle = (i + rng.uniform(-0.3, 0.3)) / count * 2 * math.pi
        beams.append((angle, rng.uniform(0.05, 0.13), rng.uniform(26, 58)))  # Richtung, Breite, Stärke
    profile = []
    for step in range(steps):
        angle = step / steps * 2 * math.pi
        alpha = 0.0
        for beam_angle, beam_width, strength in beams:
            d = abs((angle - beam_angle + math.pi) % (2 * math.pi) - math.pi) / beam_width
            if d < 1:
                alpha += strength * (1 - d * d)
        profile.append(alpha)
    cx, cy = center[0] / k, center[1] / k
    small = pygame.Surface((w, h), pygame.SRCALPHA)
    for y in range(h):
        for x in range(w):
            dx, dy = x + 0.5 - cx, y + 0.5 - cy
            fade = 1 - math.hypot(dx, dy) * k / reach
            if fade <= 0:
                continue
            step = int((math.atan2(dy, dx) % (2 * math.pi)) / (2 * math.pi) * steps) % steps
            alpha = profile[step] * fade ** 1.4
            if alpha > 0.5:
                small.set_at((x, y), (255, 248, 214, min(255, int(alpha))))
    rays = _smooth(small, size)
    area = rays.get_bounding_rect()
    return rays.subsurface(area).copy(), area.topleft


def make_glow(size, color):
    """Weicher, runder Lichtfleck (in der Mitte color, nach außen schwarz) - zum Aufaddieren"""
    k = 4
    w, h = max(2, size[0] // k), max(2, size[1] // k)
    small = pygame.Surface((w, h))
    for y in range(h):
        for x in range(w):
            dx = (x + 0.5) / w * 2 - 1
            dy = (y + 0.5) / h * 2 - 1
            s = max(0.0, 1 - math.hypot(dx, dy)) ** 2
            small.set_at((x, y), tuple(int(c * s) for c in color))
    return _smooth(small, size)


def make_halo(size, color, alpha):
    """Weicher, runder Lichtschein in einer Farbe: in der Mitte alpha, nach außen durchsichtig
    (macht den Himmel um die Sonne hell, statt nur die Farben aufzuaddieren)"""
    k = 8
    w, h = max(2, size[0] // k), max(2, size[1] // k)
    small = pygame.Surface((w, h), pygame.SRCALPHA)
    for y in range(h):
        for x in range(w):
            dx = (x + 0.5) / w * 2 - 1
            dy = (y + 0.5) / h * 2 - 1
            s = max(0.0, 1 - math.hypot(dx, dy)) ** 2
            small.set_at((x, y), (*color, int(alpha * s)))
    return _smooth(small, size)


def make_sun_corona(scale, inner, outer, inner_color=(255, 246, 140), outer_color=(255, 253, 232)):
    """Weicher Farbverlauf um die gepixelte Sonne (Wüste): am Rand der Sonne hellgelb, dann
    warm-weiß, nach außen durchsichtig. Rund wie die Pixel-Sonne (ein Bild-Pixel ist scale[0] x
    scale[1] Bildschirm-Pixel groß, also oval). inner/outer: Radien in Bild-Pixeln (Sonne / Kranz).
    Die Mitte des Bildes ist die Mitte der Sonne."""
    sx, sy = scale
    reach = outer + 2.5  # so weit läuft der Schein aus
    mid = inner + 0.4 * (outer - inner)  # bis hier wird es weiß, danach durchsichtig
    width, height = int(2 * reach * sx), int(2 * reach * sy)
    k = 2
    w, h = max(2, width // k), max(2, height // k)
    small = pygame.Surface((w, h), pygame.SRCALPHA)
    for y in range(h):
        for x in range(w):
            r = math.hypot(((x + 0.5) * k - width / 2) / sx, ((y + 0.5) * k - height / 2) / sy)
            if r >= reach:
                continue
            if r <= mid:
                f = max(0.0, (r - inner) / (mid - inner))
                color = tuple(round(a + (b - a) * f) for a, b in zip(inner_color, outer_color))
                alpha = 255
            else:
                f = (r - mid) / (reach - mid)
                color, alpha = outer_color, round(255 * (1 - f * f * (3 - 2 * f)))
            small.set_at((x, y), (*color, alpha))
    return _smooth(small, (width, height))


class SunGlow:
    """Leuchten um die Sonne, das langsam stärker und schwächer wird (wird aufaddiert:
    hellt auch Wolken auf, die vor der Sonne vorbeiziehen)"""

    LEVELS = 8  # so viele Helligkeitsstufen fürs Pulsieren

    def __init__(self, center, radius, color=(52, 44, 18)):
        base = make_glow((radius * 2, radius * 2), color)
        self.rect = base.get_rect(center=(int(center[0]), int(center[1])))
        self.frames = []
        for i in range(self.LEVELS):
            frame = base.copy()
            frame.fill((int(255 * (0.45 + 0.55 * i / (self.LEVELS - 1))),) * 3, special_flags=pygame.BLEND_RGB_MULT)
            self.frames.append(frame)

    def render(self, surface, time):
        level = (math.sin(time * 1.6) + 1) / 2
        surface.blit(self.frames[min(self.LEVELS - 1, int(level * self.LEVELS))], self.rect,
                     special_flags=pygame.BLEND_RGB_ADD)


class HeatHaze:
    """Hitzeflimmern wie in Filmen: Über dem heißen Sand flimmert die Luft. Das Hintergrundbild
    wird in schmalen Streifen gezeichnet, jeder ein paar Pixel nach links oder rechts verschoben -
    so laufen Wellen nach oben. Oben im Himmel flimmert es nicht, am Horizont und über dem Sand
    am stärksten. Kostet kaum etwas: nur Streifen kopieren, nichts wird neu berechnet."""

    STRIP = 2  # px: so hoch ist ein Streifen
    MARGIN = 4  # px: so weit darf ein Streifen höchstens verrutschen

    def __init__(self, background, start, horizon, strength=3.0):
        width, height = background.get_size()
        m = self.MARGIN
        # Bild mit Rand links und rechts (die äußerste Spalte verlängert), sonst blitzt beim
        # Verschieben am Rand ein Spalt auf
        wide = pygame.Surface((width + 2 * m, height)).convert()
        wide.blit(background, (m, 0))
        wide.blit(pygame.transform.scale(background.subsurface((0, 0, 1, height)), (m, height)), (0, 0))
        wide.blit(pygame.transform.scale(background.subsurface((width - 1, 0, 1, height)), (m, height)),
                  (width + m, 0))
        self.wide = wide
        self.width, self.height = width, height
        self.start = max(0, min(height, start))
        # Stärke für jeden Streifen: ab start langsam mehr, ab dem Horizont voll
        self.rows = []
        for y in range(self.start, height, self.STRIP):
            t = min(1.0, (y - self.start) / max(1, horizon - self.start))
            self.rows.append((y, strength * t ** 1.6))

    def render(self, surface, time):
        """Hintergrund flimmernd zeichnen (statt surface.blit(background, (0, 0)))"""
        m = self.MARGIN
        if self.start > 0:
            surface.blit(self.wide, (0, 0), (m, 0, self.width, self.start))
        # Streifen mit derselben Verschiebung werden zusammen gezeichnet
        run_y, run_shift = self.start, 0
        for y, amp in self.rows:
            # zwei Wellen, die nach oben laufen: eine feine, schnelle und eine breite, langsame
            wave = 0.6 * math.sin(y * 0.16 + time * 7.0) + 0.4 * math.sin(y * 0.047 + time * 2.6 + 1.7)
            shift = max(-m, min(m, round(amp * wave)))
            if shift != run_shift:
                if y > run_y:
                    surface.blit(self.wide, (0, run_y), (m - run_shift, run_y, self.width, y - run_y))
                run_y, run_shift = y, shift
        if self.height > run_y:
            surface.blit(self.wide, (0, run_y), (m - run_shift, run_y, self.width, self.height - run_y))


class PortalGlow:
    """Grünes Leuchten ums Portal (wird aufaddiert: hellt Himmel, Büsche und Blöcke auf)"""

    LEVELS = 8  # so viele Helligkeitsstufen fürs Pulsieren

    def __init__(self, goal_size):
        gw, gh = goal_size
        self.size = (int(gw * 3.2), int(gh * 2.3))
        k = 4
        w, h = self.size[0] // k, self.size[1] // k
        base = pygame.Surface((w, h))
        for y in range(h):
            for x in range(w):
                dx = (x + 0.5) / w * 2 - 1
                dy = (y + 0.5) / h * 2 - 1
                d = math.hypot(dx, dy)
                s = max(0.0, 1 - d) ** 2
                base.set_at((x, y), (int(26 * s), int(105 * s), int(46 * s)))
        base = _smooth(base, self.size)
        self.frames = []
        for i in range(self.LEVELS):
            strength = 0.65 + 0.35 * i / (self.LEVELS - 1)
            frame = base.copy()
            frame.fill((int(255 * strength),) * 3, special_flags=pygame.BLEND_RGB_MULT)
            self.frames.append(frame)

    def render(self, surface, goal_rect_on_screen):
        t = pygame.time.get_ticks() / 1000
        level = (math.sin(t * 2.4) + 1) / 2
        frame = self.frames[min(self.LEVELS - 1, int(level * self.LEVELS))]
        rect = frame.get_rect(center=goal_rect_on_screen.center)
        surface.blit(frame, rect, special_flags=pygame.BLEND_RGB_ADD)


class BlockShadows:
    """Schatten-Stücke: Ein Block wirft seinen Schatten nach rechts unten, aber nur auf freie
    Felder daneben (so überlappen sich die Schatten nie und werden nirgends doppelt dunkel)"""

    def __init__(self, block_size, offset=SHADOW_OFFSET):
        """offset: so weit fällt der Schatten (im verkleinerten Editor weniger weit)"""
        s, b = int(offset), int(block_size)
        color = (0, 0, 16, SHADOW_ALPHA)
        self.right = pygame.Surface((s, b - s), pygame.SRCALPHA)
        self.bottom = pygame.Surface((b - s, s), pygame.SRCALPHA)
        self.corner = pygame.Surface((s, s), pygame.SRCALPHA)
        for piece in (self.right, self.bottom, self.corner):
            piece.fill(color)
        self.block_size = b
        self.offset = s

    def render(self, surface, x, y, free_right, free_below, free_corner):
        """Schatten für einen Block an Bildschirm-Position x, y"""
        b, s = self.block_size, self.offset
        if free_right:
            surface.blit(self.right, (x + b, y + s))
        if free_below:
            surface.blit(self.bottom, (x + s, y + b))
        if free_corner:
            surface.blit(self.corner, (x + b, y + b))


def shadow_sides(is_solid, col, row):
    """Für einen Block: (rechts, unten, rechts unten) frei? - None, wenn rundherum alles voll ist
    (dann fällt kein Schatten). is_solid(col, row): ist dort ein Block?"""
    free = (not is_solid(col + 1, row), not is_solid(col, row + 1), not is_solid(col + 1, row + 1))
    return free if any(free) else None
