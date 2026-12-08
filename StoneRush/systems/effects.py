"""
Licht-Effekte, die das Spiel schöner machen (wie "Shader", aber ohne Grafikkarte):
alles wird einmal klein vorberechnet, weich vergrößert und dann pro Bild nur noch
drübergelegt - so läuft es auch im Browser auf dem Handy flüssig.

- Lichtstrahlen von oben links und Vignette (zu den Ecken hin dunkler) -
  beide fest im Hintergrundbild, siehe world/sky.py
- grünes Leuchten ums Portal
- weiche Schatten der Blöcke nach rechts unten

Ausschalten: config.EFFECTS = False
"""
import math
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


def make_vignette(size):
    """Zu den Ecken hin leicht dunkler. Wird wie die Lichtstrahlen fest in den Hintergrund
    eingerechnet - ein halbdurchsichtiges Bild über dem ganzen Bildschirm wäre pro Bild
    im Browser zu langsam (Handy!)"""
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
            small.set_at((x, y), (0, 0, 24, min(255, int(160 * strength * strength))))
    return _smooth(small, size)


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

    def __init__(self, block_size):
        s, b = SHADOW_OFFSET, int(block_size)
        color = (0, 0, 16, SHADOW_ALPHA)
        self.right = pygame.Surface((s, b - s), pygame.SRCALPHA)
        self.bottom = pygame.Surface((b - s, s), pygame.SRCALPHA)
        self.corner = pygame.Surface((s, s), pygame.SRCALPHA)
        for piece in (self.right, self.bottom, self.corner):
            piece.fill(color)
        self.block_size = b

    def render(self, surface, x, y, free_right, free_below, free_corner):
        """Schatten für einen Block an Bildschirm-Position x, y"""
        b, s = self.block_size, SHADOW_OFFSET
        if free_right:
            surface.blit(self.right, (x + b, y + s))
        if free_below:
            surface.blit(self.bottom, (x + s, y + b))
        if free_corner:
            surface.blit(self.corner, (x + b, y + b))
