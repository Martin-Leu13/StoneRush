"""
Benachrichtigung oben, sobald man etwas freischaltet (skins.py): "NEW SKIN UNLOCKED!" oder
"NEW TRAIL UNLOCKED!" mit dem Namen - z.B. nach einem Boss, nach Level 50, nach 100 Toden
(FAILURE), nach 100 Klicks auf gesperrte Level (WRONG LEVEL) oder wenn Martin einem folgt (VEXTAIL).

Das Schild kommt über jedem Bildschirm, auch mitten im Level (main.py zeichnet es zuletzt): Es fällt
von oben herein, sprüht Funken, zeigt den Stein mit dem Neuen (eine neue Spur sprüht beim Dash ihre
Partikel) und fährt nach ein paar Sekunden wieder hoch. Mehreres kommt nacheinander.

Bis man es im Skin-Menü angeschaut hat, ist es NEU: roter Punkt (screens/ui.py: draw_new_dot) am
ACCOUNT-Knopf, am SKINS-Knopf und an der Kachel im Skin-Menü.
"""
import math
import pygame
from screens.ui import Sparks, draw_text, draw_new_dot, panel, add_halo, fit_scale, U, COLOR_HIGHLIGHT, GLOW_GOLD
from entities.stone_look import StoneLook, DENIED_COLORS
from particle_system import ParticleSystem
import skins
import config

WIDTH, HEIGHT = 372, 78  # so groß ist das Schild (ein Vielfaches der UI-Pixel) - Herzen und Ausdauer bleiben frei
TOP = 10  # so weit unter dem oberen Rand steht es
SLIDE_IN, STAY, SLIDE_OUT = 0.45, 3.6, 0.35  # s: hereinfallen, stehen, hochfahren
CHECK_INTERVAL = 0.25  # s: so oft wird nachgeschaut, ob etwas neu freigeschaltet ist
STONE = 48  # so groß ist der Stein auf dem Schild
STONE_AREA = 100  # links: hier ist der Stein (mit seiner Spur)
PANEL_THEME = ((70, 70, 70), (62, 62, 62), (255, 126, 0), None)  # dunkler Stein, oranger Rand (wie im Skin-Menü)


def _ease_out_back(k):
    """0..1 - schießt am Ende ein kleines Stück über das Ziel hinaus und federt zurück"""
    c = 1.70158
    return 1 + (c + 1) * (k - 1) ** 3 + c * (k - 1) ** 2


class UnlockBanner:
    """Das Schild oben. update(delta, progress) jedes Bild, dann render(surface)"""

    def __init__(self):
        self.progress = None
        self.known = set()  # was der Spieler schon freigeschaltet hat (skins.key)
        self.queue = []  # was noch gezeigt werden muss: [(Art, Skin / Spur)]
        self.current = None  # was gerade gezeigt wird
        self.time = 0.0  # so lange ist das Schild schon da
        self.landed = False
        self.check_timer = 0.0
        self.sparks = Sparks()
        self.particles = ParticleSystem()  # die Partikel der Spur (in Koordinaten des Schilds)
        self.look = None
        self.panel = panel(WIDTH, HEIGHT, PANEL_THEME, depth=2)

    @property
    def showing(self):
        return self.current is not None

    def update(self, delta, progress):
        self.check_timer -= delta
        if progress is not self.progress:
            # anderer Spieler (oder gerade gestartet): was er schon hat, ist keine Nachricht
            self.progress = progress
            self.known = skins.unlocked_keys(progress)
            self.check_timer = CHECK_INTERVAL
        elif self.check_timer <= 0:
            self.check_timer = CHECK_INTERVAL
            unlocked = skins.unlocked_keys(progress)
            fresh = unlocked - self.known
            self.queue += [(kind, item) for kind, item in skins.rewards() if skins.key(kind, item) in fresh]
            self.known = unlocked
        if self.current is None and self.queue:
            self._start(*self.queue.pop(0))
        if self.current is not None:
            self.time += delta
            if not self.landed and self.time >= SLIDE_IN * 0.7:
                self.landed = True
                self.sparks.burst(self._rect(), self._colors(), count=36, speed=(90, 300))
            kind, _ = self.current
            if kind == "trail":
                x, y = self._stone_center()
                self.look.emit(self.particles, x, y, 1, delta)
            self.particles.update(delta)
            if self.time >= SLIDE_IN + STAY + SLIDE_OUT:
                self.current = None
                self.particles.clear()
        self.sparks.update(delta)

    def _start(self, kind, item):
        self.current = (kind, item)
        self.time = 0.0
        self.landed = False
        self.particles.clear()
        if kind == "skin":
            self.look = StoneLook(item["id"], "standard", size=(STONE, STONE))
        else:
            self.look = StoneLook(skins.chosen_skin(), item["id"], size=(STONE, STONE))

    def _colors(self):
        """Farben der Funken: Gold - bei VEXTAIL Gold-Orange, bei WRONG LEVEL rot"""
        _, item = self.current
        if item.get("gift"):
            return [*skins.GIFT_COLORS, (255, 255, 255)]
        if item["id"] == "wrong_level":
            return DENIED_COLORS + [(255, 255, 255)]
        return [GLOW_GOLD, COLOR_HIGHLIGHT, (255, 255, 255)]

    def _rect(self):
        """Wo das Schild gerade ist (es fällt herein, steht, fährt wieder hoch)"""
        t = self.time
        hidden = -HEIGHT - 3 * U * 2 - 20  # ganz über dem Bildschirm
        if t < SLIDE_IN:
            y = hidden + (TOP - hidden) * _ease_out_back(t / SLIDE_IN)
        elif t < SLIDE_IN + STAY:
            y = TOP
        else:
            k = min(1.0, (t - SLIDE_IN - STAY) / SLIDE_OUT)
            y = TOP + (hidden - TOP) * k * k
        rect = pygame.Rect(0, 0, WIDTH, HEIGHT)
        rect.midtop = (config.WINDOW_WIDTH // 2, int(y))
        return rect

    def _stone_center(self):
        """Mitte des Steins - in Koordinaten des Schilds. Eine Spur braucht links Platz."""
        kind, _ = self.current
        x = STONE_AREA - 14 - STONE // 2 if kind == "trail" else STONE_AREA // 2 + 4
        return x, HEIGHT // 2 + 1

    def render(self, surface):
        if self.current is not None:
            self._render_banner(surface)
        self.sparks.render(surface)

    def _render_banner(self, surface):
        kind, item = self.current
        rect = self._rect()
        if rect.bottom + 3 * U * 2 < 0:
            return
        add_halo(surface, rect, GLOW_GOLD, 0.45 + 0.2 * math.sin(self.time * 5), spread=16)
        surface.blit(self.panel, rect.topleft)
        inner = rect.inflate(-2 * U, -2 * U)

        # Glanz: ein heller Streifen huscht einmal über das Schild, wenn es ankommt
        shine = (self.time - SLIDE_IN * 0.7) / 0.5
        if 0 <= shine <= 1:
            band = pygame.Rect(inner.x + int((inner.width + 60) * shine) - 40, inner.y, 18, inner.height)
            surface.fill((70, 70, 70), band.clip(inner), special_flags=pygame.BLEND_RGB_ADD)

        # links der Stein: mit dem neuen Skin (schwebt leicht) oder beim Dash mit der neuen Spur
        old_clip = surface.get_clip()
        surface.set_clip(inner.clip(old_clip) if old_clip else inner)
        x, y = self._stone_center()
        if kind == "trail":
            image, trail = self.look.dash_image(self.time)
            surface.blit(image, (rect.x + x - STONE // 2 - trail, rect.y + y - STONE // 2))
            self.particles.render(surface, (-rect.x, -rect.y))
        else:
            bob = int(round(2 * math.sin(self.time * 4)))
            surface.blit(self.look.idle, (rect.x + x - STONE // 2, rect.y + y - STONE // 2 + bob))
        surface.set_clip(old_clip)

        # rechts der Text
        text_x = rect.x + STONE_AREA + (WIDTH - STONE_AREA - 16) // 2
        title = "NEW SKIN UNLOCKED!" if kind == "skin" else "NEW TRAIL UNLOCKED!"
        draw_text(surface, title, (text_x, rect.y + 23), fit_scale(title, WIDTH - STONE_AREA - 32, 2), COLOR_HIGHLIGHT)
        name = item["name"]
        color = skins.GIFT_COLORS[0] if item.get("gift") else (255, 255, 255)
        draw_text(surface, name, (text_x, rect.y + 51), fit_scale(name, WIDTH - STONE_AREA - 32, 4), color,
                  GLOW_GOLD, 0.6 + 0.25 * math.sin(self.time * 4))
        draw_new_dot(surface, (rect.right - 4, rect.top + 4), self.time)
