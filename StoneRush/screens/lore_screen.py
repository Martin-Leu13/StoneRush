"""
LORE: die Geschichte von ROCK RUSH als altes Buch - in der Sprache aus SETTINGS (texts.py). Der Knopf LORE
(oben rechts im Titelbildschirm, screens/title_screen.py) geht von Anfang an. Aber die letzten Kapitel
(ab VI: THE CORRUPTOR - das Ende der Geschichte) sind VERSIEGELT, bis THE CORRUPTOR (der Endboss, Level
FINAL) besiegt ist: Statt ihrer kommen zwei Seiten mit schweren Ketten und einem Schloss, und im
Inhaltsverzeichnis stehen sie nur als "? ? ?" mit Schloss (nichts wird verraten).
Roter Punkt am Knopf LORE: das Buch wurde noch nie aufgeschlagen ("lore:book" in progress.seen) - oder
die versiegelten Kapitel sind frei und man hat sie noch nicht gesehen ("lore:end").

Das Buch liegt aufgeschlagen auf einem dunklen Holztisch im Kerzenlicht (es flackert, Staub schwebt).
Die Seiten sind altes Papier (Pixel-Art: fleckig, die Ränder dunkler, zum Buchrücken hin ein Schatten),
die Schrift ist braune Tinte, die Kapitel-Titel rot, dazu Bilder in Sepia - Martins Bilder: THE CUBE,
der Stein, Lord Slimer, THE CORRUPTOR, ein Schleim. Vorne Titelseite und Inhaltsverzeichnis.

Umblättern: Pfeiltasten / A D, ENTER / LEERTASTE (weiter), Mausrad, Klick oder Tippen auf eine Seite,
die Knöpfe < und >. Die Seite dreht sich um den Buchrücken: Sie wird schmal, dann kommt ihre Rückseite
auf der anderen Seite heraus - dazu raschelt Papier (assets/sounds/page_turn.wav, make_sounds.py).
ESC / BACK: zurück zum Titelbildschirm.
"""
import math
import random
import pygame
from screens.base_screen import BaseScreen
from screens.ui import Button, Delayed, Sparks, draw_text, icon, U
from screens import pixel_font
from sprite_manager import SpriteManager, art_pixels
import sound_effects
import config
import lang

# ------------------------------------------------------------------ Die Geschichte

BOOK_TITLE = ["THE BOOK", "OF THE CUBE"]
SEEN_KEY = "lore:book"  # in progress.seen: das Buch wurde schon aufgeschlagen (kein roter Punkt mehr)
END_KEY = "lore:end"  # ... und schon mit den freien letzten Kapiteln (nach dem Endboss)
SEALED_FROM = 5  # ab diesem Kapitel (VI: THE CORRUPTOR) versiegelt, bis THE CORRUPTOR besiegt ist
SEALED_TEXT = [
    "THE LAST CHAPTERS OF THIS BOOK ARE BOUND WITH HEAVY CHAINS.",
    "NO ONE CAN READ THEM - NOT YET.",
    "ONLY THE ONE WHO DEFEATS THE CORRUPTOR CAN BREAK THE SEAL.",
]

# (Kapitel-Titel, Bild oder None, Absätze) - nur Zeichen, die die Pixel-Schrift kennt
CHAPTERS = [
    ("THE CUBE", "cube", [
        "LONG BEFORE THE FIRST STONE EVER ROLLED, THE CUBE FLOATED HIGH ABOVE THE WORLD, TURNING SLOWLY "
        "IN THE DARK.",
        "ITS LIGHT KEPT EVERYTHING ALIVE. THE GRASS OF ROCK HILLS GREW BECAUSE OF IT. THE CRYSTALS OF "
        "THE MAGIC MOUNTAINS SPARKLED BECAUSE OF IT. EVEN THE STARS ABOVE THE SPACE STATION ONLY SHINE "
        "BECAUSE OF IT.",
        "A TINY SPARK OF THE CUBE LIVES IN EVERY LIVING THING.",
    ]),
    ("THE STONE THAT WOKE UP", "rock", [
        "ONE STORMY NIGHT, LIGHTNING STRUCK THE CUBE. A SMALL SPLINTER OF LIGHT BROKE OFF AND FELL DOWN - "
        "RIGHT INTO ROCK HILLS.",
        "IT LANDED ON AN ORDINARY GREY STONE. THE STONE OPENED ITS EYES. IT WAS ALIVE.",
        "WITH THE SPLINTER INSIDE, THE STONE CAN JUMP AND RAM. ITS ENERGY BAR IS THE POWER OF THE "
        "SPLINTER. WHEN IT RUNS EMPTY, THE STONE MUST WAIT UNTIL THE SPLINTER GLOWS AGAIN.",
    ]),
    ("WHY THE STONE CAN SWIM", None, [
        "THE STONE IS NOT JUST ANY STONE. IT IS PUMICE: A STONE BORN FROM LAVA, FULL OF TINY BUBBLES "
        "OF AIR.",
        "THAT IS WHY IT FLOATS ON WATER INSTEAD OF SINKING LIKE THE OTHER STONES.",
        "AND THAT IS WHY IT DRIFTS SO LIGHTLY THROUGH THE SPACE STATION, AS IF IT WERE UNDER WATER.",
    ]),
    ("LORD SLIMER", "slimer", [
        "LORD SLIMER IS THE KING OF ALL SLIMES. BUT SLIMES ARE ONLY GOO: THEY CANNOT HOLD ANYTHING, "
        "THEY CANNOT BUILD ANYTHING, AND THEY CAN BARELY WALK.",
        "SO LORD SLIMER SITS INSIDE A FLYING MACHINE WITH ROCKET JETS.",
        "WHEN THE SPLINTER FELL INTO THE STONE, HE FELT ITS POWER - AND HE KNEW THAT THE CUBE WAS REAL.",
        "FROM THAT DAY ON HE WANTED IT. WITH THE CUBE HE WOULD NEVER BE WEAK AGAIN. THE WHOLE WORLD "
        "WOULD BELONG TO HIM: BLACK AND PURPLE, CORRUPTED - A WORLD ONLY FOR SLIMES.",
    ]),
    ("THE JOURNEY", None, [
        "THE STONE CHASED LORD SLIMER OUT OF ROCK HILLS. BUT HE ESCAPED AND SENT HIS GUARDIANS. TO EACH "
        "OF THEM HE PROMISED A PIECE OF THE CUBE.",
        "IN THE FOREST: THE WILD EMPRESS AND HER FOREST GUARDS.",
        "IN THE MOSSY RUINS: THE WALL DEMON.",
        "IN THE HOT DESERT: THE MUMMIFIED SPHERE AND THE DESERT SLIMES.",
        "IN THE MAGIC MOUNTAINS: THE SUPER CRYSTAL AND THE KILLER CRYSTALS.",
        "ONE BY ONE THE STONE DEFEATED THEM. THROUGH THE SPACE STATION IT CAME CLOSER AND CLOSER TO "
        "THE CUBE.",
    ]),
    ("THE CORRUPTOR", "corruptor", [
        "AT THE VERY END IT WAS QUIET. THE CUBE FLOATED RIGHT IN FRONT OF THE STONE.",
        "BUT LORD SLIMER WAS FASTER. HE GRABBED IT, LAUGHED - MWA-HA-HA-HAAA! - AND PUSHED IT INTO HIS "
        "OWN CHEST.",
        "LIGHTNING STRUCK. HE BECAME THE CORRUPTOR. THE WORLD TURNED BLACK AND PURPLE, PURPLE FIRE "
        "ROSE, AND HE TORE THE WORLD BACK AND FORTH BETWEEN ALL THE PLACES OF THE JOURNEY.",
        "NOW THE CUBE WAS HIS ARMOR. ONLY BY RAMMING HIS CHEST AGAIN AND AGAIN COULD THE STONE KNOCK "
        "IT OUT OF HIM.",
    ]),
    ("THE WHITE LIGHT", "white_cube", [
        "WITH THE LAST HIT, THE MUSIC OF THE WORLD FELL SILENT. EVERYTHING WENT BLACK.",
        "ONE LAST TIME THE CUBE FLEW INTO HIS CHEST. THE CORRUPTOR BEGAN TO GLOW - WHITE, BRIGHTER AND "
        "BRIGHTER, UNTIL HE WAS NOTHING BUT LIGHT.",
        "THEN THE CUBE BROKE FREE, PURE AND WHITE, AND SHOT HIGH INTO THE SKY.",
        "WITHOUT THE CUBE THE MACHINE COULD NOT HOLD. LORD SLIMER EXPLODED. ONLY HIS REMAINS FELL TO "
        "THE GROUND: RED GOO AND THE PIECES OF HIS OLD MACHINE.",
        "THE STONE TOUCHED THE CUBE. BECAUSE IT CARRIES A SPLINTER OF THE CUBE ITSELF, IT WAS NOT "
        "CORRUPTED - IT HEALED THE WORLD. EVERYTHING TURNED GREEN AND ALIVE AGAIN.",
    ]),
    ("AFTERWORD", "slime", [
        "BUT A LITTLE OF THE PURPLE STAYED WITH THE STONE. WHEN IT RAMS, A CORRUPTED FLAME FOLLOWS IT.",
        "AND SOMETIMES, LATE AT NIGHT, THE RED GOO IN ROCK HILLS STILL TWITCHES...",
    ]),
]
THE_END = "THE END?"
NUMERALS = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII"]

# ------------------------------------------------------------------ Aussehen

INK = (58, 34, 18)  # braune Tinte
INK_LIGHT = (112, 78, 46)  # verblasste Tinte (Seitenzahlen, Verzierungen)
INK_RED = (150, 32, 22)  # Kapitel-Titel
PAPER = (233, 216, 172)
PAPER_DARK = (222, 202, 154)
PAPER_LIGHT = (241, 228, 190)
PAPER_EDGE = (190, 156, 104)
SEPIA = [INK, (112, 72, 40), (164, 120, 72), (206, 172, 120)]  # Bilder: dunkel -> hell
LEATHER = (92, 42, 24)
LEATHER_DARK = (54, 24, 12)
LEATHER_LIGHT = (132, 66, 36)
GOLD = (206, 160, 62)
GOLD_DARK = (140, 98, 30)
WOOD = [(40, 24, 14), (46, 28, 16), (36, 21, 12), (43, 26, 15)]
IRON_DARK, IRON, IRON_LIGHT = (50, 50, 56), (112, 112, 120), (182, 182, 192)  # Ketten (versiegelt)

BOOK = pygame.Rect(24, 12, 752, 510)  # der Umschlag
PAGE_W, PAGE_H = 360, 486  # eine Seite (ein Vielfaches der UI-Pixel)
SPINE_X = config.WINDOW_WIDTH // 2  # der Buchrücken
PAGE_TOP = BOOK.y + 12
LEFT_PAGE = pygame.Rect(SPINE_X - PAGE_W, PAGE_TOP, PAGE_W, PAGE_H)
RIGHT_PAGE = pygame.Rect(SPINE_X, PAGE_TOP, PAGE_W, PAGE_H)

TEXT_SCALE = 2
LINE = 20  # px pro Zeile
PARAGRAPH_GAP = 8
MARGIN_OUT, MARGIN_IN = 32, 38  # links/rechts (zum Buchrücken hin mehr: dort ist der Schatten)
MARGIN_TOP, MARGIN_BOTTOM = 34, 54  # unten: die Seitenzahl
TEXT_W = PAGE_W - MARGIN_OUT - MARGIN_IN
FLIP_TIME = 0.55  # s: eine Seite umblättern
MOTES = 18  # Staub im Kerzenlicht


def _wrap(text, scale, width):
    """Text (erst übersetzt, settings.py) in Zeilen, die höchstens width breit sind - an Leerzeichen
    umbrechen; ein Wort, das allein zu breit ist (z.B. Japanisch ohne Leerzeichen), Zeichen für Zeichen.
    Die Zeilen sind lang.Raw: sie werden beim Zeichnen nicht noch einmal übersetzt."""
    def fits(part):
        return pixel_font.text_width(lang.Raw(part), scale) <= width

    lines, line = [], ""
    for word in lang.tr(text).split(" "):
        while not fits(word) and len(word) > 1:  # zu breit für eine Zeile: Stück für Stück
            cut = len(word) - 1
            while cut > 1 and not fits((line + " " if line else "") + word[:cut]):
                cut -= 1
            if not fits((line + " " if line else "") + word[:cut]):
                if line:
                    lines.append(lang.Raw(line))
                    line = ""
                    continue
            lines.append(lang.Raw((line + " " if line else "") + word[:cut]))
            line, word = "", word[cut:]
        test = word if not line else line + " " + word
        if line and not fits(test):
            lines.append(lang.Raw(line))
            line = word
        else:
            line = test
    if line:
        lines.append(lang.Raw(line))
    return lines


def ending_unlocked(progress):
    """Sind die letzten Kapitel frei? (THE CORRUPTOR besiegt - oder Level FINAL geschafft)"""
    has_defeated = getattr(progress, "has_defeated", None)
    return has_defeated is not None and has_defeated("corruptor")


def is_new(progress):
    """Roter Punkt am Knopf LORE: noch nie aufgeschlagen - oder das Ende ist frei und noch ungelesen"""
    seen = getattr(progress, "seen", None)
    if seen is None:
        return False
    return SEEN_KEY not in seen or (ending_unlocked(progress) and END_KEY not in seen)


class _Ink(pygame.Surface):
    """Eine Zeile mit Akzenten über den Großbuchstaben (Ä, Î, Ă ...): lift px höher zeichnen, damit die
    Buchstaben selbst auf der Zeile stehen wie alle anderen"""
    lift = 0


def _ink(text, scale, color=INK):
    """Text in Tinte: flach, ohne Umriss und Schatten"""
    image = pixel_font.render(text, scale, color, outline=None, shadow=False, gradient=False)
    lift = pixel_font.top_rows(text) * scale
    if not lift:
        return image
    ink = _Ink(image.get_size(), pygame.SRCALPHA)
    ink.blit(image, (0, 0))
    ink.lift = lift
    return ink


def _without_lamp(image):
    """Lord Slimers Maschine ohne die rote Lampe in der Brust: in Sepia wird sie ein dunkler Fleck.
    Die Lampe = rote Pixel, rundherum ganz von der Maschine umschlossen (der Schleim oben und das Feuer
    unten grenzen an den durchsichtigen Rand) - sie wird grau wie der Ring um sie herum (dann sieht die
    Brust aus wie in der Zeichnung von THE CORRUPTOR)"""
    image = image.copy()
    w, h = image.get_size()

    def red(x, y):
        r, g, b, a = image.get_at((x, y))
        return a >= 60 and r > 150 and r > g + 60

    seen = set()
    for sx in range(w):
        for sy in range(h):
            if (sx, sy) in seen or not red(sx, sy):
                continue
            group, todo, open_edge = [], [(sx, sy)], False
            seen.add((sx, sy))
            while todo:
                x, y = todo.pop()
                group.append((x, y))
                for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                    if not (0 <= nx < w and 0 <= ny < h) or image.get_at((nx, ny)).a < 60:
                        open_edge = True
                    elif (nx, ny) not in seen and red(nx, ny):
                        seen.add((nx, ny))
                        todo.append((nx, ny))
            if open_edge:
                continue
            ring = [tuple(image.get_at((x + dx, y + dy))) for x, y in group
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)) if (x + dx, y + dy) not in seen]
            if ring:
                gray = max(set(ring), key=ring.count)  # (die Farbe, die am meisten drumherum ist)
                for x, y in group:
                    image.set_at((x, y), gray)
    return image


def _sepia(image, scale, light=False):
    """Martins Bild als Sepia-Zeichnung (wie in einem alten Buch): vier Brauntöne nach der Helligkeit,
    scharf vergrößert. light: heller (THE CUBE als weißes Licht)"""
    image = image.subsurface(image.get_bounding_rect()).copy()
    w, h = image.get_size()
    out = pygame.Surface((w, h), pygame.SRCALPHA)
    for x in range(w):
        for y in range(h):
            r, g, b, a = image.get_at((x, y))
            if a < 60:
                continue
            lum = (0.3 * r + 0.59 * g + 0.11 * b) / 255
            if light:
                lum = 0.45 + 0.55 * lum
            tone = SEPIA[0] if lum < 0.22 else SEPIA[1] if lum < 0.45 else SEPIA[2] if lum < 0.7 else SEPIA[3]
            out.set_at((x, y), tone)
    return pygame.transform.scale(out, (w * scale, h * scale))


class LoreScreen(BaseScreen):
    """LORE: die Geschichte als altes Buch zum Umblättern"""

    def __init__(self, game):
        super().__init__(game)
        self.time = 0.0
        self.spread = 0  # aufgeschlagene Doppelseite: links Seite 2*spread, rechts 2*spread+1
        self.flip = None  # {"dir": 1 / -1, "t": 0..1} - eine Seite dreht sich gerade
        self.sparks = Sparks()
        self.delayed = Delayed()
        self.back_button = Button("BACK", (112, 563), size=(162, 51), scale=3)
        self.prev_button = Button("<", (606, 563), size=(78, 51), scale=4)
        self.next_button = Button(">", (702, 563), size=(78, 51), scale=4)
        self.buttons = [self.back_button, self.prev_button, self.next_button]
        self.focus = None  # Maus über einem Knopf
        self.pictures = {}
        self.pages = []  # [[(Bild, (x, y)), ...]] pro Seite
        self._page_images = {}  # fertig gezeichnete Seiten (erst, wenn man sie sieht)
        self.motes = []
        self._dim = None  # (Kerzenlicht: dunkler werden)
        self.unlocked = ending_unlocked(getattr(game, "progress", None))  # die letzten Kapitel frei?

    # ------------------------------------------------------------------ Aufbau

    def show(self):
        sound_effects.preload(["page_turn"])
        progress = getattr(self.game, "progress", None)
        if progress is not None and hasattr(progress, "mark_seen"):  # aufgeschlagen: kein roter Punkt mehr
            progress.mark_seen({SEEN_KEY, END_KEY} if self.unlocked else {SEEN_KEY})
        self._load_pictures()
        self._layout()
        self.background = self._make_background()
        rng = random.Random(7)
        self.motes = [[rng.uniform(0, config.WINDOW_WIDTH), rng.uniform(0, config.WINDOW_HEIGHT),
                       rng.uniform(4, 12), rng.uniform(0, 6.3), rng.choice((U, U, 2 * U))] for _ in range(MOTES)]

    def _load_pictures(self):
        """Die Bilder in Sepia (fehlt ein Bild, fehlt nur die Zeichnung)"""
        sprites = SpriteManager()
        pictures = {}
        cube = sprites.get_sprite("cube")
        if cube is not None:  # THE CUBE in seiner echten Auflösung (28 x 28 Kästchen), etwa 84 Pixel groß
            tiny = art_pixels(cube)  # (sprite_manager.py)
            scale = max(1, 84 // tiny.get_width())
            pictures["cube"] = _sepia(tiny, scale)
            pictures["title_cube"] = self._rays(_sepia(tiny, scale))
            pictures["white_cube"] = self._rays(_sepia(tiny, scale, light=True))
        rock = sprites.get_player_sprites(None)["idle"]
        pictures["rock"] = _sepia(rock, 6)
        slimer = (sprites.get_sprite("boss_frames") or [None])[0]  # Lord Slimer in seiner Maschine
        if slimer is not None:
            slimer = _without_lamp(slimer)  # (ohne die Lampe in der Brust - sonst ein dunkler Fleck)
        for key, image in (("slimer", slimer), ("corruptor", sprites.get_sprite("corruptor")),
                           ("slime", sprites.get_sprite("enemy"))):
            if image is not None and image.get_bounding_rect().width > 0:
                pictures[key] = _sepia(image, 4 if key == "slime" else 3)
        self.pictures = pictures

    @staticmethod
    def _rays(cube):
        """THE CUBE als weißes Licht: Strahlen in Tinte drumherum (wie in alten Büchern die Sonne)"""
        w, h = cube.get_size()
        size = max(w, h) + 60
        image = pygame.Surface((size, size), pygame.SRCALPHA)
        c = size // 2
        for i in range(16):
            a = i * math.pi / 8
            inner = w * 0.62
            outer = size / 2 - (2 if i % 2 == 0 else 12)
            start = (c + math.cos(a) * inner, c + math.sin(a) * inner)
            end = (c + math.cos(a) * outer, c + math.sin(a) * outer)
            pygame.draw.line(image, INK_LIGHT if i % 2 else INK, start, end, U)
        image.blit(cube, (c - w // 2, c - h // 2))
        return image

    def _layout(self):
        """Die Geschichte auf die Seiten verteilen: [(Art, Inhalt, y)] pro Seite"""
        pages = [self._title_page(), None]  # Seite 2: Inhaltsverzeichnis (braucht die Seitenzahlen)
        starts = []
        bottom = PAGE_H - MARGIN_BOTTOM
        chapters = CHAPTERS if self.unlocked else CHAPTERS[:SEALED_FROM]
        for number, (title, picture, paragraphs) in enumerate(chapters):
            page = []
            pages.append(page)
            starts.append(len(pages))
            y = MARGIN_TOP
            page.append(("center", _ink("CHAPTER " + NUMERALS[number], TEXT_SCALE, INK_LIGHT), y))
            y += LINE + 4
            for line in _wrap(title, 3, TEXT_W):
                page.append(("center", _ink(line, 3, INK_RED), y))
                y += 27
            page.append(("ornament", None, y + 2))
            y += 24
            image = self.pictures.get(picture)
            if image is not None:
                page.append(("picture", image, y))
                y += image.get_height() + 22
            for paragraph in paragraphs:
                for line in _wrap(paragraph, TEXT_SCALE, TEXT_W):
                    if y + LINE > bottom:  # Seite voll: weiter auf der nächsten
                        page = []
                        pages.append(page)
                        y = MARGIN_TOP
                    page.append(("left", _ink(line, TEXT_SCALE), y))
                    y += LINE
                y += PARAGRAPH_GAP
        if self.unlocked:  # am Ende: THE END?
            end = pages[-1]
            y = max(y for _, _, y in end) + LINE + 16 if end else MARGIN_TOP
            if y + 60 > bottom:
                end = []
                pages.append(end)
                y = PAGE_H // 2 - 30
            end.append(("ornament", None, y))
            end.append(("center", _ink(THE_END, 3, INK_RED), y + 24))
        else:  # versiegelt: eine Doppelseite mit Ketten und Schloss
            if len(pages) % 2:
                pages.append([("ornament", None, PAGE_H // 2)])
            pages.extend(self._sealed_pages())
        pages[1] = self._contents_page(starts)
        if len(pages) % 2:
            pages.append([("ornament", None, PAGE_H // 2)])  # (leere letzte Seite: nur eine Verzierung)
        self.pages = pages
        self._page_images = {}

    def _title_page(self):
        page = [("frame", None, 0)]
        y = 62
        for line in BOOK_TITLE:
            page.append(("center", _ink(line, 4, INK_RED), y))
            y += 40
        page.append(("ornament", None, y + 4))
        y += 34
        image = self.pictures.get("title_cube")
        if image is not None:
            page.append(("picture", image, y))
            y += image.get_height() + 16
        for line in ("THE TRUE STORY", "OF ROCK RUSH"):
            page.append(("center", _ink(line, 3), y))
            y += 30
        page.append(("center", _ink("WRITTEN IN ROCK HILLS", TEXT_SCALE, INK_LIGHT), PAGE_H - 70))
        return page

    def _contents_page(self, starts):
        page = [("center", _ink("CONTENTS", 3, INK_RED), MARGIN_TOP + 8), ("ornament", None, MARGIN_TOP + 42)]
        y = MARGIN_TOP + 70
        for number, (title, _, _) in enumerate(CHAPTERS):
            numeral = _ink(NUMERALS[number] + ".", TEXT_SCALE, INK_LIGHT)
            if number >= len(starts):  # versiegelt: kein Titel, keine Seitenzahl - ein Schloss
                lock = icon("lock", 2)
                page.append(("at", numeral, (0, y)))
                page.append(("at", _ink("? ? ?", TEXT_SCALE, INK_LIGHT), (44, y)))
                page.append(("at", lock, (TEXT_W - lock.get_width(), y - 2)))
                y += LINE + 10
                continue
            start = starts[number]
            page_number = _ink(str(start), TEXT_SCALE)
            lines = _wrap(title, TEXT_SCALE, TEXT_W - 44 - page_number.get_width() - 12)
            page.append(("at", numeral, (0, y)))
            for k, line in enumerate(lines):
                page.append(("at", _ink(line, TEXT_SCALE), (44, y)))
                if k == len(lines) - 1:  # Punkte bis zur Seitenzahl
                    width = pixel_font.text_width(line, TEXT_SCALE)
                    page.append(("dots", (44 + width + 6, TEXT_W - page_number.get_width() - 6), y))
                    page.append(("at", page_number, (TEXT_W - page_number.get_width(), y)))
                y += LINE
            y += 10
        return page

    def _sealed_pages(self):
        """Die versiegelten letzten Kapitel: links SEALED mit Text und einer Kette quer über die Seite,
        rechts zwei Ketten über Kreuz mit einem großen Schloss"""
        left = [("center", _ink("SEALED", 4, INK_RED), MARGIN_TOP + 14), ("ornament", None, MARGIN_TOP + 62)]
        y = MARGIN_TOP + 92
        for paragraph in SEALED_TEXT:
            for line in _wrap(paragraph, TEXT_SCALE, TEXT_W):
                left.append(("center", _ink(line, TEXT_SCALE), y))
                y += LINE
            y += PARAGRAPH_GAP + 4
        chain_y = PAGE_H - 118
        left.append(("chain", ((-12, chain_y - 10), (PAGE_W + 12, chain_y + 6)), 0))
        right = [("chain", ((-12, 26), (PAGE_W + 12, 330)), 0), ("chain", ((PAGE_W + 12, 26), (-12, 330)), 0)]
        right.append(("padlock", None, 178))
        y = 372
        for line in ("DEFEAT THE CORRUPTOR", "TO BREAK THE SEAL"):
            right.append(("center", _ink(line, TEXT_SCALE, INK_RED), y))
            y += LINE + 2
        return [left, right]

    @staticmethod
    def _chain(image, a, b):
        """Eine schwere Kette von a nach b (Seiten-px), in UI-Pixeln gezeichnet: abwechselnd ein Glied von
        oben (Ring) und eines von der Seite (Strich), mit Schatten auf dem Papier"""
        w, h = PAGE_W // U, PAGE_H // U
        small = pygame.Surface((w, h), pygame.SRCALPHA)
        ax, ay, bx, by = a[0] / U, a[1] / U, b[0] / U, b[1] / U
        length = math.hypot(bx - ax, by - ay)
        dx, dy = (bx - ax) / length, (by - ay) / length
        px, py = -dy, dx

        def dot(x, y, color):
            x, y = int(round(x)), int(round(y))
            if 0 <= x < w and 0 <= y < h:
                small.set_at((x, y), color)

        links = []
        for i in range(int(length / 5) + 1):
            cx, cy = ax + dx * i * 5, ay + dy * i * 5
            if i % 2 == 0:  # Ring
                for k in range(28):
                    t = k * 2 * math.pi / 28
                    s = math.sin(t)
                    links.append((cx + dx * math.cos(t) * 3.6 + px * s * 2.4, cy + dy * math.cos(t) * 3.6 + py * s * 2.4,
                                  IRON_LIGHT if s < -0.4 else IRON_DARK if s > 0.5 else IRON))
            else:  # von der Seite
                for k in range(-3, 4):
                    links.append((cx + dx * k, cy + dy * k, IRON_LIGHT))
                    links.append((cx + dx * k + px, cy + dy * k + py, IRON_DARK))
        for x, y, _ in links:  # Schatten
            dot(x + 1, y + 1, (60, 38, 18, 110))
        for x, y, color in links:
            dot(x, y, color)
        image.blit(pygame.transform.scale(small, (w * U, h * U)), (0, 0))

    # ------------------------------------------------------------------ Bilder

    def _make_background(self):
        """Dunkler Holztisch, darauf das aufgeschlagene Buch (Umschlag, Seitenkanten) - ohne die Seiten"""
        w, h = config.WINDOW_WIDTH // U, config.WINDOW_HEIGHT // U
        rng = random.Random(3)
        small = pygame.Surface((w, h))
        plank = 0
        y = 0
        while y < h:  # Bretter
            height = rng.randint(14, 22)
            base = WOOD[plank % len(WOOD)]
            small.fill(base, (0, y, w, height))
            for _ in range(10):  # Maserung
                gy = y + rng.randrange(1, height)
                gx = rng.randrange(-20, w)
                pygame.draw.line(small, tuple(max(0, c - 8) for c in base), (gx, gy), (gx + rng.randint(15, 60), gy))
            small.fill((24, 13, 7), (0, y, w, 1))  # Fuge
            y += height
            plank += 1
        book = pygame.Rect(BOOK.x // U, BOOK.y // U, BOOK.w // U, BOOK.h // U)
        small.fill((14, 8, 4), book.move(2, 3))  # Schatten
        small.fill(LEATHER_DARK, book)
        small.fill(LEATHER, book.inflate(-2, -2))
        pygame.draw.rect(small, LEATHER_LIGHT, book.inflate(-2, -2), 1)
        for cx, cy in (book.topleft, (book.right - 1, book.top), (book.left, book.bottom - 1), (book.right - 1, book.bottom - 1)):
            sx = 1 if cx == book.left else -1  # goldene Ecken
            sy = 1 if cy == book.top else -1
            for k in range(5):
                small.set_at((cx + sx * (1 + k), cy + sy), GOLD)
                small.set_at((cx + sx, cy + sy * (1 + k)), GOLD)
            small.set_at((cx + sx * 2, cy + sy * 2), GOLD_DARK)
        pages = pygame.Rect(LEFT_PAGE.x // U, PAGE_TOP // U, 2 * PAGE_W // U, PAGE_H // U)
        for k in (3, 2, 1):  # Seitenkanten (der Papierstapel unter den Seiten)
            small.fill(PAPER_EDGE if k % 2 else PAPER_DARK, pages.move(0, k).inflate(2 * k - 2, 0))
        image = pygame.transform.scale(small, (w * U, h * U))
        vignette = pygame.Surface((w, h), pygame.SRCALPHA)  # Kerzenlicht: die Ecken dunkel
        for x in range(w):
            for y in range(h):
                d = math.hypot((x - w / 2) / (w / 2), (y - h * 0.45) / (h / 2))
                vignette.set_at((x, y), (0, 0, 0, int(min(200, max(0, (d - 0.55) * 260)))))
        image.blit(pygame.transform.scale(vignette, (w * U, h * U)), (0, 0))
        return image

    def _paper(self, index):
        """Altes Papier (UI-Pixel): fleckig, Ränder dunkler, zum Buchrücken hin ein Schatten"""
        w, h = PAGE_W // U, PAGE_H // U
        rng = random.Random(100 + index)
        left = index % 2 == 0  # linke Seite: der Buchrücken ist rechts
        small = pygame.Surface((w, h))
        small.fill(PAPER)
        for _ in range(rng.randint(2, 4)):  # Flecken
            cx, cy, r = rng.randrange(w), rng.randrange(h), rng.randint(4, 12)
            pygame.draw.circle(small, PAPER_DARK, (cx, cy), r)
            if rng.random() < 0.5:
                pygame.draw.circle(small, (214, 190, 140), (cx, cy), r, 1)  # Ring (wie von einer Tasse)
        for x in range(w):
            for y in range(h):
                roll = rng.random()
                color = small.get_at((x, y))[:3]
                if roll < 0.12:
                    color = tuple(max(0, c - 9) for c in color)
                elif roll < 0.17:
                    color = tuple(min(255, c + 7) for c in color)
                edge = min(y, h - 1 - y, x if left else w - 1 - x)  # Abstand zum äußeren Rand
                if edge < 4:
                    k = (4 - edge) / 4 * 0.55
                    color = tuple(int(c + (e - c) * k) for c, e in zip(color, PAPER_EDGE))
                spine = w - 1 - x if left else x  # Abstand zum Buchrücken
                if spine < 9:
                    k = (9 - spine) / 9
                    color = tuple(int(c * (1 - 0.32 * k * k)) for c in color)
                small.set_at((x, y), color)
        return pygame.transform.scale(small, (w * U, h * U))

    def _page_image(self, index):
        """Eine Seite fertig gezeichnet (Papier, Text, Bilder, Seitenzahl)"""
        image = self._page_images.get(index)
        if image is not None:
            return image
        image = self._paper(index)
        left = index % 2 == 0
        x0 = MARGIN_OUT if left else MARGIN_IN
        for kind, content, y in self.pages[index] if index < len(self.pages) else []:
            lift = getattr(content, "lift", 0)  # (Akzente: die Zeile etwas höher, siehe _Ink)
            if kind == "center":
                image.blit(content, (x0 + (TEXT_W - content.get_width()) // 2, y - lift))
            elif kind == "left":
                image.blit(content, (x0, y - lift))
            elif kind == "at":
                image.blit(content, (x0 + y[0], y[1] - lift))  # (hier ist y die Stelle: (x, y))
            elif kind == "picture":
                rect = content.get_rect(midtop=(x0 + TEXT_W // 2, y))
                image.blit(content, rect)
            elif kind == "ornament":
                self._ornament(image, x0 + TEXT_W // 2, y)
            elif kind == "chain":
                self._chain(image, *content)
            elif kind == "padlock":  # das große Schloss (wie überall im Spiel), mit Schatten
                lock = icon("lock", 10)
                rect = lock.get_rect(center=(PAGE_W // 2, y))
                shadow = lock.copy()
                shadow.fill((60, 38, 18, 120), special_flags=pygame.BLEND_RGBA_MIN)
                image.blit(shadow, rect.move(U, U))
                image.blit(lock, rect)
            elif kind == "frame":  # Titelseite: doppelter Rahmen
                for inset, color in ((16, INK_LIGHT), (24, INK_LIGHT)):
                    rect = pygame.Rect(0, 0, PAGE_W, PAGE_H).inflate(-2 * inset, -2 * inset)
                    rect.x += (MARGIN_OUT - MARGIN_IN) // 2 if left else (MARGIN_IN - MARGIN_OUT) // 2
                    pygame.draw.rect(image, color, rect, U if inset == 16 else 1)
            elif kind == "dots":
                for dx in range(content[0], content[1], 3 * TEXT_SCALE):
                    image.fill(INK_LIGHT, (x0 + dx, y + 6 * TEXT_SCALE, TEXT_SCALE, TEXT_SCALE))
        if index >= 2:  # Seitenzahl unten (nicht auf der Titelseite und dem Inhaltsverzeichnis)
            number = _ink("- " + str(index + 1) + " -", TEXT_SCALE, INK_LIGHT)
            image.blit(number, (x0 + (TEXT_W - number.get_width()) // 2, PAGE_H - 36))
        self._page_images[index] = image
        return image

    @staticmethod
    def _ornament(image, cx, y):
        """Verzierung: Linie mit einer Raute in der Mitte"""
        for side in (-1, 1):
            for k in range(4, 26):
                x = cx + side * k * U
                if k % 6 != 5:
                    image.fill(INK_LIGHT, (x - U // 2, y, U, U))
        for dy in range(-2, 3):
            width = (2 * (3 - abs(dy)) - 1) * U
            image.fill(INK_RED, (cx - width // 2, y + dy * U, width, U))

    # ------------------------------------------------------------------ Eingabe

    def handle_event(self, event):
        if self.delayed.busy:
            return  # BACK wurde gerade gedrückt
        if event.type == pygame.MOUSEMOTION:
            self.focus = next((b for b in self.buttons if b.contains(event.pos)), None)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.back_button.contains(event.pos):
                self._back()
            elif self.prev_button.contains(event.pos):
                self.prev_button.press(self.sparks)
                self.turn(-1)
            elif self.next_button.contains(event.pos):
                self.next_button.press(self.sparks)
                self.turn(1)
            elif LEFT_PAGE.collidepoint(event.pos):
                self.turn(-1)
            elif RIGHT_PAGE.collidepoint(event.pos):
                self.turn(1)
        elif event.type == pygame.MOUSEWHEEL:
            self.turn(-1 if event.y > 0 else 1)
        elif event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_RIGHT, pygame.K_d, pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE,
                             pygame.K_PAGEDOWN, pygame.K_DOWN, pygame.K_s):
                self.turn(1)
            elif event.key in (pygame.K_LEFT, pygame.K_a, pygame.K_PAGEUP, pygame.K_UP, pygame.K_w):
                self.turn(-1)
            elif event.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
                self._back()

    def _back(self):
        self.back_button.press(self.sparks)
        self.delayed.start(self.game.show_title)

    @property
    def spreads(self):
        return max(1, len(self.pages) // 2)

    def turn(self, direction):
        """Eine Seite umblättern (1 = weiter, -1 = zurück). Dreht sich gerade eine, ist sie sofort fertig."""
        if self.flip is not None:
            self.spread += self.flip["dir"]
            self.flip = None
        if not 0 <= self.spread + direction < self.spreads:
            return False  # vorne / hinten: da ist keine Seite mehr
        self.flip = {"dir": direction, "t": 0.0}
        sound_effects.play("page_turn", volume=0.8)
        return True

    # ------------------------------------------------------------- Update/Render

    def update(self, delta):
        self.time += delta
        if self.flip is not None:
            self.flip["t"] += delta / FLIP_TIME
            if self.flip["t"] >= 1.0:
                self.spread += self.flip["dir"]
                self.flip = None
        self.prev_button.enabled = self.spread > 0 or (self.flip is not None and self.flip["dir"] > 0)
        self.next_button.enabled = self.spread < self.spreads - 1 or (self.flip is not None and self.flip["dir"] < 0)
        for button in self.buttons:
            button.focused = button is self.focus
            button.update(delta)
        self.sparks.update(delta)
        self.delayed.update(delta)
        for mote in self.motes:  # Staub schwebt langsam nach oben und hin und her
            mote[1] -= mote[2] * delta
            mote[0] += math.sin(self.time * 0.7 + mote[3]) * 6 * delta
            if mote[1] < -10:
                mote[1] = config.WINDOW_HEIGHT + 10

    def render(self, surface):
        surface.blit(self.background, (0, 0))
        left, right = 2 * self.spread, 2 * self.spread + 1
        flip = self.flip
        if flip is None:
            surface.blit(self._page_image(left), LEFT_PAGE.topleft)
            surface.blit(self._page_image(right), RIGHT_PAGE.topleft)
        else:
            self._render_flip(surface, flip)
        self._render_light(surface)
        for button in self.buttons:
            button.render(surface)
        self.sparks.render(surface)
        last = 2 * self.spreads
        shown = min(last, right + 1 + (2 * flip["dir"] if flip else 0))
        draw_text(surface, f"PAGE {shown - 1}-{shown} OF {last}", (SPINE_X - 30, 556), 2, (236, 214, 170))
        hint = "TAP A PAGE TO TURN IT" if self.uses_touch() else "ARROW KEYS: TURN THE PAGE"
        draw_text(surface, hint, (SPINE_X - 30, 578), 2, (150, 120, 90))

    def _render_flip(self, surface, flip):
        """Die Seite dreht sich um den Buchrücken: erst wird die Vorderseite schmal, dann kommt die
        Rückseite auf der anderen Seite heraus. Darunter liegen schon die nächsten Seiten."""
        t = flip["t"]
        k = 0.5 - 0.5 * math.cos(math.pi * min(1.0, t))  # sanft: langsam - schnell - langsam
        s = self.spread
        if flip["dir"] > 0:  # weiter: die rechte Seite dreht sich nach links
            under_left, under_right = 2 * s, 2 * s + 3
            front, back = 2 * s + 1, 2 * s + 2
        else:  # zurück: die linke Seite dreht sich nach rechts
            under_left, under_right = 2 * s - 2, 2 * s + 1
            front, back = 2 * s, 2 * s - 1
        surface.blit(self._page_image(under_left), LEFT_PAGE.topleft)
        surface.blit(self._page_image(under_right), RIGHT_PAGE.topleft)
        if k < 0.5:
            page, width = front, PAGE_W * (1 - 2 * k)
            on_right = flip["dir"] > 0
        else:
            page, width = back, PAGE_W * (2 * k - 1)
            on_right = flip["dir"] < 0
        width = max(U, int(width) // U * U)
        lift = 1.0 + 0.05 * math.sin(math.pi * k)  # in der Mitte hebt sie sich (wird etwas höher)
        height = int(PAGE_H * lift) // U * U
        image = pygame.transform.scale(self._page_image(page), (width, height))
        dark = int(255 * (1 - 0.4 * (1 - abs(2 * k - 1))))  # schräg zum Licht: dunkler
        image.fill((dark, dark, dark), special_flags=pygame.BLEND_RGB_MULT)
        x = SPINE_X if on_right else SPINE_X - width
        y = PAGE_TOP - (height - PAGE_H) // 2
        shadow = pygame.Surface((min(60, PAGE_W - width) + 1, PAGE_H), pygame.SRCALPHA)  # Schatten daneben
        for sx in range(0, shadow.get_width(), U):
            alpha = int(90 * (1 - sx / shadow.get_width()) * (1 - abs(2 * k - 1)))
            shadow.fill((20, 10, 4, alpha), (sx if on_right else shadow.get_width() - sx - U, 0, U, PAGE_H))
        surface.blit(shadow, (x + width if on_right else x - shadow.get_width(), PAGE_TOP))
        surface.blit(image, (x, y))

    def _render_light(self, surface):
        """Kerzenlicht: flackert ein wenig, Staub schwebt darin"""
        flicker = 0.5 + 0.25 * math.sin(self.time * 7.3) + 0.25 * math.sin(self.time * 13.1 + 1.7)
        if self._dim is None:
            self._dim = pygame.Surface((config.WINDOW_WIDTH, config.WINDOW_HEIGHT))
        self._dim.set_alpha(int(10 + 16 * flicker))
        surface.blit(self._dim, (0, 0))
        for x, y, _, phase, size in self.motes:
            glow = 0.5 + 0.5 * math.sin(self.time * 2 + phase)  # (ganz leicht: man ahnt ihn nur)
            color = (int(24 + 30 * glow), int(18 + 22 * glow), int(8 + 10 * glow))
            surface.fill(color, (int(x) // U * U, int(y) // U * U, size, size), special_flags=pygame.BLEND_RGB_ADD)
