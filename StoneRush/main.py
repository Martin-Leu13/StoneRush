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


class StoneRushGame:
    """Main game class: game loop and screen changes"""

    def __init__(self):
        # Initialize Pygame
        pygame.init()

        # Create window
        self.screen = pygame.display.set_mode((config.WINDOW_WIDTH, config.WINDOW_HEIGHT))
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

        # Knöpfe auf dem Bildschirm fürs Smartphone
        self.touch = TouchControls()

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

            self._switch_screen_if_needed()

            # Handle events
            self._handle_events()

            # Update
            self.current_screen.update(delta)

            # Render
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
                self.current_screen.handle_event(event)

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
