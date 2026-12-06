"""
Kleine UI-Bausteine für die Menüs: Buttons, Text mit Umriss, Symbole
"""
import pygame
import config

COLOR_BUTTON = (153, 102, 51)  # Braun wie der Boden
COLOR_BUTTON_FOCUS = (255, 165, 0)  # Orange wie die Energieleiste
COLOR_DISABLED = (90, 90, 90)
COLOR_COMPLETED = (40, 150, 60)


def draw_text(surface, font, text, color, center, outline=3, outline_color=config.COLOR_BLACK):
    """Text mit Pixel-Umriss zentriert zeichnen"""
    text_surface = font.render(text, True, color)
    rect = text_surface.get_rect(center=center)
    if outline > 0:
        outline_surface = font.render(text, True, outline_color)
        for ox in (-outline, 0, outline):
            for oy in (-outline, 0, outline):
                if ox or oy:
                    surface.blit(outline_surface, rect.move(ox, oy))
    surface.blit(text_surface, rect)
    return rect


def draw_padlock(surface, center, color=(210, 210, 210)):
    """Vorhängeschloss für gesperrte Level"""
    cx, cy = center
    pygame.draw.arc(surface, color, pygame.Rect(cx - 10, cy - 22, 20, 26), 0, 3.1416, 4)
    body = pygame.Rect(cx - 14, cy - 8, 28, 22)
    pygame.draw.rect(surface, color, body)
    pygame.draw.rect(surface, config.COLOR_BLACK, body, 2)
    pygame.draw.circle(surface, config.COLOR_BLACK, (cx, cy + 1), 3)
    pygame.draw.line(surface, config.COLOR_BLACK, (cx, cy + 1), (cx, cy + 8), 2)


def draw_checkmark(surface, center):
    """Grüner Kreis mit Haken für geschaffte Level"""
    cx, cy = center
    pygame.draw.circle(surface, COLOR_COMPLETED, center, 13)
    pygame.draw.circle(surface, config.COLOR_BLACK, center, 13, 2)
    pygame.draw.lines(surface, config.COLOR_WHITE, False,
                      [(cx - 6, cy), (cx - 2, cy + 5), (cx + 6, cy - 5)], 3)


class Button:
    """Rechteckiger Pixel-Button (Maus und Tastatur)"""

    def __init__(self, text, center, size=(220, 64), enabled=True):
        self.text = text
        self.rect = pygame.Rect(0, 0, size[0], size[1])
        self.rect.center = center
        self.enabled = enabled
        self.focused = False

    def contains(self, pos):
        return self.rect.collidepoint(pos)

    def render(self, surface, font):
        if not self.enabled:
            fill, text_color = COLOR_DISABLED, (160, 160, 160)
        elif self.focused:
            fill, text_color = COLOR_BUTTON_FOCUS, config.COLOR_BLACK
        else:
            fill, text_color = COLOR_BUTTON, config.COLOR_WHITE

        rect = self.rect.move(0, -3) if self.focused else self.rect
        pygame.draw.rect(surface, config.COLOR_BLACK, self.rect.move(5, 5))  # Schatten
        pygame.draw.rect(surface, fill, rect)
        pygame.draw.rect(surface, config.COLOR_WHITE if self.focused else config.COLOR_BLACK, rect, 4)

        outline = 0 if self.focused else 2
        draw_text(surface, font, self.text, text_color, rect.center, outline=outline)
