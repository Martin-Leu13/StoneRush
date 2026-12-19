"""
Wild Empress: die Kaiserin des Waldes und Boss von Welt 2. Sie ist eine große Waldwächterin mit
goldener Krone, langen grünen Haaren und zwei leuchtenden Blatt-Flügeln (assets/wild_empress1.png
und wild_empress2.png, erzeugt mit make_empress.py).

Martin setzt sie im Level-Editor wie Lord Slimer (Werkzeug 0): In einem Wald-Level ist der Boss
die Wild Empress (world/biome.py: "boss"). Sie ersetzt das Ziel: Ist sie besiegt, ist das Level
geschafft.

So kämpft sie (im selben Takt wie Lord Slimer):
- Kommt der Stein nah heran (config.EMPRESS_ACTIVATE_RANGE), beginnt der Kampf.
- Angriff: Sie schwebt in weiten Bögen hoch über dem Stein, umgeben von einem Wirbel aus scharfen
  Blättern. Aus ihren Blatt-Flügeln schießt sie scharfe Blätter auf den Stein (sie zielt dahin,
  wo der Stein gleich ist): aus jedem Flügel eins - ab 6 Leben einen Fächer aus drei.
  Außerdem ruft sie Waldwächter herbei (höchstens config.EMPRESS_MAX_GUARDS gleichzeitig).
  Rammen prallt am Blätterwirbel ab, Berühren kostet ein Leben.
- Dann ist sie erschöpft: Der Wirbel zerstiebt, sie sinkt neben dem Stein herab - JETZT rammen!
  (Ohne Wirbel ist sie wehrlos, Berühren tut nicht weh - aber ihre Wächter greifen weiter an.)
- Nach einem Treffer (oder wenn die Zeit um ist) ist der Wirbel wieder da, und alles geht von
  vorne los.
- Nach config.EMPRESS_HITS Treffern ist sie besiegt: Ihre Wächter zerfallen, sie steigt zitternd
  auf und leuchtet immer heller - dann zerfällt sie mit einem Lichtblitz in einen Sturm aus
  Blättern, und ihre Krone fällt zu Boden. Danach ist das Level geschafft.
- Ihre Blätter kosten ein Leben - im Dash zersplittern sie. Treffen sie einen Block, bleiben sie
  kurz darin stecken (dann tun sie nichts mehr).

Den Ablauf (Treffer, Schutz, Herunterkommen) erbt sie von Lord Slimer (entities/boss.py) - hier
steht, was bei ihr anders ist. Ihre Zahlen stehen in config.py unter EMPRESS_...
"""
import math
import random
import pygame
from entities.boss import Boss, make_glow
from entities.forest_guard import ForestGuard, LeafParticle, make_light
from sprite_manager import SpriteManager
import config
import sound_effects

WHITE = (255, 255, 255)
GLOW = (60, 255, 100)  # ihr Leuchten (sattes Grün)
GOLD = (255, 194, 14)
LIGHT_GOLD = (255, 230, 60)
LEAF_LIGHT = (60, 200, 40)
LEAF_GREEN = (0, 150, 40)
MOTE_COLORS = [(255, 230, 60), (120, 255, 60), (0, 220, 80), (255, 194, 14)]  # Lichtpünktchen

# Ihr scharfes Blatt (zeigt nach rechts, die Spitze ist T)
BLADE = """
.....eeee...
..eeLLLLLLe.
ssvvvvvvvvvT
..ffDDDDDDf.
.....ffff...
"""
BLADE_COLORS = {"e": (120, 230, 40), "L": (0, 179, 51), "v": (190, 240, 60), "T": (255, 255, 255),
                "D": (0, 135, 38), "f": (0, 100, 26), "s": (0, 80, 22)}
BLADE_SCALE = 2  # ein Blatt-Pixel = 2 x 2 Bildschirm-Pixel
BLADE_ANGLES = 32  # so viele Richtungen werden vorher gedreht


def make_blade_images():
    """Das scharfe Blatt in BLADE_ANGLES Richtungen (Bild 0 zeigt nach rechts, dann im
    Uhrzeigersinn) - klein gedreht und dann vergrößert, damit es Pixel-Art bleibt"""
    rows = BLADE.strip("\n").split("\n")
    small = pygame.Surface((len(rows[0]), len(rows)), pygame.SRCALPHA)
    for y, row in enumerate(rows):
        for x, char in enumerate(row):
            if char in BLADE_COLORS:
                small.set_at((x, y), BLADE_COLORS[char])
    images = []
    for i in range(BLADE_ANGLES):
        turned = pygame.transform.rotate(small, -360.0 * i / BLADE_ANGLES)  # pygame dreht gegen den Uhrzeiger
        images.append(pygame.transform.scale(turned, (turned.get_width() * BLADE_SCALE,
                                                      turned.get_height() * BLADE_SCALE)))
    return images


def blade_image(images, angle):
    """Bild des Blatts, das in Richtung angle (Bogenmaß, wie atan2 auf dem Bildschirm) zeigt"""
    return images[round(angle / (2 * math.pi) * BLADE_ANGLES) % BLADE_ANGLES]


def make_whirl_ring(radius):
    """Der Blätterwirbel: ein schwach leuchtender Ring (Pixel-Art, 2-fach vergrößert)"""
    r = radius / 2
    size = int(2 * r) + 3
    c = (size - 1) / 2
    image = pygame.Surface((size, size), pygame.SRCALPHA)
    for x in range(size):
        for y in range(size):
            d = math.hypot(x - c, y - c)
            if abs(d - (r - 1)) < 0.75:
                image.set_at((x, y), (*GLOW, 85))
            elif r - 4.5 < d < r - 1.6:
                image.set_at((x, y), (*GLOW, 26))
    return pygame.transform.scale(image, (size * 2, size * 2))


# ---------------------------------------------------------------- scharfe Blätter

class RazorLeaf:
    """Ein scharfes Blatt der Empress. Fliegt geradeaus (mit der Spitze voran) - kostet ein Leben,
    im Dash zersplittert es. Trifft es einen Block, bleibt es kurz darin stecken."""
    RADIUS = 7  # px: Trefferkreis (das Blatt ist 24 px lang - nur die Mitte zählt, das ist fair)
    LIFETIME = 6.0  # s
    STUCK_TIME = 0.9  # s steckt es im Block, die letzten FADE s verblasst es
    FADE = 0.35
    TIP = 9  # px von der Mitte bis zur Spitze

    _images = None
    _glow = None

    @classmethod
    def images(cls):
        if cls._images is None:
            cls._images = make_blade_images()
            cls._glow = make_glow(5, 2, GLOW, 110)
        return cls._images

    def __init__(self, x, y, vx, vy, level):
        self.position = pygame.Vector2(x, y)  # Mitte
        self.velocity = pygame.Vector2(vx, vy)
        self.level = level
        self.angle = math.atan2(vy, vx)
        self.age = 0.0
        self.is_dead = False
        self.popped = False  # zersplittert (im Dash) -> Partikel
        self.stuck = False  # steckt in einem Block (tut nichts mehr)

    def tip(self):
        return self.position + pygame.Vector2(math.cos(self.angle), math.sin(self.angle)) * self.TIP

    def update(self, delta):
        self.age += delta
        if self.stuck:
            return
        self.position += self.velocity * delta
        x, y = self.position
        level = self.level
        size = config.BLOCK_SIZE
        tip = self.tip()
        if self.age > self.LIFETIME or not (-60 < x < level.pixel_width + 60 and -60 < y < level.pixel_height + 60):
            self.is_dead = True
        elif level.is_solid_at(int(tip.x // size), int(tip.y // size)):
            self.stuck = True  # mit der Spitze im Block stecken bleiben
            self.is_dead = True  # (fliegt nicht mehr - die Empress zeigt es noch kurz)
            self.age = 0.0

    def pop(self):
        self.is_dead = True
        self.popped = True

    def get_hitbox(self):
        r = self.RADIUS
        return pygame.Rect(self.position.x - r, self.position.y - r, 2 * r, 2 * r)

    def render(self, surface, camera_offset):
        images = self.images()
        x = int(self.position.x - camera_offset[0])
        y = int(self.position.y - camera_offset[1])
        image = blade_image(images, self.angle)
        if self.stuck:
            left = self.STUCK_TIME - self.age
            if left < self.FADE:
                image = image.copy()
                image.set_alpha(max(0, int(255 * left / self.FADE)))
        else:
            glow = self._glow
            surface.blit(glow, (x - glow.get_width() // 2, y - glow.get_height() // 2))
        surface.blit(image, (x - image.get_width() // 2, y - image.get_height() // 2))


# ---------------------------------------------------------------- Empress

class WildEmpress(Boss):
    """Die Wild Empress (siehe oben). position = linke obere Ecke des Bilds; das Bild ist so breit,
    dass ihr Körper genau in der Mitte ist (beim Umdrehen wechseln nur die Flügel die Seite)."""

    CONFIG = "EMPRESS_"
    ID = "empress"
    NAME = "WILD EMPRESS"
    BAR_COLORS = ((0, 179, 51), (60, 230, 90))
    MAP_COLORS = ((0, 179, 51), GOLD)
    DROPS_SLIMES = False
    SPARK_COLORS = MOTE_COLORS
    HIT_COLORS = [WHITE, LEAF_LIGHT, GOLD]
    SHOT_SOUND = "leaf_shot"  # Rasiermesser-Blätter
    ALERT_SOUND = "boss_alert"  # der Kampf beginnt

    # Stellen in ihrem Bild (Grafik-Pixel im 34 x 33-Bild, nach links schauend - siehe make_empress.py)
    BODY = (1, 5, 16, 26)  # Körper ohne Krone und Flügel (x, y, Breite, Höhe): hier trifft das Rammen
    WING_TIPS = ((30, 8), (28, 25))  # aus diesen Flügelspitzen schießt sie (Bild 1: Flügel ausgebreitet)
    CROWN = (5, 0, 7, 4)  # die Krone (x, y, Breite, Höhe) - fällt am Ende herunter
    GEM = (8, 3)  # der rosa Edelstein der Krone (glitzert)

    WHIRL_LEAVES = 14  # so viele Blätter kreisen im Wirbel
    WHIRL_SPEED = 2.4  # Bogenmaß pro Sekunde
    WHIRL_MARGIN = 10  # px: so weit steht der Wirbel über ihren Körper hinaus
    STEER = 2.5  # sie fliegt weicher als Lord Slimer
    CHARGE_TIME = 0.4  # s vor einem Schuss leuchten die Flügelspitzen auf
    SPREAD_TIME = 0.3  # s nach einem Schuss bleiben die Flügel ausgebreitet
    FAN_ANGLE = 0.24  # Bogenmaß zwischen den Blättern eines Fächers
    SUMMON_AT = 1.2  # s nach Beginn des Angriffs ruft sie Wächter
    SUMMON_GAP = 0.4  # s zwischen zwei Wächtern
    SUMMON_GLOW = 0.6  # s leuchtet sie beim Rufen hell auf
    SUMMON_SPOTS = ((-70, 40), (70, 40), (0, 95), (-115, -10), (115, -10), (0, -95))  # px neben ihr
    BREAK_TIME = 1.8  # s besiegt: zittern, immer heller leuchten ...
    DEATH_TIME = 3.8  # ... dann zerfällt sie in Blätter; danach ist das Level geschafft
    FLASH_TIME = 0.45
    CROWN_GRAVITY = 900.0
    # Flügelschlag: so viel schneller als im Schweben (0 = Flügel unten, sie gleitet)
    FLAP = {"idle": 1.0, "attack": 1.3, "rise": 1.8, "descend": 0.0, "open": 0.45, "defeated": 3.0}

    _art = {}  # einmal gezeichnet, von allen geteilt (eigenes, nicht das von Lord Slimer)

    def __init__(self, col, row, level):
        super().__init__(col, row, level)
        art = self._load_art()
        self.body_inset = art["body_inset"]
        self.radius = art["radius"]
        self.aura = art["aura"]
        self.gem_glows = art["gem"]
        self.pad = art["pad"]
        self.guards = []  # die Waldwächter, die sie gerufen hat
        self.guards_to_summon = 0
        self.summoned_this_attack = False
        self.summon_timer = 0.0
        self.summon_glow = 0.0
        self.spread = 0.0  # > 0: Flügel ausgebreitet (sie hat gerade geschossen)
        self.next_wing = 0  # aus diesem Flügel kommt der nächste Fächer
        self.frame = 0
        self.flap_time = 0.0
        self.whirl_angle = random.uniform(0, 2 * math.pi)
        self.stuck_leaves = []  # Blätter, die in einem Block stecken
        self.mote_timer = 0.0
        self.leaf_timer = 0.0
        self.crown = None  # fällt am Ende herunter

    @classmethod
    def _load_art(cls):
        if cls._art:
            return cls._art
        scale = cls._cfg("SPRITE_SCALE")
        bx, by, bw, bh = cls.BODY
        frames = SpriteManager().get_sprite("empress_frames") or []
        if not frames:  # ohne Bilder: grünes Rechteck in Körpergröße
            image = pygame.Surface((bx + bw, by + bh), pygame.SRCALPHA)
            image.fill(LEAF_GREEN, (bx, by, bw, bh))
            frames = [image]
        width, height = frames[0].get_size()
        # Breiter machen, damit die Mitte des Körpers die Mitte des Bilds ist
        middle = bx + bw / 2
        half = math.ceil(max(middle, width - middle))
        pad = int(round(half - middle))
        left = []
        for frame in frames:
            canvas = pygame.Surface((2 * half, height), pygame.SRCALPHA)
            canvas.blit(frame, (pad, 0))
            left.append(pygame.transform.scale(canvas, (2 * half * scale, height * scale)))
        art = cls._art
        art["pad"] = pad
        # Die Grafik schaut nach LINKS - gespiegelt schaut sie nach rechts
        art["frames"] = {False: left, True: [pygame.transform.flip(f, True, False) for f in left]}
        white = {}
        for side, images in art["frames"].items():
            white[side] = []
            for image in images:
                image = image.copy()
                image.fill((255, 255, 255, 0), special_flags=pygame.BLEND_RGBA_MAX)  # weiß, gleiche Form
                white[side].append(image)
        art["white"] = white
        art["body_inset"] = ((2 * half - bw) / 2 * scale, by * scale, (height - by - bh) * scale)
        # Wirbel: um den ganzen Körper (die Bildmitte liegt etwas über der Körpermitte)
        off = abs((by + bh / 2) - height / 2) * scale
        radius = math.hypot(bw / 2, bh / 2) * scale + off + cls.WHIRL_MARGIN
        ring = make_whirl_ring(radius)
        art["bubble"] = [ring]
        art["radius"] = radius
        art["charge"] = [make_glow(r, 2, GLOW, 230) for r in range(1, 8)]
        art["aura"] = [make_light(28, scale, GLOW, strength) for strength in (0.18, 0.24, 0.3, 0.36, 0.42, 0.5, 0.64)]
        art["gem"] = [make_glow(r, 2, (255, 40, 120), 210) for r in (2, 3, 4)]
        cx, cy, cw, ch = cls.CROWN
        art["crown"] = pygame.transform.scale(frames[0].subsurface((cx, cy, cw, ch)), (cw * scale, ch * scale))
        return art

    # ------------------------------------------------------------ Abfragen

    def _bob(self):
        return math.sin(self.time * 2.2) * 4 if self.state != "defeated" else 0.0

    def _point(self, sx, sy):
        """Stelle (sx, sy) ihres Bilds in Welt-Koordinaten (Grafik-Pixel, nach links schauend)"""
        scale = self._cfg("SPRITE_SCALE")
        x = (sx + self.pad) * scale
        if self.facing_right:
            x = self.width - x
        return pygame.Vector2(self.position.x + x, self.position.y + sy * scale + self._bob())

    def wing_tip(self, wing):
        """Spitze des vorderen (0) oder hinteren (1) Flügels: hier kommen ihre Blätter heraus"""
        return self._point(*self.WING_TIPS[wing])

    def body_center(self):
        bx, by, bw, bh = self.BODY
        return self._point(bx + bw / 2, by + bh / 2)

    # ------------------------------------------------------------ Ablauf

    def update(self, delta):
        self.time += delta
        self.state_time += delta
        self.flash = max(0.0, self.flash - delta)
        self.grace = max(0.0, self.grace - delta)
        self.shake = max(0.0, self.shake - 14 * delta)
        self.screen_flash = max(0.0, self.screen_flash - delta)
        self.spread = max(0.0, self.spread - delta)
        self.summon_glow = max(0.0, self.summon_glow - delta)
        self.whirl_angle += self.WHIRL_SPEED * delta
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
            self._fly_to(self.home.x, self.home.y + math.sin(self.time * 1.5) * 8, delta, speed / 2)
            reach = self._cfg("ACTIVATE_RANGE")
            if abs(target.x - center.x) < reach and abs(target.y - center.y) < reach:
                self.active = True
                self._start_attack()
                self.shot_timer = 1.2
        elif self.state in ("attack", "rise"):
            # in weiten Bögen hoch über dem Stein (wie eine liegende Acht)
            weave_x = math.sin(self.time * 0.7) * 160
            weave_y = math.sin(self.time * 1.4) * 22
            self._fly_to(target.x + weave_x, target.y - self._cfg("HOVER_ABOVE") + weave_y, delta, speed)
            if self.state == "rise":
                if self.state_time >= self.RISE_TIME:
                    self._start_attack()
            else:
                self._shoot_when_ready(delta, player)
                if not self.summoned_this_attack and self.state_time >= self.SUMMON_AT:
                    self.summoned_this_attack = True
                    self.guards_to_summon = (self._cfg("GUARDS_PER_ATTACK")
                                             + (1 if self.health <= self.max_health // 2 else 0))
                    self.summon_timer = 0.0
                if self.state_time >= self._cfg("SHIELD_TIME"):
                    self._drop_shield(player)
        elif self.state == "descend":
            self._fly_to(*self.low_target, delta, speed * 1.4)
            if center.distance_to(self.low_target) < 8 or self.state_time > self.DESCEND_TIMEOUT:
                self._set_state("open")
        elif self.state == "open":
            x, y = self.low_target
            self._fly_to(x, y + math.sin(self.time * 3) * 3, delta, speed)
            if self.state_time >= self._cfg("OPEN_TIME"):
                self._raise_shield()
        elif self.state == "defeated":
            self._update_death(delta)

        if self.state in ("attack", "rise"):
            self._summon_guards(delta)
        if self.shielded and self.shield_anim is None and self.state != "defeated":
            self._crackle_shield(delta)  # Glitzern am Wirbel
        if not self.blown_up:
            self._shine(delta)
        self._animate(delta)

        for shot in self.shots:
            shot.update(delta)
            if shot.popped:
                self._puff(shot.position, 8, [LEAF_LIGHT, LEAF_GREEN, WHITE], speed=100)
                shot.popped = False
            elif shot.stuck:
                self.stuck_leaves.append(shot)
                self._puff(shot.tip(), 4, [(150, 120, 80), LEAF_GREEN], speed=60)
        self.shots = [shot for shot in self.shots if not shot.is_dead]
        for leaf in self.stuck_leaves:
            leaf.update(delta)
        self.stuck_leaves = [leaf for leaf in self.stuck_leaves if leaf.age < leaf.STUCK_TIME]
        for ring in self.rings:
            ring[2] += delta
        self.rings = [ring for ring in self.rings if ring[2] < ring[3]]
        self._update_crown(delta)

    def _start_attack(self):
        super()._start_attack()
        self.summoned_this_attack = False

    def _animate(self, delta):
        """Flügelschlag (beim Rufen der Wächter ganz schnell); nach einem Schuss bleiben die
        Flügel kurz ausgebreitet, beim Herabgleiten unten"""
        if self.spread > 0:
            self.frame = 0
            return
        flap = self.FLAP.get(self.state, 1.0) * (2.5 if self.summon_glow > 0 else 1.0)
        if flap <= 0:
            self.frame = 1
            return
        self.flap_time += delta * flap
        frame_time = self._cfg("FRAME_TIME")
        if self.flap_time >= frame_time:
            self.flap_time %= frame_time
            self.frame += 1

    def _shoot_when_ready(self, delta, player):
        """Scharfe Blätter aus den Flügelspitzen: aus jedem Flügel eins - ab 6 Leben ein Fächer
        aus drei, abwechselnd aus dem vorderen und dem hinteren Flügel"""
        self.shot_timer -= delta
        if self.shot_timer > 0:
            return
        lost = self.max_health - self.health
        self.shot_timer = max(0.8, self._cfg("SHOT_INTERVAL") - 0.04 * lost)
        self.spread = self.SPREAD_TIME
        speed = self._cfg("SHOT_SPEED")
        if self._two_wings():
            volleys = [(0, 1), (1, 1)]
        else:
            volleys = [(self.next_wing, 3)]
            self.next_wing = 1 - self.next_wing
        for wing, count in volleys:
            origin = self.wing_tip(wing)
            aim = self._aim_at(origin, player)
            for k in range(count):
                angle = aim + (k - (count - 1) / 2) * self.FAN_ANGLE
                self.shots.append(RazorLeaf(origin.x, origin.y, math.cos(angle) * speed,
                                            math.sin(angle) * speed, self.level))
            self._sparks(origin, 6, speed=100)

    def _charging_wings(self):
        """Welche Flügelspitzen gerade aufleuchten (gleich kommt ein Schuss)"""
        if self.state != "attack" or self.shot_timer >= self.CHARGE_TIME:
            return ()
        return (0, 1) if self._two_wings() else (self.next_wing,)

    def _two_wings(self):
        """Erste Hälfte des Kampfs: aus jedem Flügel ein Blatt - danach Fächer aus drei Blättern"""
        return self.health > self.max_health // 2

    def _summon_guards(self, delta):
        """Waldwächter rufen: Sie erscheinen in einem Wirbel aus Blättern neben ihr und jagen
        sofort los (höchstens config.EMPRESS_MAX_GUARDS gleichzeitig)"""
        self.guards = [guard for guard in self.guards if not guard.is_dead]
        self.summon_timer -= delta
        if (self.guards_to_summon <= 0 or self.summon_timer > 0
                or len(self.guards) >= self._cfg("MAX_GUARDS")):
            return
        level = self.level
        size = config.BLOCK_SIZE
        center = self.center()
        spots = self.SUMMON_SPOTS
        start = random.randrange(len(spots))
        for i in range(len(spots)):
            dx, dy = spots[(start + i) % len(spots)]
            point = center + pygame.Vector2(dx, dy)
            guard = ForestGuard(int(point.x // size), int(point.y // size), level)
            if not guard.fits_at(point):
                continue  # da ist ein Block (oder Wasser) - nächste Stelle
            guard.center.update(point)
            guard.home.update(point)
            guard.position.update(point.x - guard.width / 2, point.y - guard.height / 2)
            guard.update_bounds()
            guard.velocity.update(dx * 1.5, dy * 1.5)  # fliegt aus dem Leuchten heraus
            guard.set_particle_system(self.slime_particle_system)
            guard.wake()
            level.guards.append(guard)
            self.guards.append(guard)
            self.guards_to_summon -= 1
            self.summon_timer = self.SUMMON_GAP
            self.summon_glow = self.SUMMON_GLOW
            self.rings.append([point.x, point.y, 0.0, 0.35, 36.0, GLOW])
            self._leaf_burst(point, 10, speed=130)
            self._sparks(point, 10, speed=140)
            return
        # gerade kein Platz (sie fliegt z.B. durch Blöcke): gleich nochmal versuchen

    # ------------------------------------------------------------ Wirbel und Treffer

    def _discharge(self, count, inward=False):
        """Der Blätterwirbel zerstiebt (die Blätter fliegen nach außen davon) - oder bildet sich
        neu (Lichtfunken fliegen nach innen)"""
        c = self.center()
        self.rings.append([c.x, c.y, 0.0, 0.35, self.radius * (0.6 if inward else 1.4), GLOW])
        if self.particle_system is None:
            return
        if not inward:
            for k in range(self.WHIRL_LEAVES):
                angle = self.whirl_angle + k * 2 * math.pi / self.WHIRL_LEAVES
                v = random.uniform(140, 240)
                self._add_leaf(c.x + math.cos(angle) * self.radius, c.y + math.sin(angle) * self.radius,
                               math.cos(angle) * v - math.sin(angle) * 60, math.sin(angle) * v - 60,
                               random.uniform(1.0, 1.8))
        for i in range(count):
            angle = i / count * 2 * math.pi
            x, y = c.x + math.cos(angle) * self.radius, c.y + math.sin(angle) * self.radius
            v = random.uniform(80, 180) * (-0.6 if inward else 1.0)
            self.particle_system.spawn_particle(x, y, random.choice(self.SPARK_COLORS),
                                                vx=math.cos(angle) * v, vy=math.sin(angle) * v,
                                                lifetime=random.uniform(0.2, 0.4), size=random.uniform(1.5, 3),
                                                gravity=0.0)

    def take_hit(self, direction):
        if not super().take_hit(direction):
            return False
        self._leaf_burst(self.body_center(), 14, speed=220)
        return True

    # ------------------------------------------------------------ Besiegt

    def _start_death(self):
        self._set_state("defeated")
        self.shielded = False
        self.shield_anim = None
        self.guards_to_summon = 0
        for shot in self.shots:
            shot.pop()
        for guard in self.guards:  # ihre Wächter zerfallen mit ihr
            guard.die()
        self.guards = []
        self.explosion_timer = 0.0

    def _update_death(self, delta):
        t = self.state_time
        if not self.blown_up:
            # steigt zitternd auf und leuchtet immer heller, verliert Blätter und Lichtfunken
            progress = t / self.BREAK_TIME
            self.velocity.x *= max(0.0, 1.0 - 3.0 * delta)
            self.velocity.y += (-28 - self.velocity.y) * min(1.0, 2.5 * delta)
            self.position += self.velocity * delta
            self.shake = max(self.shake, 1.0 + 2.5 * progress)
            self.explosion_timer -= delta
            if self.explosion_timer <= 0:
                self.explosion_timer = random.uniform(0.06, 0.13)
                box = self.get_hitbox()
                point = pygame.Vector2(random.uniform(box.left, box.right), random.uniform(box.top, box.bottom))
                self._leaf_burst(point, 3, speed=150)
                self._sparks(point, 6, speed=170)
                if random.random() < 0.4:
                    self.rings.append([point.x, point.y, 0.0, 0.3, random.uniform(16, 30), LIGHT_GOLD])
                    sound_effects.play("guard_poof", volume=0.3, limit=2)
            if t >= self.BREAK_TIME:
                self._dissolve()
        if t >= self.DEATH_TIME:
            self.finished = True

    def _dissolve(self):
        """Lichtblitz - sie zerfällt in einen Sturm aus Blättern, die Krone fällt herunter"""
        self.blown_up = True
        c = self.body_center()
        self.screen_flash = self.FLASH_TIME
        self.shake = 10
        sound_effects.play("guard_poof", volume=0.9)
        sound_effects.play("blast", volume=0.4)
        self.rings.append([c.x, c.y, 0.0, 0.8, 340.0, (120, 255, 80)])
        self.rings.append([c.x, c.y, 0.0, 0.55, 180.0, GLOW])
        self.rings.append([c.x, c.y, 0.0, 0.4, 90.0, GOLD])
        box = self.get_hitbox()
        if self.particle_system is not None:
            for _ in range(60):
                x, y = random.uniform(box.left, box.right), random.uniform(box.top, box.bottom)
                away = pygame.Vector2(x, y) - c
                away = away.normalize() if away.length() > 1 else pygame.Vector2(0, -1)
                v = random.uniform(120, 420)
                self._add_leaf(x, y, away.x * v, away.y * v - 120, random.uniform(1.6, 2.8))
        self._sparks(c, 40, speed=400)
        self._puff(c, 30, [WHITE, LIGHT_GOLD, LEAF_LIGHT], speed=260)
        cx, cy, cw, ch = self.CROWN
        image = self._art["crown"]
        if self.facing_right:
            image = pygame.transform.flip(image, True, False)
        self.crown = {"image": image, "position": self._point(cx + cw / 2, cy + ch / 2),
                      "velocity": pygame.Vector2(random.uniform(-60, 60), -480),
                      "angle": 0.0, "spin": random.choice((-1, 1)) * random.uniform(200, 320), "landed": False}

    def _update_crown(self, delta):
        """Die Krone fliegt hoch, dreht sich und bleibt auf dem Boden liegen"""
        crown = self.crown
        if crown is None or crown["landed"]:
            return
        crown["velocity"].y += self.CROWN_GRAVITY * delta
        crown["position"] += crown["velocity"] * delta
        crown["angle"] += crown["spin"] * delta
        size = config.BLOCK_SIZE
        half = crown["image"].get_height() / 2
        bottom = crown["position"].y + half
        col, row = int(crown["position"].x // size), int(bottom // size)
        if crown["velocity"].y > 0 and self.level.is_solid_at(col, row):
            crown["position"].y = row * size - half
            crown["angle"] = 0.0
            crown["landed"] = True
            self._sparks(crown["position"], 12, speed=120)
        elif crown["position"].y > self.level.pixel_height + 100:
            self.crown = None

    # ------------------------------------------------------------ Partikel

    def _add_leaf(self, x, y, vx, vy, lifetime):
        """Ein Blatt, das langsam zu Boden segelt (wie bei den Waldwächtern)"""
        particles = self.particle_system
        if particles is not None:
            particles.add(LeafParticle(self.level, x, y, vx, vy, lifetime))

    def _leaf_burst(self, position, count, speed):
        for _ in range(count):
            angle = random.uniform(0, 2 * math.pi)
            v = random.uniform(0.3, 1.0) * speed
            self._add_leaf(position.x + random.uniform(-6, 6), position.y + random.uniform(-6, 6),
                           math.cos(angle) * v, math.sin(angle) * v - 60, random.uniform(0.9, 1.7))

    def _shine(self, delta):
        """Sie leuchtet: Lichtpünktchen steigen um sie herum auf, und von ihren Flügeln fallen
        ab und zu Blätter (erschöpft: weniger Licht, mehr Blätter)"""
        if self.particle_system is None:
            return
        tired = self.state in ("descend", "open")
        self.mote_timer -= delta
        if self.mote_timer <= 0:
            self.mote_timer = random.uniform(0.12, 0.25) if tired else random.uniform(0.04, 0.09)
            if self.state == "defeated":
                self.mote_timer *= 0.4
            box = self.get_hitbox().inflate(40, 30)
            self.particle_system.spawn_particle(random.uniform(box.left, box.right), random.uniform(box.top, box.bottom),
                                                random.choice(MOTE_COLORS), vx=random.uniform(-12, 12),
                                                vy=random.uniform(-45, -15), lifetime=random.uniform(0.6, 1.1),
                                                size=random.uniform(1.2, 2.2), gravity=-10.0)
        self.leaf_timer -= delta
        if self.leaf_timer <= 0:
            self.leaf_timer = random.uniform(0.2, 0.35) if tired else random.uniform(0.35, 0.7)
            tip = self.wing_tip(random.randrange(2))
            middle = self.body_center()
            point = middle + (tip - middle) * random.uniform(0.4, 0.9)  # irgendwo auf dem Flügel
            self._add_leaf(point.x, point.y, -self.velocity.x * 0.15 + random.uniform(-25, 25),
                           -self.velocity.y * 0.1 + random.uniform(-20, 5), random.uniform(1.2, 2.0))

    # ------------------------------------------------------------ Zeichnen

    def render(self, surface, camera_offset):
        if self.finished or self.blown_up:
            return
        x = self.position.x - camera_offset[0]
        y = self.position.y - camera_offset[1] + self._bob()
        body = self.body_center() - pygame.Vector2(camera_offset)
        frame = self.frame % len(self.frames[False])
        if self.state == "defeated":
            progress = min(1.0, self.state_time / self.BREAK_TIME)
            self._render_aura(surface, body, len(self.aura) - 1)
            blink = math.sin(self.state_time * (10 + 40 * progress)) > 0.5 - progress  # immer öfter weiß
            image = (self.white if blink else self.frames)[self.facing_right][frame]
            tilt = math.sin(self.state_time * 15) * (3 + 8 * progress)  # zittert
            image = pygame.transform.rotate(image, tilt)
            cx, cy = x + self.width / 2, y + self.height / 2
            surface.blit(image, (int(cx - image.get_width() / 2), int(cy - image.get_height() / 2)))
            return
        if self.flash <= 0:
            pulse = (math.sin(self.time * 2.2) + 1) / 2
            if self.summon_glow > 0:
                level = len(self.aura) - 1
            elif self.state in ("descend", "open"):
                level = int(pulse * 2)  # erschöpft: schwaches Leuchten
            else:
                level = 2 + int(pulse * (len(self.aura) - 4))
            self._render_aura(surface, body, level)
        images = self.white if self.flash > 0 else self.frames
        surface.blit(images[self.facing_right][frame], (int(x), int(y)))
        if self.flash <= 0:
            self._render_sparkles(surface, camera_offset)
        self._render_whirl(surface, x + self.width / 2, y + self.height / 2)

    def _render_aura(self, surface, body, level):
        """Ihr Leuchten: hellt alles um sie herum auf (Licht wird dazugezählt)"""
        aura = self.aura[max(0, min(len(self.aura) - 1, level))]
        surface.blit(aura, (int(body.x - aura.get_width() / 2), int(body.y - aura.get_height() / 2)),
                     special_flags=pygame.BLEND_RGB_ADD)

    def _render_sparkles(self, surface, camera_offset):
        """Der Edelstein glitzert, und vor einem Schuss leuchten die Flügelspitzen auf"""
        glows = self.gem_glows
        glow = glows[int((math.sin(self.time * 5) + 1) / 2 * (len(glows) - 0.01))]
        gem = self._point(self.GEM[0] + 0.5, self.GEM[1] + 0.5)
        surface.blit(glow, (int(gem.x - camera_offset[0] - glow.get_width() / 2),
                            int(gem.y - camera_offset[1] - glow.get_height() / 2)))
        wings = self._charging_wings()
        if not wings:
            return
        size = 1 + int((1 - self.shot_timer / self.CHARGE_TIME) * (len(self.charge_glows) - 2))
        glow = self.charge_glows[min(size, len(self.charge_glows) - 1)]
        for wing in wings:
            tip = self.wing_tip(wing)
            surface.blit(glow, (int(tip.x - camera_offset[0] - glow.get_width() / 2),
                                int(tip.y - camera_offset[1] - glow.get_height() / 2)))

    def _render_whirl(self, surface, cx, cy):
        """Der Blätterwirbel: ein leuchtender Ring, auf dem ihre scharfen Blätter kreisen"""
        grow, alpha = 1.0, 255
        if self.shield_anim is not None:
            kind, t = self.shield_anim
            progress = t / self.SHIELD_ANIM
            if kind == "pop":
                return  # die Blätter fliegen gerade als Partikel davon
            grow = 1.8 - 0.8 * progress  # bildet sich: die Blätter kreisen von außen herein
            alpha = int(255 * progress)
        elif not self.shielded:
            return
        ring = self.bubble[0]
        if grow != 1.0 or alpha < 255:
            size = int(ring.get_width() * grow)
            ring = pygame.transform.scale(ring, (size, size))
            ring.set_alpha(alpha)
        surface.blit(ring, (int(cx - ring.get_width() / 2), int(cy - ring.get_height() / 2)))
        images = RazorLeaf.images()
        for k in range(self.WHIRL_LEAVES):
            angle = self.whirl_angle + k * 2 * math.pi / self.WHIRL_LEAVES
            r = (self.radius - 4 + math.sin(self.time * 3 + k) * 3) * grow
            image = blade_image(images, angle + math.pi / 2)  # mit der Spitze in Flugrichtung
            if alpha < 255:
                image = image.copy()
                image.set_alpha(alpha)
            surface.blit(image, (int(cx + math.cos(angle) * r - image.get_width() / 2),
                                 int(cy + math.sin(angle) * r - image.get_height() / 2)))

    def render_shots(self, surface, camera_offset):
        """Vor allem anderen: steckende Blätter, Ringe, fliegende Blätter, die Krone"""
        for leaf in self.stuck_leaves:
            leaf.render(surface, camera_offset)
        super().render_shots(surface, camera_offset)
        crown = self.crown
        if crown is not None:
            image = crown["image"]
            if crown["angle"]:
                image = pygame.transform.rotate(image, crown["angle"])
            surface.blit(image, (int(crown["position"].x - camera_offset[0] - image.get_width() / 2),
                                 int(crown["position"].y - camera_offset[1] - image.get_height() / 2)))
