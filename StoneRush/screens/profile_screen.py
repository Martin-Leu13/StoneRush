"""
Spieler-Profile (profiles.py): jeder Spieler hat seinen eigenen Spielstand.

ProfileScreen - "WHO IS PLAYING?": beim Start (wenn noch keiner gewählt ist) und über den
Spieler-Knopf oben links im Titelbildschirm.
  - Name anklicken / antippen (oder Pfeiltasten + ENTER): mit diesem Spieler spielen
  - Stift neben dem Namen (oder Taste R): Spieler umbenennen - sein Spielstand und seine Level bleiben
  - X neben dem Namen (oder Taste ENTF): Spieler löschen - mit Rückfrage
  - NEW PLAYER: neuen Spieler anlegen
  - BACK / ESC: zurück zum Titelbildschirm (nur, wenn schon ein Spieler gewählt ist)

NameScreen - "WHAT IS YOUR NAME?": Namen eintippen, mit der Tastatur oder mit der Tastatur auf
dem Bildschirm (wie am PC, fürs Handy - screens/custom_ui.py). ENTER / OK legt den Spieler an,
ESC / CANCEL geht zurück.
"""
import math
import pygame
from screens.base_screen import BaseScreen
from screens.ui import Button, Delayed, Sparks, draw_text, panel, add_halo, fit_scale, U, COLOR_HIGHLIGHT, GLOW_GOLD
from screens.custom_ui import Keyboard
from profiles import NAME_LENGTH, typed_chars
from world.sky import Sky
import config

CENTER_X = config.WINDOW_WIDTH // 2
GRAY = (190, 190, 196)
CONFIRM_THEME = ((60, 60, 66), (52, 52, 58), (255, 126, 0), None)


class _Background:
    """Himmel mit ziehenden Wolken, etwas abgedunkelt (wie im Skin-Menü)"""

    def __init__(self):
        self.sky = Sky.shared()
        self.overlay = pygame.Surface((config.WINDOW_WIDTH, config.WINDOW_HEIGHT), pygame.SRCALPHA)
        self.overlay.fill((0, 0, 0, 140))

    def update(self, delta):
        self.sky.update(delta)

    def render(self, surface):
        self.sky.render(surface)
        surface.blit(self.overlay, (0, 0))


# ====================================================================== Auswahl


class ProfileScreen(BaseScreen):
    """Wer spielt?"""

    NAME_SIZE = (210, 48)
    X_SIZE = (48, 48)
    GROUP_WIDTH = 210 + 8 + 48 + 6 + 48  # Name, Stift, X
    ROW_Y0, ROW_STEP = 148, 78

    def __init__(self, game):
        super().__init__(game)
        self.time = 0.0
        self.sparks = Sparks()
        self.delayed = Delayed()
        self.renaming = None  # Name des Spielers, der gerade umbenannt wird (dann ist die Tastatur offen)
        self.keyboard = None
        self.rename_request = None
        self.confirm = None  # Name des Spielers, der gelöscht werden soll (Rückfrage offen)
        self.confirm_focus = 1  # 0 = YES, 1 = NO
        self.confirm_buttons = [Button("YES", (CENTER_X - 100, 372), size=(168, 54), scale=4),
                                Button("NO", (CENTER_X + 100, 372), size=(168, 54), scale=4)]
        self._build()

    def _build(self):
        """Knöpfe für alle Spieler (bis 4 in einer Spalte, sonst in zwei), NEW PLAYER und BACK"""
        profiles = self.game.profiles
        names = profiles.names()
        self.columns = 1 if len(names) <= 4 else 2
        xs = (CENTER_X,) if self.columns == 1 else (200, 600)
        self.items = []  # [(Knopf, Aktion, Name oder None)]
        self.rename_buttons = {}  # Name -> Stift-Knopf
        self.delete_buttons = {}  # Name -> X-Knopf
        self.info = {}  # Name -> Zeile unter dem Knopf
        width = self.NAME_SIZE[0]
        for i, name in enumerate(names):
            x, y = xs[i % self.columns], self.ROW_Y0 + (i // self.columns) * self.ROW_STEP
            left = x - self.GROUP_WIDTH // 2
            scale = fit_scale(name, width - 8 * U, 4)
            button = Button(name, (left + width // 2, y), size=self.NAME_SIZE, scale=scale)
            self.items.append((button, lambda n=name: self.game.choose_player(n), name))
            pencil_x = left + width + 8 + self.X_SIZE[0] // 2
            self.rename_buttons[name] = Button("", (pencil_x, y), size=self.X_SIZE, scale=3, icon_name="pencil")
            self.delete_buttons[name] = Button("X", (pencil_x + self.X_SIZE[0] + 6, y), size=self.X_SIZE, scale=3)
            done = len(profiles.progress(name).completed)
            playing = "PLAYING - " if name == profiles.current else ""
            self.info[name] = f"{playing}{done} / {config.LEVEL_COUNT} LEVELS"
        self.player_count = len(names)
        if profiles.can_add():
            self.items.append((Button("NEW PLAYER", (CENTER_X, 470), size=(300, 57), scale=4),
                               self.game.show_new_player, None))
        if profiles.current is not None:
            self.items.append((Button("BACK", (CENTER_X, 545), size=(201, 54), scale=4),
                               self.game.show_title, None))
        current = names.index(profiles.current) if profiles.current in names else 0
        self.focus = min(current, len(self.items) - 1)

    def show(self):
        self.background = _Background()

    # ------------------------------------------------------------------ Eingabe

    def handle_event(self, event):
        if self.delayed.busy:
            return
        if self.keyboard is not None:
            self._handle_rename(event)
            return
        if self.confirm is not None:
            self._handle_confirm(event)
            return
        if event.type == pygame.MOUSEMOTION:
            for i, (button, _, _) in enumerate(self.items):
                if button.contains(event.pos):
                    self.focus = i
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for name, button in self.rename_buttons.items():
                if button.contains(event.pos):
                    self._start_rename(name)
                    return
            for name, button in self.delete_buttons.items():
                if button.contains(event.pos):
                    self._ask_delete(name)
                    return
            for i, (button, _, _) in enumerate(self.items):
                if button.contains(event.pos):
                    self.focus = i
                    self._activate(i)
        elif event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                self._activate(self.focus)
            elif event.key in (pygame.K_DELETE, pygame.K_BACKSPACE):
                name = self.items[self.focus][2]
                if name is not None:
                    self._ask_delete(name)
            elif event.key == pygame.K_r:
                name = self.items[self.focus][2]
                if name is not None:
                    self._start_rename(name)
            elif event.key == pygame.K_ESCAPE:
                if self.game.profiles.current is not None:
                    self.game.show_title()
            elif event.key in (pygame.K_UP, pygame.K_w):
                self._move(0, -1)
            elif event.key in (pygame.K_DOWN, pygame.K_s, pygame.K_TAB):
                self._move(0, 1)
            elif event.key in (pygame.K_LEFT, pygame.K_a):
                self._move(-1, 0)
            elif event.key in (pygame.K_RIGHT, pygame.K_d):
                self._move(1, 0)

    def _move(self, dx, dy):
        """Pfeiltasten: in der Spieler-Liste wie in einem Gitter, darunter NEW PLAYER und BACK"""
        n, cols, focus = self.player_count, self.columns, self.focus
        if focus < n:
            if dx:
                target = focus + dx
                if 0 <= target < n and target // cols == focus // cols:
                    self.focus = target
            elif dy < 0 and focus - cols >= 0:
                self.focus = focus - cols
            elif dy > 0:
                target = focus + cols
                self.focus = target if target < n else min(n, len(self.items) - 1)
        elif dy < 0 or dx < 0:
            self.focus = focus - 1 if focus - 1 >= n else max(0, n - 1)
        elif dy > 0 or dx > 0:
            self.focus = min(len(self.items) - 1, focus + 1)

    def _activate(self, index):
        button, action, _ = self.items[index]
        button.press(self.sparks)
        self.delayed.start(action)

    # ------------------------------------------------------------- Umbenennen

    def _start_rename(self, name):
        """Tastatur auf, mit dem alten Namen schon drin"""
        self.rename_buttons[name].press(self.sparks)
        self.renaming = name
        self.keyboard = Keyboard(f"RENAME {name}", text=name, max_length=NAME_LENGTH, char_filter=typed_chars,
                                 ok_label="RENAME", hint="PROGRESS, SKINS AND LEVELS STAY WITH THE PLAYER",
                                 shade_alpha=0)

    def _handle_rename(self, event):
        if self.rename_request is not None:
            return  # wartet noch auf die Antwort
        result = self.keyboard.handle_event(event)
        if result == "ok":
            if not self.keyboard.text.strip():
                self.keyboard.show_error("TYPE THE NEW NAME")
                return
            self.keyboard.ok_button.press(self.sparks)
            self.rename_request = self.game.rename_player(self.renaming, self.keyboard.text)
        elif result == "cancel":
            self.keyboard.cancel_button.press(self.sparks)
            self.renaming = self.keyboard = None

    def _check_rename(self):
        """Antwort da? Fehler zeigen oder die Liste mit dem neuen Namen bauen"""
        request = self.rename_request
        if request is None or not request.done:
            return
        self.rename_request = None
        if request.error is not None:
            self.keyboard.show_error(request.error)
            return
        new = request.result
        self.renaming = self.keyboard = None
        self._build()
        names = self.game.profiles.names()
        if new in names:
            self.focus = names.index(new)
            self.sparks.burst(self.items[self.focus][0].rect, [GLOW_GOLD, (255, 255, 255), COLOR_HIGHLIGHT], count=40)

    # ---------------------------------------------------------------- Löschen

    def _ask_delete(self, name):
        self.confirm = name
        self.confirm_focus = 1  # erst einmal NO
        self.delete_buttons[name].press(self.sparks)

    def _handle_confirm(self, event):
        if event.type == pygame.MOUSEMOTION:
            for i, button in enumerate(self.confirm_buttons):
                if button.contains(event.pos):
                    self.confirm_focus = i
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for i, button in enumerate(self.confirm_buttons):
                if button.contains(event.pos):
                    self._answer(i == 0)
        elif event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_a, pygame.K_d, pygame.K_TAB):
                self.confirm_focus = 1 - self.confirm_focus
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                self._answer(self.confirm_focus == 0)
            elif event.key == pygame.K_ESCAPE:
                self._answer(False)

    def _answer(self, delete):
        name, self.confirm = self.confirm, None
        if not delete:
            return
        self.game.remove_player(name)
        if not self.game.profiles.names():
            self.game.show_new_player()  # keiner mehr da: gleich einen neuen anlegen
        else:
            self._build()

    # ------------------------------------------------------------- Update/Render

    def update(self, delta):
        self.time += delta
        self.background.update(delta)
        self._check_rename()
        for i, (button, _, _) in enumerate(self.items):
            button.focused = (i == self.focus) and self.confirm is None and self.keyboard is None
            button.update(delta)
        for button in list(self.rename_buttons.values()) + list(self.delete_buttons.values()):
            button.update(delta)
        if self.keyboard is not None:
            self.keyboard.update(delta)
        for i, button in enumerate(self.confirm_buttons):
            button.focused = (i == self.confirm_focus)
            button.update(delta)
        self.sparks.update(delta)
        self.delayed.update(delta)

    def render(self, surface):
        self.background.render(surface)
        if self.keyboard is not None:  # Umbenennen: nur die Tastatur (wie beim neuen Spieler)
            self.keyboard.render(surface)
            self.sparks.render(surface)
            return
        draw_text(surface, "WHO IS PLAYING?", (CENTER_X, 64), 5, (255, 255, 255), GLOW_GOLD,
                  0.6 + 0.2 * math.sin(self.time * 2.5))
        current = self.game.profiles.current
        for button, _, name in self.items:
            button.render(surface)
            if name is not None:
                self.rename_buttons[name].render(surface)
                self.delete_buttons[name].render(surface)
                color = COLOR_HIGHLIGHT if name == current else GRAY
                group_x = button.rect.left + self.GROUP_WIDTH // 2
                draw_text(surface, self.info[name], (group_x, button.rect.bottom + 16), 2, color)
        if not self.game.profiles.names():
            draw_text(surface, "NO PLAYERS YET", (CENTER_X, 250), 3, GRAY)
        self.sparks.render(surface)
        if self.confirm is not None:
            self._render_confirm(surface)

    def _render_confirm(self, surface):
        shade = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        shade.fill((0, 0, 0, 150))
        surface.blit(shade, (0, 0))
        box = pygame.Rect(0, 0, 600, 240)
        box.center = (CENTER_X, 300)
        add_halo(surface, box, GLOW_GOLD, 0.35, spread=16)
        surface.blit(panel(box.width, box.height, CONFIRM_THEME, depth=2), box.topleft)
        question = f"DELETE {self.confirm}?"
        draw_text(surface, question, (CENTER_X, box.y + 52), fit_scale(question, box.width - 40, 4), (255, 255, 255))
        draw_text(surface, "ALL LEVELS AND SKINS OF THIS", (CENTER_X, box.y + 100), 2, GRAY)
        draw_text(surface, "PLAYER ARE LOST FOREVER", (CENTER_X, box.y + 122), 2, GRAY)
        for button in self.confirm_buttons:
            button.render(surface)


# ================================================================ Namen eintippen


class NameScreen(BaseScreen):
    """Neuen Spieler anlegen: Namen eintippen (Tastatur wie am PC, siehe screens/custom_ui.py)"""

    def __init__(self, game):
        super().__init__(game)
        self.sparks = Sparks()
        self.delayed = Delayed()
        self.can_cancel = bool(game.profiles.names())  # sonst muss erst ein Spieler her
        old = game.profiles.old_progress()
        self.old_levels = len(old.completed) if old is not None else 0
        self.keyboard = Keyboard("WHAT IS YOUR NAME?", max_length=NAME_LENGTH, char_filter=typed_chars,
                                 can_cancel=self.can_cancel, shade_alpha=0)

    # (wie die Tastatur - für Tests und Hilfen)
    @property
    def name(self):
        return self.keyboard.text

    @property
    def keys(self):
        return self.keyboard.keys

    @property
    def ok_button(self):
        return self.keyboard.ok_button

    @property
    def cancel_button(self):
        return self.keyboard.cancel_button

    def show(self):
        self.background = _Background()
        if self.old_levels:
            self.keyboard.hint = f"YOUR OLD PROGRESS ({self.old_levels} LEVELS) GOES TO THIS PLAYER"
        else:
            self.keyboard.hint = "TAP THE LETTERS" if self.uses_touch() else "TYPE ON THE KEYBOARD OR CLICK THE LETTERS"

    def _ok(self):
        text = self.keyboard.text
        error = self.game.profiles.add(text) if text.strip() else "TYPE YOUR NAME"
        if error is not None:
            self.keyboard.show_error(error)
            return
        self.keyboard.ok_button.press(self.sparks)
        name = self.game.profiles.current
        self.delayed.start(lambda: self.game.choose_player(name))

    def _cancel(self):
        if self.can_cancel:
            self.keyboard.cancel_button.press(self.sparks)
            self.delayed.start(self.game.show_profiles)

    def handle_event(self, event):
        if self.delayed.busy:
            return
        result = self.keyboard.handle_event(event)
        if result == "ok":
            self._ok()
        elif result == "cancel":
            self._cancel()

    def update(self, delta):
        self.background.update(delta)
        self.keyboard.update(delta)
        self.sparks.update(delta)
        self.delayed.update(delta)

    def render(self, surface):
        self.background.render(surface)
        self.keyboard.render(surface)
        self.sparks.render(surface)
