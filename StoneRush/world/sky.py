"""
Himmel mit Farbverlauf und Wolken, die von rechts nach links ziehen.

Die Wolken erscheinen NUR im blauen Himmel des Hintergrundbilds: Berge und Büsche werden
nach den Wolken noch einmal darübergezeichnet, so ziehen die Wolken hinter ihnen vorbei.
Titel, Levelauswahl und Spiel benutzen denselben Himmel - die Wolken ziehen beim
Bildschirmwechsel einfach weiter.

Im Wald (Welt 2) gibt es keinen Himmel: dort fallen stattdessen Blätter aus den Baumkronen.
"""
import math
import random
import pygame
import config
from sprite_manager import SpriteManager
from systems.effects import make_light_rays, make_vignette
from world.biome import BIOMES

SKY_COLOR = (0, 51, 255)  # die Himmelsfarbe im Hintergrundbild (assets/background.png)
SKY_TOP = (0, 44, 228)  # Farbverlauf: oben etwas dunkler ...
SKY_HORIZON = (96, 166, 255)  # ... unten am Horizont heller

CLOUD_PIXEL = 4  # eine Wolke ist Pixel-Art: jedes Wolken-Pixel ist 4x4 Bildschirm-Pixel groß

# Wolken als Pixel-Art: L = Licht (obere Kante), B = Wolke, S = Schatten (Unterseite)
CLOUD_SHAPES = {
    "big1": """
..........LLLLL...........
........LLBBBBBLL.........
...LLLLLBBBBBBBBBL.LLLL...
..LBBBBBBBBBBBBBBBLBBBBL..
.LBBBBBBBBBBBBBBBBBBBBBBL.
LBBBBBBBBBBBBBBBBBBBBBBBBL
LBBBBBBBBBBBBBBBBBBBBBBBBS
.SSBBBBBBBBBBBBBBBBBBBBSS.
...SSSSSSSSSSSSSSSSSSSS...""",
    "big2": """
......LLLL............
....LLBBBBLL..LLLL....
...LBBBBBBBBLLBBBBL...
.LLBBBBBBBBBBBBBBBBLL.
LBBBBBBBBBBBBBBBBBBBBL
LBBBBBBBBBBBBBBBBBBBBS
.SSBBBBBBBBBBBBBBBBSS.
...SSSSSSSSSSSSSSSS...""",
    "medium": """
.....LLLL.......
...LLBBBBLLLL...
..LBBBBBBBBBBL..
.LBBBBBBBBBBBBL.
LBBBBBBBBBBBBBBS
.SSSSSSSSSSSSSS.""",
    "small1": """
...LLL.....
.LLBBBLLL..
LBBBBBBBBL.
LBBBBBBBBBS
.SSSSSSSSS.""",
    "small2": """
....LLLL.....
.LLLBBBBLLL..
LBBBBBBBBBBBL
.SSSSSSSSSSS.""",
}

# Zwei Ebenen: hinten kleine, blasse, langsame Wolken - vorne große, weiße, schnellere
LAYERS = [
    # Anzahl, Formen, Geschwindigkeit (Pixel/s), Farben für L, B, S
    {"count": 4, "shapes": ("medium", "small1", "small2"), "speed": (5, 9),
     "colors": {"L": (204, 220, 255), "B": (176, 198, 255), "S": (142, 170, 248)}},
    {"count": 3, "shapes": ("big1", "big2", "medium"), "speed": (13, 22),
     "colors": {"L": (255, 255, 255), "B": (234, 241, 255), "S": (192, 208, 244)}},
]


LEAF_PIXEL = 3  # ein Blatt-Pixel ist 3x3 Bildschirm-Pixel groß
LEAF_COUNT = 14
# Blätter als Pixel-Art: L = hell, D = dunkel (Blattader / Schatten)
LEAF_SHAPES = [
    """
..LL
.LLD
LLD.
D...""",
    """
.LL.
LLLD
.DD.""",
    """
LL..
LDL.
.LDL
...D""",
]
LEAF_COLORS = [
    # (Gewicht, L, D): meist grün wie die Baumkronen, manchmal ein gelbes oder oranges Blatt
    (5, (46, 150, 62), (15, 104, 38)),
    (3, (88, 178, 64), (34, 124, 44)),
    (1, (214, 176, 52), (160, 112, 30)),
    (1, (210, 110, 40), (150, 66, 26)),
]


class Cloud:
    def __init__(self, image, x, y, speed):
        self.image = image
        self.x = x
        self.y = y
        self.speed = speed


class Leaf:
    """Ein fallendes Blatt: sinkt langsam, pendelt hin und her und dreht sich dabei um"""

    def __init__(self, images, x, y, rng):
        self.images = images  # (normal, gespiegelt)
        self.x = x
        self.y = y
        self.fall = rng.uniform(22, 42)  # px/s nach unten
        self.drift = rng.uniform(-14, -4)  # leichter Wind nach links
        self.swing = rng.uniform(14, 30)  # so weit pendelt es (px)
        self.swing_speed = rng.uniform(1.2, 2.2)
        self.phase = rng.uniform(0, 2 * math.pi)
        self.time = 0.0

    def screen_pos(self):
        return int(self.x + math.sin(self.time * self.swing_speed + self.phase) * self.swing), int(self.y)

    def image(self):
        # beim Umkehren des Pendelns kippt das Blatt auf die andere Seite
        return self.images[0 if math.cos(self.time * self.swing_speed + self.phase) > 0 else 1]


class Sky:
    """Hintergrundbild mit Farbverlauf im Himmel und ziehenden Wolken (im Wald: fallende Blätter)"""

    _shared = {}

    @classmethod
    def shared(cls, size=(config.WINDOW_WIDTH, config.WINDOW_HEIGHT), biome=0):
        """Ein Himmel pro Welt für alle Bildschirme (die Wolken ziehen beim Wechsel weiter)"""
        key = (tuple(size), biome)
        sky = cls._shared.get(key)
        if sky is None:
            sky = cls._shared[key] = cls(size, biome=biome)
        return sky

    def __init__(self, size, seed=3, biome=0):
        self.width, self.height = size
        self.rng = random.Random(seed)
        self.biome = biome
        source = SpriteManager().get_biome_sprite(biome, "background")
        self._build_images(source)
        self.layers = []
        self.leaves = []
        if not BIOMES[biome]["clouds"] or self.front is None:
            self._make_leaves()
            return
        self._cloud_images = {(id(layer), shape): self._make_cloud_image(shape, layer["colors"])
                              for layer in LAYERS for shape in layer["shapes"]}
        for layer in LAYERS:
            clouds = []
            for i in range(layer["count"]):
                # am Anfang schon über den ganzen Himmel verteilt
                x = (i + self.rng.random()) * self.width / layer["count"]
                clouds.append(self._new_cloud(layer, x))
            self.layers.append((layer, clouds))

    # ---------------------------------------------------------------- Bilder

    def _build_images(self, source):
        """Hintergrund mit Farbverlauf, Lichtstrahlen und Vignette (hinten) und derselbe ohne Himmel
        (vorne: wird nur dort, wo gerade Wolken sind, über die Wolken gezeichnet)"""
        src_w, src_h = source.get_size()
        size = (self.width, self.height)
        small = source.copy()
        mask = pygame.Surface((src_w, src_h), pygame.SRCALPHA)  # weiß, im Himmel durchsichtig
        mask.fill((255, 255, 255, 255))
        sky_rows = [y for y in range(src_h) for x in range(src_w) if source.get_at((x, y))[:3] == SKY_COLOR]
        lowest = max(sky_rows) if sky_rows else src_h - 1
        for y in range(src_h):
            t = min(1.0, y / max(1, lowest))
            color = tuple(int(a + (b - a) * t * t) for a, b in zip(SKY_TOP, SKY_HORIZON))
            for x in range(src_w):
                if source.get_at((x, y))[:3] == SKY_COLOR:
                    small.set_at((x, y), color)
                    mask.set_at((x, y), (255, 255, 255, 0))

        full = pygame.transform.scale(small, size)
        if config.EFFECTS:
            if BIOMES[self.biome].get("light_rays", True):  # (in den Ruinen von Welt 3 keine)
                rays, pos = make_light_rays(size)
                full.blit(rays, pos)
            full.blit(make_vignette(size), (0, 0))
        self.background = full.convert()

        if not sky_rows:
            # kein Himmel im Bild (Wald): keine Wolken
            self.cloud_band = 0
            self.front = None
            return

        # nur der obere Streifen, in dem es Himmel gibt (darunter kommen keine Wolken hin)
        self.cloud_band = (lowest + 1) * self.height // src_h
        front = full.convert_alpha()
        front.blit(pygame.transform.scale(mask, size), (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        self.front = front.subsurface((0, 0, self.width, self.cloud_band)).copy()

    @staticmethod
    def _make_cloud_image(shape, colors, pixel=CLOUD_PIXEL):
        """Pixel-Bild (Wolke aus CLOUD_SHAPES oder ein Blatt-Muster) in den angegebenen Farben"""
        rows = CLOUD_SHAPES.get(shape, shape).strip().splitlines()
        image = pygame.Surface((max(len(row) for row in rows) * pixel, len(rows) * pixel), pygame.SRCALPHA)
        for y, row in enumerate(rows):
            for x, char in enumerate(row):
                if char in colors:
                    image.fill(colors[char], (x * pixel, y * pixel, pixel, pixel))
        return image

    def _make_leaves(self):
        """Blätter in allen Farben und Formen, am Anfang schon über das ganze Bild verteilt"""
        images = []
        colors = BIOMES[self.biome].get("leaves", LEAF_COLORS)  # Welt 3: Moos-Flocken
        for shape in LEAF_SHAPES:
            for weight, light, dark in colors:
                image = self._make_cloud_image(shape, {"L": light, "D": dark}, LEAF_PIXEL)
                images += [(image, pygame.transform.flip(image, True, False))] * weight
        self._leaf_images = images
        for i in range(LEAF_COUNT):
            x = self.rng.uniform(0, self.width + 60)
            y = (i + self.rng.random()) * self.height / LEAF_COUNT - 20
            self.leaves.append(Leaf(self.rng.choice(images), x, y, self.rng))

    def _new_leaf(self):
        """Neues Blatt oben aus den Baumkronen (auch etwas rechts vom Bild: der Wind weht nach links)"""
        return Leaf(self.rng.choice(self._leaf_images), self.rng.uniform(0, self.width + 80),
                    self.rng.uniform(-30, -14), self.rng)

    def _new_cloud(self, layer, x):
        image = self._cloud_images[(id(layer), self.rng.choice(layer["shapes"]))]
        top = max(0, self.cloud_band - image.get_height() - 30)
        y = self.rng.randint(4, max(5, min(top, self.cloud_band * 2 // 3)))
        return Cloud(image, x, y, self.rng.uniform(*layer["speed"]))

    # ---------------------------------------------------------------- Ablauf

    def update(self, delta):
        for layer, clouds in self.layers:
            for i, cloud in enumerate(clouds):
                cloud.x -= cloud.speed * delta  # von rechts nach links
                if cloud.x + cloud.image.get_width() < 0:
                    # links raus -> neue Wolke kommt rechts herein
                    clouds[i] = self._new_cloud(layer, self.width + self.rng.uniform(0, 160))
        for i, leaf in enumerate(self.leaves):
            leaf.time += delta
            leaf.y += leaf.fall * delta
            leaf.x += leaf.drift * delta
            if leaf.y > self.height + 10 or leaf.x < -60:
                self.leaves[i] = self._new_leaf()  # unten oder links raus -> neues Blatt oben

    def render(self, surface):
        surface.blit(self.background, (0, 0))
        for leaf in self.leaves:
            surface.blit(leaf.image(), leaf.screen_pos())
        band = self.cloud_band
        for _, clouds in self.layers:
            for cloud in clouds:
                rect = pygame.Rect(int(cloud.x), cloud.y, *cloud.image.get_size()).clip((0, 0, self.width, band))
                if not rect.width or not rect.height:
                    continue  # nicht im Himmels-Streifen
                surface.blit(cloud.image, rect, (rect.x - int(cloud.x), rect.y - cloud.y, rect.width, rect.height))
                # Berge/Büsche an dieser Stelle wieder davor: die Wolke bleibt nur im Blauen sichtbar
                surface.blit(self.front, rect, rect)
