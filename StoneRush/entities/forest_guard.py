"""
Waldwächter (assets/forest_guard1.png und forest_guard2.png): ein kleiner leuchtender Waldgeist mit
grüner Kapuze, rosa Blüte, Wimpern und einem hellen Blatt-Flügel. (Martins erste Fassung - dunkle
Kapuze, schwarzes Auge - liegt noch im Hauptordner: forest_guard1.png und forest_guard2.png. Zurück
zu ihr: einfach wieder nach assets/ kopieren.) Martin setzt ihn im Level-Editor (Werkzeug W); in den
neu gebauten Wald-Leveln wohnen schon ein paar.

So jagt er den Stein:
- Er schwebt an seinem Platz und flattert gemütlich, bis der Stein nah kommt (config.GUARD_WAKE_RANGE).
- Dann fliegt er dem Stein hinterher - um Blöcke herum (er sucht sich einen Weg) - und stellt
  sich ein paar Blöcke über ihn. Im Wasser ist er langsamer (wie der Stein: config.WATER_SPEED_FACTOR),
  in der Raumstation (Welt 6) überall - und im Wasser dort noch langsamer.
- Dort schwebt er kurz, flattert hektisch (Achtung!) und stößt dann auf den Stein herab.
  Unten bleibt er einen Moment - jetzt kann man ihn rammen - und steigt dann wieder auf.
- Berührt er den Stein, kostet das ein Leben, und er prallt zurück.
- Rammen erledigt ihn: Er zerfällt in einen Wirbel aus Blättern.
- Rennt der Stein weit genug weg (config.GUARD_LOSE_RANGE), fliegt er zurück an seinen Platz.
- Durch Gleitsteine kann er nicht hindurchfliegen (er fliegt um sie herum wie um Blöcke). Gleitet
  einer auf ihn zu, schiebt er ihn weg - siehe entities/sliding_block.py.
- Auch in keinen anderen Gegner fliegt er hinein (Schleime, andere Wächter, Lotusse, Boss - siehe
  systems/enemy_bodies.py): Er stößt an ihnen an wie an einem Block.

Beim Fliegen wechselt er ständig zwischen den beiden Bildern (Flügelschlag) und verliert Blätter
(und ab und zu ein rosa Blütenblatt), die langsam hin und her pendelnd zu Boden segeln. Beim
Herabstoßen legt er den Flügel an. Er leuchtet sanft - kurz vor dem Herabstoßen hell (Warnung!).

In den Zauberbergen (Welt 5, "guard": "butterfly" in world/biome.py) hat er statt des Blatt-Flügels
babyblaue Schmetterlingsflügel, die aus seinem Rücken wachsen, Fühler, eine lila Kapuze und eine weiße
Blüte (hier im Programm als Pixel-Art gezeichnet). Er leuchtet babyblau und verliert babyblauen Staub
statt Blättern - beim Rammen zerfällt er in eine Staubwolke.
"""
import math
import random
from collections import deque
import pygame
from entities.game_object import GameObject
from sprite_manager import SpriteManager
from systems import enemy_bodies
from world.biome import BIOMES
from systems.physics_system import speed_factor
import config
import sound_effects


# ---------------------------------------------------------------- Bilder

_art = {}  # einmal geladen und von allen Wächtern (und dem Editor) geteilt

GLOW = (60, 255, 100)  # sein Leuchten (sattes Grün - nicht weißlich, damit die Farben kräftig bleiben)
LIGHT_RADIUS = 7  # Licht-Pixel (je 4 x 4 Bildschirm-Pixel): so weit leuchtet er
# Stärke seines Lichts: schwach / stark beim Schweben (pulsiert), beim Herabstoßen, als Warnung
LIGHT_STRENGTH = {"low": 0.14, "high": 0.21, "dive": 0.27, "windup": 0.5}


def make_light(radius, scale, color, strength):
    """Rundes Licht (Pixel-Art) zum Aufaddieren: macht alles dahinter heller - innen kräftig,
    nach außen schwächer. Schwarz = kein Licht (wird mit BLEND_RGB_ADD gezeichnet)."""
    size = 2 * radius + 1
    image = pygame.Surface((size, size))
    for x in range(size):
        for y in range(size):
            d = math.hypot(x - radius, y - radius)
            if d <= radius + 0.3:
                k = strength * (1 - d / (radius + 0.6)) ** 1.15
                image.set_at((x, y), tuple(int(c * k) for c in color))
    return pygame.transform.scale(image, (size * scale, size * scale))


def load_art(style=None):
    """Die Bilder des Wächters in Blockgröße (14 x 14 Pixel -> 32 x 32, wie Blöcke und Lotus):
    {"frames": {False: [nach links schauend], True: [nach rechts]}, "body_center": (x, y),
    "body_size": (Breite, Höhe), "light": {Name: Licht}} - "frames" ist None, wenn die Bilder fehlen.
    Der Körper ist das schmalste Bild (Flügel angelegt): Seine Mitte bleibt beim Umdrehen an
    derselben Stelle, nur der Flügel wechselt die Seite.
    style "butterfly": der Wächter der Zauberberge (Schmetterlingsflügel, babyblaues Licht)"""
    if style == "butterfly":
        return _load_butterfly_art()
    if _art:
        return _art
    _art["light"] = {name: make_light(LIGHT_RADIUS, 4, GLOW, strength) for name, strength in LIGHT_STRENGTH.items()}
    frames = SpriteManager().get_sprite("guard_frames") or []
    if not frames:
        size = config.BLOCK_SIZE
        _art.update(frames=None, body_center=(size / 2, size / 2), body_size=(size * 0.6, size * 0.9))
        return _art
    width, height = frames[0].get_size()
    scale = config.BLOCK_SIZE / max(width, height)
    size = (round(width * scale), round(height * scale))
    left = [pygame.transform.scale(frame, size) for frame in frames]  # scharf (Nearest Neighbour)
    right = [pygame.transform.flip(frame, True, False) for frame in left]
    body = min((frame.get_bounding_rect() for frame in frames), key=lambda rect: rect.width)
    _art.update(frames={False: left, True: right},
                body_center=((body.x + body.width / 2) * scale, (body.y + body.height / 2) * scale),
                body_size=(body.width * scale, body.height * scale))
    return _art


# ---------------------------------------------------------------- Schmetterlings-Wächter (Welt 5)

_butterfly_art = {}

# Die Flügel als Pixel-Art in denselben Grafik-Pixeln wie forest_guard1.png / 2.png: Der Körper ist
# links (Spalte 0-8), der Wächter schaut nach links, die Flügel sind hinten rechts. Sie wachsen aus
# seinem Rücken: Spalte 7-8 wird über den Körper gezeichnet (dort war der angelegte Blatt-Flügel),
# so sitzen sie fest am Körper. Das Bild ist dafür 20 statt 14 Pixel breit.
# o = Umriss, D = dunkler Rand, L = Babyblau, P = hell (am Körper), W = weiße Punkte am Rand
BUTTERFLY_WINGS = [
    # ausgebreitet (statt forest_guard1.png): oben der große runde Vorderflügel, unten der Hinterflügel
    """
.............oooo...
...........ooDWDDo..
..........oDLLLLWDo.
.........oDLLLLLLDo.
........oPLLLLLLWDo.
.......oPPLLLLLLDo..
.......PPPPLLLLDDo..
.......PPPLLDDoo....
.......PPPLLLLDo....
.......oPPLLLLWDo...
........oPLLLLDDo...
.........ooDWDDo....
...........ooo......""",
    # zusammengeklappt nach oben (statt forest_guard2.png - auch beim Herabstoßen)
    """
...........ooo......
..........oDWDo.....
.........oDLLDo.....
.........oLLLDo.....
........oPLLLWo.....
.......oPPLLDo......
.......PPPLDo.......
.......PPPDo........
.......oPPo.........
........oo..........""",
]
BUTTERFLY_WIDTH = 20
BUTTERFLY_TOP = 3  # Pixel über dem Kopf: dort sind die Fühler
BUTTERFLY_COLORS = {"o": (58, 120, 190), "D": (70, 140, 215), "L": (150, 215, 250), "P": (200, 236, 255),
                    "W": (250, 253, 255)}
# Zwei Fühler auf der Kapuze (x, y über dem Kopf, Farbe): dunkel, an der Spitze ein babyblauer Punkt
BUTTERFLY_ANTENNAE = [(3, -1, (40, 60, 110)), (2, -2, (40, 60, 110)), (1, -3, (150, 215, 250)),
                      (5, -1, (40, 60, 110)), (5, -2, (40, 60, 110)), (4, -3, (150, 215, 250))]
# Farben am Körper, die sich ändern: der angelegte Blatt-Flügel und das grüne Auge werden babyblau,
# Kapuze und Beine lila (wie die rosa Zauberberge), die rote Blüte weiß
BUTTERFLY_RECOLOR = {
    (0, 110, 29): (58, 120, 190), (60, 200, 40): (137, 207, 240), (170, 230, 30): (205, 238, 255),
    (0, 230, 110): (110, 200, 255),  # Flügel, Auge
    (0, 69, 17): (104, 52, 128), (0, 135, 38): (196, 120, 222), (0, 179, 51): (232, 166, 246),
    (15, 74, 31): (96, 48, 120), (25, 126, 52): (150, 86, 180), (0, 150, 40): (196, 120, 222),  # Kapuze, Beine
    (255, 0, 85): (255, 255, 255), (196, 0, 65): (150, 215, 250), (255, 100, 120): (255, 150, 200),  # Blüte
}
BUTTERFLY_GLOW = (70, 165, 255)  # sein Leuchten: babyblau


def _load_butterfly_art():
    """Wie load_art(), nur mit Schmetterlingsflügeln, Fühlern, lila Kapuze und babyblauem Licht.
    Der Körper (Größe, Hitbox) ist wie beim normalen Wächter - seine Mitte liegt nur um die Fühler
    tiefer im Bild."""
    if _butterfly_art:
        return _butterfly_art
    base = load_art()
    _butterfly_art.update(base)
    _butterfly_art["light"] = {name: make_light(LIGHT_RADIUS, 4, BUTTERFLY_GLOW, strength)
                               for name, strength in LIGHT_STRENGTH.items()}
    frames = SpriteManager().get_sprite("guard_frames") or []
    if base["frames"] is None or len(frames) < 2:
        return _butterfly_art
    body = frames[1].copy()  # Flügel angelegt: der Körper
    width, height = body.get_size()
    for y in range(height):
        for x in range(width):
            color = body.get_at((x, y))
            if color.a and tuple(color)[:3] in BUTTERFLY_RECOLOR:
                body.set_at((x, y), (*BUTTERFLY_RECOLOR[tuple(color)[:3]], color.a))
    scale = config.BLOCK_SIZE / max(width, height)  # genau wie beim normalen Wächter
    top = BUTTERFLY_TOP
    size = (max(BUTTERFLY_WIDTH, width), height + top)
    left = []
    for wing in BUTTERFLY_WINGS:
        image = pygame.Surface(size, pygame.SRCALPHA)
        image.blit(body, (0, top))
        for y, row in enumerate(wing.strip("\n").split("\n")):  # die Flügel vor dem Rücken
            for x, char in enumerate(row):
                if char in BUTTERFLY_COLORS and x < size[0] and y < height:
                    image.set_at((x, y + top), BUTTERFLY_COLORS[char])
        for x, y, color in BUTTERFLY_ANTENNAE:
            image.set_at((x, y + top), color)
        left.append(pygame.transform.scale(image, (round(size[0] * scale), round(size[1] * scale))))
    _butterfly_art["frames"] = {False: left, True: [pygame.transform.flip(f, True, False) for f in left]}
    body_x, body_y = base["body_center"]
    _butterfly_art["body_center"] = (body_x, body_y + top * scale)  # die Fühler sind über dem Kopf
    return _butterfly_art


def guard_style(level):
    """Wie der Wächter in diesem Level aussieht: "butterfly" in den Zauberbergen, sonst None"""
    index = getattr(level, "biome", None)
    if not isinstance(index, int) or not 0 <= index < len(BIOMES):
        return None
    return BIOMES[index].get("guard")


# ---------------------------------------------------------------- Staub (Schmetterlings-Wächter)

DUST_PIXEL = 2  # ein Staub-Pixel ist 2x2 Bildschirm-Pixel groß (wie die Blätter)
# (Form, Gewicht): meist winzige Körner, ab und zu ein glitzerndes Kreuz. L = Farbe, W = weiß
DUST_SHAPES = [("L", 5), ("LL\nLL", 2), (".L.\nLWL\n.L.", 1)]
DUST_COLORS = [(137, 207, 240), (168, 222, 250), (200, 236, 255), (112, 190, 236)]  # babyblau
DUST_WHITE = (245, 252, 255)
DUST_GRAVITY = 40.0  # px/s²: Staub sinkt ganz langsam ...
DUST_MAX_FALL = 20.0  # ... und höchstens so schnell (px/s)
_dust_images = []


def make_dust_images():
    """Die babyblauen Staubkörner (einmal gezeichnet) - auch für die Spur MAGIC DUST des Steins
    (entities/rock_look.py)"""
    if _dust_images:
        return _dust_images
    for shape, weight in DUST_SHAPES:
        rows = shape.split("\n")
        for color in DUST_COLORS:
            image = pygame.Surface((len(rows[0]) * DUST_PIXEL, len(rows) * DUST_PIXEL), pygame.SRCALPHA)
            for y, row in enumerate(rows):
                for x, char in enumerate(row):
                    if char in "LW":
                        image.fill(color if char == "L" else DUST_WHITE,
                                   (x * DUST_PIXEL, y * DUST_PIXEL, DUST_PIXEL, DUST_PIXEL))
            _dust_images.extend([image] * weight)  # häufige Formen öfter in der Liste
    return _dust_images


class DustParticle:
    """Ein babyblaues Staubkorn: Die Luft bremst es, dann schwebt es ganz langsam nach unten, zittert
    dabei leicht hin und her, glitzert (wird heller und dunkler) und verblasst am Ende.
    Passt in jedes ParticleSystem."""

    FADE = 0.4  # die letzten 40 % seiner Zeit verblasst es

    def __init__(self, x, y, vx, vy, lifetime, drag=2.5):
        self.image = random.choice(make_dust_images())
        self.x, self.y = x, y
        self.vx, self.vy = vx, vy
        self.drag = drag  # so stark bremst die Luft
        self.lifetime = self.max_lifetime = lifetime
        self.wobble = random.uniform(1.5, 4.0)  # so weit zittert es hin und her (px)
        self.wobble_speed = random.uniform(2.0, 4.0)
        self.twinkle_speed = random.uniform(7.0, 13.0)
        self.phase = random.uniform(0, 2 * math.pi)
        self.time = 0.0

    def update(self, delta):
        self.time += delta
        self.lifetime -= delta
        brake = min(1.0, self.drag * delta)
        self.vx -= self.vx * brake
        self.vy -= self.vy * brake
        self.vy = min(self.vy + DUST_GRAVITY * delta, DUST_MAX_FALL)
        self.x += self.vx * delta
        self.y += self.vy * delta

    def is_dead(self):
        return self.lifetime <= 0

    def render(self, surface, camera_offset):
        width, height = self.image.get_size()
        x = self.x + math.sin(self.time * self.wobble_speed + self.phase) * self.wobble - camera_offset[0]
        y = self.y - camera_offset[1]
        if not (-width < x < surface.get_width() + width and -height < y < surface.get_height() + height):
            return  # außerhalb des Bildes
        fade = self.lifetime / self.max_lifetime
        alpha = 1.0 if fade > self.FADE else max(0.0, fade / self.FADE)
        alpha *= 0.55 + 0.45 * (0.5 + 0.5 * math.sin(self.time * self.twinkle_speed + self.phase))  # glitzern
        self.image.set_alpha(int(255 * alpha))
        surface.blit(self.image, (int(x) - width // 2, int(y) - height // 2))


# ---------------------------------------------------------------- Blätter

LEAF_PIXEL = 2  # ein Blatt-Pixel ist 2x2 Bildschirm-Pixel groß (der Wächter selbst: gut 2 px)
# L = hell, D = dunkel (Blattader / Stiel)
LEAF_SHAPES = [
    """
..LL
.LDL
LDL.
D...""",
    """
.LL
LDL
LL.""",
    """
.LLL
LLD.
D...""",
]
LEAF_COLORS = [
    # (Gewicht, L, D): die leuchtenden Grüntöne seines Flügels, manchmal ein gelbgrünes Blatt
    # oder ein rosa Blütenblatt (von der Blüte auf seiner Kapuze)
    (4, (60, 200, 40), (0, 150, 40)),
    (3, (0, 150, 40), (0, 110, 29)),
    (1, (170, 230, 30), (98, 135, 12)),
    (1, (255, 0, 85), (196, 0, 65)),
]
LEAF_GRAVITY = 160.0  # px/s²: Blätter sinken langsam ...
LEAF_MAX_FALL = 48.0  # ... und höchstens so schnell (px/s), die Luft bremst sie
_leaf_images = []  # [(normal, gespiegelt), ...] - einmal gezeichnet


def _make_leaf_images():
    if _leaf_images:
        return _leaf_images
    for shape in LEAF_SHAPES:
        rows = shape.strip("\n").split("\n")
        for weight, light, dark in LEAF_COLORS:
            image = pygame.Surface((len(rows[0]) * LEAF_PIXEL, len(rows) * LEAF_PIXEL), pygame.SRCALPHA)
            for y, row in enumerate(rows):
                for x, char in enumerate(row):
                    if char in "LD":
                        image.fill(light if char == "L" else dark,
                                   (x * LEAF_PIXEL, y * LEAF_PIXEL, LEAF_PIXEL, LEAF_PIXEL))
            pair = (image, pygame.transform.flip(image, True, False))
            _leaf_images.extend([pair] * weight)  # häufige Farben öfter in der Liste
    return _leaf_images


class LeafParticle:
    """Ein Blatt, das der Wächter verliert: sinkt langsam, pendelt hin und her (und kippt dabei),
    bleibt auf Blöcken liegen und verblasst am Ende. Passt in jedes ParticleSystem."""

    FADE = 0.35  # die letzten 35 % seiner Zeit verblasst es

    def __init__(self, level, x, y, vx, vy, lifetime):
        self.level = level
        self.images = random.choice(_make_leaf_images())
        self.x, self.y = x, y
        self.vx, self.vy = vx, vy
        self.lifetime = self.max_lifetime = lifetime
        self.swing = random.uniform(3, 8)  # so weit pendelt es (px)
        self.swing_speed = random.uniform(3.0, 5.0)
        self.phase = random.uniform(0, 2 * math.pi)
        self.time = 0.0
        self.landed = False

    def update(self, delta):
        self.lifetime -= delta
        if self.landed:
            return  # liegt auf einem Block und verblasst nur noch
        self.time += delta
        self.vy = min(self.vy + LEAF_GRAVITY * delta, LEAF_MAX_FALL)
        self.vx -= self.vx * min(1.0, 2.5 * delta)  # die Luft bremst
        self.x += self.vx * delta
        new_y = self.y + self.vy * delta
        size = config.BLOCK_SIZE
        bottom = new_y + LEAF_PIXEL * 2
        if self.vy > 0 and self.level.is_solid_at(int(self._swing_x() // size), int(bottom // size)):
            self.y = int(bottom // size) * size - LEAF_PIXEL * 2  # auf dem Block liegen bleiben
            self.landed = True
        else:
            self.y = new_y

    def _swing_x(self):
        return self.x + math.sin(self.time * self.swing_speed + self.phase) * self.swing

    def is_dead(self):
        return self.lifetime <= 0

    def render(self, surface, camera_offset):
        angle = self.time * self.swing_speed + self.phase
        image = self.images[0 if math.cos(angle) > 0 else 1]  # beim Umkehren kippt das Blatt
        fade = self.lifetime / self.max_lifetime
        image.set_alpha(255 if fade > self.FADE else max(0, int(255 * fade / self.FADE)))
        surface.blit(image, (int(self._swing_x() - camera_offset[0]) - image.get_width() // 2,
                             int(self.y - camera_offset[1]) - image.get_height() // 2))


# ---------------------------------------------------------------- Wächter

class ForestGuard(GameObject):
    """Fliegender Waldwächter. position/width/height = sein Körper (ohne Flügel)."""

    HITBOX_INSET = 2  # px: die Hitbox ist etwas kleiner als der Körper (fair beim Ausweichen)
    STEER = 5.0  # wie schnell er seine Flugrichtung ändert (größer = zackiger)
    BRAKE_DISTANCE = 40.0  # px: so weit vor dem Ziel bremst er ab (sonst schießt er drüber hinaus)
    HOVER_NEAR = 28.0  # px: so nah am Punkt über dem Stein zählt als "schwebt über ihm"
    HOVER_SPREAD = 22.0  # px: jeder Wächter schwebt etwas anders versetzt (nicht alle auf einem Fleck)
    BLOCKED_DIVE_TIME = 2.0  # s: ist der Weg von oben so lange versperrt, kommt er von der Seite
    SIDE_DIVE_RANGE = 96.0  # px: von der Seite stößt er aus höchstens 3 Blöcken Abstand zu
    SEPARATION = 30.0  # px: kommen sich zwei Wächter so nah, schieben sie sich auseinander
    WINDUP_TIME = 0.45  # s hektisch flattern vor dem Herabstoßen (Warnung)
    DIVE_MAX_TIME = 0.9  # s: länger stößt er nie herab
    DIVE_OVERSHOOT = 12.0  # px: er stößt etwas über die Stelle hinaus, wo der Stein war
    REST_TIME = 0.6  # s: so lange bleibt er nach dem Herabstoßen unten (jetzt rammen!)
    RECOIL_TIME = 0.7  # s: so lange prallt er nach einer Berührung zurück
    RECOIL_SPEED = 230.0
    HOME_SPEED_FACTOR = 0.8  # zurück an seinen Platz fliegt er etwas gemütlicher
    PATH_REFRESH = 0.35  # s: Weg zum Stein neu suchen (der Stein läuft ja weiter)
    STEER_REFRESH = 0.1  # s: so oft schaut er, welchen Wegpunkt er schon direkt anfliegen kann
    PATH_MARGIN = 12  # Spalten: so weit links und rechts von ihm und dem Ziel sucht er einen Weg
    LOOKAHEAD = 6  # so viele Wegpunkte voraus schaut er, ob er abkürzen kann
    # Bild-Wechsel: so viel schneller als im Schweben flattert er in jedem Zustand
    FLAP = {"home": 1.0, "chase": 1.6, "windup": 3.2, "dive": 1.0, "rest": 1.3, "recoil": 2.2}
    # Abstand zwischen zwei Blättern (s, zufällig dazwischen)
    LEAF_INTERVAL = {"home": (0.45, 0.8), "chase": (0.12, 0.22), "windup": (0.05, 0.09),
                     "dive": (0.03, 0.06), "rest": (0.15, 0.25), "recoil": (0.08, 0.14)}

    def __init__(self, col, row, level):
        art = load_art()
        size = config.BLOCK_SIZE
        width = min(art["body_size"][0], size - 8)  # passt immer durch eine 1 Block breite Lücke
        height = min(art["body_size"][1], size - 4)
        self.home = pygame.Vector2((col + 0.5) * size, (row + 0.5) * size)  # Mitte seines Felds
        self.center = pygame.Vector2(self.home)
        super().__init__(self.center.x - width / 2, self.center.y - height / 2, width, height)
        self.level = level
        self.style = guard_style(level)  # "butterfly" in den Zauberbergen
        self.is_dead = False
        self.state = "home"
        self.state_time = 0.0
        self.time = random.uniform(0, 10)  # fürs Auf und Ab (nicht alle im Gleichtakt)
        self.facing_right = False  # die Bilder schauen nach links
        self.frame = 0
        self.frame_timer = random.uniform(0, config.GUARD_FRAME_TIME)
        self.leaf_timer = random.uniform(0, 0.5)
        self.particle_system = None  # wird vom GameScreen gesetzt
        self.hover_offset = random.uniform(-self.HOVER_SPREAD, self.HOVER_SPREAD)
        self.hover_time = 0.0  # so lange schwebt er schon über dem Stein
        self.blocked_time = 0.0  # so lange ist von dort oben der Weg zum Stein schon versperrt
        self.dive_wait = random.uniform(*config.GUARD_DIVE_WAIT)
        self.dive_direction = pygame.Vector2(0, 1)
        self.dive_left = 0.0  # so weit (px) stößt er noch herab
        self.blocked = False  # ist er beim letzten Schritt gegen einen Block geflogen?
        # Weg durch die Luft (Liste von Feldern), wenn er nicht direkt zum Ziel fliegen kann
        self.path = None
        self.path_goal = None
        self.path_timer = 0.0
        self.steer_target = None
        self.steer_goal = None
        self.steer_timer = 0.0

    def set_particle_system(self, particle_system):
        self.particle_system = particle_system

    def fits_at(self, point):
        """Passt sein Körper mit der Mitte an diese Stelle? (kein Block, kein Wasser, kein anderer
        Gegner, im Level)"""
        point = pygame.Vector2(point)
        return self._box_free(point, water=True) and not self._bodies_at(point)

    def wake(self):
        """Sofort losjagen (z.B. wenn die Wild Empress ihn gerufen hat)"""
        self._back_to_chase()

    def shove(self, dx, dy):
        """Von einem Gleitstein weggeschoben: um (dx, dy) versetzen, wenn dort Platz ist
        (kein Block, kein Gleitstein, im Level) - True, wenn es geklappt hat"""
        center = self.center + pygame.Vector2(dx, dy)
        if not self._box_free(center) or self._bodies_at(center):
            return False
        self.center = center
        self.position.update(center.x - self.width / 2, center.y - self.height / 2)
        self.update_bounds()
        return True

    # ------------------------------------------------------------------ Ablauf

    def update(self, delta):
        if self.is_dead:
            return
        self.time += delta
        self.state_time += delta
        self.path_timer -= delta
        self.steer_timer -= delta
        player = self.level.get_player()
        target = pygame.Vector2(player.position.x + player.width / 2, player.position.y + player.height / 2)
        getattr(self, "_" + self.state)(delta, target)
        self._keep_apart(delta)
        self._face(target)
        self._animate(delta)
        self._drop_leaves(delta)

    def _set_state(self, state):
        if state == "dive":  # stößt herab: Wusch
            sound_effects.play_at("swoosh", self.center.x, self.center.y, volume=0.3, limit=2)
        self.state = state
        self.state_time = 0.0

    def _home(self, delta, target):
        """An seinem Platz schweben (oder dorthin zurückfliegen) - bis der Stein nah kommt"""
        offset = target - self.center
        if abs(offset.x) < config.GUARD_WAKE_RANGE and abs(offset.y) < config.GUARD_WAKE_RANGE_Y:
            self._back_to_chase()
            return
        self._fly_to(self.home, config.GUARD_SPEED * self.HOME_SPEED_FACTOR, delta)

    def _chase(self, delta, target):
        """Dem Stein hinterher - und sich über ihn stellen. Schwebt er lange genug dort und ist
        der Weg nach unten frei, stößt er herab."""
        if self.center.distance_to(target) > config.GUARD_LOSE_RANGE:
            self._set_state("home")  # zu weit weg: zurück an seinen Platz
            return
        hover = None if self.blocked_time > self.BLOCKED_DIVE_TIME else self._hover_point(target)
        if hover is None:
            # Über dem Stein ist kein Platz (niedrige Decke), oder von dort oben ist der Weg zu ihm
            # versperrt: von der Seite heranfliegen und von dort zustoßen (auch mit Warnung)
            self._fly_to(target, config.GUARD_SPEED, delta)
            if (self.center.distance_to(target) < self.SIDE_DIVE_RANGE
                    and self._clear_line(self.center, target)):
                self._set_state("windup")
            return
        self._fly_to(hover, config.GUARD_SPEED, delta)
        if self.center.distance_to(hover) > self.HOVER_NEAR:
            return
        self.hover_time += delta
        if self.hover_time < self.dive_wait:
            return
        if self._clear_line(self.center, target):
            self._set_state("windup")
        else:
            # Ein Block ist zwischen ihm und dem Stein (z.B. steht der Stein dicht an einer Wand,
            # und er schwebt etwas versetzt über ihr): genau über den Stein stellen
            self.hover_offset = 0.0
            self.blocked_time += delta

    def _windup(self, delta, target):
        """Kurz in der Luft stehen und hektisch flattern - dann herabstoßen"""
        self.velocity *= max(0.0, 1.0 - 8.0 * delta)
        self._move(delta)
        if self.state_time < self.WINDUP_TIME:
            return
        offset = target - self.center
        if offset.length() < 1 or not self._clear_line(self.center, target):
            self._back_to_chase()  # der Stein ist weg (z.B. unter eine Decke gelaufen)
            return
        self.dive_direction = offset.normalize()
        self.dive_left = offset.length() + self.DIVE_OVERSHOOT
        self._set_state("dive")

    def _dive(self, delta, target):
        """Geradeaus dorthin, wo der Stein eben noch war - bis er ankommt oder gegen einen Block
        stößt (ins Wasser stößt er auch hinein, dort aber nur halb so schnell)"""
        self.velocity = self.dive_direction * config.GUARD_DIVE_SPEED
        before = pygame.Vector2(self.center)
        self._move(delta)
        self.dive_left -= self.center.distance_to(before)
        if self.dive_left <= 0 or self.blocked or self.state_time > self.DIVE_MAX_TIME:
            self.velocity *= 0.3
            self._set_state("rest")

    def _rest(self, delta, target):
        """Nach dem Herabstoßen kurz unten verschnaufen (jetzt kann man ihn rammen)"""
        self.velocity *= max(0.0, 1.0 - 6.0 * delta)
        self._move(delta)
        if self.state_time >= self.REST_TIME:
            self._back_to_chase()

    def _recoil(self, delta, target):
        """Nach einer Berührung zurückprallen (und dabei langsamer werden)"""
        self.velocity *= max(0.0, 1.0 - 3.0 * delta)
        self._move(delta)
        if self.state_time >= self.RECOIL_TIME:
            self._back_to_chase()

    def _back_to_chase(self):
        self.hover_time = 0.0
        self.blocked_time = 0.0
        self.dive_wait = random.uniform(*config.GUARD_DIVE_WAIT)
        self.hover_offset = random.uniform(-self.HOVER_SPREAD, self.HOVER_SPREAD)
        self._set_state("chase")

    # ------------------------------------------------------- Stein berührt / gerammt

    def can_hurt(self):
        """Berührt er gerade den Stein, kostet das ein Leben (nur nicht, während er zurückprallt)"""
        return not self.is_dead and self.state != "recoil"

    def bounce_off(self, player):
        """Vom Kollisionssystem aufgerufen, wenn er den Stein berührt hat: zurückprallen"""
        away = self.center - pygame.Vector2(player.position.x + player.width / 2,
                                            player.position.y + player.height / 2)
        if away.length() < 1:
            away = pygame.Vector2(0, -1)
        away = away.normalize()
        away.y -= 0.6  # dabei immer etwas nach oben (er fliegt ja)
        self.velocity = away.normalize() * self.RECOIL_SPEED
        self._set_state("recoil")

    def get_hitbox(self):
        return self.bounds.inflate(-2 * self.HITBOX_INSET, -2 * self.HITBOX_INSET)

    def die(self):
        """Gerammt: Er zerfällt in einen Wirbel aus Blättern (in den Zauberbergen: eine Staubwolke)"""
        if self.is_dead:
            return
        self.is_dead = True
        sound_effects.play_at("guard_poof", self.center.x, self.center.y, volume=0.5, limit=3)
        if self.particle_system is None:
            return
        butterfly = self.style == "butterfly"
        for _ in range(34 if butterfly else 18):
            self._spawn_leaf(self.center.x + random.uniform(-10, 10), self.center.y + random.uniform(-12, 12),
                             random.uniform(-150, 150), random.uniform(-190, -30), random.uniform(1.0, 1.8))
        colors = DUST_COLORS + [DUST_WHITE] if butterfly else [color[1] for color in LEAF_COLORS]
        for _ in range(10):
            self.particle_system.spawn_particle(
                self.center.x + random.uniform(-8, 8), self.center.y + random.uniform(-10, 10),
                random.choice(colors),
                vx=random.uniform(-110, 110), vy=random.uniform(-150, -20),
                lifetime=random.uniform(0.25, 0.45), size=random.uniform(2, 3.5), gravity=300.0)

    # ------------------------------------------------------------- Fliegen

    def _fly_to(self, goal, speed, delta):
        """Mit sanften Kurven auf goal zufliegen (um Blöcke herum), vor dem Ziel abbremsen"""
        aim = self._steer_point(goal)
        offset = aim - self.center
        distance = offset.length()
        wanted = pygame.Vector2(0, 0)
        if distance > 0.5:
            if aim is goal:
                speed *= min(1.0, distance / self.BRAKE_DISTANCE)
            wanted = offset / distance * speed
        self.velocity += (wanted - self.velocity) * min(1.0, self.STEER * delta)
        self._move(delta)

    def _steer_point(self, goal):
        """Wohin er gerade fliegt: direkt zum Ziel, wenn der Weg frei ist - sonst zum weitesten
        Wegpunkt seines Wegs durch die Luft, den er schon direkt erreicht (das kürzt Ecken ab)"""
        size = config.BLOCK_SIZE
        goal_cell = self._cell(goal)
        if self.steer_timer > 0 and self.steer_goal == goal_cell:
            # (nur alle STEER_REFRESH Sekunden neu überlegen - außer er ist am Wegpunkt angekommen)
            if self.steer_target is None:
                return goal
            if self.center.distance_to(self.steer_target) > 4:
                return self.steer_target
        self.steer_timer = self.STEER_REFRESH
        self.steer_goal = goal_cell
        self.steer_target = None  # None = direkt zum Ziel
        if self._clear_line(self.center, goal):
            return goal
        if self.path is None or self.path_goal != goal_cell or self.path_timer <= 0:
            self.path = self._find_path(goal_cell)
            self.path_goal = goal_cell
            self.path_timer = self.PATH_REFRESH * random.uniform(0.8, 1.2)  # nicht alle im selben Bild
        if not self.path:
            return goal  # kein Weg: direkt drauf zu (und an der Wand warten)
        here = self._cell(self.center)
        start = self.path.index(here) + 1 if here in self.path else 0
        if start >= len(self.path):
            return goal
        for i in range(min(len(self.path) - 1, start + self.LOOKAHEAD), start - 1, -1):
            col, row = self.path[i]
            point = pygame.Vector2((col + 0.5) * size, (row + 0.5) * size)
            if i == start or self._clear_line(self.center, point):
                self.steer_target = point
                return point
        return goal

    def _find_path(self, goal_cell):
        """Kürzester Weg (Felder ohne Block - auch durchs Wasser -, nur waagrecht und
        senkrecht zum Nachbarfeld) von seinem Feld bis goal_cell - ohne sein eigenes Feld.
        None, wenn es keinen gibt (in der Nähe)."""
        start = self._cell(self.center)
        if start == goal_cell:
            return []
        if not self._passable(*goal_cell):
            return None
        low = min(start[0], goal_cell[0]) - self.PATH_MARGIN
        high = max(start[0], goal_cell[0]) + self.PATH_MARGIN
        sliders = self._slider_cells()
        came_from = {start: None}
        queue = deque([start])
        while queue:
            cell = queue.popleft()
            if cell == goal_cell:
                path = []
                while cell != start:
                    path.append(cell)
                    cell = came_from[cell]
                path.reverse()
                return path
            col, row = cell
            for step in ((col + 1, row), (col - 1, row), (col, row - 1), (col, row + 1)):
                if step not in came_from and low <= step[0] <= high and self._passable(*step, sliders):
                    came_from[step] = cell
                    queue.append(step)
        return None

    def _hover_point(self, target):
        """Punkt ein paar Blöcke über dem Stein (über Wasser: über der Oberfläche) - so hoch,
        wie Platz ist. None, wenn direkt über dem Stein kein Platz ist (z.B. niedrige Decke)."""
        size = config.BLOCK_SIZE
        col, row = self._cell(target)
        best = None
        climbed = 0
        r = row - 1
        sliders = self._slider_cells()
        while r >= 0 and climbed < config.GUARD_HOVER_ABOVE:
            if self.level.is_solid_at(col, r) or (col, r) in sliders:
                break
            if (col, r) not in self.level.water_cells:
                best = r
                climbed += 1
            r -= 1
        if best is None:
            return None
        point = pygame.Vector2(target.x + self.hover_offset, (best + 0.5) * size)
        if not self._box_free(point):
            point.x = (col + 0.5) * size  # neben einer Wand: genau über die Mitte des Felds
        return point

    def _keep_apart(self, delta):
        """Zwei Wächter, die sich zu nah kommen, schieben sich sanft auseinander"""
        for other in self.level.get_guards():
            if other is self or other.is_dead:
                continue
            offset = self.center - other.center
            distance = offset.length()
            if 0.01 < distance < self.SEPARATION:
                self.velocity += offset / distance * 220.0 * delta

    def _move(self, delta):
        """Erst waagrecht, dann senkrecht bewegen - an Blöcken und am Levelrand anhalten.
        Im Wasser kommt er nur halb so schnell voran (wie der Stein) - in der Raumstation überall."""
        self.blocked = False
        slow = speed_factor(self.level, self._in_water(self.center))
        # In andere Gegner fliegt er nicht hinein (in denen er schon steckt, zählen nicht -
        # aus denen schiebt ihn das Kollisionssystem heraus)
        w, h = self.width / 2, self.height / 2
        reach = (abs(self.velocity.x) + abs(self.velocity.y)) * delta + 2
        nearby = enemy_bodies.near(self.level, (self.center.x - w, self.center.y - h, self.center.x + w,
                                                self.center.y + h), reach, skip=(self,))
        inside = [owner for owner, _, _ in self._bodies_at(self.center, bodies=nearby)]
        for axis in (0, 1):
            step = self.velocity[axis] * delta * slow
            if step == 0:
                continue
            moved = pygame.Vector2(self.center)
            moved[axis] += step
            if self._box_free(moved) and not self._bodies_at(moved, inside, nearby):
                self.center = moved
                continue
            # bis an den Block (den Gegner) heranrücken, pixelweise - dann stehen bleiben
            sign = 1 if step > 0 else -1
            for _ in range(int(abs(step))):
                moved = pygame.Vector2(self.center)
                moved[axis] += sign
                if not self._box_free(moved) or self._bodies_at(moved, inside, nearby):
                    break
                self.center = moved
            self.velocity[axis] = 0.0
            self.blocked = True
        self.position.update(self.center.x - self.width / 2, self.center.y - self.height / 2)
        self.update_bounds()

    # -------------------------------------------------------- Umgebung prüfen

    def _cell(self, point):
        size = config.BLOCK_SIZE
        return int(point[0] // size), int(point[1] // size)

    def _passable(self, col, row, sliders=()):
        """Darf er durch dieses Feld fliegen? (im Level, kein Block, kein Gleitstein - Wasser geht,
        nur langsamer). sliders: die Felder, in denen gerade Gleitsteine stecken."""
        level = self.level
        return (0 <= col < level.width_blocks and 0 <= row < level.height_blocks
                and not level.is_solid_at(col, row) and (col, row) not in sliders)

    def _slider_cells(self):
        """Alle Felder, in denen gerade ein Gleitstein steckt (beim Gleiten bis zu zwei)"""
        size = config.BLOCK_SIZE
        cells = set()
        for slider in self.level.get_sliders():
            left, top, right, bottom = slider.bounds_float()
            for col in range(int(left // size), int((right - 0.01) // size) + 1):
                for row in range(int(top // size), int((bottom - 0.01) // size) + 1):
                    cells.add((col, row))
        return cells

    def _in_water(self, point):
        return self._cell(point) in self.level.water_cells

    def _box_free(self, center, water=False):
        """Passt sein Körper mit der Mitte an diese Stelle? (im Level, kein Block -
        und wenn water=True auch kein Wasser)"""
        size = config.BLOCK_SIZE
        left, right = center[0] - self.width / 2, center[0] + self.width / 2
        top, bottom = center[1] - self.height / 2, center[1] + self.height / 2
        if left < 0 or top < 0 or right > self.level.pixel_width or bottom > self.level.pixel_height:
            return False
        for slider in self.level.get_sliders():  # durch Gleitsteine kommt er nicht hindurch
            s_left, s_top, s_right, s_bottom = slider.bounds_float()
            if left < s_right - 0.01 and right > s_left + 0.01 and top < s_bottom - 0.01 and bottom > s_top + 0.01:
                return False
        for col in range(int(left // size), int((right - 0.01) // size) + 1):
            for row in range(int(top // size), int((bottom - 0.01) // size) + 1):
                if self.level.is_solid_at(col, row):
                    return False
                if water and (col, row) in self.level.water_cells:
                    return False
        return True

    def _bodies_at(self, center, skip=(), bodies=None):
        """Andere Gegner, in denen sein Körper mit der Mitte an dieser Stelle stecken würde
        (bodies: nur unter diesen suchen, siehe enemy_bodies.near)"""
        w, h = self.width / 2, self.height / 2
        return enemy_bodies.hits(self.level, (center[0] - w, center[1] - h, center[0] + w, center[1] + h),
                                 skip=(self,) + tuple(skip), bodies=bodies)

    def _clear_line(self, start, end):
        """Kann er auf gerader Linie von start nach end fliegen, ohne an einen Block zu kommen?
        Geprüft wird alle 8 px mit seinem ganzen Körper."""
        offset = pygame.Vector2(end) - pygame.Vector2(start)
        steps = max(1, int(offset.length() // 8))
        for i in range(1, steps + 1):
            if not self._box_free(pygame.Vector2(start) + offset * (i / steps)):
                return False
        return True

    # ---------------------------------------------------------------- Zeichnen

    def _face(self, target):
        """Beim Jagen schaut er den Stein an, sonst in Flugrichtung"""
        if self.state == "home":
            if abs(self.velocity.x) > 5:
                self.facing_right = self.velocity.x > 0
        elif abs(target.x - self.center.x) > 2:
            self.facing_right = target.x > self.center.x

    def _animate(self, delta):
        """Flügelschlag: zwischen den beiden Bildern wechseln (je nach Zustand schneller)"""
        if self.state == "dive":
            self.frame = 1  # beim Herabstoßen legt er den Flügel an (forest_guard2.png)
            return
        self.frame_timer += delta * self.FLAP[self.state]
        if self.frame_timer >= config.GUARD_FRAME_TIME:
            self.frame_timer %= config.GUARD_FRAME_TIME
            self.frame += 1

    def _drop_leaves(self, delta):
        """Ab und zu fällt ein Blatt (in den Zauberbergen: Staub) von seinem Flügel - beim schnellen
        Fliegen viele"""
        self.leaf_timer -= delta
        if self.leaf_timer > 0 or self.particle_system is None:
            return
        self.leaf_timer = random.uniform(*self.LEAF_INTERVAL[self.state])
        wing = 12 if not self.facing_right else -12  # der Flügel ist hinten
        for _ in range(2 if self.style == "butterfly" else 1):  # Staub: immer zwei Körner auf einmal
            self._spawn_leaf(self.center.x + wing + random.uniform(-5, 5), self.center.y + random.uniform(-2, 8),
                             -self.velocity.x * 0.15 + random.uniform(-25, 25),
                             -self.velocity.y * 0.1 + random.uniform(-25, 5), random.uniform(1.1, 1.9))

    def _spawn_leaf(self, x, y, vx, vy, lifetime):
        """Ein Blatt - in den Zauberbergen ein babyblaues Staubkorn"""
        particles = self.particle_system
        if self.style == "butterfly":
            leaf = DustParticle(x, y - 4, vx, vy, lifetime)  # (die Flügel sind etwas höher)
        else:
            leaf = LeafParticle(self.level, x, y, vx, vy, lifetime)
        if hasattr(particles, "add"):
            particles.add(leaf)
        else:
            particles.particles.append(leaf)

    def render(self, surface, camera_offset):
        if self.is_dead:
            return
        art = load_art(self.style)
        x = self.center.x - camera_offset[0]
        y = self.center.y - camera_offset[1]
        if self.state == "windup":
            x += math.sin(self.time * 70.0) * 1.5  # zittert vor dem Herabstoßen
        elif self.state != "dive":
            y += math.sin(self.time * 4.0) * 2.0  # sanftes Auf und Ab
        frames = art["frames"]
        if frames is None:  # ohne Bilder: grünes Rechteck
            self._render_light(surface, art, x, y)
            rect = pygame.Rect(0, 0, int(self.width), int(self.height))
            rect.center = (int(x), int(y))
            pygame.draw.rect(surface, (25, 126, 52), rect)
            return
        self._render_light(surface, art, x, y)
        images = frames[self.facing_right]
        image = images[self.frame % len(images)]
        body_x, body_y = art["body_center"]
        if self.facing_right:
            body_x = image.get_width() - body_x
        surface.blit(image, (int(x - body_x), int(y - body_y)))

    def _render_light(self, surface, art, x, y):
        """Sein Leuchten (hellt alles um ihn herum auf): sanft pulsierend - vor dem Herabstoßen hell"""
        if self.state == "windup":
            light = art["light"]["windup"]
        elif self.state == "dive":
            light = art["light"]["dive"]
        else:
            light = art["light"]["high" if math.sin(self.time * 3.0) > 0 else "low"]
        surface.blit(light, (int(x - light.get_width() / 2), int(y - light.get_height() / 2)),
                     special_flags=pygame.BLEND_RGB_ADD)
