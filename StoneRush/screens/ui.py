"""
UI-Bausteine im Pixel-Look: leuchtende Knöpfe mit Drück-Animation, Funken, Pixel-Symbole.

Alles wird in "UI-Pixeln" gezeichnet (ein UI-Pixel = U Bildschirm-Pixel) und dann scharf
vergrößert - so passt es zur Pixel-Grafik des Spiels. Leuchten wird addiert (BLEND_RGB_ADD).
Die Schrift kommt aus screens/pixel_font.py.
"""
import math
import random
import pygame
from screens import pixel_font
import sound_effects

U = 3  # Bildschirm-Pixel pro UI-Pixel
DEPTH = 2  # so viele UI-Pixel steht ein Knopf "nach unten" heraus (3D-Kante)
OUTLINE = (0, 0, 0)  # schwarzer Umriss wie bei den Figuren des Spiels

# Farben der Knöpfe: (oben, unten, Rand, Leuchten) - oben und unten nur leicht verschieden.
# Satte Farben wie die Texturen (Feuer-Orange und -Gelb, Gras-Grün, Stein-Grau):
# Orange = anklickbar, gelb mit weißem Rand = ausgewählt, grau = geht nicht / gesperrt
THEMES = {
    "button": ((255, 126, 0), (236, 108, 0), (255, 194, 14), (255, 110, 0)),
    "focus": ((255, 176, 0), (255, 150, 0), (255, 255, 255), (255, 140, 0)),
    "disabled": ((115, 115, 115), (104, 104, 104), (180, 180, 180), None),
    "done": ((0, 160, 45), (0, 140, 38), (0, 230, 70), (0, 220, 60)),
    "locked": ((115, 115, 115), (104, 104, 104), (150, 150, 150), None),
}
COLOR_TEXT = (255, 255, 255)
COLOR_HIGHLIGHT = (255, 194, 14)  # Gold für Überschriften (wie das Feuer-Gelb)
GLOW_GOLD = (255, 110, 0)

PRESS_DOWN = 0.10  # so lange bleibt ein Knopf eingedrückt (Sekunden)
PRESS_DELAY = 0.16  # danach passiert, was der Knopf tut (die Animation soll man sehen)


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def shade(color, factor):
    return tuple(max(0, min(255, int(c * factor))) for c in color[:3])


def lighten(color, amount):
    return tuple(min(255, int(c + (255 - c) * amount)) for c in color[:3])


_cache = {}


def _cached(key, make):
    image = _cache.get(key)
    if image is None:
        if len(_cache) > 400:
            _cache.clear()
        image = _cache[key] = make()
    return image


# ---------------------------------------------------------------- Flächen und Leuchten


def _cut_rect(small, rect, color):
    """Rechteck ohne die vier Eck-Pixel (runde Pixel-Ecken)"""
    x, y, w, h = rect
    if w <= 0 or h <= 0:
        return
    small.fill(color, (x + 1, y, w - 2, h))
    small.fill(color, (x, y + 1, w, h - 2))


def panel(width, height, theme="button", pressed=False, border=None, depth=DEPTH):
    """Pixel-Fläche (Knopf, Kachel) mit Umriss, hellem Rand, sanftem Farbverlauf und
    kleiner 3D-Kante unten. Das Bild ist depth UI-Pixel höher als height; eingedrückt (pressed) liegt
    die Fläche um depth tiefer und die Kante ist weg."""
    key = ("panel", width, height, theme, pressed, border, depth)
    return _cached(key, lambda: _make_panel(width, height, theme, pressed, border, depth))


def _make_panel(width, height, theme, pressed, border, depth):
    top, bottom, rim, _ = THEMES[theme] if isinstance(theme, str) else theme
    if border is not None:
        rim = border
    aw, ah = max(6, width // U), max(6, height // U)
    small = pygame.Surface((aw, ah + depth), pygame.SRCALPHA)
    y0 = depth if pressed else 0
    if not pressed and depth:
        _cut_rect(small, (0, depth, aw, ah), OUTLINE)  # Kante unten
        small.fill(shade(bottom, 0.72), (1, ah - 1, aw - 2, depth))
        small.fill(OUTLINE, (1, ah + depth - 1, aw - 2, 1))
    _cut_rect(small, (0, y0, aw, ah), OUTLINE)
    _cut_rect(small, (1, y0 + 1, aw - 2, ah - 2), rim)
    inner = ah - 4
    for row in range(inner):
        t = row / max(1, inner - 1)
        t = round(t * 4) / 4  # Verlauf in 5 Stufen (wie Pixel-Art)
        small.fill(mix(top, bottom, t), (2, y0 + 2 + row, aw - 4, 1))
    small.fill(lighten(top, 0.22), (2, y0 + 2, aw - 4, 1))  # leichter Glanz oben
    small.fill(shade(bottom, 0.9), (2, y0 + ah - 3, aw - 4, 1))  # leichter Schatten unten
    small.set_at((2, y0 + 2), lighten(top, 0.5))
    return pygame.transform.scale(small, (aw * U, (ah + depth) * U))


def halo(width, height, color, spread=18):
    """Weiches Leuchten um ein Rechteck (schwarzer Hintergrund, zum Addieren)"""
    key = ("halo", width, height, tuple(color), spread)

    def make():
        image = pygame.Surface((width + 2 * spread, height + 2 * spread))
        image.fill((0, 0, 0))
        image.fill(color, (spread, spread, width, height))
        return pixel_font.blur(image, max(2, spread // 2))
    return _cached(key, make)


def add_halo(surface, rect, color, strength=1.0, spread=18):
    if color is None or strength <= 0:
        return
    pixel_font.add_glow(surface, halo(rect.width, rect.height, color, spread),
                        (rect.x - spread, rect.y - spread), strength)


def light(radius, color):
    """Runder Lichtfleck (zum Addieren), z.B. hinter Symbolen"""
    key = ("light", radius, tuple(color))

    def make():
        size = radius * 2
        image = pygame.Surface((size, size))
        image.fill((0, 0, 0))
        for r in range(radius, 0, -1):
            k = (1 - r / radius) ** 1.6
            pygame.draw.circle(image, tuple(int(c * k) for c in color), (radius, radius), r)
        return image
    return _cached(key, make)


# ---------------------------------------------------------------- Pixel-Symbole

ICONS = {
    # Buchstaben = Farben (siehe ICON_COLORS), "." = durchsichtig. Der Umriss kommt automatisch dazu.
    "heart": [".rr.rr.", "rhrrrrr", "rrrrrrr", ".rrrrr.", "..rrr..", "...d..."],
    "bolt": ["...by", "..by.", ".by..", "byyyy", "..yy.", ".yy..", "yy...", "y...."],
    "lock": ["..ggg..", ".g...g.", ".g...g.", "bbbbbbb", "yyykyyy", "yyykyyy", "ooooooo"],
    "check": [".GGGGGGG.", "GGGGGGGwG", "GGGGGGwwG", "GwGGGwwGG", "GwwGwwGGG", "GGwwwGGGG",
              "GGGwGGGGG", ".GGGGGGG."],
    "pause": ["ww..ww", "ww..ww", "ww..ww", "ww..ww", "ww..ww", "ww..ww", "ww..ww"],
    "play": ["w....", "ww...", "www..", "wwww.", "www..", "ww...", "w...."],
    "arrow_right": ["h.....", "hh....", "hyy...", "hyyy..", "hyyyy.", "yyyyyy", "yyyyy.", "yyyy..",
                    "yyy...", "yy....", "y....."],
    "star": ["..w..", ".www.", "wwwww", ".www.", "..w.."],
    "player": ["..www..", ".wwwww.", ".wwwww.", "..www..", ".......", ".wwwww.", "wwwwwww", "wwwwwww"],
    "pencil": ["......oo", ".....ooo", "....yyo.", "...yyy..", "..yyy...", ".yyy....", "gyy.....", "gg......"],
    "new": [".RRRR.", "RhhRRR", "RhRRRR", "RRRRRR", "RRRRRD", ".RDDD."],  # roter Punkt: NEU
    "book": [".PPP...PPP.", "PPPPP.PPPPP", "PNNPP.PNNNP", "PPPPP.PPPPP", "PNNNP.PNNPP", "PPPPPLPPPPP",
             "LLLLLLLLLLL"],  # LORE: ein aufgeschlagenes altes Buch
    "gear": ["....g....", ".g.ggg.g.", "..ggggg..", ".gg...gg.", "ggg...ggg", ".gg...gg.", "..ggggg..",
             ".g.ggg.g.", "....g...."],  # SETTINGS: ein Zahnrad
}
ICON_COLORS = {
    "r": (255, 0, 85), "h": (255, 255, 255), "d": (196, 0, 65),  # Herz: wie der Schleim
    "y": (255, 194, 14), "b": (255, 236, 90), "o": (255, 126, 0),  # Gold / Blitz: wie das Feuer
    "g": (180, 180, 180), "k": (0, 0, 0),  # Schloss: Bügel wie Stein, Schlüsselloch
    "G": (0, 179, 51), "w": (255, 255, 255),  # Haken: Gras-Grün
    "R": (255, 0, 13), "D": (176, 0, 30),  # roter Punkt (NEU): wie die Funken gesperrter Level
    "P": (241, 228, 190), "N": (112, 78, 46), "L": (132, 66, 36),  # Buch: altes Papier, Tinte, Leder
}


def icon(name, scale=U, colors=None, outline=OUTLINE, flip=False):
    """Pixel-Symbol, scharf vergrößert. colors: andere Farben für einzelne Buchstaben"""
    key = ("icon", name, scale, colors and tuple(sorted(colors.items())), outline, flip)
    return _cached(key, lambda: _make_icon(name, scale, colors, outline, flip))


def _make_icon(name, scale, colors, outline, flip):
    rows = ICONS[name]
    palette = dict(ICON_COLORS)
    if colors:
        palette.update(colors)
    width, height = len(rows[0]), len(rows)
    pad = 1 if outline else 0
    small = pygame.Surface((width + 2 * pad, height + 2 * pad), pygame.SRCALPHA)
    pixels = [(x, y, c) for y, row in enumerate(rows) for x, c in enumerate(row) if c != "."]
    if outline:
        for x, y, _ in pixels:
            small.fill(outline, (x, y, 3, 3))
    for x, y, c in pixels:
        small.set_at((x + pad, y + pad), palette[c])
    if flip:
        small = pygame.transform.flip(small, True, False)
    return pygame.transform.scale(small, (small.get_width() * scale, small.get_height() * scale))


def draw_icon(surface, name, center, scale=U, colors=None, flip=False):
    image = icon(name, scale, colors, flip=flip)
    rect = image.get_rect(center=(int(center[0]), int(center[1])))
    surface.blit(image, rect)
    return rect


def draw_new_dot(surface, center, time=0.0):
    """Roter Punkt: hier ist etwas NEU (ein freigeschalteter Skin / eine Spur, die man im Skin-Menü
    noch nicht angeschaut hat). Er leuchtet und pulsiert leicht."""
    image = icon("new", U)
    pulse = 0.5 + 0.5 * math.sin(time * 5)
    rect = image.get_rect(center=(int(center[0]), int(center[1]) - int(round(pulse))))
    add_halo(surface, rect, (255, 0, 13), 0.35 + 0.35 * pulse, spread=10)
    surface.blit(image, rect)
    return rect


# ---------------------------------------------------------------- Funken


class Sparks:
    """Kleine leuchtende Pixel-Quadrate, die wegfliegen und verglühen (für Animationen)"""

    def __init__(self):
        self.items = []  # [x, y, vx, vy, Lebenszeit, max. Lebenszeit, Farbe, Größe, Schwerkraft]

    def burst(self, rect, colors, count=24, speed=(90, 300), life=(0.35, 0.75), size=(3, 6),
              gravity=420, up=0.0, edges=True):
        """Funken aus einem Rechteck (oder einem Punkt) heraus. edges: vom Rand nach außen"""
        rect = pygame.Rect(rect) if len(rect) == 4 else pygame.Rect(rect[0], rect[1], 0, 0)
        cx, cy = rect.center
        for _ in range(count):
            if edges and rect.width and rect.height:
                x = random.uniform(rect.left, rect.right)
                y = random.uniform(rect.top, rect.bottom)
                angle = math.atan2(y - cy + 0.01, x - cx + 0.01)
                angle += random.uniform(-0.5, 0.5)
            else:
                x, y = cx, cy
                angle = random.uniform(0, math.tau)
            v = random.uniform(*speed)
            vx, vy = math.cos(angle) * v, math.sin(angle) * v - up
            t = random.uniform(*life)
            self.items.append([x, y, vx, vy, t, t, random.choice(colors), random.randint(*size), gravity])

    def update(self, delta):
        alive = []
        for p in self.items:
            p[4] -= delta
            if p[4] <= 0:
                continue
            p[2] *= 0.985
            p[3] += p[8] * delta
            p[0] += p[2] * delta
            p[1] += p[3] * delta
            alive.append(p)
        self.items = alive

    def render(self, surface):
        for x, y, _, _, t, total, color, size, _ in self.items:
            k = t / total
            s = max(1, int(size * (0.4 + 0.6 * k)))
            glow = tuple(int(c * k) for c in color)
            surface.fill(glow, (int(x) - s // 2, int(y) - s // 2, s, s), special_flags=pygame.BLEND_RGB_ADD)
            if k > 0.5:  # heller Kern
                surface.fill(glow, (int(x) - s // 2, int(y) - s // 2, s, s), special_flags=pygame.BLEND_RGB_ADD)


# ---------------------------------------------------------------- Knopf


class Button:
    """Pixel-Knopf (Maus, Finger und Tastatur): leuchtet, wenn er ausgewählt ist,
    und wird beim Drücken eingedrückt, blitzt auf und sprüht Funken"""

    def __init__(self, text, center, size=(220, 64), enabled=True, scale=3, icon_name=None):
        self.text = text
        self.rect = pygame.Rect(0, 0, size[0] // U * U, size[1] // U * U)
        self.rect.center = center
        self.enabled = enabled
        self.focused = False
        self.scale = scale  # Schriftgröße
        self.icon_name = icon_name  # Symbol statt Text (z.B. "pause")
        self.text_inset = 0  # px Platz links (und rechts) für ein Symbol, das der Bildschirm daneben zeichnet
        self.glow = 0.0  # 0..1, blendet beim Auswählen ein
        self.press_time = None  # Sekunden seit dem Drücken (None = nicht gedrückt)
        self.flash = 0.0
        self.time = random.uniform(0, 5)
        self._was_focused = None  # (beim ersten Bild noch kein Tick)

    def contains(self, pos):
        return self.rect.collidepoint(pos)

    @property
    def pressed(self):
        return self.press_time is not None and self.press_time < PRESS_DOWN

    def press(self, sparks=None):
        """Drück-Animation starten (die Aktion führt der Bildschirm danach aus, siehe Delayed)"""
        self.press_time = 0.0
        self.flash = 1.0
        sound_effects.play("click", volume=0.45, limit=2)
        if sparks is not None:
            theme = self._theme()
            colors = [THEMES[theme][2], THEMES[theme][3] or (200, 200, 200), (255, 255, 255)]
            sparks.burst(self.rect, colors, count=26)

    def update(self, delta):
        self.time += delta
        target = 1.0 if self.focused and self.enabled else 0.0
        self.glow += (target - self.glow) * min(1.0, delta * 12)
        if self.focused and self._was_focused is False and self.enabled:
            sound_effects.play("tick", volume=0.3, limit=1)  # ein anderer Knopf ist ausgewählt
        self._was_focused = self.focused
        if self.press_time is not None:
            self.press_time += delta
            if self.press_time > 0.4:
                self.press_time = None
        self.flash = max(0.0, self.flash - delta * 4)

    def _theme(self):
        if not self.enabled:
            return "disabled"
        return "focus" if self.focused else "button"

    def render(self, surface, font=None):
        """font wird nicht mehr gebraucht (Pixel-Schrift) - nur noch für alte Aufrufe da"""
        theme = self._theme()
        glow_color = THEMES[theme][3]
        if self.glow > 0.02:
            pulse = 0.7 + 0.3 * math.sin(self.time * 6)
            add_halo(surface, self.rect, GLOW_GOLD, self.glow * pulse * 0.9)
        pressed = self.pressed
        surface.blit(panel(self.rect.width, self.rect.height, theme, pressed), self.rect.topleft)
        body = self.rect.move(0, DEPTH * U if pressed else 0)
        if self.flash > 0:
            k = int(170 * self.flash)
            surface.fill((k, k, k), body.inflate(-2 * U, -2 * U), special_flags=pygame.BLEND_RGB_ADD)
        if self.icon_name:
            draw_icon(surface, self.icon_name, body.center, self.scale)
        else:
            color = COLOR_TEXT if self.enabled else (176, 176, 184)
            scale = fit_scale(self.text, self.rect.width - 4 * U - 2 * self.text_inset, self.scale)  # (übersetzt länger?)
            pixel_font.draw(surface, self.text, (body.centerx, body.centery - U // 2), scale, color,
                            glow_color=glow_color if self.focused else None, glow_strength=0.8)
        # Ring, der beim Drücken nach außen läuft
        if self.press_time is not None and self.press_time < 0.3:
            t = self.press_time / 0.3
            ring = body.inflate(int(t * 40) // U * U, int(t * 30) // U * U)
            k = int(255 * (1 - t))
            _pixel_frame(surface, ring, (k, int(k * 0.8), int(k * 0.5)))


def _pixel_frame(surface, rect, color, thickness=U):
    """Rahmen aus Pixeln (addiert, wird zum Verblassen einfach dunkler)"""
    flags = pygame.BLEND_RGB_ADD
    surface.fill(color, (rect.left + thickness, rect.top, rect.width - 2 * thickness, thickness), special_flags=flags)
    surface.fill(color, (rect.left + thickness, rect.bottom - thickness, rect.width - 2 * thickness, thickness),
                 special_flags=flags)
    surface.fill(color, (rect.left, rect.top + thickness, thickness, rect.height - 2 * thickness), special_flags=flags)
    surface.fill(color, (rect.right - thickness, rect.top + thickness, thickness, rect.height - 2 * thickness),
                 special_flags=flags)


class Delayed:
    """Eine Aktion kurz nach dem Drücken ausführen (damit man die Drück-Animation sieht)"""

    def __init__(self):
        self.action = None
        self.time = 0.0

    @property
    def busy(self):
        return self.action is not None

    def start(self, action, delay=PRESS_DELAY):
        if self.action is None:
            self.action = action
            self.time = delay

    def update(self, delta):
        if self.action is None:
            return
        self.time -= delta
        if self.time <= 0:
            action, self.action = self.action, None
            action()


# ---------------------------------------------------------------- Text


def draw_text(surface, text, center, scale=3, color=COLOR_TEXT, glow_color=None, glow_strength=1.0, **kwargs):
    """Pixel-Text zentriert (Abkürzung für pixel_font.draw). Zentrierter Text, der breiter als der
    Bildschirm wäre (z.B. übersetzt), wird kleiner."""
    if kwargs.get("anchor", "center") in ("center", "midtop", "midbottom") and scale > 1:
        scale = fit_scale(text, surface.get_width() - 16, scale)
    return pixel_font.draw(surface, text, center, scale, color, glow_color=glow_color,
                           glow_strength=glow_strength, **kwargs)


def fit_scale(text, max_width, scale):
    """Größte Schriftgröße <= scale, mit der der Text höchstens max_width breit ist"""
    while scale > 1 and pixel_font.text_width(text, scale) > max_width:
        scale -= 1
    return scale


def pop_scale(t, duration=0.35):
    """Größe beim "Aufploppen": von klein über etwas zu groß auf normal (t in Sekunden)"""
    if t >= duration:
        return 1.0
    x = t / duration
    return 1.0 + 1.2 * math.sin(x * math.pi) * (1 - x) - (1 - x) ** 3 * 0.9


def draw_popped_text(surface, text, center, scale, color, glow_color, t, glow_strength=1.0):
    """Text, der aufploppt (t = Sekunden seit dem Erscheinen) und dann leicht schwebt"""
    size = pop_scale(t)
    if size >= 0.999:
        bob = math.sin(t * 3) * 3
        return draw_text(surface, text, (center[0], center[1] + bob), scale, color, glow_color, glow_strength)
    size = max(0.05, size)
    image = pixel_font.render(text, scale, color)
    image = pygame.transform.scale(image, (max(1, int(image.get_width() * size)),
                                           max(1, int(image.get_height() * size))))
    surface.blit(image, image.get_rect(center=center))
    return image.get_rect(center=center)
