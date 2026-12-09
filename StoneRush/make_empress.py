"""
Erzeugt die Bilder der Wild Empress (Boss von Welt 2): assets/wild_empress1.png und wild_empress2.png

Starten:   .venv\\Scripts\\python make_empress.py

Sie ist ein großer Waldwächter (wie forest_guard1.png / forest_guard2.png: Kapuze, großes Auge,
Blatt-Flügel hinten), nur leuchtender und weiblicher: goldene Krone mit rosa Edelstein, lange
grüne Haare, ein leuchtend grünes Auge mit Wimpern, rosa Wangen und Lippen, ein Kleid mit
Goldsaum und zwei große Blatt-Flügel mit hellen Blattadern.

Die Bilder schauen nach LINKS (wie der Wächter), jedes ist 34 x 33 Pixel groß:
  Bild 1: Flügel ausgebreitet (aus den Flügelspitzen schießt sie ihre scharfen Blätter)
  Bild 2: Flügel nach unten geschlagen
Der Körper ist als Text gezeichnet (ein Zeichen = ein Pixel), die Flügel werden berechnet.
Wer die PNGs lieber selbst malt: einfach überschreiben - dann dieses Programm nicht mehr starten.
"""
import math
import os
import pygame

WIDTH, HEIGHT = 34, 33

# Farben (ein Buchstabe pro Farbe)
PALETTE = {
    # satte Farben wie die Texturen des Spiels (Gras, Schleim, Feuer)
    "h": (0, 69, 17), "H": (0, 135, 38), "l": (0, 179, 51),  # Haare: Umriss, grün, Glanz
    "y": (214, 104, 0), "Y": (255, 194, 14), "w": (255, 230, 60),  # Gold: dunkel, gold, hell
    "p": (255, 0, 85),  # pinker Edelstein
    "o": (222, 158, 116), "s": (245, 228, 156), "m": (236, 196, 137),  # Haut: Umriss, hell, Schatten
    "k": (0, 0, 0), "e": (0, 230, 110), "x": (255, 255, 255),  # Auge: Wimpern, leuchtend, Glanz
    "b": (255, 100, 120), "r": (196, 0, 65),  # Wangen, Lippen
    "d": (15, 74, 31), "D": (25, 126, 52), "L": (0, 179, 51),  # Kleid: Umriss, grün, hell
}

# Körper (ohne Flügel), nach links schauend. "." = durchsichtig
BODY = """
........w
.....w..Y..w
.....Y.wYw.Y
.....YYYpYYY
....hyYYYYYyh
...hHlllHHHHHh
..hHlHHHlllHHHh
..hlHHHHHHHlHHHh
.hlHoooooHHHHlHHh
.hHossssshHHHHHlHh
hHosssssssohHHHHlHh
hokssssssssohHHHHlh
okkkkkssssmohHlHHlHh
kkxeeksssmmohHlHHHlh
oskeeksssmmohHlHHHlh
osskksbbmmmohHHlHHHlh
osssssbbmmohHHHlHHHlh
.orrsssmmmohHHHHlHHlh
..oommmmoohHHlHHlHHlh
....oyoooYhHHlHHHlHlh
....dYDLYDdhHlHHHlHlh
....dDLLDDdhHHlHHlHHh
....dyYpYydhHlHHHlHh
...dDLDDDDDdhHlHHlHh
...dDLDLDDDDdhHlhlh
..dDLDDLDDDDDdhlhh
..dDLDDLDDDLDDdh.h
.dDLDDLDDDDLDDDd
.dDLDDLDDDDLDDDDd
dDLDDLDDDDDLDDDDDd
dyYyYyYyYyYyYyYyYd
.dLd.dLd.dLd.dLd.
..d...d...d...d..
"""

# Flügel: vorne hell, hinten etwas dunkler (der hintere Flügel ist weiter weg)
NEAR = {"out": (0, 110, 29), "fill": (0, 150, 40), "light": (60, 200, 40), "vein": (170, 230, 30)}
FAR = {"out": (0, 80, 22), "fill": (0, 118, 32), "light": (40, 160, 36), "vein": (130, 200, 30)}

# Pro Bild: (Ansatz am Rücken, Spitze, halbe Breite, Farben) - erst der hintere, dann der vordere
WINGS = [
    [((14, 19), (31, 27), 4.0, FAR), ((14, 17), (33, 5), 5.0, NEAR)],  # Bild 1: ausgebreitet
    [((14, 19), (20, 31), 3.2, FAR), ((14, 17), (25, 30), 4.5, NEAR)],  # Bild 2: nach unten
]


def _leaf_pixels(base, tip, half_width):
    """Pixel eines Blatts von base bis tip: {(x, y): (t, d, halbe Breite dort)}
    (t = 0 am Ansatz, 1 an der Spitze; d = Abstand zur Mittelrippe, negativ = obere Seite)"""
    bx, by = base
    length = math.hypot(tip[0] - bx, tip[1] - by)
    ux, uy = (tip[0] - bx) / length, (tip[1] - by) / length
    inside = {}
    for x in range(WIDTH):
        for y in range(HEIGHT):
            px, py = x - bx, y - by
            t = (px * ux + py * uy) / length
            d = px * -uy + py * ux
            if not 0 <= t <= 1:
                continue
            half = half_width * math.sin(math.pi * t ** 0.75) ** 0.9  # spitz an beiden Enden
            if abs(d) <= half:
                inside[(x, y)] = (t, d, half)
    return inside


def _draw_wing(image, base, tip, half_width, colors):
    """Ein Blatt-Flügel: Umriss, obere Hälfte heller, leuchtende Mittelrippe und Seitenadern"""
    pixels = _leaf_pixels(base, tip, half_width)
    bx, by = base[0] + 0.5, base[1] + 0.5
    length = math.hypot(tip[0] - base[0], tip[1] - base[1])
    ux, uy = (tip[0] - base[0]) / length, (tip[1] - base[1]) / length
    veins = set()
    for t0 in (0.28, 0.5, 0.7):  # drei Seitenadern auf jeder Seite, schräg zur Spitze hin
        half = half_width * math.sin(math.pi * t0 ** 0.75) ** 0.9
        sx, sy = bx + ux * t0 * length, by + uy * t0 * length
        for side in (-1, 1):
            ex = sx + ux * half * 0.9 - uy * side * half * 0.8
            ey = sy + uy * half * 0.9 + ux * side * half * 0.8
            for k in range(13):
                veins.add((int(sx + (ex - sx) * k / 12), int(sy + (ey - sy) * k / 12)))
    for (x, y), (t, d, half) in pixels.items():
        if any(n not in pixels for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1))):
            color = colors["out"]
        elif (abs(d) < 0.55 and t < 0.93) or (x, y) in veins:
            color = colors["vein"]
        else:
            color = colors["light"] if d < 0 else colors["fill"]
        image.set_at((x, y), color)


def make_frame(index):
    image = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    for base, tip, half, colors in WINGS[index]:
        _draw_wing(image, base, tip, half, colors)
    for y, row in enumerate(BODY.strip("\n").split("\n")):  # der Körper vor den Flügeln
        for x, char in enumerate(row):
            if char in PALETTE:
                image.set_at((x, y), PALETTE[char])
    return image


def main():
    pygame.init()
    folder = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
    for index in range(len(WINGS)):
        path = os.path.join(folder, f"wild_empress{index + 1}.png")
        pygame.image.save(make_frame(index), path)
        print("gespeichert:", path)


if __name__ == "__main__":
    main()
