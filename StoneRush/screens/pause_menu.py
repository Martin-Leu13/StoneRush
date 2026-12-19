"""
Pause-Menü im Spiel: P, ESC oder der Pause-Knopf oben rechts öffnen es.
Das Spiel steht still, solange es offen ist.

RESUME        weiterspielen (auch P / ESC)
RESTART       Level von vorne (mit allen Leben)
FULLSCREEN    Vollbild an/aus (nur, wenn es geht - am PC auch Taste F)
LEVEL SELECT  zurück zur Levelauswahl (beim Testen im Editor: zurück in den Editor)
"""
import math
import pygame
from screens.ui import Button, Delayed, Sparks, draw_text, panel, add_halo, GLOW_GOLD, U
import config
import settings

OPEN_TIME = 0.28  # so lange gleitet das Menü herein


class PauseMenu:

    BUTTON_SIZE = (300, 57)
    SPACING = 72

    def __init__(self, screen):
        self.screen = screen  # der GameScreen
        self.is_open = False
        self.time = 0.0  # Sekunden seit dem Öffnen
        self.focus = 0
        self.sparks = Sparks()
        self.delayed = Delayed()
        self.buttons = []
        self.actions = []
        self.overlay = pygame.Surface((config.WINDOW_WIDTH, config.WINDOW_HEIGHT), pygame.SRCALPHA)

    # ------------------------------------------------------------------ Öffnen

    def open(self):
        if self.is_open:
            return
        self.is_open = True
        self.time = 0.0
        self.focus = 0
        self.delayed = Delayed()
        self._build()

    def close(self):
        self.is_open = False

    def _game(self):
        return self.screen.game

    def _can_fullscreen(self):
        game = self._game()
        can = getattr(game, "can_fullscreen", None)
        return can is not None and can()

    def _fullscreen_label(self):
        game = self._game()
        return "WINDOW" if getattr(game, "is_fullscreen", lambda: False)() else "FULLSCREEN"

    def _build(self):
        game = self._game()
        items = [("RESUME", self._resume), ("RESTART", self._restart)]
        if self._can_fullscreen():
            items.append((self._fullscreen_label(), self._toggle_fullscreen))
        items.append((getattr(game, "PAUSE_EXIT_LABEL", "LEVEL SELECT"), self._leave))
        top = config.WINDOW_HEIGHT // 2 - (len(items) - 1) * self.SPACING // 2 + 40
        self.buttons = [Button(label, (config.WINDOW_WIDTH // 2, top + i * self.SPACING), self.BUTTON_SIZE, scale=4)
                        for i, (label, _) in enumerate(items)]
        self.actions = [action for _, action in items]
        self.panel_rect = pygame.Rect(0, 0, 378, len(items) * self.SPACING + 126)
        self.panel_rect.center = (config.WINDOW_WIDTH // 2, top + (len(items) - 1) * self.SPACING // 2 - 30)

    # ------------------------------------------------------------------ Aktionen

    def _resume(self):
        self.close()

    def _restart(self):
        self.close()
        self.screen.restart_level()

    def _toggle_fullscreen(self):
        toggle = getattr(self._game(), "toggle_fullscreen", None)
        if toggle is not None:
            toggle()

    def _leave(self):
        self.close()
        self.screen.leave_level()

    def _activate(self, index):
        self.focus = index
        self.buttons[index].press(self.sparks)
        if self.actions[index] == self._toggle_fullscreen:
            # sofort (der Browser erlaubt Vollbild nur direkt nach einem Klick), Menü bleibt offen
            self._toggle_fullscreen()
        else:
            self.delayed.start(self.actions[index])

    # ------------------------------------------------------------------ Eingabe

    def handle_event(self, event):
        if self.delayed.busy:
            return
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE or settings.current().is_key(event.key, "pause"):
                self._activate(0)  # RESUME
            elif event.key in (pygame.K_UP, pygame.K_w):
                self.focus = (self.focus - 1) % len(self.buttons)
            elif event.key in (pygame.K_DOWN, pygame.K_s, pygame.K_TAB):
                self.focus = (self.focus + 1) % len(self.buttons)
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                self._activate(self.focus)
        elif event.type == pygame.MOUSEMOTION:
            for i, button in enumerate(self.buttons):
                if button.contains(event.pos):
                    self.focus = i
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for i, button in enumerate(self.buttons):
                if button.contains(event.pos):
                    self._activate(i)
                    return

    # ------------------------------------------------------------------ Update/Render

    def update(self, delta):
        self.time += delta
        for i, button in enumerate(self.buttons):
            button.focused = (i == self.focus)
            button.update(delta)
            if self.actions[i] == self._toggle_fullscreen:
                button.text = self._fullscreen_label()  # (der Browser schaltet erst etwas später um)
        self.sparks.update(delta)
        self.delayed.update(delta)

    def render(self, surface):
        t = min(1.0, self.time / OPEN_TIME)
        ease = 1 - (1 - t) ** 3
        self.overlay.fill((8, 4, 20, int(160 * ease)))
        surface.blit(self.overlay, (0, 0))

        # Menü gleitet von oben herein und federt nach
        drop = int((1 - ease) * -360 + math.sin(t * math.pi) * 10 * (1 - t))
        box = self.panel_rect.move(0, drop)
        add_halo(surface, box, GLOW_GOLD, 0.3 + 0.1 * math.sin(self.time * 3), spread=22)
        surface.blit(panel(box.width, box.height, ((70, 70, 70), (62, 62, 62), (255, 126, 0), None),
                           depth=2), box.topleft)  # dunkler Stein mit orangem Rand
        draw_text(surface, "PAUSE", (box.centerx, box.y + 52), 7, (255, 255, 255), GLOW_GOLD,
                  0.6 + 0.2 * math.sin(self.time * 4))
        for button in self.buttons:
            original = button.rect
            button.rect = original.move(0, drop)
            button.render(surface)
            button.rect = original
        self.sparks.render(surface)
        if not self.screen.uses_touch():
            pause_keys = settings.current().keys_for("pause")  # (SETTINGS: vielleicht nicht mehr P)
            hint = f"{settings.key_name(pause_keys[0])} / ESC: RESUME" if pause_keys else "ESC: RESUME"
            draw_text(surface, hint, (box.centerx, box.bottom + 2 * U + 18 + drop), 2,
                      (180, 180, 180))
