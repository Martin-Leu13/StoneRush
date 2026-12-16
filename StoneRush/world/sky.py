"""
Himmel mit Farbverlauf und Wolken, die von rechts nach links ziehen.

Die Wolken erscheinen NUR im blauen Himmel des Hintergrundbilds: Berge und Büsche werden
nach den Wolken noch einmal darübergezeichnet, so ziehen die Wolken hinter ihnen vorbei.
Titel, Levelauswahl und Spiel benutzen denselben Himmel - die Wolken ziehen beim
Bildschirmwechsel einfach weiter.

Im Wald (Welt 2) gibt es keinen Himmel: dort fallen stattdessen Blätter aus den Baumkronen.

In der Wüste (Welt 4) wird Martins gepunkteter Himmel ein weicher Farbverlauf über alle
Bildschirm-Zeilen. Aus der Sonne kommen Strahlen, um sie herum leuchtet es (langsam pulsierend),
und die heiße Luft flimmert (systems/effects.py: HeatHaze).

In den Zauberbergen (Welt 5) hat der Himmel eine andere Farbe ("sky_color" in world/biome.py)
und einen eigenen Farbverlauf ("sky_gradient"), sonst ist alles wie in Welt 1.
"""
import math
import random
import pygame
import config
from sprite_manager import SpriteManager
from systems.effects import (make_light_rays, make_vignette, make_sun_rays, make_halo, make_sun_corona,
                             SunGlow, HeatHaze)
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
        self.time = 0.0
        self.heat = None  # Hitzeflimmern (Wüste)
        self.sun_glow = None  # pulsierendes Leuchten um die Sonne (Wüste)
        source = SpriteManager().get_biome_sprite(biome, "background")
        self._build_images(source)
        self.layers = []
        self.leaves = []
        if not BIOMES[biome]["clouds"] or self.front is None:
            self._make_leaves()
            return
        # (in der Wüste eigene Wolkenfarben, siehe world/biome.py)
        colors = BIOMES[biome].get("sky", {}).get("cloud_colors", [layer["colors"] for layer in LAYERS])
        self._cloud_images = {(id(layer), shape): self._make_cloud_image(shape, layer_colors)
                              for layer, layer_colors in zip(LAYERS, colors) for shape in layer["shapes"]}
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
        if "sky" in BIOMES[self.biome]:
            self._build_smooth_sky(source, BIOMES[self.biome]["sky"])  # Wüste
            return
        src_w, src_h = source.get_size()
        size = (self.width, self.height)
        small = source.copy()
        mask = pygame.Surface((src_w, src_h), pygame.SRCALPHA)  # weiß, im Himmel durchsichtig
        mask.fill((255, 255, 255, 255))
        biome = BIOMES[self.biome]
        sky_color = tuple(biome.get("sky_color", SKY_COLOR))  # Welt 5: hellblauer Himmel
        top, horizon = biome.get("sky_gradient", (SKY_TOP, SKY_HORIZON))
        sky_rows = [y for y in range(src_h) for x in range(src_w) if source.get_at((x, y))[:3] == sky_color]
        lowest = max(sky_rows) if sky_rows else src_h - 1
        for y in range(src_h):
            t = min(1.0, y / max(1, lowest))
            color = tuple(int(a + (b - a) * t * t) for a, b in zip(top, horizon))
            for x in range(src_w):
                if source.get_at((x, y))[:3] == sky_color:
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

    def _build_smooth_sky(self, source, sky):
        """Wüste: Statt Martins gepunktetem Himmel ein weicher Farbverlauf (jede Bildschirm-Zeile
        eigene Farbe), Leuchten um die Sonne, Strahlen aus der Sonne, warme Vignette. Die Sonne
        selbst (das Gelbe) bleibt gepixelt, ihr gepunkteter Kranz (hellgelb, weiß) wird ein weicher
        Farbverlauf. Die Sonne gehört zum Himmel (die Wolken ziehen vor ihr vorbei), nur die Dünen
        sind vorne."""
        src_w, src_h = source.get_size()
        size = (self.width, self.height)
        sky_colors = {tuple(c) for c in sky["colors"]}
        sun_colors = [tuple(c) for c in sky.get("sun", ())]
        picture = source.convert_alpha()  # Sonne und Dünen (der Himmel wird durchsichtig)
        mask = pygame.Surface((src_w, src_h), pygame.SRCALPHA)  # weiß nur bei den Dünen
        mask.fill((255, 255, 255, 255))
        lowest, sun, corona = -1, [], []
        for y in range(src_h):
            for x in range(src_w):
                color = tuple(source.get_at((x, y))[:3])
                if color in sky_colors:
                    picture.set_at((x, y), (0, 0, 0, 0))
                    mask.set_at((x, y), (255, 255, 255, 0))
                    lowest = y
                elif color in sun_colors:
                    mask.set_at((x, y), (255, 255, 255, 0))
                    if color == sun_colors[0]:
                        sun.append((x, y))  # das Gelbe der Sonne: bleibt gepixelt
                    else:
                        picture.set_at((x, y), (0, 0, 0, 0))  # Kranz: wird ein weicher Verlauf
                        corona.append((x, y))
        if sun:
            # Sonne symmetrisch machen: jedes gelbe Pixel auch links/rechts und oben/unten gespiegelt
            # (in Martins Bild fehlt oben links ein Pixel, dann sieht die Sonne schief aus)
            left, right = min(x for x, _ in sun), max(x for x, _ in sun)
            top, bottom = min(y for _, y in sun), max(y for _, y in sun)
            shape = set(sun)
            for x, y in sun:
                shape |= {(left + right - x, y), (x, top + bottom - y), (left + right - x, top + bottom - y)}
            for x, y in shape - set(sun):
                picture.set_at((x, y), (*sun_colors[0], 255))
                mask.set_at((x, y), (255, 255, 255, 0))
                if (x, y) in corona:
                    corona.remove((x, y))
            sun = sorted(shape)
        if lowest < 0:
            lowest = src_h - 1
        horizon = (lowest + 1) * self.height // src_h  # unter dieser Bildschirm-Zeile gibt es keinen Himmel

        # weicher Farbverlauf: jede Zeile bis zum Horizont ihre eigene Farbe
        full = pygame.Surface(size)
        stops = sky["gradient"]
        for y in range(self.height):
            t = min(1.0, y / max(1, horizon - 1))
            for (t0, c0), (t1, c1) in zip(stops, stops[1:]):
                if t <= t1:
                    f = (t - t0) / max(1e-6, t1 - t0)
                    break
            full.fill(tuple(round(a + (b - a) * f) for a, b in zip(c0, c1)), (0, y, self.width, 1))

        scale_x, scale_y = self.width / src_w, self.height / src_h
        if sun:
            center = (sum(x for x, _ in sun) / len(sun) * scale_x + scale_x / 2,
                      sum(y for _, y in sun) / len(sun) * scale_y + scale_y / 2)
            radius = int((max(x for x, _ in sun) - min(x for x, _ in sun) + 1) * scale_x / 2)
            glow = make_halo((radius * 9, radius * 9), (255, 250, 222), 255)  # warm-weißer Schein
            full.blit(glow, glow.get_rect(center=(int(center[0]), int(center[1]))))
            if config.EFFECTS and BIOMES[self.biome].get("light_rays", True):
                rays, pos = make_sun_rays(size, center, reach=self.width * 0.75)
                full.blit(rays, pos)
            # weicher Kranz um die Sonne, so groß wie Martins gepunkteter Kranz (Radien in Bild-Pixeln)
            mx, my = center[0] / scale_x, center[1] / scale_y
            inner = (max(x for x, _ in sun) - min(x for x, _ in sun) + 1) / 2
            distances = sorted(math.hypot(x + 0.5 - mx, y + 0.5 - my) for x, y in corona)
            outer = distances[int(len(distances) * 0.9)] if distances else inner + 4
            ring = make_sun_corona((scale_x, scale_y), inner, max(inner + 1, outer))
            full.blit(ring, ring.get_rect(center=(int(center[0]), int(center[1]))))
            if config.EFFECTS:
                self.sun_glow = SunGlow(center, radius * 3)
        full.blit(pygame.transform.scale(picture, size), (0, 0))  # Sonne und Dünen
        if config.EFFECTS:
            full.blit(make_vignette(size, sky.get("vignette", (0, 0, 24))), (0, 0))
        self.background = full.convert()

        self.cloud_band = horizon
        front = full.convert_alpha()
        front.blit(pygame.transform.scale(mask, size), (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        self.front = front.subsurface((0, 0, self.width, self.cloud_band)).copy()
        if config.EFFECTS and BIOMES[self.biome].get("heat"):
            # flimmert ab einem Viertel der Höhe, am Horizont und darunter am stärksten
            self.heat = HeatHaze(self.background, self.height // 4, horizon, strength=4.0)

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
        self.time += delta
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
        if self.heat is not None:
            self.heat.render(surface, self.time)  # Wüste: die heiße Luft flimmert
        else:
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
        if self.sun_glow is not None:
            self.sun_glow.render(surface, self.time)
