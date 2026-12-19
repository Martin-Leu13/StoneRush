"""
LORD SLIMER, der Boss von Welt 1: ein Schleim in einer fliegenden Maschine (assets/boss_fire1.png
und boss_fire2.png).
Martin setzt ihn im Level-Editor (Werkzeug 0). Er ersetzt das Ziel: Ist er besiegt, ist das
Level geschafft.

So kämpft er:
- Kommt der Stein nah heran (config.BOSS_ACTIVATE_RANGE), beginnt der Kampf: oben erscheint die
  Boss-Leiste.
- Angriff: Er fliegt hoch über dem Stein hin und her, steckt in seiner elektrischen roten
  Laser-Schutzblase und schießt aus dem roten Punkt auf seiner Brust sich drehende rote Kugeln
  auf den Stein (er zielt dahin, wo der Stein gleich ist). Außerdem wirft er Schleime ab.
  Rammen prallt an der Blase ab, Berühren kostet ein Leben (es britzelt).
- Dann legt er die Blase ab und kommt neben dem Stein herunter: JETZT rammen! (Ohne Blase ist er
  wehrlos - Berühren tut dann nicht weh.)
- Nach einem Treffer (oder wenn die Zeit um ist) ist die Blase wieder da, er fliegt hoch und alles
  geht von vorne los. Je weniger Leben er hat, desto schneller schießt er (ab 6: drei Kugeln) und
  desto mehr Schleime wirft er ab.
- Nach config.BOSS_HITS Treffern ist er besiegt: Seine Schleime zerplatzen, die Maschine
  wackelt, Blitze zucken, kleine Explosionen - dann ein großer Knall mit Lichtblitz und
  Druckwelle, die Maschine fliegt in Stücken davon (der Schleim-Pilot ganz nach oben).
  Danach ist das Level geschafft.
- Seine Kugeln kosten ein Leben - im Dash zerplatzen sie einfach. An Blöcken zerplatzen sie auch.

Die Kugeln, die Schutzblase und die Blitze sind Pixel-Art, die hier im Programm gezeichnet wird.
"""
import math
import random
import pygame
from entities.enemy import Enemy
from sprite_manager import SpriteManager
from systems import enemy_bodies
from systems.physics_system import speed_factor, hop
import config
import sound_effects

PINK = (255, 0, 85)  # Farbe der Schleime (enemy.png)
DARK_PINK = (196, 0, 65)
RED = (255, 32, 32)  # Kugeln und Schutzblase
DARK_RED = (165, 0, 0)
LIGHT_RED = (255, 150, 140)
WHITE_HOT = (255, 238, 228)  # Blitze: fast weiß
SPARK_COLORS = [WHITE_HOT, (255, 190, 175), RED, (255, 90, 70)]
EXPLOSION_COLORS = [(255, 220, 60), (255, 140, 0), (255, 60, 0), RED, (120, 120, 120)]
SMOKE_COLORS = [(70, 70, 70), (95, 95, 95), (120, 120, 120)]


# ---------------------------------------------------------------- Pixel-Art

RED_BALL = {"rim": (95, 0, 0), "core": WHITE_HOT, "light": LIGHT_RED, "mid": RED, "dark": DARK_RED}


def make_ball_frames(count=12, pixels=13, scale=2, colors=RED_BALL):
    """Bilder der sich drehenden Kugel: drei rote Spiral-Arme um eine helle Mitte (colors: andere
    Farben, z.B. die blauen Kugeln des Wall Demon).
    Nach einer Drittel-Umdrehung sieht sie wieder gleich aus - die Bilder decken genau die ab."""
    frames = []
    c = (pixels - 1) / 2
    for i in range(count):
        turn = i / count * (2 * math.pi / 3)
        image = pygame.Surface((pixels, pixels), pygame.SRCALPHA)
        for x in range(pixels):
            for y in range(pixels):
                d = math.hypot(x - c, y - c)
                if d > c + 0.3:
                    continue
                if d > c - 0.8:
                    color = colors["rim"]  # dunkler Rand
                elif d < 1.6:
                    color = colors["core"]  # helle Mitte
                else:
                    angle = math.atan2(y - c, x - c) + turn - d * 0.45  # gedreht = Spirale
                    arm = (angle / (2 * math.pi / 3)) % 1.0
                    color = colors["light"] if arm < 0.14 else colors["mid"] if arm < 0.5 else colors["dark"]
                image.set_at((x, y), color)
        frames.append(pygame.transform.scale(image, (pixels * scale, pixels * scale)))
    return frames


def make_glow(radius, scale, color, alpha):
    """Rundes Leuchten (Pixel-Art): innen kräftig, nach außen durchsichtig"""
    size = 2 * radius + 1
    image = pygame.Surface((size, size), pygame.SRCALPHA)
    for x in range(size):
        for y in range(size):
            d = math.hypot(x - radius, y - radius)
            if d <= radius + 0.3:
                image.set_at((x, y), (*color, int(alpha * (1 - d / (radius + 0.6)) ** 1.4)))
    return pygame.transform.scale(image, (size * scale, size * scale))


def _plot_line(points, a, b):
    """Pixel auf der Linie von a nach b einsammeln"""
    steps = max(1, int(math.hypot(b[0] - a[0], b[1] - a[1]) * 2))
    for k in range(steps + 1):
        t = k / steps
        points.add((round(a[0] + (b[0] - a[0]) * t), round(a[1] + (b[1] - a[1]) * t)))


# Farben der Schutzblase: Lord Slimer rot (Wall Demon: blau, entities/wall_demon.py)
RED_BUBBLE = {"hot": WHITE_HOT, "mid": (255, 130, 110), "rim": (255, 45, 35), "ring": (255, 0, 0),
              "fill": (255, 10, 10), "halo": (255, 40, 25), "branch": (255, 95, 75)}


def _draw_bolt(image, c, r, rng, palette=RED_BUBBLE):
    """Ein zackiger Blitz quer durch einen Teil der Blase, mit einem kleinen Ast"""
    start = rng.uniform(0, 2 * math.pi)
    end = start + rng.choice((-1, 1)) * rng.uniform(0.7, 1.9)
    p0 = (c + math.cos(start) * (r - 2), c + math.sin(start) * (r - 2))
    p1 = (c + math.cos(end) * (r - 2), c + math.sin(end) * (r - 2))
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    length = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / length, dx / length
    parts = 6
    points = [p0]
    for k in range(1, parts):
        t = k / parts
        offset = rng.uniform(-2.6, 2.6)
        points.append((p0[0] + dx * t + nx * offset, p0[1] + dy * t + ny * offset))
    points.append(p1)
    core = set()
    for a, b in zip(points, points[1:]):
        _plot_line(core, a, b)
    branch = set()
    bx, by = points[rng.randrange(1, parts)]
    angle = rng.uniform(0, 2 * math.pi)
    _plot_line(branch, (bx, by), (bx + math.cos(angle) * rng.uniform(2.5, 5), by + math.sin(angle) * rng.uniform(2.5, 5)))
    halo = set()
    for x, y in core:
        halo.update(((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)))
    inside = lambda p: math.hypot(p[0] - c, p[1] - c) <= r - 0.6
    for p in halo - core:
        if inside(p) and image.get_at(p).a < 170:
            image.set_at(p, (*palette["halo"], 175))  # roter Schein um den Blitz
    for p in branch - core:
        if inside(p):
            image.set_at(p, (*palette["branch"], 235))
    for p in core:
        if inside(p):
            image.set_at(p, (*palette["hot"], 255))


def make_bubble_frames(diameter, scale, count=16, palette=RED_BUBBLE):
    """Elektrische rote Laser-Schutzblase: ein leuchtender Rand, um den drei helle Laser-Lichter
    kreisen, innen durchlaufende Laser-Linien und in jedem Bild andere zuckende Blitze
    (palette: andere Farben, siehe RED_BUBBLE)"""
    pixels = max(8, diameter // scale)
    frames = []
    c = (pixels - 1) / 2
    r = pixels / 2
    for i in range(count):
        rng = random.Random(4711 + i)  # immer dieselben Blitze (nur einmal gezeichnet)
        phase = i / count * 2 * math.pi
        image = pygame.Surface((pixels, pixels), pygame.SRCALPHA)
        for x in range(pixels):
            for y in range(pixels):
                d = math.hypot(x - c, y - c)
                if d > r:
                    continue
                if d > r - 1.3:  # Laser-Rand
                    angle = math.atan2(y - c, x - c)
                    near = min(abs((angle - phase - k * 2 * math.pi / 3 + math.pi) % (2 * math.pi) - math.pi)
                               for k in range(3))
                    color = ((*palette["hot"], 255) if near < 0.22 else (*palette["mid"], 250) if near < 0.5
                             else (*palette["rim"], 235))
                elif d > r - 2.5:
                    color = (*palette["ring"], 125)
                else:
                    alpha = 24 + int(60 * (d / r) ** 3)
                    if (y - i) % 4 == 0:
                        alpha += 24  # Laser-Linien laufen langsam nach unten
                    color = (*palette["fill"], alpha)
                image.set_at((x, y), color)
        for _ in range(rng.choice((2, 3, 3))):
            _draw_bolt(image, c, r, rng, palette)
        frames.append(pygame.transform.scale(image, (pixels * scale, pixels * scale)))
    return frames


# ---------------------------------------------------------------- Kugeln

class BossShot:
    """Sich drehende rote Kugel des Bosses"""
    RADIUS = 9  # px: Trefferkreis
    LIFETIME = 7.0  # s
    SPIN_FPS = 30

    _frames = None
    _glow = None

    @classmethod
    def frames(cls):
        if cls._frames is None:
            cls._frames = make_ball_frames()
            cls._glow = make_glow(9, 2, RED, 120)
        return cls._frames

    def __init__(self, x, y, vx, vy, level, through_walls=False, forever=False):
        self.position = pygame.Vector2(x, y)  # Mitte
        self.velocity = pygame.Vector2(vx, vy)
        self.level = level
        self.through_walls = through_walls  # fliegt durch Blöcke hindurch (die Kugeln vom Shooter)
        # forever: keine Lebenszeit - fliegt, bis sie das Level verlässt (dorthin schaut die Kamera nie)
        self.lifetime = None if forever else self.LIFETIME
        self.age = 0.0
        self.spin = random.uniform(0, 1)
        self.is_dead = False
        self.popped = False  # zerplatzt (an einem Block oder im Dash) -> Partikel

    def update(self, delta):
        self.age += delta
        self.position += self.velocity * delta
        x, y = self.position
        level = self.level
        size = config.BLOCK_SIZE
        if (self.lifetime is not None and self.age > self.lifetime) or not (-60 < x < level.pixel_width + 60 and -60 < y < level.pixel_height + 60):
            self.is_dead = True
        elif not self.through_walls and level.is_solid_at(int(x // size), int(y // size)):
            self.pop()

    def pop(self):
        if not self.is_dead:
            sound_effects.play_at("shot_pop", self.position.x, self.position.y, volume=0.25, limit=3)
        self.is_dead = True
        self.popped = True

    def get_hitbox(self):
        r = self.RADIUS
        return pygame.Rect(self.position.x - r, self.position.y - r, 2 * r, 2 * r)

    def render(self, surface, camera_offset):
        frames = self.frames()
        x = int(self.position.x - camera_offset[0])
        y = int(self.position.y - camera_offset[1])
        glow = self._glow
        surface.blit(glow, (x - glow.get_width() // 2, y - glow.get_height() // 2))
        image = frames[int((self.age + self.spin) * self.SPIN_FPS) % len(frames)]
        surface.blit(image, (x - image.get_width() // 2, y - image.get_height() // 2))


# ---------------------------------------------------------------- Boss

class Boss:
    """Der Boss (siehe oben). position = linke obere Ecke des Bilds.
    Die Wild Empress (entities/wild_empress.py) ist eine Unterklasse: Sie nimmt ihre Zahlen aus
    config.EMPRESS_... statt config.BOSS_... (siehe CONFIG und _cfg)."""

    CONFIG = "BOSS_"  # Vorsilbe seiner Zahlen in config.py
    ID = "slimer"  # so heißt er im Spielstand (besiegte Bosse schalten Skins frei, siehe skins.py)
    NAME = "LORD SLIMER"  # über der Boss-Leiste und bei "... DEFEATED!"
    BAR_COLORS = ((255, 0, 85), (255, 120, 160))  # Boss-Leiste: Farbe, Glanz oben
    MAP_COLORS = ((255, 0, 85), (150, 150, 150))  # Minimap im Editor: oben, unten
    DROPS_SLIMES = True  # wirft Schleime ab (das Level bereitet dafür das Schleim-Gehirn vor)
    SPARK_COLORS = SPARK_COLORS
    HIT_COLORS = [(255, 255, 255), (255, 220, 60), RED]  # Funken bei einem Treffer
    EXPLOSION_COLORS = EXPLOSION_COLORS  # besiegt: kleine Explosionen und der große Knall
    BOOM_RING = (255, 200, 80)  # Druckwelle der kleinen Explosionen
    BLAST_RINGS = (WHITE_HOT, RED)  # die beiden Druckwellen beim großen Knall
    INSET_X = 2  # Grafik-Pixel: der Körper ist etwas schmaler als das Bild ...
    INSET_TOP = 1
    INSET_BOTTOM = 10  # ... und das Feuer unten gehört nicht dazu
    CHEST = (15, 11)  # Grafik-Pixel: der rote Punkt auf seiner Brust (hier kommen die Kugeln raus)
    SHOT_CLASS = BossShot  # seine Kugeln (der Wall Demon schießt blaue)
    SHOT_SOUND = "shot_fire"  # so klingt ein Schuss (der GameScreen spielt ihn, sobald neue Kugeln da sind)
    # ... und so, wenn in diesen Listen etwas Neues auftaucht (Tore, Schockwellen, Herzen, Regen vom Himmel)
    LIST_SOUNDS = {"portals": "portal_open", "waves": "shockwave", "hearts": "twinkle", "rain": "rumble"}
    ALERT_SOUND = "slimer_laugh"  # der Kampf beginnt (Lord Slimer lacht - die anderen: boss_alert)
    HIT_SOUND = "boss_hit"  # gerammt (CollisionSystem) - None: er spielt selbst etwas
    PILOT = (8, 0, 14, 9)  # Grafik-Pixel: der Schleim oben in der Maschine (fliegt am Ende davon)
    FIRE_ROWS = 9  # die untersten 9 Grafik-Zeilen: nur das Feuer unter der Düse (gehört nicht zu den Trümmern)
    BUBBLE_MARGIN = 14  # px: so weit steht die Blase über das Bild hinaus
    BUBBLE_FPS = 14
    STEER = 3.0  # wie schnell er die Richtung wechselt (größer = zackiger)
    FLOOR_GAP = 10  # px: so hoch über dem Boden schwebt er, wenn er unten ist
    HIT_FLASH = 0.15  # s weiß aufblitzen bei einem Treffer
    GRACE = 0.9  # s nach einem Treffer: Berührungen zählen nicht
    SHIELD_ANIM = 0.3  # s: Blase platzt / bildet sich
    RISE_TIME = 1.0  # s nach einem Treffer hochfliegen, dann wieder Angriff
    DESCEND_TIMEOUT = 2.0
    CHARGE_TIME = 0.35  # s vor einem Schuss leuchtet der Brustpunkt auf
    MAX_LEAD_TIME = 3.0  # s: weiter voraus zielt er nicht
    SLIME_DROP_AT = 1.5  # s nach Beginn des Angriffs wirft er Schleime ab
    BREAK_TIME = 1.6  # s besiegt: wackeln, Blitze, kleine Explosionen ...
    DEATH_TIME = 3.6  # ... dann der große Knall; danach ist das Level geschafft
    FLASH_TIME = 0.35  # s: weißer Lichtblitz beim großen Knall
    DEBRIS_GRAVITY = 900.0

    _art = {}  # einmal gezeichnet, von allen geteilt

    def __init__(self, col, row, level):
        self.level = level
        art = self._load_art()
        self.frames = art["frames"]  # {False: [links schauend], True: [rechts schauend]}
        self.white = art["white"]
        self.bubble = art["bubble"]
        self.charge_glows = art["charge"]
        self.width, self.height = self.frames[False][0].get_size()
        scale = self._cfg("SPRITE_SCALE")
        self.body_inset = (self.INSET_X * scale, self.INSET_TOP * scale, self.INSET_BOTTOM * scale)
        self.radius = self.bubble[0].get_width() / 2

        size = config.BLOCK_SIZE
        self.home = pygame.Vector2((col + 0.5) * size, (row + 0.5) * size)  # Mitte des Felds
        self.position = pygame.Vector2(self.home.x - self.width / 2, self.home.y - self.height / 2)
        self.velocity = pygame.Vector2(0, 0)

        self.health = self._cfg("HITS")
        self.max_health = self._cfg("HITS")
        self.state = "idle"
        self.state_time = 0.0
        self.active = False  # Kampf hat begonnen (Boss-Leiste sichtbar)
        self.shielded = True
        self.shield_anim = None  # ("pop" / "form", Zeit)
        self.shots = []
        self.shot_timer = 1.0
        self.slimes = []  # Schleime, die er abgeworfen hat
        self.slimes_to_drop = 0
        self.dropped_this_attack = False
        self.time = random.uniform(0, 10)
        self.facing_right = False
        self.flash = 0.0
        self.grace = 0.0
        self.low_target = (self.home.x, self.home.y)
        self.spark_timer = 0.0
        self.shake = 0.0  # px: so stark wackelt das Bild (Treffer, Explosionen)
        self.rings = []  # Druckwellen: [x, y, Alter, Dauer, Radius, Farbe]
        self.debris = []  # Trümmer nach dem großen Knall
        self.blown_up = False
        self.explosion_timer = 0.0
        self.screen_flash = 0.0
        self._flash_surface = None
        self.finished = False  # fertig explodiert -> Level geschafft
        self.particle_system = None  # wird vom GameScreen gesetzt
        self.slime_particle_system = None  # für seine Schleime (ihre Spur)

    @classmethod
    def _load_art(cls):
        if cls._art:
            return cls._art
        scale = cls._cfg("SPRITE_SCALE")
        frames = SpriteManager().get_sprite("boss_frames") or []
        if frames:
            box = frames[0].get_bounding_rect()
            for frame in frames[1:]:
                box = box.union(frame.get_bounding_rect())
            left = [pygame.transform.scale(f.subsurface(box), (box.width * scale, box.height * scale))
                    for f in frames]
        else:  # ohne Bilder: pinkes Rechteck
            image = pygame.Surface((30 * scale, 40 * scale), pygame.SRCALPHA)
            image.fill(PINK)
            left = [image]
        # Die Grafik schaut nach LINKS (Auge links) - gespiegelt schaut er nach rechts
        cls._art["frames"] = {False: left, True: [pygame.transform.flip(f, True, False) for f in left]}
        white = {}
        for side, images in cls._art["frames"].items():
            white[side] = []
            for image in images:
                image = image.copy()
                image.fill((255, 255, 255, 0), special_flags=pygame.BLEND_RGBA_MAX)  # weiß, gleiche Form
                white[side].append(image)
        cls._art["white"] = white
        w, h = left[0].get_size()
        diameter = int(max(w, h) + 2 * cls.BUBBLE_MARGIN)
        cls._art["bubble"] = make_bubble_frames(diameter, scale)
        cls._art["charge"] = [make_glow(radius, scale, RED, 230) for radius in range(1, 6)]
        return cls._art

    @classmethod
    def _cfg(cls, name):
        """Eine Zahl aus config.py, z.B. _cfg("SPEED") = config.BOSS_SPEED (bei der Empress
        config.EMPRESS_SPEED) - erst beim Abfragen gelesen, damit Tests sie ändern können"""
        return getattr(config, cls.CONFIG + name)

    def set_particle_system(self, particle_system, slime_particle_system=None):
        self.particle_system = particle_system
        self.slime_particle_system = slime_particle_system or particle_system

    # ------------------------------------------------------------ Abfragen

    def center(self):
        return pygame.Vector2(self.position.x + self.width / 2, self.position.y + self.height / 2)

    def _bob(self):
        """So weit schwebt er gerade auf und ab (nur Grafik)"""
        return math.sin(self.time * 3) * 3 if self.state != "defeated" else 0.0

    def chest(self):
        """Der rote Punkt auf seiner Brust (Welt-Koordinaten): hier kommen die Kugeln raus"""
        scale = self._cfg("SPRITE_SCALE")
        x = self.CHEST[0] * scale
        if self.facing_right:
            x = self.width - x
        return pygame.Vector2(self.position.x + x, self.position.y + self.CHEST[1] * scale + self._bob())

    def get_hitbox(self):
        """Körper (ohne Feuer) - hier muss man ihn rammen"""
        inset_x, top, bottom = self.body_inset
        return pygame.Rect(self.position.x + inset_x, self.position.y + top,
                           self.width - 2 * inset_x, self.height - top - bottom)

    def bubble_touches(self, rect):
        """Berührt das Rechteck (der Stein) die Schutzblase?"""
        c = self.center()
        x = min(max(c.x, rect.left), rect.right)
        y = min(max(c.y, rect.top), rect.bottom)
        return (x - c.x) ** 2 + (y - c.y) ** 2 < self.radius ** 2

    def is_defeated(self):
        return self.state == "defeated"

    def has_body(self):
        """Ist er für die anderen Gegner fest? (siehe systems/enemy_bodies.py - besiegt nicht mehr)"""
        return not self.is_defeated()

    def is_vulnerable(self):
        return not self.shielded and self.state in ("descend", "open") and self.grace <= 0

    def shaken(self, camera_offset):
        """Kamera mit Wackeln (Treffer, Explosionen) - der GameScreen zeichnet damit"""
        s = int(self.shake)
        if s <= 0:
            return camera_offset
        return (camera_offset[0] + random.randint(-s, s), camera_offset[1] + random.randint(-s, s))

    # ------------------------------------------------------------ Ablauf

    def update(self, delta):
        self.time += delta
        self.state_time += delta
        self.flash = max(0.0, self.flash - delta)
        self.grace = max(0.0, self.grace - delta)
        self.shake = max(0.0, self.shake - 14 * delta)
        self.screen_flash = max(0.0, self.screen_flash - delta)
        if self.shield_anim is not None:
            kind, t = self.shield_anim
            self.shield_anim = (kind, t + delta) if t + delta < self.SHIELD_ANIM else None

        player = self.level.get_player()
        target = pygame.Vector2(player.position.x + player.width / 2, player.position.y + player.height / 2)
        center = self.center()
        if self.state != "defeated":
            self.facing_right = target.x > center.x

        if self.state == "idle":
            self._fly_to(self.home.x, self.home.y + math.sin(self.time * 1.5) * 6, delta, self._cfg("SPEED") / 2)
            if (abs(target.x - center.x) < self._cfg("ACTIVATE_RANGE")
                    and abs(target.y - center.y) < self._cfg("ACTIVATE_RANGE")):
                self.active = True
                self._start_attack()
                self.shot_timer = 1.0
        elif self.state in ("attack", "rise"):
            weave = math.sin(self.time * 0.8) * 140  # hoch über dem Stein hin und her
            self._fly_to(target.x + weave, target.y - self._cfg("HOVER_ABOVE"), delta, self._cfg("SPEED"))
            if self.state == "rise":
                if self.state_time >= self.RISE_TIME:
                    self._start_attack()
            else:
                self._shoot_when_ready(delta, player)
                if not self.dropped_this_attack and self.state_time >= self.SLIME_DROP_AT:
                    self.dropped_this_attack = True
                    self.slimes_to_drop = self._cfg("SLIMES_PER_ATTACK") + (1 if self.health <= self.max_health // 2 else 0)
                if self.state_time >= self._cfg("SHIELD_TIME"):
                    self._drop_shield(player)
        elif self.state == "descend":
            self._fly_to(*self.low_target, delta, self._cfg("SPEED") * 1.4)
            if center.distance_to(self.low_target) < 8 or self.state_time > self.DESCEND_TIMEOUT:
                self._set_state("open")
        elif self.state == "open":
            x, y = self.low_target
            self._fly_to(x, y + math.sin(self.time * 4) * 2, delta, self._cfg("SPEED"))
            if self.state_time >= self._cfg("OPEN_TIME"):
                self._raise_shield()
        elif self.state == "defeated":
            self._update_death(delta)

        if self.state in ("attack", "rise"):
            self._drop_slimes()
        if self.shielded and self.shield_anim is None and self.state != "defeated":
            self._crackle_shield(delta)

        for shot in self.shots:
            shot.update(delta)
            if shot.popped:
                self._puff(shot.position, 8, [RED, DARK_RED, WHITE_HOT], speed=90)
                shot.popped = False
        self.shots = [shot for shot in self.shots if not shot.is_dead]
        for ring in self.rings:
            ring[2] += delta
        self.rings = [ring for ring in self.rings if ring[2] < ring[3]]

    def _set_state(self, state):
        self.state = state
        self.state_time = 0.0

    def _start_attack(self):
        self._set_state("attack")
        self.dropped_this_attack = False

    def _fly_to(self, x, y, delta, speed):
        """Weich zum Ziel fliegen (x, y = wohin seine Mitte soll); er fliegt durch Blöcke hindurch.
        In der Raumstation (Welt 6) fliegt er langsamer, wie im Wasser (im Wasser dort noch langsamer)."""
        level = self.level
        if getattr(level, "space", False):
            here = self.center()
            speed *= speed_factor(level, level.is_water_at_point(here.x, here.y))
        x = min(max(x, self.width / 2), level.pixel_width - self.width / 2)
        y = min(max(y, self.height / 2 + 8), level.pixel_height - self.height / 2)
        to = pygame.Vector2(x, y) - self.center()
        distance = to.length()
        wanted = to * (min(speed, distance * 2.5) / distance) if distance > 0.5 else pygame.Vector2(0, 0)
        self.velocity += (wanted - self.velocity) * min(1.0, self.STEER * delta)
        self.position += self.velocity * delta

    def _aim_at(self, origin, player):
        """Wohin zielen: dahin, wo der Stein ist, wenn die Kugel ankommt - läuft er weiter wie
        bisher, treffen sich Kugel und Stein genau dort (config.BOSS_SHOT_LEAD: wie sehr er vorhält)"""
        target = pygame.Vector2(player.position.x + player.width / 2, player.position.y + player.height / 2)
        run = pygame.Vector2(player.velocity.x, 0) * self._cfg("SHOT_LEAD")  # Springen sagt er nicht voraus
        to = target - origin
        speed = self._cfg("SHOT_SPEED")
        # Treffpunkt: |to + run * t| = speed * t  ->  a t² + b t + c = 0
        a = run.dot(run) - speed * speed
        b = 2 * to.dot(run)
        c = to.dot(to)
        flight = None
        if abs(a) > 1e-6:
            disc = b * b - 4 * a * c
            if disc >= 0:
                roots = [t for t in ((-b - math.sqrt(disc)) / (2 * a), (-b + math.sqrt(disc)) / (2 * a)) if t > 0]
                flight = min(roots) if roots else None
        if flight is None:  # holt ihn nicht ein (z.B. im Dash): trotzdem in seine Richtung
            flight = to.length() / speed
        flight = min(flight, self.MAX_LEAD_TIME)
        target += run * flight
        return math.atan2(target.y - origin.y, target.x - origin.x)

    def _shoot_when_ready(self, delta, player):
        self.shot_timer -= delta
        if self.shot_timer > 0:
            return
        lost = self.max_health - self.health
        self.shot_timer = max(0.45, self._cfg("SHOT_INTERVAL") - 0.04 * lost)
        count = 1 if self.health > self.max_health * 2 // 3 else 3  # Fächer schon ab einem Drittel Schaden
        origin = self.chest()  # aus dem roten Punkt auf der Brust
        aim = self._aim_at(origin, player)
        for k in range(count):
            angle = aim + (k - (count - 1) / 2) * 0.26
            self.shots.append(self.SHOT_CLASS(origin.x, origin.y, math.cos(angle) * self._cfg("SHOT_SPEED"),
                                              math.sin(angle) * self._cfg("SHOT_SPEED"), self.level))
        self._sparks(origin, 7, speed=110)

    def _drop_slimes(self):
        """Schleime aus der Maschine fallen lassen (höchstens config.BOSS_MAX_SLIMES gleichzeitig)"""
        self.slimes = [slime for slime in self.slimes if not slime.is_dead]
        if self.slimes_to_drop <= 0 or len(self.slimes) >= self._cfg("MAX_SLIMES"):
            return
        level = self.level
        slime = Enemy(0, 0, level)
        x = self.position.x + self.width / 2 - slime.width / 2 + random.uniform(-12, 12)
        y = self.get_hitbox().bottom + 1  # unter der Maschine (nicht in ihr drin)
        size = config.BLOCK_SIZE
        if not (0 <= x and x + slime.width <= level.pixel_width and 0 <= y):
            return
        cols = range(int(x // size), int((x + slime.width - 1) // size) + 1)
        rows = range(int(y // size), int((y + slime.height - 1) // size) + 1)
        if any(level.is_solid_at(c, r) for c in cols for r in rows):
            return  # gerade über einem Block - gleich nochmal versuchen
        if enemy_bodies.hits(level, (x, y, x + slime.width, y + slime.height)):
            return  # da ist gerade ein anderer Gegner - gleich nochmal versuchen
        slime.position.update(x, y)
        slime.prev_position.update(slime.position)
        slime.velocity.update(random.uniform(-70, 70), 80)
        slime.air_velocity_x = slime.velocity.x
        slime.is_chasing = True
        slime.from_boss = True
        slime.update_bounds()
        slime.set_particle_system(self.slime_particle_system)
        level.enemies.append(slime)
        self.slimes.append(slime)
        sound_effects.play("slime_hop", volume=0.5, limit=2)  # Plopp: fällt aus der Maschine
        self.slimes_to_drop -= 1
        self._puff(pygame.Vector2(x + slime.width / 2, y + slime.height / 2), 12, [PINK, DARK_PINK, (255, 130, 175)], speed=110)

    def _drop_shield(self, player):
        """Blase ablegen und neben dem Stein herunterkommen"""
        self.shielded = False
        self.shield_anim = ("pop", 0.0)
        self._discharge(30)
        sound_effects.play("bubble_pop", volume=0.5, limit=2)
        self.low_target = self._low_spot(player)
        self._set_state("descend")

    def _raise_shield(self):
        self.shielded = True
        self.shield_anim = ("form", 0.0)
        sound_effects.play("shield_up", volume=0.4, limit=2)
        self._set_state("rise")
        self.shot_timer = 0.8
        self._discharge(14, inward=True)

    def _low_spot(self, player):
        """Stelle neben dem Stein, an der er so tief schwebt, dass man ihn rammen kann
        (am liebsten auf der Seite, auf der er gerade ist - mit Boden und Platz darüber)"""
        size = config.BLOCK_SIZE
        level = self.level
        player_x = player.position.x + player.width / 2
        feet = player.position.y + player.height
        floor_row = int((feet + 2) // size)
        first = 1 if self.center().x >= player_x else -1
        for side in (first, -first):
            x = player_x + side * self._cfg("LOW_DISTANCE")
            if not self.width / 2 <= x <= level.pixel_width - self.width / 2:
                continue
            col = int(x // size)
            for row in (floor_row, floor_row - 1, floor_row + 1, floor_row - 2, floor_row + 2):
                if level.is_solid_at(col, row) and not any(level.is_solid_at(col, r) for r in range(row - 3, row)):
                    return x, self._center_above(row * size)
        return player_x + first * self._cfg("LOW_DISTANCE"), self._center_above(feet)

    def _center_above(self, floor_y):
        """y der Mitte, wenn die Unterkante seines Körpers knapp über dem Boden schwebt"""
        body_bottom = self.height - self.body_inset[2]
        return floor_y - self.FLOOR_GAP - body_bottom + self.height / 2

    # ------------------------------------------------------------ Treffer

    def take_hit(self, direction):
        """Vom Stein gerammt (direction = -1/1, Richtung des Dashs)"""
        if not self.is_vulnerable():
            return False
        self.health -= 1
        self.flash = self.HIT_FLASH
        self.grace = self.GRACE
        self.shake = max(self.shake, 6)
        self.velocity.update(direction * 260, -180)  # wird weggeschleudert
        center = self.center()
        self._puff(center, 18, self.HIT_COLORS, speed=220)
        if self.health <= 0:
            self._start_death()
        else:
            self._raise_shield()
        return True

    def push_away(self, player):
        """Den Stein von der Blase wegschubsen (mit einem kleinen Hüpfer) - es britzelt"""
        bounds = player.get_bounds()
        c = self.center()
        contact = pygame.Vector2(min(max(c.x, bounds.left), bounds.right), min(max(c.y, bounds.top), bounds.bottom))
        self._sparks(contact, 18, speed=200)
        self.shake = max(self.shake, 3)
        sound_effects.play("spark_shot", volume=0.3, limit=1)  # britzelt
        side = 1 if player.position.x + player.width / 2 >= c.x else -1
        for _ in range(40):
            if not self.bubble_touches(player.get_bounds()):
                break
            player.position.x += side * 3
            player.update_bounds()
        player.velocity.y = min(player.velocity.y, hop(player, -240))

    # ------------------------------------------------------------ Besiegt

    def _start_death(self):
        self._set_state("defeated")
        self.shielded = False
        self.shield_anim = None
        self.slimes_to_drop = 0
        for shot in self.shots:
            shot.pop()
        for slime in self.slimes:  # seine Schleime zerplatzen mit ihm
            if not slime.is_dead:
                slime.die()
                self._puff(pygame.Vector2(slime.position.x + slime.width / 2, slime.position.y + slime.height / 2),
                           16, [PINK, DARK_PINK, (255, 130, 175)], speed=160)
        self.slimes = []
        self.explosion_timer = 0.0

    def _update_death(self, delta):
        t = self.state_time
        if not self.blown_up:
            # Zusammenbruch: sinkt langsam, wackelt immer stärker, Blitze und kleine Explosionen
            self.velocity.x *= max(0.0, 1.0 - 3.0 * delta)
            self.velocity.y += (35 - self.velocity.y) * min(1.0, 2.5 * delta)
            self.position += self.velocity * delta
            self.shake = max(self.shake, 1.5 + 3.5 * t / self.BREAK_TIME)
            self.explosion_timer -= delta
            if self.explosion_timer <= 0:
                self.explosion_timer = random.uniform(0.08, 0.16)
                box = self.get_hitbox()
                point = pygame.Vector2(random.uniform(box.left, box.right), random.uniform(box.top, box.bottom))
                sound_effects.play("boom_small", volume=0.35, limit=2)
                self._puff(point, 12, self.EXPLOSION_COLORS, speed=170)
                self._smoke(point, 3)
                self.rings.append([point.x, point.y, 0.0, 0.3, random.uniform(18, 32), self.BOOM_RING])
                if random.random() < 0.5:
                    self._sparks(point, 6, speed=150)
            if t >= self.BREAK_TIME:
                self._blow_up()
        else:
            for piece in self.debris:
                piece["velocity"].y += self.DEBRIS_GRAVITY * delta
                piece["position"] += piece["velocity"] * delta
                piece["angle"] += piece["spin"] * delta
                piece["smoke"] -= delta
                if piece["smoke"] <= 0:
                    piece["smoke"] = 0.05
                    self._smoke(piece["position"], 1)
        if t >= self.DEATH_TIME:
            self.finished = True

    def _blow_up(self):
        """Der große Knall: Lichtblitz, Druckwelle, die Maschine fliegt in Stücken davon"""
        self.blown_up = True
        c = self.center()
        self.screen_flash = self.FLASH_TIME
        self.shake = 14
        sound_effects.play("blast", volume=0.7)
        self.rings.append([c.x, c.y, 0.0, 0.7, 320.0, self.BLAST_RINGS[0]])
        self.rings.append([c.x, c.y, 0.0, 0.5, 170.0, self.BLAST_RINGS[1]])
        self._puff(c, 70, self.EXPLOSION_COLORS, speed=380)
        self._sparks(c, 30, speed=420)
        self._smoke(c, 14)
        self.debris = self._make_debris()

    def _make_debris(self):
        scale = self._cfg("SPRITE_SCALE")
        image = self.frames[self.facing_right][0].copy()
        px, py, pw, ph = (v * scale for v in self.PILOT)
        if self.facing_right:
            px = self.width - px - pw
        pilot_rect = pygame.Rect(px, py, pw, ph)
        pieces = [(image.subsurface(pilot_rect).copy(), pilot_rect, True)]
        image.fill((0, 0, 0, 0), pilot_rect)  # der Rest der Maschine ohne den Schleim
        columns, rows = 3, 4
        w, h = self.width // columns, self.height // rows
        for i in range(columns):
            for j in range(rows):
                rect = pygame.Rect(i * w, j * h, w if i < columns - 1 else self.width - i * w,
                                   h if j < rows - 1 else self.height - j * h)
                piece = image.subsurface(rect).copy()
                if piece.get_bounding_rect().width > 0:
                    pieces.append((piece, rect, False))
        debris = []
        middle = pygame.Vector2(self.width / 2, self.height / 2)
        for piece, rect, pilot in pieces:
            offset = pygame.Vector2(rect.centerx, rect.centery) - middle
            if pilot:  # der Schleim fliegt ganz hoch hinaus
                velocity = pygame.Vector2(random.uniform(-70, 70), -620)
                spin = random.uniform(-260, 260)
            else:
                direction = offset.normalize() if offset.length() > 1 else pygame.Vector2(0, -1)
                velocity = direction * random.uniform(160, 340) + pygame.Vector2(0, -260)
                spin = random.uniform(-560, 560)
            debris.append({"image": piece, "position": self.position + pygame.Vector2(rect.center),
                           "velocity": velocity, "angle": 0.0, "spin": spin, "smoke": random.uniform(0, 0.05)})
        return debris

    # ------------------------------------------------------------ Partikel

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

    def _sparks(self, position, count, speed):
        """Elektrische Funken: schnell, ohne Schwerkraft, kurz"""
        if self.particle_system is None:
            return
        for _ in range(count):
            angle = random.uniform(0, 2 * math.pi)
            v = random.uniform(0.4, 1.0) * speed
            self.particle_system.spawn_particle(position.x, position.y, random.choice(self.SPARK_COLORS),
                                                vx=math.cos(angle) * v, vy=math.sin(angle) * v,
                                                lifetime=random.uniform(0.1, 0.25), size=random.uniform(1.5, 2.5),
                                                gravity=0.0)

    def _smoke(self, position, count):
        if self.particle_system is None:
            return
        for _ in range(count):
            self.particle_system.spawn_particle(position.x + random.uniform(-6, 6), position.y + random.uniform(-6, 6),
                                                random.choice(SMOKE_COLORS), vx=random.uniform(-25, 25),
                                                vy=random.uniform(-60, -20), lifetime=random.uniform(0.5, 0.9),
                                                size=random.uniform(3, 5.5), gravity=-30.0)

    def _crackle_shield(self, delta):
        """Ab und zu springen Funken von der Schutzblase"""
        self.spark_timer -= delta
        if self.spark_timer > 0 or self.particle_system is None:
            return
        self.spark_timer = random.uniform(0.05, 0.15)
        c = self.center()
        angle = random.uniform(0, 2 * math.pi)
        for _ in range(random.randint(1, 3)):
            a = angle + random.uniform(-0.3, 0.3)
            v = random.uniform(50, 140)
            self.particle_system.spawn_particle(c.x + math.cos(angle) * self.radius, c.y + math.sin(angle) * self.radius,
                                                random.choice(self.SPARK_COLORS), vx=math.cos(a) * v, vy=math.sin(a) * v,
                                                lifetime=random.uniform(0.12, 0.3), size=random.uniform(1.5, 2.5),
                                                gravity=0.0)

    def _discharge(self, count, inward=False):
        """Die Blase entlädt sich (ablegen) oder baut sich auf: Funken am ganzen Rand"""
        c = self.center()
        self.rings.append([c.x, c.y, 0.0, 0.3, self.radius * (0.6 if inward else 1.35), RED])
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

    # ------------------------------------------------------------ Zeichnen

    def render(self, surface, camera_offset):
        if self.finished or self.blown_up:
            return
        x = self.position.x - camera_offset[0]
        y = self.position.y - camera_offset[1] + self._bob()
        frame = int(self.time / self._cfg("FRAME_TIME")) % len(self.frames[False])  # Feuer flackert
        if self.state == "defeated":
            progress = self.state_time / self.BREAK_TIME
            blink = math.sin(self.state_time * (12 + 40 * progress)) > 0.35  # immer schneller weiß
            image = (self.white if blink else self.frames)[self.facing_right][frame]
            tilt = math.sin(self.state_time * 17) * (4 + 12 * progress)  # wackelt hin und her
            image = pygame.transform.rotate(image, tilt)
            cx, cy = x + self.width / 2, y + self.height / 2
            surface.blit(image, (int(cx - image.get_width() / 2), int(cy - image.get_height() / 2)))
            self._render_arcs(surface, self.get_hitbox().move(-camera_offset[0], -camera_offset[1]))
            return
        images = self.white if self.flash > 0 else self.frames
        surface.blit(images[self.facing_right][frame], (int(x), int(y)))
        self._render_chest(surface, camera_offset)
        self._render_bubble(surface, x + self.width / 2, y + self.height / 2)

    def _render_chest(self, surface, camera_offset):
        """Der Brustpunkt glimmt - und leuchtet kurz vor einem Schuss hell auf"""
        if self.flash > 0:
            return
        size = 0 if math.sin(self.time * 6) < 0.5 else 1  # glimmt
        if self.state == "attack" and self.shot_timer < self.CHARGE_TIME:
            size = 1 + int((1 - self.shot_timer / self.CHARGE_TIME) * (len(self.charge_glows) - 1))
        glow = self.charge_glows[min(size, len(self.charge_glows) - 1)]
        point = self.chest()
        surface.blit(glow, (int(point.x - camera_offset[0] - glow.get_width() / 2),
                            int(point.y - camera_offset[1] - glow.get_height() / 2)))

    def _render_bubble(self, surface, cx, cy):
        grow = 1.0
        if self.shield_anim is not None:
            kind, t = self.shield_anim
            progress = t / self.SHIELD_ANIM
            if kind == "pop":
                grow = 1.0 + 0.25 * progress  # entlädt sich: wird größer und verschwindet
                alpha = int(255 * (1 - progress))
            else:
                grow = 0.5 + 0.5 * progress  # baut sich auf: wächst
                alpha = 255
        elif not self.shielded:
            return
        else:
            alpha = 215 + int(40 * math.sin(self.time * 9))  # flimmert leicht
        image = self.bubble[int(self.time * self.BUBBLE_FPS) % len(self.bubble)]
        if grow != 1.0:
            size = int(image.get_width() * grow)
            image = pygame.transform.scale(image, (size, size))
        if alpha < 255:
            image = image.copy()
            image.fill((255, 255, 255, alpha), special_flags=pygame.BLEND_RGBA_MULT)
        surface.blit(image, (int(cx - image.get_width() / 2), int(cy - image.get_height() / 2)))

    @staticmethod
    def _render_arcs(surface, box):
        """Rote Blitze zucken über die kaputte Maschine"""
        for _ in range(random.choice((0, 1, 2, 2))):
            a = (random.uniform(box.left, box.right), random.uniform(box.top, box.bottom))
            b = (random.uniform(box.left, box.right), random.uniform(box.top, box.bottom))
            points = [a]
            for k in range(1, 5):
                t = k / 5
                points.append((a[0] + (b[0] - a[0]) * t + random.uniform(-8, 8),
                               a[1] + (b[1] - a[1]) * t + random.uniform(-8, 8)))
            points.append(b)
            pygame.draw.lines(surface, RED, False, points, 5)
            pygame.draw.lines(surface, WHITE_HOT, False, points, 2)

    def render_shots(self, surface, camera_offset):
        """Vor allem anderen: Kugeln, Druckwellen und Trümmer"""
        for ring in self.rings:
            x, y, age, duration, radius, color = ring
            progress = age / duration
            r = int(radius * (1 - (1 - progress) ** 2))  # schnell raus, dann langsamer
            width = max(1, int(7 * (1 - progress)))
            if r > width:
                pygame.draw.circle(surface, color, (int(x - camera_offset[0]), int(y - camera_offset[1])), r, width)
        for shot in self.shots:
            shot.render(surface, camera_offset)
        for piece in self.debris:
            image = pygame.transform.rotate(piece["image"], piece["angle"])
            surface.blit(image, (int(piece["position"].x - camera_offset[0] - image.get_width() / 2),
                                 int(piece["position"].y - camera_offset[1] - image.get_height() / 2)))

    def render_flash(self, surface):
        """Weißer Lichtblitz beim großen Knall (über das ganze Bild)"""
        if self.screen_flash <= 0:
            return
        if self._flash_surface is None or self._flash_surface.get_size() != surface.get_size():
            self._flash_surface = pygame.Surface(surface.get_size())
            self._flash_surface.fill((255, 255, 255))
        self._flash_surface.set_alpha(int(230 * self.screen_flash / self.FLASH_TIME))
        surface.blit(self._flash_surface, (0, 0))
