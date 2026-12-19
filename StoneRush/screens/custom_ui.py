"""
Bausteine der CUSTOM-LEVELS-Bildschirme (screens/custom_screens.py, screens/level_maker.py) und der
Namens-Eingabe (screens/profile_screen.py):

Keyboard      Text eintippen: Tastatur oder Tasten auf dem Bildschirm (fürs Handy)
Backdrop      Hintergrund: Himmel, abgedunkelt, mit aufsteigender Glut
PlayHost      Stellvertreter fürs Spiel, solange ein Custom Level gespielt oder im Maker getestet wird
RockPreview  der Stein eines Spielers mit Skin, der mit seiner Dash-Spur hin und her dasht
Tabs          Reiter (z.B. NEWEST / SEARCH / CREATE)
ListView      Karten (Level, Spieler oder eigene Entwürfe) - zu viele: runterscrollen
level_picture Bild eines Levels (wie eine Mini-Karte, mit dem Hintergrund seiner Welt)
"""
import math
import random
import pygame
from screens import ui
from screens.ui import (Button, draw_text, draw_icon, panel, add_halo, fit_scale, lighten, shade,
                        U, COLOR_HIGHLIGHT, GLOW_GOLD)
from screens.game_over_screen import GameOverScreen
from world.sky import Sky
from entities.rock_look import RockLook
from particle_system import ParticleSystem
from sprite_manager import SpriteManager
from world.biome import BIOMES
from world.level_file import LevelLayout, GROUND, CRACKED, SHOOTER, BACK_ROCK, WATER, SUSPICIOUS_WATER
import community
import config

CENTER_X = config.WINDOW_WIDTH // 2
GRAY = (190, 190, 196)
DIM = (130, 130, 140)
ERROR_COLOR = (255, 80, 60)
GOOD_COLOR = (90, 230, 110)
CARD_THEME = ((46, 46, 56), (36, 36, 44), (120, 120, 136), None)  # dunkles Glas mit hellem Rand
CARD_HOVER = ((62, 56, 50), (48, 42, 36), (255, 194, 14), None)  # ausgewählt: goldener Rand
DARK_KEY = ((88, 88, 96), (70, 70, 78), (150, 150, 160), None)  # Taste auf dem Bildschirm
BOX_THEME = ((40, 40, 46), (34, 34, 40), (255, 126, 0), None)  # Kasten mit dem eingetippten Text
TAB_THEME = ((70, 70, 80), (56, 56, 64), (140, 140, 150), None)
DANGER_THEME = ((200, 40, 40), (176, 30, 30), (255, 110, 90), (255, 40, 40))  # Löschen

# Weitere Pixel-Symbole (wie in screens/ui.py: Buchstaben = Farben, "." = durchsichtig)
ui.ICONS.update({
    "move": ["....w....", "...www...", "....w....", ".w..w..w.", "wwwwwwwww", ".w..w..w.", "....w....",
             "...www...", "....w...."],
    "undo": ["..w......", ".ww......", "wwwwwww..", ".ww....w.", "..w.....w", "........w", ".......w.",
             "..wwwww.."],
    "search": [".www....", "w...w...", "w...w...", "w...w...", ".www....", "....ww..", ".....ww.", "......ww"],
    "eraser": ["nnnpppppp", "nnnpppppp", "nnnpppppp", "nnnpppppp"],
    "plus": ["..w..", "..w..", "wwwww", "..w..", "..w.."],
})
ui.ICON_COLORS.setdefault("p", (240, 150, 170))  # Radierer: rosa
ui.ICON_COLORS.setdefault("n", (70, 110, 200))  # ... mit blauer Hülle


# ================================================================= Hintergrund


class Backdrop:
    """Himmel mit ziehenden Wolken, nach unten dunkler, davor steigt langsam Glut auf"""

    EMBERS = 34

    def __init__(self):
        self.sky = Sky.shared()
        w, h = config.WINDOW_WIDTH, config.WINDOW_HEIGHT
        self.overlay = pygame.Surface((w, h), pygame.SRCALPHA)
        for y in range(h):
            alpha = int(120 + 95 * y / h)
            self.overlay.fill((8, 6, 14, alpha), (0, y, w, 1))
        self.embers = [self._ember(random.uniform(0, h)) for _ in range(self.EMBERS)]
        self.time = 0.0

    @staticmethod
    def _ember(y):
        # [x, y, Geschwindigkeit, Größe, Phase, Farbe]
        color = random.choice([(255, 126, 0), (255, 194, 14), (255, 90, 20)])
        return [random.uniform(0, config.WINDOW_WIDTH), y, random.uniform(14, 40), random.choice((3, 3, 6)),
                random.uniform(0, math.tau), color]

    def update(self, delta):
        self.time += delta
        self.sky.update(delta)
        for i, ember in enumerate(self.embers):
            ember[1] -= ember[2] * delta
            ember[0] += math.sin(self.time * 1.3 + ember[4]) * 10 * delta
            if ember[1] < -10:
                self.embers[i] = self._ember(config.WINDOW_HEIGHT + 10)

    def render(self, surface):
        self.sky.render(surface)
        surface.blit(self.overlay, (0, 0))
        h = config.WINDOW_HEIGHT
        for x, y, _, size, phase, color in self.embers:
            k = (0.35 + 0.35 * math.sin(self.time * 3 + phase)) * min(1.0, y / (h * 0.6))
            glow = tuple(int(c * max(0.0, k)) for c in color)
            surface.fill(glow, (int(x), int(y), size, size), special_flags=pygame.BLEND_RGB_ADD)


# ============================================================ Spielen und Testen


class _CustomProgress:
    """Spielstand-Ersatz in Custom Levels: schaltet nichts frei (auch kein Boss schaltet Skins frei)"""

    def __init__(self):
        self.won = False

    def complete_level(self, level_number):
        self.won = True


class PlayHost:
    """Stellt sich für den GameScreen als "Spiel" hin (alles andere reicht er ans echte Spiel weiter).
    on_end(won) wird aufgerufen, wenn es vorbei ist: geschafft, aufgegeben oder (beim Testen) Game Over.
    test=True: Test im Level-Maker - ESC führt gleich zurück, Game Over auch (ohne Game-Over-Bildschirm)."""

    def __init__(self, game, on_end, test=False):
        self._game = game
        self._on_end = on_end
        self.test = test
        self.progress = _CustomProgress()
        self.screen = None  # der GameScreen (setzt, wer ihn baut)
        self.ESC_LEAVES_LEVEL = test
        self.PAUSE_EXIT_LABEL = "EDITOR" if test else "BACK"

    def __getattr__(self, name):
        return getattr(self.__dict__["_game"], name)

    def _won(self):
        return self.screen is not None and self.screen.level_complete

    def show_level_select(self, selected=None):
        self._on_end(self._won())

    def show_game_over(self, level_number, reason=None):
        if self.test:
            self._on_end(False)
        else:
            title = self.screen.title if self.screen is not None else None
            self._game.change_screen(GameOverScreen(self, level_number, title=title, reason=reason))

    def show_title(self):
        self._on_end(False)


# ====================================================================== Tastatur


# Wie die Tastatur am PC (deutsch, QWERTZ): Ziffern oben, rechts daneben Löschen, unten die Leertaste.
# Die Reihen sind wie am PC etwas gegeneinander verschoben (Abstand in Tasten-Breiten).
KEY_ROWS = [("1234567890", 0.0), ("QWERTZUIOP", 0.5), ("ASDFGHJKL", 0.75), ("YXCVBNM-", 1.25)]
KEY_SIZE = (56, 44)
KEY_GAP = 6
KEY_Y0, KEY_STEP = 222, 50
BACKSPACE_KEYS = 1.6  # so viele Tasten breit ist Löschen
SPACE_KEYS = 6.0  # ... und die Leertaste
TYPEABLE = "".join(chars for chars, _ in KEY_ROWS) + " "


class Keyboard:
    """Text eintippen - mit der Tastatur oder mit den Tasten auf dem Bildschirm (wie am PC). Füllt den
    ganzen Bildschirm (als Fenster über dem, was dahinter ist). handle_event gibt "ok" oder "cancel"
    zurück, sobald man fertig ist; der Text steht in .text"""

    def __init__(self, title, text="", max_length=10, char_filter=None, hint="", ok_label="OK",
                 can_cancel=True, shade_alpha=170):
        self.title = title
        self.text = text
        self.max_length = max_length
        self.char_filter = char_filter or (lambda c: c.upper() if c and c.upper() in TYPEABLE else "")
        self.hint = hint
        self.error = None
        self.error_timer = 0.0
        self.time = 0.0
        self.pressed_key = None  # (Nummer der Taste, Sekunden) - kurz eingedrückt
        self.hover_key = None
        self.keys = self._make_keys()  # [(Rechteck, was sie tut, Aufschrift)]
        self.shade_alpha = shade_alpha
        if can_cancel:
            self.ok_button = Button(ok_label, (CENTER_X + 110, 530), size=(180, 54), scale=fit_scale(ok_label, 150, 4))
            self.cancel_button = Button("CANCEL", (CENTER_X - 110, 530), size=(180, 54), scale=4)
        else:
            self.ok_button = Button(ok_label, (CENTER_X, 530), size=(200, 54), scale=fit_scale(ok_label, 170, 4))
            self.cancel_button = None

    @staticmethod
    def _make_keys():
        step = KEY_SIZE[0] + KEY_GAP
        row0_width = 10 * step + int(BACKSPACE_KEYS * KEY_SIZE[0])
        left = (config.WINDOW_WIDTH - row0_width) // 2
        keys = []
        for row, (chars, shift) in enumerate(KEY_ROWS):
            y = KEY_Y0 + row * KEY_STEP
            x0 = left + int(shift * step)
            for col, char in enumerate(chars):
                keys.append((pygame.Rect(x0 + col * step, y, *KEY_SIZE), char, char))
            if row == 0:  # Löschen rechts neben den Ziffern (wie am PC)
                keys.append((pygame.Rect(x0 + 10 * step, y, int(BACKSPACE_KEYS * KEY_SIZE[0]), KEY_SIZE[1]),
                             "DEL", "<-"))
        y = KEY_Y0 + len(KEY_ROWS) * KEY_STEP
        width = int(SPACE_KEYS * step - KEY_GAP)
        keys.append((pygame.Rect(CENTER_X - width // 2, y, width, KEY_SIZE[1]), " ", "SPACE"))
        return keys

    def _flash_key(self, what):
        """Auf der echten Tastatur getippt: die Taste auf dem Bildschirm drückt sich mit"""
        for i, (_, key_what, _) in enumerate(self.keys):
            if key_what == what:
                self.pressed_key = (i, 0.0)
                return

    def show_error(self, text, seconds=2.5):
        self.error, self.error_timer = text, seconds

    def type(self, chars):
        if not chars:
            return
        if chars == " " and (not self.text or self.text.endswith(" ")):
            return  # kein Leerzeichen am Anfang und keine zwei hintereinander
        if len(self.text + chars) <= self.max_length:
            self.text += chars
            self.error = None

    def delete(self):
        self.text = self.text[:-1]
        self.error = None

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                return "ok"
            if event.key == pygame.K_BACKSPACE:
                self.delete()
                self._flash_key("DEL")
            elif event.key == pygame.K_ESCAPE:
                return "cancel" if self.cancel_button is not None else None
            else:
                chars = self.char_filter(getattr(event, "unicode", "") or "")
                self.type(chars)
                if len(chars) == 1:
                    self._flash_key(chars)
        elif event.type == pygame.MOUSEMOTION:
            self.hover_key = next((i for i, (rect, _, _) in enumerate(self.keys) if rect.collidepoint(event.pos)), None)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.ok_button.contains(event.pos):
                return "ok"
            if self.cancel_button is not None and self.cancel_button.contains(event.pos):
                return "cancel"
            for i, (rect, what, _) in enumerate(self.keys):
                if rect.collidepoint(event.pos):
                    self.pressed_key = (i, 0.0)
                    if what == "DEL":
                        self.delete()
                    else:
                        self.type(self.char_filter(what))
        return None

    def update(self, delta):
        self.time += delta
        self.ok_button.enabled = bool(self.text.strip())
        self.ok_button.focused = self.ok_button.enabled
        self.ok_button.update(delta)
        if self.cancel_button is not None:
            self.cancel_button.update(delta)
        if self.pressed_key is not None:
            index, t = self.pressed_key
            self.pressed_key = (index, t + delta) if t + delta < 0.12 else None
        if self.error is not None:
            self.error_timer -= delta
            if self.error_timer <= 0:
                self.error = None

    def render(self, surface):
        if self.shade_alpha:
            shade_layer = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
            shade_layer.fill((0, 0, 0, self.shade_alpha))
            surface.blit(shade_layer, (0, 0))
        draw_text(surface, self.title, (CENTER_X, 52), fit_scale(self.title, 760, 5), (255, 255, 255), GLOW_GOLD,
                  0.6 + 0.2 * math.sin(self.time * 2.5))

        box = pygame.Rect(0, 0, 560 if self.max_length > 12 else 450, 66)
        box.center = (CENTER_X, 132)
        add_halo(surface, box, GLOW_GOLD, 0.3, spread=14)
        surface.blit(panel(box.width, box.height, BOX_THEME, depth=2), box.topleft)
        blink = int(self.time * 2.5) % 2 == 0
        cursor = "_" if blink and len(self.text) < self.max_length else ""
        text = self.text + cursor
        if text:
            draw_text(surface, text, (box.centerx, box.centery - 2), fit_scale(text, box.width - 30, 5), (255, 255, 255))

        if self.error is not None:
            draw_text(surface, self.error, (CENTER_X, 196), fit_scale(self.error, 760, 3), ERROR_COLOR)
        elif self.hint:
            draw_text(surface, self.hint, (CENTER_X, 196), fit_scale(self.hint, 760, 2), COLOR_HIGHLIGHT)

        for i, (rect, _, label) in enumerate(self.keys):
            pressed = self.pressed_key is not None and self.pressed_key[0] == i
            theme = "focus" if i == self.hover_key else DARK_KEY
            surface.blit(panel(rect.width, rect.height, theme, pressed), rect.topleft)
            y = rect.centery - U // 2 + (2 * U if pressed else 0)
            draw_text(surface, label, (rect.centerx, y), 2 if len(label) > 1 else 3, (255, 255, 255))

        self.ok_button.render(surface)
        if self.cancel_button is not None:
            self.cancel_button.render(surface)


# ================================================================== Stein-Vorschau


class RockPreview:
    """Der Stein eines Spielers mit seinem Skin: steht, dasht mit seiner Dash-Spur nach rechts,
    steht, dasht zurück (wie im Skin-Menü)"""

    ZOOM = 2
    GROUND = 14
    STAND_TIME = 0.7

    def __init__(self, rect, skin="standard", trail="standard"):
        self.rect = pygame.Rect(rect)
        self.small = pygame.Surface((self.rect.width // self.ZOOM, self.rect.height // self.ZOOM))
        w, h = self.small.get_size()
        # Bühne: oben dunkles Lila mit ein paar Sternen, unten ein Boden mit glühender Kante
        self.back = pygame.Surface((w, h))
        floor = h - self.GROUND
        for y in range(floor):
            t = y / max(1, floor)
            self.back.fill((int(46 - 28 * t), int(28 - 16 * t), int(66 - 40 * t)), (0, y, w, 1))
        rng = random.Random(7)
        for _ in range(w // 6):
            k = rng.choice((70, 110, 170))
            self.back.set_at((rng.randrange(w), rng.randrange(max(1, floor - 8))), (k, k, min(255, int(k * 1.15))))
        glow = pygame.Surface((w, 14), pygame.SRCALPHA)
        pygame.draw.ellipse(glow, (255, 140, 40, 45), (w // 10, 0, w * 8 // 10, 14))
        self.back.blit(glow, (0, floor - 7))
        self.back.fill((22, 18, 28), (0, floor, w, self.GROUND))
        self.back.fill((255, 126, 0), (0, floor, w, 1))
        self.back.fill((110, 46, 0), (0, floor + 1, w, 1))
        for x in range(8, w, 16):
            self.back.fill((36, 32, 46), (x, floor + 3, 1, self.GROUND - 3))
        self.dash_from, self.dash_to = 12, max(40, w - 12 - int(config.PLAYER_SIZE))
        self.particles = ParticleSystem()
        self.time = 0.0
        self.set_look(skin, trail)

    def set_look(self, skin, trail):
        self.look = RockLook(skin, trail)
        self.particles.clear()

    def _rock(self):
        dash_time = (self.dash_to - self.dash_from) / config.PLAYER_RAM_SPEED
        half = self.STAND_TIME + dash_time
        t = self.time % (2 * half)
        right = t < half
        t = t if right else t - half
        if t < self.STAND_TIME:
            return (self.dash_from if right else self.dash_to), right, False
        x = self.dash_from + (self.dash_to - self.dash_from) * (t - self.STAND_TIME) / dash_time
        return (x if right else self.dash_from + self.dash_to - x), right, True

    def update(self, delta):
        self.time += delta
        x, right, dashing = self._rock()
        if dashing:
            y = self.small.get_height() - self.GROUND - config.PLAYER_SIZE / 2
            self.look.emit(self.particles, x + config.PLAYER_SIZE / 2, y, 1 if right else -1, delta)
        self.particles.update(delta)

    def render(self, surface):
        frame = self.rect.inflate(4 * U, 4 * U)
        add_halo(surface, frame, GLOW_GOLD, 0.25, spread=14)
        surface.blit(panel(frame.width, frame.height, BOX_THEME, depth=2), frame.topleft)
        small = self.small
        small.blit(self.back, (0, 0))
        x, right, dashing = self._rock()
        y = small.get_height() - self.GROUND - int(config.PLAYER_SIZE)
        if dashing:
            image, trail = self.look.dash_image(self.time)
            if right:
                x -= trail
        else:
            image = self.look.idle
        if not right:
            image = pygame.transform.flip(image, True, False)
        small.blit(image, (int(x), y))
        self.particles.render(small, (0, 0))
        surface.blit(pygame.transform.scale(small, self.rect.size), self.rect.topleft)


def rock_icon(skin, size=44):
    """Der stehende Stein mit Skin, klein (für Spieler-Karten)"""
    key = (skin, size)
    image = _rock_icons.get(key)
    if image is None:
        image = _rock_icons[key] = pygame.transform.scale(RockLook(skin, "standard").idle, (size, size))
    return image


_rock_icons = {}


# ==================================================================== Level-Bild


_pictures = {}


def level_picture(layout, cell, key=None):
    """Bild des ganzen Levels (cell Pixel pro Feld): Hintergrund seiner Welt, Blöcke in den Farben der
    Mini-Karte, Gegner als Punkte. key: zum Merken (z.B. die id des Levels)"""
    if not isinstance(layout, LevelLayout):
        layout = LevelLayout.from_dict(layout)
    cache_key = (key, cell) if key is not None else None
    if cache_key is not None and cache_key in _pictures:
        return _pictures[cache_key]
    biome = community.biome_index_of(layout.biome)
    colors = BIOMES[biome]["map"]
    width, height = layout.width * cell, layout.height * cell
    image = pygame.Surface((width, height))
    background = SpriteManager().get_biome_sprite(biome, "background")
    tile = pygame.transform.scale(background, (height, height))
    for x in range(0, width, height):
        image.blit(tile, (x, 0))
    dark = pygame.Surface((width, height), pygame.SRCALPHA)
    dark.fill((0, 0, 0, 70))
    image.blit(dark, (0, 0))

    def fill(color, col, row, w=1, h=1):
        image.fill(color, (col * cell, row * cell, w * cell, h * cell))

    for row in range(layout.height):
        for col in range(layout.width):
            if layout.back[row][col] == BACK_ROCK:
                fill(colors["back"], col, row)
            char = layout.cells[row][col]
            if char == SHOOTER:
                fill((255, 0, 13), col, row)  # Shooter: rot (ein Gegner)
            elif char in (GROUND, CRACKED):
                color = colors["ground"] if char == GROUND else colors["cracked"]
                fill(color, col, row)
                if row == 0 or layout.cells[row - 1][col] not in (GROUND, CRACKED, SHOOTER):
                    image.fill(lighten(color, 0.35), (col * cell, row * cell, cell, max(1, cell // 3)))  # Kante oben
            water = layout.water[row][col]
            if water in (WATER, SUSPICIOUS_WATER):
                layer = pygame.Surface((cell, cell), pygame.SRCALPHA)
                layer.fill((50, 110, 220, 150) if water == WATER else (98, 160, 40, 170))
                image.blit(layer, (col * cell, row * cell))
    for col, row in layout.enemies:
        fill((255, 242, 0) if layout.is_desert_slime((col, row)) else (255, 0, 85), col, row)
    for col, row in layout.guards:  # Waldwächter orange, Killer Crystals rosa, SLIMERS MINIONS hellgrau
        kind = layout.guard_kind((col, row))
        fill((247, 174, 184) if kind == "crystal" else (180, 180, 180) if kind == "minion" else (255, 170, 60), col, row)
    for (col, row), kind in layout.powerups.items():
        fill((255, 0, 85) if kind == "heart" else (255, 150, 255), col, row)  # Power-up: rosa, Herz rot
    for col, row in layout.sliders:
        fill((146, 107, 183) if layout.is_alpha_slider((col, row)) else (110, 130, 160), col, row)
    if layout.boss is not None:
        fill((255, 90, 160), layout.boss[0] - 1, layout.boss[1] - 2, 3, 4)
    else:
        fill(config.COLOR_GOAL, layout.goal[0], layout.goal[1] - 2, 2, 3)
    fill((255, 255, 255), layout.player[0], layout.player[1])
    if cache_key is not None:
        _pictures[cache_key] = image
    return image


def draw_picture(surface, picture, rect, offset_x=0):
    """Ausschnitt eines Level-Bilds in rect (passend skaliert in der Höhe) mit Rahmen"""
    scale = rect.height / picture.get_height()
    view_w = min(picture.get_width(), int(rect.width / scale) + 1)
    offset_x = max(0, min(picture.get_width() - view_w, int(offset_x)))
    part = picture.subsurface((offset_x, 0, view_w, picture.get_height()))
    image = pygame.transform.scale(part, (min(rect.width, int(view_w * scale)), rect.height))
    surface.fill((10, 10, 14), rect)
    surface.blit(image, rect.topleft)
    pygame.draw.rect(surface, (0, 0, 0), rect, 2)


# =========================================================================== Karten


def draw_level_card(surface, rect, level, hover=False, done=False, time=0.0):
    """Steckbrief eines Levels wie in Geometry Dash: Bild, Name, Ersteller, Schwierigkeit, Länge,
    Likes und wie oft es gespielt wurde"""
    if hover:
        add_halo(surface, rect, GLOW_GOLD, 0.45, spread=12)
    surface.blit(panel(rect.width, rect.height, CARD_HOVER if hover else CARD_THEME, depth=2), rect.topleft)
    picture = level_picture(level["layout"], 3, key=level.get("id"))
    pic_rect = pygame.Rect(rect.x + 12, rect.y + 12, 168, rect.height - 24)
    draw_picture(surface, picture, pic_rect)

    x = pic_rect.right + 16
    name_scale = fit_scale(level["name"], 300, 3)
    draw_text(surface, level["name"], (x, rect.y + 14), name_scale, COLOR_HIGHLIGHT if hover else (255, 255, 255),
              anchor="topleft")
    draw_text(surface, f"BY {level['creator']}", (x, rect.y + 44), 2, GRAY, anchor="topleft")
    biome = BIOMES[community.biome_index_of(level.get("biome"))]["name"]
    draw_text(surface, f"{community.length_name(level['width'])} - {biome}", (x, rect.y + 64), 2, DIM,
              anchor="topleft")

    # Schwierigkeit: Gesicht mit Namen darunter
    diff = level.get("difficulty", "EASY")
    face_x = rect.right - 200
    draw_face(surface, diff, (face_x, rect.centery - 8), 3)
    draw_text(surface, diff, (face_x, rect.bottom - 16), 2, community.difficulty_color(diff))

    # Likes und Spiele
    stat_x = rect.right - 120
    draw_icon(surface, "heart", (stat_x, rect.y + 26), 3)
    draw_text(surface, str(level.get("likes", 0)), (stat_x + 18, rect.y + 26), 2, (255, 255, 255), anchor="midleft")
    draw_icon(surface, "play", (stat_x, rect.y + 58), 3, colors={"w": (120, 200, 255)})
    draw_text(surface, str(level.get("plays", 0)), (stat_x + 18, rect.y + 58), 2, (255, 255, 255), anchor="midleft")
    if done:
        draw_icon(surface, "check", (rect.right - 22, rect.y + 20), 2)


def draw_creator_card(surface, rect, creator, hover=False):
    """Steckbrief eines Creators: sein Stein, Name, wie viele Level und Follower - rechts, seit wann er
    dabei ist ("JOINED 5 MINUTES AGO")"""
    if hover:
        add_halo(surface, rect, GLOW_GOLD, 0.45, spread=12)
    surface.blit(panel(rect.width, rect.height, CARD_HOVER if hover else CARD_THEME, depth=2), rect.topleft)
    icon = rock_icon(creator.get("skin", "standard"), 52)
    surface.blit(icon, (rect.x + 20, rect.centery - 26))
    draw_text(surface, creator["name"], (rect.x + 96, rect.centery - 12), 4,
              COLOR_HIGHLIGHT if hover else (255, 255, 255), anchor="midleft")
    count = creator.get("levels", 0)
    line = f"{count} LEVEL{'' if count == 1 else 'S'}"
    followers = creator.get("followers")
    if followers is not None:
        line += f" - {followers} FOLLOWER{'' if followers == 1 else 'S'}"
    draw_text(surface, line, (rect.x + 96, rect.centery + 20), 2, GRAY, anchor="midleft")
    joined = community.time_ago(creator.get("joined"))
    if joined:
        right = rect.right - 56
        draw_text(surface, "JOINED", (right, rect.centery - 11), 2, DIM, anchor="midright")
        draw_text(surface, joined, (right, rect.centery + 11), 2, (255, 255, 255), anchor="midright")
    draw_icon(surface, "arrow_right", (rect.right - 30, rect.centery), 2)


def draw_draft_card(surface, rect, draft, hover=False):
    if hover:
        add_halo(surface, rect, GLOW_GOLD, 0.45, spread=12)
    surface.blit(panel(rect.width, rect.height, CARD_HOVER if hover else CARD_THEME, depth=2), rect.topleft)
    layout = LevelLayout.from_dict(draft["layout"])
    picture = level_picture(layout, 3)
    pic_rect = pygame.Rect(rect.x + 12, rect.y + 12, 168, rect.height - 24)
    draw_picture(surface, picture, pic_rect)
    x = pic_rect.right + 16
    name = draft.get("name") or "UNNAMED LEVEL"
    draw_text(surface, name, (x, rect.y + 14), fit_scale(name, 300, 3),
              COLOR_HIGHLIGHT if hover else (255, 255, 255), anchor="topleft")
    biome = BIOMES[community.biome_index_of(layout.biome)]["name"]
    draw_text(surface, f"{community.length_name(layout.width)} ({layout.width}) - {biome}", (x, rect.y + 44), 2,
              GRAY, anchor="topleft")
    if draft.get("verified"):
        draw_text(surface, "VERIFIED - READY TO PUBLISH", (x, rect.y + 64), 2, GOOD_COLOR, anchor="topleft")
    else:
        draw_text(surface, "NOT VERIFIED YET", (x, rect.y + 64), 2, DIM, anchor="topleft")


FACES = {  # Gesichter der Schwierigkeiten (f = Farbe der Schwierigkeit)
    "happy": [".fffffff.", "fffffffff", "ffkfffkff", "ffkfffkff", "fffffffff", "fkfffffkf", "ffkkkkkff",
              "fffffffff", ".fffffff."],
    "angry": [".fffffff.", "fkkfffkkf", "fffkfkfff", "ffkfffkff", "fffffffff", "fffffffff", "ffkkkkkff",
              "fkfffffkf", ".fffffff."],
    "demon": ["f.......f", "ff.fff.ff", "fffffffff", "fkkfffkkf", "ffkkfkkff", "fffffffff", "fkkkkkkkf",
              "fkfkfkfkf", ".fffffff."],
}


def draw_face(surface, difficulty, center, scale=3):
    from screens import ui
    kind = "happy" if difficulty in ("EASY", "NORMAL") else "demon" if difficulty == "DEMON" else "angry"
    name = "face_" + kind
    if name not in ui.ICONS:
        ui.ICONS[name] = FACES[kind]
    draw_icon(surface, name, center, scale, colors={"f": community.difficulty_color(difficulty), "k": (0, 0, 0)})


# ============================================================================ Reiter


class Tabs:
    """Reiter nebeneinander; der gewählte leuchtet"""

    def __init__(self, labels, center_y, width=200, height=42, gap=10, center_x=CENTER_X):
        self.labels = list(labels)
        self.selected = 0
        total = len(labels) * width + (len(labels) - 1) * gap
        left = center_x - total // 2
        self.rects = [pygame.Rect(left + i * (width + gap), center_y - height // 2, width, height)
                      for i in range(len(labels))]
        self.hover = None

    def handle_event(self, event):
        """Gibt die Nummer des angeklickten Reiters zurück (sonst None)"""
        if event.type == pygame.MOUSEMOTION:
            self.hover = next((i for i, r in enumerate(self.rects) if r.collidepoint(event.pos)), None)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for i, rect in enumerate(self.rects):
                if rect.collidepoint(event.pos):
                    return i
        return None

    def render(self, surface):
        for i, (rect, label) in enumerate(zip(self.rects, self.labels)):
            selected = i == self.selected
            if selected:
                add_halo(surface, rect, GLOW_GOLD, 0.5, spread=12)
            theme = "focus" if selected else ("button" if i == self.hover else TAB_THEME)
            surface.blit(panel(rect.width, rect.height, theme, depth=2), rect.topleft)
            draw_text(surface, label, (rect.centerx, rect.centery - 1), fit_scale(label, rect.width - 16, 3),
                      (255, 255, 255))


# ========================================================================== Listen


class ListView:
    """Karten untereinander. Sind es mehr, als hinpassen, scrollt man: Mausrad, mit Finger oder Maus
    ziehen, Pfeiltasten hoch / runter, Bild hoch / runter (rechts zeigt eine Leiste, wo man ist).
    loader(page) gibt eine Anfrage (community.Request) zurück, deren Ergebnis (Einträge, gibt es mehr?)
    ist - weitere Seiten lädt die Liste von selbst nach, sobald man unten ankommt. on_click(Eintrag)
    beim Antippen einer Karte (nicht beim Ziehen)."""

    WHEEL_STEP = 48  # px pro Rasten am Mausrad
    DRAG_START = 8  # px: so weit muss man ziehen, damit es Scrollen statt Antippen ist
    BAR_WIDTH = 6  # die Scroll-Leiste rechts neben den Karten

    def __init__(self, rect, kind, loader, on_click, empty_text="NOTHING HERE YET", card_height=88, gap=10,
                 is_done=None, on_delete=None):
        self.rect = pygame.Rect(rect)
        self.kind = kind  # "level", "creator" oder "draft"
        self.loader = loader
        self.on_click = on_click
        self.on_delete = on_delete  # Entwürfe: X oben rechts
        self.is_done = is_done or (lambda level_id: False)
        self.empty_text = empty_text
        self.card_height, self.gap = card_height, gap
        self.items = []
        self.more = False
        self.pages = 0  # so viele Seiten sind geladen
        self.keep = 0  # beim Neuladen: so viele Einträge wieder laden (dann bleibt die Stelle)
        self.fresh = True  # die nächste Antwort ersetzt die Liste (sonst kommt sie unten dazu)
        self.request = None
        self.error = None
        self.hover = None
        self.scroll = 0.0  # px: so weit ist die Liste nach oben geschoben
        self.press = None  # Maus / Finger gedrückt: (y, scroll beim Drücken, wird gezogen?)
        self.time = 0.0

    # ------------------------------------------------------------------ Laden

    def reload(self, page=None):
        """Neu laden - reload(0): von oben; reload(): die Stelle bleibt, wo sie war"""
        if page == 0:
            self.scroll = 0.0
            self.keep = 0
        else:
            self.keep = len(self.items)
        self.error = None
        self.pages = 0
        self.fresh = True
        self.request = self.loader(0)

    def _load_more(self):
        self.fresh = False
        self.request = self.loader(self.pages)

    @staticmethod
    def _key(item):
        return item.get("id") or item.get("name") if isinstance(item, dict) else item

    # ------------------------------------------------------------------ Scrollen

    def content_height(self):
        count = len(self.items)
        return count * self.card_height + max(0, count - 1) * self.gap

    def max_scroll(self):
        return max(0, self.content_height() - self.rect.height)

    def scroll_by(self, dy):
        self.scroll = max(0.0, min(float(self.max_scroll()), self.scroll + dy))

    def card_rects(self):
        top = self.rect.y - int(self.scroll)
        return [pygame.Rect(self.rect.x, top + i * (self.card_height + self.gap), self.rect.width,
                            self.card_height) for i in range(len(self.items))]

    def _card_at(self, pos):
        if not self.rect.collidepoint(pos):
            return None
        return next((i for i, r in enumerate(self.card_rects()) if r.collidepoint(pos)), None)

    def _delete_rect(self, card):
        return pygame.Rect(card.right - 46, card.y + 8, 36, 36)

    # ------------------------------------------------------------------ Eingabe

    def handle_event(self, event):
        step = self.card_height + self.gap
        if event.type == pygame.MOUSEWHEEL:
            self.scroll_by(-event.y * self.WHEEL_STEP)
            return True
        if event.type == pygame.KEYDOWN:
            keys = {pygame.K_DOWN: step, pygame.K_UP: -step, pygame.K_PAGEDOWN: self.rect.height - step,
                    pygame.K_PAGEUP: step - self.rect.height}
            if event.key in keys:
                self.scroll_by(keys[event.key])
                return True
        elif event.type == pygame.MOUSEMOTION:
            if self.press is not None:
                y, scroll, dragging = self.press
                if dragging or abs(event.pos[1] - y) > self.DRAG_START:
                    self.press = (y, scroll, True)
                    self.scroll = scroll
                    self.scroll_by(y - event.pos[1])
                    self.hover = None
                    return True
            self.hover = self._card_at(event.pos)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and self.rect.collidepoint(event.pos):
            self.press = (event.pos[1], self.scroll, False)
            return True
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1 and self.press is not None:
            dragging = self.press[2]
            self.press = None
            index = None if dragging else self._card_at(event.pos)
            if index is not None:
                item, card = self.items[index], self.card_rects()[index]
                if self.on_delete is not None and self._delete_rect(card).collidepoint(event.pos):
                    self.on_delete(item)
                else:
                    self.on_click(item)
            return True
        return False

    # ------------------------------------------------------------------ Update/Render

    def update(self, delta):
        self.time += delta
        if self.request is not None and self.request.done:
            request, self.request = self.request, None
            if request.error:
                self.error, self.more = request.error, False
                if self.fresh:
                    self.items = []
            else:
                items, self.more = request.result
                if self.fresh:
                    self.items = list(items)
                else:  # (unten dazu - ohne doppelte, falls sich dazwischen etwas verschoben hat)
                    known = {self._key(item) for item in self.items}
                    self.items += [item for item in items if self._key(item) not in known]
                self.pages += 1
            self.fresh = False
        # weitere Seiten: bis zur alten Stelle (nach reload) - oder sobald man unten ankommt
        if self.request is None and self.more and not self.error:
            if len(self.items) < self.keep or self.scroll >= self.max_scroll() - self.card_height:
                self._load_more()
        if not (self.more and len(self.items) < self.keep):  # (lädt noch bis zur alten Stelle: nicht springen)
            self.scroll_by(0)

    def render(self, surface):
        if self.request is not None and self.fresh and not self.items:
            dots = "." * (1 + int(self.time * 3) % 3)
            draw_text(surface, "LOADING" + dots, self.rect.center, 3, GRAY)
            return
        if self.error and not self.items:
            draw_text(surface, self.error, self.rect.center, 3, ERROR_COLOR)
            return
        if not self.items:
            draw_text(surface, self.empty_text, self.rect.center, fit_scale(self.empty_text, self.rect.width, 3), GRAY)
            return
        clip = surface.get_clip()
        surface.set_clip(self.rect.clip(clip))
        for i, (item, card) in enumerate(zip(self.items, self.card_rects())):
            if card.bottom < self.rect.top or card.top > self.rect.bottom:
                continue  # (nicht zu sehen)
            hover = i == self.hover
            if self.kind == "level":
                draw_level_card(surface, card, item, hover, self.is_done(item.get("id")), self.time)
            elif self.kind == "creator":
                draw_creator_card(surface, card, item, hover)
            else:
                draw_draft_card(surface, card, item, hover)
            if self.on_delete is not None:
                rect = self._delete_rect(card)
                surface.blit(panel(rect.width, rect.height, "button", depth=1), rect.topleft)
                draw_text(surface, "X", (rect.centerx, rect.centery - 1), 2, (255, 255, 255))
        if self.request is not None and not self.fresh:  # lädt unten weitere
            dots = "." * (1 + int(self.time * 3) % 3)
            y = min(self.rect.bottom - 14, self.rect.y - int(self.scroll) + self.content_height() + 14)
            draw_text(surface, "LOADING" + dots, (self.rect.centerx, y), 2, GRAY)
        surface.set_clip(clip)
        self._render_bar(surface)

    def _render_bar(self, surface):
        """Rechts neben den Karten: wo man in der Liste ist (nur, wenn man scrollen kann)"""
        biggest = self.max_scroll()
        if biggest <= 0:
            return
        track = pygame.Rect(self.rect.right + 6, self.rect.y, self.BAR_WIDTH, self.rect.height)
        surface.fill((30, 30, 36), track)
        height = max(28, track.height * self.rect.height // self.content_height())
        y = track.y + int((track.height - height) * self.scroll / biggest)
        thumb = pygame.Rect(track.x, y, track.width, height)
        surface.fill(COLOR_HIGHLIGHT if self.press is not None and self.press[2] else (176, 176, 184), thumb)
