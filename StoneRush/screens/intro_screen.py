"""
Vorspann: bevor das Spiel startet, ist der Bildschirm schwarz, und langsam erscheint VEXTAIL PRESENTS
(VEXTAIL groß in Gold mit orangem Schein - die Farben seines Skins, skins.GIFT_COLORS -, PRESENTS
klein und gesperrt darunter). Dann verschwindet die Schrift wieder, und das Spiel startet
(main.py: Titelbildschirm, oder erst "Wer spielt?").

Eine Taste, ein Klick oder Antippen überspringt ihn (die Schrift blendet schnell aus).
Die Schrift wird nicht übersetzt (lang.Raw) - sie heißt in jeder Sprache VEXTAIL PRESENTS.
"""
import pygame
import lang
import skins
from screens.base_screen import BaseScreen
from screens import pixel_font

NAME = lang.Raw("VEXTAIL")
PRESENTS = "PRESENTS"
NAME_SCALE = 9
PRESENTS_SCALE = 3
PRESENTS_GAP = 9  # px zusätzlich zwischen den Buchstaben von PRESENTS (gesperrt wie im Kino)
NAME_COLOR, GLOW_COLOR = skins.GIFT_COLORS  # Gold und Orange (wie der Skin VEXTAIL)
PRESENTS_COLOR = (200, 200, 200)

# Zeitplan in Sekunden
BLACK_BEFORE = 0.6  # erst nur schwarz ...
NAME_FADE = 2.2  # ... dann erscheint VEXTAIL langsam ...
PRESENTS_DELAY = 1.0  # ... PRESENTS etwas später ...
PRESENTS_FADE = 1.8
HOLD_UNTIL = 5.0  # ... beides bleibt stehen bis hier ...
FADE_OUT = 1.3  # ... dann verschwindet die Schrift ...
BLACK_AFTER = 0.5  # ... noch kurz schwarz - und das Spiel startet
SKIP_FADE = 0.35  # übersprungen: so schnell verschwindet die Schrift
RISE = 6  # px: so weit schwebt die Schrift beim Erscheinen nach oben


def _smooth(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


class IntroScreen(BaseScreen):
    """Schwarzer Bildschirm mit VEXTAIL PRESENTS - danach ruft er then() auf"""

    def __init__(self, game, then):
        super().__init__(game)
        self.then = then
        self.time = 0.0
        self.skipped = None  # übersprungen: (Zeit, Helligkeit der Schrift in dem Moment)
        self.done = False

    def show(self):
        self.time = 0.0

    def handle_event(self, event):
        if event.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN, pygame.FINGERDOWN):
            self.skip()

    def skip(self):
        if self.skipped is None and not self.done:
            self.skipped = (self.time, max(self._fade()))

    # ------------------------------------------------------------ Ablauf

    def _fade(self):
        """Wie sichtbar VEXTAIL und PRESENTS gerade sind (0..1)"""
        t = self.time
        if self.skipped is not None:
            start, level = self.skipped
            k = level * (1 - _smooth((t - start) / SKIP_FADE))
            return k, k
        out = 1 - _smooth((t - HOLD_UNTIL) / FADE_OUT)
        name = _smooth((t - BLACK_BEFORE) / NAME_FADE) * out
        presents = _smooth((t - BLACK_BEFORE - PRESENTS_DELAY) / PRESENTS_FADE) * out
        return name, presents

    def _end_time(self):
        if self.skipped is not None:
            return self.skipped[0] + SKIP_FADE + 0.15
        return HOLD_UNTIL + FADE_OUT + BLACK_AFTER

    def update(self, delta):
        self.time += delta
        if not self.done and self.time >= self._end_time():
            self.done = True
            self.then()

    # ------------------------------------------------------------ Zeichnen

    def render(self, surface):
        surface.fill((0, 0, 0))
        name, presents = self._fade()
        cx = surface.get_width() // 2
        cy = surface.get_height() // 2 - 10
        if name > 0.01:
            rise = round(RISE * (1 - _smooth((self.time - BLACK_BEFORE) / NAME_FADE)))
            pixel_font.draw(surface, NAME, (cx, cy + rise), NAME_SCALE, NAME_COLOR, glow_color=GLOW_COLOR,
                            glow_strength=0.8 * name, shadow=False, alpha=int(255 * name))
        if presents > 0.01:
            self._draw_spaced(surface, PRESENTS, (cx, cy + NAME_SCALE * 7 // 2 + 34), presents)

    def _draw_spaced(self, surface, text, center, fade):
        """Text mit mehr Platz zwischen den Buchstaben (pixel_font kennt das nicht: Buchstabe für Buchstabe)"""
        letters = [lang.Raw(char) for char in text]
        widths = [pixel_font.text_width(char, PRESENTS_SCALE) for char in letters]
        x = center[0] - (sum(widths) + PRESENTS_GAP * (len(letters) - 1)) // 2
        for char, width in zip(letters, widths):
            pixel_font.draw(surface, char, (x, center[1]), PRESENTS_SCALE, PRESENTS_COLOR, anchor="midleft",
                            shadow=False, alpha=int(255 * fade))
            x += width + PRESENTS_GAP
