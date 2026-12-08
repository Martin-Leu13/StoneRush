"""
Level management
Ported from Level.java
"""
import pygame
from entities.block import Block
from entities.enemy import Enemy
from entities.player import Player
from enums import BlockType
from world.level_data import LevelData
from world import level_file
from sprite_manager import SpriteManager
import config


class Level:
    """Manages level layout, entities, and rendering"""

    def __init__(self, level_number=1, layout=None):
        """layout: LevelLayout aus dem Editor. Ohne Angabe wird levels/level_XX.json geladen,
        und gibt es die Datei nicht, wird das Level wie bisher automatisch erzeugt."""
        self.blocks = []
        self.block_grid = {}  # (Spalte, Zeile) -> Block, für schnelle Abfragen
        # Hintergrund-Steine: nur Deko ohne Hitbox, liegen hinter den Blöcken
        # (wird ein Block davor zerstört, sieht man sie)
        self.background_cells = set()  # (Spalte, Zeile)
        self.background_image = None
        self.width_blocks = config.LEVEL_WIDTH_BLOCKS  # Level aus dem Editor können länger sein
        self.height_blocks = config.LEVEL_HEIGHT_BLOCKS
        self.pixel_width = self.width_blocks * config.BLOCK_SIZE
        self.pixel_height = self.height_blocks * config.BLOCK_SIZE
        self.enemies = []
        self.player = None
        self.goal_bounds = None
        self.level_data = None
        self.level_number = level_number

        if layout is None:
            layout = level_file.load_layout(level_number)

        if layout is not None:
            # Selbst gebautes Level (Level-Editor)
            self._build_from_layout(layout)
        else:
            # Create and build level based on level number
            self.level_data = self._create_level_data(level_number)
            self._build_level()

    def _build_from_layout(self, layout):
        """Build level from a LevelLayout (grid cells, row 0 = top)"""
        size = config.BLOCK_SIZE
        self.width_blocks = layout.width
        self.pixel_width = self.width_blocks * size
        for row in range(layout.height):
            for col in range(layout.width):
                block_type = level_file.CHAR_TO_BLOCK.get(layout.get(col, row))
                if block_type is not None:
                    block = Block(col * size, row * size, block_type)
                    self.blocks.append(block)
                    self.block_grid[(col, row)] = block
                if layout.get_back(col, row) == level_file.BACK_ROCK:
                    self.background_cells.add((col, row))

        if self.background_cells:
            image = SpriteManager().get_sprite("block_background")
            self.background_image = pygame.transform.scale(image, (int(size), int(size)))

        player_col, player_row = layout.player
        self.player = Player(player_col * size, player_row * size)

        # Schleime stehen unten mittig in ihrem Feld
        for col, row in sorted(layout.enemies):
            enemy = Enemy(col * size, row * size, self)
            enemy.position.update(col * size + (size - enemy.width) / 2, (row + 1) * size - enemy.height)
            enemy.prev_position.update(enemy.position)
            enemy.update_bounds()
            self.enemies.append(enemy)

        # Ziel: Feld unten links, 2 Felder breit und 3 hoch
        goal_col, goal_row = layout.goal
        goal_width = level_file.GOAL_WIDTH_CELLS * size
        goal_height = level_file.GOAL_HEIGHT_CELLS * size
        self.goal_bounds = pygame.Rect(goal_col * size, (goal_row + 1) * size - goal_height,
                                       goal_width, goal_height)

    @staticmethod
    def _create_level_data(level_number):
        """Create level data based on level number (1-10)"""
        data = LevelData(config.LEVEL_WIDTH_BLOCKS, config.LEVEL_HEIGHT_BLOCKS)

        # Create ground (bottom 3 rows)
        for x in range(data.get_width()):
            data.set_block(x, 0, BlockType.GROUND)
            data.set_block(x, 1, BlockType.GROUND)
            data.set_block(x, 2, BlockType.GROUND)

        # Level difficulty increases with level number
        num_platforms = 4 + level_number  # More platforms each level
        num_enemies = 3 + level_number * 2  # More enemies each level
        num_gaps = level_number  # More gaps in ground each level
        num_cracked = 2 + level_number  # More cracked blocks each level

        # Create gaps in the ground (progressively more)
        gap_spacing = 100 // (num_gaps + 1)
        for i in range(num_gaps):
            gap_x = 15 + i * gap_spacing
            gap_width = 3 + (level_number // 2)  # Wider gaps at higher levels
            for x in range(gap_x, min(gap_x + gap_width, data.get_width())):
                data.set_block(x, 0, BlockType.EMPTY)
                data.set_block(x, 1, BlockType.EMPTY)
                data.set_block(x, 2, BlockType.EMPTY)

        # Create platforms at varying heights
        platform_x = 10
        for i in range(num_platforms):
            platform_height = 5 + (i % 3) * 2  # Heights: 5, 7, 9
            platform_width = 8 - (level_number // 3)  # Shorter platforms at higher levels
            platform_width = max(platform_width, 4)  # Minimum width of 4

            for x in range(platform_x, platform_x + platform_width):
                if x < data.get_width():
                    data.set_block(x, platform_height, BlockType.GROUND)

            platform_x += 12 + (level_number // 2)  # Platforms further apart at higher levels

        # Add cracked blocks as obstacles
        cracked_x = 20
        for i in range(num_cracked):
            cracked_height = 3 + (i % 3)
            num_vertical = 1 + (level_number // 4)  # Stack more blocks at higher levels

            for y in range(cracked_height, cracked_height + num_vertical):
                if cracked_x < data.get_width():
                    data.set_block(cracked_x, y, BlockType.CRACKED)

            cracked_x += 15 + (i * 5)

        # Set spawn points
        data.set_player_spawn(64, 96)  # 2 blocks up from ground (2 * 32)

        # Spawn enemies at intervals
        enemy_spacing = 2800 // num_enemies  # Distribute across level
        for i in range(num_enemies):
            enemy_x = 200 + i * enemy_spacing
            data.add_enemy_spawn(enemy_x, 96)

        # Set goal at end of level
        data.set_goal_position(3100, 96)

        return data

    def _create_level_1_data(self):
        """Create Level 1 data (identical to Java version)"""
        data = LevelData(config.LEVEL_WIDTH_BLOCKS, config.LEVEL_HEIGHT_BLOCKS)

        # Create ground (bottom 3 rows)
        for x in range(data.get_width()):
            data.set_block(x, 0, BlockType.GROUND)
            data.set_block(x, 1, BlockType.GROUND)
            data.set_block(x, 2, BlockType.GROUND)

        # Add platforms
        for x in range(10, 20):
            data.set_block(x, 5, BlockType.GROUND)

        for x in range(25, 35):
            data.set_block(x, 8, BlockType.GROUND)

        for x in range(40, 50):
            data.set_block(x, 6, BlockType.GROUND)

        for x in range(70, 80):
            data.set_block(x, 7, BlockType.GROUND)

        # Add cracked blocks (obstacles to ram through)
        data.set_block(20, 3, BlockType.CRACKED)
        data.set_block(20, 4, BlockType.CRACKED)
        data.set_block(45, 3, BlockType.CRACKED)
        data.set_block(60, 3, BlockType.CRACKED)
        data.set_block(60, 4, BlockType.CRACKED)
        data.set_block(60, 5, BlockType.CRACKED)

        # Set spawn points
        data.set_player_spawn(64, 96)  # 2 blocks up from ground (2 * 32)
        data.add_enemy_spawn(320, 96)
        data.add_enemy_spawn(480, 96)
        data.add_enemy_spawn(640, 96)
        data.add_enemy_spawn(800, 96)
        data.add_enemy_spawn(1120, 96)

        # Set goal at end of level
        data.set_goal_position(3100, 96)

        return data

    def _build_level(self):
        """Build level from data"""
        # Create blocks from data
        for x in range(self.level_data.get_width()):
            for y in range(self.level_data.get_height()):
                block_type = self.level_data.get_block(x, y)
                if block_type != BlockType.EMPTY:
                    # Flip y-coordinate: LibGDX has y=0 at bottom, Pygame has y=0 at top
                    row = config.LEVEL_HEIGHT_BLOCKS - 1 - y
                    block = Block(x * config.BLOCK_SIZE, row * config.BLOCK_SIZE, block_type)
                    self.blocks.append(block)
                    self.block_grid[(x, row)] = block

        # Create player (flip y-coordinate from LibGDX to Pygame)
        player_spawn = self.level_data.get_player_spawn()
        player_y = config.WINDOW_HEIGHT - player_spawn.y - config.PLAYER_SIZE
        self.player = Player(player_spawn.x, player_y)

        # Create enemies (flip y-coordinate from LibGDX to Pygame)
        for spawn in self.level_data.get_enemy_spawns():
            enemy_y = config.WINDOW_HEIGHT - spawn.y - config.ENEMY_SIZE
            self.enemies.append(Enemy(spawn.x, enemy_y, self))

        # Create goal (flip y-coordinate from LibGDX to Pygame)
        goal_pos = self.level_data.get_goal_position()
        goal_y = config.WINDOW_HEIGHT - goal_pos.y - 96  # Goal height is 96
        self.goal_bounds = pygame.Rect(goal_pos.x, goal_y, 64, 96)

    def render(self, surface, camera_offset):
        """Render level blocks and goal"""
        # Hintergrund-Steine zuerst, damit die Blöcke davor liegen
        self._render_background_blocks(surface, camera_offset)

        # Blöcke - nur die, die gerade im Bild sind (lange Level haben sehr viele)
        first_col, last_col, first_row, last_row = self._visible_cells(surface, camera_offset)
        grid = self.block_grid
        for col in range(first_col, last_col + 1):
            for row in range(first_row, last_row + 1):
                block = grid.get((col, row))
                if block is not None:
                    block.render(surface, camera_offset)

        # Render goal (green rectangle with flag pole)
        screen_x = self.goal_bounds.x - camera_offset[0]
        screen_y = self.goal_bounds.y - camera_offset[1]

        pygame.draw.rect(surface, config.COLOR_GOAL,
                        (screen_x, screen_y, self.goal_bounds.width, self.goal_bounds.height))

        # Draw flag pole
        pygame.draw.rect(surface, config.COLOR_DARK_GRAY,
                        (screen_x + 10, screen_y, 4, self.goal_bounds.height))

    def _render_background_blocks(self, surface, camera_offset):
        """Hintergrund-Steine zeichnen - nur die Felder, die gerade im Bild sind"""
        if not self.background_cells:
            return
        size = config.BLOCK_SIZE
        offset_x, offset_y = camera_offset
        first_col, last_col, first_row, last_row = self._visible_cells(surface, camera_offset)
        for col in range(first_col, last_col + 1):
            for row in range(first_row, last_row + 1):
                if (col, row) in self.background_cells:
                    # gleiche Rundung wie bei den Blöcken, damit nichts um einen Pixel versetzt ist
                    surface.blit(self.background_image,
                                 (int(col * size - offset_x), int(row * size - offset_y)))

    def _visible_cells(self, surface, camera_offset):
        """Erste/letzte Spalte und Zeile, die gerade im Bild sind"""
        size = config.BLOCK_SIZE
        offset_x, offset_y = camera_offset
        first_col = max(0, int(offset_x // size))
        last_col = min(self.width_blocks - 1, int((offset_x + surface.get_width()) // size))
        first_row = max(0, int(offset_y // size))
        last_row = min(self.height_blocks - 1, int((offset_y + surface.get_height()) // size))
        return first_col, last_col, first_row, last_row

    def get_blocks_in_range(self, area):
        """Get blocks that overlap with the given area

        Args:
            area: pygame.Rect representing the search area

        Returns:
            List of blocks that are solid and overlap with the area
        """
        # Only look at the grid cells the area touches (same order as the
        # old full scan: columns left to right, each column bottom to top)
        size = config.BLOCK_SIZE
        first_col = max(0, int(area.left // size))
        last_col = min(self.width_blocks - 1, int((area.right - 1) // size))
        first_row = max(0, int(area.top // size))
        last_row = min(self.height_blocks - 1, int((area.bottom - 1) // size))

        result = []
        for col in range(first_col, last_col + 1):
            for row in range(last_row, first_row - 1, -1):
                block = self.block_grid.get((col, row))
                if block is not None and block.is_solid():
                    result.append(block)
        return result

    def is_solid_at(self, col, row):
        """True if there is a solid block in this grid cell"""
        block = self.block_grid.get((col, row))
        return block is not None and block.is_solid()

    def column_has_floor(self, col, from_row):
        """True if the column has a solid block at from_row or anywhere below it"""
        if not 0 <= col < self.width_blocks:
            return False
        return any(self.is_solid_at(col, row)
                   for row in range(max(0, from_row), self.height_blocks))

    def remove_dead_enemies(self):
        """Remove dead enemies from the list"""
        self.enemies = [enemy for enemy in self.enemies if not enemy.is_dead]

    def get_player(self):
        return self.player

    def get_enemies(self):
        return self.enemies

    def get_blocks(self):
        return self.blocks

    def get_goal_bounds(self):
        return self.goal_bounds
