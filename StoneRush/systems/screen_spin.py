"""
Schiefer Bildschirm (Wüstenschleim, entities/enemy.py DesertSlime): trifft dich ein Wüstenschleim,
kippt die Spielwelt in eine zufällige Richtung - leicht schräg bis kopfüber - und bleibt
config.DIZZY_TIME Sekunden so stehen (sie schwankt dabei ein wenig), dann dreht sie sich zurück.
Die Steuerung dreht sich NICHT mit - genau das verwirrt. Herzen, Leisten, Pause-Knopf und
Touch-Knöpfe bleiben gerade (man muss sie ja noch treffen können).

Gedreht wird die fertig gezeichnete Spielwelt als ein Bild (pygame.transform.rotate: die Pixel
bleiben scharf). Wo das gedrehte Bild den Bildschirm nicht mehr bedeckt, ist es dunkel.
Kostet nur, solange der Bildschirm schief steht.
"""
import math
import random
import pygame
import config

EDGE_COLOR = (14, 11, 18)  # dunkel: da, wo das gedrehte Bild den Bildschirm nicht bedeckt


class ScreenSpin:
    TURN_IN = 0.45  # Sekunden: so schnell kippt die Welt
    TURN_OUT = 0.6  # Sekunden: so lange dreht sie sich am Ende zurück
    SWAY = 2.5  # Grad: so weit schwankt sie hin und her, solange sie schief steht
    OVERSHOOT = 1.3  # beim Kippen schießt sie etwas über das Ziel hinaus und federt zurück
    NEW_DIRECTION = 45.0  # Grad: ein neuer Treffer kippt mindestens so weit anders als jetzt

    def __init__(self):
        self.angle = 0.0  # Grad, gegen den Uhrzeigersinn (wie pygame.transform.rotate)
        self.age = None  # Sekunden seit dem Treffer (None = Bildschirm steht gerade)
        self.from_angle = 0.0
        self.target = 0.0
        self.held = 0.0  # von diesem Winkel aus dreht sie sich am Ende zurück
        self._world = None  # Bild der Spielwelt, das gedreht wird

    @property
    def active(self):
        return self.age is not None

    def start(self):
        """Getroffen: in eine zufällige Richtung kippen, die Zeit läuft von vorne.
        Steht der Bildschirm schon schief, kippt er deutlich anders als jetzt."""
        for _ in range(20):
            target = random.uniform(config.DIZZY_MIN_ANGLE, config.DIZZY_MAX_ANGLE) * random.choice((-1, 1))
            if abs(self.angle) < 1.0 or abs(target - self.angle) >= self.NEW_DIRECTION:
                break
        self.from_angle, self.target, self.age = self.angle, target, 0.0

    def stop(self):
        """Sofort wieder gerade (neues Level, Neustart)"""
        self.angle, self.age = 0.0, None

    def update(self, delta):
        if self.age is None:
            return
        self.age += delta
        if self.age < config.DIZZY_TIME:
            t = min(1.0, self.age / self.TURN_IN)
            c = self.OVERSHOOT
            ease = 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2  # kippen, etwas zu weit, zurückfedern
            sway = math.sin(self.age * 2.3) * self.SWAY * t
            self.angle = self.held = self.from_angle + (self.target - self.from_angle) * ease + sway
            return
        t = (self.age - config.DIZZY_TIME) / self.TURN_OUT
        if t >= 1.0:
            self.stop()
            return
        self.angle = self.held * (1 - t * t * (3 - 2 * t))  # sanft zurück

    def render(self, surface, draw_world):
        """Spielwelt zeichnen - gedreht, solange der Bildschirm schief steht.
        draw_world(ziel) zeichnet die Spielwelt auf die Fläche ziel."""
        if abs(self.angle) < 0.05:
            draw_world(surface)
            return
        size = surface.get_size()
        if self._world is None or self._world.get_size() != size:
            self._world = pygame.Surface(size).convert()
            self._world.set_colorkey(EDGE_COLOR)  # rotate füllt den neuen Rand mit dieser Farbe
        draw_world(self._world)
        turned = pygame.transform.rotate(self._world, self.angle)
        turned.set_colorkey(None)  # (der Rand ist schon dunkel: ohne Farbschlüssel geht das Zeichnen schneller)
        surface.fill(EDGE_COLOR)
        surface.blit(turned, turned.get_rect(center=(size[0] // 2, size[1] // 2)))
