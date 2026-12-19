"""
Titelbildschirm: PLAY groß, darunter CUSTOM LEVELS, ACCOUNT und EXIT (im Browser ohne EXIT).
CUSTOM LEVELS (screens/custom_screens.py) gibt es erst ab dem geschafften Level 10 - bis dahin ist
ein Schloss darauf. ACCOUNT zeigt einen selbst, mit den SKINS (screens/skin_screen.py) - ist dort
etwas NEU freigeschaltet, hat ACCOUNT einen roten Punkt.
Oben links steht, wer spielt - anklicken (oder Pfeil hoch + ENTER) wechselt den Spieler
(screens/profile_screen.py). Oben rechts: LORE, die Geschichte als altes Buch (screens/lore_screen.py) -
von Anfang an, nur die letzten Kapitel sind versiegelt, bis THE CORRUPTOR besiegt ist. Roter Punkt: das
Buch wurde noch nie aufgeschlagen, oder das Ende ist frei und noch ungelesen. Daneben SETTINGS (mit
Zahnrad): Sprache und Steuerung (screens/settings_screen.py). Oben wechseln Pfeil links / rechts zwischen
den Knöpfen.
"""
import math
import pygame
from screens.base_screen import BaseScreen
from screens.ui import Button, Delayed, Sparks, draw_text, draw_icon, draw_new_dot, fit_scale, COLOR_HIGHLIGHT
from screens import pixel_font
from entities.enemy import Enemy
from sprite_manager import SpriteManager
from world.sky import Sky
import community
import skins
import config
from screens import lore_screen

TITLE = "ROCK RUSH"
TITLE_SCALE = 9  # ein Schrift-Pixel = 9 Bildschirm-Pixel
TITLE_COLOR = (255, 194, 14)  # Feuer-Gelb wie Lord Slimers Flammen
TITLE_GLOW = (255, 110, 0)


class TitleScreen(BaseScreen):
    """Titelbildschirm"""

    def __init__(self, game):
        super().__init__(game)
        self.time = 0.0
        self.focus = 0  # 0 = PLAY, 1 = CUSTOM LEVELS, 2 = ACCOUNT, 3 = EXIT, zuletzt der Spieler-Knopf oben links
        self.sparks = Sparks()
        self.delayed = Delayed()
        self.locked_timer = 0.0  # zeigt kurz "BEAT LEVEL 10 ...", wenn man etwas Gesperrtes drückt
        self.locked_text = ""
        self.custom_locked = not community.custom_unlocked(getattr(game, "progress", None))
        center_x = config.WINDOW_WIDTH // 2
        # oben PLAY, darunter eine Reihe (im Browser kann man das Spiel nicht beenden -> kein EXIT)
        row = [("CUSTOM LEVELS", 312, self._custom), ("ACCOUNT", 198, game.show_account)]
        if not config.IS_WEB:
            row.append(("EXIT", 150, game.quit))
        self.buttons = [Button("PLAY", (center_x, 456), size=(300, 69), scale=5)]
        self.actions = [game.show_level_select]
        gap = 16
        x = center_x - (sum(width for _, width, _ in row) + gap * (len(row) - 1)) // 2
        for text, width, action in row:
            scale = fit_scale(text, width - 30 - (40 if text == "CUSTOM LEVELS" else 0), 4)
            self.buttons.append(Button(text, (x + width // 2, 530), size=(width, 57), scale=scale))
            self.actions.append(action)
            x += width + gap
        self.main_count = len(self.buttons)  # die großen Knöpfe unten
        self.account_button = self.buttons[2]
        # Wer spielt (oben links) - führt zur Spieler-Auswahl
        profiles = getattr(game, "profiles", None)
        if profiles is not None and profiles.current is not None:
            name = profiles.current
            scale = fit_scale(name, 220, 3)
            width = max(150, len(name) * 6 * scale + 36)
            self.buttons.append(Button(name, (48 + width // 2, 40), size=(width, 48), scale=scale))
            self.actions.append(game.show_profiles)
        # SETTINGS (oben, links neben LORE): Sprache und Steuerung - vorne ein Zahnrad. So breit wie der
        # (übersetzte) Text, aber nicht bis zum Spieler-Knopf (der ist höchstens bis x = 304 breit)
        right = config.WINDOW_WIDTH - 48 - 138 - 14
        settings_width = max(170, min(right - 318, pixel_font.text_width("SETTINGS", 3) + 90))
        self.settings_button = Button("SETTINGS", (right - settings_width // 2, 40), size=(settings_width, 48),
                                      scale=fit_scale("SETTINGS", settings_width - 90, 3))
        self.buttons.append(self.settings_button)
        self.actions.append(game.show_settings)
        # LORE (oben rechts): die Geschichte als altes Buch
        self.lore_button = Button("LORE", (config.WINDOW_WIDTH - 48 - 69, 40), size=(138, 48), scale=3)
        self.buttons.append(self.lore_button)
        self.actions.append(game.show_lore)

    def show(self):
        sprite_manager = SpriteManager()
        self.sky = Sky.shared()  # Hintergrund mit ziehenden Wolken

        # Deko: Stein-Spieler (mit seinem Skin) und Schleim (Nearest Neighbour -> Pixel bleiben scharf)
        skin = skins.find(skins.SKINS, skins.chosen_skin())
        self.player_sprite = pygame.transform.scale(sprite_manager.get_player_sprites(skin["image"])["idle"], (96, 96))
        self.slime_sprite = Enemy.make_sprite(5)  # schaut nach links, also zum Stein

        # Buchstaben des Titels einzeln (sie schweben in einer Welle)
        self.letters = []
        x = (config.WINDOW_WIDTH - pixel_font.text_width(TITLE, TITLE_SCALE)) // 2
        for char in TITLE:
            self.letters.append((char, x))
            x += pixel_font.text_width(char, TITLE_SCALE) + pixel_font.SPACING * TITLE_SCALE
        self.title_glow = pixel_font.glow(TITLE, TITLE_SCALE, TITLE_GLOW, spread=30)
        self.title_x = self.letters[0][1]

    # ------------------------------------------------------------------ Eingabe

    def handle_event(self, event):
        if self.delayed.busy:
            return  # ein Knopf wurde gerade gedrückt
        if event.type == pygame.MOUSEMOTION:
            for i, button in enumerate(self.buttons):
                if button.contains(event.pos):
                    self.focus = i
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for i, button in enumerate(self.buttons):
                if button.contains(event.pos):
                    self.focus = i
                    self._activate(i)
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_TAB:
                self.focus = (self.focus + 1) % len(self.buttons)
            elif event.key in (pygame.K_RIGHT, pygame.K_LEFT):
                step = 1 if event.key == pygame.K_RIGHT else -1
                if self.focus < self.main_count:
                    self.focus = (self.focus + step) % self.main_count
                else:  # oben: Spieler <-> LORE
                    top = len(self.buttons) - self.main_count
                    self.focus = self.main_count + (self.focus - self.main_count + step) % top
            elif event.key == pygame.K_UP:
                if 0 < self.focus < self.main_count:
                    self.focus = 0  # aus der unteren Reihe hoch zu PLAY
                elif self.focus == 0 and len(self.buttons) > self.main_count:
                    self.focus = self.main_count  # hoch zum Spieler-Knopf
            elif event.key == pygame.K_DOWN:
                self.focus = 0 if self.focus >= self.main_count else (1 if self.focus == 0 else self.focus)
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                self._activate(self.focus)
            elif event.key == pygame.K_ESCAPE and not config.IS_WEB:
                self.game.quit()

    def _activate(self, index):
        self.buttons[index].press(self.sparks)
        self.delayed.start(self.actions[index])

    def _custom(self):
        if self.custom_locked:
            self.locked_timer = 2.8
            self.locked_text = f"BEAT LEVEL {community.UNLOCK_LEVEL} TO UNLOCK CUSTOM LEVELS"
        else:
            self.game.show_custom()

    def lore_is_new(self):
        """Roter Punkt an LORE: noch nie aufgeschlagen - oder das Ende ist frei und noch ungelesen"""
        return lore_screen.is_new(getattr(self.game, "progress", None))

    # ------------------------------------------------------------- Update/Render

    def update(self, delta):
        self.time += delta
        self.sky.update(delta)
        for i, button in enumerate(self.buttons):
            button.focused = (i == self.focus)
            button.update(delta)
        self.sparks.update(delta)
        self.delayed.update(delta)
        self.locked_timer = max(0.0, self.locked_timer - delta)

    def render(self, surface):
        self.sky.render(surface)

        # Deko: Stein links, hüpfender Schleim rechts
        ground_y = 420
        surface.blit(self.player_sprite, (200, ground_y - self.player_sprite.get_height()))
        if self.slime_sprite is not None:
            hop = abs(math.sin(self.time * 3)) * 70
            surface.blit(self.slime_sprite, (520, ground_y - self.slime_sprite.get_height() - hop))

        self._render_title(surface)

        for button in self.buttons:
            button.render(surface)
        custom = self.buttons[1]
        if self.custom_locked:  # Schloss vor CUSTOM LEVELS
            draw_icon(surface, "lock", (custom.rect.x + 22, custom.rect.centery + (6 if custom.pressed else 0) - 1), 3)
        else:
            draw_icon(surface, "star", (custom.rect.x + 24, custom.rect.centery + (6 if custom.pressed else 0) - 1), 3,
                      colors={"w": (255, 255, 255)})
        if self.locked_timer > 0:
            draw_text(surface, self.locked_text, (config.WINDOW_WIDTH // 2, 406), 2, (255, 255, 255), (255, 0, 13),
                      min(1.0, self.locked_timer * 2))
        if skins.new_keys(getattr(self.game, "progress", None)):  # NEU im Skin-Menü: roter Punkt
            account = self.account_button
            draw_new_dot(surface, (account.rect.right - 4, account.rect.top + 4 + (6 if account.pressed else 0)),
                         self.time)
        if len(self.buttons) > self.main_count:  # vor dem Namen: Männchen (wer spielt)
            player_button = self.buttons[self.main_count]
            draw_icon(surface, "player", (24, player_button.rect.centery), 3)
        gear = self.settings_button  # vor SETTINGS: ein Zahnrad
        draw_icon(surface, "gear", (gear.rect.x + 24, gear.rect.centery + (6 if gear.pressed else 0) - 1), 3)
        lore = self.lore_button  # hinter LORE: ein Buch
        draw_icon(surface, "book", (config.WINDOW_WIDTH - 24, lore.rect.centery), 3)
        if self.lore_is_new():
            draw_new_dot(surface, (lore.rect.right - 4, lore.rect.top + 4 + (6 if lore.pressed else 0)), self.time)
        self.sparks.render(surface)

        if self.uses_touch():
            hint = "TAP PLAY TO START"
        elif config.IS_WEB:
            hint = "ARROW KEYS + ENTER OR MOUSE"
        else:
            hint = "ARROW KEYS + ENTER OR MOUSE   F: FULLSCREEN"
        draw_text(surface, hint, (config.WINDOW_WIDTH // 2, 584), 2, (255, 255, 255))

    def _render_title(self, surface):
        """ROCK RUSH: Buchstaben schweben in einer Welle, dahinter pulsierendes Leuchten"""
        base_y = 112 + math.sin(self.time * 2) * 5
        pulse = 0.75 + 0.25 * math.sin(self.time * 3.1)
        spread = 30
        pixel_font.add_glow(surface, self.title_glow,
                            (self.title_x - spread - TITLE_SCALE, base_y - spread - TITLE_SCALE), pulse)
        for i, (char, x) in enumerate(self.letters):
            wave = math.sin(self.time * 4 - i * 0.6) * 6
            image = pixel_font.render(char, TITLE_SCALE, TITLE_COLOR)
            surface.blit(image, (x - TITLE_SCALE, int(base_y + wave) - TITLE_SCALE))
        # Funkeln: ein Stern wandert über den Titel
        sweep = (self.time * 0.45) % 1.6
        if sweep < 1.0:
            index = int(sweep * len(self.letters))
            char, x = self.letters[index]
            draw_icon(surface, "star", (x + 6, base_y - 4 + math.sin(self.time * 9) * 2), 3,
                      colors={"w": COLOR_HIGHLIGHT})
