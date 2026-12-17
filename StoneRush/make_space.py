"""
Erzeugt assets/space_sky.png: Martins Weltraum von Welt 6 (Raumstation), schöner gestaltet -
wie alle Hintergründe 100 x 100 Pixel-Art (im Spiel ist jeder Pixel 8 breit und 6 hoch).

Es bleibt wie in Martins space.png (assets/space.png): die Erde hat genau seinen Umriss, die Sterne
stehen an seinen Stellen, alles bleibt grob und eher dunkel. Schöner wird:
- der Weltraum: schwarz, nach unten in Stufen dunkle Blau- und Lila-Töne, an den Übergängen
  Pixel-Muster (wie Martins Schachbrett-Punkte), dazu ein paar blau-lila Nebelflecken
- das Leuchten der Atmosphäre: in reinem Blau wie auf Fotos von der Erde - am Rand hell, nach oben
  in Stufen dunkler, bis es im Schwarz verschwindet (auf der Sonnenseite links breiter)
- die Erde: als Kugel gerechnet (zum Horizont hin flacher), große Flächen: Meer in drei Tiefen,
  Land in drei Grüntönen und Sand, Wolken mit weißem Kern und ein Wirbelsturm, Schatten unter den
  Wolken und rechts (weg von der Sonne), zum Horizont hin blauer Dunst
Die Sterne selbst sind NICHT im Bild: Sie funkeln im Spiel (world/sky.py, Martins Sterne aus space.png).

Braucht numpy (nur am PC zum Erzeugen - das Spiel lädt nur das fertige Bild).
Starten:   .venv\\Scripts\\python make_space.py
"""
import os
import numpy as np
import pygame

ROOT = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(ROOT, "assets", "space.png")
TARGET = os.path.join(ROOT, "assets", "space_sky.png")
SIZE = 100
PIXEL_W, PIXEL_H = 8, 6  # so groß wird ein Pixel im Spiel (800 x 600)
SAMPLES = 4  # pro Pixel 4 x 4 Proben (dann wird nach dem Mittelwert eingefärbt)
SEED = 6

# Farben in Martins Bild, die zur Erde gehören (Meer, Wolken, Land, Rand)
EARTH_COLORS = {(59, 131, 232), (195, 227, 230), (37, 126, 104), (9, 0, 255)}

# Weltraum: Stufen von oben (schwarz) bis zur Erde - zwei Farbreihen: lila und blau (Nebel)
SPACE_PURPLE = [(0, 0, 0), (3, 2, 9), (6, 4, 17), (10, 6, 26), (14, 8, 35), (19, 10, 45)]
SPACE_BLUE = [(0, 0, 0), (2, 3, 10), (4, 6, 19), (6, 9, 29), (8, 12, 39), (10, 15, 50)]
# Leuchten der Atmosphäre (reines Blau): bis zu diesem Abstand über der Erde (Bildschirm-Pixel) diese Farbe
GLOW = [(5, (40, 122, 255)), (11, (12, 72, 240)), (19, (4, 42, 190)), (29, (2, 24, 132)), (41, (1, 13, 84)),
        (56, (0, 6, 50))]
SUN = np.array([-0.55, -0.42, 0.72])  # Licht kommt von links oben (vorne)
BAYER = np.array([[0.125, 0.625], [0.875, 0.375]])  # 2 x 2 Pixel-Muster für die Übergänge

# Erde: grobe, eher dunkle Flächen (Martins Farben etwas dunkler) - jede Farbe hat einen Schatten
DEEP = (24, 64, 160)
OCEAN = (44, 104, 204)
SHALLOW = (70, 142, 218)
FOREST = (22, 82, 68)
LAND = (32, 108, 88)
MEADOW = (58, 128, 84)
SAND = (148, 138, 92)
CLOUD = (168, 198, 210)
THICK_CLOUD = (214, 228, 236)
SURFACE = [DEEP, OCEAN, SHALLOW, FOREST, LAND, MEADOW, SAND, CLOUD, THICK_CLOUD]
SHADOW = 0.7  # so dunkel ist der Schatten
RIM = (40, 130, 255)  # Rand der Erde: leuchtendes Blau
HAZE = (24, 86, 220)  # blauer Dunst am Horizont


# ---------------------------------------------------------------- Rauschen (Perlin)

class Noise:
    def __init__(self, seed):
        rng = np.random.default_rng(seed)
        perm = rng.permutation(256)
        self.perm = np.concatenate([perm, perm]).astype(np.int64)
        self.grads = np.array([(1, 1, 0), (-1, 1, 0), (1, -1, 0), (-1, -1, 0), (1, 0, 1), (-1, 0, 1),
                               (1, 0, -1), (-1, 0, -1), (0, 1, 1), (0, -1, 1), (0, 1, -1), (0, -1, -1)], float)

    def _grad(self, h, x, y, z):
        g = self.grads[h % 12]
        return g[..., 0] * x + g[..., 1] * y + g[..., 2] * z

    def __call__(self, x, y, z):
        """Perlin-Rauschen, ungefähr -1 ... 1"""
        p = self.perm
        xi, yi, zi = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64), np.floor(z).astype(np.int64)
        xf, yf, zf = x - xi, y - yi, z - zi
        xi, yi, zi = xi & 255, yi & 255, zi & 255
        u, v, w = (t * t * t * (t * (t * 6 - 15) + 10) for t in (xf, yf, zf))
        a, b = p[xi] + yi, p[xi + 1] + yi
        aa, ab, ba, bb = p[a] + zi, p[a + 1] + zi, p[b] + zi, p[b + 1] + zi

        def lerp(t, m, n):
            return m + t * (n - m)

        x1 = lerp(u, self._grad(p[aa], xf, yf, zf), self._grad(p[ba], xf - 1, yf, zf))
        x2 = lerp(u, self._grad(p[ab], xf, yf - 1, zf), self._grad(p[bb], xf - 1, yf - 1, zf))
        y1 = lerp(v, x1, x2)
        x1 = lerp(u, self._grad(p[aa + 1], xf, yf, zf - 1), self._grad(p[ba + 1], xf - 1, yf, zf - 1))
        x2 = lerp(u, self._grad(p[ab + 1], xf, yf - 1, zf - 1), self._grad(p[bb + 1], xf - 1, yf - 1, zf - 1))
        y2 = lerp(v, x1, x2)
        return lerp(w, y1, y2)

    def fbm(self, x, y, z, octaves, gain=0.5, lacunarity=2.03):
        """Mehrere Lagen Rauschen übereinander (grob + fein), ungefähr 0 ... 1"""
        total, amp, norm = 0.0, 1.0, 0.0
        for i in range(octaves):
            total = total + amp * self(x + i * 17.3, y - i * 9.1, z + i * 5.7)
            norm += amp
            amp *= gain
            x, y, z = x * lacunarity, y * lacunarity, z * lacunarity
        return 0.5 + 0.5 * total / norm * 1.6


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def rotation(yaw, pitch, roll):
    cy, sy, cp, sp, cr, sr = np.cos(yaw), np.sin(yaw), np.cos(pitch), np.sin(pitch), np.cos(roll), np.sin(roll)
    ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    rx = np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]])
    rz = np.array([[cr, -sr, 0], [sr, cr, 0], [0, 0, 1]])
    return rz @ rx @ ry


# ---------------------------------------------------------------- Martins Bild lesen

def read_source():
    """Oberster Erd-Pixel jeder Spalte in Martins Bild"""
    image = pygame.image.load(SOURCE)
    assert image.get_size() == (SIZE, SIZE), image.get_size()
    tops = []
    for x in range(SIZE):
        tops.append(next((y for y in range(SIZE) if tuple(image.get_at((x, y)))[:3] in EARTH_COLORS), SIZE))
    return np.array(tops)


def fit_circle(tops):
    """Kreis (in Bildschirm-Pixeln), der am besten durch den oberen Rand der Erde geht"""
    points = np.array([((x + 0.5) * PIXEL_W, y * PIXEL_H) for x, y in enumerate(tops)], float)
    a = np.c_[2 * points[:, 0], 2 * points[:, 1], np.ones(len(points))]
    b = (points ** 2).sum(1)
    cx, cy, c = np.linalg.lstsq(a, b, rcond=None)[0]
    return cx, cy, float(np.sqrt(c + cx * cx + cy * cy))


# ---------------------------------------------------------------- Weltraum

def dither(value, xs, ys):
    """Stufe für jeden Pixel: zwischen zwei Stufen entscheidet das 2 x 2 Pixel-Muster"""
    level = np.floor(value)
    return (level + (value - level > BAYER[ys.astype(int) % 2, xs.astype(int) % 2])).astype(int)


def make_space(noise, tops, circle):
    """Weltraum in Stufen (schwarz -> dunkles Blau-Lila) und das blaue Leuchten der Atmosphäre"""
    ys, xs = np.mgrid[0:SIZE, 0:SIZE].astype(float)
    horizon = float(tops.min())  # oberste Zeile der Erde
    t = np.clip(ys / horizon, 0, 1.0)
    mist = noise.fbm(xs / 22.0, ys / 16.0, 0.5, 3)  # Nebel: ein paar hellere Flecken ...
    tone = noise.fbm(xs / 30.0 + 40, ys / 20.0, 3.5, 3)  # ... mal lila, mal blau
    value = t ** 1.15 * (len(SPACE_PURPLE) - 1.2) + smoothstep(0.55, 0.85, mist) * 1.3 * t
    level = np.clip(dither(value, xs, ys), 0, len(SPACE_PURPLE) - 1)
    color = np.where((tone > 0.55)[..., None], np.array(SPACE_BLUE, float)[level], np.array(SPACE_PURPLE, float)[level])

    # Leuchten der Atmosphäre: Bögen über der Erde (Abstand zum Erd-Kreis in Bildschirm-Pixeln),
    # auf der Sonnenseite (links) breiter
    cx, cy, radius = circle
    above = np.hypot((xs + 0.5) * PIXEL_W - cx, (ys + 0.5) * PIXEL_H - cy) - radius
    side = np.clip((xs - SIZE / 2) / (SIZE / 2), -1, 1)  # links -1 (Sonne) ... rechts 1
    above = np.clip(above, 0, None) / (1.0 - 0.25 * side)
    edges = [0.0] + [d for d, _ in GLOW]
    band = np.interp(above, edges, np.arange(len(edges)))  # 0 ... 1: erste Farbe, 1 ... 2: zweite ...
    band = dither(band, xs, ys)
    glow = np.zeros_like(color)
    for i, (_, c) in enumerate(GLOW):
        glow[band == i] = c
    return np.maximum(color, glow)


# ---------------------------------------------------------------- Erde

def make_earth(noise, tops, cx, cy, radius):
    """Farbe jedes Erd-Pixels (unterhalb von Martins Rand)"""
    sub = SAMPLES
    ys, xs = np.mgrid[0:SIZE * sub, 0:SIZE * sub].astype(float)
    # Bildschirm-Punkte der Proben
    sx = (xs + 0.5) / sub * PIXEL_W
    sy = (ys + 0.5) / sub * PIXEL_H
    nx = (sx - cx) / radius
    ny = (sy - cy) / radius
    nz = np.sqrt(np.clip(1.0 - nx * nx - ny * ny, 0, 1))
    normal = np.stack([nx, ny, nz], -1)

    # Kontinente (verwirbelt, damit die Küsten schön unregelmäßig sind) - große, grobe Flächen
    p = normal @ rotation(0.6, 1.15, 0.25).T * 2.7
    px, py, pz = p[..., 0], p[..., 1], p[..., 2]
    wx = noise.fbm(px * 0.9 + 3.1, py * 0.9, pz * 0.9, 3) - 0.5
    wy = noise.fbm(px * 0.9, py * 0.9 + 7.7, pz * 0.9, 3) - 0.5
    wz = noise.fbm(px * 0.9, py * 0.9, pz * 0.9 + 1.9, 3) - 0.5
    qx, qy, qz = px + wx * 1.4, py + wy * 1.4, pz + wz * 1.4
    height = noise.fbm(qx, qy, qz, 4)
    wet = noise.fbm(qx * 1.5 + 20, qy * 1.5, qz * 1.5, 3)

    # Wolken mit einem Wirbelsturm (um eine Stelle der Kugel gedreht, innen stärker)
    eye = np.array([-0.12, 0.0, 0.30])
    eye[1] = -np.sqrt(1 - eye[0] ** 2 - eye[2] ** 2)
    dist2 = ((normal - eye) ** 2).sum(-1)
    swirl = np.exp(-dist2 / 0.0045)
    angle = (swirl * 4.2)[..., None]
    across = np.cross(np.broadcast_to(eye, normal.shape), normal)
    turned = normal * np.cos(angle) + across * np.sin(angle) + eye * (normal @ eye)[..., None] * (1 - np.cos(angle))
    c = turned @ rotation(1.3, 1.05, -0.2).T * 5.2
    cx3, cy3, cz3 = c[..., 0], c[..., 1], c[..., 2]
    vx = noise.fbm(cx3 * 0.7 + 5, cy3 * 0.7, cz3 * 0.7, 3) - 0.5
    vz = noise.fbm(cx3 * 0.7, cy3 * 0.7, cz3 * 0.7 + 9, 3) - 0.5
    cx3, cz3 = cx3 + vx * 1.8, cz3 + vz * 1.8
    cloud = noise.fbm(cx3 * 0.55, cy3 * 0.55, cz3 * 1.1, 3, gain=0.5)
    cloud = np.maximum(cloud, np.sqrt(swirl) * (cloud + 0.1)) * smoothstep(0.0006, 0.0022, dist2)
    shadow = noise.fbm((cx3 + 0.25) * 0.55, cy3 * 0.55, (cz3 + 0.4) * 1.1, 3, gain=0.5)
    light = np.clip(normal @ (SUN / np.linalg.norm(SUN)), 0, 1)

    def pixels(a):
        """Mittelwert der Proben je Pixel"""
        return a.reshape(SIZE, sub, SIZE, sub).mean((1, 3))

    height, wet, cloud, shadow, light, nz = (pixels(a) for a in (height, wet, cloud, shadow, light, nz))

    sea = 0.61  # Meeresspiegel: darunter ist Meer (wie bei Martin mehr Meer als Land)
    rows = np.arange(SIZE)[:, None]
    depth = rows - tops[None, :]  # 0 = oberster Erd-Pixel (Rand), 1 darunter, ...
    # Was ist an jedem Pixel? (Nummer in SURFACE)
    kind = np.select([height < sea - 0.12, height < sea - 0.04, height < sea,
                      wet >= 0.58, wet >= 0.44, wet >= 0.34],
                     [0, 1, 2, 3, 4, 5], default=6)
    kind = np.where(cloud >= 0.63, 8, np.where(cloud >= 0.555, 7, kind))
    kind = tidy(kind)
    color = np.array(SURFACE, float)[kind]
    # Schatten: unter den Wolken und auf der Seite weg von der Sonne (rechts)
    dark = ((shadow > 0.56) & (kind < 7)) | (light < 0.36)
    color[dark] *= SHADOW
    # blauer Dunst zum Horizont
    for row, amount in ((1, 0.4), (2, 0.18)):
        mask = depth == row
        color[mask] = color[mask] + (np.array(HAZE, float) - color[mask]) * amount
    color[depth == 0] = RIM  # leuchtender blauer Rand
    return color, depth >= 0


def tidy(kind):
    """Einzelne Pixel, die anders sind als (fast) alle Nachbarn, bekommen die Farbe der Nachbarn -
    so bleiben nur grobe Flächen"""
    padded = np.pad(kind, 1, mode="edge")
    neighbours = np.stack([padded[:-2, 1:-1], padded[2:, 1:-1], padded[1:-1, :-2], padded[1:-1, 2:]])
    result = kind.copy()
    for value in np.unique(kind):
        votes = (neighbours == value).sum(0)
        result = np.where((votes >= 3) & ((neighbours == kind).sum(0) <= 1), value, result)
    return result


def main():
    pygame.init()
    noise = Noise(SEED)
    tops = read_source()
    cx, cy, radius = fit_circle(tops)
    print(f"Erde: Mitte ({cx:.0f}, {cy:.0f}), Radius {radius:.0f} (Bildschirm-Pixel)")
    color = make_space(noise, tops, (cx, cy, radius))
    earth, is_earth = make_earth(noise, tops, cx, cy, radius)
    color[is_earth] = earth[is_earth]
    data = np.clip(np.round(color), 0, 255).astype(np.uint8)
    surface = pygame.Surface((SIZE, SIZE))
    pygame.surfarray.blit_array(surface, data.transpose(1, 0, 2))
    pygame.image.save(surface, TARGET)
    print(f"gespeichert: {TARGET}")


if __name__ == "__main__":
    main()
