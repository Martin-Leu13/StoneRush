"""
Rettungskapsel (ESCAPE POD) - für die Raumstation (Welt 6), geht aber in jedem Level: Im Level-Editor
setzt man sie mit Taste P statt des Ziel-Portals ("escape_pod": true in der Level-Datei, siehe
world/level_file.py). Dann läuft oben ein Countdown (config.ESCAPE_POD_TIME = 120 s): Der Stein muss
vorher in die Kapsel - sonst schließt sie die Tür und fliegt ohne ihn weg: GAME OVER
(screens/game_screen.py). Fällt der Stein in den Abgrund, beginnt das Level und der Countdown neu.

Die Kapsel ist hier als Pixel-Art gezeichnet: weißer Rumpf, rote Spitze und rote Flossen, ein rundes
Fenster, die offene Tür (innen Licht), Warnstreifen, oben eine Leuchte (blinkt grün - unter 20 s rot und
schnell), unten zischt Dampf. Unter 10 s glüht schon das Triebwerk, und sie zittert.
Eingestiegen (oder die Zeit ist um): Die Tür gleitet zu, das Triebwerk zündet, Rauch quillt heraus -
dann hebt sie ab und schießt mit einem Feuerschweif nach oben aus dem Bild (pod_launch.wav).
"""
import math
import random
import pygame
import sound_effects

ART_W, ART_H = 22, 32  # Grafik-Pixel
SCALE = 4  # ein Grafik-Pixel = 4 Bildschirm-Pixel (etwas größer als das Ziel-Portal: 2 x 3 Felder)
CX = 11  # Mitte des Rumpfs (Grafik-Pixel)
DOOR = pygame.Rect(8, 16, 6, 10)  # die Tür (Grafik-Pixel)
NOZZLE_Y = 31  # unter dieser Zeile kommt das Feuer heraus

OUTLINE = (36, 40, 56)
HULL = (214, 218, 228)
HULL_LIGHT = (242, 244, 250)
HULL_DARK = (166, 172, 190)
RED = (206, 52, 40)
RED_LIGHT = (240, 104, 82)
RED_DARK = (140, 30, 26)
GLASS = (74, 150, 232)
GLASS_LIGHT = (196, 232, 255)
METAL = (72, 76, 90)
METAL_LIGHT = (112, 118, 134)
INSIDE = (22, 26, 40)
INSIDE_LIGHT = (255, 214, 130)
DOOR_PANEL = (184, 190, 206)
STRIPE_YELLOW = (255, 194, 14)
GREEN = (60, 230, 90)
ALARM = (255, 40, 30)
FLAME = [(255, 255, 240), (255, 230, 90), (255, 150, 20), (236, 70, 10)]  # innen -> außen
SMOKE = [(200, 204, 214), (160, 164, 176), (120, 124, 138)]

CLOSE_TIME = 0.55  # s: die Tür gleitet zu
IGNITION_TIME = 0.8  # s: das Triebwerk zündet (Rauch, Zittern)
LAUNCH_ACCEL = 900.0  # px/s²: so schnell wird sie beim Abheben schneller
GONE_TIME = 1.6  # s nach dem Abheben: weg (oben aus dem Bild)


def _half_width(y):
    """Halbe Breite des Rumpfs in Zeile y (Grafik-Pixel) - oben spitz, unten etwas schmaler"""
    if y < 2:
        return 0
    if y < 10:
        return [1, 2, 3, 4, 5, 6, 7, 7][y - 2]
    if y <= 27:
        return 8
    return {28: 7, 29: 6}.get(y, 0)


class EscapePod:
    """Die Rettungskapsel: wartet mit offener Tür - der Stein steigt ein, oder sie fliegt ohne ihn weg"""

    def __init__(self, goal_rect):
        width, height = ART_W * SCALE, ART_H * SCALE
        self.rect = pygame.Rect(0, 0, width, height)  # Bild (Welt-px), unten auf dem Ziel-Feld
        self.rect.midbottom = goal_rect.midbottom
        self.state = "waiting"  # waiting -> closing -> ignition -> launch -> gone
        self.state_time = 0.0
        self.time = 0.0
        self.boarded = False  # ist der Stein drin?
        self.lift = 0.0  # px: so weit ist sie schon nach oben geflogen
        self.speed = 0.0
        self.shake = 0.0
        self.time_left = None  # vom GameScreen: Sekunden bis zum Abflug (für die Leuchte)
        self.particle_system = None
        self.smoke_timer = 0.0
        self._smoke_rng = random.Random(4)

    def set_particle_system(self, particle_system):
        self.particle_system = particle_system

    # ------------------------------------------------------------------ Zustand

    def door_rect(self):
        """Hier steigt der Stein ein (Welt-px): die Tür und etwas drumherum"""
        door = pygame.Rect(self.rect.x + DOOR.x * SCALE, self.rect.y + DOOR.y * SCALE,
                           DOOR.w * SCALE, DOOR.h * SCALE)
        return door.inflate(36, 12)

    @property
    def waiting(self):
        return self.state == "waiting"

    @property
    def done(self):
        """Weggeflogen (mit dem Stein oder ohne ihn)"""
        return self.state == "gone"

    def board(self):
        """Der Stein ist drin: Tür zu und los"""
        if self.waiting:
            self.boarded = True
            self._set_state("closing")
            sound_effects.play("pod_launch")

    def leave(self):
        """Die Zeit ist um: Tür zu - sie fliegt ohne den Stein"""
        if self.waiting:
            self.boarded = False
            self._set_state("closing")
            sound_effects.play("pod_launch")

    def _set_state(self, state):
        self.state = state
        self.state_time = 0.0

    def nozzle(self):
        """Wo das Feuer herauskommt (Welt-px)"""
        return pygame.Vector2(self.rect.x + CX * SCALE, self.rect.y + NOZZLE_Y * SCALE - self.lift)

    def update(self, delta, time_left=None):
        self.time += delta
        self.state_time += delta
        self.time_left = time_left
        self.shake = 0.0
        if self.state == "waiting":
            self.smoke_timer -= delta
            if self.smoke_timer <= 0:  # unten zischt Dampf heraus
                self.smoke_timer = 0.35 if time_left is None or time_left > 10 else 0.12
                self._smoke(2, speed=40)
            if time_left is not None and time_left < 10:
                self.shake = 0.6 + 1.2 * (1 - time_left / 10)  # das Triebwerk läuft warm
        elif self.state == "closing":
            if self.state_time >= CLOSE_TIME:
                self._set_state("ignition")
        elif self.state == "ignition":
            self.shake = 1.5 + 2.5 * self.state_time / IGNITION_TIME
            if random.random() < delta * 40:
                self._smoke(3, speed=160)
            if self.state_time >= IGNITION_TIME:
                self._set_state("launch")
                self._smoke(30, speed=260)  # sie hebt ab: eine große Rauchwolke
        elif self.state == "launch":
            self.speed += LAUNCH_ACCEL * delta
            self.lift += self.speed * delta
            self.shake = max(0.0, 3.0 - self.state_time * 3)
            self._trail(delta)
            if self.state_time >= GONE_TIME:
                self._set_state("gone")

    def _smoke(self, count, speed):
        if self.particle_system is None:
            return
        base = self.nozzle()
        for _ in range(count):
            angle = random.uniform(math.pi * 0.05, math.pi * 0.95)  # zur Seite und nach oben
            v = random.uniform(0.4, 1.0) * speed
            side = random.choice((-1, 1))
            self.particle_system.spawn_particle(base.x + random.uniform(-10, 10), base.y - 2, random.choice(SMOKE),
                                                vx=side * math.cos(angle) * v, vy=-abs(math.sin(angle)) * v * 0.5,
                                                lifetime=random.uniform(0.5, 1.1), size=random.uniform(3, 6),
                                                gravity=-40.0)

    def _trail(self, delta):
        """Beim Abheben: Funken und Rauch fallen aus dem Feuer nach unten"""
        if self.particle_system is None:
            return
        base = self.nozzle()
        for _ in range(int(delta * 120) + 1):
            self.particle_system.spawn_particle(base.x + random.uniform(-6, 6), base.y + random.uniform(10, 40),
                                                random.choice(FLAME[1:] + SMOKE[:1]), vx=random.uniform(-60, 60),
                                                vy=random.uniform(60, 220), lifetime=random.uniform(0.3, 0.7),
                                                size=random.uniform(2, 5), gravity=100.0)

    # ------------------------------------------------------------------ Zeichnen

    def _door_closed(self):
        """Wie weit die Tür zu ist (0 = offen, 1 = zu)"""
        if self.state == "waiting":
            return 0.0
        if self.state == "closing":
            k = min(1.0, self.state_time / CLOSE_TIME)
            return k * k * (3 - 2 * k)
        return 1.0

    def _beacon(self):
        """Die Leuchte oben: blinkt grün - kurz vor dem Abflug rot und schnell"""
        if self.state != "waiting":
            return ALARM if int(self.time * 8) % 2 == 0 else RED_DARK
        left = self.time_left
        if left is not None and left < 20:
            return ALARM if int(self.time * (4 + 8 * (1 - left / 20))) % 2 == 0 else RED_DARK
        return GREEN if int(self.time * 1.5) % 2 == 0 else (30, 110, 50)

    def _draw_small(self):
        """Die Kapsel in Grafik-Pixeln (jedes Bild neu: die Tür und die Leuchte ändern sich)"""
        image = pygame.Surface((ART_W, ART_H), pygame.SRCALPHA)
        put = image.set_at
        # Flossen (hinter dem Rumpf): links und rechts unten, bis zum Boden
        for y in range(20, ART_H):
            reach = min(3, (y - 20) // 2 + 1)
            for k in range(reach):
                put((CX - 8 - k, y), RED_DARK if k == reach - 1 else RED)
                put((CX + 7 + k, y), RED_DARK if k == reach - 1 else RED)
        # Rumpf
        for y in range(ART_H):
            hw = _half_width(y)
            for x in range(CX - hw, CX + hw):
                if y <= 8:
                    color = RED_LIGHT if x == CX - hw else RED_DARK if x >= CX + hw - 2 else RED  # rote Spitze
                elif y == 10:
                    color = RED  # roter Streifen
                else:
                    color = HULL_LIGHT if x == CX - hw else HULL_DARK if x >= CX + hw - 3 else HULL
                put((x, y), color)
        for y in range(12, 28, 5):  # Blechfugen
            for x in range(CX - 7, CX + 6):
                if image.get_at((x, y))[:3] == HULL:
                    put((x, y), HULL_DARK)
        # Fenster
        for x in range(CX - 4, CX + 4):
            for y in range(10, 18):
                d = math.hypot(x + 0.5 - CX, y + 0.5 - 14)
                if d < 2.6:
                    put((x, y), GLASS_LIGHT if (x, y) == (CX - 2, 13) else GLASS)
                elif d < 3.6:
                    put((x, y), METAL)
        # Tür: innen dunkel mit warmem Licht - die Tür gleitet von links zu
        door = DOOR.move(0, 1)
        for x in range(door.left, door.right):
            for y in range(door.top, door.bottom):
                put((x, y), INSIDE_LIGHT if y == door.top else (150, 110, 60) if y == door.top + 1 else INSIDE)
        closed = int(round(self._door_closed() * door.w))
        for x in range(door.left, door.left + closed):
            for y in range(door.top, door.bottom):
                put((x, y), HULL_DARK if x == door.left + closed - 1 else DOOR_PANEL)
        for x in range(door.left - 1, door.right + 1):  # Rahmen
            put((x, door.top - 1), METAL_LIGHT)
            put((x, door.bottom), METAL_LIGHT)
        for y in range(door.top - 1, door.bottom + 1):
            put((door.left - 1, y), METAL_LIGHT)
            put((door.right, y), METAL_LIGHT)
        for x in range(CX - 7, CX + 7):  # Warnstreifen unter der Tür
            put((x, 28), STRIPE_YELLOW if (x // 2) % 2 == 0 else OUTLINE)
        # Triebwerk unten
        for y, (left, right) in ((29, (CX - 3, CX + 3)), (30, (CX - 4, CX + 4))):
            for x in range(left, right):
                put((x, y), METAL_LIGHT if x == left else METAL)
        # Leuchte oben
        beacon = self._beacon()
        for x, y in ((CX - 1, 0), (CX, 0), (CX - 1, 1), (CX, 1)):
            put((x, y), beacon)
        # Umriss (dunkel) um alles
        mask = pygame.mask.from_surface(image)
        outline = [(x + dx, y + dy) for x, y in mask.outline() for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))]
        for x, y in outline:
            if 0 <= x < ART_W and 0 <= y < ART_H and not mask.get_at((x, y)):
                put((x, y), OUTLINE)
        return image

    def render(self, surface, camera_offset):
        if self.state == "gone":
            return
        x = self.rect.x - camera_offset[0]
        y = self.rect.y - camera_offset[1] - self.lift
        if self.shake:
            x += random.uniform(-self.shake, self.shake)
            y += random.uniform(-self.shake, self.shake) * 0.5
        if y > surface.get_height() or y + self.rect.h < -400 or x > surface.get_width() or x + self.rect.w < 0:
            return
        self._render_flame(surface, x, y)
        if self.state == "waiting" and self.time_left is not None:  # Licht aus der offenen Tür
            glow = 0.5 + 0.5 * math.sin(self.time * 3)
            door = pygame.Rect(x + DOOR.x * SCALE, y + (DOOR.y + 1) * SCALE, DOOR.w * SCALE, DOOR.h * SCALE)
            light = door.inflate(10, 4)
            k = int(26 + 20 * glow)
            surface.fill((k, int(k * 0.8), int(k * 0.4)), light, special_flags=pygame.BLEND_RGB_ADD)
        image = pygame.transform.scale(self._draw_small(), (ART_W * SCALE, ART_H * SCALE))
        surface.blit(image, (int(x), int(y)))
        if self._beacon() in (ALARM, GREEN):  # die Leuchte strahlt
            color = self._beacon()
            bx, by = x + CX * SCALE, y + 1.0 * SCALE
            for radius, strength in ((11, 0.14), (6, 0.3)):
                glow = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
                pygame.draw.circle(glow, color + (int(255 * strength),), (radius, radius), radius)
                surface.blit(glow, (int(bx - radius), int(by - radius)), special_flags=pygame.BLEND_RGBA_ADD)

    def _render_flame(self, surface, x, y):
        """Das Feuer unter dem Triebwerk (in Grafik-Pixeln, flackert)"""
        if self.state == "waiting":
            left = self.time_left
            if left is None or left >= 10:
                return
            length = 1 + int(3 * (1 - left / 10))  # warmlaufen: ein kleines Flämmchen
        elif self.state == "closing":
            return
        elif self.state == "ignition":
            length = 3 + int(9 * self.state_time / IGNITION_TIME)
        else:
            length = 12 + min(16, int(self.state_time * 20))
        top = y + NOZZLE_Y * SCALE
        for row in range(length):
            k = row / max(1, length - 1)
            half = 4 - 3 * k + random.uniform(-0.6, 0.6)  # oben breit, unten spitz
            for layer, color in enumerate(FLAME[::-1]):  # außen zuerst
                w = half * (1.0 - 0.24 * layer) * (1 - 0.3 * k)
                if w <= 0.2:
                    continue
                left_x = x + (CX - w) * SCALE
                surface.fill(color, (int(left_x) // SCALE * SCALE, int(top + row * SCALE),
                                     max(SCALE, int(2 * w) * SCALE), SCALE))
