"""
Erzeugt assets/background3.png: den Hintergrund von Welt 3 (Kanalisation).

Im Stil der anderen Hintergründe (100 x 100 Pixel, flache Farbflächen, wenige Ebenen) und nur
aus den Farben von bricks.png, brickbg.png und moss.png - dazu das Rost-Braun der Baumstämme:
- dunkle Ziegelwand mit schwachen Fugen, oben eine Decke, von der Moos und Schleim tropfen
- ein großer Abwasser-Tunnel und ein kleines Abflussrohr (Steinbogen außen, innen dunkel),
  aus denen grüne Brühe in den Kanal läuft
- ein rostiges Rohr quer unter der Decke und eins senkrecht nach unten
- unten der Abwasserkanal mit Steinkante

Das Bild wird auf 800 x 600 gestreckt (jeder Pixel 8 breit, 6 hoch) - deshalb sind die runden
Öffnungen hier etwas höher als breit, damit sie im Spiel rund aussehen.

Starten:   .venv\\Scripts\\python make_background3.py
"""
import math
import os
import random
import pygame

SIZE = 100
PIXEL_W, PIXEL_H = 8, 6  # so groß wird ein Pixel im Spiel (800 x 600)

WALL = (36, 36, 36)  # Ziegelwand (brickbg.png)
JOINT = (31, 31, 31)  # Fugen, nur schwach zu sehen
CEILING = (24, 24, 24)  # Decke (brickbg.png, dunkel)
STONE = (70, 70, 70)  # Steinbogen und Kanalkante (bricks.png)
STONE_SHADE = (46, 46, 46)  # Schattenseite (bricks.png)
STONE_LIGHT = (59, 59, 59)  # Fugen im Bogen (brickbg.png, hell)
HOLE = (12, 13, 18)  # in den Tunnel hinein: fast schwarz
HOLE_EDGE = (20, 21, 26)  # innerer Rand (etwas heller, wirkt tief)
SLUDGE = (36, 48, 7)  # Abwasser (Moos-Grün aus brickbg.png)
SLUDGE_TOP = (47, 61, 12)  # Wasseroberfläche, Rinnsale (moss.png, dunkel)
SLUDGE_LIGHT = (70, 94, 14)  # Glanz und Spritzer (moss.png)
MOSS_DARK = (24, 31, 6)  # Moos-Flecken auf der Wand (brickbg.png)
RUST = (82, 41, 24)  # Rohr (Baumstamm-Schatten aus background2.png)
RUST_LIGHT = (115, 57, 34)  # Rohr oben (Baumstamm)
RUST_SHADE = (56, 28, 17)  # Rohr unten

# Öffnungen: Mitte (x, y), Radius im Spiel (Pixel), Wasserstand drinnen (0 = Mitte, 1 = unten)
TUNNEL = ((28, 50), 132, 0.45)
OUTLET = ((82, 36), 62, 0.55)
RIM = 0.24  # Breite des Steinbogens (Anteil vom Radius)
RIM_STONES = 14  # so viele Steine hat ein Bogen

PIPE_Y = 11  # oberste Zeile des Querrohrs (5 Zeilen dick)
FLANGES = (6, 45, 94)  # Ringe am Querrohr
DOWN_PIPE_X = 59  # linke Spalte des senkrechten Rohrs (4 Spalten breit)
CHANNEL_Y = 86  # oberste Zeile der Kanalkante
SEED = 11


def _ellipse(center, radius_px):
    """Halbachsen in Bild-Pixeln, damit der Kreis im gestreckten Spiel rund ist"""
    return center[0], center[1], radius_px / PIXEL_W, radius_px / PIXEL_H


def _draw_opening(image, opening):
    """Steinbogen außen, dunkles Loch innen, unten Abwasser. Gibt die Unterkante des Bogens zurück."""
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
                # Steinbogen: unten rechts im Schatten, dazwischen Fugen
                angle = math.atan2(dy, dx)
                stone = (angle + math.pi) / (2 * math.pi) * RIM_STONES
                if abs(stone - round(stone)) * (2 * math.pi * rx / RIM_STONES) < 0.5:
                    color = STONE_SHADE if dx + dy > 0.5 else STONE_LIGHT
                elif dx * 0.5 + dy > 0.55:
                    color = STONE_SHADE
                else:
                    color = STONE
            elif y + 0.5 >= water_y:
                color = SLUDGE_TOP if y == int(water_y) else SLUDGE
            elif d > 0.82:
                color = HOLE_EDGE
            else:
                color = HOLE
            image.set_at((x, y), color)
    return int(cy + ry * outer)


def _draw_stream(image, x, top, width, rng):
    """Rinnsal aus der Öffnung bis in den Kanal, unten ein paar Spritzer"""
    for y in range(top, CHANNEL_Y + 2):
        for i in range(width):
            image.set_at((x + i, y), SLUDGE_LIGHT if i == width // 2 and y % 7 < 4 else SLUDGE_TOP)
    for _ in range(3):
        sx = x + rng.randint(-3, width + 2)
        image.set_at((sx, CHANNEL_Y + rng.randint(1, 2)), SLUDGE_LIGHT)


def _draw_pipe(image):
    """Rostiges Rohr quer unter der Decke (mit Ringen) und eins senkrecht hinunter in den Kanal"""
    rows = (RUST_LIGHT, RUST, RUST, RUST, RUST_SHADE)
    for i, color in enumerate(rows):
        pygame.draw.line(image, color, (0, PIPE_Y + i), (SIZE - 1, PIPE_Y + i))
    for fx in FLANGES:
        for x in range(fx, fx + 2):
            pygame.draw.line(image, RUST_SHADE, (x, PIPE_Y - 1), (x, PIPE_Y + len(rows)))
    # senkrechtes Rohr mit Knie oben und einem Ring in der Mitte
    columns = (RUST_LIGHT, RUST, RUST, RUST_SHADE)
    for i, color in enumerate(columns):
        x = DOWN_PIPE_X + i
        pygame.draw.line(image, color, (x, PIPE_Y + len(rows)), (x, CHANNEL_Y + 2))
    for y in (PIPE_Y + len(rows), 52, 53):
        pygame.draw.line(image, RUST_SHADE, (DOWN_PIPE_X - 1, y), (DOWN_PIPE_X + len(columns), y))


def _draw_ceiling(image, rng):
    """Dunkle Decke, an der Unterkante Moos, das in Tropfen herunterhängt"""
    edge = []
    height = 4.0
    for _ in range(SIZE):
        height = max(3.0, min(5.0, height + rng.uniform(-0.8, 0.8)))
        edge.append(int(round(height)))
    for x in range(SIZE):
        pygame.draw.line(image, CEILING, (x, 0), (x, edge[x]))
        image.set_at((x, edge[x] + 1), SLUDGE_TOP)
    for _ in range(9):  # Tropfen
        x = rng.randrange(SIZE)
        for y in range(edge[x] + 2, edge[x] + 2 + rng.randint(1, 4)):
            image.set_at((x, y), SLUDGE_TOP)


def _draw_bricks(image):
    """Schwache Ziegel-Fugen auf der ganzen Wand (alle 6 Zeilen, Fugen versetzt)"""
    for y in range(0, SIZE, 6):
        pygame.draw.line(image, JOINT, (0, y), (SIZE - 1, y))
        offset = 0 if (y // 6) % 2 == 0 else 6
        for x in range(offset, SIZE, 12):
            pygame.draw.line(image, JOINT, (x, y), (x, y + 5))


def _draw_moss_patches(image, rng):
    """Moos wächst in ein paar Fugen (wie bei bricks.png): ein Stück die Fuge entlang,
    an einer Stelle hängt es einen Pixel herunter"""
    for x, row in ((2, 13), (47, 11), (69, 13), (88, 10), (40, 4), (12, 5)):
        y = row * 6
        length = rng.randint(4, 7)
        pygame.draw.line(image, MOSS_DARK, (x, y), (min(SIZE - 1, x + length), y))
        image.set_at((x + rng.randint(1, length - 1), y + 1), MOSS_DARK)


def _draw_channel(image, rng):
    """Unten der Kanal: Steinkante, darunter Abwasser mit ein paar hellen Streifen"""
    pygame.draw.line(image, STONE, (0, CHANNEL_Y), (SIZE - 1, CHANNEL_Y))
    pygame.draw.line(image, STONE_SHADE, (0, CHANNEL_Y + 1), (SIZE - 1, CHANNEL_Y + 1))
    for y in range(CHANNEL_Y + 2, SIZE):
        pygame.draw.line(image, SLUDGE, (0, y), (SIZE - 1, y))
    pygame.draw.line(image, SLUDGE_TOP, (0, CHANNEL_Y + 2), (SIZE - 1, CHANNEL_Y + 2))
    for _ in range(9):
        x, y = rng.randrange(SIZE), rng.randrange(CHANNEL_Y + 4, SIZE)
        length = rng.randint(3, 7)
        pygame.draw.line(image, SLUDGE_TOP, (x, y), (min(SIZE - 1, x + length), y))


def make_background():
    rng = random.Random(SEED)
    image = pygame.Surface((SIZE, SIZE))
    image.fill(WALL)
    _draw_bricks(image)
    _draw_moss_patches(image, rng)
    _draw_ceiling(image, rng)
    _draw_channel(image, rng)
    _draw_pipe(image)
    tunnel_bottom = _draw_opening(image, TUNNEL)
    outlet_bottom = _draw_opening(image, OUTLET)
    _draw_stream(image, TUNNEL[0][0] - 3, tunnel_bottom - 1, 6, rng)
    _draw_stream(image, OUTLET[0][0] - 1, outlet_bottom - 1, 2, rng)
    return image


def main():
    pygame.init()
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "background3.png")
    pygame.image.save(make_background(), path)
    print("gespeichert:", path)


if __name__ == "__main__":
    main()
