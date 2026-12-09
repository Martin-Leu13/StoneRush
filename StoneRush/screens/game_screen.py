"""
Main game screen
Ported from GameScreen.java
"""
import pygame
from screens.base_screen import BaseScreen
from world.level import Level
from world.camera import Camera
from systems.physics_system import PhysicsSystem
from systems.collision_system import CollisionSystem
from systems.input_system import InputSystem
from sprite_manager import SpriteManager
from particle_system import ParticleSystem
from world.sky import Sky
from world.biome import BIOMES, biome_of, world_of
import config


class GameScreen(BaseScreen):
    """Main gameplay screen"""

    LEVEL_COMPLETE_DELAY = 2.0  # Sekunden "LEVEL COMPLETE", dann Levelauswahl
    VICTORY_DELAY = 3.0  # nach dem letzten Level etwas länger

    def __init__(self, game, level_number, layout=None):
        super().__init__(game)
        self.layout = layout  # LevelLayout zum Testen aus dem Editor (sonst Datei bzw. erzeugtes Level)
        self.level = None
        self.player = None
        self.camera = None
        self.physics_system = None
        self.collision_system = None
        self.input_system = None
        self.particle_system = None  # Ramm-Partikel des Spielers
        self.enemy_particle_system = None  # Sprung-Partikel der Gegner
        self.level_complete = False
        self.victory = False  # True when the last level was completed
        self.newly_unlocked = False  # True, wenn das Schaffen dieses Levels das nächste erst freigeschaltet hat
        self.current_level = level_number
        self.font = None
        self.small_font = None
        self.sprite_manager = SpriteManager()
        self.sky = None  # Hintergrund mit ziehenden Wolken
        self.transition_timer = 0  # Timer for level transition
        self._text_cache = {}  # fertige Schriftbilder (siehe _blit_text)

    def show(self):
        """Initialize the game screen"""
        self.sky = Sky.shared(biome=biome_of(self.current_level))  # im Wald: Wald mit fallenden Blättern

        # Initialize font for UI
        self.font = pygame.font.Font(None, 36)
        self.small_font = pygame.font.Font(None, 24)

        self._load_level(config.PLAYER_MAX_LIVES)

    def _load_level(self, lives, invulnerable=False):
        """(Re)build the level. On respawn the remaining lives are carried over."""
        self.level = Level(self.current_level, self.layout)
        self.player = self.level.get_player()
        self.player.lives = lives
        if invulnerable:
            # Kurze Schonfrist nach dem Respawn (Blink-Effekt)
            self.player.is_invulnerable = True
            self.player.invulnerability_timer = self.player.INVULNERABILITY_DURATION

        # Initialize systems
        self.physics_system = PhysicsSystem()
        self.collision_system = CollisionSystem(self.level)
        self.input_system = InputSystem(self.player, self._touch())
        self.particle_system = ParticleSystem()
        self.enemy_particle_system = ParticleSystem()

        # Set particle systems
        self.player.set_particle_system(self.particle_system)
        for enemy in self.level.get_enemies():
            enemy.set_particle_system(self.enemy_particle_system)
        for lotus in self.level.get_lotuses():
            lotus.set_particle_system(self.particle_system)
        for guard in self.level.get_guards():
            guard.set_particle_system(self.enemy_particle_system)  # Blätter hinter den Gegnern
        if self.level.boss is not None:
            self.level.boss.set_particle_system(self.particle_system, self.enemy_particle_system)

        # Musik: im Level mit Boss die Boss-Musik (läuft beim Neustart nach einem Absturz einfach weiter)
        play_level_music = getattr(self.game, "play_level_music", None)
        if play_level_music is not None:
            play_level_music(self.level.boss is not None, self.level.biome)

        # Initialize camera (sofort beim Spieler, auch wenn er weit rechts startet)
        self.camera = Camera(self.player, self.level.pixel_width)
        self._camera_offset_x = self.camera.offset_x  # Abstand ohne Touch-Knöpfe
        self._adjust_camera_for_touch()
        self.camera.snap_to_target()

    def _touch(self):
        """Touch-Knöpfe des Spiels (fehlen z.B. beim Testen im Level-Editor)"""
        return getattr(self.game, "touch", None)

    def _adjust_camera_for_touch(self):
        """Liegen Touch-Knöpfe auf dem Spielfeld, den Stein weiter zur Mitte rücken (nicht unter den Daumen)"""
        touch = self._touch()
        offset = touch.camera_offset_x() if touch is not None and touch.active else None
        self.camera.offset_x = self._camera_offset_x if offset is None else max(self._camera_offset_x, offset)

    def handle_event(self, event):
        """ESC -> zurück zur Levelauswahl"""
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.game.show_level_select(self.current_level)

    def update(self, delta):
        """Update game logic"""
        # Wolken ziehen immer weiter (auch bei "LEVEL COMPLETE")
        self.sky.update(delta)

        # Handle level transition
        if self.level_complete:
            self.transition_timer += delta
            delay = self.VICTORY_DELAY if self.victory else self.LEVEL_COMPLETE_DELAY
            if self.transition_timer >= delay:
                next_level = min(self.current_level + 1, config.LEVEL_COUNT)
                self.game.show_level_select(next_level)
            return

        # Handle input
        self.input_system.update(delta)

        # Steckt der Stein im Wasser? (dann ist er langsamer und kann schwimmen)
        player = self.player
        player.set_in_water(self.level.is_water_at_point(player.position.x + player.width / 2,
                                                          player.position.y + player.height / 2))

        # Update player
        self.player.update(delta)

        # Update enemies (das Gehirn der Schleime bekommt jedes Bild neue Denkzeit)
        if self.level.slime_brain is not None:
            self.level.slime_brain.new_frame()
        for enemy in self.level.get_enemies():
            # auch die Schleime sind im Wasser langsamer und schwimmen
            enemy.set_in_water(self.level.is_water_at_point(enemy.position.x + enemy.width / 2,
                                                             enemy.position.y + enemy.height / 2))
            enemy.update(delta)
        for lotus in self.level.get_lotuses():
            lotus.update(delta)
        for guard in self.level.get_guards():
            guard.update(delta)  # Waldwächter fliegen selbst (ohne Schwerkraft)
        if self.level.boss is not None:
            self.level.boss.update(delta)

        # Apply physics
        self.physics_system.update(delta, self.player)
        for enemy in self.level.get_enemies():
            self.physics_system.update(delta, enemy)

        # Check collisions
        self.collision_system.update(delta)

        # Update camera
        self._adjust_camera_for_touch()
        self.camera.update(delta)

        # Update particle systems
        self.particle_system.update(delta)
        self.enemy_particle_system.update(delta)

        # Check win/lose conditions
        self._check_game_state()

    def _check_game_state(self):
        """Check if the level is complete, the player fell or has no lives left"""
        # Check if player reached goal (oder den Boss besiegt hat - dann gibt es kein Ziel)
        goal = self.level.get_goal_bounds()
        boss = self.level.boss
        if ((goal is not None and self.player.get_bounds().colliderect(goal))
                or (boss is not None and boss.finished)):
            self.level_complete = True
            self.victory = self.current_level >= config.LEVEL_COUNT
            progress = self.game.progress
            # "Level ... unlocked!" nur zeigen, wenn das nächste Level vorher noch zu war
            self.newly_unlocked = (not self.victory and hasattr(progress, "is_unlocked")
                                   and not progress.is_unlocked(self.current_level + 1))
            progress.complete_level(self.current_level)  # schaltet das nächste Level frei
            return

        # Fell into the abyss: lose ONE life and restart the level
        if self.player.get_position().y > config.WINDOW_HEIGHT + 50:
            remaining_lives = self.player.get_lives() - 1
            if remaining_lives > 0:
                self._load_level(remaining_lives, invulnerable=True)
            else:
                self.game.show_game_over(self.current_level)
            return

        # No lives left (hit by enemies) -> Game Over
        if self.player.get_lives() <= 0:
            self.game.show_game_over(self.current_level)

    def render(self, surface):
        """Render the game screen"""
        # Hintergrund mit Wolken (nur im blauen Himmel)
        self.sky.render(surface)

        # Get camera offset (wackelt, wenn der Boss getroffen wird oder explodiert)
        camera_offset = self.camera.get_offset()
        boss = self.level.boss
        if boss is not None:
            camera_offset = boss.shaken(camera_offset)

        # Render level (blocks and goal)
        self.level.render(surface, camera_offset)

        # Enemy particles behind the enemies ("hinter sich")
        self.enemy_particle_system.render(surface, camera_offset)

        # Render enemies
        for enemy in self.level.get_enemies():
            enemy.render(surface, camera_offset)

        # Waldwächter fliegen vor den Schleimen
        for guard in self.level.get_guards():
            guard.render(surface, camera_offset)

        # Verdächtige Lotusse (vor dem Wasser gezeichnet: unten sieht man sie nur durchs Wasser)
        for lotus in self.level.get_lotuses():
            lotus.render(surface, camera_offset)

        if boss is not None:
            boss.render(surface, camera_offset)

        # Render player
        self.player.render(surface, camera_offset)

        if boss is not None:
            boss.render_shots(surface, camera_offset)  # Kugeln vor allem anderen: man muss sie sehen

        # Render particles
        self.particle_system.render(surface, camera_offset)

        # Wasser zuletzt, halb durchsichtig: was darin ist, sieht untergetaucht aus
        self.level.render_water(surface, camera_offset)

        if boss is not None:
            boss.render_flash(surface)  # Lichtblitz beim großen Knall

        # Render UI
        self._render_ui(surface)

    def _render_ui(self, surface):
        """Render UI elements (lives, level, dash energy, messages)"""
        # Render lives and level number
        self._blit_text(surface, self.font, f"Lives: {self.player.get_lives()}", topleft=(10, 10))
        self._blit_text(surface, self.font, f"Level: {self.current_level}/{config.LEVEL_COUNT}", topleft=(10, 40))

        touch = self._touch()
        if touch is not None and touch.active:
            # Knöpfe fürs Smartphone (inkl. Menü-Knopf statt ESC) - auf die ganze Anzeige,
            # auch in die Streifen neben dem Spiel
            touch.render(surface.get_abs_parent())
        else:
            self._blit_text(surface, self.small_font, "ESC: Level select",
                            topright=(config.WINDOW_WIDTH - 10, 10))

        # Render dash energy bar
        bar_x = 10
        bar_y = 70
        bar_width = 200
        bar_height = 20
        energy_percentage = self.player.get_dash_energy() / self.player.get_max_dash_energy()
        filled_width = int(bar_width * energy_percentage)

        # Draw background (dark gray)
        pygame.draw.rect(surface, config.COLOR_DARK_GRAY, (bar_x, bar_y, bar_width, bar_height))

        # Draw energy fill (orange/yellow)
        energy_color = (255, 165, 0)  # Orange
        pygame.draw.rect(surface, energy_color, (bar_x, bar_y, filled_width, bar_height))

        # Draw border (black)
        pygame.draw.rect(surface, config.COLOR_BLACK, (bar_x, bar_y, bar_width, bar_height), 2)

        self._render_boss_bar(surface)

        center = (config.WINDOW_WIDTH // 2, config.WINDOW_HEIGHT // 2)
        if self.level_complete and self.level.boss is not None:
            self._blit_text(surface, self.font, "BOSS DEFEATED!", center=(center[0], center[1] - 40))

        # Render victory screen after the last level
        if self.victory:
            self._blit_text(surface, self.font, "VICTORY! ALL LEVELS COMPLETED!", center=center)

        # Render level complete message
        elif self.level_complete:
            self._blit_text(surface, self.font, f"LEVEL {self.current_level} COMPLETE!", center=center)
            if self.newly_unlocked:
                next_level = self.current_level + 1
                if world_of(next_level) != world_of(self.current_level):
                    unlock = f"WORLD {world_of(next_level)} unlocked!"  # z.B. nach dem Boss: der Wald
                else:
                    unlock = f"Level {next_level} unlocked!"
                self._blit_text(surface, self.font, unlock, center=(center[0], center[1] + 36))

    def _blit_text(self, surface, font, text, **position):
        """Schrift im Spiel: schwarz auf hellem Hintergrund (Welt 1), im dunklen Wald weiß mit
        schwarzem Umriss. Fertige Schriftbilder werden aufgehoben (Text ändert sich selten)."""
        dark = BIOMES[self.level.biome]["dark"]
        key = (id(font), text, dark)
        image = self._text_cache.get(key)
        if image is None:
            if len(self._text_cache) > 64:
                self._text_cache.clear()
            if dark:
                inner = font.render(text, True, config.COLOR_WHITE)
                outline = font.render(text, True, config.COLOR_BLACK)
                image = pygame.Surface((inner.get_width() + 4, inner.get_height() + 4), pygame.SRCALPHA)
                for ox in (0, 2, 4):
                    for oy in (0, 2, 4):
                        image.blit(outline, (ox, oy))
                image.blit(inner, (2, 2))
            else:
                image = font.render(text, True, config.COLOR_BLACK)
            self._text_cache[key] = image
        pad = 2 if dark else 0  # so breit ist der Umriss: die Schrift selbst steht dort, wo sie soll
        rect = pygame.Rect(0, 0, image.get_width() - 2 * pad, image.get_height() - 2 * pad)
        for name, value in position.items():
            setattr(rect, name, value)
        surface.blit(image, (rect.x - pad, rect.y - pad))

    BOSS_BAR_WIDTH = 320

    def _render_boss_bar(self, surface):
        """Boss-Leiste oben in der Mitte: ein Stück pro Treffer, der noch fehlt"""
        boss = self.level.boss
        if boss is None or not boss.active or boss.finished:
            return
        width, height = self.BOSS_BAR_WIDTH, 18
        x, y = (config.WINDOW_WIDTH - width) // 2, 30
        self._blit_text(surface, self.small_font, "BOSS", midbottom=(config.WINDOW_WIDTH // 2, y - 2))
        pygame.draw.rect(surface, config.COLOR_DARK_GRAY, (x, y, width, height))
        filled = int(width * max(0, boss.health) / boss.max_health)
        pygame.draw.rect(surface, (255, 0, 85), (x, y, filled, height))
        pygame.draw.rect(surface, (255, 120, 160), (x, y, filled, 4))  # Glanz oben
        for i in range(1, boss.max_health):  # Striche zwischen den Treffern
            sx = x + width * i // boss.max_health
            pygame.draw.line(surface, config.COLOR_BLACK, (sx, y), (sx, y + height - 1))
        pygame.draw.rect(surface, config.COLOR_BLACK, (x, y, width, height), 2)
