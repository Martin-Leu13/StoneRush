"""
Wasser-Bilder: Pixel-Art im selben Raster wie die Steinblöcke (14 x 14 Pixel, auf Blockgröße
vergrößert), halb durchsichtig (config.WATER_ALPHA). Die Wellen ziehen langsam weiter, und die
obersten Wasserfelder bekommen hellen Schaum als Wasseroberfläche.

Eigenes Bild: Liegt assets/water.png im Ordner, wird es statt der erzeugten Bilder benutzt.
"""
import os
import pygame
import config

PIXELS = 14  # so groß ist ein Wasserfeld in Pixel-Art (wie rock.png)
FRAMES = 14  # die Wellen wandern pro Bild einen Pixel weiter -> nach 14 Bildern wie am Anfang
FPS = 3

BODY = (38, 110, 214)
LIGHT = (84, 158, 244)
DARK = (28, 88, 186)
FOAM = (184, 226, 255)

# Wellen-Striche (x, y, Länge) und dunkle Punkte im Wasser
WAVES = [(1, 3, 3), (8, 5, 4), (3, 8, 3), (10, 10, 3), (5, 12, 2)]
SPECKS = [(6, 2), (12, 7), (2, 11), (9, 13)]

_cache = {}


def _draw(frame, top):
    image = pygame.Surface((PIXELS, PIXELS))
    image.fill(BODY)
    for x, y, length in WAVES:
        for i in range(length):
            image.set_at(((x + i + frame) % PIXELS, y), LIGHT)
    for x, y in SPECKS:
        image.set_at(((x - frame) % PIXELS, y), DARK)
    if top:  # Wasseroberfläche: Schaumkrone, die mit den Wellen wandert
        for x in range(PIXELS):
            image.set_at((x, 0), FOAM if (x + frame) % 7 < 4 else LIGHT)
            image.set_at((x, 1), LIGHT if (x + frame + 3) % 7 < 2 else BODY)
    return image


def water_tiles(size):
    """{"body": [Bilder], "top": [Bilder]} für ein Feld der Größe size x size"""
    tiles = _cache.get(size)
    if tiles is not None:
        return tiles
    own = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "water.png")
    tiles = {}
    for kind in ("body", "top"):
        if os.path.exists(own):
            sources = [pygame.image.load(own)]
        else:
            sources = [_draw(frame, kind == "top") for frame in range(FRAMES)]
        frames = []
        for source in sources:
            image = pygame.transform.scale(source, (size, size)).convert()
            image.set_alpha(config.WATER_ALPHA)  # ganzes Bild gleich durchsichtig: schnell zu zeichnen
            frames.append(image)
        tiles[kind] = frames
    _cache[size] = tiles
    return tiles


def water_frame(size, top, ticks=None):
    """Das gerade passende Bild (die Wellen bewegen sich mit der Zeit)"""
    frames = water_tiles(size)["top" if top else "body"]
    if ticks is None:
        ticks = pygame.time.get_ticks()
    return frames[ticks * FPS // 1000 % len(frames)]


STRIP_CELLS = 40  # so viele Wasserfelder nebeneinander passen in einen Streifen (breiter als das Bild)
_strips = {}


def water_strip(size, top, ticks=None):
    """Viele Wasserfelder nebeneinander in einem Bild: Ein ganzes Stück Wasser in einer Zeile
    wird so mit einem einzigen Zeichenbefehl gemalt (im Browser viel schneller als Feld für Feld)"""
    tile = water_frame(size, top, ticks)
    strip = _strips.get(id(tile))
    if strip is None:
        strip = pygame.Surface((size * STRIP_CELLS, size)).convert()
        tile.set_alpha(None)
        for i in range(STRIP_CELLS):
            strip.blit(tile, (i * size, 0))
        tile.set_alpha(config.WATER_ALPHA)
        strip.set_alpha(config.WATER_ALPHA)
        _strips[id(tile)] = strip
    return strip
