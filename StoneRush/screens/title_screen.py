"""
Titelbildschirm mit PLAY- und EXIT-Button (im Browser nur PLAY)
"""
import math
import pygame
from screens.base_screen import BaseScreen
from screens.ui import Button, draw_text
from entities.enemy import Enemy
from sprite_manager import SpriteManager
import config


class TitleScreen(BaseScreen):
    """Titelbildschirm"""

    def __init__(self, game):
        super().__init__(game)
        self.time = 0.0
        self.focus = 0  # 0 = PLAY, 1 = EXIT
        center_x = config.WINDOW_WIDTH // 2
        if config.IS_WEB:
            # Im Browser kann man das Spiel nicht beenden -> kein EXIT
            self.buttons = [Button("PLAY", (center_x, 510))]
        else:
            self.buttons = [
                Button("PLAY", (center_x - 130, 510)),
                Button("EXIT", (center_x + 130, 510)),
            ]

    def show(self):
        sprite_manager = SpriteManager()
        self.background = pygame.transform.scale(
            sprite_manager.get_sprite("background"), (config.WINDOW_WIDTH, config.WINDOW_HEIGHT))
        self.title_font = pygame.font.Font(None, 120)
        self.button_font = pygame.font.Font(None, 48)
        self.hint_font = pygame.font.Font(None, 26)

        # Deko: Stein-Spieler und Schleim (Nearest Neighbour -> Pixel bleiben scharf)
        self.player_sprite = pygame.transform.scale(sprite_manager.get_sprite("player_idle"), (96, 96))
        self.slime_sprite = Enemy.make_sprite(5)  # schaut nach links, also zum Stein

    # ------------------------------------------------------------------ Eingabe

    def handle_event(self, event):
        if event.type == pygame.MOUSEMOTION:
            for i, button in enumerate(self.buttons):
                if button.contains(event.pos):
                    self.focus = i
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for i, button in enumerate(self.buttons):
                if button.contains(event.pos):
                    self._activate(i)
        elif event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_TAB):
                self.focus = (self.focus + 1) % len(self.buttons)
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                self._activate(self.focus)
            elif event.key == pygame.K_ESCAPE and not config.IS_WEB:
                self.game.quit()

    def _activate(self, index):
        if index == 0:
            self.game.show_level_select()
        else:
            self.game.quit()

    # ------------------------------------------------------------- Update/Render

    def update(self, delta):
        self.time += delta
        for i, button in enumerate(self.buttons):
            button.focused = (i == self.focus)

    def render(self, surface):
        surface.blit(self.background, (0, 0))

        # Titel (leicht schwebend)
        title_y = 130 + math.sin(self.time * 2) * 6
        draw_text(surface, self.title_font, "STONERUSH", (225, 225, 225), (config.WINDOW_WIDTH // 2, title_y),
                  outline=5)

        # Deko: Stein links, hüpfender Schleim rechts
        ground_y = 420
        surface.blit(self.player_sprite, (200, ground_y - self.player_sprite.get_height()))
        if self.slime_sprite is not None:
            hop = abs(math.sin(self.time * 3)) * 70
            surface.blit(self.slime_sprite, (520, ground_y - self.slime_sprite.get_height() - hop))

        for button in self.buttons:
            button.render(surface, self.button_font)

        hint = "Tap PLAY to start" if self.uses_touch() else "Arrow keys + Enter or mouse"
        draw_text(surface, self.hint_font, hint, config.COLOR_WHITE,
                  (config.WINDOW_WIDTH // 2, 578), outline=2)
