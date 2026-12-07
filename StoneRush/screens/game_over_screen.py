"""
Schwarzer Game-Over-Bildschirm - danach geht es zurück zum Titelbildschirm
"""
import pygame
from screens.base_screen import BaseScreen
from screens.ui import draw_text
import config


class GameOverScreen(BaseScreen):
    """Game Over"""

    INPUT_DELAY = 1.0  # erst danach reagiert der Bildschirm auf Tasten (nicht versehentlich wegdrücken)
    AUTO_RETURN = 4.0  # nach dieser Zeit automatisch zum Titelbildschirm

    def __init__(self, game, level_number):
        super().__init__(game)
        self.level_number = level_number
        self.timer = 0.0

    def show(self):
        self.big_font = pygame.font.Font(None, 120)
        self.font = pygame.font.Font(None, 40)
        self.small_font = pygame.font.Font(None, 30)

    def handle_event(self, event):
        if self.timer < self.INPUT_DELAY:
            return
        if event.type == pygame.KEYDOWN or (event.type == pygame.MOUSEBUTTONDOWN and event.button == 1):
            self.game.show_title()

    def update(self, delta):
        self.timer += delta
        if self.timer >= self.AUTO_RETURN:
            self.game.show_title()

    def render(self, surface):
        surface.fill(config.COLOR_BLACK)
        center_x = config.WINDOW_WIDTH // 2
        center_y = config.WINDOW_HEIGHT // 2

        # "GAME OVER" blendet in einer halben Sekunde ein
        text = self.big_font.render("GAME OVER", True, (220, 30, 30))
        text.set_alpha(min(255, int(self.timer * 510)))
        surface.blit(text, text.get_rect(center=(center_x, center_y - 40)))

        draw_text(surface, self.font, f"Level {self.level_number}", (170, 170, 170), (center_x, center_y + 40),
                  outline=0)
        draw_text(surface, self.small_font, "Your progress is saved", (120, 120, 120), (center_x, center_y + 80),
                  outline=0)

        # Blinkender Hinweis, sobald Tasten angenommen werden
        if self.timer >= self.INPUT_DELAY and int(self.timer * 2) % 2 == 0:
            draw_text(surface, self.small_font, "Tap to continue" if self.uses_touch() else "Press any key",
                      config.COLOR_WHITE,
                      (center_x, config.WINDOW_HEIGHT - 80), outline=0)
