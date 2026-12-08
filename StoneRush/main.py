"""
StoneRush - Main entry point
A 2D platformer game ported from Java/LibGDX to Python/Pygame

Controls:
- Arrow Keys: Move left/right
- Space: Jump
- Shift: Ram attack
- Escape: Back (game -> level select -> title -> quit)

Browser-Version: build_web.py baut daraus mit pygbag eine Webseite.
"""
import asyncio
import os
import pygame
import sys
from progress import Progress
from screens.title_screen import TitleScreen
from screens.level_select_screen import LevelSelectScreen
from screens.game_screen import GameScreen
from screens.game_over_screen import GameOverScreen
from systems.touch_controls import TouchControls
import config

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def _music_file(*parts):
    """Musikdatei - die Browser-Version hat statt der großen .wav eine kleinere .ogg"""
    wav = os.path.join(BASE_DIR, *parts)
    ogg = os.path.splitext(wav)[0] + ".ogg"
    return ogg if os.path.exists(ogg) else wav


TITLE_MUSIC = _music_file("title.wav")  # Titelbildschirm + Levelauswahl
GAME_MUSIC = _music_file("import", "ovrworld.wav")  # im Level

# Handy quer: Die Anzeige wird so breit wie der Bildschirm (höchstens so breit), das Spiel bleibt
# 800x600 in der Mitte und die Touch-Knöpfe kommen in die Streifen links und rechts daneben
MAX_DISPLAY_WIDTH = 1800  # reicht auch fürs Handy quer mit Adressleiste (ca. 3:1)
SIDE_BAR_COLOR = (24, 24, 30)  # Farbe der Streifen (wie der Seitenhintergrund, siehe build_web.py)
DISPLAY_CHECK_INTERVAL = 0.5  # so oft (Sekunden) schauen, ob das Handy gedreht wurde


class StoneRushGame:
    """Main game class: game loop and screen changes"""

    def __init__(self):
        # Initialize Pygame
        pygame.init()

        # Knöpfe auf dem Bildschirm fürs Smartphone
        self.touch = TouchControls()

        # Create window. self.display = ganze Anzeige, self.screen = das Spiel (800x600) darin
        self.display = None
        self.screen = None
        self.side = 0  # Breite der Streifen links und rechts neben dem Spiel
        self._display_check_timer = 0.0
        self._set_display_width(self._wanted_display_width())
        pygame.display.set_caption(config.GAME_TITLE)

        # Game clock
        self.clock = pygame.time.Clock()

        # Unlocked levels (saved in save.json, survives game over)
        self.progress = Progress()

        # Current screen and the one to switch to at the start of the next frame
        self.current_screen = None
        self._next_screen = None

        # Running flag
        self.running = True

        # Currently playing music file
        self.current_music = None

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
        try:
            pygame.mixer.music.load(path)
            pygame.mixer.music.play(-1)  # -1 = infinite loop
        except (pygame.error, OSError) as e:
            print(f"[WARNUNG] Musik konnte nicht gestartet werden: {e}")

    # ------------------------------------------------------------- Navigation

    def change_screen(self, screen):
        """Switch screens at the start of the next frame"""
        self._next_screen = screen

    def show_title(self):
        self.play_music(TITLE_MUSIC)
        self.change_screen(TitleScreen(self))

    def show_level_select(self, selected=None):
        self.play_music(TITLE_MUSIC)
        self.change_screen(LevelSelectScreen(self, selected))

    def start_level(self, level_number):
        self.play_music(GAME_MUSIC)
        self.change_screen(GameScreen(self, level_number))

    def show_game_over(self, level_number):
        self.change_screen(GameOverScreen(self, level_number))

    def quit(self):
        self.running = False

    # -------------------------------------------------------------- Game loop

    async def run(self):
        """Main game loop"""
        self.show_title()

        while self.running:
            # Calculate delta time (in seconds), capped to avoid huge jumps
            delta = min(self.clock.tick(config.TARGET_FPS) / 1000.0, config.MAX_DELTA)

            self._check_display_size(delta)
            self._switch_screen_if_needed()

            # Handle events
            self._handle_events()

            # Update
            self.current_screen.update(delta)

            # Render (Streifen neben dem Spiel leeren, die Touch-Knöpfe zeichnet der Spielbildschirm)
            if self.side:
                self.display.fill(SIDE_BAR_COLOR, (0, 0, self.side, self.display.get_height()))
                self.display.fill(SIDE_BAR_COLOR, (self.side + config.WINDOW_WIDTH, 0,
                                                   self.display.get_width(), self.display.get_height()))
            self.current_screen.render(self.screen)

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
    game = StoneRushGame()
    await game.run()


if __name__ == "__main__":
    asyncio.run(main())
