"""
Base screen class
Ported from BaseScreen.java
"""
from abc import ABC, abstractmethod


class BaseScreen(ABC):
    """Abstract base class for game screens"""

    def __init__(self, game):
        # game: StoneRushGame (main.py) - für Bildschirmwechsel und Spielfortschritt
        self.game = game

    def uses_touch(self):
        """Wird mit dem Finger gespielt (Smartphone)? Dann Hinweise zum Antippen statt Tasten zeigen."""
        touch = getattr(self.game, "touch", None)
        return touch is not None and touch.active

    @abstractmethod
    def show(self):
        """Called when this screen becomes active"""
        pass

    def handle_event(self, event):
        """Handle a single pygame event (keyboard, mouse)

        Args:
            event: pygame event
        """
        pass

    @abstractmethod
    def update(self, delta):
        """Update screen logic

        Args:
            delta: Time delta in seconds
        """
        pass

    @abstractmethod
    def render(self, surface):
        """Render the screen

        Args:
            surface: Pygame surface to render to
        """
        pass

    def resize(self, width, height):
        """Handle window resize

        Args:
            width: New window width
            height: New window height
        """
        pass

    def dispose(self):
        """Clean up resources"""
        pass
