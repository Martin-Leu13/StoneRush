"""
Erzeugt assets/background3.png: den Hintergrund von Welt 3 (moosige Ziegel-Ruine).

Im Stil der anderen Hintergründe (100 x 100 Pixel, flache Farbflächen, wenige Ebenen) und nur
aus den Farben von bricks.png, brickbg.png und moss.png - dazu das dunkle Nachtblau aus den
Lücken des Wald-Hintergrunds:
- oben hängt Moos herab (wie das Blätterdach im Wald), mit ein paar Ranken
- darunter Ziegel-Säulen mit Bögen dazwischen, durch die man in die Nacht schaut

Starten:   .venv\\Scripts\\python make_background3.py
"""
import os
import random
import pygame

SIZE = 100
NIGHT = (14, 16, 46)  # durch die Bögen (wie die Lücken im Wald)
WALL = (36, 36, 36)  # Mauer über den Bögen (brickbg.png)
WALL_SHADE = (24, 24, 24)  # Schatten unter dem Moos
PILLAR = (70, 70, 70)  # Säule (bricks.png)
PILLAR_SIDE = (46, 46, 46)  # Schattenseite der Säule
MOSS = (70, 94, 14)  # Moos (moss.png)
MOSS_DARK = (47, 61, 12)  # Unterkante, Ranken und Polster auf den Säulen (moss.png, dunkel)

PERIOD = 25  # alle 25 Pixel eine Säule
PILLAR_WIDTH = 12
SHADE_WIDTH = 4
ARCH_TOP = 46  # Scheitel der Bögen
SEED = 7


def _moss_edge(rng):
    """Unterkante des Mooses pro Spalte: sanft wellig zwischen Zeile 24 und 33"""
    edge, height = [], 29.0
    for _ in range(SIZE):
        height += rng.uniform(-1.2, 1.2)
        height = max(24.0, min(33.0, height))
        edge.append(int(height))
    # glätten (keine einzelnen Zacken)
    return [int(round(sum(edge[max(0, x - 2):x + 3]) / len(edge[max(0, x - 2):x + 3]))) for x in range(SIZE)]


def make_background():
    rng = random.Random(SEED)
    image = pygame.Surface((SIZE, SIZE))
    image.fill(WALL)

    # Bögen zwischen den Säulen: unten offen (Nacht), oben rund
    for start in range(-PERIOD, SIZE, PERIOD):
        left, right = start + PILLAR_WIDTH, start + PERIOD  # Öffnung zwischen zwei Säulen
        center = (left + right - 1) / 2
        radius = (right - left) / 2
        for x in range(left, right):
            if not 0 <= x < SIZE:
                continue
            dx = abs(x + 0.5 - (center + 0.5))
            top = ARCH_TOP + radius - (max(0.0, radius ** 2 - dx ** 2)) ** 0.5
            for y in range(int(round(top)), SIZE):
                image.set_at((x, y), NIGHT)
        # dunkler Rand um den Bogen
        for x in range(left - 1, right + 1):
            if not 0 <= x < SIZE:
                continue
            for y in range(ARCH_TOP - 2, SIZE):
                if image.get_at((x, y))[:3] == WALL and any(
                        0 <= x + dx < SIZE and image.get_at((x + dx, y + dy))[:3] == NIGHT
                        for dx, dy in ((1, 0), (-1, 0), (0, 1)) if 0 <= y + dy < SIZE):
                    image.set_at((x, y), WALL_SHADE)

    # Säulen (vorne): helle Seite und Schattenseite
    for start in range(0, SIZE + PERIOD, PERIOD):
        for x in range(start, start + PILLAR_WIDTH):
            if 0 <= x < SIZE:
                color = PILLAR_SIDE if x >= start + PILLAR_WIDTH - SHADE_WIDTH else PILLAR
                pygame.draw.line(image, color, (x, 0), (x, SIZE - 1))

    # Moos oben, mit welliger Unterkante, Schatten darunter und ein paar Ranken
    edge = _moss_edge(rng)
    for x in range(SIZE):
        pygame.draw.line(image, MOSS, (x, 0), (x, edge[x]))
        image.set_at((x, edge[x]), MOSS_DARK)
        for y in range(edge[x] + 1, edge[x] + 3):  # Schatten auf der Mauer unter dem Moos
            if y < SIZE and image.get_at((x, y))[:3] == WALL:
                image.set_at((x, y), WALL_SHADE)
    for _ in range(7):  # Ranken
        x = rng.randrange(SIZE)
        length = rng.randint(5, 14)
        for y in range(edge[x], min(SIZE, edge[x] + length)):
            image.set_at((x, y), MOSS_DARK)
    for start in range(0, SIZE + PERIOD, PERIOD):  # flaches Moos-Polster oben auf den Säulen
        for x in range(start, start + PILLAR_WIDTH - SHADE_WIDTH):
            if 0 <= x < SIZE:
                depth = 1 + (x + start // PERIOD) % 2
                for y in range(edge[x] + 1, edge[x] + 1 + depth):
                    image.set_at((x, y), MOSS_DARK)
    return image


def main():
    pygame.init()
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "background3.png")
    pygame.image.save(make_background(), path)
    print("gespeichert:", path)


if __name__ == "__main__":
    main()
