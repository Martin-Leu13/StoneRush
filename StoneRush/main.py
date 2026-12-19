"""
Rock Rush - Main entry point
A 2D platformer game ported from Java/LibGDX to Python/Pygame

Controls:
- Arrow Keys oder A / D: Move left/right
- Space, Pfeil hoch oder W: Jump
- Shift: Ram attack
- Escape: Back (level select -> title -> quit), im Spiel: Pause-Menü
- P: Pause
- F: Vollbild an/aus (am PC, F11 geht auch; im Browser über das Pause-Menü)

Beim Start: erst der Vorspann (schwarz, VEXTAIL PRESENTS - screens/intro_screen.py), dann das Spiel.

Spieler: jeder hat einen Namen und seinen eigenen Spielstand (profiles.py). Beim Start ist der
dran, der zuletzt gespielt hat - gibt es noch keinen, fragt das Spiel zuerst nach dem Namen.

CUSTOM LEVELS (ab Level 10): Level von anderen spielen, liken, Creatorn folgen und eigene bauen
(community.py, screens/custom_screens.py, screens/level_maker.py). ACCOUNT zeigt einen selbst.

Am PC ist das Fenster größer als das Spiel (800x600) und lässt sich beliebig groß ziehen:
pygame vergrößert das Bild scharf (SCALED), die Maus rechnet pygame selbst um.

Browser-Version: build_web.py baut daraus mit pygbag eine Webseite.
"""
import asyncio
import os
import pygame
import sys
from profiles import Profiles, clean_name
from community import LocalBackend, Request
from screens.title_screen import TitleScreen
from screens.level_select_screen import LevelSelectScreen
from screens.game_screen import GameScreen
from screens.game_over_screen import GameOverScreen
from screens.skin_screen import SkinScreen
from screens.profile_screen import ProfileScreen, NameScreen
from screens.custom_screens import CustomHubScreen, LevelPageScreen, CreatorScreen
from screens.unlock_banner import UnlockBanner
from screens.lore_screen import LoreScreen
from screens.settings_screen import SettingsScreen
from screens.intro_screen import IntroScreen
from systems.touch_controls import TouchControls
from world.biome import BIOMES
import importlib
import gifts
import skins
import config
import settings
import sound_effects

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def _music_file(*parts):
    """Musikdatei - die Browser-Version hat statt der großen .wav eine kleinere .ogg"""
    wav = os.path.join(BASE_DIR, *parts)
    ogg = os.path.splitext(wav)[0] + ".ogg"
    return ogg if os.path.exists(ogg) else wav


TITLE_MUSIC = _music_file("title.wav")  # Titelbildschirm + Levelauswahl
LEVEL_MUSIC = [_music_file(biome["music"]) for biome in BIOMES]  # im Level, je Welt eine (W1 ... W6)
GAME_MUSIC = LEVEL_MUSIC[0]  # Welt 1
BOSS_MUSIC = _music_file("boss.wav")  # im Level mit Boss
INVINCIBLE_MUSIC = _music_file("invincible.wav")  # Power-up INVINCIBLE: so lange ist der Stein unschlagbar
FINAL_MUSIC = _music_file("final.wav")  # Endkampf gegen THE CORRUPTOR (Welt 7) - vorher ist es still
EDITOR_MUSIC = _music_file("editor.wav")  # im Level-Maker (CUSTOM LEVELS -> CREATE, screens/level_maker.py)
SCREEN_MUSIC = {"editor": EDITOR_MUSIC}  # Bildschirme mit eigener Musik (ihr MUSIC) - sonst die Titelmusik
MUSIC_CHECK_INTERVAL = 0.5  # so oft (Sekunden) schauen, ob der Browser die Musik abspielen kann


def loop_safe(path):
    """Am PC: WAV ohne Knacken beim Wiederholen (siehe music_fix.py). Im Browser sind die .ogg schon
    beim Bauen korrigiert - music_fix.py kommt dort gar nicht mit: es braucht das Modul wave, das der
    Browser nicht hat (die Web-Version würde sonst beim Start ein falsches 'wave' aus dem Internet laden
    und hängen bleiben). Darum wird es hier über seinen Namen geladen statt mit 'import'."""
    if config.IS_WEB:
        return path
    return importlib.import_module("music_fix").loop_safe(path)


def _web_music_player():
    """Musik-Spieler der Webseite (window.rockrushMusic, siehe build_web.py) - oder None
    (am PC, oder wenn die Webseite ihn nicht hat)"""
    if not config.IS_WEB:
        return None
    try:
        import platform
        player = platform.window.rockrushMusic
        if str(player.state()) in ("idle", "loading", "playing", "failed"):
            return player
    except Exception as e:
        print(f"[INFO] Musik über pygame statt über den Browser: {e}")
    return None

# Handy quer: Die Anzeige wird so breit wie der Bildschirm (höchstens so breit), das Spiel bleibt
# 800x600 in der Mitte und die Touch-Knöpfe kommen in die Streifen links und rechts daneben
MAX_DISPLAY_WIDTH = 1800  # reicht auch fürs Handy quer mit Adressleiste (ca. 3:1)
SIDE_BAR_COLOR = (24, 24, 30)  # Farbe der Streifen (wie der Seitenhintergrund, siehe build_web.py)
DISPLAY_CHECK_INTERVAL = 0.5  # so oft (Sekunden) schauen, ob das Handy gedreht wurde
WINDOW_SCREEN_SHARE = 0.85  # am PC: so viel von der Bildschirmhöhe darf das Fenster am Anfang haben

# Das Fenster-Objekt aus pygame._sdl2 muss bis zum Programmende leben: SDL merkt sich einen Zeiger
# darauf, und jedes Fenster-, Maus- und Tasten-Event liest ihn (event.window). Wird das Objekt
# weggeräumt, zeigt der Zeiger ins Leere und das Spiel stürzt zufällig ab (oft gleich beim Start).
_window_keepalive = None


class RockRushGame:
    """Main game class: game loop and screen changes"""

    def __init__(self):
        # Initialize Pygame (im Browser mit großem Musik-Puffer, siehe config.WEB_AUDIO_BUFFER)
        if config.IS_WEB:
            pygame.mixer.pre_init(buffer=config.WEB_AUDIO_BUFFER)
        pygame.init()

        # Knöpfe auf dem Bildschirm fürs Smartphone
        self.touch = TouchControls()

        # Create window. self.display = ganze Anzeige, self.screen = das Spiel (800x600) darin
        self.display = None
        self.screen = None
        self.side = 0  # Breite der Streifen links und rechts neben dem Spiel
        self._display_check_timer = 0.0
        self._fullscreen = False  # nur am PC (im Browser fragt is_fullscreen die Webseite)
        self._set_display_width(self._wanted_display_width())
        if not config.IS_WEB:
            self._enlarge_window()
        pygame.display.set_caption(config.GAME_TITLE)

        # Game clock
        self.clock = pygame.time.Clock()

        # Einstellungen dieses Geräts (settings.json): Sprache und Tasten - vor dem ersten Bildschirm
        self.settings = settings.current()

        # Spieler und ihr Spielstand (profiles.json, übersteht Game Over): der, der zuletzt gespielt hat
        self.profiles = Profiles()
        # CUSTOM LEVELS: Level, Likes und Folgen (community.py) - erst einmal auf diesem Gerät
        self.community = LocalBackend()
        gifts.connect(self.profiles, self.community)  # Skin VEXTAIL: Martin und wem er folgt
        self.progress = self.profiles.progress()
        skins.choose_from(self.progress)  # Skin und Dash-Spur aus dem Spielstand
        self.register_player()
        self.unlock_banner = UnlockBanner()  # oben: "NEW SKIN UNLOCKED!", wenn man etwas freischaltet

        # Current screen and the one to switch to at the start of the next frame
        self.current_screen = None
        self._next_screen = None

        # Running flag
        self.running = True

        # Currently playing music file
        self.current_music = None
        # Im Browser spielt der Browser selbst die Musik ab (läuft neben dem Spiel her und
        # knackt auf dem Handy nicht). Kann er das Format nicht, übernimmt wieder pygame.
        self.web_music = _web_music_player()
        self._music_check_timer = 0.0

    # ---------------------------------------------------------------- Anzeige

    def _wanted_display_width(self):
        """So breit soll die Anzeige sein: mit Touch-Knöpfen so breit wie der Bildschirm
        (Handy quer), sonst genau so breit wie das Spiel"""
        if not (config.IS_WEB and self.touch.active):
            return config.WINDOW_WIDTH
        try:
            import platform  # in der Web-Version (pygbag) kommt man hierüber an den Browser
            view_w, view_h = float(platform.window.innerWidth), float(platform.window.innerHeight)
        except Exception:
            return config.WINDOW_WIDTH
        if view_w <= 0 or view_h <= 0:
            return config.WINDOW_WIDTH
        width = int(config.WINDOW_HEIGHT * view_w / view_h) // 2 * 2
        return max(config.WINDOW_WIDTH, min(MAX_DISPLAY_WIDTH, width))

    def _set_display_width(self, width):
        height = config.WINDOW_HEIGHT
        if config.IS_WEB:
            self.display = pygame.display.set_mode((width, height))
        else:
            # Am PC: Fenster frei vergrößerbar, das Bild wird scharf mitvergrößert
            # (geht das nicht, z.B. ohne Grafikkarten-Treiber: normales 800x600-Fenster)
            try:
                self.display = pygame.display.set_mode((width, height), pygame.SCALED | pygame.RESIZABLE)
            except pygame.error as e:
                print(f"[INFO] Fenster kann nicht mitwachsen ({e}) - bleibt 800x600")
                self.display = pygame.display.set_mode((width, height))
        self.side = (width - config.WINDOW_WIDTH) // 2
        if self.side:
            self.screen = self.display.subsurface((self.side, 0, config.WINDOW_WIDTH, height))
        else:
            self.screen = self.display
        self.touch.layout(width, height)
        if config.IS_WEB:
            try:
                import platform
                # die Webseite passt die Spielfläche mit diesem Seitenverhältnis in den Bildschirm ein
                platform.document.documentElement.style.setProperty("--game-aspect", f"{width / height:.5f}")
            except Exception:
                pass

    @staticmethod
    def _enlarge_window():
        """Am PC: Fenster am Anfang so groß wie möglich (in Viertel-Schritten, z.B. 1200x900 bei
        einem Full-HD-Bildschirm) und in die Mitte. Klappt das nicht, bleibt es 800x600."""
        global _window_keepalive
        try:
            from pygame._sdl2.video import Window, WINDOWPOS_CENTERED
            desktop_w, desktop_h = pygame.display.get_desktop_sizes()[0]
            factor = min(desktop_w * 0.92 / config.WINDOW_WIDTH,
                         desktop_h * WINDOW_SCREEN_SHARE / config.WINDOW_HEIGHT)
            factor = max(1.0, int(factor * 4) / 4)
            window = Window.from_display_module()
            _window_keepalive = window  # nie wegräumen lassen, siehe oben
            window.size = (int(config.WINDOW_WIDTH * factor), int(config.WINDOW_HEIGHT * factor))
            window.position = WINDOWPOS_CENTERED
        except Exception as e:
            print(f"[INFO] Fenster bleibt 800x600: {e}")

    # ---------------------------------------------------------------- Vollbild

    def can_fullscreen(self):
        """Geht Vollbild? (am PC immer; im Browser nicht auf dem iPhone)"""
        if not config.IS_WEB:
            return True
        player = self._web_fullscreen()
        try:
            return player is not None and bool(player.available())
        except Exception:
            return False

    def is_fullscreen(self):
        if not config.IS_WEB:
            return self._fullscreen
        player = self._web_fullscreen()
        try:
            return player is not None and bool(player.active())
        except Exception:
            return False

    def toggle_fullscreen(self):
        """Vollbild an/aus (F oder F11 am PC, im Pause-Menü überall)"""
        if config.IS_WEB:
            player = self._web_fullscreen()
            if player is not None:
                try:
                    player.toggle()  # der Browser erlaubt das nur direkt nach einem Klick/Tipp
                except Exception as e:
                    print(f"[WARNUNG] Vollbild geht nicht: {e}")
            return
        try:
            pygame.display.toggle_fullscreen()
            self._fullscreen = not self._fullscreen
        except pygame.error as e:
            print(f"[WARNUNG] Vollbild geht nicht: {e}")
            return
        # (die Anzeige bleibt dieselbe, aber sicher ist sicher)
        self.display = pygame.display.get_surface() or self.display
        self.screen = self.display

    @staticmethod
    def _web_fullscreen():
        """Vollbild-Helfer der Webseite (window.rockrushFullscreen, siehe build_web.py) oder None"""
        try:
            import platform
            return platform.window.rockrushFullscreen
        except Exception:
            return None

    def _check_display_size(self, delta):
        """Wurde das Handy gedreht (oder die Touch-Steuerung eingeschaltet)? Dann Anzeige anpassen"""
        self._display_check_timer -= delta
        if self._display_check_timer > 0:
            return
        self._display_check_timer = DISPLAY_CHECK_INTERVAL
        wanted = self._wanted_display_width()
        if abs(wanted - self.display.get_width()) >= 8:
            self._set_display_width(wanted)

    def _to_game_event(self, event):
        """Mausposition von der ganzen Anzeige auf das Spiel umrechnen (Streifen links abziehen)"""
        if self.side and hasattr(event, "pos"):
            x, y = event.pos
            return pygame.event.Event(event.type, {**event.dict, "pos": (x - self.side, y)})
        return event

    def play_music(self, path):
        """Play a music file in a loop (keeps playing if it is already the current one)"""
        if path == self.current_music:
            return
        self.current_music = path
        if self.web_music is not None:
            try:
                self.web_music.play(path)
                return
            except Exception as e:
                print(f"[WARNUNG] Browser-Musik geht nicht, nehme pygame: {e}")
                self.web_music = None
        self._play_with_pygame(path)

    def _play_with_pygame(self, path):
        try:
            # WAV, die nicht leise anfängt (W2.wav), würde bei jedem Wiederholen knacken
            self._music_source = loop_safe(path)  # aufheben: pygame liest beim Spielen daraus
            if isinstance(self._music_source, str):
                pygame.mixer.music.load(self._music_source)
            else:
                pygame.mixer.music.load(self._music_source, "wav")
            pygame.mixer.music.play(-1)  # -1 = infinite loop
        except (pygame.error, OSError) as e:
            print(f"[WARNUNG] Musik konnte nicht gestartet werden: {e}")

    def play_level_music(self, boss, biome=0):
        """Vom Spielbildschirm aufgerufen: Musik der Welt (biome, siehe world/biome.py),
        im Level mit Boss (oder mit Rettungskapsel) die Boss-Musik"""
        self.play_music(BOSS_MUSIC if boss else LEVEL_MUSIC[max(0, min(len(LEVEL_MUSIC) - 1, biome))])

    def play_final_music(self, on):
        """Vom Spielbildschirm aufgerufen (Level FINAL): erst Stille (on=False), sobald THE CORRUPTOR
        erscheint final.wav"""
        if on:
            self.play_music(FINAL_MUSIC)
        else:
            self.stop_music()

    def stop_music(self):
        """Keine Musik (die nächste Musik startet dann wieder ganz normal)"""
        if self.current_music is None:
            return
        self.current_music = None
        if self.web_music is not None:
            try:
                self.web_music.stop()
                return
            except Exception as e:
                print(f"[WARNUNG] Browser-Musik lässt sich nicht anhalten, nehme pygame: {e}")
                self.web_music = None
        try:
            pygame.mixer.music.stop()
        except pygame.error:
            pass

    def play_invincible_music(self):
        """Vom Spielbildschirm aufgerufen: Power-up INVINCIBLE gerammt - invincible.wav von vorne
        (auch wenn sie schon läuft: dann hat er ein zweites erwischt)"""
        self.current_music = None
        self.play_music(INVINCIBLE_MUSIC)

    def _check_web_music(self, delta):
        """Konnte der Browser die Musik nicht abspielen (z.B. ein altes iPhone ohne OGG)? Dann pygame"""
        if self.web_music is None:
            return
        self._music_check_timer -= delta
        if self._music_check_timer > 0:
            return
        self._music_check_timer = MUSIC_CHECK_INTERVAL
        try:
            failed = str(self.web_music.state()) == "failed"
        except Exception:
            failed = True
        if failed:
            print("[INFO] Der Browser kann die Musik nicht abspielen - nehme pygame")
            self.web_music = None
            if self.current_music is not None:
                self._play_with_pygame(self.current_music)

    # ------------------------------------------------------------- Navigation

    def change_screen(self, screen):
        """Switch screens at the start of the next frame"""
        sound_effects.stop_all()  # Töne vom alten Bildschirm (z.B. die Cutscene) aus
        self._next_screen = screen

    def show_title(self):
        self.play_music(TITLE_MUSIC)
        self.change_screen(TitleScreen(self))

    def show_profiles(self):
        """Wer spielt? (ohne Spieler gleich: neuen Spieler anlegen)"""
        self.play_music(TITLE_MUSIC)
        if self.profiles.names():
            self.change_screen(ProfileScreen(self))
        else:
            self.change_screen(NameScreen(self))

    def show_new_player(self):
        self.play_music(TITLE_MUSIC)
        self.change_screen(NameScreen(self))

    def choose_player(self, name):
        """Mit diesem Spieler spielen: sein Spielstand, sein Skin - dann zum Titelbildschirm"""
        self.profiles.select(name)
        self.progress = self.profiles.progress()
        skins.choose_from(self.progress)
        self.register_player()
        self.show_title()

    def register_player(self):
        """Der aktuelle Spieler mit Skin und Dash-Spur in den CUSTOM LEVELS (für seine Creator-Seite)"""
        name = self.profiles.current
        if name is not None:
            return self.community.register(name, skins.chosen_skin(), skins.chosen_trail())
        return None

    def rename_player(self, old, new):
        """Spieler umbenennen - auch als Creator seiner Level. Gibt eine Anfrage zurück (Fehler als Text)"""
        new = clean_name(new)
        if not new:
            return Request().finish(error="TYPE YOUR NAME")
        if new == old:
            return Request().finish(result=new)
        if self.profiles.find(new) is not None:
            return Request().finish(error="THIS NAME IS TAKEN")

        def renamed(request):
            if request.error is None:
                self.profiles.rename(old, new)
                if self.profiles.current == new:
                    self.progress = self.profiles.progress()
        return self.community.rename_player(old, new).then(renamed)

    def remove_player(self, name):
        """Spieler löschen - mit seinem Spielstand und allen seinen Leveln, Likes und Folgen"""
        self.profiles.remove(name)
        self.community.delete_player(name)
        if self.profiles.current is None:
            self.progress = self.profiles.progress()  # (keiner gewählt: leer, speichert nichts)
            skins.choose_from(self.progress)

    def show_skins(self, back=None):
        """Skins und Dash-Spuren. back: Bildschirm, zu dem BACK führt (sonst der Titelbildschirm)"""
        self.play_music(TITLE_MUSIC)
        self.change_screen(SkinScreen(self, (lambda: self.open_screen(back)) if back is not None else None))

    # ----------------------------------------------------------- Custom Levels

    def open_screen(self, screen):
        """Zu einem Bildschirm wechseln (Titelmusik - im Level-Maker editor.wav) - auch zurück zu einem,
        der schon da war (zum Beispiel nach dem TEST zurück in den Level-Maker)"""
        self.play_music(SCREEN_MUSIC.get(getattr(screen, "MUSIC", None), TITLE_MUSIC))
        self.change_screen(screen)

    def show_custom(self, tab=0):
        """CUSTOM LEVELS (tab: Nummer oder Name - "LEVELS", "CREATORS", "SEARCH", "CREATE")"""
        self.register_player()
        self.open_screen(CustomHubScreen(self, tab))

    def show_lore(self):
        """LORE: die Geschichte als altes Buch (erst nach THE CORRUPTOR frei, siehe title_screen.py)"""
        self.open_screen(LoreScreen(self))

    def show_settings(self):
        """SETTINGS: Sprache und Steuerung (screens/settings_screen.py)"""
        self.open_screen(SettingsScreen(self))

    def show_account(self):
        """ACCOUNT: man selbst - Stein, Level, Likes, Folgen, dazu SKINS"""
        self.open_screen(CreatorScreen(self, self.profiles.current, own=True))

    def show_level_page(self, level_id, back=None, published=False):
        self.open_screen(LevelPageScreen(self, level_id, back=back, published=published))

    def show_level_select(self, selected=None):
        self.play_music(TITLE_MUSIC)
        self.change_screen(LevelSelectScreen(self, selected))

    def start_level(self, level_number):
        # (die Musik startet der Spielbildschirm: er weiß, ob es einen Boss gibt)
        self.change_screen(GameScreen(self, level_number))

    def show_game_over(self, level_number, reason=None):
        self.change_screen(GameOverScreen(self, level_number, reason=reason))

    def quit(self):
        self.running = False

    # -------------------------------------------------------------- Game loop

    def show_intro(self):
        """Vorspann: schwarz, VEXTAIL PRESENTS - danach geht es los (start_menus)"""
        self.change_screen(IntroScreen(self, then=self.start_menus))

    def start_menus(self):
        """Der erste richtige Bildschirm: der Titel - oder erst die Frage, wer spielt"""
        if self.profiles.current is not None:
            self.show_title()
        else:
            self.show_profiles()  # noch kein Spieler gewählt

    async def run(self):
        """Main game loop"""
        sound_effects.preload(sound_effects.UI_SOUNDS)  # (Knöpfe: der erste Klick kommt pünktlich)
        self.show_intro()

        while self.running:
            # Calculate delta time (in seconds), capped to avoid huge jumps
            delta = min(self.clock.tick(config.TARGET_FPS) / 1000.0, config.MAX_DELTA)

            self._check_display_size(delta)
            self._check_web_music(delta)
            self._switch_screen_if_needed()

            # Handle events
            self._handle_events()

            # Update
            self.current_screen.update(delta)
            self.unlock_banner.update(delta, self.progress)

            # Render (Streifen neben dem Spiel leeren, die Touch-Knöpfe zeichnet der Spielbildschirm)
            if self.side:
                self.display.fill(SIDE_BAR_COLOR, (0, 0, self.side, self.display.get_height()))
                self.display.fill(SIDE_BAR_COLOR, (self.side + config.WINDOW_WIDTH, 0,
                                                   self.display.get_width(), self.display.get_height()))
            self.current_screen.render(self.screen)
            self.unlock_banner.render(self.screen)  # über jedem Bildschirm

            # Update display
            pygame.display.flip()

            # Dem Browser Zeit zum Anzeigen geben (Web-Version), am PC ohne Wirkung
            await asyncio.sleep(0)

        # Cleanup
        self._quit()

    def _switch_screen_if_needed(self):
        if self._next_screen is None:
            return
        if self.current_screen:
            self.current_screen.dispose()
        self.current_screen = self._next_screen
        self._next_screen = None
        self.touch.reset()  # Finger vom alten Bildschirm zählen nicht mehr
        self.current_screen.show()

    def _handle_events(self):
        """Handle Pygame events"""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif (event.type == pygame.KEYDOWN and event.key in (pygame.K_f, pygame.K_F11)
                  and not config.IS_WEB):  # F: manche Tastaturen schicken F11 gar nicht
                self.toggle_fullscreen()
            else:
                self.touch.handle_event(event)
                self.current_screen.handle_event(self._to_game_event(event))

    def _quit(self):
        """Clean up and quit"""
        if self.current_screen:
            self.current_screen.dispose()
        pygame.quit()
        sys.exit()


async def main():
    """Entry point"""
    game = RockRushGame()
    await game.run()


if __name__ == "__main__":
    asyncio.run(main())
