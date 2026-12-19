"""
SUPER CRYSTAL, der Boss der Zauberberge (Welt 5, assets/super_crystal.png): ein großer Kristallkegel
in Pastell (rosa, pfirsich, gelb). Martin setzt ihn im Level-Editor (Werkzeug C) wie die anderen
Bosse; in einem Level der Zauberberge ist er der Boss (world/biome.py: "boss"). Er ersetzt das Ziel:
Ist er besiegt, ist das Level geschafft.

Er glänzt wie ein echter Kristall:
- Immer wieder wandert ein heller Lichtstreifen schräg über ihn, und an seiner Spitze blitzt dabei
  ein Stern auf.
- Auf seinen Flächen funkeln ständig kleine Sterne auf und vergehen wieder.
- Um ihn herum schimmert ein weiches Licht in langsam wechselnden Regenbogen-Farben.
- Seine Kanten links fangen das Licht (sie sind heller).

So kämpft er (im selben Takt wie die Mumien-Sphere, siehe entities/mummified_sphere.py):
- Kommt der Stein nah heran (config.SUPER_CRYSTAL_ACTIVATE_RANGE), beginnt der Kampf.
- Angriff: Er schwebt hoch über dem Stein hin und her, in einem rosa Kristall-Schutzfeld.
- Kristall-Salven: Sein Herz leuchtet auf, dann schießt er einen Fächer aus Kristallsplittern auf
  den Stein (er zielt dahin, wo der Stein gleich ist) - drei, ab halber Kraft fünf. Ein Splitter
  kostet ein Leben, im Dash zerplatzt er. An Blöcken zerspringt er in Glitzer.
- Kristall-Stern (config.SUPER_CRYSTAL_NOVA_AT): Er funkelt hell auf und schießt langsamere
  Splitter in alle Richtungen.
- Killer Crystals beschwören (config.SUPER_CRYSTAL_SUMMON_AT): Links und rechts vom Stein öffnet sich
  in der Luft ein funkelndes Kristall-Tor - dann fliegt ein Killer Crystal heraus
  (entities/killer_crystal.py, höchstens config.SUPER_CRYSTAL_MAX_CRYSTALS gleichzeitig).
- Rammen prallt am Schutzfeld ab, Berühren kostet ein Leben (es funkelt).
- Dann legt er das Schutzfeld ab und kommt neben dem Stein herunter: JETZT rammen!
- Nach config.SUPER_CRYSTAL_HITS Treffern ist er besiegt: Er wackelt, Risse leuchten auf - dann
  zerspringt er mit einem Knall in glitzernde Splitter. Seine Killer Crystals zerspringen mit.
Seine Zahlen stehen in config.py unter SUPER_CRYSTAL_...
"""
import math
import random
import pygame
from entities.boss import Boss, BossShot, make_bubble_frames, make_glow
from entities.killer_crystal import (KillerCrystal, pixel_art, make_shine_frames, white_copy, glitter_burst,
                                     add_particle, CrystalGlitter, load_art as crystal_art, outlined,
                                     PINK, PEACH, YELLOW, CORAL, WHITE, COLORS, OUTLINE)
from sprite_manager import SpriteManager
from systems.effects import make_glow as soft_glow
import config
import sound_effects

PALE = (255, 236, 246)  # fast weiß, ein Hauch rosa (Sterne, Blitze)
BRIGHT_PINK = (255, 120, 180)
SPARKS = [WHITE, PALE, PINK, PEACH, YELLOW]
# Regenbogen-Schimmer um ihn herum (wird zum Bild dazugezählt - daher eher dunkel)
PRISM = [(255, 110, 170), (255, 160, 110), (240, 220, 90), (120, 230, 160), (110, 190, 255), (190, 130, 255)]
PRISM_STEPS = 24  # so viele Farben werden vorbereitet (fließende Übergänge)
PRISM_STRENGTH = 0.5
CRYSTAL_BUBBLE = {"hot": WHITE, "mid": PALE, "rim": (250, 150, 195), "ring": (240, 120, 175),
                  "fill": (255, 170, 215), "halo": (255, 150, 200), "branch": (255, 228, 180)}
STAR_PIXEL = 3  # ein Stern-Pixel ist so groß (wie ein Pixel des Kristalls)
STAR_SHAPES = [  # W = weiß, P = fast weiß, D = rosa (ein Stern wächst und schrumpft durch diese Bilder)
    "W",
    ".P.\nPWP\n.P.",
    "..P..\n..P..\nPPWPP\n..P..\n..P..",
    "...P...\n.D.P.D.\n...P...\nPPPWPPP\n...P...\n.D.P.D.\n...P...",
]
STAR_COLORS = {"W": WHITE, "P": PALE, "D": (255, 200, 225)}


def _make_stars(pixel=STAR_PIXEL):
    images = []
    for shape in STAR_SHAPES:
        rows = shape.split("\n")
        image = pygame.Surface((len(rows[0]) * pixel, len(rows) * pixel), pygame.SRCALPHA)
        for y, row in enumerate(rows):
            for x, char in enumerate(row):
                if char in STAR_COLORS:
                    image.fill(STAR_COLORS[char], (x * pixel, y * pixel, pixel, pixel))
        images.append(image)
    return images


def _outline_layer(small, scale, color=OUTLINE):
    """Nur der dunkle Rand um den Kristall: ein Grafik-Pixel breit (links, rechts, oben, unten daneben) -
    ringsum ein Grafik-Pixel größer als der Kristall"""
    w, h = small.get_size()
    filled = {(x, y) for x in range(w) for y in range(h) if small.get_at((x, y)).a}
    layer = pygame.Surface((w + 2, h + 2), pygame.SRCALPHA)
    for x, y in filled:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if (x + dx, y + dy) not in filled:
                layer.set_at((x + dx + 1, y + dy + 1), (*color, 255))
    return pygame.transform.scale(layer, ((w + 2) * scale, (h + 2) * scale))


def _fallback_small():
    """Ohne super_crystal.png: ein Kegel mit schrägen Streifen"""
    w, h = 28, 41
    image = pygame.Surface((w, h), pygame.SRCALPHA)
    for y in range(h - 4):
        half = 1 + y * 13 // (h - 5)
        for x in range(w // 2 - half, w // 2 + half):
            image.set_at((x, y), (PEACH if (x + y) // 4 % 2 else PINK) + (255,))
    return image


# ---------------------------------------------------------------- Kristallsplitter

class CrystalShard(BossShot):
    """Ein Kristallsplitter: fliegt mit der Spitze voraus, leuchtet rosa und zieht Glitzer hinter
    sich her (das macht der Boss - die Splitter haben keine Partikel)"""
    RADIUS = 8
    LIFETIME = 6.0
    SCALE = 2  # der kleine Kristall (crystal.png) doppelt so groß
    ANGLES = 36

    _images = {}
    _glow = None

    @classmethod
    def image(cls, index):
        image = cls._images.get(index)
        if image is None:
            small = crystal_art()["small"]
            w, h = small.get_size()
            big = pygame.transform.scale(small, (w * cls.SCALE, h * cls.SCALE))
            image = outlined(pygame.transform.rotate(big, index * 360.0 / cls.ANGLES - 90.0))  # (mit dunklem Rand)
            cls._images[index] = image
        return image

    @classmethod
    def glow(cls):
        if cls._glow is None:
            cls._glow = make_glow(8, 2, (255, 170, 215), 150)
        return cls._glow

    def render(self, surface, camera_offset):
        x = int(self.position.x - camera_offset[0])
        y = int(self.position.y - camera_offset[1])
        glow = self.glow()
        surface.blit(glow, (x - glow.get_width() // 2, y - glow.get_height() // 2))
        angle = math.degrees(math.atan2(-self.velocity.y, self.velocity.x))
        image = self.image(int(round(angle / (360.0 / self.ANGLES))) % self.ANGLES)
        surface.blit(image, (x - image.get_width() // 2, y - image.get_height() // 2))


# ---------------------------------------------------------------- Boss

class SuperCrystal(Boss):
    """Der Super Crystal (siehe oben). position = linke obere Ecke des Bilds."""

    CONFIG = "SUPER_CRYSTAL_"
    ID = "crystal"
    NAME = "SUPER CRYSTAL"
    BAR_COLORS = (BRIGHT_PINK, (255, 214, 232))
    MAP_COLORS = (PINK, YELLOW)
    DROPS_SLIMES = False  # (er beschwört Killer Crystals, keine Schleime)
    SHOT_CLASS = CrystalShard
    SHOT_SOUND = "crystal_shot"  # Splitter
    ALERT_SOUND = "boss_alert"  # der Kampf beginnt
    HIT_SOUND = "crystal_shatter"  # gerammt: Glas klirrt
    SPARK_COLORS = SPARKS
    HIT_COLORS = [WHITE, YELLOW, PINK]
    EXPLOSION_COLORS = [WHITE, PALE, PINK, PEACH, YELLOW, CORAL]
    BOOM_RING = (255, 200, 225)
    BLAST_RINGS = (WHITE, BRIGHT_PINK)
    INSET_X = 3  # Grafik-Pixel: der Kegel ist unten breit, oben spitz ...
    INSET_TOP = 6  # ... die dünne Spitze gehört nicht zum Körper
    INSET_BOTTOM = 1
    HEART = (14, 27)  # Grafik-Pixel: sein Herz (hier kommen die Splitter heraus, es leuchtet vorher auf)
    BUBBLE_MARGIN = 10
    STEER = 2.6
    DESCEND_TIMEOUT = 3.0
    CAST_GLOW = 0.8  # s funkelt er beim Beschwören und vor dem Kristall-Stern
    FAN_SPREAD = 0.2  # rad zwischen zwei Splittern eines Fächers
    SHINE_EVERY = (1.0, 1.8)  # s zwischen zwei Lichtstreifen
    SHINE_TIME = 0.6  # s: so lange wandert ein Lichtstreifen über ihn
    SHINE_FRAMES = 12
    TWINKLE_EVERY = (0.08, 0.22)  # s zwischen zwei funkelnden Sternen
    TWINKLE_TIME = (0.35, 0.6)  # s: so lange funkelt ein Stern
    PRISM_SPEED = 3.0  # Farben pro Sekunde im Regenbogen-Schimmer
    BREAK_TIME = 1.8
    DEATH_TIME = 3.8

    _art = {}  # einmal gezeichnet, von allen geteilt

    def __init__(self, col, row, level):
        super().__init__(col, row, level)
        art = self._load_art()
        self.base = art["frames"][False][0]
        self.crystals = []  # die Killer Crystals, die er beschworen hat
        self.portals = []  # Kristall-Tore in der Luft: {"x", "y", "time"}
        self.summoned = False  # in diesem Angriff schon beschworen?
        self.nova_done = False  # ... und schon den Kristall-Stern geschossen?
        self.charge = None  # Zeit bis zum nächsten Fächer (sein Herz leuchtet auf) - None: lädt nicht
        self.nova = None  # Zeit bis zum Kristall-Stern - None: kommt gerade keiner
        self.busy = 0.0  # solange er beschwört oder den Stern lädt, schießt er keine Fächer
        self.cast_glow = 0.0
        self.shine = None  # wandert gerade ein Lichtstreifen über ihn? (Zeit seit Beginn)
        self.shine_timer = random.uniform(*self.SHINE_EVERY)
        self.twinkles = []  # funkelnde Sterne: [x, y (Grafik-Pixel), Alter, Dauer]
        self.twinkle_timer = 0.0
        self._probe = None

    @classmethod
    def _load_art(cls):
        if cls._art:
            return cls._art
        scale = int(cls._cfg("SPRITE_SCALE"))
        source = SpriteManager().get_sprite("super_crystal")
        small = pixel_art(source) if source is not None else _fallback_small()
        w, h = small.get_size()
        lit = small.copy()
        for x in range(w):  # die Kanten links fangen das Licht
            for y in range(h):
                color = small.get_at((x, y))
                if color.a and (x == 0 or small.get_at((x - 1, y)).a == 0):
                    lit.set_at((x, y), tuple((c + 255) // 2 for c in color[:3]) + (255,))
        size = (w * scale, h * scale)
        base = pygame.transform.scale(lit, size)
        art = cls._art
        art["small"] = small
        art["pixels"] = [(x, y) for x in range(w) for y in range(h) if small.get_at((x, y)).a]
        art["frames"] = {False: [base], True: [base]}
        white = white_copy(base)
        art["white"] = {False: [white], True: [white]}
        # Mit dunklem Rand (wie der Killer Crystal) - so zeichnet ihn das Spiel: ringsum scale px größer
        outline = _outline_layer(small, scale)
        art["framed"] = outline.copy()
        art["framed"].blit(base, (scale, scale))
        art["framed_white"] = outline.copy()
        art["framed_white"].blit(white, (scale, scale))
        art["preview"] = [art["framed"]]  # (die Editoren zeigen ihn auch mit Rand)
        art["bubble"] = make_bubble_frames(int(max(size) + 2 * cls.BUBBLE_MARGIN), 2, palette=CRYSTAL_BUBBLE)
        art["charge"] = [make_glow(radius, 2, PALE, 230) for radius in range(2, 10)]
        art["shine"] = make_shine_frames(small, scale, cls.SHINE_FRAMES, width=4.0, strength=0.8)
        art["stars"] = _make_stars()
        glow = soft_glow((int(size[0] * 2.0), int(size[1] * 1.6)), (255, 255, 255))  # einmal weiß gerechnet ...
        prism = []
        for i in range(PRISM_STEPS):  # Regenbogen: fließend von einer Farbe zur nächsten
            t = i * len(PRISM) / PRISM_STEPS
            a, b = PRISM[int(t) % len(PRISM)], PRISM[(int(t) + 1) % len(PRISM)]
            f = t - int(t)
            color = tuple(int((ca + (cb - ca) * f) * PRISM_STRENGTH) for ca, cb in zip(a, b))
            tinted = glow.copy()
            tinted.fill(color, special_flags=pygame.BLEND_RGB_MULT)  # ... dann nur eingefärbt (schnell)
            prism.append(tinted)
        art["prism"] = prism
        return art

    # ------------------------------------------------------------ Abfragen

    def _bob(self):
        return math.sin(self.time * 1.8) * 4 if self.state != "defeated" else 0.0

    def heart(self):
        """Sein Herz (Welt-Koordinaten): hier kommen die Splitter heraus"""
        scale = self._cfg("SPRITE_SCALE")
        return pygame.Vector2(self.position.x + (self.HEART[0] + 0.5) * scale,
                              self.position.y + (self.HEART[1] + 0.5) * scale + self._bob())

    def chest(self):
        return self.heart()

    # ------------------------------------------------------------ Ablauf

    def update(self, delta):
        self.time += delta
        self.state_time += delta
        self.flash = max(0.0, self.flash - delta)
        self.grace = max(0.0, self.grace - delta)
        self.shake = max(0.0, self.shake - 14 * delta)
        self.screen_flash = max(0.0, self.screen_flash - delta)
        self.cast_glow = max(0.0, self.cast_glow - delta)
        self.busy = max(0.0, self.busy - delta)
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
            weave = math.sin(self.time * 0.75) * 170  # hoch über dem Stein hin und her
            self._fly_to(target.x + weave, target.y - self._cfg("HOVER_ABOVE"), delta, speed)
            if self.state == "rise":
                if self.state_time >= self.RISE_TIME:
                    self._start_attack()
            else:
                if not self.summoned and self.state_time >= self._cfg("SUMMON_AT"):
                    self.summoned = True
                    self._start_summon(player)
                if not self.nova_done and self.state_time >= self._cfg("NOVA_AT"):
                    self.nova_done = True
                    self._start_nova()
                self._update_nova(delta)
                self._update_volley(delta, player)
                if self.state_time >= self._cfg("SHIELD_TIME") and self.charge is None and self.nova is None:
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

        self.crystals = [crystal for crystal in self.crystals if not crystal.is_dead]
        self._update_portals(delta)
        self._update_shine(delta)
        self._update_twinkles(delta)
        if self.shielded and self.shield_anim is None and self.state != "defeated":
            self._crackle_shield(delta)
        for shot in self.shots:
            shot.update(delta)
            if shot.popped:
                glitter_burst(self.particle_system, shot.position, 10, 110)
                self._puff(shot.position, 6, COLORS, speed=100)
                shot.popped = False
            elif not shot.is_dead and self.particle_system is not None and random.random() < delta * 28:
                back = shot.position - shot.velocity.normalize() * 8 if shot.velocity.length() > 1 else shot.position
                add_particle(self.particle_system, CrystalGlitter(back.x, back.y, random.uniform(-20, 20),
                                                                  random.uniform(-20, 10), random.uniform(0.35, 0.7)))
        self.shots = [shot for shot in self.shots if not shot.is_dead]
        for ring in self.rings:
            ring[2] += delta
        self.rings = [ring for ring in self.rings if ring[2] < ring[3]]

    def _start_attack(self):
        super()._start_attack()
        self.summoned = self.nova_done = False
        self.charge = None
        self.nova = None

    # ------------------------------------------------------------ Kristall-Salven

    def _update_volley(self, delta, player):
        """Sein Herz leuchtet auf, dann schießt er einen Fächer aus Splittern"""
        if self.charge is not None:
            self.charge -= delta
            if self.charge <= 0:
                self.charge = None
                self._fire_fan(player)
            return
        if self.busy > 0:
            return  # (während er beschwört oder den Stern lädt, nicht)
        self.shot_timer -= delta
        if self.shot_timer <= 0:
            self.charge = self._cfg("SHOT_CHARGE")

    def _fire_fan(self, player):
        lost = self.max_health - self.health
        self.shot_timer = max(0.8, self._cfg("SHOT_INTERVAL") - 0.07 * lost)
        count = 3 if self.health > self.max_health // 2 else 5
        origin = self.heart()
        aim = self._aim_at(origin, player)
        speed = self._cfg("SHOT_SPEED")
        for k in range(count):
            angle = aim + (k - (count - 1) / 2) * self.FAN_SPREAD
            self.shots.append(CrystalShard(origin.x, origin.y, math.cos(angle) * speed, math.sin(angle) * speed,
                                           self.level))
        self._sparks(origin, 10, speed=150)
        glitter_burst(self.particle_system, origin, 8, 120)
        self.rings.append([origin.x, origin.y, 0.0, 0.25, 26.0, PALE])

    def _start_nova(self):
        """Kristall-Stern ankündigen: Er funkelt hell auf ..."""
        warn = self._cfg("NOVA_WARN")
        self.nova = warn
        sound_effects.play("nova", volume=0.5)
        self.busy = max(self.busy, warn + 0.4)
        self.cast_glow = max(self.cast_glow, warn)
        for _ in range(6):
            self._add_twinkle()

    def _update_nova(self, delta):
        """... und schießt dann Splitter in alle Richtungen"""
        if self.nova is None:
            return
        self.nova -= delta
        if self.nova > 0:
            return
        self.nova = None
        count = self._cfg("NOVA_SHOTS") + (4 if self.health <= self.max_health // 2 else 0)
        speed = self._cfg("NOVA_SPEED")
        origin = self.heart()
        turn = random.uniform(0, 2 * math.pi)
        for k in range(count):
            angle = turn + k * 2 * math.pi / count
            self.shots.append(CrystalShard(origin.x, origin.y, math.cos(angle) * speed, math.sin(angle) * speed,
                                           self.level))
        self.shake = max(self.shake, 4)
        self.rings.append([origin.x, origin.y, 0.0, 0.45, 140.0, PALE])
        self.rings.append([origin.x, origin.y, 0.0, 0.3, 80.0, BRIGHT_PINK])
        glitter_burst(self.particle_system, origin, 24, 200)

    # ------------------------------------------------------------ Killer Crystals beschwören

    def _probe_crystal(self):
        if self._probe is None:
            self._probe = KillerCrystal(0, 0, self.level)
        return self._probe

    def _start_summon(self, player):
        """Kristall-Tore in der Luft links und rechts vom Stein - gleich fliegt dort ein Killer Crystal heraus"""
        count = self._cfg("SUMMON_CRYSTALS") + (1 if self.health <= self.max_health // 2 else 0)
        count = min(count, self._cfg("MAX_CRYSTALS") - len(self.crystals) - len(self.portals))
        if count <= 0:
            return
        spots = self._summon_spots(player, count)
        for x, y in spots:
            self.portals.append({"x": x, "y": y, "time": 0.0})
        if spots:
            self.cast_glow = max(self.cast_glow, self.CAST_GLOW)
            self.busy = max(self.busy, self._cfg("SUMMON_WARN"))
            self._sparks(self.heart(), 14, speed=170)

    def _summon_spots(self, player, count):
        """Stellen in der Luft neben dem Stein (abwechselnd links und rechts, nicht in Blöcken, nicht
        im Wasser, nicht in anderen Gegnern): [(x, y)] - die Mitte der Killer Crystals"""
        size = config.BLOCK_SIZE
        level = self.level
        probe = self._probe_crystal()
        px = player.position.x + player.width / 2
        py = player.position.y + player.height / 2
        first = random.choice((-1, 1))
        spots = []
        for dx in (4, 5, 3, 6, 7):
            for side in (first, -first):
                for dy in (-2, -3, -1, -4, 0):
                    if len(spots) >= count:
                        return spots
                    point = pygame.Vector2(px + side * dx * size, py + dy * size)
                    if not (size <= point.x <= level.pixel_width - size and size <= point.y <= level.pixel_height - size):
                        continue
                    if any(point.distance_to(other) < 2.5 * size for other in spots):
                        continue
                    if not probe.fits_at(point):
                        continue
                    spots.append(point)
                    break  # in dieser Spalte nur eines
        return spots

    def _update_portals(self, delta):
        warn = self._cfg("SUMMON_WARN")
        for portal in self.portals:
            portal["time"] += delta
            if self.particle_system is not None and random.random() < delta * 30:
                angle = random.uniform(0, 2 * math.pi)
                r = 16 + 6 * min(1.0, portal["time"] / warn)
                add_particle(self.particle_system, CrystalGlitter(
                    portal["x"] + math.cos(angle) * r, portal["y"] + math.sin(angle) * r,
                    -math.cos(angle) * 40, -math.sin(angle) * 40, random.uniform(0.3, 0.6)))
            if portal["time"] >= warn:
                self._spawn_crystal(portal)
        self.portals = [portal for portal in self.portals if portal["time"] < warn]

    def _spawn_crystal(self, portal):
        """Der Killer Crystal fliegt aus dem Tor (ist dort gerade kein Platz, zerfällt das Tor nur)"""
        level = self.level
        size = config.BLOCK_SIZE
        point = pygame.Vector2(portal["x"], portal["y"])
        glitter_burst(self.particle_system, point, 16, 150)
        if self.state == "defeated" or len(self.crystals) >= self._cfg("MAX_CRYSTALS"):
            return
        crystal = KillerCrystal(int(point.x // size), int(point.y // size), level)
        if not crystal.fits_at(point):
            return
        crystal.center.update(point)
        crystal.home.update(point)
        crystal.position.update(point.x - crystal.width / 2, point.y - crystal.height / 2)
        crystal.update_bounds()
        player = level.get_player()
        to = pygame.Vector2(player.position.x + player.width / 2, player.position.y + player.height / 2) - point
        if to.length() > 1:
            crystal.angle = math.degrees(math.atan2(-to.y, to.x))  # zeigt gleich auf den Stein
        crystal.set_particle_system(self.slime_particle_system)
        crystal.wake()
        level.guards.append(crystal)
        self.crystals.append(crystal)
        self.rings.append([point.x, point.y, 0.0, 0.3, 34.0, PALE])

    # ------------------------------------------------------------ Schutzfeld / Besiegt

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
                if level.is_solid_at(col, row) and not any(level.is_solid_at(col, r) for r in range(row - 5, row)):
                    return x, self._center_above(row * size)
        return super()._low_spot(player)

    def _discharge(self, count, inward=False):
        """Das Schutzfeld zerspringt (ablegen) oder baut sich auf: Glitzer am ganzen Rand"""
        c = self.center()
        self.rings.append([c.x, c.y, 0.0, 0.3, self.radius * (0.6 if inward else 1.3), BRIGHT_PINK])
        if self.particle_system is None:
            return
        for i in range(count):
            angle = i / count * 2 * math.pi
            x, y = c.x + math.cos(angle) * self.radius, c.y + math.sin(angle) * self.radius
            v = random.uniform(80, 180) * (-0.6 if inward else 1.0)
            add_particle(self.particle_system, CrystalGlitter(x, y, math.cos(angle) * v, math.sin(angle) * v,
                                                              random.uniform(0.4, 0.8)))

    def take_hit(self, direction):
        hit = super().take_hit(direction)
        if hit:
            glitter_burst(self.particle_system, self.center(), 20, 200)
            for _ in range(5):
                self._add_twinkle()
        return hit

    def _start_death(self):
        crystals, self.crystals = self.crystals, []
        super()._start_death()
        for crystal in crystals:  # seine Killer Crystals zerspringen mit ihm
            if not crystal.is_dead:
                crystal.die()
        self.portals = []
        self.charge = None
        self.nova = None

    def _blow_up(self):
        super()._blow_up()
        sound_effects.play("crystal_shatter", volume=0.8)
        glitter_burst(self.particle_system, self.center(), 70, 330, lifetime=(0.8, 1.8))

    def _make_debris(self):
        """Er zerspringt in Stücke (die fliegen in alle Richtungen davon) - mit Rand"""
        image = self._art["framed"]
        border = self._cfg("SPRITE_SCALE")
        width, height = image.get_size()
        columns, rows = 3, 4
        w, h = width // columns, height // rows
        middle = pygame.Vector2(width / 2, height / 2)
        debris = []
        for i in range(columns):
            for j in range(rows):
                rect = pygame.Rect(i * w, j * h, w if i < columns - 1 else width - i * w,
                                   h if j < rows - 1 else height - j * h)
                piece = image.subsurface(rect).copy()
                if piece.get_bounding_rect().width == 0:
                    continue
                offset = pygame.Vector2(rect.center) - middle
                direction = offset.normalize() if offset.length() > 1 else pygame.Vector2(0, -1)
                velocity = direction * random.uniform(160, 360) + pygame.Vector2(0, -280)
                spot = self.position + pygame.Vector2(rect.center) - pygame.Vector2(border, border)
                debris.append({"image": piece, "position": spot,
                               "velocity": velocity, "angle": 0.0, "spin": random.uniform(-520, 520),
                               "smoke": random.uniform(0, 0.05)})
        return debris

    def _smoke(self, position, count):
        """Glitzer statt Rauch"""
        if self.particle_system is None:
            return
        for _ in range(count):
            add_particle(self.particle_system, CrystalGlitter(
                position.x + random.uniform(-6, 6), position.y + random.uniform(-6, 6),
                random.uniform(-30, 30), random.uniform(-60, -15), random.uniform(0.5, 1.0)))

    # ------------------------------------------------------------ Glanz

    def _update_shine(self, delta):
        """Ab und zu wandert ein Lichtstreifen über ihn"""
        if self.shine is not None:
            self.shine += delta
            if self.shine >= self.SHINE_TIME:
                self.shine = None
            return
        self.shine_timer -= delta
        if self.shine_timer <= 0:
            self.shine = 0.0
            self.shine_timer = random.uniform(*self.SHINE_EVERY)

    def _update_twinkles(self, delta):
        """Kleine Sterne funkeln auf seinen Flächen auf und vergehen wieder"""
        for star in self.twinkles:
            star[2] += delta
        self.twinkles = [star for star in self.twinkles if star[2] < star[3]]
        if self.state == "defeated" and self.blown_up:
            return
        self.twinkle_timer -= delta * (2.5 if self.cast_glow > 0 else 1.0)
        if self.twinkle_timer <= 0:
            self.twinkle_timer = random.uniform(*self.TWINKLE_EVERY)
            self._add_twinkle()

    def _add_twinkle(self):
        pixels = self._art.get("pixels")
        if pixels:
            x, y = random.choice(pixels)
            self.twinkles.append([x, y, 0.0, random.uniform(*self.TWINKLE_TIME)])

    # ------------------------------------------------------------ Zeichnen

    def render(self, surface, camera_offset):
        if self.finished or self.blown_up:
            return
        self._render_portals(surface, camera_offset)
        x = int(self.position.x - camera_offset[0])
        y = int(self.position.y - camera_offset[1] + self._bob())
        cx, cy = x + self.width / 2, y + self.height / 2
        art = self._art
        if self.state == "defeated":
            progress = self.state_time / self.BREAK_TIME
            blink = math.sin(self.state_time * (12 + 40 * progress)) > 0.35  # immer schneller weiß
            image = art["framed_white"] if blink else art["framed"]
            tilt = math.sin(self.state_time * 17) * (3 + 9 * progress)  # wackelt hin und her
            image = pygame.transform.rotate(image, tilt)
            surface.blit(image, (int(cx - image.get_width() / 2), int(cy - image.get_height() / 2)))
            self._render_arcs(surface, self.get_hitbox().move(-camera_offset[0], -camera_offset[1]))
            return
        prism = art["prism"][int(self.time * self.PRISM_SPEED) % len(art["prism"])]
        surface.blit(prism, (int(cx - prism.get_width() / 2), int(cy - prism.get_height() / 2)),
                     special_flags=pygame.BLEND_RGB_ADD)
        border = self._cfg("SPRITE_SCALE")
        surface.blit(art["framed"], (x - border, y - border))  # mit dunklem Rand
        if self.flash > 0:
            white = self.white[False][0]
            white.set_alpha(190)
            surface.blit(white, (x, y))
            white.set_alpha(None)
        else:
            if self.shine is not None:
                frame = min(self.SHINE_FRAMES - 1, int(self.shine / self.SHINE_TIME * self.SHINE_FRAMES))
                surface.blit(art["shine"][frame], (x, y))
            self._render_heart(surface, x, y)
            self._render_twinkles(surface, x, y)
        self._render_bubble(surface, cx, cy)

    def _render_heart(self, surface, x, y):
        """Sein Herz glimmt - und leuchtet vor einem Fächer (und beim Beschwören) hell auf"""
        glows = self.charge_glows
        size = 0 if math.sin(self.time * 5) < 0.3 else 1
        if self.charge is not None:
            size = 1 + int((1 - self.charge / self._cfg("SHOT_CHARGE")) * (len(glows) - 2))
        if self.cast_glow > 0 or self.nova is not None:
            size = len(glows) - 1 if int(self.time * 14) % 2 == 0 else len(glows) - 3
        glow = glows[max(0, min(size, len(glows) - 1))]
        scale = self._cfg("SPRITE_SCALE")
        hx = x + (self.HEART[0] + 0.5) * scale
        hy = y + (self.HEART[1] + 0.5) * scale
        surface.blit(glow, (int(hx - glow.get_width() / 2), int(hy - glow.get_height() / 2)))

    def _render_twinkles(self, surface, x, y):
        stars = self._art["stars"]
        scale = self._cfg("SPRITE_SCALE")
        for px, py, age, life in self.twinkles:
            k = math.sin(math.pi * age / life)  # wächst und schrumpft
            image = stars[min(len(stars) - 1, int(k * len(stars)))]
            surface.blit(image, (int(x + (px + 0.5) * scale - image.get_width() / 2),
                                 int(y + (py + 0.5) * scale - image.get_height() / 2)))
        if self.shine is not None:  # an der Spitze blitzt ein großer Stern auf, wenn der Lichtstreifen vorbeikommt
            progress = self.shine / self.SHINE_TIME
            if 0.05 < progress < 0.45:
                image = stars[-1] if 0.15 < progress < 0.35 else stars[-2]
                tip_x = x + self.width / 2
                surface.blit(image, (int(tip_x - image.get_width() / 2), int(y + 2 - image.get_height() / 2)))

    def _render_portals(self, surface, camera_offset):
        """Kristall-Tore: eine funkelnde Raute, die sich dreht und wächst - dann kommt der Killer Crystal"""
        warn = self._cfg("SUMMON_WARN")
        for portal in self.portals:
            progress = min(1.0, portal["time"] / warn)
            cx = portal["x"] - camera_offset[0]
            cy = portal["y"] - camera_offset[1]
            r = 6 + 14 * progress
            turn = portal["time"] * 5
            points = [(cx + math.cos(turn + k * math.pi / 2) * r, cy + math.sin(turn + k * math.pi / 2) * r * 1.3)
                      for k in range(4)]
            blink = int(portal["time"] * 16) % 2 == 0
            pygame.draw.polygon(surface, BRIGHT_PINK if blink else PINK, points, 3)
            inner = [(cx + (px - cx) * 0.55, cy + (py - cy) * 0.55) for px, py in points]
            pygame.draw.polygon(surface, WHITE, inner, 1)
            for k in range(4):  # Punkte kreisen um das Tor
                angle = -portal["time"] * 7 + k * math.pi / 2
                px, py = cx + math.cos(angle) * (r + 6), cy + math.sin(angle) * (r + 6)
                surface.fill(PALE, (int(px) - 1, int(py) - 1, 3, 3))

    @staticmethod
    def _render_arcs(surface, box):
        """Leuchtende Risse zucken über den zerbrechenden Kristall"""
        for _ in range(random.choice((0, 1, 2, 2))):
            a = (random.uniform(box.left, box.right), random.uniform(box.top, box.bottom))
            b = (random.uniform(box.left, box.right), random.uniform(box.top, box.bottom))
            points = [a]
            for k in range(1, 4):
                t = k / 4
                points.append((a[0] + (b[0] - a[0]) * t + random.uniform(-6, 6),
                               a[1] + (b[1] - a[1]) * t + random.uniform(-6, 6)))
            points.append(b)
            pygame.draw.lines(surface, BRIGHT_PINK, False, points, 4)
            pygame.draw.lines(surface, WHITE, False, points, 2)
