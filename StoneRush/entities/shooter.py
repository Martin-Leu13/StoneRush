"""
Shooter (shooter.png): ein Geschütz aus Eisen, so groß wie ein Block - und auch genauso fest. Er kann
sich nicht bewegen und ist unzerstörbar: Man kann auf ihm stehen, Rammen prallt ab (wie an einer
Wand), auch unschlagbar (Power-up) macht ihm nichts. Die Schleime laufen nicht durch ihn hindurch.

Er schießt die roten Laserkugeln von Lord Slimer (entities/boss.py: BossShot) auf den Stein:
- sobald der Stein nah genug ist - auch durch Wände hindurch (Verstecken hilft nicht!)
- vor jedem Schuss lädt er kurz auf: die rote Linse glüht immer heller, rote Funken werden in sie
  hineingesogen - dann knallt es und die Kugel fliegt los
- er zielt ein bisschen dahin, wo der Stein gleich sein wird (config.SHOOTER_SHOT_LEAD)
- die helle Stelle in der Linse (die Pupille) schaut immer zum Stein (er beobachtet ihn)
- beim Aufladen leuchtet alles Rote an ihm (die ganze Linse) immer heller, beim Schuss ganz hell -
  und strahlt rot nach außen
- die Kugeln fliegen durch Wände und Boden hindurch und kosten ein Leben - im Dash zerplatzen sie.
  Sonst fliegen sie immer weiter (keine Lebenszeit), bis sie das Level verlassen
- auf der Raumstation (Welt 6) ist er langsamer wie alle Gegner (GameScreen gibt ihm die halbe Zeit)

In der Level-Datei ist er ein Block: Zeichen "T" in "rows" (world/level_file.py: SHOOTER).
"""
import math
import random
import pygame
from entities.block import Block
from entities.boss import BossShot, make_glow, RED, DARK_RED, WHITE_HOT, SPARK_COLORS
from enums import BlockType
from sprite_manager import SpriteManager
import config
import sound_effects

LENS = pygame.Rect(5, 5, 4, 4)  # die rote Linse in shooter.png (Grafik-Pixel)
LENS_LIGHT = (255, 74, 86)  # oben links: angeleuchtet
LENS_DARK = (255, 0, 13)  # unten rechts: im Schatten
LENS_SHINE = (255, 110, 119)  # die helle Stelle (schaut zum Stein)
LIGHT_UP = (255, 120, 100)  # so viel heller wird alles Rote beim Schuss (dazu addiert)
LIGHT_STEPS = 12  # so viele Helligkeits-Stufen werden vorbereitet
SPAWN_DISTANCE = 24  # px von der Mitte: hier kommt die Kugel heraus (außerhalb des eigenen Blocks)


def _lens_pixel(x, y, shine_x, shine_y):
    """Farbe der Linse an (x, y): Schatten unten rechts, die helle 2x2-Stelle bei (shine_x, shine_y)"""
    if shine_x <= x < shine_x + 2 and shine_y <= y < shine_y + 2:
        return LENS_SHINE
    if x == LENS.right - 1 or y == LENS.bottom - 1:
        return LENS_DARK
    return LENS_LIGHT


def _is_red(color):
    """Ein roter Pixel (die Linse) - nicht das graue Eisen"""
    r, g, b, a = color
    return a > 0 and r > 200 and r - max(g, b) > 80


class Shooter(Block):
    """Unzerstörbares Geschütz: fester Block, der rote Laserkugeln auf den Stein schießt"""

    _images = None  # (dx, dy) -> Bild (32x32): die helle Stelle der Linse links/rechts/oben/unten
    _lit = None  # [Stufe] -> was auf die roten Pixel addiert wird (schwarz = nichts): sie leuchten
    _halo = None  # [Stufe] -> roter Schein um die Linse (wird dazu addiert wie Licht: macht nichts dunkler)

    @classmethod
    def images(cls):
        """Ein Bild pro Blickrichtung (die helle Stelle wandert in der Linse) - aus shooter.png"""
        if cls._images is None:
            size = (int(config.BLOCK_SIZE), int(config.BLOCK_SIZE))
            base = SpriteManager().get_sprite("shooter")
            if base is None:  # (ohne Bild: grauer Block mit roter Mitte)
                base = pygame.Surface((14, 14), pygame.SRCALPHA)
                base.fill((115, 115, 115))
                base.fill(LENS_DARK, LENS)
            cls._images = {}
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    small = base.copy()
                    shine_x, shine_y = LENS.x + 1 + dx, LENS.y + 1 + dy
                    for x in range(LENS.left, LENS.right):
                        for y in range(LENS.top, LENS.bottom):
                            small.set_at((x, y), _lens_pixel(x, y, shine_x, shine_y))
                    cls._images[(dx, dy)] = pygame.transform.scale(small, size)
            # alles Rote (in jeder Blickrichtung dieselben Pixel): so leuchtet es auf
            red = pygame.Surface(size)  # schwarz - nur die roten Pixel bekommen LIGHT_UP
            image = cls._images[(0, 0)]
            for x in range(size[0]):
                for y in range(size[1]):
                    if _is_red(tuple(image.get_at((x, y)))):
                        red.set_at((x, y), LIGHT_UP)
            glow = make_glow(11, 2, RED, 190)
            halo = pygame.Surface(glow.get_size())  # (auf Schwarz: so viel Rot kommt dazu)
            halo.blit(glow, (0, 0))
            cls._lit, cls._halo = [], []
            for step in range(1, LIGHT_STEPS + 1):
                k = int(255 * step / LIGHT_STEPS)
                for full, steps in ((red, cls._lit), (halo, cls._halo)):
                    dimmed = full.copy()
                    dimmed.fill((k, k, k), special_flags=pygame.BLEND_RGB_MULT)
                    steps.append(dimmed)
        return cls._images

    def __init__(self, col, row, level):
        size = config.BLOCK_SIZE
        super().__init__(col * size, row * size, BlockType.SHOOTER, level.biome)
        self.level = level
        self.col, self.row = col, row
        self.shots = []
        self.particle_system = None
        self.cooldown = random.uniform(0.4, 1.2)  # (mehrere Shooter schießen nicht im Gleichtakt)
        self.charge = 0.0  # 0 .. config.SHOOTER_CHARGE_TIME: lädt auf
        self.flash = 0.0  # nach dem Schuss: alles Rote leuchtet noch (1 -> 0)
        self.look = (0, 0)  # wohin die helle Stelle der Linse schaut
        self.sees_player = False
        self.time = random.uniform(0, 10)
        self.suck_timer = 0.0
        self.sprite = self.images()[(0, 0)]

    def set_particle_system(self, particle_system):
        self.particle_system = particle_system

    @property
    def center(self):
        half = config.BLOCK_SIZE / 2
        return pygame.Vector2(self.position.x + half, self.position.y + half)

    # ------------------------------------------------------------------ Denken

    def can_see(self, player):
        """Bemerkt er den Stein? Nur die Entfernung zählt - Wände schützen nicht (die Kugeln fliegen
        durch sie hindurch)"""
        origin = self.center
        target = pygame.Vector2(player.position.x + player.width / 2, player.position.y + player.height / 2)
        return (target - origin).length() <= config.SHOOTER_RANGE

    def _aim(self, player):
        """Richtung zum Stein - etwas vorgehalten (dahin, wo er gleich ist, wenn er weiterläuft)"""
        origin = self.center
        target = pygame.Vector2(player.position.x + player.width / 2, player.position.y + player.height / 2)
        flight = (target - origin).length() / config.SHOOTER_SHOT_SPEED
        target.x += player.velocity.x * config.SHOOTER_SHOT_LEAD * min(flight, 1.0)
        direction = target - origin
        if direction.length() < 1:
            return pygame.Vector2(1, 0)
        return direction.normalize()

    def update(self, delta, player):
        """delta: auf der Raumstation die halbe Zeit (wie bei allen Gegnern)"""
        self.time += delta
        self.flash = max(0.0, self.flash - delta * 2.5)
        for shot in self.shots:
            shot.update(delta)
            if shot.popped:
                self._puff(shot.position, 8, [RED, DARK_RED, WHITE_HOT], 90)
                shot.popped = False
        self.shots = [shot for shot in self.shots if not shot.is_dead]

        self.sees_player = player is not None and self.can_see(player)
        if self.sees_player:
            aim = self._aim(player)
            self.look = (round(aim.x * 0.9), round(aim.y * 0.9))  # die helle Stelle schaut zum Stein
        else:
            self.look = (0, 0)
        self.sprite = self.images()[self.look]

        self.cooldown = max(0.0, self.cooldown - delta)
        if not self.sees_player:
            self.charge = max(0.0, self.charge - delta * 2)  # verliert ihn: die Linse kühlt ab
            return
        if self.cooldown > 0:
            return
        self.charge += delta
        self._suck_sparks(delta)
        if self.charge >= config.SHOOTER_CHARGE_TIME:
            self._fire(self._aim(player))

    def _fire(self, direction):
        origin = self.center + direction * SPAWN_DISTANCE
        velocity = direction * config.SHOOTER_SHOT_SPEED
        self.shots.append(BossShot(origin.x, origin.y, velocity.x, velocity.y, self.level,
                                   through_walls=True, forever=True))
        self.charge = 0.0
        self.cooldown = config.SHOOTER_SHOT_INTERVAL
        self.flash = 1.0
        sound_effects.play_at("shot_fire", self.center.x, self.center.y, volume=0.25, limit=3)
        if self.particle_system is not None:  # Mündungsfeuer in Schussrichtung
            angle = math.atan2(direction.y, direction.x)
            for _ in range(8):
                a = angle + random.uniform(-0.6, 0.6)
                v = random.uniform(60, 180)
                self.particle_system.spawn_particle(origin.x, origin.y, random.choice(SPARK_COLORS),
                                                    vx=math.cos(a) * v, vy=math.sin(a) * v,
                                                    lifetime=random.uniform(0.1, 0.25), size=random.uniform(1.5, 2.5),
                                                    gravity=0.0)

    def _suck_sparks(self, delta):
        """Beim Aufladen: rote Funken fliegen von außen in die Linse"""
        self.suck_timer -= delta
        if self.particle_system is None or self.suck_timer > 0:
            return
        self.suck_timer = 0.05
        c = self.center
        angle = random.uniform(0, 2 * math.pi)
        distance = random.uniform(20, 28)
        life = random.uniform(0.15, 0.22)
        x, y = c.x + math.cos(angle) * distance, c.y + math.sin(angle) * distance
        self.particle_system.spawn_particle(x, y, random.choice([RED, (255, 90, 70), WHITE_HOT]),
                                            vx=-math.cos(angle) * distance / life, vy=-math.sin(angle) * distance / life,
                                            lifetime=life, size=random.uniform(1.2, 2.0), gravity=0.0)

    def _puff(self, position, count, colors, speed):
        if self.particle_system is None:
            return
        for _ in range(count):
            angle = random.uniform(0, 2 * math.pi)
            v = random.uniform(0.3, 1.0) * speed
            self.particle_system.spawn_particle(position.x, position.y, random.choice(colors),
                                                vx=math.cos(angle) * v, vy=math.sin(angle) * v,
                                                lifetime=random.uniform(0.25, 0.5), size=random.uniform(2, 3.5),
                                                gravity=150.0)

    # ------------------------------------------------------------------ Zeichnen

    def heat(self):
        """Wie hell das Rote gerade leuchtet: 0 .. 1 (beim Aufladen immer heller, beim Schuss ganz)"""
        heat = max(self.flash, (self.charge / config.SHOOTER_CHARGE_TIME) ** 1.5)
        idle = 0.1 + 0.05 * math.sin(self.time * 3)  # glimmt auch in Ruhe ein bisschen
        return min(1.0, max(heat, idle))

    def render(self, surface, camera_offset):
        """Der Block (mit den anderen Blöcken gezeichnet) - alles Rote leuchtet beim Aufladen und Schießen"""
        x = int(self.position.x - camera_offset[0])
        y = int(self.position.y - camera_offset[1])
        surface.blit(self.sprite, (x, y))
        step = int(round(self.heat() * LIGHT_STEPS))
        if step <= 0:
            return
        halo = self._halo[step - 1]  # roter Schein nach außen ...
        half = int(config.BLOCK_SIZE // 2)
        surface.blit(halo, (x + half - halo.get_width() // 2, y + half - halo.get_height() // 2),
                     special_flags=pygame.BLEND_RGB_ADD)
        surface.blit(self._lit[step - 1], (x, y), special_flags=pygame.BLEND_RGB_ADD)  # ... alles Rote leuchtet

    def render_shots(self, surface, camera_offset):
        """Die Kugeln - nur die, die man gerade sieht (sie fliegen lange, es können viele sein)"""
        left, top = camera_offset
        width, height = surface.get_size()
        for shot in self.shots:
            x, y = shot.position
            if left - 40 < x < left + width + 40 and top - 40 < y < top + height + 40:
                shot.render(surface, camera_offset)
