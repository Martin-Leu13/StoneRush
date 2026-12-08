"""
Himmel mit Farbverlauf und Wolken, die von rechts nach links ziehen.

Die Wolken erscheinen NUR im blauen Himmel des Hintergrundbilds: Berge und Büsche werden
nach den Wolken noch einmal darübergezeichnet, so ziehen die Wolken hinter ihnen vorbei.
Titel, Levelauswahl und Spiel benutzen denselben Himmel - die Wolken ziehen beim
Bildschirmwechsel einfach weiter.
"""
import random
import pygame
import config
from sprite_manager import SpriteManager
from systems.effects import make_light_rays, make_vignette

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


class Cloud:
    def __init__(self, image, x, y, speed):
        self.image = image
        self.x = x
        self.y = y
        self.speed = speed


class Sky:
    """Hintergrundbild mit Farbverlauf im Himmel und ziehenden Wolken"""

    _shared = {}

    @classmethod
    def shared(cls, size=(config.WINDOW_WIDTH, config.WINDOW_HEIGHT)):
        """Ein Himmel für alle Bildschirme (die Wolken ziehen beim Wechsel weiter)"""
        sky = cls._shared.get(size)
        if sky is None:
            sky = cls._shared[size] = cls(size)
        return sky

    def __init__(self, size, seed=3):
        self.width, self.height = size
        self.rng = random.Random(seed)
        source = SpriteManager().get_sprite("background")
        self._build_images(source)
        self._cloud_images = {(id(layer), shape): self._make_cloud_image(shape, layer["colors"])
                              for layer in LAYERS for shape in layer["shapes"]}
        self.layers = []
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
            rays, pos = make_light_rays(size)
            full.blit(rays, pos)
            full.blit(make_vignette(size), (0, 0))
        self.background = full.convert()

        # nur der obere Streifen, in dem es Himmel gibt (darunter kommen keine Wolken hin)
        self.cloud_band = (lowest + 1) * self.height // src_h
        front = full.convert_alpha()
        front.blit(pygame.transform.scale(mask, size), (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        self.front = front.subsurface((0, 0, self.width, self.cloud_band)).copy()

    @staticmethod
    def _make_cloud_image(shape, colors):
        """Pixel-Wolke aus CLOUD_SHAPES in den Farben der Ebene"""
        rows = CLOUD_SHAPES[shape].strip().splitlines()
        image = pygame.Surface((len(rows[0]) * CLOUD_PIXEL, len(rows) * CLOUD_PIXEL), pygame.SRCALPHA)
        for y, row in enumerate(rows):
            for x, char in enumerate(row):
                if char in colors:
                    image.fill(colors[char], (x * CLOUD_PIXEL, y * CLOUD_PIXEL, CLOUD_PIXEL, CLOUD_PIXEL))
        return image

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

    def render(self, surface):
        surface.blit(self.background, (0, 0))
        band = self.cloud_band
        for _, clouds in self.layers:
            for cloud in clouds:
                rect = pygame.Rect(int(cloud.x), cloud.y, *cloud.image.get_size()).clip((0, 0, self.width, band))
                if not rect.width or not rect.height:
                    continue  # nicht im Himmels-Streifen
                surface.blit(cloud.image, rect, (rect.x - int(cloud.x), rect.y - cloud.y, rect.width, rect.height))
                # Berge/Büsche an dieser Stelle wieder davor: die Wolke bleibt nur im Blauen sichtbar
                surface.blit(self.front, rect, rect)
