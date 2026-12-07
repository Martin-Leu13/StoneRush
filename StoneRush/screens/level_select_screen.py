"""
Levelauswahl: Level 1-10, gesperrte Level mit Schloss
"""
import pygame
from screens.base_screen import BaseScreen
from screens.ui import Button, draw_text, draw_padlock, draw_checkmark
from screens.ui import COLOR_BUTTON, COLOR_BUTTON_FOCUS, COLOR_DISABLED, COLOR_COMPLETED
from sprite_manager import SpriteManager
import config


class LevelSelectScreen(BaseScreen):
    """Levelauswahl"""

    COLUMNS = 5
    TILE_SIZE = 100
    TILE_GAP = 24
    GRID_TOP = 160
    BACK = 0  # Auswahl-Wert für den BACK-Button

    def __init__(self, game, selected=None):
        super().__init__(game)
        progress = game.progress
        if selected is None or not 1 <= selected <= config.LEVEL_COUNT:
            selected = progress.unlocked_level
        self.selected = selected
        self.last_tile = selected  # wohin "hoch" vom BACK-Button aus springt

        grid_width = self.COLUMNS * self.TILE_SIZE + (self.COLUMNS - 1) * self.TILE_GAP
        left = (config.WINDOW_WIDTH - grid_width) // 2
        self.tiles = {}
        for n in range(1, config.LEVEL_COUNT + 1):
            col = (n - 1) % self.COLUMNS
            row = (n - 1) // self.COLUMNS
            x = left + col * (self.TILE_SIZE + self.TILE_GAP)
            y = self.GRID_TOP + row * (self.TILE_SIZE + self.TILE_GAP)
            self.tiles[n] = pygame.Rect(x, y, self.TILE_SIZE, self.TILE_SIZE)
        self.back_button = Button("BACK", (config.WINDOW_WIDTH // 2, 530), size=(200, 60))

    def show(self):
        self.background = pygame.transform.scale(
            SpriteManager().get_sprite("background"), (config.WINDOW_WIDTH, config.WINDOW_HEIGHT))
        self.overlay = pygame.Surface((config.WINDOW_WIDTH, config.WINDOW_HEIGHT), pygame.SRCALPHA)
        self.overlay.fill((0, 0, 0, 130))
        self.heading_font = pygame.font.Font(None, 72)
        self.number_font = pygame.font.Font(None, 64)
        self.small_font = pygame.font.Font(None, 30)
        self.button_font = pygame.font.Font(None, 44)

    # ------------------------------------------------------------------ Eingabe

    def handle_event(self, event):
        if event.type == pygame.MOUSEMOTION:
            hovered = self._item_at(event.pos)
            if hovered is not None:
                self._select(hovered)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            clicked = self._item_at(event.pos)
            if clicked is not None:
                self._activate(clicked)
        elif event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
                self.game.show_title()
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                self._activate(self.selected)
            else:
                self._move(event.key)

    def _item_at(self, pos):
        if self.back_button.contains(pos):
            return self.BACK
        for n, rect in self.tiles.items():
            if rect.collidepoint(pos):
                return n
        return None

    def _select(self, item):
        self.selected = item
        if item != self.BACK:
            self.last_tile = item

    def _move(self, key):
        if self.selected == self.BACK:
            if key == pygame.K_UP:
                self._select(self.last_tile)
            return
        index = self.selected - 1
        col, row = index % self.COLUMNS, index // self.COLUMNS
        last_row = (config.LEVEL_COUNT - 1) // self.COLUMNS
        if key == pygame.K_LEFT and col > 0:
            self._select(self.selected - 1)
        elif key == pygame.K_RIGHT and col < self.COLUMNS - 1 and self.selected < config.LEVEL_COUNT:
            self._select(self.selected + 1)
        elif key == pygame.K_UP and row > 0:
            self._select(self.selected - self.COLUMNS)
        elif key == pygame.K_DOWN:
            if row < last_row and self.selected + self.COLUMNS <= config.LEVEL_COUNT:
                self._select(self.selected + self.COLUMNS)
            else:
                self.selected = self.BACK

    def _activate(self, item):
        if item == self.BACK:
            self.game.show_title()
        elif self.game.progress.is_unlocked(item):
            self.game.start_level(item)
        # gesperrte Level: nichts passiert

    # ------------------------------------------------------------- Update/Render

    def update(self, delta):
        self.back_button.focused = (self.selected == self.BACK)

    def render(self, surface):
        progress = self.game.progress
        surface.blit(self.background, (0, 0))
        surface.blit(self.overlay, (0, 0))

        draw_text(surface, self.heading_font, "SELECT LEVEL", config.COLOR_WHITE,
                  (config.WINDOW_WIDTH // 2, 85), outline=4)

        for n, rect in self.tiles.items():
            self._render_tile(surface, n, rect, progress)

        # Infozeile zur Auswahl
        if self.selected == self.BACK:
            info = "Back to the title screen"
        elif not progress.is_unlocked(self.selected):
            info = f"Locked - complete level {self.selected - 1} first"
        elif progress.is_completed(self.selected):
            info = f"Level {self.selected} - completed!"
        else:
            info = f"Level {self.selected} - {'tap' if self.uses_touch() else 'press Enter'} to play"
        draw_text(surface, self.small_font, info, config.COLOR_WHITE, (config.WINDOW_WIDTH // 2, 425), outline=2)
        draw_text(surface, self.small_font, f"Completed: {len(progress.completed)} / {config.LEVEL_COUNT}",
                  (200, 200, 200), (config.WINDOW_WIDTH // 2, 458), outline=2)

        self.back_button.render(surface, self.button_font)

    def _render_tile(self, surface, n, rect, progress):
        unlocked = progress.is_unlocked(n)
        completed = progress.is_completed(n)
        selected = (n == self.selected)

        if not unlocked:
            fill = COLOR_DISABLED
        elif completed:
            fill = COLOR_COMPLETED
        else:
            fill = COLOR_BUTTON

        tile = rect.move(0, -4) if selected else rect
        pygame.draw.rect(surface, config.COLOR_BLACK, rect.move(5, 5))  # Schatten
        pygame.draw.rect(surface, fill, tile)
        border_color = COLOR_BUTTON_FOCUS if selected else config.COLOR_BLACK
        pygame.draw.rect(surface, border_color, tile, 5 if selected else 3)

        if unlocked:
            draw_text(surface, self.number_font, str(n), config.COLOR_WHITE, tile.center, outline=3)
        else:
            draw_padlock(surface, (tile.centerx, tile.centery + 4))
            draw_text(surface, self.small_font, str(n), (170, 170, 170), (tile.left + 16, tile.top + 16), outline=0)

        if completed:
            draw_checkmark(surface, (tile.right - 14, tile.top + 14))
