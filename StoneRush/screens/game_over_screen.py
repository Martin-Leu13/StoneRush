"""
Schwarzer Game-Over-Bildschirm - er bleibt, bis man eine Taste drückt, klickt oder tippt;
danach geht es zurück zum Titelbildschirm.
Die Buchstaben von GAME OVER fallen einzeln herunter und hüpfen kurz, dahinter glüht es rot.
GAME OVER steht in der gewählten Sprache da (settings.py) - ist es länger, wird es etwas kleiner.
"""
import math
import pygame
from screens.base_screen import BaseScreen
from screens.ui import draw_text, Sparks, fit_scale
from screens import pixel_font
import config
import lang
import sound_effects

TEXT = "GAME OVER"
SCALE = 10
COLOR = (255, 0, 13)  # Feuer-Rot
GLOW = (255, 0, 13)
LETTER_DELAY = 0.07  # so viel später fällt jeder weitere Buchstabe
FALL_TIME = 0.45


class GameOverScreen(BaseScreen):
    """Game Over"""

    INPUT_DELAY = 1.0  # erst danach reagiert der Bildschirm auf Tasten (nicht versehentlich wegdrücken)

    def __init__(self, game, level_number, title=None, reason=None):
        super().__init__(game)
        self.level_number = level_number
        self.title = title  # Name eines Custom Levels (statt "LEVEL 3")
        self.reason = reason  # warum (z.B. "THE ESCAPE POD LEFT WITHOUT YOU") - steht über GAME OVER
        self.timer = 0.0
        self.sparks = Sparks()
        self._landed = set()

    def show(self):
        sound_effects.play("game_over", volume=0.7)
        self.text = lang.Raw(lang.tr(TEXT))  # (übersetzt - die Buchstaben einzeln nicht nochmal übersetzen)
        self.scale = fit_scale(self.text, config.WINDOW_WIDTH - 60, SCALE)
        self.letters = []
        x = (config.WINDOW_WIDTH - pixel_font.text_width(self.text, self.scale)) // 2
        for char in self.text:
            char = lang.Raw(char)
            self.letters.append((char, x))
            x += pixel_font.text_width(char, self.scale) + pixel_font.SPACING * self.scale
        self.glow = pixel_font.glow(self.text, self.scale, GLOW, spread=36)
        self.glow_top = pixel_font.top_rows(self.text) * self.scale  # (Akzente: das Leuchten beginnt höher)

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
        if index not in self._landed and self.text[index] != " ":
            self._landed.add(index)
            char, x = self.letters[index]
            width = pixel_font.text_width(char, self.scale)
            self.sparks.burst((x, base_y + 7 * self.scale - 6, width, 6), [(255, 0, 13), (255, 126, 0)],
                              count=10, speed=(60, 180), gravity=500, up=120)
        t -= FALL_TIME
        return base_y - abs(math.sin(t * 9)) * 26 * math.exp(-t * 6)

    def render(self, surface):
        surface.fill(config.COLOR_BLACK)
        center_x = config.WINDOW_WIDTH // 2
        center_y = config.WINDOW_HEIGHT // 2
        scale = self.scale
        base_y = center_y - 40 - 7 * scale // 2

        landed = min(1.0, max(0.0, (self.timer - FALL_TIME) * 2))
        if landed > 0:
            pulse = 0.65 + 0.35 * math.sin(self.timer * 3)
            left = self.letters[0][1]
            pixel_font.add_glow(surface, self.glow, (left - 36 - scale, base_y - 36 - scale - self.glow_top),
                                landed * pulse)
        for i, (char, x) in enumerate(self.letters):
            y = self._letter_y(i, base_y)
            if y is not None:
                above = pixel_font.top_rows(char) * scale  # Akzent über dem Buchstaben
                surface.blit(pixel_font.render(char, scale, COLOR), (x - scale, int(y) - scale - above))
        self.sparks.render(surface)

        if self.reason is not None and self.timer > 0.6:
            draw_text(surface, self.reason, (center_x, center_y - 112), 2, (255, 150, 140), (255, 0, 13),
                      min(1.0, (self.timer - 0.6) * 2))
        if self.title is not None:
            draw_text(surface, self.title, (center_x, center_y + 50), 3, (180, 180, 180))
        else:
            draw_text(surface, f"LEVEL {self.level_number}", (center_x, center_y + 50), 3, (180, 180, 180))
            draw_text(surface, "YOUR PROGRESS IS SAVED", (center_x, center_y + 86), 2, (115, 115, 115))

        # Blinkender Hinweis, sobald Tasten angenommen werden
        if self.timer >= self.INPUT_DELAY and int(self.timer * 2) % 2 == 0:
            draw_text(surface, "TAP TO CONTINUE" if self.uses_touch() else "PRESS ANY KEY",
                      (center_x, config.WINDOW_HEIGHT - 80), 3, (255, 255, 255), (255, 0, 13), 0.5)
