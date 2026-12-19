"""
Main game screen
Ported from GameScreen.java

Pause: P, ESC oder der Pixel-Knopf oben rechts (auch mit dem Finger) öffnen das Pause-Menü
(screens/pause_menu.py). Die Anzeige (Herzen, Leisten) zeichnet screens/hud.py.
Trifft ein Wüstenschleim, steht die Spielwelt ein paar Sekunden schief (systems/screen_spin.py) -
die Anzeige bleibt gerade.
Rammt der Stein ein Power-up INVINCIBLE (entities/power_up.py), läuft invincible.wav statt der
Level-Musik - so lange ist er unschlagbar, danach kommt die Level-Musik wieder.
Level FINAL (Welt 7, entities/corruptor.py): erst ist es still, sobald THE CORRUPTOR erscheint läuft
final.wav, die Welt wird schwarz-lila (world/corruption.py) - und nach dem Sieg wird der Bildschirm
dunkler und es steht da: VICTORY! Der Endboss führt auch die Kamera wie im Kino: Kinobalken oben und
unten, Zoom auf ihn, Kippen und Drehen (systems/screen_spin.py), Zeitlupe, große Titel - und er reißt
die Welt in andere Biome (dann gibt es hier den Hintergrund des neuen Bioms).

Custom Levels (screens/custom_screens.py) und der Test im Level-Maker spielen auch hier: mit dem
Level (layout) und seinem Namen (title) - "game" ist dann ein Stellvertreter, der weiß, wohin es danach geht.
"""
import math
import os
import pygame
from screens.base_screen import BaseScreen
from screens.hud import Hud
from screens.pause_menu import PauseMenu
from screens.ui import (Button, Sparks, draw_text, draw_popped_text, draw_icon, fit_scale, pop_scale,
                        COLOR_HIGHLIGHT, GLOW_GOLD)
from world.level import Level
from world.camera import Camera
from systems.physics_system import PhysicsSystem
from systems.collision_system import CollisionSystem
from systems.input_system import InputSystem
from systems.screen_spin import ScreenSpin
from sprite_manager import SpriteManager
from particle_system import ParticleSystem
from world.sky import Sky
from world.biome import world_of, BIOMES
from world.corruption import Corruption
import config
import settings
import sound_effects
from entities import slimer_minion


POD_MISSED = "THE ESCAPE POD LEFT WITHOUT YOU"  # Game Over: die Rettungskapsel ist ohne den Stein weg
POD_ALERT = 20.0  # s: so lange vor dem Abflug blinkt die Raumstation rot (Alarm)
POD_BEEPS = 10  # s: ab da piept es jede Sekunde


class GameScreen(BaseScreen):
    """Main gameplay screen"""

    LEVEL_COMPLETE_DELAY = 2.0  # Sekunden "LEVEL COMPLETE", dann Levelauswahl
    VICTORY_DELAY = 3.0  # nach dem letzten Level etwas länger
    FINALE_DELAY = 8.0  # nach dem Endboss (Level FINAL) noch länger: VICTORY! auf dunklem Bildschirm
    FINALE_DARK = 1.5  # s: so lange wird der Bildschirm dunkler ...
    FINALE_DARKNESS = 175  # ... bis er so dunkel ist (0-255)
    CINEMA_BARS = 62  # px: so hoch sind die Kinobalken oben und unten (Endboss in großen Momenten)

    def __init__(self, game, level_number, layout=None, title=None):
        super().__init__(game)
        self.layout = layout  # LevelLayout zum Testen aus dem Editor (sonst Datei bzw. erzeugtes Level)
        # Belohnungen (Skins, Dash-Spuren für besiegte Bosse) gibt es nur in den normalen Leveln -
        # nicht in Custom Levels und nicht beim Testen in einem Editor (dann ist layout gesetzt)
        self.rewards = layout is None
        self.title = title  # Name eines Custom Levels (oben links statt "LEVEL 3")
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
        self.sprite_manager = SpriteManager()
        self.sky = None  # Hintergrund mit ziehenden Wolken
        self.transition_timer = 0  # Timer for level transition
        self.hud = Hud()  # Herzen, Level, Ausdauer- und Boss-Leiste
        self.pause_menu = PauseMenu(self)
        self.pause_button = Button("", (config.WINDOW_WIDTH - 36, 36), size=(48, 48), scale=3, icon_name="pause")
        self.ui_sparks = Sparks()  # Funken des Pause-Knopfs (laufen auch in der Pause)
        self.spin = ScreenSpin()  # schiefer Bildschirm nach einem Treffer vom Wüstenschleim
        self.power_music = False  # läuft gerade invincible.wav? (dann ist der Stein unschlagbar)
        self.boss_music = None  # Level FINAL: welche Musik der Endboss gerade will ("silent" / "final")
        self._black = None  # Endboss besiegt: schwarzes Bild über der Welt
        self.corruption = None  # Level FINAL: die schwarz-lila Welt (world/corruption.py)
        self._dark = None
        # Rettungskapsel (entities/escape_pod.py) statt des Ziels: Countdown bis zum Abflug
        self.pod = None
        self.pod_time = 0.0  # s bis die Kapsel wegfliegt (fängt bei jedem Neustart neu an)
        self._pod_second = None  # (piepen: einmal pro Sekunde)
        self._pod_over = False
        self._pod_event = 0.0  # s seit sie die Tür schließt (für die Meldung)
        self._red = None  # Alarm: rotes Blinken

    def show(self):
        """Initialize the game screen"""
        self._load_level(config.PLAYER_MAX_LIVES)
        # Hintergrund der Welt des Levels (im Wald: Wald mit fallenden Blättern) - im Editor kann
        # ein Level auch das Aussehen einer anderen Welt haben
        self.sky = Sky.shared(biome=self.level.biome)
        if getattr(self.level.boss, "BIOME_TOUR", False):
            # Der Endboss wechselt mitten im Kampf die Biome: alle Hintergründe schon jetzt bauen
            # (sonst ruckelt es beim Wechsel)
            for biome in range(len(BIOMES)):
                Sky.shared(biome=biome)

    def _load_level(self, lives, invulnerable=False):
        """(Re)build the level. On respawn the remaining lives are carried over."""
        sound_effects.stop_all()  # (neu gestartet: keine Töne vom letzten Versuch mehr)
        self.level = Level(self.current_level, self.layout)
        self.player = self.level.get_player()
        self.pod = self.level.escape_pod  # Rettungskapsel: der Countdown beginnt (neu)
        self.pod_time = config.ESCAPE_POD_TIME
        self._pod_second = None
        self._pod_event = 0.0
        self.player.lives = lives
        self.spin.stop()  # (neu gestartet: wieder gerade)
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
        self.level.particle_system = self.particle_system  # (Brocken, wenn ein Block zerbricht)
        self.player.set_particle_system(self.particle_system)
        for enemy in self.level.get_enemies():
            enemy.set_particle_system(self.enemy_particle_system)
        for lotus in self.level.get_lotuses():
            lotus.set_particle_system(self.particle_system)
        for guard in self.level.get_guards():
            guard.set_particle_system(self.enemy_particle_system)  # Blätter hinter den Gegnern
        for slider in self.level.get_sliders():
            slider.set_particle_system(self.particle_system)  # Brocken und Spritzer vor allem
        for power_up in self.level.get_power_ups():
            power_up.set_particle_system(self.particle_system)  # Glitzer
        for shooter in self.level.get_shooters():
            shooter.set_particle_system(self.particle_system)  # Mündungsfeuer, zerplatzte Kugeln
        sound_effects.preload(sound_effects.GAME_SOUNDS)  # (dann kommen die Töne pünktlich)
        if self.pod is not None:
            self.pod.set_particle_system(self.particle_system)  # Dampf, Rauch, Feuer
            sound_effects.preload(["pod_beep", "pod_launch"])
        if self.level.boss is not None:
            self.level.boss.set_particle_system(self.particle_system, self.enemy_particle_system)

        # Musik: im Level mit Boss (oder Rettungskapsel) die Boss-Musik (läuft beim Neustart nach einem
        # Absturz einfach weiter)
        self.power_music = False
        self._play_level_music()

        # Initialize camera (sofort beim Spieler, auch wenn er weit rechts startet)
        self.camera = Camera(self.player, self.level.pixel_width)
        self._camera_offset_x = self.camera.offset_x  # Abstand ohne Touch-Knöpfe
        self._adjust_camera_for_touch()
        self.camera.snap_to_target()
        self._listen()  # (Töne im Level: so weit weg vom Bild)

    def _play_level_music(self):
        music = getattr(self.level.boss, "music", None)
        if music is not None:  # Level FINAL: erst Stille, dann final.wav (entities/corruptor.py)
            self.boss_music = music
            play_final_music = getattr(self.game, "play_final_music", None)
            if play_final_music is not None:
                play_final_music(music == "final")
            return
        play_level_music = getattr(self.game, "play_level_music", None)
        if play_level_music is not None:  # (Rettungskapsel: der Countdown läuft - Boss-Musik)
            play_level_music(self.level.boss is not None or self.pod is not None, self.level.biome)

    def _update_power_music(self):
        """Power-up eingesammelt: invincible.wav (von vorne) - ist die Kraft vorbei: wieder die Level-Musik"""
        player = self.player
        if player.new_power_up:
            player.new_power_up = False
            play = getattr(self.game, "play_invincible_music", None)
            if play is not None:
                play()
            self.power_music = True
        elif self.power_music and not player.is_invincible():
            self.power_music = False
            self._play_level_music()

    def _touch(self):
        """Touch-Knöpfe des Spiels (fehlen z.B. beim Testen im Level-Editor)"""
        return getattr(self.game, "touch", None)

    def _adjust_camera_for_touch(self):
        """Liegen Touch-Knöpfe auf dem Spielfeld, den Stein weiter zur Mitte rücken (nicht unter den Daumen)"""
        touch = self._touch()
        offset = touch.camera_offset_x() if touch is not None and touch.active else None
        self.camera.offset_x = self._camera_offset_x if offset is None else max(self._camera_offset_x, offset)

    def handle_event(self, event):
        """P / ESC / Pause-Knopf -> Pause-Menü (beim Testen im Editor: ESC = zurück in den Editor)"""
        if self.pause_menu.is_open:
            self.pause_menu.handle_event(event)
            return
        if event.type == pygame.KEYDOWN:
            if settings.current().is_key(event.key, "pause"):  # P (SETTINGS)
                self.pause()
            elif event.key == pygame.K_ESCAPE:
                if getattr(self.game, "ESC_LEAVES_LEVEL", False):
                    self.leave_level()
                else:
                    self.pause()
        elif event.type == pygame.MOUSEMOTION:
            self.pause_button.focused = self.pause_button.contains(event.pos)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.pause_button.contains(event.pos):
                self.pause()
        elif event.type == pygame.FINGERDOWN:
            # Finger: Position ist ein Bruchteil der ganzen Anzeige (mit den Streifen neben dem Spiel)
            touch = self._touch()
            if touch is not None:
                pos = (event.x * touch.width - touch.side, event.y * touch.height)
                if self.pause_button.contains(pos):
                    self.pause()

    def pause(self):
        """Pause-Menü öffnen (nicht mehr, wenn das Level schon geschafft ist)"""
        if self.level_complete or self.pause_menu.is_open:
            return
        self.pause_button.press(self.ui_sparks)
        touch = self._touch()
        if touch is not None:
            touch.reset()  # gehaltene Touch-Knöpfe loslassen
        self.pause_menu.open()

    def restart_level(self):
        """Aus dem Pause-Menü: Level von vorne, mit allen Leben"""
        self._load_level(config.PLAYER_MAX_LIVES)
        self.hud = Hud()

    def leave_level(self):
        """Zurück zur Levelauswahl (beim Testen im Editor: zurück in den Editor)"""
        self.game.show_level_select(self.current_level)

    def update(self, delta):
        """Update game logic"""
        self.pause_button.update(delta)
        self.ui_sparks.update(delta)
        sound_effects.set_paused(self.pause_menu.is_open)  # in der Pause halten die Soundeffekte an
        if self.pause_menu.is_open:
            self.pause_menu.update(delta)  # das Spiel steht still
            return
        if self.level.boss is not None and not self.level_complete:
            delta *= getattr(self.level.boss, "time_scale", 1.0)  # Zeitlupe (Endboss: der letzte Treffer)

        # Wolken ziehen immer weiter (auch bei "LEVEL COMPLETE") - ein schiefer Bildschirm dreht sich zurück
        self.sky.update(delta)
        self.spin.update(delta)
        self.hud.update(delta, self.player, self.level.boss)

        # Handle level transition
        if self.level_complete:
            self.transition_timer += delta
            delay = self.VICTORY_DELAY if self.victory else self.LEVEL_COMPLETE_DELAY
            if self._finale():
                delay = self.FINALE_DELAY
            if self.transition_timer >= delay:
                next_level = min(self.current_level + 1, config.LEVEL_COUNT)
                self.game.show_level_select(next_level)
            return
        if self.pod is not None and not self.pod.waiting:  # die Rettungskapsel fliegt weg
            self._update_pod_launch(delta)
            return

        # Handle input (in der Filmszene des Endbosses steht der Stein still)
        if getattr(self.level.boss, "holds_player", False):
            self._hold_player()
        else:
            self.input_system.update(delta)

        # Steckt der Stein im Wasser? (dann ist er langsamer und kann schwimmen)
        player = self.player
        # (Raumstation: überall Physik wie im Wasser, im echten Wasser noch langsamer)
        player.set_in_water(self.level.is_water_at_point(player.position.x + player.width / 2,
                                                          player.position.y + player.height / 2),
                            self.level.space)

        # Update player
        self.player.update(delta)

        self.level.frame += 1  # (neues Bild: systems/enemy_bodies.py merkt sich die Gegner neu)

        # Update enemies (das Gehirn der Schleime bekommt jedes Bild neue Denkzeit).
        # Gegner weit weg vom Bild, die gerade nichts tun, schlafen (werden nicht berechnet)
        self._wake_or_sleep()
        if self.level.slime_brain is not None:
            self.level.slime_brain.new_frame()
        # Raumstation (Welt 6): Die Zeit der Schleime läuft halb so schnell - sie laufen und springen
        # wie sonst (dieselben Bahnen, ihr Gehirn plant richtig), nur langsamer, wie im Wasser
        enemy_delta = delta * config.WATER_SPEED_FACTOR if self.level.space else delta
        for enemy in self.level.get_awake_enemies():
            # auch die Schleime sind im Wasser langsamer und schwimmen
            enemy.set_in_water(self.level.is_water_at_point(enemy.position.x + enemy.width / 2,
                                                             enemy.position.y + enemy.height / 2))
            enemy.update(enemy_delta)
        for lotus in self.level.get_lotuses():
            lotus.update(delta)
        for guard in self.level.get_awake_guards():
            guard.update(delta)  # Waldwächter fliegen selbst (ohne Schwerkraft)
        for slider in self.level.get_sliders():
            slider.update(delta)  # Gleitsteine schieben die Schleime vor der Physik
        for shooter in self.level.get_shooters():
            shooter.update(enemy_delta, player)  # zielt und schießt (Raumstation: langsamer)
        slimer_minion.update_shots(self.level, enemy_delta, self.particle_system)  # Kugeln der Minions (genauso)
        for power_up in self.level.get_power_ups():
            power_up.update(delta, self.player)  # läuft vor dem Stein davon
            for slider in self.level.get_sliders():
                power_up.push_out_of(slider.get_hitbox())  # Gleitsteine schieben ihn
        self.level.remove_dead_enemies()  # (zerquetschte Schleime)
        if self.level.boss is not None:
            self._update_boss(delta)
            if getattr(self.level.boss, "music", None) not in (None, self.boss_music) and not self.power_music:
                self._play_level_music()  # THE CORRUPTOR ist erschienen: final.wav

        # Apply physics
        self.physics_system.update(delta, self.player)
        for enemy in self.level.get_awake_enemies():
            self.physics_system.update(enemy_delta, enemy)

        # Check collisions
        self.collision_system.update(delta)
        if self.player.dizzy_hit:  # ein Wüstenschleim hat getroffen: der Bildschirm kippt
            self.player.dizzy_hit = False
            self.spin.start()
            sound_effects.play("dizzy", volume=0.5)
        self._update_power_music()

        # Update camera
        self._adjust_camera_for_touch()
        self.camera.update(delta)
        self._listen()

        # Update particle systems
        self.particle_system.update(delta)
        self.enemy_particle_system.update(delta)

        # Rettungskapsel: Countdown - ist der Stein an der Tür, steigt er ein
        if self.pod is not None:
            self._update_pod(delta)
            if not self.pod.waiting:
                return

        # Check win/lose conditions
        self._check_game_state()

    def _update_boss(self, delta):
        """Boss bewegen - und hören: Kampfbeginn, neue Kugeln, Tore, Schockwellen, Herzen, Regen
        (jeder Boss sagt in SHOT_SOUND / LIST_SOUNDS / ALERT_SOUND, wie das bei ihm klingt)"""
        boss = self.level.boss
        lists = {"shots": getattr(boss, "SHOT_SOUND", None)}
        lists.update(getattr(boss, "LIST_SOUNDS", {}))
        known = {name: {id(item) for item in getattr(boss, name, ())} for name in lists}
        was_active = boss.active
        boss.update(delta)
        c = boss.center()
        if boss.active and not was_active and getattr(boss, "ALERT_SOUND", None):
            sound_effects.play(boss.ALERT_SOUND, volume=0.6)
        for name, sound in lists.items():
            if sound and any(id(item) not in known[name] for item in getattr(boss, name, ())):
                sound_effects.play_at(sound, c.x, c.y, volume=0.4 if name != "shots" else 0.3, limit=2)

    def _listen(self):
        """Soundeffekte im Level: so weit weg vom Bild ist ein Ton (sound_effects.play_at)"""
        sound_effects.listen_at(self.camera.position.x + config.WINDOW_WIDTH / 2,
                                self.camera.position.y + config.WINDOW_HEIGHT / 2)

    def _update_pod(self, delta):
        """Rettungskapsel: Countdown (die letzten Sekunden piepen), einsteigen - oder sie fliegt weg"""
        self.pod_time = max(0.0, self.pod_time - delta)
        self.pod.update(delta, self.pod_time)
        second = math.ceil(self.pod_time)
        if 0 < second <= POD_BEEPS and second != self._pod_second:
            sound_effects.play("pod_beep", volume=0.45 + 0.05 * (POD_BEEPS - second))
        self._pod_second = second
        if self.player.get_lives() > 0 and self.player.get_bounds().colliderect(self.pod.door_rect()):
            self.pod.board()  # eingestiegen: Tür zu und los
            self.player.velocity.update(0, 0)
        elif self.pod_time <= 0:
            self.pod.leave()  # zu spät: sie fliegt ohne den Stein

    def _update_pod_launch(self, delta):
        """Die Kapsel schließt die Tür und fliegt weg - mit dem Stein: geschafft, ohne ihn: GAME OVER"""
        self._pod_event += delta
        self.pod.update(delta, self.pod_time)
        self.particle_system.update(delta)
        self.enemy_particle_system.update(delta)
        self.camera.update(delta)
        if self.pod.done and not self._pod_over:
            self._pod_over = True
            if self.pod.boarded:
                self._complete_level()
            else:
                self._count_death()
                self.game.show_game_over(self.current_level, reason=POD_MISSED)

    def _wake_or_sleep(self):
        """Welche Gegner werden in diesem Bild berechnet? Weit außerhalb des Bildes
        (config.ENEMY_SLEEP_MARGIN) schlafen die, die gerade nichts tun: ein Schleim, der nicht
        verfolgt und ruhig auf dem Boden steht, ein Waldwächter an seinem Platz. Man sieht es nicht -
        sie hüpfen bzw. schweben nur, wo es keiner sieht. Wach wird, wer dem Bild nahe kommt, wer
        verfolgt, fällt, schwimmt oder von einem Gleitstein geschoben wurde."""
        level = self.level
        left = self.camera.position.x - config.ENEMY_SLEEP_MARGIN
        right = self.camera.position.x + config.WINDOW_WIDTH + config.ENEMY_SLEEP_MARGIN
        awake = []
        for enemy in level.get_enemies():
            if enemy.is_dead:
                continue
            spot = (enemy.position.x, enemy.position.y)
            if (left < enemy.position.x + enemy.width and enemy.position.x < right) or enemy.is_chasing \
                    or not enemy.is_grounded or enemy.in_water or enemy.squeeze_rect is not None \
                    or (enemy.sleep_spot is not None and enemy.sleep_spot != spot):  # (geschoben)
                enemy.sleep_spot = None
                awake.append(enemy)
            elif enemy.sleep_spot is None:
                enemy.sleep_spot = spot  # schläft ein
        level.awake_enemies = awake
        # Waldwächter schlafen erst, wenn sie an ihrem Platz angekommen sind
        level.awake_guards = [guard for guard in level.get_guards()
                              if guard.state != "home" or left < guard.center.x < right
                              or guard.center.distance_to(guard.home) > 1.0]

    def _check_game_state(self):
        """Check if the level is complete, the player fell or has no lives left"""
        # Check if player reached goal (oder den Boss besiegt hat - dann gibt es kein Ziel; mit
        # Rettungskapsel ist geschafft, wenn sie mit dem Stein weggeflogen ist, siehe _update_pod_launch)
        goal = self.level.get_goal_bounds() if self.pod is None else None
        boss = self.level.boss
        if ((goal is not None and self.player.get_bounds().colliderect(goal))
                or (boss is not None and boss.finished)):
            self._complete_level()
            return

        # Fell into the abyss: lose ONE life and restart the level
        if self.player.get_position().y > config.WINDOW_HEIGHT + 50:
            self._count_death()
            remaining_lives = self.player.get_lives() - 1
            if remaining_lives > 0:
                self._load_level(remaining_lives, invulnerable=True)
                sound_effects.play("hurt", volume=0.6)  # (nach dem Neustart - der hält alle Töne an)
            else:
                self.game.show_game_over(self.current_level)
            return

        # No lives left (hit by enemies) -> Game Over
        if self.player.get_lives() <= 0:
            self._count_death()
            self.game.show_game_over(self.current_level)

    def _complete_level(self):
        """Geschafft: Ziel erreicht, Boss besiegt oder mit der Rettungskapsel entkommen"""
        boss = self.level.boss
        self.level_complete = True
        sound_effects.play("level_complete", volume=0.7)  # Fanfare
        self.victory = self.current_level >= config.LEVEL_COUNT
        progress = self.game.progress
        # "Level ... unlocked!" nur zeigen, wenn das nächste Level vorher noch zu war
        self.newly_unlocked = (not self.victory and hasattr(progress, "is_unlocked")
                               and not progress.is_unlocked(self.current_level + 1))
        progress.complete_level(self.current_level)  # schaltet das nächste Level frei
        defeat_boss = getattr(progress, "defeat_boss", None)
        if boss is not None and boss.finished and defeat_boss is not None and self.rewards:
            defeat_boss(boss.ID)  # schaltet Skins und Dash-Spuren frei (skins.py)

    def _hold_player(self):
        """Filmszene: keine Tasten - ein Dash hört auf, der Stein bleibt stehen (fällt aber weiter)"""
        player = self.player
        player.stop_ram_if_active()
        player.cancel_dash_continuation()
        player.stop_horizontal_movement()

    def _render_alert(self, surface, camera_offset, t, duration):
        """"!" über dem Stein: ploppt auf, wippt - und schrumpft am Ende wieder weg"""
        size = pop_scale(t, 0.3)
        left = duration - t
        if left < ALERT_OUT:
            size *= max(0.0, left / ALERT_OUT)
        if size < 0.05:
            return
        image = alert_image()
        if image is None:
            return
        if abs(size - 1.0) > 0.01:
            image = pygame.transform.scale(image, (max(1, int(image.get_width() * size)),
                                                   max(1, int(image.get_height() * size))))
        player = self.player
        x = player.position.x + player.width / 2 - camera_offset[0]
        bottom = player.position.y - camera_offset[1] - 6 + math.sin(t * 7) * 2
        surface.blit(image, image.get_rect(midbottom=(int(x), int(bottom))))

    def _count_death(self):
        """Gestorben (in den Abgrund gefallen oder Game Over): zählt für den Skin FAILURE (skins.py) -
        nur in den normalen Leveln, wie alle Belohnungen"""
        add_death = getattr(self.game.progress, "add_death", None)
        if self.rewards and add_death is not None:
            add_death()

    def render(self, surface):
        """Render the game screen: die Spielwelt (schief, wenn ein Wüstenschleim getroffen hat), darüber
        die Anzeige - die bleibt immer gerade"""
        boss = self.level.boss
        roll, zoom, focus = getattr(boss, "camera_roll", 0.0), getattr(boss, "camera_zoom", 1.0), None
        if zoom > 1.001:  # Kino-Kamera: näher ran an den Endboss
            fx, fy = boss.camera_focus
            ox, oy = self.camera.get_offset()
            focus = (fx - ox, fy - oy)
        self.spin.render(surface, self._render_world, roll=roll, zoom=zoom, focus=focus)
        if boss is not None:
            boss.render_flash(surface)  # Lichtblitz beim großen Knall (über den ganzen Bildschirm)
            self._render_cinema(surface, boss)
        self._render_ui(surface)
        if boss is not None:
            self._render_caption(surface, boss)

    def _render_cinema(self, surface, boss):
        """Kinobalken oben und unten (der Endboss in großen Momenten)"""
        bars = int(self.CINEMA_BARS * getattr(boss, "letterbox", 0.0))
        if bars <= 0:
            return
        surface.fill((0, 0, 0), (0, 0, surface.get_width(), bars))
        surface.fill((0, 0, 0), (0, surface.get_height() - bars, surface.get_width(), bars))

    def _render_caption(self, surface, boss):
        """Großer Titel (der Endboss: sein Name, PHASE 2, das neue Biom)"""
        caption = getattr(boss, "caption", None)
        if not caption or caption["time"] >= caption["duration"]:
            return
        cx = config.WINDOW_WIDTH // 2
        y = caption.get("y", 150)
        scale = fit_scale(caption["text"], config.WINDOW_WIDTH - 60, caption.get("scale", 7))
        draw_popped_text(surface, caption["text"], (cx, y), scale, caption["color"], caption["glow"], caption["time"])
        if caption.get("sub") and caption["time"] > 0.35:
            sub_scale = fit_scale(caption["sub"], config.WINDOW_WIDTH - 60, 3)
            draw_popped_text(surface, caption["sub"], (cx, y + 8 * scale), sub_scale, (255, 255, 255),
                             caption["glow"], caption["time"] - 0.35)

    def _render_world(self, surface):
        """Himmel, Level, Figuren, Partikel und Wasser"""
        if self.sky.biome != self.level.biome:  # der Endboss hat die Welt in ein anderes Biom gerissen
            self.sky = Sky.shared(biome=self.level.biome)
        # Hintergrund mit Wolken (nur im blauen Himmel)
        self.sky.render(surface)

        # Get camera offset (wackelt, wenn der Boss getroffen wird oder explodiert)
        camera_offset = self.camera.get_offset()
        boss = self.level.boss
        if boss is not None:
            camera_offset = boss.shaken(camera_offset)

        # Render level (blocks and goal)
        self.level.render(surface, camera_offset)

        # Level FINAL: THE CORRUPTOR hat Himmel und Blöcke infiziert (schwarz-lila)
        amount = getattr(boss, "corruption", 0.0)
        if amount > 0:
            if self.corruption is None:
                self.corruption = Corruption()
            self.corruption.render(surface, amount, camera_offset, self.level, boss.time,
                                   getattr(boss, "corruption_pulse", 0.0), fire=getattr(boss, "fire", 0.0),
                                   floor=getattr(boss, "ground_y", None))  # (mit lila Feuer im Hintergrund)

        # Endboss besiegt: die Welt wird schwarz (er, THE CUBE, der Stein und die Partikel nicht)
        blackout = getattr(boss, "blackout", 0.0)
        if blackout > 0.001:
            if self._black is None or self._black.get_size() != surface.get_size():
                self._black = pygame.Surface(surface.get_size())
                self._black.fill((0, 0, 0))
            self._black.set_alpha(int(255 * min(1.0, blackout)))
            surface.blit(self._black, (0, 0))

        # Enemy particles behind the enemies ("hinter sich")
        self.enemy_particle_system.render(surface, camera_offset)

        # Render enemies (nur die im Bild - die anderen sieht man ja nicht)
        view_left, view_right = camera_offset[0] - 64, camera_offset[0] + surface.get_width() + 64
        for enemy in self.level.get_enemies():
            if view_left < enemy.position.x + enemy.width and enemy.position.x < view_right:
                enemy.render(surface, camera_offset)

        # Gleitsteine vor den Schleimen (sie schieben sie ja vor sich her)
        for slider in self.level.get_sliders():
            slider.render(surface, camera_offset)

        # Waldwächter fliegen vor den Schleimen
        for guard in self.level.get_guards():
            guard.render(surface, camera_offset)

        # Verdächtige Lotusse (vor dem Wasser gezeichnet: unten sieht man sie nur durchs Wasser)
        for lotus in self.level.get_lotuses():
            lotus.render(surface, camera_offset)

        # Power-ups (leuchten)
        for power_up in self.level.get_power_ups():
            power_up.render(surface, camera_offset)

        if boss is not None:
            boss.render(surface, camera_offset)

        # Render player (in der Rettungskapsel sieht man ihn nicht mehr)
        if self.pod is None or not self.pod.boarded:
            self.player.render(surface, camera_offset)

        alert = getattr(boss, "player_alert", None)
        if alert is not None:  # der Stein hat Lord Slimer bemerkt: "!" über ihm
            self._render_alert(surface, camera_offset, alert, boss.ALERT_TIME)

        if boss is not None:
            boss.render_shots(surface, camera_offset)  # Kugeln vor allem anderen: man muss sie sehen
        for shooter in self.level.get_shooters():
            shooter.render_shots(surface, camera_offset)  # (genauso)
        slimer_minion.render_shots(self.level, surface, camera_offset)  # (die Kugeln der Minions auch)

        # Render particles
        self.particle_system.render(surface, camera_offset)

        # Wasser zuletzt, halb durchsichtig: was darin ist, sieht untergetaucht aus
        self.level.render_water(surface, camera_offset)

        # Level FINAL: lila Glut ganz vorne (vor allem - die hintere ist in Corruption.render)
        if amount > 0 and self.corruption is not None:
            self.corruption.render_front(surface, amount * (1.0 - min(1.0, blackout)), camera_offset, boss.time,
                                         getattr(boss, "corruption_pulse", 0.0))

        # Rettungskapsel: die letzten Sekunden blinkt die Raumstation rot (Alarm)
        if self.pod is not None and self.pod.waiting and self.pod_time < POD_ALERT:
            if self._red is None or self._red.get_size() != surface.get_size():
                self._red = pygame.Surface(surface.get_size())
                self._red.fill((255, 0, 24))
            k = (1 - self.pod_time / POD_ALERT) * (0.5 + 0.5 * math.sin(self.pod.time * 7))
            self._red.set_alpha(int(10 + 50 * k))
            surface.blit(self._red, (0, 0))

    def _render_ui(self, surface):
        """Anzeige: Herzen, Level, Ausdauer, Boss-Leiste, Pause-Knopf und Meldungen"""
        self.hud.render(surface, self.title if self.title is not None else self.current_level)
        if self.pod is not None and not self.level_complete:
            self._render_pod_hud(surface)

        touch = self._touch()
        if touch is not None and touch.active and not self.pause_menu.is_open:
            # Knöpfe fürs Smartphone - auf die ganze Anzeige, auch in die Streifen neben dem Spiel
            touch.render(surface.get_abs_parent())

        if not self.level_complete:
            self.pause_button.render(surface)
            if not self.uses_touch():
                draw_text(surface, "P", (self.pause_button.rect.centerx, self.pause_button.rect.bottom + 20), 2,
                          (230, 230, 240))
        self.ui_sparks.render(surface)

        self._render_messages(surface)
        if self.pause_menu.is_open:
            self.pause_menu.render(surface)

    def _render_pod_hud(self, surface):
        """Rettungskapsel: oben der Countdown (unter 30 s gelb, unter 10 s rot und blinkend), am Rand
        ein Pfeil zur Kapsel, wenn man sie nicht sieht - fliegt sie weg: LIFT OFF! / TOO LATE!"""
        pod = self.pod
        cx = config.WINDOW_WIDTH // 2
        if not pod.waiting:
            if pod.boarded:
                draw_popped_text(surface, "LIFT OFF!", (cx, 150), 6, COLOR_HIGHLIGHT, GLOW_GOLD, self._pod_event)
            else:
                draw_popped_text(surface, "TOO LATE!", (cx, 150), 6, (255, 60, 50), (255, 0, 13), self._pod_event)
            return
        left = self.pod_time
        seconds = int(math.ceil(left))
        if left < POD_BEEPS:
            color, glow = (255, 60, 50), (255, 0, 13)
            strength = 0.6 + 0.4 * math.sin(pod.time * 12)
        elif left < 30:
            color, glow, strength = (255, 194, 14), GLOW_GOLD, 0.6
        else:
            color, glow, strength = (255, 255, 255), (60, 150, 255), 0.5
        draw_text(surface, "ESCAPE POD", (cx, 22), 2, (190, 215, 255))
        draw_text(surface, f"{seconds // 60}:{seconds % 60:02d}", (cx, 54), 5, color, glow, strength)
        # Pfeil zur Kapsel, wenn sie nicht im Bild ist
        offset = self.camera.get_offset()
        rect = pod.rect.move(-offset[0], -offset[1])
        width, height = surface.get_size()
        if rect.right < 0 or rect.left > width:
            right = rect.left > width
            y = max(130, min(height - 70, rect.centery))
            bob = math.sin(pod.time * 6) * 4
            x = width - 26 + bob if right else 26 - bob
            draw_icon(surface, "arrow_right", (x, y), 3, flip=not right)
            draw_text(surface, "POD", (x - 38 if right else x + 38, y), 2, (190, 215, 255))

    def _finale(self):
        """Endboss besiegt (Level FINAL)? Dann wird der Bildschirm dunkler und es steht da: VICTORY!"""
        return self.level_complete and getattr(self.level.boss, "FINALE", False) and self.level.boss.finished

    def _render_messages(self, surface):
        """Meldungen in der Mitte (ploppen auf): Boss besiegt, Level geschafft, Sieg"""
        if not self.level_complete:
            return
        t = self.transition_timer
        cx, cy = config.WINDOW_WIDTH // 2, config.WINDOW_HEIGHT // 2
        lines = []
        if self._finale():
            if self._dark is None or self._dark.get_size() != surface.get_size():
                self._dark = pygame.Surface(surface.get_size())
                self._dark.fill((0, 0, 0))
            self._dark.set_alpha(int(self.FINALE_DARKNESS * min(1.0, t / self.FINALE_DARK)))
            surface.blit(self._dark, (0, 0))
            if t > self.FINALE_DARK * 0.6:
                draw_popped_text(surface, "VICTORY!", (cx, cy), fit_scale("VICTORY!", config.WINDOW_WIDTH - 40, 9),
                                 COLOR_HIGHLIGHT, GLOW_GOLD, t - self.FINALE_DARK * 0.6)
            return
        if self.level.boss is not None:
            lines.append((f"{self.level.boss.NAME} DEFEATED!", -56, 4, self.level.boss.BAR_COLORS[1],
                          self.level.boss.BAR_COLORS[0]))
        if self.title is not None:  # Custom Level
            lines.append(("LEVEL COMPLETE!", 0, 5, COLOR_HIGHLIGHT, GLOW_GOLD))
        elif self.victory:
            lines.append(("VICTORY!", 0, 7, COLOR_HIGHLIGHT, GLOW_GOLD))
            lines.append(("ALL LEVELS COMPLETED!", 62, 3, (255, 255, 255), GLOW_GOLD))
        else:
            lines.append((f"LEVEL {self.current_level} COMPLETE!", 0, 5, COLOR_HIGHLIGHT, GLOW_GOLD))
            if self.newly_unlocked:
                next_level = self.current_level + 1
                if world_of(next_level) != world_of(self.current_level):
                    unlock = f"WORLD {world_of(next_level)} UNLOCKED!"  # z.B. nach dem Boss: der Wald
                else:
                    unlock = f"LEVEL {next_level} UNLOCKED!"
                lines.append((unlock, 54, 3, (255, 255, 255), (0, 230, 70)))
        for i, (text, dy, scale, color, glow) in enumerate(lines):
            scale = fit_scale(text, config.WINDOW_WIDTH - 40, scale)
            appear = t - i * 0.18  # nacheinander
            if appear > 0:
                draw_popped_text(surface, text, (cx, cy + dy), scale, color, glow, appear)


ALERT_OUT = 0.18  # s: so lange schrumpft das "!" am Ende weg
ALERT_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "exclamation.png")
ALERT_PIXEL = 3  # ein Pixel von Martins !.png (14 x 14) = 3 x 3 Bildschirm-Pixel
_alert = []


def alert_image():
    """Das "!" über dem Stein: Martins !.png (assets/exclamation.png), scharf vergrößert und ohne den
    leeren Rand - None, wenn es die Datei nicht gibt"""
    if not _alert:
        image = None
        try:
            source = pygame.image.load(ALERT_FILE).convert_alpha()
            source = source.subsurface(source.get_bounding_rect()).copy()
            image = pygame.transform.scale(source, (source.get_width() * ALERT_PIXEL,
                                                    source.get_height() * ALERT_PIXEL))
        except (pygame.error, OSError, ValueError) as e:
            print(f"[WARNUNG] {ALERT_FILE} fehlt: kein \"!\" über dem Stein ({e})")
        _alert.append(image)
    return _alert[0]
