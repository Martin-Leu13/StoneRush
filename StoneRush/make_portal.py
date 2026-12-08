"""
Erzeugt die animierte Portal-Textur fürs Ziel: assets/portal.png

Starten:   .venv\\Scripts\\python make_portal.py

Die Datei ist ein Streifen aus FRAMES Bildern nebeneinander, jedes 28 x 42 Pixel groß
(passt genau aufs Ziel: 2 x 3 Blöcke, gleich grob verpixelt wie die Steinblöcke).
Ein grüner Wirbel dreht sich, Partikel fliegen in einer Spirale von außen hinein.
Die Animation läuft ohne Ruckeln immer im Kreis (letztes Bild passt zum ersten).
"""
import math
import os
import random
import pygame

WIDTH, HEIGHT = 28, 42
FRAMES = 24
FPS = 12  # so schnell spielt das Spiel die Bilder ab (siehe world/level.py)

# Farben (wenige, wie bei Pixel-Art)
OUTLINE = (10, 52, 26)
DARK = (18, 92, 44)
MID = (32, 150, 62)
BRIGHT = (72, 212, 92)
LIGHT = (156, 255, 142)
CORE = (228, 255, 214)
SHADES = [DARK, MID, BRIGHT, LIGHT, CORE]

# Form des Portals: stehendes Oval, unten auf dem Boden
CX, CY = WIDTH / 2, 24.0
RX, RY = 9.5, 15.5  # etwas Platz außen herum für die anfliegenden Partikel
ARMS = 3  # Wirbel-Arme

PARTICLES = 18
SEED = 7


def _ellipse_distance(x, y):
    """0 = Mitte, 1 = Rand des Ovals (für die Mitte des Pixels x, y), dazu der Winkel"""
    u = (x + 0.5 - CX) / RX
    v = (y + 0.5 - CY) / RY
    return math.hypot(u, v), math.atan2(v, u)


def _vortex_color(d, angle, t):
    """Farbe im Inneren: zur Mitte hin heller, dazu sich drehende Spiral-Arme"""
    phase = 2 * math.pi * 2 * t  # pro Durchlauf zwei Arm-Abstände weiter -> nahtlos
    swirl = math.sin(ARMS * angle + 7.5 * d - phase)
    light = 0.12 + 0.8 * (1 - d) ** 1.6 + (0.24 * swirl if d > 0.14 else 0)
    level = min(len(SHADES) - 1, max(0, int(light * len(SHADES))))
    return SHADES[level]


def _rim_color(angle, t):
    """Leuchtender Rand, auf dem ein hellerer Schimmer umläuft"""
    shimmer = math.sin(2 * angle - 2 * math.pi * t) + 0.6 * math.sin(5 * angle + 4 * math.pi * t)
    return LIGHT if shimmer > 0.9 else BRIGHT


def _particles():
    rng = random.Random(SEED)
    result = []
    for i in range(PARTICLES):
        result.append({
            "offset": (i + rng.uniform(-0.3, 0.3)) / PARTICLES,  # wann im Durchlauf er startet
            "angle": rng.uniform(0, 2 * math.pi),
            "start": rng.uniform(1.25, 1.5),  # Start außerhalb des Ovals
            "turns": rng.uniform(0.8, 1.2),   # so oft dreht er sich bis zur Mitte
        })
    return result


def _particle_position(particle, t):
    """Position auf der Spirale: wird zur Mitte hin immer schneller (wie ein Strudel)"""
    p = (t + particle["offset"]) % 1.0
    r = particle["start"] * (1 - p ** 2.2)  # erst langsam heran, dann schnell hinein
    angle = particle["angle"] - 2 * math.pi * particle["turns"] * p ** 1.5
    return CX + r * RX * math.cos(angle) - 0.5, CY + r * RY * math.sin(angle) - 0.5, r


def make_frame(t, particles):
    frame = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    frame.fill((0, 0, 0, 0))
    for y in range(HEIGHT):
        for x in range(WIDTH):
            d, angle = _ellipse_distance(x, y)
            if d <= 0.86:
                frame.set_at((x, y), _vortex_color(d, angle, t))
            elif d <= 1.0:
                frame.set_at((x, y), _rim_color(angle, t))
            elif d <= 1.13:
                frame.set_at((x, y), OUTLINE)

    # Partikel: heller Kopf, dahinter eine kurze Spur; in der Mitte verschwinden sie
    for particle in particles:
        trail = []
        for back, color in ((0.05, MID), (0.025, BRIGHT), (0.0, None)):
            x, y, r = _particle_position(particle, t - back)
            trail.append((x, y, r, color))
        for x, y, r, color in trail:
            if r < 0.16:
                continue  # schon im Portal verschwunden
            if color is None:
                color = CORE if r > 0.5 else LIGHT
            px, py = round(x), round(y)
            if 0 <= px < WIDTH and 0 <= py < HEIGHT:
                frame.set_at((px, py), color)
    return frame


def make_strip():
    particles = _particles()
    strip = pygame.Surface((WIDTH * FRAMES, HEIGHT), pygame.SRCALPHA)
    strip.fill((0, 0, 0, 0))
    for i in range(FRAMES):
        strip.blit(make_frame(i / FRAMES, particles), (i * WIDTH, 0))
    return strip


def main():
    pygame.init()
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "portal.png")
    pygame.image.save(make_strip(), path)
    print(f"Gespeichert: {path} ({FRAMES} Bilder à {WIDTH}x{HEIGHT})")


if __name__ == "__main__":
    main()
