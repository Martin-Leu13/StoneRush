"""
Erzeugt assets/background3.png: den Hintergrund von Welt 3 (Kanalisation).

Im Stil der anderen Hintergründe (100 x 100 Pixel, große flache Farbflächen, kaum Kleinkram) und
nur aus den Farben von bricks.png, brickbg.png und moss.png - dazu das Braun der Baumstämme:
- dunkle Wand, oben eine Decke mit einem Moos-Streifen und ein paar dicken Tropfen
- ein großer Abwasser-Tunnel und ein kleines Abflussrohr (Steinring außen, innen dunkel),
  aus denen grüne Brühe in den Kanal läuft
- ein rostiges Rohr quer unter der Decke und eins senkrecht nach unten (zwei Farben wie die
  Baumstämme im Wald: hell und Schattenseite)
- unten der Abwasserkanal mit Steinkante

Das Bild wird auf 800 x 600 gestreckt (jeder Pixel 8 breit, 6 hoch) - deshalb sind die runden
Öffnungen hier etwas höher als breit, damit sie im Spiel rund aussehen.

Starten:   .venv\\Scripts\\python make_background3.py
"""
import math
import os
import pygame

SIZE = 100
PIXEL_W, PIXEL_H = 8, 6  # so groß wird ein Pixel im Spiel (800 x 600)

WALL = (36, 36, 36)  # Wand (brickbg.png)
CEILING = (24, 24, 24)  # Decke (brickbg.png, dunkel)
STONE = (70, 70, 70)  # Steinring und Kanalkante (bricks.png)
STONE_SHADE = (46, 46, 46)  # Schattenseite (bricks.png)
HOLE = (14, 15, 20)  # in den Tunnel hinein: fast schwarz
SLUDGE = (36, 48, 7)  # Abwasser (Moos-Grün aus brickbg.png)
SLIME = (47, 61, 12)  # Rinnsale und Moos an der Decke (moss.png, dunkel)
PIPE = (115, 57, 34)  # Rohr (Baumstamm aus background2.png)
PIPE_SHADE = (82, 41, 24)  # Schattenseite des Rohrs (Baumstamm-Schatten)

# Öffnungen: Mitte (x, y), Radius im Spiel (Pixel), Wasserstand drinnen (0 = Mitte, 1 = unten)
TUNNEL = ((28, 50), 132, 0.45)
OUTLET = ((82, 36), 62, 0.55)
RIM = 0.24  # Breite des Steinrings (Anteil vom Radius)

CEILING_HEIGHT = 5  # Zeilen Decke, darunter 2 Zeilen Moos
DRIPS = ((14, 3), (47, 2), (90, 3))  # dicke Tropfen am Moos: Spalte, Länge
PIPE_Y = 12  # oberste Zeile des Querrohrs
PIPE_ROWS = (PIPE, PIPE, PIPE, PIPE_SHADE, PIPE_SHADE)
DOWN_PIPE_X = 58  # linke Spalte des senkrechten Rohrs
DOWN_PIPE_COLUMNS = (PIPE, PIPE, PIPE, PIPE_SHADE, PIPE_SHADE)
CHANNEL_Y = 86  # oberste Zeile der Kanalkante (2 Zeilen Stein, darunter Wasser)


def _ellipse(center, radius_px):
    """Halbachsen in Bild-Pixeln, damit der Kreis im gestreckten Spiel rund ist"""
    return center[0], center[1], radius_px / PIXEL_W, radius_px / PIXEL_H


def _draw_opening(image, opening):
    """Steinring außen (unten rechts im Schatten), dunkles Loch innen, unten Abwasser.
    Gibt die Unterkante des Rings zurück."""
    center, radius_px, water = opening
    cx, cy, rx, ry = _ellipse(center, radius_px)
    outer = 1 + RIM
    water_y = cy + ry * water
    for y in range(SIZE):
        for x in range(SIZE):
            dx, dy = (x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry
            d = math.hypot(dx, dy)
            if d >= outer:
                continue
            if d >= 1:
                color = STONE_SHADE if dx * 0.5 + dy > 0.55 else STONE
            elif y + 0.5 >= water_y:
                color = SLUDGE
            else:
                color = HOLE
            image.set_at((x, y), color)
    return int(cy + ry * outer)


def _draw_stream(image, x, top, width):
    """Rinnsal aus der Öffnung bis in den Kanal"""
    pygame.draw.rect(image, SLIME, (x, top, width, CHANNEL_Y + 2 - top))


def _draw_pipes(image):
    """Rostiges Rohr quer unter der Decke und eins senkrecht hinunter in den Kanal"""
    for i, color in enumerate(PIPE_ROWS):
        pygame.draw.line(image, color, (0, PIPE_Y + i), (SIZE - 1, PIPE_Y + i))
    for i, color in enumerate(DOWN_PIPE_COLUMNS):
        x = DOWN_PIPE_X + i
        pygame.draw.line(image, color, (x, PIPE_Y + 3), (x, CHANNEL_Y + 1))


def _draw_ceiling(image):
    """Dunkle Decke, darunter ein Moos-Streifen mit ein paar dicken Tropfen"""
    pygame.draw.rect(image, CEILING, (0, 0, SIZE, CEILING_HEIGHT))
    pygame.draw.rect(image, SLIME, (0, CEILING_HEIGHT, SIZE, 2))
    for x, length in DRIPS:
        pygame.draw.rect(image, SLIME, (x, CEILING_HEIGHT + 2, 2, length))


def _draw_channel(image):
    """Unten der Kanal: Steinkante (2 Zeilen), darunter Abwasser"""
    pygame.draw.rect(image, STONE, (0, CHANNEL_Y, SIZE, 1))
    pygame.draw.rect(image, STONE_SHADE, (0, CHANNEL_Y + 1, SIZE, 1))
    pygame.draw.rect(image, SLUDGE, (0, CHANNEL_Y + 2, SIZE, SIZE - CHANNEL_Y - 2))


def make_background():
    image = pygame.Surface((SIZE, SIZE))
    image.fill(WALL)
    _draw_ceiling(image)
    _draw_channel(image)
    _draw_pipes(image)
    tunnel_bottom = _draw_opening(image, TUNNEL)
    outlet_bottom = _draw_opening(image, OUTLET)
    _draw_stream(image, TUNNEL[0][0] - 3, tunnel_bottom - 1, 6)
    _draw_stream(image, OUTLET[0][0] - 1, outlet_bottom - 1, 3)
    return image


def main():
    pygame.init()
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "background3.png")
    pygame.image.save(make_background(), path)
    print("gespeichert:", path)


if __name__ == "__main__":
    main()
