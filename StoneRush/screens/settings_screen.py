"""
SETTINGS (Knopf oben im Titelbildschirm): Sprache und Steuerung (gespeichert in settings.py).

LANGUAGE: sechs Knöpfe mit Pixel-Flagge - ENGLISH, DEUTSCH, ESPAÑOL, ITALIANO, ROMÂNĂ, にほんご (jede
Sprache steht in ihrer eigenen Sprache da, damit jeder seine findet). Anklicken: sofort ist alles in
dieser Sprache, auch dieser Bildschirm.

CONTROLS: für jede Aktion (nach links, nach rechts, springen, Dash, Pause) drei Plätze für Tasten.
Platz anklicken (oder auswählen + ENTER), dann die neue Taste drücken. ESC bricht ab, ENTF / RÜCKTASTE
macht den Platz leer. Eine Taste gehört immer nur zu einer Aktion (woanders wird sie frei). ESC selbst
ist fest: Pause und zurück. RESET: alle Tasten wie am Anfang. Die Touch-Knöpfe am Handy bleiben gleich.

Bedienung: Maus / Finger, oder Pfeiltasten + ENTER (TAB: weiter), ESC: zurück zum Titelbildschirm.
"""
import math
import pygame
from screens.base_screen import BaseScreen
from screens.ui import Button, Delayed, Sparks, draw_text, draw_icon, fit_scale, add_halo, GLOW_GOLD, U
from screens import pixel_font
from world.sky import Sky
import config
import lang
import settings

# Flaggen (Pixel, 12 x 9): Buchstabe = Farbe
FLAGS = {
    "en": ["RWBBWRRWBBWR", "BRWBWRRWBWRB", "BBRWWRRWWRBB", "WWWWWRRWWWWW", "RRRRRRRRRRRR",
           "WWWWWRRWWWWW", "BBRWWRRWWRBB", "BRWBWRRWBWRB", "RWBBWRRWBBWR"],
    "de": ["KKKKKKKKKKKK"] * 3 + ["RRRRRRRRRRRR"] * 3 + ["YYYYYYYYYYYY"] * 3,
    "es": ["RRRRRRRRRRRR"] * 2 + ["YYYYYYYYYYYY", "YYOOYYYYYYYY", "YYORYYYYYYYY", "YYOOYYYYYYYY",
                                 "YYYYYYYYYYYY"] + ["RRRRRRRRRRRR"] * 2,
    "it": ["GGGGWWWWRRRR"] * 9,
    "ro": ["BBBBYYYYRRRR"] * 9,
    "ja": ["WWWWWWWWWWWW", "WWWWWWWWWWWW", "WWWWWRRWWWWW", "WWWWRRRRWWWW", "WWWWRRRRWWWW",
           "WWWWRRRRWWWW", "WWWWWRRWWWWW", "WWWWWWWWWWWW", "WWWWWWWWWWWW"],
}
FLAG_COLORS = {
    "en": {"R": (200, 16, 46), "W": (255, 255, 255), "B": (1, 33, 105)},
    "de": {"K": (30, 30, 30), "R": (221, 0, 0), "Y": (255, 206, 0)},
    "es": {"R": (198, 11, 30), "Y": (255, 196, 0), "O": (173, 21, 25)},
    "it": {"G": (0, 146, 70), "W": (244, 245, 240), "R": (206, 43, 55)},
    "ro": {"B": (0, 43, 127), "Y": (252, 209, 22), "R": (206, 17, 38)},
    "ja": {"W": (255, 255, 255), "R": (188, 0, 45)},
}
FLAG_SCALE = 3

TITLE_Y = 44
LANG_TOP = 136  # Mitte der ersten Reihe der Sprach-Knöpfe
LANG_SIZE = (236, 48)
LANG_GAP = (12, 10)
CONTROLS_Y = 246
HINT_Y = 272
ROW_TOP = 312  # Mitte der ersten Tasten-Reihe
ROW_STEP = 44
SLOT_X = (340, 500, 660)
SLOT_SIZE = (150, 39)
NAME_X = 40  # Namen der Aktionen (linksbündig)
NAME_WIDTH = 245
BOTTOM_Y = 546
FOOT_Y = 586
GOLD = (255, 194, 14)
GRAY = (170, 170, 180)
CHOSEN = (120, 255, 140)


class SettingsScreen(BaseScreen):
    """SETTINGS: Sprache und Steuerung"""

    def __init__(self, game, back=None):
        super().__init__(game)
        self.back_action = back or game.show_title
        self.prefs = settings.current()
        self.time = 0.0
        self.sparks = Sparks()
        self.delayed = Delayed()
        self.waiting = None  # (Aktion, Platz): wartet auf die neue Taste
        self.flash = {}  # (Aktion, Platz) -> Sekunden: kurz aufleuchten (gerade belegt)
        center_x = config.WINDOW_WIDTH // 2
        self.lang_buttons = []
        for i, (code, name) in enumerate(settings.LANGUAGES):
            col, row = i % 3, i // 3
            x = center_x + (col - 1) * (LANG_SIZE[0] + LANG_GAP[0])
            y = LANG_TOP + row * (LANG_SIZE[1] + LANG_GAP[1])
            button = Button(lang.Raw(""), (x, y), size=LANG_SIZE, scale=3)
            button.code, button.label = code, lang.Raw(name)
            self.lang_buttons.append(button)
        self.slot_buttons = {}
        for r, (action, _) in enumerate(settings.ACTIONS):
            for slot in range(settings.SLOTS):
                y = ROW_TOP + r * ROW_STEP
                self.slot_buttons[(action, slot)] = Button("", (SLOT_X[slot], y), size=SLOT_SIZE, scale=2)
        self.reset_button = Button("RESET", (center_x - 130, BOTTOM_Y), size=(228, 54), scale=3)
        self.back_button = Button("BACK", (center_x + 130, BOTTOM_Y), size=(228, 54), scale=3)
        # Tastatur: Raster aus Reihen (oben die Sprachen, dann die Tasten-Plätze, unten RESET / BACK)
        self.grid = [self.lang_buttons[:3], self.lang_buttons[3:]]
        for action, _ in settings.ACTIONS:
            self.grid.append([self.slot_buttons[(action, slot)] for slot in range(settings.SLOTS)])
        self.grid.append([self.reset_button, self.back_button])
        self.buttons = [b for row in self.grid for b in row]
        self.focus = None  # (Reihe, Spalte) - erst mit der Tastatur sichtbar
        self._refresh_slots()

    def show(self):
        self.sky = Sky.shared()
        self.shade = pygame.Surface((config.WINDOW_WIDTH, config.WINDOW_HEIGHT), pygame.SRCALPHA)
        self.shade.fill((8, 10, 24, 150))

    # ------------------------------------------------------------------ Tasten-Plätze

    def _refresh_slots(self):
        for (action, slot), button in self.slot_buttons.items():
            keys = self.prefs.keys_for(action)
            button.text = settings.key_name(keys[slot]) if slot < len(keys) else lang.Raw("-")

    def _slot_of(self, button):
        return next((k for k, b in self.slot_buttons.items() if b is button), None)

    # ------------------------------------------------------------------ Eingabe

    def handle_event(self, event):
        if self.delayed.busy:
            return  # BACK wurde gerade gedrückt
        if self.waiting is not None and event.type == pygame.KEYDOWN:
            self._take_key(event.key)
            return
        if event.type == pygame.MOUSEMOTION:
            spot = self._find(event.pos)
            if spot is not None:
                self.focus = spot
                self._keyboard_focus = False
            elif not self._keyboard_focus:
                self.focus = None  # Maus weg vom Knopf: nichts mehr ausgewählt
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            spot = self._find(event.pos)
            if spot is None:
                self.waiting = None  # daneben geklickt: nicht mehr warten
                return
            self.focus = spot
            self._keyboard_focus = False
            self._activate(*spot)
        elif event.type == pygame.KEYDOWN:
            self._keyboard_focus = True
            if event.key == pygame.K_ESCAPE:
                self._activate_button(self.back_button)
            elif self.focus is None and event.key in (pygame.K_UP, pygame.K_DOWN, pygame.K_LEFT, pygame.K_RIGHT,
                                                      pygame.K_TAB, pygame.K_w, pygame.K_s, pygame.K_a, pygame.K_d):
                self.focus = self._grid_index(self.lang_buttons[[c for c, _ in settings.LANGUAGES]
                                                               .index(self.prefs.language)])
            elif event.key in (pygame.K_UP, pygame.K_w):
                self._move(-1, 0)
            elif event.key in (pygame.K_DOWN, pygame.K_s):
                self._move(1, 0)
            elif event.key in (pygame.K_LEFT, pygame.K_a):
                self._move(0, -1)
            elif event.key in (pygame.K_RIGHT, pygame.K_d):
                self._move(0, 1)
            elif event.key == pygame.K_TAB:
                index = (self.buttons.index(self._focused()) + 1) % len(self.buttons)
                self.focus = self._grid_index(self.buttons[index])
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE) and self.focus is not None:
                self._activate(*self.focus)

    _keyboard_focus = False

    def _find(self, pos):
        for r, row in enumerate(self.grid):
            for c, button in enumerate(row):
                if button.contains(pos):
                    return (r, c)
        return None

    def _grid_index(self, button):
        for r, row in enumerate(self.grid):
            if button in row:
                return (r, row.index(button))
        return None

    def _focused(self):
        return self.grid[self.focus[0]][self.focus[1]] if self.focus else self.buttons[0]

    def _move(self, dr, dc):
        r, c = self.focus
        if dr:
            width = len(self.grid[r])
            r = max(0, min(len(self.grid) - 1, r + dr))
            # Spalte ungefähr beibehalten (unten gibt es nur 2 Knöpfe)
            c = min(len(self.grid[r]) - 1, round(c * (len(self.grid[r]) - 1) / max(1, width - 1)))
        else:
            c = max(0, min(len(self.grid[r]) - 1, c + dc))
        self.focus = (r, c)

    def _activate(self, r, c):
        self._activate_button(self.grid[r][c])

    def _activate_button(self, button):
        if button is self.back_button:
            self.waiting = None
            button.press(self.sparks)
            self.delayed.start(self.back_action)
            return
        button.press(self.sparks)
        if button in self.lang_buttons:
            self.prefs.set_language(button.code)
            self.waiting = None
        elif button is self.reset_button:
            self.prefs.reset_keys()
            self.waiting = None
            self._refresh_slots()
        else:
            self.waiting = self._slot_of(button)

    def _take_key(self, key):
        """Die neue Taste für den Platz, auf den gewartet wird"""
        action, slot = self.waiting
        self.waiting = None
        if key == pygame.K_ESCAPE:
            return  # abgebrochen
        if key in (pygame.K_DELETE, pygame.K_BACKSPACE):
            self.prefs.clear_key(action, slot)
        elif self.prefs.set_key(action, slot, key):
            keys = self.prefs.keys_for(action)
            slot = keys.index(key) if key in keys else slot
            self.flash[(action, slot)] = 0.5
        self._refresh_slots()

    # ------------------------------------------------------------------ Update / Render

    def update(self, delta):
        self.time += delta
        self.sky.update(delta)
        focused = self._focused() if self.focus else None
        for button in self.buttons:
            button.focused = button is focused or (self.waiting is not None
                                                   and self.slot_buttons.get(self.waiting) is button)
            button.update(delta)
        self.flash = {k: t - delta for k, t in self.flash.items() if t - delta > 0}
        self.sparks.update(delta)
        self.delayed.update(delta)

    def render(self, surface):
        self.sky.render(surface)
        surface.blit(self.shade, (0, 0))
        center_x = config.WINDOW_WIDTH // 2
        draw_text(surface, "SETTINGS", (center_x, TITLE_Y), 5, (255, 255, 255), GLOW_GOLD,
                  0.7 + 0.2 * math.sin(self.time * 3))
        draw_text(surface, "LANGUAGE", (center_x, LANG_TOP - 46), 3, GOLD)
        for button in self.lang_buttons:
            self._render_language(surface, button)
        draw_text(surface, "CONTROLS", (center_x, CONTROLS_Y), 3, GOLD)
        if self.waiting is not None:
            blink = 0.6 + 0.4 * math.sin(self.time * 8)
            draw_text(surface, "PRESS A KEY", (center_x, HINT_Y), 2, (255, 255, 255), GLOW_GOLD, blink)
        else:
            hint = "TAP A SLOT, THEN PRESS A KEY" if self.uses_touch() else "CLICK A SLOT, THEN PRESS A KEY"
            draw_text(surface, hint, (center_x, HINT_Y), 2, GRAY)
        for r, (action, name) in enumerate(settings.ACTIONS):
            y = ROW_TOP + r * ROW_STEP
            scale = fit_scale(name, NAME_WIDTH, 3)
            pixel_font.draw(surface, name, (NAME_X, y), scale, (255, 255, 255), anchor="midleft")
        for key, button in self.slot_buttons.items():
            original = button.text
            if key == self.waiting:
                button.text = lang.Raw("?" if int(self.time * 3) % 2 == 0 else "")
            button.render(surface)
            button.text = original
            if key in self.flash:
                add_halo(surface, button.rect, (120, 255, 140), self.flash[key] * 2, spread=12)
        self.reset_button.render(surface)
        self.back_button.render(surface)
        self.sparks.render(surface)
        foot = "ESC: CANCEL   DEL: CLEAR" if self.waiting is not None else "ESC IS ALWAYS PAUSE AND BACK"
        draw_text(surface, foot, (center_x, FOOT_Y), 2, GRAY)

    def _render_language(self, surface, button):
        """Sprach-Knopf: Flagge, Name in der eigenen Sprache - die gewählte grün mit Haken"""
        chosen = button.code == self.prefs.language
        button.render(surface)
        body = button.rect.move(0, 2 * U if button.pressed else 0)
        flag = _flag(button.code)
        flag_rect = flag.get_rect(midleft=(body.x + 16, body.centery - U // 2))
        surface.blit(flag, flag_rect)
        text_left = flag_rect.right + 14
        width = body.right - 14 - (24 if chosen else 0) - text_left
        scale = fit_scale(button.label, width, 3)
        pixel_font.draw(surface, button.label, ((text_left + body.right - (24 if chosen else 0) - 14) // 2,
                                                body.centery - U // 2), scale,
                        CHOSEN if chosen else (255, 255, 255))
        if chosen:
            draw_icon(surface, "check", (body.right - 22, body.centery - U // 2), 2)


_flags = {}


def _flag(code):
    """Pixel-Flagge mit dunklem Rand, scharf vergrößert"""
    image = _flags.get(code)
    if image is None:
        rows = FLAGS[code]
        colors = FLAG_COLORS[code]
        small = pygame.Surface((len(rows[0]) + 2, len(rows) + 2))
        small.fill((20, 16, 24))
        for y, row in enumerate(rows):
            for x, c in enumerate(row):
                small.set_at((x + 1, y + 1), colors[c])
        image = _flags[code] = pygame.transform.scale(small, (small.get_width() * FLAG_SCALE,
                                                              small.get_height() * FLAG_SCALE))
    return image
