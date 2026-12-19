"""
MUMMIFIED SPHERE, der Boss von Welt 4 (assets/mumified_sphere.png): eine bandagierte Kugel mit drei
schwarzen Augenlöchern, in denen orange Pupillen glühen. Martin setzt sie im Level-Editor
(Werkzeug X) wie die anderen Bosse; in einem Wüsten-Level ist sie der Boss (world/biome.py:
"boss"). Sie ersetzt das Ziel: Ist sie besiegt, ist das Level geschafft.

So kämpft sie (im selben Takt wie der Wall Demon, siehe entities/wall_demon.py):
- Ihre drei Pupillen schauen immer zum Stein und leuchten orange. Man sieht sie (und ihr Leuchten)
  nur im ganz schwarzen Teil der Augenlöcher - auf dem dunklen Rand und den Bandagen nie.
- Kommt der Stein nah heran (config.SPHERE_ACTIVATE_RANGE), beginnt der Kampf.
- Angriff: Sie schwebt hoch über dem Stein hin und her, in einem orangen Schutzfeld.
- Blitzringe: Eine Pupille nach der anderen leuchtet hell auf und schießt einen orangen Blitzring
  auf den Stein (er wird beim Fliegen größer). Ein Ring kostet ein Leben, im Dash zerplatzt er.
  An Blöcken und Gleitsteinen zerplatzt er auch.
- Wüstenschleime beschwören (config.SPHERE_SUMMON_AT): Ihre Augen blitzen auf, links und rechts
  vom Stein glüht ein Zauberkreis im Sand - dann springt dort ein Wüstenschleim heraus.
- Alpha-Gleitsteinregen (config.SPHERE_RAIN_AT): Unten blinken lila Rahmen, dann fallen
  Alpha-Gleitsteine vom Himmel. Nach dem Aufprall schauen sie nach links und rechts: Sehen sie den
  Stein in ihrer Zeile (nichts dazwischen), zittern sie kurz und schießen zu ihm hin - dann gleiten
  sie zurück und fliegen zum Himmel davon.
- Rammen prallt am Schutzfeld ab, Berühren kostet ein Leben (es britzelt).
- Dann legt sie das Schutzfeld ab und kommt neben dem Stein herunter: JETZT rammen!
- Nach config.SPHERE_HITS Treffern ist sie besiegt: Sie wackelt, die Augen flackern, Sand und
  orange Funken sprühen - dann platzt sie mit einem Knall in Stücke. Ihre Schleime zerplatzen mit.
Ihre Zahlen stehen in config.py unter SPHERE_...
"""
import math
import random
import pygame
from entities.boss import Boss, BossShot, make_bubble_frames, make_glow, _plot_line
from entities.enemy import DesertSlime
from entities.sliding_block import AlphaSlidingBlock, ALPHA_DUST_COLORS
from entities.wall_demon import FallingBlock
from sprite_manager import SpriteManager
from systems import enemy_bodies
from systems.physics_system import speed_factor
import config

BLACK = (0, 0, 0)  # die Augenlöcher: nur hier sieht man die Pupillen
ORANGE = (255, 126, 0)  # die Pupillen in Martins Bild (und die Blitzringe)
LIGHT_ORANGE = (255, 196, 96)
DEEP_ORANGE = (214, 70, 0)
HOT = (255, 246, 214)  # fast weiß: Kern der Blitze
BRIGHT_PUPIL = (255, 214, 120)  # so glühen die Pupillen kurz vor dem Schuss
WHITE = (255, 255, 255)
BANDAGE = (255, 249, 189)  # Farben aus mumified_sphere.png
DARK_BANDAGE = (224, 200, 149)
SOCKET_RIM = (64, 63, 47)
SAND_COLORS = [(238, 214, 140), (224, 200, 149), (200, 170, 110)]
SPARKS = [HOT, LIGHT_ORANGE, ORANGE, (255, 160, 40)]
SLIME_COLORS = list(config.DESERT_SLIME_PARTICLE_COLORS)
ALPHA_LIGHT = (200, 160, 235)
ORANGE_BUBBLE = {"hot": HOT, "mid": LIGHT_ORANGE, "rim": ORANGE, "ring": (235, 95, 0),
                 "fill": (255, 110, 0), "halo": (255, 140, 30), "branch": LIGHT_ORANGE}


# ---------------------------------------------------------------- Blitzringe

def make_ring_image(radius, seed, scale=2):
    """Oranger Blitzring (Pixel-Art): ein zackiger Kreis aus fast weißem Blitz mit orangem Schein,
    ein paar kleine Äste nach außen. radius in Grafik-Pixeln (auf dem Bildschirm scale-mal so groß)"""
    rng = random.Random(seed * 101 + radius)
    pad = 4
    size = 2 * (radius + pad) + 1
    c = radius + pad
    image = pygame.Surface((size, size), pygame.SRCALPHA)
    for x in range(size):
        for y in range(size):
            off = abs(math.hypot(x - c, y - c) - radius)
            if off < 2.8:
                image.set_at((x, y), (*ORANGE, int(120 * (1 - off / 2.8))))  # weicher Schein
    count = max(10, int(radius * 3.2))
    radii = [radius + rng.uniform(-1.1, 1.1) for _ in range(count)]
    points = [(c + math.cos(k / count * 2 * math.pi) * r, c + math.sin(k / count * 2 * math.pi) * r)
              for k, r in enumerate(radii)]
    core = set()
    for k in range(count):
        _plot_line(core, points[k], points[(k + 1) % count])
    branch = set()
    for _ in range(3):  # kleine Äste nach außen
        angle = rng.uniform(0, 2 * math.pi)
        start = (c + math.cos(angle) * radius, c + math.sin(angle) * radius)
        bend = angle + rng.uniform(-0.6, 0.6)
        _plot_line(branch, start, (start[0] + math.cos(bend) * 3, start[1] + math.sin(bend) * 3))
    halo = set()
    for x, y in core:
        halo.update(((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)))
    inside = lambda p: 0 <= p[0] < size and 0 <= p[1] < size
    for p in halo - core:
        if inside(p):
            image.set_at(p, (*ORANGE, 235))
    for p in branch - core:
        if inside(p):
            image.set_at(p, (*LIGHT_ORANGE, 255))
    for p in core:
        if inside(p):
            image.set_at(p, (*HOT, 255))
    return pygame.transform.scale(image, (size * scale, size * scale))


class LightningRing(BossShot):
    """Oranger Blitzring aus einer Pupille der Mumien-Sphere: fliegt auf den Stein zu und wird dabei
    größer, an seinem Rand zucken Blitze. Er zerplatzt an Blöcken und an Gleitsteinen."""

    SIZES = range(3, 10)  # Grafik-Pixel: so groß ist der Ring (auf dem Bildschirm doppelt)
    START_RADIUS = 6.0  # px am Anfang ...
    END_RADIUS = 18.0  # ... und so groß wird er
    GROW_TIME = 0.7  # s: so lange wächst er
    FLICKER_FPS = 20  # so oft zucken die Blitze anders

    _rings = None  # {Größe: [Bilder]} - einmal gezeichnet, von allen geteilt

    @classmethod
    def ring_frames(cls):
        if cls._rings is None:
            cls._rings = {size: [make_ring_image(size, seed) for seed in range(3)] for size in cls.SIZES}
        return cls._rings

    def radius(self):
        t = min(1.0, self.age / self.GROW_TIME)
        return self.START_RADIUS + (self.END_RADIUS - self.START_RADIUS) * (1 - (1 - t) ** 2)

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

    def get_hitbox(self):
        r = self.radius() * 0.8
        return pygame.Rect(self.position.x - r, self.position.y - r, 2 * r, 2 * r)

    def render(self, surface, camera_offset):
        rings = self.ring_frames()
        size = min(rings, key=lambda s: abs(2 * s - self.radius()))
        frames = rings[size]
        image = frames[int((self.age + self.spin) * self.FLICKER_FPS) % len(frames)]
        x = int(self.position.x - camera_offset[0])
        y = int(self.position.y - camera_offset[1])
        surface.blit(image, (x - image.get_width() // 2, y - image.get_height() // 2))


# ---------------------------------------------------------------- Alpha-Gleitsteinregen

class AlphaRainBlock(FallingBlock):
    """Ein Alpha-Gleitstein aus dem Regen der Mumien-Sphere: fällt wie die Gleitsteine des Wall Demon
    (schneller, lila Rahmen). Nach dem Aufprall schaut er nach links und rechts: Sieht er den Stein
    in seiner Zeile (nichts dazwischen, durch rissige Blöcke sieht er hindurch), zittert er kurz und
    schießt zu ihm hin (höchstens config.SPHERE_RAIN_DASH weit), gleitet zurück an seinen
    Landeplatz und fliegt erst dann zum Himmel."""

    RAIN = "SPHERE_RAIN_"
    CONFIG = "ALPHA_SLIDER"  # Geschwindigkeit beim Hinschießen wie der Alpha-Gleitstein
    WARN_COLORS = (ALPHA_DUST_COLORS[1], (240, 225, 255), ALPHA_LIGHT)
    DUST_COLORS = ALPHA_DUST_COLORS
    LOOK_SWITCH = 0.2  # s: so oft schaut er beim Lauern zur anderen Seite
    BACK_TIMEOUT = 3.0  # s: kommt er so lange nicht zurück (etwas im Weg), fliegt er trotzdem davon

    def __init__(self, col, level, delay):
        super().__init__(col, level, delay)
        self.landed_x = None  # hier ist er gelandet (dahin gleitet er zurück)
        self.dashed = False  # hat schon nach dem Stein geschaut (und ist vielleicht hingeschossen)

    def _get_images(self):
        return AlphaSlidingBlock._get_images(self)

    def is_solid(self):
        return self.state not in ("warn", "gone")

    def update(self, delta):
        if self.state not in ("lurk", "aim", "dash", "back"):
            super().update(delta)
            return
        self.shake_time = max(0.0, self.shake_time - delta)
        for enemy in self.squeezed:
            enemy.squeeze_rect = None
        self.squeezed = []
        self._check_water()
        slow = speed_factor(self.level, self.in_water)
        self.timer -= delta
        if self.state == "lurk":
            side = self.sees_player_beside()
            if side:
                self.dir = pygame.Vector2(side, 0)
                self.direction = "right" if side > 0 else "left"
                self.state, self.timer = "aim", self._rain("REACTION")
                self.shake_time = self.timer  # zittert: gleich schießt er los!
            elif self.timer <= 0:
                self.dashed = True
                self._after_bump()  # nichts gesehen: davonfliegen
        elif self.state == "aim":
            if self.timer <= 0:
                self.state, self.speed, self.dashed = "dash", 0.0, True
        elif self.state == "dash":
            self.speed = min(self._cfg("SPEED"), self.speed + self._cfg("ACCELERATION") * delta)
            left = self._rain("DASH") - abs(self.position.x - self.landed_x)  # so weit darf er noch
            if self._move(self.dir, min(left, self.speed * slow * delta)) or left <= self.speed * slow * delta:
                self._bump()  # gegen etwas gestoßen - oder weit genug: bremst
            elif self.squeezed:
                self.speed = min(self.speed, self.CRUSH_SPEED)  # Plattdrücken bremst
        elif self.state == "back":
            step = min(abs(self.landed_x - self.position.x), self._cfg("RETURN_SPEED") * slow * delta)
            if step > 0:
                self._move(-self.dir, step)  # (kommt er nicht weiter, versucht er es im nächsten Bild)
            if abs(self.landed_x - self.position.x) < 0.01 or self.timer <= 0:
                if self.timer > 0:
                    self.position.x = self.landed_x
                super()._after_bump()
        self.update_bounds()

    def _after_bump(self):
        if self.landed_x is None:  # gerade gelandet: jetzt nach dem Stein schauen
            self.landed_x = self.position.x
            self.state, self.timer = "lurk", self._rain("LURK")
        elif abs(self.position.x - self.landed_x) > 0.01:  # hingeschossen: erst zurückgleiten
            self.state, self.timer = "back", self.BACK_TIMEOUT
        else:
            super()._after_bump()

    def sees_player_beside(self):
        """Sieht er den Stein links oder rechts in seiner Zeile? 1 (rechts), -1 (links) oder 0"""
        player = self.level.get_player()
        if player is None:
            return 0
        px, py, pw, ph = player.position.x, player.position.y, player.width, player.height
        x, y, w, h = self.position.x, self.position.y, self.width, self.height
        if not (py < y + h and py + ph > y):
            return 0
        if px >= x + w:
            side, gap = 1, px - (x + w)
        elif px + pw <= x:
            side, gap = -1, x - (px + pw)
        else:
            return 0
        if gap > self._rain("SIGHT"):
            return 0
        return side if AlphaSlidingBlock._clear_view(self, player) else 0

    def _image_name(self):
        if self.state == "lurk":
            return "left" if int(self.timer / self.LOOK_SWITCH) % 2 else "right"
        if self.state in ("aim", "dash") or (self.state == "bump" and self.landed_x is not None):
            return self.direction
        if self.state == "back":
            return "rest"
        return super()._image_name()


# ---------------------------------------------------------------- Bild

def _groups(pixels):
    """Zusammenhängende Flächen (auch über Ecken) einer Menge von Pixeln"""
    left = set(pixels)
    groups = []
    while left:
        start = left.pop()
        group, todo = {start}, [start]
        while todo:
            x, y = todo.pop()
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    p = (x + dx, y + dy)
                    if p in left:
                        left.remove(p)
                        group.add(p)
                        todo.append(p)
        groups.append(group)
    return groups


def _fallback_image():
    """Ohne Martins Bild: helle Kugel mit drei schwarzen Löchern und orangen Pupillen"""
    image = pygame.Surface((44, 46), pygame.SRCALPHA)
    pygame.draw.ellipse(image, BANDAGE, (0, 0, 44, 46))
    for cx, cy, r in ((14, 17, 5), (29, 22, 4), (20, 33, 4)):
        pygame.draw.circle(image, BLACK, (cx, cy), r)
        for dx, dy in ((0, -1), (-1, 0), (1, 0), (0, 1)):
            image.set_at((cx + dx, cy + dy), ORANGE)
    return image


class MummifiedSphere(Boss):
    """Die Mumien-Sphere (siehe oben). position = linke obere Ecke des Bilds (ohne Martins roten Rand)."""

    CONFIG = "SPHERE_"
    ID = "sphere"
    NAME = "MUMMIFIED SPHERE"
    BAR_COLORS = (ORANGE, (255, 214, 140))
    MAP_COLORS = (BANDAGE, ORANGE)
    DROPS_SLIMES = True  # beschwört Wüstenschleime (das Level bereitet dafür das Schleim-Gehirn vor)
    SHOT_CLASS = LightningRing
    SHOT_SOUND = "spark_shot"  # Blitzringe
    ALERT_SOUND = "boss_alert"  # der Kampf beginnt
    SPARK_COLORS = SPARKS
    HIT_COLORS = [WHITE, HOT, LIGHT_ORANGE]
    EXPLOSION_COLORS = [BANDAGE, DARK_BANDAGE, ORANGE, LIGHT_ORANGE, SOCKET_RIM]
    BOOM_RING = LIGHT_ORANGE
    BLAST_RINGS = (HOT, ORANGE)
    INSET_X = 3  # Grafik-Pixel: die Kugel ist rund - die Ecken des Bilds gehören nicht dazu
    INSET_TOP = 3
    INSET_BOTTOM = 3
    BUBBLE_MARGIN = 10
    STEER = 2.4
    DESCEND_TIMEOUT = 3.0
    LOOK = 2  # Grafik-Pixel: so weit wandern die Pupillen in ihren Augenlöchern
    GLOW_LEVELS = 6  # so viele Helligkeitsstufen hat das Leuchten der Pupillen
    GLOW_RADIUS = 3.6  # Grafik-Pixel: so weit leuchtet eine Pupille (nur im Schwarzen)
    HOT_LEVEL = 5  # ab dieser Stufe glühen die Pupillen hell
    CAST_GLOW = 0.8  # s blitzen die Augen beim Beschwören und beim Regen
    BREAK_TIME = 1.8
    DEATH_TIME = 3.8

    _art = {}  # einmal gezeichnet, von allen geteilt

    def __init__(self, col, row, level):
        super().__init__(col, row, level)
        art = self._load_art()
        self.base = art["base"]  # ohne Pupillen (die kommen beim Zeichnen dazu)
        self.eyes = art["eyes"]
        self.looks = [(0, 0)] * len(self.eyes)  # wohin jede Pupille gerade schaut (Grafik-Pixel)
        self.volley = []  # [Zeit bis zum Schuss, Auge]: Pupillen, die gleich einen Blitzring schießen
        self.summons = []  # Zauberkreise im Sand: {"x", "y" (Boden), "time"}
        self.rain = []  # ihre Alpha-Gleitsteine vom Himmel
        self.summoned = False  # in diesem Angriff schon Schleime beschworen?
        self.rained = False  # ... und schon Gleitsteine regnen lassen?
        self.cast_glow = 0.0
        self.rain_wait = 0.0  # solange Regen oder Schleime angekündigt werden, schießt sie keine Ringe
        self._slime_size = None

    @classmethod
    def _load_art(cls):
        if cls._art:
            return cls._art
        scale = int(cls._cfg("SPRITE_SCALE"))
        source = SpriteManager().get_sprite("mummified_sphere")
        image = (source if source is not None else _fallback_image()).copy()
        w, h = image.get_size()
        background = tuple(image.get_at((0, 0)))
        if background[3] > 0:  # Martins roter Rand wird durchsichtig
            for x in range(w):
                for y in range(h):
                    if tuple(image.get_at((x, y))) == background:
                        image.set_at((x, y), (0, 0, 0, 0))
        image = image.subsurface(image.get_bounding_rect()).copy()
        w, h = image.get_size()
        black, pupils = set(), set()
        for x in range(w):
            for y in range(h):
                color = tuple(image.get_at((x, y)))
                if color == (*BLACK, 255):
                    black.add((x, y))
                elif color == (*ORANGE, 255):
                    pupils.add((x, y))
        base = image.copy()
        for p in pupils:
            base.set_at(p, BLACK)  # das Bild ohne Pupillen
        eyes = []
        for hole in _groups(black | pupils):
            inside = hole & pupils
            if not inside:
                continue  # ein schwarzer Fleck ohne Pupille ist kein Auge
            center = (round(sum(x for x, _ in inside) / len(inside)), round(sum(y for _, y in inside) / len(inside)))
            eyes.append(cls._make_eye(hole, center, [(x - center[0], y - center[1]) for x, y in inside], scale))
        eyes.sort(key=lambda eye: (eye["center"][1], eye["center"][0]))  # von oben nach unten
        size = (w * scale, h * scale)
        art = cls._art
        art["base"] = pygame.transform.scale(base, size)
        art["eyes"] = eyes
        preview = art["base"].copy()  # (der Editor zeigt dieses Bild: Pupillen in der Mitte, leuchtend)
        for eye in eyes:
            spot = (eye["rect"].x * scale, eye["rect"].y * scale)
            preview.blit(eye["glows"][(0, 0)][2], spot)
            preview.blit(eye["pupils"][(0, 0)][0], spot)
        art["frames"] = {False: [preview], True: [preview]}
        white = art["base"].copy()
        white.fill((255, 255, 255, 0), special_flags=pygame.BLEND_RGBA_MAX)  # weiß, gleiche Form
        art["white"] = {False: [white], True: [white]}
        art["bubble"] = make_bubble_frames(int(max(size) + 2 * cls.BUBBLE_MARGIN), 2, palette=ORANGE_BUBBLE)
        art["charge"] = [make_glow(radius, 2, ORANGE, 230) for radius in range(1, 8)]
        return art

    @classmethod
    def _make_eye(cls, hole, center, shape, scale):
        """Bilder eines Auges für jede Blickrichtung: die Pupille (normal / hell glühend) und ihr
        Leuchten in jeder Stufe - beides nur auf den schwarzen Pixeln des Augenlochs"""
        x0, y0 = min(x for x, _ in hole), min(y for _, y in hole)
        rect = pygame.Rect(x0, y0, max(x for x, _ in hole) - x0 + 1, max(y for _, y in hole) - y0 + 1)
        size = (rect.width * scale, rect.height * scale)
        pupils, glows = {}, {}
        for dx in range(-cls.LOOK, cls.LOOK + 1):
            for dy in range(-cls.LOOK, cls.LOOK + 1):
                cx, cy = center[0] + dx, center[1] + dy
                tints = []
                for tint in (ORANGE, BRIGHT_PUPIL):
                    small = pygame.Surface(rect.size, pygame.SRCALPHA)
                    for sx, sy in shape:
                        p = (cx + sx, cy + sy)
                        if p in hole:  # nur im Schwarzen sichtbar
                            small.set_at((p[0] - x0, p[1] - y0), (*tint, 255))
                    tints.append(pygame.transform.scale(small, size))
                pupils[(dx, dy)] = tints
                levels = []
                for level in range(1, cls.GLOW_LEVELS + 1):
                    small = pygame.Surface(rect.size, pygame.SRCALPHA)
                    for px, py in hole:
                        f = max(0.0, 1 - math.hypot(px - cx, py - cy) / cls.GLOW_RADIUS)
                        if f > 0:
                            color = tuple(int(a + (b - a) * f) for a, b in zip(DEEP_ORANGE, LIGHT_ORANGE))
                            alpha = int(255 * level / cls.GLOW_LEVELS * f ** 1.2)
                            if alpha > 0:
                                small.set_at((px - x0, py - y0), (*color, alpha))
                    levels.append(pygame.transform.scale(small, size))
                glows[(dx, dy)] = levels
        return {"rect": rect, "center": center, "pupils": pupils, "glows": glows}

    # ------------------------------------------------------------ Abfragen

    def _bob(self):
        return math.sin(self.time * 2.0) * 4 if self.state != "defeated" else 0.0

    def pupil(self, index):
        """Mitte einer Pupille (Welt-Koordinaten): hier kommen die Blitzringe heraus"""
        if index is None or not self.eyes:
            return self.center()
        scale = self._cfg("SPRITE_SCALE")
        cx, cy = self.eyes[index]["center"]
        dx, dy = self.looks[index]
        return pygame.Vector2(self.position.x + (cx + dx + 0.5) * scale,
                              self.position.y + (cy + dy + 0.5) * scale + self._bob())

    def chest(self):
        return self.center()

    # ------------------------------------------------------------ Ablauf

    def update(self, delta):
        self.time += delta
        self.state_time += delta
        self.flash = max(0.0, self.flash - delta)
        self.grace = max(0.0, self.grace - delta)
        self.shake = max(0.0, self.shake - 14 * delta)
        self.screen_flash = max(0.0, self.screen_flash - delta)
        self.rain_wait = max(0.0, self.rain_wait - delta)
        self.cast_glow = max(0.0, self.cast_glow - delta)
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
                self.shot_timer = 1.0
        elif self.state in ("attack", "rise"):
            weave = math.sin(self.time * 0.7) * 160  # hoch über dem Stein hin und her
            self._fly_to(target.x + weave, target.y - self._cfg("HOVER_ABOVE"), delta, speed)
            if self.state == "rise":
                if self.state_time >= self.RISE_TIME:
                    self._start_attack()
            else:
                if not self.summoned and self.state_time >= self._cfg("SUMMON_AT"):
                    self.summoned = True
                    self._start_summon(player)
                if not self.rained and self.state_time >= self._cfg("RAIN_AT"):
                    self.rained = True
                    self._start_rain(player)
                self._update_volley(delta, player)
                if self.state_time >= self._cfg("SHIELD_TIME") and not self.volley:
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
            # (mit Schwung nicht unten in den Boden hinein - sie schwebt knapp darüber)
            lowest = self.low_target[1] + 2 - self.height / 2
            if self.position.y > lowest:
                self.position.y = lowest
                self.velocity.y = min(self.velocity.y, 0.0)
        elif self.state == "defeated":
            self._update_death(delta)

        self._update_summons(delta)
        self._look_at(target)
        if self.shielded and self.shield_anim is None and self.state != "defeated":
            self._crackle_shield(delta)
        self._forget_rain()
        for shot in self.shots:
            shot.update(delta)
            if shot.popped:
                self._puff(shot.position, 10, [ORANGE, LIGHT_ORANGE, HOT], speed=110)
                shot.popped = False
        self.shots = [shot for shot in self.shots if not shot.is_dead]
        for ring in self.rings:
            ring[2] += delta
        self.rings = [ring for ring in self.rings if ring[2] < ring[3]]

    def _start_attack(self):
        super()._start_attack()
        self.summoned = self.rained = False
        self.volley = []

    def _look_at(self, target):
        """Jede Pupille schaut zum Stein"""
        if self.state == "defeated" or not self.eyes:
            return
        scale = self._cfg("SPRITE_SCALE")
        looks = []
        for eye in self.eyes:
            cx, cy = eye["center"]
            spot = pygame.Vector2(self.position.x + (cx + 0.5) * scale, self.position.y + (cy + 0.5) * scale + self._bob())
            to = target - spot
            if to.length() < 1:
                looks.append((0, 0))
                continue
            to = to.normalize() * self.LOOK
            looks.append((max(-self.LOOK, min(self.LOOK, round(to.x))), max(-self.LOOK, min(self.LOOK, round(to.y)))))
        self.looks = looks

    # ------------------------------------------------------------ Blitzringe

    def _update_volley(self, delta, player):
        """Salven: eine Pupille nach der anderen leuchtet auf und schießt einen Blitzring"""
        if not self.volley:
            if self.rain_wait > 0:
                return  # (während Regen oder Schleime angekündigt werden, nicht)
            self.shot_timer -= delta
            if self.shot_timer > 0:
                return
            gap = self._cfg("SHOT_GAP") * (0.7 if self.health <= self.max_health // 3 else 1.0)
            order = list(range(len(self.eyes))) or [None]
            self.volley = [[self._cfg("SHOT_CHARGE") + k * gap, eye] for k, eye in enumerate(order)]
            return
        for entry in self.volley:
            entry[0] -= delta
        for _, eye in [entry for entry in self.volley if entry[0] <= 0]:
            self._fire_ring(eye, player)
        self.volley = [entry for entry in self.volley if entry[0] > 0]
        if not self.volley:
            lost = self.max_health - self.health
            self.shot_timer = max(0.8, self._cfg("SHOT_INTERVAL") - 0.08 * lost)

    def _fire_ring(self, eye, player):
        origin = self.pupil(eye)
        angle = self._aim_at(origin, player)
        speed = self._cfg("SHOT_SPEED")
        self.shots.append(self.SHOT_CLASS(origin.x, origin.y, math.cos(angle) * speed, math.sin(angle) * speed,
                                          self.level))
        self._sparks(origin, 9, speed=150)
        self.rings.append([origin.x, origin.y, 0.0, 0.25, 24.0, ORANGE])

    def _eye_charge(self, index):
        """Wie hell eine Pupille gerade für ihren Schuss aufleuchtet (0 bis 1)"""
        for time_left, eye in self.volley:
            if eye == index:
                return max(0.0, min(1.0, 1 - time_left / self._cfg("SHOT_CHARGE")))
        return 0.0

    def _glow_level(self, index):
        """Leuchtstufe einer Pupille (0 = aus, GLOW_LEVELS = ganz hell)"""
        if self.state == "defeated":
            return random.choice((0, 0, 1, 3, self.GLOW_LEVELS))  # die Augen flackern
        level = 0.45 + 0.15 * math.sin(self.time * 3.0 + index * 2.1)  # glimmt immer
        level = max(level, self._eye_charge(index))
        if self.cast_glow > 0:
            level = 1.0 if int(self.cast_glow * 12) % 2 == 0 else 0.7
        return max(0, min(self.GLOW_LEVELS, int(round(level * self.GLOW_LEVELS))))

    # ------------------------------------------------------------ Wüstenschleime

    def _slime_box(self):
        if self._slime_size is None:
            probe = DesertSlime(0, 0, self.level)
            self._slime_size = (probe.width, probe.height)
        return self._slime_size

    def _start_summon(self, player):
        """Zauberkreise im Sand links und rechts vom Stein - gleich springt dort ein Wüstenschleim heraus"""
        self.slimes = [slime for slime in self.slimes if not slime.is_dead]
        count = self._cfg("SUMMON_SLIMES") + (1 if self.health <= self.max_health // 2 else 0)
        count = min(count, self._cfg("MAX_SLIMES") - len(self.slimes) - len(self.summons))
        if count <= 0:
            return
        spots = self._summon_spots(player, count)
        for x, y in spots:
            self.summons.append({"x": x, "y": y, "time": 0.0})
        if spots:
            self.cast_glow = self.CAST_GLOW
            self.rain_wait = max(self.rain_wait, self._cfg("SUMMON_WARN"))
            for i in range(len(self.eyes)):
                self._sparks(self.pupil(i), 8, speed=160)

    def _summon_spots(self, player, count):
        """Stellen auf dem Boden neben dem Stein (abwechselnd links und rechts, nicht im Wasser,
        mit Platz für einen Schleim darüber): [(x Mitte, y Boden)]"""
        size = config.BLOCK_SIZE
        level = self.level
        w, h = self._slime_box()
        here = int((player.position.x + player.width / 2) // size)
        feet_row = int((player.position.y + player.height) // size)
        first = random.choice((-1, 1))
        columns = [here + side * d for d in (3, 4, 5, 6, 2, 7) for side in (first, -first)]
        spots, used = [], []
        for col in columns:
            if len(spots) >= count:
                break
            if not 0 <= col < level.width_blocks or any(abs(col - c) < 2 for c in used):
                continue
            floor = next((row for row in range(max(2, feet_row - 3), level.height_blocks)
                          if level.is_solid_at(col, row) and not level.is_solid_at(col, row - 1)
                          and not level.is_solid_at(col, row - 2)), None)
            if floor is None:
                continue
            x, y = (col + 0.5) * size, floor * size
            if level.is_water_at_point(x, y - size / 2):
                continue
            if enemy_bodies.hits(level, (x - w / 2, y - h - 1, x + w / 2, y - 1)):
                continue
            spots.append((x, y))
            used.append(col)
        return spots

    def _update_summons(self, delta):
        warn = self._cfg("SUMMON_WARN")
        for summon in self.summons:
            summon["time"] += delta
            if self.particle_system is not None and random.random() < delta * 40:
                # Sand wirbelt aus dem Zauberkreis hoch
                self.particle_system.spawn_particle(
                    summon["x"] + random.uniform(-14, 14), summon["y"] - 2, random.choice(SAND_COLORS + [ORANGE]),
                    vx=random.uniform(-20, 20), vy=random.uniform(-110, -50),
                    lifetime=random.uniform(0.3, 0.6), size=random.uniform(2, 3.5), gravity=60.0)
            if summon["time"] >= warn:
                self._spawn_slime(summon)
        self.summons = [summon for summon in self.summons if summon["time"] < warn]

    def _spawn_slime(self, summon):
        """Der Wüstenschleim springt aus dem Sand (ist dort gerade kein Platz, kommt keiner)"""
        level = self.level
        slime = DesertSlime(0, 0, level)
        x, y = summon["x"] - slime.width / 2, summon["y"] - slime.height - 1
        size = config.BLOCK_SIZE
        cols = range(int(x // size), int((x + slime.width - 1) // size) + 1)
        rows = range(int(y // size), int((y + slime.height - 1) // size) + 1)
        if any(level.is_solid_at(c, r) for c in cols for r in rows):
            return
        if enemy_bodies.hits(level, (x, y, x + slime.width, y + slime.height)):
            return
        slime.position.update(x, y)
        slime.prev_position.update(slime.position)
        slime.velocity.update(random.uniform(-40, 40), -320)  # springt heraus
        slime.air_velocity_x = slime.velocity.x
        slime.is_chasing = True
        slime.from_boss = True
        slime.update_bounds()
        slime.set_particle_system(self.slime_particle_system)
        level.enemies.append(slime)
        self.slimes.append(slime)
        self._puff(pygame.Vector2(summon["x"], summon["y"] - 6), 18, SAND_COLORS + SLIME_COLORS, speed=160)
        self.rings.append([summon["x"], summon["y"] - 4, 0.0, 0.3, 30.0, LIGHT_ORANGE])

    # ------------------------------------------------------------ Alpha-Gleitsteinregen

    def _start_rain(self, player):
        """Alpha-Gleitsteine vom Himmel: in Spalten rund um den Stein (eine genau über ihm)"""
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
            if any(abs(col - c) < 2 for c in columns):
                continue  # mit Abstand: sonst stehen sie sich beim Hinschießen im Weg
            columns.append(col)
        warn, gap = self._cfg("RAIN_WARN"), self._cfg("RAIN_GAP")
        for k, col in enumerate(columns):
            block = AlphaRainBlock(col, level, warn + k * gap)
            block.set_particle_system(self.particle_system)
            level.sliders.append(block)
            self.rain.append(block)
        self.rain_wait = max(self.rain_wait, warn + len(columns) * gap)
        self.cast_glow = self.CAST_GLOW
        center = self.center()
        self.rings.append([center.x, center.y, 0.0, 0.4, 150.0, ALPHA_LIGHT])
        for i in range(len(self.eyes)):
            self._sparks(self.pupil(i), 8, speed=180)

    def _forget_rain(self):
        """Gleitsteine, die oben verschwunden sind, aus dem Level nehmen"""
        if not any(block.is_gone() for block in self.rain):
            return
        self.rain = [block for block in self.rain if not block.is_gone()]
        self.level.sliders = [s for s in self.level.sliders if not (isinstance(s, FallingBlock) and s.is_gone())]

    # ------------------------------------------------------------ Schutzfeld / Besiegt

    def _low_spot(self, player):
        """Stelle neben dem Stein, an der sie knapp über dem Boden schwebt (man kann sie rammen) -
        auch wenn der Stein gerade hüpft: dann der Boden unter ihm (wie beim Wall Demon)"""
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
                if level.is_solid_at(col, row) and not any(level.is_solid_at(col, r) for r in range(row - 4, row)):
                    return x, self._center_above(row * size)
        return super()._low_spot(player)

    def _discharge(self, count, inward=False):
        """Das Schutzfeld entlädt sich (ablegen) oder baut sich auf: orange Funken am ganzen Rand"""
        c = self.center()
        self.rings.append([c.x, c.y, 0.0, 0.3, self.radius * (0.6 if inward else 1.3), ORANGE])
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
        slimes, self.slimes = self.slimes, []  # (die platzen unten in ihren eigenen Farben)
        super()._start_death()
        for slime in slimes:
            if not slime.is_dead:
                slime.die()
                self._puff(pygame.Vector2(slime.position.x + slime.width / 2, slime.position.y + slime.height / 2),
                           16, SLIME_COLORS, speed=160)
        self.volley = []
        self.summons = []

    def _make_debris(self):
        """Die Kugel platzt in Stücke (die fliegen in alle Richtungen davon)"""
        image = self._composed()
        pieces = 3
        w, h = self.width // pieces, self.height // pieces
        middle = pygame.Vector2(self.width / 2, self.height / 2)
        debris = []
        for i in range(pieces):
            for j in range(pieces):
                rect = pygame.Rect(i * w, j * h, w if i < pieces - 1 else self.width - i * w,
                                   h if j < pieces - 1 else self.height - j * h)
                piece = image.subsurface(rect).copy()
                if piece.get_bounding_rect().width == 0:
                    continue
                offset = pygame.Vector2(rect.center) - middle
                direction = offset.normalize() if offset.length() > 1 else pygame.Vector2(0, -1)
                velocity = direction * random.uniform(160, 340) + pygame.Vector2(0, -280)
                debris.append({"image": piece, "position": self.position + pygame.Vector2(rect.center),
                               "velocity": velocity, "angle": 0.0, "spin": random.uniform(-480, 480),
                               "smoke": random.uniform(0, 0.05)})
        return debris

    def _smoke(self, position, count):
        """Sand statt Rauch"""
        if self.particle_system is None:
            return
        for _ in range(count):
            self.particle_system.spawn_particle(position.x + random.uniform(-6, 6), position.y + random.uniform(-6, 6),
                                                random.choice(SAND_COLORS), vx=random.uniform(-25, 25),
                                                vy=random.uniform(-50, -15), lifetime=random.uniform(0.5, 0.9),
                                                size=random.uniform(3, 5.5), gravity=-20.0)

    # ------------------------------------------------------------ Zeichnen

    def _blit_eyes(self, surface, x, y):
        """Pupillen und ihr Leuchten - nur auf den schwarzen Pixeln der Augenlöcher"""
        scale = int(self._cfg("SPRITE_SCALE"))
        for i, eye in enumerate(self.eyes):
            look = self.looks[i]
            level = self._glow_level(i)
            spot = (x + eye["rect"].x * scale, y + eye["rect"].y * scale)
            if level > 0:
                surface.blit(eye["glows"][look][level - 1], spot)
            surface.blit(eye["pupils"][look][1 if level >= self.HOT_LEVEL else 0], spot)

    def _composed(self):
        """Die Kugel mit Pupillen in einem Bild (zum Drehen und für die Trümmer)"""
        image = self.base.copy()
        self._blit_eyes(image, 0, 0)
        return image

    def render(self, surface, camera_offset):
        if self.finished or self.blown_up:
            return
        self._render_summons(surface, camera_offset)
        x = int(self.position.x - camera_offset[0])
        y = int(self.position.y - camera_offset[1] + self._bob())
        if self.state == "defeated":
            progress = self.state_time / self.BREAK_TIME
            blink = math.sin(self.state_time * (12 + 40 * progress)) > 0.35  # immer schneller weiß
            image = self.white[False][0] if blink else self._composed()
            tilt = math.sin(self.state_time * 17) * (3 + 9 * progress)  # wackelt hin und her
            image = pygame.transform.rotate(image, tilt)
            cx, cy = x + self.width / 2, y + self.height / 2
            surface.blit(image, (int(cx - image.get_width() / 2), int(cy - image.get_height() / 2)))
            self._render_arcs(surface, self.get_hitbox().move(-camera_offset[0], -camera_offset[1]))
            return
        surface.blit(self.base, (x, y))
        if self.flash > 0:
            white = self.white[False][0]
            white.set_alpha(190)
            surface.blit(white, (x, y))
            white.set_alpha(None)
        else:
            self._blit_eyes(surface, x, y)
        self._render_bubble(surface, x + self.width / 2, y + self.height / 2)

    def _render_summons(self, surface, camera_offset):
        """Zauberkreise im Sand: ein flacher, glühender Kreis mit kreisenden Punkten, der aufleuchtet"""
        warn = self._cfg("SUMMON_WARN")
        for summon in self.summons:
            progress = min(1.0, summon["time"] / warn)
            cx = int(summon["x"] - camera_offset[0])
            cy = int(summon["y"] - camera_offset[1])
            rx, ry = int(10 + 10 * progress), int(4 + 3 * progress)
            blink = int(summon["time"] * 16) % 2 == 0
            pygame.draw.ellipse(surface, ORANGE if blink else LIGHT_ORANGE, (cx - rx, cy - ry, 2 * rx, 2 * ry), 2)
            pygame.draw.ellipse(surface, HOT, (cx - rx + 4, cy - ry + 2, 2 * rx - 8, 2 * ry - 4), 1)
            for k in range(4):  # Punkte kreisen um den Kreis
                angle = summon["time"] * 6 + k * math.pi / 2
                px, py = cx + math.cos(angle) * (rx + 3), cy + math.sin(angle) * (ry + 2)
                surface.fill(LIGHT_ORANGE, (int(px) - 1, int(py) - 1, 3, 3))

    @staticmethod
    def _render_arcs(surface, box):
        """Orange Blitze zucken über die platzende Kugel"""
        for _ in range(random.choice((0, 1, 2, 2))):
            a = (random.uniform(box.left, box.right), random.uniform(box.top, box.bottom))
            b = (random.uniform(box.left, box.right), random.uniform(box.top, box.bottom))
            points = [a]
            for k in range(1, 5):
                t = k / 5
                points.append((a[0] + (b[0] - a[0]) * t + random.uniform(-8, 8),
                               a[1] + (b[1] - a[1]) * t + random.uniform(-8, 8)))
            points.append(b)
            pygame.draw.lines(surface, ORANGE, False, points, 5)
            pygame.draw.lines(surface, HOT, False, points, 2)
