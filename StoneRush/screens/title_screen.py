"""
Titelbildschirm mit PLAY-, SKINS- und EXIT-Button (im Browser ohne EXIT).
SKINS führt ins Skin-Menü (screens/skin_screen.py).
"""
import math
import pygame
from screens.base_screen import BaseScreen
from screens.ui import Button, Delayed, Sparks, draw_text, draw_icon, COLOR_HIGHLIGHT
from screens import pixel_font
from entities.enemy import Enemy
from sprite_manager import SpriteManager
from world.sky import Sky
import skins
import config

TITLE = "STONERUSH"
TITLE_SCALE = 9  # ein Schrift-Pixel = 9 Bildschirm-Pixel
TITLE_COLOR = (255, 194, 14)  # Feuer-Gelb wie Lord Slimers Flammen
TITLE_GLOW = (255, 110, 0)


class TitleScreen(BaseScreen):
    """Titelbildschirm"""

    def __init__(self, game):
        super().__init__(game)
        self.time = 0.0
        self.focus = 0  # 0 = PLAY, 1 = SKINS, 2 = EXIT
        self.sparks = Sparks()
        self.delayed = Delayed()
        center_x = config.WINDOW_WIDTH // 2
        if config.IS_WEB:
            # Im Browser kann man das Spiel nicht beenden -> kein EXIT
            self.buttons = [
                Button("PLAY", (center_x - 135, 500), size=(234, 69), scale=5),
                Button("SKINS", (center_x + 135, 500), size=(234, 69), scale=5),
            ]
        else:
            self.buttons = [
                Button("PLAY", (center_x - 250, 500), size=(222, 69), scale=5),
                Button("SKINS", (center_x, 500), size=(222, 69), scale=5),
                Button("EXIT", (center_x + 250, 500), size=(222, 69), scale=5),
            ]

    def show(self):
        sprite_manager = SpriteManager()
        self.sky = Sky.shared()  # Hintergrund mit ziehenden Wolken

        # Deko: Stein-Spieler (mit seinem Skin) und Schleim (Nearest Neighbour -> Pixel bleiben scharf)
        skin = skins.find(skins.SKINS, skins.chosen_skin())
        self.player_sprite = pygame.transform.scale(sprite_manager.get_player_sprites(skin["image"])["idle"], (96, 96))
        self.slime_sprite = Enemy.make_sprite(5)  # schaut nach links, also zum Stein

        # Buchstaben des Titels einzeln (sie schweben in einer Welle)
        self.letters = []
        x = (config.WINDOW_WIDTH - pixel_font.text_width(TITLE, TITLE_SCALE)) // 2
        for char in TITLE:
            self.letters.append((char, x))
            x += pixel_font.text_width(char, TITLE_SCALE) + pixel_font.SPACING * TITLE_SCALE
        self.title_glow = pixel_font.glow(TITLE, TITLE_SCALE, TITLE_GLOW, spread=30)
        self.title_x = self.letters[0][1]

    # ------------------------------------------------------------------ Eingabe

    def handle_event(self, event):
        if self.delayed.busy:
            return  # ein Knopf wurde gerade gedrückt
        if event.type == pygame.MOUSEMOTION:
            for i, button in enumerate(self.buttons):
                if button.contains(event.pos):
                    self.focus = i
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for i, button in enumerate(self.buttons):
                if button.contains(event.pos):
                    self.focus = i
                    self._activate(i)
        elif event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_RIGHT, pygame.K_TAB):
                self.focus = (self.focus + 1) % len(self.buttons)
            elif event.key == pygame.K_LEFT:
                self.focus = (self.focus - 1) % len(self.buttons)
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                self._activate(self.focus)
            elif event.key == pygame.K_ESCAPE and not config.IS_WEB:
                self.game.quit()

    def _activate(self, index):
        button = self.buttons[index]
        button.press(self.sparks)
        if button.text == "PLAY":
            self.delayed.start(self.game.show_level_select)
        elif button.text == "SKINS":
            self.delayed.start(self.game.show_skins)
        else:
            self.delayed.start(self.game.quit)

    # ------------------------------------------------------------- Update/Render

    def update(self, delta):
        self.time += delta
        self.sky.update(delta)
        for i, button in enumerate(self.buttons):
            button.focused = (i == self.focus)
            button.update(delta)
        self.sparks.update(delta)
        self.delayed.update(delta)

    def render(self, surface):
        self.sky.render(surface)

        # Deko: Stein links, hüpfender Schleim rechts
        ground_y = 420
        surface.blit(self.player_sprite, (200, ground_y - self.player_sprite.get_height()))
        if self.slime_sprite is not None:
            hop = abs(math.sin(self.time * 3)) * 70
            surface.blit(self.slime_sprite, (520, ground_y - self.slime_sprite.get_height() - hop))

        self._render_title(surface)

        for button in self.buttons:
            button.render(surface)
        self.sparks.render(surface)

        if self.uses_touch():
            hint = "TAP PLAY TO START"
        elif config.IS_WEB:
            hint = "ARROW KEYS + ENTER OR MOUSE"
        else:
            hint = "ARROW KEYS + ENTER OR MOUSE   F11: FULLSCREEN"
        draw_text(surface, hint, (config.WINDOW_WIDTH // 2, 574), 2, (255, 255, 255))

    def _render_title(self, surface):
        """STONERUSH: Buchstaben schweben in einer Welle, dahinter pulsierendes Leuchten"""
        base_y = 112 + math.sin(self.time * 2) * 5
        pulse = 0.75 + 0.25 * math.sin(self.time * 3.1)
        spread = 30
        pixel_font.add_glow(surface, self.title_glow,
                            (self.title_x - spread - TITLE_SCALE, base_y - spread - TITLE_SCALE), pulse)
        for i, (char, x) in enumerate(self.letters):
            wave = math.sin(self.time * 4 - i * 0.6) * 6
            image = pixel_font.render(char, TITLE_SCALE, TITLE_COLOR)
            surface.blit(image, (x - TITLE_SCALE, int(base_y + wave) - TITLE_SCALE))
        # Funkeln: ein Stern wandert über den Titel
        sweep = (self.time * 0.45) % 1.6
        if sweep < 1.0:
            index = int(sweep * len(self.letters))
            char, x = self.letters[index]
            draw_icon(surface, "star", (x + 6, base_y - 4 + math.sin(self.time * 9) * 2), 3,
                      colors={"w": COLOR_HIGHLIGHT})
