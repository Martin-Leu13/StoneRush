"""
Eigene Pixel-Schrift für alle Menüs und die Anzeige im Spiel.

Jeder Buchstabe ist ein kleines Raster (7 Pixel hoch, meist 5 breit). Er wird in Originalgröße
gezeichnet - mit dunklem Umriss und Schatten, oben heller und unten dunkler - und dann scharf
(ohne Glätten) vergrößert. Dadurch sind auch Umriss und Schatten "pixelig".

Dazu kommt auf Wunsch ein Leuchten: eine verschwommene Kopie der Schrift, die auf das Bild
addiert wird (heller, nie dunkler - wie Licht).

Kleinbuchstaben werden als Großbuchstaben gezeichnet, unbekannte Zeichen als "?".

Sprachen: jeder Text wird vor dem Zeichnen übersetzt (lang.tr, die Texte stehen in texts.py).
Dafür gibt es Buchstaben mit Akzenten (Ä Ö Ü, Á É Í Ó Ú, À È Ì Ò Ù, Â Î Ă, Ñ, Ș Ț) und ¡ ¿ - die
Akzente stehen ÜBER den 7 Zeilen (das Komma von Ș Ț darunter), die Großbuchstaben bleiben gleich groß.
Japanisch (Hiragana, Katakana, einige Kanji): 7 x 7 Pixel aus der freien Pixel-Schrift "Misaki"
(screens/pixel_font_ja.py, erzeugt von make_font_ja.py).
"""
import pygame
import lang
try:
    from screens.pixel_font_ja import JA_GLYPHS
except ImportError:  # (noch nicht erzeugt)
    JA_GLYPHS = {}

HEIGHT = 7  # Zeilen pro Buchstabe
SPACING = 1  # Pixel Abstand zwischen zwei Buchstaben

_GLYPHS_SRC = {
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "B": ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
    "C": [".###.", "#...#", "#....", "#....", "#....", "#...#", ".###."],
    "D": ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "F": ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    "G": [".###.", "#...#", "#....", "#.###", "#...#", "#...#", ".####"],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "I": ["###", ".#.", ".#.", ".#.", ".#.", ".#.", "###"],
    "J": ["..###", "...#.", "...#.", "...#.", "#..#.", "#..#.", ".##.."],
    "K": ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
    "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    "M": ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
    "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "Q": [".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "U": ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "V": ["#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."],
    "W": ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "#.#.#", ".#.#."],
    "X": ["#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"],
    "Y": ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."],
    "Z": ["#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"],
    "0": [".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."],
    "1": [".#.", "##.", ".#.", ".#.", ".#.", ".#.", "###"],
    "2": [".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"],
    "3": ["####.", "....#", "....#", ".###.", "....#", "....#", "####."],
    "4": ["...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."],
    "5": ["#####", "#....", "####.", "....#", "....#", "#...#", ".###."],
    "6": [".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."],
    "7": ["#####", "....#", "...#.", "..#..", "..#..", "..#..", "..#.."],
    "8": [".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."],
    "9": [".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."],
    " ": ["...", "...", "...", "...", "...", "...", "..."],
    "!": ["#", "#", "#", "#", "#", ".", "#"],
    "?": [".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."],
    ".": [".", ".", ".", ".", ".", ".", "#"],
    ",": ["..", "..", "..", "..", "..", ".#", "#."],
    ":": [".", ".", "#", ".", ".", "#", "."],
    "'": ["#", "#", ".", ".", ".", ".", "."],
    "-": ["...", "...", "...", "###", "...", "...", "..."],
    "+": ["...", "...", ".#.", "###", ".#.", "...", "..."],
    "=": ["...", "...", "###", "...", "###", "...", "..."],
    "/": ["....#", "...#.", "...#.", "..#..", ".#...", ".#...", "#...."],
    "(": [".#", "#.", "#.", "#.", "#.", "#.", ".#"],
    ")": ["#.", ".#", ".#", ".#", ".#", ".#", "#."],
    ">": ["#...", ".#..", "..#.", "...#", "..#.", ".#..", "#..."],
    "<": ["...#", "..#.", ".#..", "#...", ".#..", "..#.", "...#"],
    "*": [".....", "#.#.#", ".###.", "#####", ".###.", "#.#.#", "....."],
    "%": ["##..#", "##..#", "...#.", "..#..", ".#...", "#..##", "#..##"],
    "_": ["....", "....", "....", "....", "....", "....", "####"],
    "¡": ["#", ".", "#", "#", "#", "#", "#"],
    "¿": ["..#..", ".....", "..#..", ".#...", "#....", "#...#", ".###."],
}

# Akzente über einem Buchstaben (die Zeilen über den 7 Zeilen; die letzte ist der Abstand zum Buchstaben)
_ACCENTS = {
    5: {"uml": [".#.#.", "....."], "acute": ["...#.", "..#..", "....."], "grave": [".#...", "..#..", "....."],
        "circ": ["..#..", ".#.#.", "....."], "breve": ["#...#", ".###.", "....."],
        "tilde": [".##.#", "#..#.", "....."]},
    3: {"uml": ["#.#", "..."], "acute": ["..#", ".#.", "..."], "grave": ["#..", ".#.", "..."],
        "circ": [".#.", "#.#", "..."]},
}
_COMMA_BELOW = [".....", "..#..", ".#..."]  # Ș Ț (rumänisch): das Komma unter dem Buchstaben
_ACCENTED = {"Ä": ("A", "uml"), "Ö": ("O", "uml"), "Ü": ("U", "uml"),
             "Á": ("A", "acute"), "É": ("E", "acute"), "Í": ("I", "acute"), "Ó": ("O", "acute"), "Ú": ("U", "acute"),
             "À": ("A", "grave"), "È": ("E", "grave"), "Ì": ("I", "grave"), "Ò": ("O", "grave"), "Ù": ("U", "grave"),
             "Â": ("A", "circ"), "Î": ("I", "circ"), "Ê": ("E", "circ"), "Ô": ("O", "circ"),
             "Ă": ("A", "breve"), "Ñ": ("N", "tilde")}
_ALIASES = {"ß": "S", "Ş": "Ș", "Ţ": "Ț", "　": " "}  # (Ş Ţ mit Häkchen = Ș Ț mit Komma)

# Raster -> (Breite, gesetzte Pixel (x, y), Zeilen über den 7 Zeilen, Zeilen darunter)
GLYPHS = {}


def _add(char, rows, top=0):
    pixels = [(x, y - top) for y, row in enumerate(rows) for x, c in enumerate(row) if c == "#"]
    GLYPHS[char] = (len(rows[0]), pixels, top, max(0, len(rows) - top - HEIGHT))


for _char, _rows in _GLYPHS_SRC.items():
    _add(_char, _rows)
for _char, (_base, _accent) in _ACCENTED.items():
    _rows = _GLYPHS_SRC[_base]
    _mark = _ACCENTS[len(_rows[0])][_accent]
    _add(_char, _mark + _rows, top=len(_mark))
for _char, _base in (("Ș", "S"), ("Ț", "T")):
    _add(_char, _GLYPHS_SRC[_base] + _COMMA_BELOW)
for _char, _rows in JA_GLYPHS.items():
    _add(_char, _rows)


def _glyph(char):
    found = GLYPHS.get(char)
    if found is not None:
        return found
    upper = char.upper()
    if len(upper) == 1:
        upper = _ALIASES.get(upper, upper)
        found = GLYPHS.get(upper)
    if found is None:
        found = GLYPHS.get(_ALIASES.get(char, char), GLYPHS["?"])
    return found


def _extent(text):
    """(Zeilen über, Zeilen unter den 7 Zeilen) für diesen Text - Akzente und Kommas"""
    top = bottom = 0
    for char in text:
        glyph = _glyph(char)
        top = max(top, glyph[2])
        bottom = max(bottom, glyph[3])
    return top, bottom


def top_rows(text):
    """So viele Schrift-Pixel stehen die Akzente über den Großbuchstaben (render() ist um so viel
    höher: die Schrift beginnt dann bei (scale, scale * (1 + top_rows)))"""
    return _extent(lang.tr(text))[0]


def text_width(text, scale=1):
    """Breite des (übersetzten) Texts in Pixeln (ohne Umriss)"""
    return _width(lang.tr(text), scale)


def _width(text, scale=1):
    if not text:
        return 0
    width = sum(_glyph(c)[0] for c in text) + SPACING * (len(text) - 1)
    return width * scale


def _shade(color, factor):
    return tuple(max(0, min(255, int(c * factor))) for c in color)


def _lighten(color, amount):
    return tuple(min(255, int(c + (255 - c) * amount)) for c in color)


# Zeilenfarben eines Buchstabens: oben etwas heller, unten etwas dunkler (nur ein Hauch)
_ROW_SHADE = (("light", 0.15), ("base", 1.0), ("base", 1.0), ("base", 1.0), ("base", 1.0),
              ("dark", 0.92), ("dark", 0.86))

_cache = {}
_glow_cache = {}
_CACHE_LIMIT = 300


def _cached(cache, key, make):
    image = cache.get(key)
    if image is None:
        if len(cache) > _CACHE_LIMIT:
            cache.clear()
        image = cache[key] = make()
    return image


def render(text, scale=3, color=(255, 255, 255), outline=(0, 0, 0), shadow=True, gradient=True):
    """Text (übersetzt) als Bild (mit Durchsichtigkeit). Der Umriss ist 1 Schrift-Pixel breit, darunter
    liegt ein leichter, halb durchsichtiger Schatten. Die eigentliche Schrift beginnt bei (scale, scale) -
    mit Akzenten darüber um top_rows(text) Schrift-Pixel tiefer."""
    return _render_cached(lang.tr(text), scale, color, outline, shadow, gradient)


def _render_cached(text, scale, color, outline, shadow, gradient):
    key = (text, scale, tuple(color), outline and tuple(outline), shadow, gradient)
    return _cached(_cache, key, lambda: _render(text, scale, color, outline, shadow, gradient))


def _render(text, scale, color, outline, shadow, gradient):
    width = _width(text)
    top, bottom = _extent(text)
    pad = 1 if outline else 0
    extra = 1 if shadow else 0
    small = pygame.Surface((max(1, width + 2 * pad), HEIGHT + top + bottom + 2 * pad + extra), pygame.SRCALPHA)
    pixels = []
    x = 0
    for char in text:
        glyph_width, points, _, _ = _glyph(char)
        pixels.extend((x + px + pad, py + pad + top) for px, py in points)
        x += glyph_width + SPACING
    if outline:
        if shadow:  # leichter Schatten: unten eine halb durchsichtige Reihe mehr
            for px, py in pixels:
                for dx in (-1, 0, 1):
                    small.set_at((px + dx, py + 2), (0, 0, 0, 90))
        dark = tuple(outline) + (255,)
        offsets = [(dx, dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy]
        for px, py in pixels:
            for dx, dy in offsets:
                small.set_at((px + dx, py + dy), dark)
    elif shadow:
        for px, py in pixels:
            small.set_at((px, py + 1), (0, 0, 0, 170))
    colors = []
    for kind, amount in _ROW_SHADE:
        if not gradient:
            colors.append(tuple(color))
        elif kind == "light":
            colors.append(_lighten(color, amount))
        else:
            colors.append(_shade(color, amount))
    for px, py in pixels:
        small.set_at((px, py), colors[max(0, min(HEIGHT - 1, py - pad - top))] + (255,))
    if scale == 1:
        return small
    return pygame.transform.scale(small, (small.get_width() * scale, small.get_height() * scale))


def glow(text, scale=3, color=(255, 200, 80), spread=None):
    """Leuchten zum (übersetzten) Text (schwarzer Hintergrund, zum Addieren mit BLEND_RGB_ADD).
    Liegt genau über render(...) mit Umriss, wenn man es um spread nach links oben verschiebt."""
    return _glow_cached(lang.tr(text), scale, color, spread)


def _glow_cached(text, scale, color, spread):
    spread = spread if spread is not None else scale * 3
    key = (text, scale, tuple(color), spread)
    return _cached(_glow_cache, key, lambda: _make_glow(text, scale, color, spread))


def _make_glow(text, scale, color, spread):
    mask = _render_cached(text, scale, (255, 255, 255), outline=None, shadow=False, gradient=False)
    width, height = mask.get_width() + 2 * spread + 2 * scale, mask.get_height() + 2 * spread + 2 * scale
    base = pygame.Surface((width, height))
    base.fill((0, 0, 0))
    tinted = mask.copy()
    tinted.fill(tuple(color), special_flags=pygame.BLEND_RGB_MULT)  # weiß -> Farbe
    base.blit(tinted, (spread + scale, spread + scale))
    return blur(base, max(2, spread // 2))


def blur(surface, amount):
    """Einfaches Verwischen: klein rechnen und wieder groß (geglättet), zweimal"""
    width, height = surface.get_size()
    for factor in (amount, max(2, amount // 2)):
        small = pygame.transform.smoothscale(surface, (max(1, width // factor), max(1, height // factor)))
        surface = pygame.transform.smoothscale(small, (width, height))
    return surface


def draw(surface, text, pos, scale=3, color=(255, 255, 255), anchor="center", glow_color=None,
         glow_strength=1.0, outline=(0, 0, 0), shadow=True, alpha=255):
    """Text zeichnen. anchor wie bei pygame.Rect: "center", "topleft", "midtop", "topright" ...
    glow_color: Farbe des Leuchtens (None = ohne). glow_strength: 0..1 (z.B. für Pulsieren).
    Gibt das Rechteck der Schrift (ohne Umriss und ohne Akzente darüber) zurück."""
    text = lang.tr(text)
    image = _render_cached(text, scale, color, outline, shadow, True)
    pad = scale if outline else 0
    above = _extent(text)[0] * scale  # Akzente über den Großbuchstaben
    rect = pygame.Rect(0, 0, _width(text, scale), HEIGHT * scale)
    setattr(rect, anchor, pos)
    if glow_color is not None and glow_strength > 0:
        spread = scale * 3  # wie in glow()
        add_glow(surface, _glow_cached(text, scale, glow_color, spread),
                 (rect.x - spread - scale, rect.y - spread - scale - above), glow_strength)
    if alpha < 255:
        image = image.copy()
        image.fill((255, 255, 255, max(0, alpha)), special_flags=pygame.BLEND_RGBA_MULT)
    surface.blit(image, (rect.x - pad, rect.y - pad - above))
    return rect


_dim_cache = {}


def add_glow(surface, glow_image, pos, strength=1.0):
    """Leuchten addieren; strength < 1 macht es schwächer (in 12 Stufen, die aufgehoben werden)"""
    level = max(0, min(12, round(strength * 12)))
    if level == 0:
        return
    if level < 12:
        key = (id(glow_image), level)
        image = _dim_cache.get(key)
        if image is None or image[0] is not glow_image:
            if len(_dim_cache) > _CACHE_LIMIT:
                _dim_cache.clear()
            dimmed = glow_image.copy()
            k = int(255 * level / 12)
            dimmed.fill((k, k, k), special_flags=pygame.BLEND_RGB_MULT)
            image = _dim_cache[key] = (glow_image, dimmed)
        glow_image = image[1]
    surface.blit(glow_image, pos, special_flags=pygame.BLEND_RGB_ADD)
