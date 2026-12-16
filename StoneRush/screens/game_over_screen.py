"""
Schwarzer Game-Over-Bildschirm - er bleibt, bis man eine Taste drückt, klickt oder tippt;
danach geht es zurück zum Titelbildschirm.
Die Buchstaben von GAME OVER fallen einzeln herunter und hüpfen kurz, dahinter glüht es rot.
"""
import math
import pygame
from screens.base_screen import BaseScreen
from screens.ui import draw_text, Sparks
from screens import pixel_font
import config

TEXT = "GAME OVER"
SCALE = 10
COLOR = (255, 0, 13)  # Feuer-Rot
GLOW = (255, 0, 13)
LETTER_DELAY = 0.07  # so viel später fällt jeder weitere Buchstabe
FALL_TIME = 0.45


class GameOverScreen(BaseScreen):
    """Game Over"""

    INPUT_DELAY = 1.0  # erst danach reagiert der Bildschirm auf Tasten (nicht versehentlich wegdrücken)

    def __init__(self, game, level_number, title=None):
        super().__init__(game)
        self.level_number = level_number
        self.title = title  # Name eines Custom Levels (statt "LEVEL 3")
        self.timer = 0.0
        self.sparks = Sparks()
        self._landed = set()

    def show(self):
        self.letters = []
        x = (config.WINDOW_WIDTH - pixel_font.text_width(TEXT, SCALE)) // 2
        for char in TEXT:
            self.letters.append((char, x))
            x += pixel_font.text_width(char, SCALE) + pixel_font.SPACING * SCALE
        self.glow = pixel_font.glow(TEXT, SCALE, GLOW, spread=36)

    def handle_event(self, event):
        if self.timer < self.INPUT_DELAY:
            return
        if event.type == pygame.KEYDOWN or (event.type == pygame.MOUSEBUTTONDOWN and event.button == 1):
            self.game.show_title()

    def update(self, delta):
        self.timer += delta
        self.sparks.update(delta)  # (geht nicht von selbst weiter: wartet auf eine Taste)

    def _letter_y(self, index, base_y):
        """Höhe eines Buchstaben: fällt von oben herein und hüpft beim Aufprall"""
        t = self.timer - index * LETTER_DELAY
        if t <= 0:
            return None
        if t < FALL_TIME:
            x = t / FALL_TIME
            return base_y - (1 - x * x) * 420
        if index not in self._landed and TEXT[index] != " ":
            self._landed.add(index)
            char, x = self.letters[index]
            width = pixel_font.text_width(char, SCALE)
            self.sparks.burst((x, base_y + 7 * SCALE - 6, width, 6), [(255, 0, 13), (255, 126, 0)],
                              count=10, speed=(60, 180), gravity=500, up=120)
        t -= FALL_TIME
        return base_y - abs(math.sin(t * 9)) * 26 * math.exp(-t * 6)

    def render(self, surface):
        surface.fill(config.COLOR_BLACK)
        center_x = config.WINDOW_WIDTH // 2
        center_y = config.WINDOW_HEIGHT // 2
        base_y = center_y - 40 - 7 * SCALE // 2

        landed = min(1.0, max(0.0, (self.timer - FALL_TIME) * 2))
        if landed > 0:
            pulse = 0.65 + 0.35 * math.sin(self.timer * 3)
            left = self.letters[0][1]
            pixel_font.add_glow(surface, self.glow, (left - 36 - SCALE, base_y - 36 - SCALE), landed * pulse)
        for i, (char, x) in enumerate(self.letters):
            y = self._letter_y(i, base_y)
            if y is not None:
                surface.blit(pixel_font.render(char, SCALE, COLOR), (x - SCALE, int(y) - SCALE))
        self.sparks.render(surface)

        if self.title is not None:
            draw_text(surface, self.title, (center_x, center_y + 50), 3, (180, 180, 180))
        else:
            draw_text(surface, f"LEVEL {self.level_number}", (center_x, center_y + 50), 3, (180, 180, 180))
            draw_text(surface, "YOUR PROGRESS IS SAVED", (center_x, center_y + 86), 2, (115, 115, 115))

        # Blinkender Hinweis, sobald Tasten angenommen werden
        if self.timer >= self.INPUT_DELAY and int(self.timer * 2) % 2 == 0:
            draw_text(surface, "TAP TO CONTINUE" if self.uses_touch() else "PRESS ANY KEY",
                      (center_x, config.WINDOW_HEIGHT - 80), 3, (255, 255, 255), (255, 0, 13), 0.5)
