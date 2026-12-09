"""
Levelauswahl: eine Seite pro Welt (Welt 1: Level 1-10, Welt 2: Level 11-20), gesperrte Level
mit Schloss. Die Pfeile links und rechts neben den Kacheln (oder die Pfeiltasten am Rand der
Kacheln) blättern zur anderen Welt - im Hintergrund ist dann deren Landschaft.
"""
import pygame
from screens.base_screen import BaseScreen
from screens.ui import Button, draw_text, draw_padlock, draw_checkmark
from screens.ui import COLOR_BUTTON, COLOR_BUTTON_FOCUS, COLOR_DISABLED, COLOR_COMPLETED
from world.sky import Sky
from world.biome import BIOMES, world_of, first_level
import config


class LevelSelectScreen(BaseScreen):
    """Levelauswahl"""

    COLUMNS = 5
    TILE_SIZE = 100
    TILE_GAP = 24
    GRID_TOP = 160
    ARROW_SIZE = (44, 64)
    # Auswahl-Werte, die kein Level sind
    BACK = 0  # BACK-Button
    PREV_WORLD = -1  # Pfeil links: vorige Welt
    NEXT_WORLD = -2  # Pfeil rechts: nächste Welt

    def __init__(self, game, selected=None):
        super().__init__(game)
        progress = game.progress
        if selected is None or not 1 <= selected <= config.LEVEL_COUNT:
            selected = progress.unlocked_level
        self.selected = selected
        self.last_tile = selected  # wohin "hoch" vom BACK-Button aus springt
        self.world = world_of(selected)  # angezeigte Welt (Seite)
        self.sky = None

        # Die Kacheln jeder Welt liegen an denselben Stellen (es wird immer nur eine Welt gezeigt)
        grid_width = self.COLUMNS * self.TILE_SIZE + (self.COLUMNS - 1) * self.TILE_GAP
        rows = (config.LEVELS_PER_WORLD + self.COLUMNS - 1) // self.COLUMNS
        grid_height = rows * self.TILE_SIZE + (rows - 1) * self.TILE_GAP
        left = (config.WINDOW_WIDTH - grid_width) // 2
        self.tiles = {}
        for n in range(1, config.LEVEL_COUNT + 1):
            index = (n - 1) % config.LEVELS_PER_WORLD
            col = index % self.COLUMNS
            row = index // self.COLUMNS
            x = left + col * (self.TILE_SIZE + self.TILE_GAP)
            y = self.GRID_TOP + row * (self.TILE_SIZE + self.TILE_GAP)
            self.tiles[n] = pygame.Rect(x, y, self.TILE_SIZE, self.TILE_SIZE)
        arrow_w, arrow_h = self.ARROW_SIZE
        arrow_y = self.GRID_TOP + grid_height // 2 - arrow_h // 2
        self.arrows = {
            self.PREV_WORLD: pygame.Rect(left - 30 - arrow_w, arrow_y, arrow_w, arrow_h),
            self.NEXT_WORLD: pygame.Rect(left + grid_width + 30, arrow_y, arrow_w, arrow_h),
        }
        self.dots_y = self.GRID_TOP + grid_height + 18  # Punkte: welche Seite gerade zu sehen ist
        self.back_button = Button("BACK", (config.WINDOW_WIDTH // 2, 530), size=(200, 60))

    def show(self):
        self.sky = Sky.shared(biome=self.world - 1)  # Hintergrund der Welt (Wolken bzw. Blätter)
        self.overlay = pygame.Surface((config.WINDOW_WIDTH, config.WINDOW_HEIGHT), pygame.SRCALPHA)
        self.overlay.fill((0, 0, 0, 130))
        self.heading_font = pygame.font.Font(None, 72)
        self.world_font = pygame.font.Font(None, 40)
        self.number_font = pygame.font.Font(None, 64)
        self.small_font = pygame.font.Font(None, 30)
        self.button_font = pygame.font.Font(None, 44)

    # ------------------------------------------------------------------ Welten

    def _world_levels(self, world=None):
        """Die Level einer Welt (Standard: die angezeigte)"""
        first = first_level(world or self.world)
        return range(first, min(config.LEVEL_COUNT, first + config.LEVELS_PER_WORLD - 1) + 1)

    def _has_world(self, item):
        """Gibt es die Welt, zu der der Pfeil blättert?"""
        if item == self.PREV_WORLD:
            return self.world > 1
        return self.world < config.WORLD_COUNT

    def _go_to_world(self, world, level=None):
        """Andere Welt zeigen. level: dieses Level auswählen (sonst dasselbe Feld wie bisher)"""
        if not 1 <= world <= config.WORLD_COUNT or world == self.world:
            return
        if level is None:
            offset = (self.last_tile - 1) % config.LEVELS_PER_WORLD
            level = first_level(world) + offset
        level = max(first_level(world), min(self._world_levels(world)[-1], level))
        self.world = world
        self.last_tile = level
        if self.selected > 0:
            self.selected = level  # Auswahl mit den Tasten: bleibt auf einer Kachel
        if self.sky is not None:
            self.sky = Sky.shared(biome=world - 1)

    # ------------------------------------------------------------------ Eingabe

    def handle_event(self, event):
        if event.type == pygame.MOUSEMOTION:
            hovered = self._item_at(event.pos)
            if hovered is not None:
                self._select(hovered)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            clicked = self._item_at(event.pos)
            if clicked is not None:
                self._select(clicked)
                self._activate(clicked)
        elif event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
                self.game.show_title()
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                self._activate(self.selected)
            elif event.key == pygame.K_PAGEUP:
                self._go_to_world(self.world - 1)
            elif event.key == pygame.K_PAGEDOWN:
                self._go_to_world(self.world + 1)
            else:
                self._move(event.key)

    def _item_at(self, pos):
        if self.back_button.contains(pos):
            return self.BACK
        for item, rect in self.arrows.items():
            if self._has_world(item) and rect.collidepoint(pos):
                return item
        for n in self._world_levels():
            if self.tiles[n].collidepoint(pos):
                return n
        return None

    def _select(self, item):
        self.selected = item
        if item > 0:
            self.last_tile = item

    def _move(self, key):
        if self.selected == self.BACK:
            if key == pygame.K_UP:
                self._select(self.last_tile)
            return
        if self.selected < 0:  # ein Pfeil (mit der Maus ausgewählt): jede Pfeiltaste zurück zu den Kacheln
            self._select(self.last_tile)
            return
        first = first_level(self.world)
        count = len(self._world_levels())
        index = self.selected - first
        col, row = index % self.COLUMNS, index // self.COLUMNS
        last_row = (count - 1) // self.COLUMNS
        if key == pygame.K_LEFT:
            if col > 0:
                self._select(self.selected - 1)
            elif self.world > 1:  # am linken Rand: vorige Welt, gleiche Reihe ganz rechts
                self._go_to_world(self.world - 1, first_level(self.world - 1) + row * self.COLUMNS + self.COLUMNS - 1)
        elif key == pygame.K_RIGHT:
            if col < self.COLUMNS - 1 and index + 1 < count:
                self._select(self.selected + 1)
            elif self.world < config.WORLD_COUNT:  # am rechten Rand: nächste Welt, gleiche Reihe ganz links
                self._go_to_world(self.world + 1, first_level(self.world + 1) + row * self.COLUMNS)
        elif key == pygame.K_UP and row > 0:
            self._select(self.selected - self.COLUMNS)
        elif key == pygame.K_DOWN:
            if row < last_row and index + self.COLUMNS < count:
                self._select(self.selected + self.COLUMNS)
            else:
                self.selected = self.BACK

    def _activate(self, item):
        if item == self.BACK:
            self.game.show_title()
        elif item == self.PREV_WORLD:
            self._go_to_world(self.world - 1)
        elif item == self.NEXT_WORLD:
            self._go_to_world(self.world + 1)
        elif self.game.progress.is_unlocked(item):
            self.game.start_level(item)
        # gesperrte Level: nichts passiert

    # ------------------------------------------------------------- Update/Render

    def update(self, delta):
        self.sky.update(delta)
        self.back_button.focused = (self.selected == self.BACK)

    def render(self, surface):
        progress = self.game.progress
        self.sky.render(surface)
        surface.blit(self.overlay, (0, 0))

        draw_text(surface, self.heading_font, "SELECT LEVEL", config.COLOR_WHITE,
                  (config.WINDOW_WIDTH // 2, 80), outline=4)
        draw_text(surface, self.world_font, f"WORLD {self.world}: {BIOMES[self.world - 1]['name']}",
                  (255, 220, 120), (config.WINDOW_WIDTH // 2, 132), outline=3)

        for n in self._world_levels():
            self._render_tile(surface, n, self.tiles[n], progress)
        for item, rect in self.arrows.items():
            if self._has_world(item):
                self._render_arrow(surface, rect, item == self.PREV_WORLD, item == self.selected)
        self._render_dots(surface)

        # Infozeile zur Auswahl
        if self.selected == self.BACK:
            info = "Back to the title screen"
        elif self.selected in (self.PREV_WORLD, self.NEXT_WORLD):
            world = self.world - 1 if self.selected == self.PREV_WORLD else self.world + 1
            info = f"World {world}: {BIOMES[world - 1]['name'].title()}"
            if not progress.is_unlocked(first_level(world)):
                info += " (locked)"
        elif not progress.is_unlocked(self.selected):
            if self.selected == first_level(self.world) and self.world > 1:
                info = f"Locked - complete world {self.world - 1} first"
            else:
                info = f"Locked - complete level {self.selected - 1} first"
        elif progress.is_completed(self.selected):
            info = f"Level {self.selected} - completed!"
        else:
            info = f"Level {self.selected} - {'tap' if self.uses_touch() else 'press Enter'} to play"
        draw_text(surface, self.small_font, info, config.COLOR_WHITE, (config.WINDOW_WIDTH // 2, 435), outline=2)
        draw_text(surface, self.small_font, f"Completed: {len(progress.completed)} / {config.LEVEL_COUNT}",
                  (200, 200, 200), (config.WINDOW_WIDTH // 2, 466), outline=2)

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

    @staticmethod
    def _render_arrow(surface, rect, left, selected):
        """Dreieck zum Blättern (nach links oder rechts), mit Schatten und Umriss"""
        if left:
            points = [(rect.right, rect.top), (rect.left, rect.centery), (rect.right, rect.bottom)]
        else:
            points = [(rect.left, rect.top), (rect.right, rect.centery), (rect.left, rect.bottom)]
        shift = -4 if selected else 0
        shadow = [(x + 5, y + 5) for x, y in points]
        points = [(x, y + shift) for x, y in points]
        pygame.draw.polygon(surface, config.COLOR_BLACK, shadow)
        pygame.draw.polygon(surface, COLOR_BUTTON_FOCUS if selected else COLOR_BUTTON, points)
        pygame.draw.polygon(surface, COLOR_BUTTON_FOCUS if selected else config.COLOR_BLACK, points,
                            5 if selected else 3)

    def _render_dots(self, surface):
        """Ein Punkt pro Welt, der der angezeigten Welt ist gefüllt"""
        if config.WORLD_COUNT < 2:
            return
        spacing = 26
        x0 = config.WINDOW_WIDTH // 2 - (config.WORLD_COUNT - 1) * spacing // 2
        for i in range(config.WORLD_COUNT):
            center = (x0 + i * spacing, self.dots_y)
            pygame.draw.circle(surface, config.COLOR_BLACK, center, 8)
            pygame.draw.circle(surface, config.COLOR_WHITE if i + 1 == self.world else (110, 110, 110), center, 6)
