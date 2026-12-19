"""
Level management
Ported from Level.java
"""
import random
import pygame
from entities.block import Block
from entities.enemy import Enemy, DesertSlime
from entities.lotus import Lotus
from entities.boss import Boss
from entities.wild_empress import WildEmpress
from entities.wall_demon import WallDemon
from entities.mummified_sphere import MummifiedSphere
from entities.forest_guard import ForestGuard
from entities.killer_crystal import KillerCrystal
from entities.slimer_minion import SlimerMinion
from entities.shooter import Shooter
from entities.super_crystal import SuperCrystal
from entities.corruptor import Corruptor
from entities.sliding_block import SlidingBlock, AlphaSlidingBlock
from entities.power_up import POWER_UPS
from entities.escape_pod import EscapePod
from entities.player import Player
from enums import BlockType
from world.level_data import LevelData
from world import level_file
from world import final_level
from sprite_manager import SpriteManager
from systems.effects import BlockShadows, PortalGlow
from systems.slime_brain import SlimeBrain
from world.water import water_strip, STRIP_CELLS
from world.biome import BIOMES, biome_of, biome_index
import config
import sound_effects

# Die Bosse (Namen wie in der Level-Datei, siehe world/biome.py: BOSS_IDS)
BOSS_TYPES = {"slimer": Boss, "empress": WildEmpress, "demon": WallDemon, "sphere": MummifiedSphere,
              "crystal": SuperCrystal}


def boss_id(boss_type=None, biome=0):
    """Welcher Boss kommt: boss_type aus der Level-Datei, sonst der Boss des Bioms
    (Steinberge: Lord Slimer, Wald: Wild Empress, Ruinen und Wüste: Wall Demon)"""
    if boss_type in BOSS_TYPES:
        return boss_type
    return BIOMES[max(0, min(len(BIOMES) - 1, biome))].get("boss", "slimer")


def boss_class(boss_type=None, biome=0):
    """Klasse des Bosses (siehe boss_id)"""
    return BOSS_TYPES.get(boss_id(boss_type, biome), Boss)


def layout_biome(layout, level_number):
    """Biom eines Levels: aus der Level-Datei ("biome"), sonst die Welt des Levels"""
    default = biome_of(level_number)
    if layout is None or layout.biome is None:
        return default
    return biome_index(layout.biome, default)


_portal_cache = {}  # Größe -> Portal-Bilder in dieser Größe
_glow_cache = {}  # Größe des Ziels -> Leuchten ums Portal
_shadows = []  # Schatten-Stücke der Blöcke (einmal erzeugt)


def _block_shadows():
    if not _shadows:
        _shadows.append(BlockShadows(config.BLOCK_SIZE))
    return _shadows[0]


def _portal_glow(size):
    size = (int(size[0]), int(size[1]))
    glow = _glow_cache.get(size)
    if glow is None:
        glow = _glow_cache[size] = PortalGlow(size)
    return glow


def portal_frames(size):
    """Alle Bilder des Portals, scharf (ohne Glätten) auf size vergrößert - oder [] ohne Bilddatei"""
    size = (int(size[0]), int(size[1]))
    frames = _portal_cache.get(size)
    if frames is None:
        frames = [pygame.transform.scale(f, size)
                  for f in SpriteManager().get_sprite("portal_frames") or []]
        _portal_cache[size] = frames
    return frames


def portal_frame(size, ticks=None):
    """Das Portal-Bild, das gerade dran ist (die Animation läuft mit der Uhr) - oder None"""
    frames = portal_frames(size)
    if not frames:
        return None
    if ticks is None:
        ticks = pygame.time.get_ticks()
    return frames[ticks * config.PORTAL_FPS // 1000 % len(frames)]


class Level:
    """Manages level layout, entities, and rendering"""

    def __init__(self, level_number=1, layout=None):
        """layout: LevelLayout aus dem Editor. Ohne Angabe wird levels/level_XX.json geladen,
        und gibt es die Datei nicht, wird das Level wie bisher automatisch erzeugt."""
        self.blocks = []
        self.block_grid = {}  # (Spalte, Zeile) -> Block, für schnelle Abfragen
        self._shadows = None  # Schatten der Blöcke (siehe _shadow_flags)
        self.slime_brain = None  # Wegsuche der Schleime (siehe get_slime_brain)
        # Hintergrund-Steine: nur Deko ohne Hitbox, liegen hinter den Blöcken
        # (wird ein Block davor zerstört, sieht man sie)
        self.background_cells = set()  # (Spalte, Zeile)
        # Wasser: ohne Hitbox, halb durchsichtig, macht den Stein langsamer (auch verdächtiges Wasser)
        self.water_cells = set()  # (Spalte, Zeile)
        self.lotuses = []  # verdächtige Lotusse, je einer in einem Feld "verdächtiges Wasser"
        self.background_image = None
        self.width_blocks = config.LEVEL_WIDTH_BLOCKS  # Level aus dem Editor können länger sein
        self.height_blocks = config.LEVEL_HEIGHT_BLOCKS
        self.pixel_width = self.width_blocks * config.BLOCK_SIZE
        self.pixel_height = self.height_blocks * config.BLOCK_SIZE
        self.enemies = []
        self.guards = []  # Waldwächter (fliegen, gehören nicht zu den Schleimen)
        # Die wachen Gegner (setzt der GameScreen jedes Bild, siehe config.ENEMY_SLEEP_MARGIN) -
        # None: alle sind wach
        self.awake_enemies = None
        self.awake_guards = None
        self.sliders = []  # Gleitsteine (gleiten hin und zurück, schieben Schleime, zerbrechen rissige Blöcke)
        self.power_ups = []  # Power-ups (entities/power_up.py) - noch nicht eingesammelt
        self.shooters = []  # Shooter (entities/shooter.py): stehen auch als Block in block_grid
        self.enemy_shots = []  # die roten Kugeln der SLIMERS MINIONS (fliegen weiter, auch wenn er erledigt ist)
        self.frame = 0  # zählt der GameScreen hoch (für systems/enemy_bodies.py)
        self.player = None
        self.goal_bounds = None  # Ziel (None, wenn es einen Boss gibt)
        self.escape_pod = None  # Rettungskapsel statt des Portals (entities/escape_pod.py)
        self.boss = None  # Boss (entities/boss.py), ersetzt das Ziel
        self.level_data = None
        self.level_number = level_number
        self.biome = biome_of(level_number)  # Welt: Hintergrund und Blöcke (world/biome.py)

        if layout is None and final_level.is_final(level_number):
            # Welt 7: das Level FINAL wird im Programm gebaut (world/final_level.py)
            layout = final_level.final_layout()
        if layout is None:
            layout = level_file.load_layout(level_number)
        if layout is None and level_number > config.LEVELS_PER_WORLD:
            # Wald-Level ohne Datei: neu gebautes Level (der alte Erzeuger kann nur Level 1-10)
            layout = level_file.generated_layout(level_number)

        if layout is not None:
            # Selbst gebautes Level (Level-Editor) - vielleicht mit dem Aussehen einer anderen Welt
            self.biome = layout_biome(layout, level_number)
            self._build_from_layout(layout)
        else:
            # Create and build level based on level number
            self.level_data = self._create_level_data(level_number)
            self._build_level()

        if self.enemies or (self.boss is not None and self.boss.DROPS_SLIMES):
            # Gehirn der Schleime schon beim Laden vorbereiten (sonst ruckelt das erste Nachdenken).
            # Auch mit Lord Slimer: er wirft Schleime ab.
            slime = self.enemies[0] if self.enemies else Enemy(0, 0, self)
            self.get_slime_brain(slime.width, slime.height).prepare()

    def _build_from_layout(self, layout):
        """Build level from a LevelLayout (grid cells, row 0 = top)"""
        size = config.BLOCK_SIZE
        self.width_blocks = layout.width
        self.pixel_width = self.width_blocks * size
        for row in range(layout.height):
            for col in range(layout.width):
                block_type = level_file.CHAR_TO_BLOCK.get(layout.get(col, row))
                if block_type is not None:
                    if block_type == BlockType.SHOOTER:  # fester Block, der schießt
                        block = Shooter(col, row, self)
                        self.shooters.append(block)
                    else:
                        block = Block(col * size, row * size, block_type, self.biome)
                    self.blocks.append(block)
                    self.block_grid[(col, row)] = block
                if layout.get_back(col, row) == level_file.BACK_ROCK:
                    self.background_cells.add((col, row))
                if layout.get_water(col, row) in level_file.WATER_CHARS:
                    self.water_cells.add((col, row))

        if self.background_cells:
            image = SpriteManager().get_biome_sprite(self.biome, "block_background")
            self.background_image = pygame.transform.scale(image, (int(size), int(size)))

        player_col, player_row = layout.player
        self.player = Player(player_col * size, player_row * size)

        # In jedem Feld "verdächtiges Wasser" wohnt ein Lotus
        for col, row in sorted((c, r) for c, r in self.water_cells
                               if layout.get_water(c, r) == level_file.SUSPICIOUS_WATER):
            self.lotuses.append(Lotus(col, row, self))

        # Schleime (und Wüstenschleime) stehen unten mittig in ihrem Feld
        for col, row in sorted(layout.enemies):
            kind = DesertSlime if layout.is_desert_slime((col, row)) else Enemy
            enemy = kind(col * size, row * size, self)
            enemy.position.update(col * size + (size - enemy.width) / 2, (row + 1) * size - enemy.height)
            enemy.prev_position.update(enemy.position)
            enemy.update_bounds()
            self.enemies.append(enemy)

        # Waldwächter (und Killer Crystals, SLIMERS MINIONS) schweben in der Mitte ihres Felds
        for col, row in sorted(layout.guards):
            kind = (KillerCrystal if layout.is_crystal((col, row)) else
                    SlimerMinion if layout.is_minion((col, row)) else ForestGuard)
            self.guards.append(kind(col, row, self))

        # Gleitsteine liegen genau in ihrem Feld (Alpha-Gleitsteine: schneller, gleiten erst, wenn sie den Stein sehen)
        for (col, row), direction in sorted(layout.sliders.items()):
            kind = AlphaSlidingBlock if layout.is_alpha_slider((col, row)) else SlidingBlock
            self.sliders.append(kind(col, row, direction, self))

        # Power-ups stehen unten mittig in ihrem Feld (der rosa Smiley läuft vor dem Stein davon)
        for (col, row), kind in sorted(layout.powerups.items()):
            self.power_ups.append(POWER_UPS[kind](col, row, self))

        # Boss: ersetzt das Ziel (besiegt = Level geschafft) - jede Welt hat ihren eigenen
        if layout.boss is not None:
            if layout.boss_type == Corruptor.ID:  # Level FINAL: erst THE CUBE, dann THE CORRUPTOR
                self.boss = Corruptor(*layout.boss, self)
            else:
                self.boss = boss_class(layout.boss_type, self.biome)(*layout.boss, self)
            return

        # Ziel: Feld unten links, 2 Felder breit und 3 hoch
        goal_col, goal_row = layout.goal
        goal_width = level_file.GOAL_WIDTH_CELLS * size
        goal_height = level_file.GOAL_HEIGHT_CELLS * size
        self.goal_bounds = pygame.Rect(goal_col * size, (goal_row + 1) * size - goal_height,
                                       goal_width, goal_height)
        if getattr(layout, "escape_pod", False):  # statt des Portals: die Rettungskapsel (mit Countdown)
            self.escape_pod = EscapePod(self.goal_bounds)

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
                    block = Block(x * config.BLOCK_SIZE, row * config.BLOCK_SIZE, block_type, self.biome)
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
        shadows = _block_shadows() if config.EFFECTS else None
        flags = self._shadow_flags() if shadows is not None else None
        for col in range(first_col, last_col + 1):
            for row in range(first_row, last_row + 1):
                block = grid.get((col, row))
                if block is not None:
                    block.render(surface, camera_offset)
                    if flags is not None:
                        free = flags.get((col, row))
                        if free:  # weicher Schatten nach rechts unten, nur auf freie Felder daneben
                            shadows.render(surface, block.position.x - camera_offset[0],
                                           block.position.y - camera_offset[1], *free)

        # Ziel: animiertes Portal (ohne Bilddatei wie früher: grünes Rechteck mit Fahnenstange)
        if self.goal_bounds is None:
            return  # kein Ziel: es gibt einen Boss
        if self.escape_pod is not None:  # statt des Portals: die Rettungskapsel
            self.escape_pod.render(surface, camera_offset)
            return
        screen_x = self.goal_bounds.x - camera_offset[0]
        screen_y = self.goal_bounds.y - camera_offset[1]
        frame = portal_frame(self.goal_bounds.size)
        if frame is not None:
            if config.EFFECTS:
                goal_on_screen = pygame.Rect(screen_x, screen_y, *self.goal_bounds.size)
                if goal_on_screen.inflate(200, 200).colliderect(surface.get_rect()):
                    _portal_glow(self.goal_bounds.size).render(surface, goal_on_screen)
            surface.blit(frame, (screen_x, screen_y))
        else:
            pygame.draw.rect(surface, config.COLOR_GOAL,
                             (screen_x, screen_y, self.goal_bounds.width, self.goal_bounds.height))
            pygame.draw.rect(surface, config.COLOR_DARK_GRAY,
                             (screen_x + 10, screen_y, 4, self.goal_bounds.height))

    def _shadow_flags(self):
        """Für jeden Block mit freiem Feld rechts, unten oder rechts unten: (rechts, unten, Ecke) frei?
        Einmal ausgerechnet; nur wenn ein Block zerbricht, werden die Nachbarn neu berechnet."""
        if self._shadows is None:
            self._shadows = {}
            for col, row in self.block_grid:
                self._update_shadow(col, row)
        return self._shadows

    def _update_shadow(self, col, row):
        solid = self.is_solid_at
        if solid(col, row):
            free = (not solid(col + 1, row), not solid(col, row + 1), not solid(col + 1, row + 1))
            if any(free):
                self._shadows[(col, row)] = free
                return
        self._shadows.pop((col, row), None)

    def destroy_block(self, block, push=None):
        """Block zerbricht (Rammen, Gleitstein, unschlagbar): es kracht, Brocken in den Farben des Blocks
        fliegen weg (push: in diese Richtung, z.B. die des Dashs - (x, y)), Staub. Dann die Schatten der
        Blöcke links und darüber neu berechnen und die Schleime über die Wege in der Nähe neu
        nachdenken lassen"""
        block.destroy()
        self._block_chunks(block, push)
        sound_effects.play_at("block_break", block.position.x + block.width / 2, block.position.y + block.height / 2,
                              volume=0.55, limit=3)  # Krachen, Brocken prasseln
        size = config.BLOCK_SIZE
        col, row = int(block.position.x // size), int(block.position.y // size)
        if self._shadows is not None:
            for c, r in ((col, row), (col - 1, row), (col, row - 1), (col - 1, row - 1)):
                self._update_shadow(c, r)
        if self.slime_brain is not None:
            self.slime_brain.forget_around(col, row)

    def _block_chunks(self, block, push):
        """Brocken und Staub (in den Partikeln des GameScreens: level.particle_system)"""
        particles = getattr(self, "particle_system", None)
        if particles is None:
            return
        dx, dy = (push[0], push[1]) if push is not None else (0.0, 0.0)
        sprite = block.sprite
        bx, by = block.position.x, block.position.y
        for _ in range(20):  # Brocken (in den Farben des Blocks) - fliegen in Stoßrichtung weg
            px, py = random.uniform(2, block.width - 2), random.uniform(2, block.height - 2)
            color = config.COLOR_CRACKED_BLOCK
            if sprite is not None:
                pixel = sprite.get_at((int(px) % sprite.get_width(), int(py) % sprite.get_height()))
                if pixel.a > 100:
                    color = tuple(pixel)[:3]
            particles.spawn_particle(bx + px, by + py, color,
                                     vx=dx * random.uniform(60, 240) + random.uniform(-90, 90),
                                     vy=dy * random.uniform(60, 240) + random.uniform(-230, -40),
                                     lifetime=random.uniform(0.4, 0.8), size=random.uniform(2.5, 5.0), gravity=850.0)
        for _ in range(10):  # Staub: steigt langsam auf
            particles.spawn_particle(bx + random.uniform(0, block.width), by + random.uniform(0, block.height),
                                     random.choice([(150, 140, 130), (120, 112, 104), (185, 175, 165)]),
                                     vx=dx * 30 + random.uniform(-40, 40), vy=random.uniform(-60, -10),
                                     lifetime=random.uniform(0.4, 0.8), size=random.uniform(3, 5), gravity=-20.0)

    def get_slime_brain(self, width, height):
        """Das Gehirn der Schleime (eins für alle Schleime des Levels, wird beim ersten Mal erstellt)"""
        if self.slime_brain is None:
            self.slime_brain = SlimeBrain(self, width, height)
        return self.slime_brain

    def render_water(self, surface, camera_offset):
        """Wasser halb durchsichtig zeichnen - NACH Stein, Schleimen, Lotus und Blöcken, damit alles
        darin untergetaucht aussieht (auch Boden- und rissige Blöcke im Wasser)."""
        if not self.water_cells:
            return
        size = config.BLOCK_SIZE
        offset_x, offset_y = camera_offset
        ticks = pygame.time.get_ticks()
        strips = {False: water_strip(int(size), False, ticks), True: water_strip(int(size), True, ticks)}
        first_col, last_col, first_row, last_row = self._visible_cells(surface, camera_offset)
        water = self.water_cells

        def kind(col, row):
            """None: kein Wasser, True: oberstes Wasserfeld (mit Schaum), False: darunter"""
            if (col, row) not in water:
                return None
            return (col, row - 1) not in water

        # Zeile für Zeile: zusammenhängende Wasserstücke in einem Rutsch zeichnen
        for row in range(first_row, last_row + 1):
            y = int(row * size - offset_y)
            col = first_col
            while col <= last_col:
                top = kind(col, row)
                if top is None:
                    col += 1
                    continue
                start = col
                while col + 1 <= last_col and col + 1 - start < STRIP_CELLS and kind(col + 1, row) == top:
                    col += 1
                surface.blit(strips[top], (int(start * size - offset_x), y),
                             (0, 0, int((col - start + 1) * size), int(size)))
                col += 1

    def is_water_at_point(self, x, y):
        """Ist an dieser Stelle (in Pixeln) Wasser?"""
        size = config.BLOCK_SIZE
        return (int(x // size), int(y // size)) in self.water_cells

    @property
    def space(self):
        """Raumstation (Welt 6, "space" in world/biome.py): Der Stein und alle Gegner bewegen
        sich überall wie im Wasser (nur die Physik - schwimmen kann man nur im echten Wasser)"""
        return BIOMES[self.biome].get("space", False)

    def set_biome(self, biome):
        """Mitten im Level ein anderes Biom (THE CORRUPTOR reißt die Welt in andere Biome): andere
        Blöcke und anderer Hintergrund (den holt sich der GameScreen) - im Weltraum auch die
        Weltraum-Physik (Level.space)"""
        biome = max(0, min(len(BIOMES) - 1, biome))
        if biome == self.biome:
            return
        self.biome = biome
        sprites = Block._sprites_for(biome)
        for block in self.blocks:
            if type(block) is Block and sprites.get(block.block_type) is not None:
                block.sprite = sprites[block.block_type]
        if self.background_cells:
            size = config.BLOCK_SIZE
            image = SpriteManager().get_biome_sprite(biome, "block_background")
            self.background_image = pygame.transform.scale(image, (int(size), int(size)))

    def get_lotuses(self):
        return self.lotuses

    def remove_dead_lotuses(self):
        self.lotuses = [lotus for lotus in self.lotuses if not lotus.is_dead]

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

    def get_guards(self):
        return self.guards

    def get_sliders(self):
        return self.sliders

    def remove_dead_guards(self):
        self.guards = [guard for guard in self.guards if not guard.is_dead]

    def get_power_ups(self):
        return self.power_ups

    def get_shooters(self):
        return self.shooters

    def remove_used_power_ups(self):
        """Eingesammelte (und aus dem Level gefallene) Power-ups weg"""
        self.power_ups = [power_up for power_up in self.power_ups if not (power_up.collected or power_up.lost)]

    def get_player(self):
        return self.player

    def get_enemies(self):
        return self.enemies

    def get_awake_enemies(self):
        """Die Schleime, die gerade berechnet werden (die anderen schlafen weit weg vom Bild)"""
        return self.enemies if self.awake_enemies is None else self.awake_enemies

    def get_awake_guards(self):
        """Die Waldwächter, die gerade berechnet werden"""
        return self.guards if self.awake_guards is None else self.awake_guards

    def get_blocks(self):
        return self.blocks

    def get_goal_bounds(self):
        return self.goal_bounds
