"""
WALL DEMON, der Boss von Welt 3 (assets/wall_demon.png): eine Wand aus 4 x 4 Gleitsteinen mit
einem großen Auge in der Mitte. Martin setzt ihn im Level-Editor (Werkzeug M) wie die anderen
Bosse; in einem Ruinen-Level ist er der Boss (world/biome.py: "boss"). Er ersetzt das Ziel:
Ist er besiegt, ist das Level geschafft.

So kämpft er (im selben Takt wie Lord Slimer, siehe entities/boss.py):
- Seine Pupille schaut immer zum Stein.
- Kommt der Stein nah heran (config.DEMON_ACTIVATE_RANGE), beginnt der Kampf.
- Angriff: Er schwebt hoch über dem Stein hin und her, in einem blauen elektrischen Schutzfeld.
  Aus seiner Pupille schießt er blaue Laserstrahlen: Erst zielt er mit einem dünnen Strahl, der dem
  Stein folgt - kurz vor dem Schuss hält er still (jetzt ausweichen!) - dann brennt der Strahl
  kurz, genau dort, wo zuletzt der Zielstrahl war. Der Laser kostet ein Leben (im Dash nicht). Er ist
  unendlich lang: Er geht durch Blöcke und Gleitsteine hindurch bis weit aus dem Bild.
- Zwischen den Strahlen schießt er blaue Laserkugeln (wie Lord Slimer seine roten - die Pupille
  leuchtet kurz vorher auf; ab einem Drittel Schaden drei auf einmal). Im Dash zerplatzen sie.
- Gleitsteinregen (zweimal pro Angriff, config.DEMON_RAIN_AT): Sein Auge leuchtet auf, unten
  blinken blaue Rahmen - dort fallen gleich Gleitsteine vom Himmel. Sie sind echte Gleitsteine: Sie zerbrechen rissige Blöcke, schieben und
  zerquetschen Gegner, und wer sie berührt, verliert ein Leben. Nach dem Aufprall fliegen sie
  wieder zum Himmel und verschwinden oben, ohne dass man es sieht.
- Rammen prallt am Schutzfeld ab, Berühren kostet ein Leben (es britzelt).
- Dann legt er das Schutzfeld ab und kommt neben dem Stein herunter: JETZT rammen!
- Nach config.DEMON_HITS Treffern ist er besiegt: Er wackelt, Steinstaub und blaue Funken
  sprühen - dann zerfällt die Wand mit einem Knall in ihre Gleitsteine.
Seine Zahlen stehen in config.py unter DEMON_...
"""
import math
import random
import pygame
from entities.boss import Boss, BossShot, make_ball_frames, make_bubble_frames, make_glow, SMOKE_COLORS
from entities.sliding_block import SlidingBlock
from systems.physics_system import speed_factor
from sprite_manager import SpriteManager
import config
import sound_effects

ROCK = (84, 109, 142)  # Farben aus wall_demon.png / slidingblock.png
DARK_ROCK = (53, 69, 91)
BLUE = (77, 109, 243)  # Pupille und Laser
LIGHT_BLUE = (112, 154, 209)
ICE = (205, 225, 255)  # fast weiß: Kern des Laserstrahls, Blitze
WHITE = (255, 255, 255)
PUPIL_COLORS = {(0, 0, 0), BLUE, LIGHT_BLUE}
BLUE_BUBBLE = {"hot": ICE, "mid": (140, 180, 255), "rim": BLUE, "ring": (40, 80, 255),
               "fill": (60, 90, 255), "halo": (60, 110, 255), "branch": (140, 180, 255)}
BLUE_SPARKS = [ICE, (150, 185, 255), BLUE, LIGHT_BLUE]
BLUE_BALL = {"rim": (15, 25, 110), "core": ICE, "light": (150, 185, 255), "mid": BLUE, "dark": (35, 55, 175)}


class BlueShot(BossShot):
    """Blaue Laserkugel des Wall Demon (dreht sich wie die Kugeln von Lord Slimer).
    Sie zerplatzt an Blöcken und an Gleitsteinen."""

    _frames = None  # (eigene Bilder - nicht die roten)
    _glow = None

    @classmethod
    def frames(cls):
        if cls._frames is None:
            cls._frames = make_ball_frames(colors=BLUE_BALL)
            cls._glow = make_glow(9, 2, BLUE, 130)
        return cls._frames

    def update(self, delta):
        super().update(delta)
        if self.is_dead:
            return
        x, y = self.position
        for slider in self.level.get_sliders():
            if slider.is_solid():
                left, top, right, bottom = slider.bounds_float()
                if left <= x <= right and top <= y <= bottom:
                    self.pop()
                    return


class FallingBlock(SlidingBlock):
    """Ein Gleitstein aus dem Gleitsteinregen: wartet unsichtbar über dem Level (unten blinkt,
    wo er landet), fällt dann immer schneller herunter, prallt auf - und fliegt zum Himmel davon.
    Beim Fallen ist er ein ganz normaler Gleitstein (schiebt, zerquetscht, zerbricht).
    (Die Mumien-Sphere lässt Alpha-Gleitsteine regnen: entities/mummified_sphere.py)"""

    SKY_OPEN = True  # er kommt von oben herein
    SOLID_KINDS = ("lotus",)  # durch seinen Boss fällt er hindurch
    START_SPEED = 120.0
    RISE_ACCELERATION = 2200.0
    RAIN = "DEMON_RAIN_"  # seine Zahlen in config.py: DEMON_RAIN_SPEED, ...
    WARN_COLORS = (BLUE, ICE, LIGHT_BLUE)  # blinkender Rahmen (außen, innen) und Pfeile

    def __init__(self, col, level, delay):
        super().__init__(col, 0, "down", level)
        self.position.y = -self.height - 4  # über dem Level (man sieht ihn noch nicht)
        self.update_bounds()
        self.state = "warn"  # warn -> fall -> bump -> rise -> gone
        self.timer = delay
        self.landing = self._find_landing()

    def is_solid(self):
        return self.state in ("fall", "bump", "rise")

    def is_gone(self):
        return self.state == "gone"

    def _find_landing(self):
        """y, auf dem er landen wird (oberster Block in seiner Spalte) - None über einem Abgrund"""
        size = config.BLOCK_SIZE
        col = int(self.position.x // size)
        for row in range(self.level.height_blocks):
            if self.level.is_solid_at(col, row):
                return row * size - self.height
        return None

    def update(self, delta):
        self.shake_time = max(0.0, self.shake_time - delta)
        for enemy in self.squeezed:
            enemy.squeeze_rect = None
        self.squeezed = []
        if self.state == "warn":
            self.timer -= delta
            self.landing = self._find_landing()
            if self.timer <= 0:
                self.state, self.speed = "fall", self.START_SPEED
        elif self.state == "fall":
            self._check_water()
            slow = speed_factor(self.level, self.in_water)
            self.speed = min(self._rain("SPEED"), self.speed + self._rain("GRAVITY") * delta)
            if self._move(self.dir, self.speed * slow * delta):
                self._bump()
            elif self.squeezed:
                self.speed = min(self.speed, self.CRUSH_SPEED)  # Plattdrücken bremst
        elif self.state == "bump":
            self.timer -= delta
            if self.timer <= 0:
                self._after_bump()
        elif self.state == "rise":
            # Zum Himmel: denselben Weg zurück, den er heruntergefallen ist (dort ist frei)
            self.speed = min(self._rain("RISE_SPEED"), self.speed + self.RISE_ACCELERATION * delta)
            self.position.y -= self.speed * delta
            if self.position.y + self.height < -4:
                self.state = "gone"  # oben aus dem Bild - weg
        self.update_bounds()

    def _rain(self, name):
        """Eine seiner Zahlen aus config.py (Wall Demon: DEMON_RAIN_..., Mumien-Sphere: SPHERE_RAIN_...)"""
        return getattr(config, self.RAIN + name)

    def _after_bump(self):
        """Nach dem Aufprall: zum Himmel davonfliegen"""
        self._shake_off()
        self.state, self.speed = "rise", 0.0

    def _shake_off(self):
        """Bevor er zum Himmel fliegt: Wer auf ihm steht, rutscht zur Seite herunter (wenn dort Platz ist)"""
        left, _, right, _ = self.bounds_float()
        for enemy in self._riders():
            sides = (right, left - enemy.width)
            if enemy.position.x + enemy.width / 2 < (left + right) / 2:
                sides = sides[::-1]
            for x in sides:
                y = enemy.position.y
                if not (self._obstacles(x, y, enemy.width, enemy.height, break_cracked=False)
                        or self._new_bodies(enemy, x, y)):
                    self._place(enemy, x, y)
                    break

    def render(self, surface, camera_offset):
        if self.state == "gone":
            return
        if self.state == "warn":
            self._render_warning(surface, camera_offset)
            return
        x = self.position.x - camera_offset[0]
        y = self.position.y - camera_offset[1]
        if self.shake_time > 0:
            x += random.randint(-self.SHAKE, self.SHAKE)
            y += random.randint(-self.SHAKE, self.SHAKE)
        images = self._get_images()
        if not images:
            pygame.draw.rect(surface, self.DUST_COLORS[0], (int(x), int(y), int(self.width), int(self.height)))
            return
        surface.blit(images[self._image_name()], (int(x), int(y)))

    def _image_name(self):
        """Wohin das Auge schaut: beim Fallen nach unten, beim Davonfliegen nach oben"""
        return "up" if self.state == "rise" else "down"

    def _render_warning(self, surface, camera_offset):
        """Blinkender Rahmen dort, wo er gleich landet (und Pfeile darüber) - beim Wall Demon blau"""
        if self.landing is None:
            return
        blink = (pygame.time.get_ticks() // 90) % 2 == 0 or self.timer < 0.25
        if not blink:
            return
        x = int(self.position.x - camera_offset[0])
        y = int(self.landing - camera_offset[1])
        w, h = int(self.width), int(self.height)
        outer, inner, arrows = self.WARN_COLORS
        pygame.draw.rect(surface, outer, (x, y, w, h), 3)
        pygame.draw.rect(surface, inner, (x + 3, y + 3, w - 6, h - 6), 1)
        cx = x + w // 2
        for k in range(2):  # zwei Pfeile nach unten
            top = y - 22 - k * 12
            pygame.draw.polygon(surface, arrows, [(cx - 7, top), (cx + 7, top), (cx, top + 7)])


class WallDemon(Boss):
    """Der Wall Demon (siehe oben). position = linke obere Ecke der Wand."""

    CONFIG = "DEMON_"
    ID = "demon"
    NAME = "WALL DEMON"
    BAR_COLORS = (BLUE, LIGHT_BLUE)
    MAP_COLORS = (ROCK, BLUE)
    DROPS_SLIMES = False
    SHOT_CLASS = BlueShot
    ALERT_SOUND = "boss_alert"  # der Kampf beginnt
    SPARK_COLORS = BLUE_SPARKS
    HIT_COLORS = [WHITE, ICE, LIGHT_BLUE]
    EXPLOSION_COLORS = [ROCK, DARK_ROCK, LIGHT_BLUE, BLUE, (150, 160, 175)]
    BOOM_RING = LIGHT_BLUE
    BLAST_RINGS = (ICE, BLUE)
    INSET_X = 1  # Grafik-Pixel: der Körper ist fast das ganze Bild
    INSET_TOP = 1
    INSET_BOTTOM = 1
    BUBBLE_MARGIN = 6  # px: so weit steht das Schutzfeld über die Ecken der Wand hinaus
    STEER = 2.2  # er schwebt schwer und gemächlich
    DESCEND_TIMEOUT = 3.5  # s: so lange darf das Herunterkommen höchstens dauern (er ist langsam)
    LOOK = 2  # Grafik-Pixel: so weit wandert die Pupille im Auge
    RAIN_GLOW = 0.8  # s leuchtet das Auge beim Gleitsteinregen
    LASER_WIDTH = 10  # px: so breit ist der brennende Strahl (Treffer zählt in der Mitte)
    AFTER_LASER = 0.4  # s nach einem Laserstrahl kommt frühestens die nächste Kugel
    BREAK_TIME = 1.8
    DEATH_TIME = 3.8

    _art = {}  # einmal gezeichnet, von allen geteilt

    def __init__(self, col, row, level):
        super().__init__(col, row, level)
        sound_effects.preload(["laser_charge", "laser_fire"])  # (im Browser kommt der erste Ton sonst zu spät)
        art = self._load_art()
        self.eyes = art["eyes"]
        self.eye_center = art["eye_center"]  # Grafik-Pixel: Mitte des Auges
        self.look = (0, 0)  # wohin die Pupille gerade schaut (Grafik-Pixel)
        self.laser = None  # {"phase": "charge"/"fire", "time", "aim": Richtung, "end": Endpunkt}
        self.laser_timer = 1.0
        self.rain = []  # seine Gleitsteine vom Himmel
        self.rains_this_attack = 0  # so oft hat es in diesem Angriff schon geregnet
        self.rain_wait = 0.0  # solange der Regen angekündigt wird, schießt er keinen Laser
        self.rain_glow = 0.0
        self.bob_time = 0.0  # fürs Auf und Ab (steht still, solange er schießt)

    @classmethod
    def _load_art(cls):
        if cls._art:
            return cls._art
        scale = cls._cfg("SPRITE_SCALE")
        image = SpriteManager().get_sprite("wall_demon")
        if image is None:  # ohne Bild: graublaue Wand mit einem Auge
            image = pygame.Surface((56, 56), pygame.SRCALPHA)
            image.fill(ROCK)
            pygame.draw.rect(image, WHITE, (23, 23, 10, 10))
            pygame.draw.circle(image, BLUE, (28, 28), 5)
            pygame.draw.circle(image, (0, 0, 0), (28, 28), 4)
        w, h = image.get_size()
        size = (int(round(w * scale)), int(round(h * scale)))
        pupil = [(x, y) for x in range(w) for y in range(h) if tuple(image.get_at((x, y)))[:3] in PUPIL_COLORS]
        white = [(x, y) for x in range(w) for y in range(h) if _is_white_tone(image.get_at((x, y)))]
        art = cls._art
        eyes = {}
        if pupil:
            px0, py0 = min(x for x, _ in pupil), min(y for _, y in pupil)
            px1, py1 = max(x for x, _ in pupil), max(y for _, y in pupil)
            socket_pixels = pupil + white
            sx0, sy0 = min(x for x, _ in socket_pixels), min(y for _, y in socket_pixels)
            sx1, sy1 = max(x for x, _ in socket_pixels), max(y for _, y in socket_pixels)
            socket = pygame.Rect(sx0, sy0, sx1 - sx0 + 1, sy1 - sy0 + 1)
            pupil_image = pygame.Surface((px1 - px0 + 1, py1 - py0 + 1), pygame.SRCALPHA)
            empty = image.copy()
            for x, y in pupil:
                pupil_image.set_at((x - px0, y - py0), image.get_at((x, y)))
                empty.set_at((x, y), WHITE)  # das Auge ohne Pupille
            for dx in range(-cls.LOOK, cls.LOOK + 1):
                for dy in range(-cls.LOOK, cls.LOOK + 1):
                    eye = empty.copy()
                    eye.set_clip(socket)  # (die Pupille liegt über allen Weißtönen - nur aus dem Auge heraus nie)
                    eye.blit(pupil_image, (px0 + dx, py0 + dy))
                    eye.set_clip(None)
                    eyes[(dx, dy)] = pygame.transform.scale(eye, size)
            art["eye_center"] = ((px0 + px1 + 1) / 2, (py0 + py1 + 1) / 2)
        else:
            plain = pygame.transform.scale(image, size)
            eyes = {(dx, dy): plain for dx in range(-cls.LOOK, cls.LOOK + 1) for dy in range(-cls.LOOK, cls.LOOK + 1)}
            art["eye_center"] = (w / 2, h / 2)
        art["eyes"] = eyes
        art["frames"] = {False: [eyes[(0, 0)]], True: [eyes[(0, 0)]]}  # (der Editor zeigt dieses Bild)
        white_image = pygame.Surface(size, pygame.SRCALPHA)
        white_image.fill(WHITE)
        art["white"] = {False: [white_image], True: [white_image]}
        diameter = int(math.hypot(*size) + 2 * cls.BUBBLE_MARGIN)
        art["bubble"] = make_bubble_frames(diameter, 2, palette=BLUE_BUBBLE)
        art["charge"] = [make_glow(radius, 2, BLUE, 235) for radius in range(1, 9)]
        return art

    # ------------------------------------------------------------ Abfragen

    def _bob(self):
        return math.sin(self.bob_time * 2.4) * 3 if self.state != "defeated" else 0.0

    def pupil(self):
        """Mitte der Pupille (Welt-Koordinaten): hier kommen die Laserstrahlen heraus"""
        scale = self._cfg("SPRITE_SCALE")
        ex, ey = self.eye_center
        return pygame.Vector2(self.position.x + (ex + self.look[0]) * scale,
                              self.position.y + (ey + self.look[1]) * scale + self._bob())

    def chest(self):
        return self.pupil()

    # ------------------------------------------------------------ Ablauf

    def update(self, delta):
        self.time += delta
        if not self._laser_locked():
            self.bob_time += delta
        self.state_time += delta
        self.flash = max(0.0, self.flash - delta)
        self.grace = max(0.0, self.grace - delta)
        self.shake = max(0.0, self.shake - 14 * delta)
        self.screen_flash = max(0.0, self.screen_flash - delta)
        self.rain_wait = max(0.0, self.rain_wait - delta)
        self.rain_glow = max(0.0, self.rain_glow - delta)
        if self.shield_anim is not None:
            kind, t = self.shield_anim
            self.shield_anim = (kind, t + delta) if t + delta < self.SHIELD_ANIM else None

        player = self.level.get_player()
        target = pygame.Vector2(player.position.x + player.width / 2, player.position.y + player.height / 2)
        center = self.center()
        if self.state != "defeated":
            self.facing_right = target.x > center.x

        speed = self._cfg("SPEED")
        if self.state == "idle":
            self._fly_to(self.home.x, self.home.y + math.sin(self.time * 1.2) * 6, delta, speed / 2)
            reach = self._cfg("ACTIVATE_RANGE")
            if abs(target.x - center.x) < reach and abs(target.y - center.y) < reach:
                self.active = True
                self._start_attack()
        elif self.state in ("attack", "rise"):
            if self._laser_locked():
                # zielt nicht mehr nach und schießt: hält dafür still (der Strahl geht genau dorthin,
                # wo der Zielstrahl war)
                self.velocity *= max(0.0, 1.0 - 12.0 * delta)
                self.position += self.velocity * delta
            else:
                weave = math.sin(self.time * 0.6) * 150  # hoch über dem Stein hin und her
                self._fly_to(target.x + weave, target.y - self._cfg("HOVER_ABOVE"), delta, speed)
            if self.state == "rise":
                if self.state_time >= self.RISE_TIME:
                    self._start_attack()
            else:
                times = self._cfg("RAIN_AT")
                if (self.rains_this_attack < len(times) and self.state_time >= times[self.rains_this_attack]
                        and self.laser is None):  # (erst nach einem Laserstrahl)
                    self.rains_this_attack += 1
                    self._start_rain(player)
                if self.laser is None:
                    self._shoot_when_ready(delta, player)  # blaue Laserkugeln
                if self.state_time >= self._cfg("SHIELD_TIME") and self.laser is None:
                    self._drop_shield(player)
        elif self.state == "descend":
            self._fly_to(*self.low_target, delta, speed * 1.4)
            if center.distance_to(self.low_target) < 8 or self.state_time > self.DESCEND_TIMEOUT:
                self._set_state("open")
        elif self.state == "open":
            x, y = self.low_target
            self._fly_to(x, y + math.sin(self.time * 3) * 2, delta, speed)
            if self.state_time >= self._cfg("OPEN_TIME"):
                self._raise_shield()
        if self.state in ("descend", "open"):
            # (mit Schwung nicht unten in den Boden hinein - er schwebt knapp darüber)
            lowest = self.low_target[1] + 2 - self.height / 2
            if self.position.y > lowest:
                self.position.y = lowest
                self.velocity.y = min(self.velocity.y, 0.0)
        elif self.state == "defeated":
            self._update_death(delta)

        self._update_laser(delta, player, target)
        self._look_at(target)
        if self.shielded and self.shield_anim is None and self.state != "defeated":
            self._crackle_shield(delta)
        self._forget_rain()
        for shot in self.shots:
            shot.update(delta)
            if shot.popped:
                self._puff(shot.position, 8, [BLUE, LIGHT_BLUE, ICE], speed=90)
                shot.popped = False
        self.shots = [shot for shot in self.shots if not shot.is_dead]
        for ring in self.rings:
            ring[2] += delta
        self.rings = [ring for ring in self.rings if ring[2] < ring[3]]

    def _start_attack(self):
        super()._start_attack()
        self.rains_this_attack = 0
        self.laser_timer = 1.0

    def _look_at(self, target):
        """Die Pupille schaut immer zum Stein (beim Laser: dorthin, wohin er zielt)"""
        if self.state == "defeated":
            return
        scale = self._cfg("SPRITE_SCALE")
        ex, ey = self.eye_center
        eye = pygame.Vector2(self.position.x + ex * scale, self.position.y + ey * scale + self._bob())
        to = self.laser["aim"] * 100 if self.laser is not None else target - eye
        if to.length() < 1:
            self.look = (0, 0)
            return
        to = to.normalize() * self.LOOK
        self.look = (max(-self.LOOK, min(self.LOOK, round(to.x))), max(-self.LOOK, min(self.LOOK, round(to.y))))

    # ------------------------------------------------------------ Laser

    def _update_laser(self, delta, player, target):
        """Zielen (dünner Strahl folgt dem Stein, kurz vor dem Schuss hält er still) - dann brennt
        der Strahl. Nur im Angriff mit Schutzfeld."""
        if self.state != "attack":
            self.laser = None
            return
        if self.laser is None:
            self.laser_timer -= delta
            if self.laser_timer <= 0 and self.rain_wait <= 0:
                self.laser = {"phase": "charge", "time": 0.0, "aim": self._direction_to(target), "end": None}
            return
        laser = self.laser
        laser["time"] += delta
        origin = laser.get("origin") or self.pupil()
        if laser["phase"] == "charge":
            if laser["time"] < self._cfg("LASER_CHARGE") - self._cfg("LASER_LOCK"):
                laser["aim"] = self._direction_to(target)
            elif "origin" not in laser:
                laser["origin"] = origin  # ab jetzt steht der Strahl fest
                sound_effects.play("laser_charge", volume=0.4, limit=1)  # lädt auf (wie bei THE CORRUPTOR)
            if laser["time"] >= self._cfg("LASER_CHARGE"):
                laser["phase"], laser["time"] = "fire", 0.0
                self.shake = max(self.shake, 2)
                self._sparks(origin, 10, speed=160)
                sound_effects.play("laser_fire", volume=0.35, limit=2)
        elif laser["time"] >= self._cfg("LASER_TIME"):
            self.laser = None
            lost = self.max_health - self.health
            self.laser_timer = max(0.9, self._cfg("LASER_INTERVAL") - 0.08 * lost)
            self.shot_timer = max(self.shot_timer, self.AFTER_LASER)
            return
        laser["end"] = self._beam_end(origin, laser["aim"])
        if laser["phase"] == "fire":
            hit_box = player.get_bounds().inflate(self.LASER_WIDTH // 2, self.LASER_WIDTH // 2)
            if not player.is_ramming() and _segment_hits_rect(origin, laser["end"], hit_box):
                player.take_damage()

    def _laser_locked(self):
        """Zielt er nicht mehr nach (gleich kommt der Schuss) oder brennt der Strahl?"""
        laser = self.laser
        return laser is not None and (laser["phase"] == "fire" or
                                      laser["time"] >= self._cfg("LASER_CHARGE") - self._cfg("LASER_LOCK"))

    def _direction_to(self, target):
        to = pygame.Vector2(target) - self.pupil()
        return to.normalize() if to.length() > 1 else pygame.Vector2(0, 1)

    def _beam_end(self, origin, aim):
        """Der Strahl ist unendlich lang: Er geht durch Blöcke und Gleitsteine hindurch und hört erst
        weit außerhalb des Levels auf (einen Bildschirm weiter als der Levelrand - so sieht man nie ein Ende)"""
        level = self.level
        left, right = -config.WINDOW_WIDTH, level.pixel_width + config.WINDOW_WIDTH
        top, bottom = -config.WINDOW_HEIGHT, level.pixel_height + config.WINDOW_HEIGHT
        distance = float("inf")
        for start, step, low, high in ((origin[0], aim.x, left, right), (origin[1], aim.y, top, bottom)):
            if step > 1e-9:
                distance = min(distance, (high - start) / step)
            elif step < -1e-9:
                distance = min(distance, (low - start) / step)
        return pygame.Vector2(origin) + aim * max(0.0, distance)

    # ------------------------------------------------------------ Gleitsteinregen

    def _start_rain(self, player):
        """Gleitsteine vom Himmel: in Spalten rund um den Stein (eine genau über ihm)"""
        size = config.BLOCK_SIZE
        level = self.level
        count = self._cfg("RAIN_BLOCKS") + (2 if self.health <= self.max_health // 2 else 0)
        here = int((player.position.x + player.width / 2) // size)
        spread = self._cfg("RAIN_SPREAD")
        others = [here + d for d in range(-spread, spread + 1) if d]
        random.shuffle(others)
        columns = []
        for col in [here] + others:
            if len(columns) >= count:
                break
            if not 0 <= col < level.width_blocks or level.is_solid_at(col, 0):
                continue
            if not level.column_has_floor(col, 0):
                continue  # über einem Abgrund nicht (da würde er ja nie aufprallen)
            columns.append(col)
        warn, gap = self._cfg("RAIN_WARN"), self._cfg("RAIN_GAP")
        for k, col in enumerate(columns):
            block = FallingBlock(col, level, warn + k * gap)
            block.set_particle_system(self.particle_system)
            level.sliders.append(block)
            self.rain.append(block)
        self.rain_wait = warn + len(columns) * gap
        self.rain_glow = self.RAIN_GLOW
        self.laser = None
        self._sparks(self.pupil(), 16, speed=200)
        center = self.center()
        self.rings.append([center.x, center.y, 0.0, 0.4, 150.0, LIGHT_BLUE])

    def _forget_rain(self):
        """Gleitsteine, die oben verschwunden sind, aus dem Level nehmen"""
        if not any(block.is_gone() for block in self.rain):
            return
        self.rain = [block for block in self.rain if not block.is_gone()]
        self.level.sliders = [s for s in self.level.sliders if not (isinstance(s, FallingBlock) and s.is_gone())]

    def _low_spot(self, player):
        """Stelle neben dem Stein, an der er knapp über dem Boden schwebt (man kann ihn rammen) -
        auch wenn der Stein gerade hüpft: dann der Boden unter ihm"""
        size = config.BLOCK_SIZE
        level = self.level
        player_x = player.position.x + player.width / 2
        feet = player.position.y + player.height
        first = 1 if self.center().x >= player_x else -1
        for side in (first, -first):
            x = player_x + side * self._cfg("LOW_DISTANCE")
            if not self.width / 2 <= x <= level.pixel_width - self.width / 2:
                continue
            col = int(x // size)
            for row in range(max(0, int(feet // size) - 2), level.height_blocks):
                if level.is_solid_at(col, row) and not any(level.is_solid_at(col, r) for r in range(row - 3, row)):
                    return x, self._center_above(row * size)
        return super()._low_spot(player)

    # ------------------------------------------------------------ Schutzfeld / Besiegt

    def _discharge(self, count, inward=False):
        """Das Schutzfeld entlädt sich (ablegen) oder baut sich auf: blaue Funken am ganzen Rand"""
        c = self.center()
        self.rings.append([c.x, c.y, 0.0, 0.3, self.radius * (0.6 if inward else 1.3), BLUE])
        if self.particle_system is None:
            return
        for i in range(count):
            angle = i / count * 2 * math.pi
            x, y = c.x + math.cos(angle) * self.radius, c.y + math.sin(angle) * self.radius
            v = random.uniform(80, 180) * (-0.6 if inward else 1.0)
            self.particle_system.spawn_particle(x, y, random.choice(self.SPARK_COLORS),
                                                vx=math.cos(angle) * v, vy=math.sin(angle) * v,
                                                lifetime=random.uniform(0.2, 0.35), size=random.uniform(1.5, 3),
                                                gravity=0.0)

    def _start_death(self):
        super()._start_death()
        self.laser = None

    def _make_debris(self):
        """Die Wand zerfällt in ihre 16 Gleitsteine (die fliegen in alle Richtungen davon)"""
        image = self.eyes[self.look]
        pieces = 4
        w, h = self.width // pieces, self.height // pieces
        middle = pygame.Vector2(self.width / 2, self.height / 2)
        debris = []
        for i in range(pieces):
            for j in range(pieces):
                rect = pygame.Rect(i * w, j * h, w if i < pieces - 1 else self.width - i * w,
                                   h if j < pieces - 1 else self.height - j * h)
                offset = pygame.Vector2(rect.center) - middle
                direction = offset.normalize() if offset.length() > 1 else pygame.Vector2(0, -1)
                velocity = direction * random.uniform(160, 330) + pygame.Vector2(0, -280)
                debris.append({"image": image.subsurface(rect).copy(), "position": self.position + pygame.Vector2(rect.center),
                               "velocity": velocity, "angle": 0.0, "spin": random.uniform(-420, 420),
                               "smoke": random.uniform(0, 0.05)})
        return debris

    def _smoke(self, position, count):
        """Steinstaub statt Rauch"""
        if self.particle_system is None:
            return
        for _ in range(count):
            self.particle_system.spawn_particle(position.x + random.uniform(-6, 6), position.y + random.uniform(-6, 6),
                                                random.choice(SMOKE_COLORS + [DARK_ROCK]), vx=random.uniform(-25, 25),
                                                vy=random.uniform(-50, -15), lifetime=random.uniform(0.5, 0.9),
                                                size=random.uniform(3, 5.5), gravity=-20.0)

    # ------------------------------------------------------------ Zeichnen

    def render(self, surface, camera_offset):
        if self.finished or self.blown_up:
            return
        x = self.position.x - camera_offset[0]
        y = self.position.y - camera_offset[1] + self._bob()
        image = self.eyes[self.look]
        if self.state == "defeated":
            progress = self.state_time / self.BREAK_TIME
            blink = math.sin(self.state_time * (12 + 40 * progress)) > 0.35  # immer schneller weiß
            if blink:
                image = self.white[False][0]
            tilt = math.sin(self.state_time * 17) * (3 + 9 * progress)  # wackelt hin und her
            image = pygame.transform.rotate(image, tilt)
            cx, cy = x + self.width / 2, y + self.height / 2
            surface.blit(image, (int(cx - image.get_width() / 2), int(cy - image.get_height() / 2)))
            self._render_arcs(surface, self.get_hitbox().move(-camera_offset[0], -camera_offset[1]))
            return
        surface.blit(image, (int(x), int(y)))
        if self.flash > 0:
            white = self.white[False][0]
            white.set_alpha(190)
            surface.blit(white, (int(x), int(y)))
            white.set_alpha(None)
        else:
            self._render_pupil_glow(surface, camera_offset)
        self._render_bubble(surface, x + self.width / 2, y + self.height / 2)

    def _render_pupil_glow(self, surface, camera_offset):
        """Die Pupille leuchtet blau: beim Zielen immer stärker, kurz vor einer Laserkugel auf,
        beim Gleitsteinregen ganz hell"""
        glows = self.charge_glows
        size = -1
        if self.laser is not None:
            if self.laser["phase"] == "fire":
                size = len(glows) - 1
            else:
                size = int(self.laser["time"] / self._cfg("LASER_CHARGE") * (len(glows) - 2))
        elif self.state == "attack" and self.shot_timer < self.CHARGE_TIME:
            size = int((1 - self.shot_timer / self.CHARGE_TIME) * (len(glows) - 3))
        if self.rain_glow > 0:
            size = len(glows) - 1 if int(self.rain_glow * 12) % 2 == 0 else len(glows) - 3
        if size < 0:
            return
        glow = glows[max(0, min(size, len(glows) - 1))]
        point = self.pupil()
        surface.blit(glow, (int(point.x - camera_offset[0] - glow.get_width() / 2),
                            int(point.y - camera_offset[1] - glow.get_height() / 2)))

    @staticmethod
    def _render_arcs(surface, box):
        """Blaue Blitze zucken über die zerbrechende Wand"""
        for _ in range(random.choice((0, 1, 2, 2))):
            a = (random.uniform(box.left, box.right), random.uniform(box.top, box.bottom))
            b = (random.uniform(box.left, box.right), random.uniform(box.top, box.bottom))
            points = [a]
            for k in range(1, 5):
                t = k / 5
                points.append((a[0] + (b[0] - a[0]) * t + random.uniform(-8, 8),
                               a[1] + (b[1] - a[1]) * t + random.uniform(-8, 8)))
            points.append(b)
            pygame.draw.lines(surface, BLUE, False, points, 5)
            pygame.draw.lines(surface, ICE, False, points, 2)

    def render_shots(self, surface, camera_offset):
        """Vor allem anderen: Druckwellen, Laserkugeln, Trümmer - und der Laser"""
        super().render_shots(surface, camera_offset)
        laser = self.laser
        if laser is None or laser["end"] is None:
            return
        start = (laser.get("origin") or self.pupil()) - pygame.Vector2(camera_offset)
        end = laser["end"] - pygame.Vector2(camera_offset)
        start, end = (int(start.x), int(start.y)), (int(end.x), int(end.y))
        if laser["phase"] == "charge":
            locked = laser["time"] >= self._cfg("LASER_CHARGE") - self._cfg("LASER_LOCK")
            if locked and int(laser["time"] * 30) % 2:
                return  # hält still: der Zielstrahl blinkt
            pygame.draw.line(surface, LIGHT_BLUE if not locked else ICE, start, end, 2 if locked else 1)
            return
        flicker = random.randint(-1, 1)
        pygame.draw.line(surface, (40, 70, 200), start, end, self.LASER_WIDTH + 4 + flicker)
        pygame.draw.line(surface, BLUE, start, end, self.LASER_WIDTH - 2)
        pygame.draw.line(surface, ICE, start, end, 3)


def _is_white_tone(color):
    """Weiß oder hellgrau: das Weiße im Auge (mit seinen grauen Ringen)"""
    r, g, b = tuple(color)[:3]
    return r == g == b and r >= 190


def _segment_hits_rect(a, b, rect):
    """Trifft die Strecke a-b das Rechteck? (Liang-Barsky)"""
    x0, y0 = a
    dx, dy = b[0] - x0, b[1] - y0
    t0, t1 = 0.0, 1.0
    for p, q in ((-dx, x0 - rect.left), (dx, rect.right - x0), (-dy, y0 - rect.top), (dy, rect.bottom - y0)):
        if p == 0:
            if q < 0:
                return False
            continue
        t = q / p
        if p < 0:
            t0 = max(t0, t)
        else:
            t1 = min(t1, t)
        if t0 > t1:
            return False
    return True
