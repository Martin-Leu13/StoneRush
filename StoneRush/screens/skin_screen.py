"""
Skin-Menü (Knopf SKINS auf dem Titelbildschirm): Oben dasht der Stein hin und her - so sieht man
sich und seine Spur beim Dash. Darunter wählt man den Skin und die Dash-Spur (skins.py).

Gesperrtes hat ein Schloss: Dafür muss man erst den passenden Boss besiegen (die Zeile darunter
sagt, welchen). Auch Gesperrtes kann man sich in der Vorschau schon ansehen. Was man wählt, wird
gleich gespeichert (progress.py) und gilt ab dem nächsten Level.

Der Skin VEXTAIL ist ein Geschenk (gifts.py): Wählt man ihn gesperrt aus, tippt man einen
Geschenk-Code ein. Nur Martin (Spieler VEXTAIL, mit der geheimen Datei auf seinem PC) hat unten
den Knopf GIFT: der zeigt einen Code, den er einem Freund gibt (GiftCard).

Steuerung: Pfeiltasten + ENTER (oder Maus / Finger), ESC = zurück zum Titelbildschirm.
"""
import math
import pygame
from screens.base_screen import BaseScreen
from screens.ui import (Button, Delayed, Sparks, draw_text, draw_icon, panel, add_halo, fit_scale,
                        U, DEPTH, THEMES, PRESS_DOWN, COLOR_HIGHLIGHT, GLOW_GOLD)
from entities.stone_look import StoneLook
from particle_system import ParticleSystem
from sprite_manager import SpriteManager
from world.sky import Sky
from screens.custom_ui import Keyboard, BOX_THEME
import gifts
import skins
import config

PREVIEW = pygame.Rect(100, 92, 600, 180)  # die Vorschau auf dem Bildschirm
ZOOM = 2  # ... doppelt so groß wie im Spiel
GROUND = 22  # Spiel-Pixel: so hoch ist der Boden in der Vorschau
DASH_FROM, DASH_TO = 40, 190  # Spiel-Pixel: zwischen hier und da dasht der Stein hin und her
STAND_TIME = 0.7  # s steht er, dann dasht er (so lange wie im Spiel)
TILE_SIZE = (210, 54)  # so groß ist eine Kachel höchstens ...
TILE_GAP = 20
TILE_ROW_WIDTH = 760  # ... bei vielen Kacheln werden sie schmaler: eine Reihe wird höchstens so breit
ROWS = [("SKIN", skins.SKINS, "skin", 342), ("DASH TRAIL", skins.TRAILS, "trail", 438)]
BACK_ROW = len(ROWS)
PANEL_THEME = ((70, 70, 70), (62, 62, 62), (255, 126, 0), None)  # dunkler Stein mit orangem Rand
GIFT_COL = 1  # in der Zeile mit BACK: der Knopf GIFT (nur Martin)
CARD = pygame.Rect(60, 24, 680, 552)  # die Geschenk-Karte (GiftCard)
VEXTAIL_GOLD = (255, 221, 5)  # die Farbe von vextail.png
VEXTAIL_ORANGE = (255, 143, 0)


class SkinScreen(BaseScreen):
    """Skins und Dash-Spuren"""

    def __init__(self, game, back=None):
        super().__init__(game)
        self.back = back or game.show_title  # BACK führt hierhin (vom ACCOUNT: zurück zum ACCOUNT)
        self.time = 0.0
        self.sparks = Sparks()
        self.delayed = Delayed()
        self.back_button = Button("BACK", (config.WINDOW_WIDTH // 2, 545), size=(201, 54), scale=4)
        self.gift_button = Button("GIFT", (config.WINDOW_WIDTH // 2 + 220, 545), size=(170, 54), scale=4)
        self.keyboard = None  # Geschenk-Code eintippen (offen, solange nicht None)
        self.gift_card = None  # nur Martin: Geschenk-Code zum Weitergeben (offen, solange nicht None)
        self.tiles = []  # pro Zeile: Rechtecke der Kacheln
        for _, items, _, y in ROWS:
            count = len(items)
            tile_w = min(TILE_SIZE[0], (TILE_ROW_WIDTH - (count - 1) * TILE_GAP) // count)
            width = count * tile_w + (count - 1) * TILE_GAP
            left = (config.WINDOW_WIDTH - width) // 2
            self.tiles.append([pygame.Rect(left + i * (tile_w + TILE_GAP), y - TILE_SIZE[1] // 2,
                                           tile_w, TILE_SIZE[1]) for i in range(count)])
        chosen = skins.find(skins.SKINS, skins.chosen_skin())
        self.focus = (0, skins.SKINS.index(chosen))
        self.tile_anim = {}  # (Zeile, Spalte) -> ["press" oder "denied", Sekunden]
        self.particles = ParticleSystem()
        self.look = None
        self.look_key = None
        self.preview = pygame.Surface((PREVIEW.width // ZOOM, PREVIEW.height // ZOOM))

    def show(self):
        self.sky = Sky.shared()
        self.overlay = pygame.Surface((config.WINDOW_WIDTH, config.WINDOW_HEIGHT), pygame.SRCALPHA)
        self.overlay.fill((0, 0, 0, 130))
        # Hintergrund der Vorschau: Landschaft von Welt 1 mit Steinboden
        sprites = SpriteManager()
        w, h = self.preview.get_size()
        background = pygame.transform.scale(sprites.get_biome_sprite(0, "background"), (w, w))
        self.preview_back = pygame.Surface((w, h))
        self.preview_back.blit(background, (0, h - w + 20))  # grüne Hügel (davor sieht man den Stein gut)
        block = pygame.transform.scale(sprites.get_biome_sprite(0, "block_ground"), (32, 32))
        for x in range(0, w, 32):
            self.preview_back.blit(block, (x, h - GROUND))

    # ------------------------------------------------------------------ Auswahl

    def _progress(self):
        return self.game.progress

    def _owner(self):
        """Martin: darf VEXTAIL verschenken (Knopf GIFT)"""
        return gifts.is_owner(self._progress())

    def _item(self, row, col):
        return ROWS[row][1][col]

    def _is_chosen(self, row, col):
        kind = ROWS[row][2]
        chosen = skins.chosen_skin() if kind == "skin" else skins.chosen_trail()
        return self._item(row, col)["id"] == chosen

    def _shown(self):
        """Was die Vorschau zeigt: das Gewählte - oder das, was gerade ausgewählt (fokussiert) ist"""
        skin, trail = skins.chosen_skin(), skins.chosen_trail()
        row, col = self.focus
        if row < BACK_ROW:
            item = self._item(row, col)
            if ROWS[row][2] == "skin":
                skin = item["id"]
            else:
                trail = item["id"]
        return skin, trail

    # ------------------------------------------------------------------ Eingabe

    def handle_event(self, event):
        if self.delayed.busy:
            return  # BACK wurde gerade gedrückt
        if self.keyboard is not None:
            self._handle_code(self.keyboard.handle_event(event))
            return
        if self.gift_card is not None:
            if self.gift_card.handle_event(event) == "done":
                self.gift_card = None
            return
        if event.type == pygame.MOUSEMOTION:
            hovered = self._item_at(event.pos)
            if hovered is not None:
                self.focus = hovered
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            clicked = self._item_at(event.pos)
            if clicked is not None:
                self.focus = clicked
                self._activate()
        elif event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
                self.focus = (BACK_ROW, 0)
                self._activate()
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                self._activate()
            else:
                self._move(event.key)

    def _item_at(self, pos):
        if self.back_button.contains(pos):
            return (BACK_ROW, 0)
        if self._owner() and self.gift_button.contains(pos):
            return (BACK_ROW, GIFT_COL)
        for row, rects in enumerate(self.tiles):
            for col, rect in enumerate(rects):
                if rect.collidepoint(pos):
                    return (row, col)
        return None

    def _move(self, key):
        row, col = self.focus
        if key in (pygame.K_LEFT, pygame.K_a):
            col = max(0, col - 1)
        elif key in (pygame.K_RIGHT, pygame.K_d) and row < BACK_ROW:
            col = min(len(ROWS[row][1]) - 1, col + 1)
        elif key in (pygame.K_RIGHT, pygame.K_d) and self._owner():
            col = GIFT_COL
        elif key in (pygame.K_UP, pygame.K_w) and row > 0:
            row -= 1
            col = self._chosen_col(row) if row < BACK_ROW else 0
        elif key in (pygame.K_DOWN, pygame.K_s, pygame.K_TAB) and row < BACK_ROW:
            row += 1
            col = self._chosen_col(row) if row < BACK_ROW else 0
        self.focus = (row, col)

    def _chosen_col(self, row):
        """In einer Zeile: die Spalte des Gewählten (dort landet man mit hoch / runter)"""
        for col in range(len(ROWS[row][1])):
            if self._is_chosen(row, col):
                return col
        return 0

    def _activate(self):
        row, col = self.focus
        if row == BACK_ROW and col == GIFT_COL and self._owner():
            self.gift_button.press(self.sparks)
            self.gift_card = GiftCard(self._progress())
            return
        if row == BACK_ROW:
            self.back_button.press(self.sparks)
            self.delayed.start(self.back)
            return
        item = self._item(row, col)
        rect = self.tiles[row][col]
        if item.get("gift") and not skins.is_unlocked(item, self._progress()):
            self.keyboard = Keyboard("GIFT CODE", max_length=gifts.CODE_LENGTH, ok_label="UNLOCK",
                                     char_filter=lambda c: gifts.clean(c)[:1], shown=gifts.pretty,
                                     hint=f"TYPE THE CODE YOU GOT FROM {skins.GIFT_OWNER}", shade_alpha=215)
            return
        if not skins.is_unlocked(item, self._progress()):
            # gesperrt: Kachel schüttelt sich (nein!)
            self.tile_anim[(row, col)] = ["denied", 0.0]
            self.sparks.burst(rect.inflate(-60, -20), [(255, 0, 13), (153, 0, 48)], count=10,
                              speed=(40, 140), gravity=200)
            return
        self._select(row, col)

    def _select(self, row, col):
        """Skin / Spur wählen (Kachel blitzt auf und sprüht Funken) - gleich gespeichert"""
        item = self._item(row, col)
        rect = self.tiles[row][col]
        self.tile_anim[(row, col)] = ["press", 0.0]
        colors = ([VEXTAIL_GOLD, VEXTAIL_ORANGE, (255, 255, 255)] if item.get("gift") else
                  [THEMES["done"][2], GLOW_GOLD, COLOR_HIGHLIGHT, (255, 255, 255)])
        self.sparks.burst(rect, colors, count=30, speed=(100, 320))
        kind = ROWS[row][2]
        if kind == "skin":
            skins.choose(skin=item["id"])
        else:
            skins.choose(trail=item["id"])
        choose_look = getattr(self._progress(), "choose_look", None)
        if choose_look is not None:
            choose_look(skins.chosen_skin(), skins.chosen_trail())  # gleich speichern

    def _handle_code(self, result):
        """Geschenk-Code eingetippt: stimmt er, ist VEXTAIL frei und gleich gewählt"""
        if result == "cancel":
            self.keyboard = None
        elif result == "ok":
            if not gifts.redeem(self._progress(), self.keyboard.text):
                self.keyboard.show_error("THIS CODE DOES NOT WORK")
                return
            self.keyboard = None
            row, col = self.focus
            self._select(row, col)
            self.sparks.burst(PREVIEW, [VEXTAIL_GOLD, VEXTAIL_ORANGE, (255, 255, 255)], count=60, speed=(80, 360))

    # ------------------------------------------------------------- Update/Render

    def update(self, delta):
        self.time += delta
        self.sky.update(delta)
        self.back_button.focused = (self.focus == (BACK_ROW, 0))
        self.back_button.update(delta)
        self.gift_button.focused = (self.focus == (BACK_ROW, GIFT_COL))
        self.gift_button.update(delta)
        if self.keyboard is not None:
            self.keyboard.update(delta)
        if self.gift_card is not None:
            self.gift_card.update(delta)
        for anim in self.tile_anim.values():
            anim[1] += delta
        self.tile_anim = {k: a for k, a in self.tile_anim.items() if a[1] < 0.6}
        self._update_preview(delta)
        self.sparks.update(delta)
        self.delayed.update(delta)

    def _stone(self):
        """Wo der Stein in der Vorschau gerade ist: (x, nach rechts?, dasht er?) - er steht, dasht
        nach rechts, steht, dasht zurück (so weit und so schnell wie im Spiel)"""
        dash_time = (DASH_TO - DASH_FROM) / config.PLAYER_RAM_SPEED
        half = STAND_TIME + dash_time
        t = self.time % (2 * half)
        right = t < half
        t = t if right else t - half
        if t < STAND_TIME:
            return (DASH_FROM if right else DASH_TO), right, False
        progress = (t - STAND_TIME) / dash_time
        x = DASH_FROM + (DASH_TO - DASH_FROM) * progress
        return (x if right else DASH_FROM + DASH_TO - x), right, True

    def _update_preview(self, delta):
        key = self._shown()
        if key != self.look_key:
            self.look_key = key
            self.look = StoneLook(*key)
            self.particles.clear()
        x, right, dashing = self._stone()
        if dashing:
            y = self.preview.get_height() - GROUND - config.PLAYER_SIZE / 2
            self.look.emit(self.particles, x + config.PLAYER_SIZE / 2, y, 1 if right else -1, delta)
        self.particles.update(delta)

    def render(self, surface):
        self.sky.render(surface)
        surface.blit(self.overlay, (0, 0))
        center_x = config.WINDOW_WIDTH // 2
        draw_text(surface, "SKINS", (center_x, 50), 6, (255, 255, 255), GLOW_GOLD,
                  0.6 + 0.2 * math.sin(self.time * 2.5))
        self._render_preview(surface)

        for row, (label, items, _, y) in enumerate(ROWS):
            draw_text(surface, label, (center_x, y - 44), 3, COLOR_HIGHLIGHT, GLOW_GOLD, 0.6)
            for col in range(len(items)):
                self._render_tile(surface, row, col)

        draw_text(surface, self._info(), (center_x, 492), fit_scale(self._info(), 760, 2), (255, 255, 255))
        self.back_button.render(surface)
        if self._owner():
            self.gift_button.render(surface)
        if self.keyboard is not None:
            self.keyboard.render(surface)
        if self.gift_card is not None:
            self.gift_card.render(surface)
        self.sparks.render(surface)

    def _info(self):
        row, col = self.focus
        if row == BACK_ROW and col == GIFT_COL and self._owner():
            return f"MAKE A GIFT CODE FOR A FRIEND - {gifts.codes_left(self._progress())} LEFT"
        if row == BACK_ROW:
            return "BACK TO THE TITLE SCREEN"
        item = self._item(row, col)
        what = "SKIN" if ROWS[row][2] == "skin" else "TRAIL"
        if not skins.is_unlocked(item, self._progress()) and item.get("gift"):
            how = "TAP" if self.uses_touch() else "PRESS ENTER"
            return f"ONLY {skins.GIFT_OWNER} CAN GIVE IT AWAY - {how} TO TYPE A GIFT CODE"
        if not skins.is_unlocked(item, self._progress()):
            return f"LOCKED - {skins.unlock_text(item)}"
        if self._is_chosen(row, col):
            return f"{item['name']} {what} - SELECTED"
        return f"{item['name']} {what} - {'TAP' if self.uses_touch() else 'PRESS ENTER'} TO SELECT"

    def _render_preview(self, surface):
        frame = PREVIEW.inflate(4 * U, 4 * U)
        add_halo(surface, frame, GLOW_GOLD, 0.25, spread=16)
        surface.blit(panel(frame.width, frame.height, PANEL_THEME, depth=2), frame.topleft)

        small = self.preview
        small.blit(self.preview_back, (0, 0))
        x, right, dashing = self._stone()
        y = small.get_height() - GROUND - int(config.PLAYER_SIZE)
        look = self.look
        if dashing:
            image, trail = look.dash_image(self.time)
            if right:
                x -= trail
        else:
            image = look.idle
        if not right:
            image = pygame.transform.flip(image, True, False)
        small.blit(image, (int(x), y))
        self.particles.render(small, (0, 0))
        surface.blit(pygame.transform.scale(small, PREVIEW.size), PREVIEW.topleft)

        # Gesperrtes in der Vorschau: Schloss oben links
        skin, trail = self._shown()
        progress = self._progress()
        if not (skins.is_unlocked(skins.find(skins.SKINS, skin), progress)
                and skins.is_unlocked(skins.find(skins.TRAILS, trail), progress)):
            draw_icon(surface, "lock", (PREVIEW.left + 24, PREVIEW.top + 26), 3)
            draw_text(surface, "LOCKED", (PREVIEW.left + 46, PREVIEW.top + 26), 2, (255, 255, 255), anchor="midleft")

    def _render_tile(self, surface, row, col):
        rect = self.tiles[row][col]
        item = self._item(row, col)
        unlocked = skins.is_unlocked(item, self._progress())
        chosen = self._is_chosen(row, col)
        focused = self.focus == (row, col)
        theme = "locked" if not unlocked else "done" if chosen else "focus" if focused else "button"

        pressed, flash, shake, denied = False, 0.0, 0, 0.0
        anim = self.tile_anim.get((row, col))
        if anim is not None:
            kind, t = anim
            if kind == "press":
                pressed = t < PRESS_DOWN * 1.5
                flash = max(0.0, 1.0 - t * 3.5)
            else:  # gesperrt: schütteln und rot aufblitzen
                fade = max(0.0, 1.0 - t / 0.5)
                shake = int(math.sin(t * 55) * 7 * fade)
                denied = fade

        lift = 0
        if focused and not pressed:
            lift = -2 - int(1 + 1.5 * math.sin(self.time * 4))  # ausgewählt: schwebt leicht
            add_halo(surface, rect.move(shake, lift), THEMES[theme][3] or GLOW_GOLD,
                     0.6 + 0.25 * math.sin(self.time * 5), spread=14)
        border = (255, 255, 255) if focused else None
        if denied > 0:
            border = (255, 0, 13)
        surface.blit(panel(rect.width, rect.height, theme, pressed, border), (rect.x + shake, rect.y + lift))
        body = rect.move(shake, lift + (DEPTH * U if pressed else 0))
        inner = body.inflate(-2 * U, -2 * U)
        if flash > 0:
            k = int(200 * flash)
            surface.fill((k, k, k), inner, special_flags=pygame.BLEND_RGB_ADD)
        if denied > 0:
            surface.fill((int(120 * denied), 0, 0), inner, special_flags=pygame.BLEND_RGB_ADD)

        name = item["name"]
        if unlocked:
            glow = THEMES[theme][3] if focused else None
            color = VEXTAIL_GOLD if item.get("gift") else (255, 255, 255)
            draw_text(surface, name, (body.centerx, body.centery - 1), fit_scale(name, rect.width - 30, 3),
                      color, glow, 0.8)
        else:
            draw_icon(surface, "lock", (body.left + 22, body.centery + 1), 3)
            draw_text(surface, name, (body.centerx + 14, body.centery - 1), fit_scale(name, rect.width - 60, 3),
                      (176, 176, 184))
        if chosen:
            draw_icon(surface, "check", (body.right - 8, body.top + 6), 2)


class GiftCard:
    """Nur für Martin: ein Geschenk-Code für VEXTAIL zum Weitergeben. Zeigt den zuletzt verschenkten
    Code (ist noch keiner verschenkt: gleich den ersten) - NEW CODE macht den nächsten. handle_event gibt
    "done" zurück, wenn man fertig ist (DONE, ESC)."""

    def __init__(self, progress):
        self.progress = progress
        self.time = 0.0
        self.sparks = Sparks()
        self.gift = gifts.last_given(progress) or gifts.give(progress)  # (Nummer, Code) oder None
        center_x = config.WINDOW_WIDTH // 2
        self.buttons = [Button("NEW CODE", (center_x - 120, 530), size=(220, 54), scale=4),
                        Button("DONE", (center_x + 120, 530), size=(200, 54), scale=4)]
        self.focus = 1
        self.stone = pygame.transform.scale(StoneLook("vextail").idle,
                                            (int(config.PLAYER_SIZE) * 3, int(config.PLAYER_SIZE) * 3))
        self.code_box = pygame.Rect(0, 0, 620, 84)
        self.code_box.center = (center_x, 318)
        if self.gift is not None:
            self._celebrate()

    def _celebrate(self):
        self.sparks.burst(self.code_box, [VEXTAIL_GOLD, VEXTAIL_ORANGE, (255, 255, 255)], count=40, speed=(80, 300))

    def _press(self, index):
        self.buttons[index].press(self.sparks)
        if index == 1:
            return "done"
        new = gifts.give(self.progress)
        if new is not None:
            self.gift = new
            self._celebrate()
        return None

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
                return "done"
            if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                return self._press(self.focus)
            if event.key in (pygame.K_LEFT, pygame.K_a):
                self.focus = 0
            elif event.key in (pygame.K_RIGHT, pygame.K_d):
                self.focus = 1
            elif event.key == pygame.K_TAB:
                self.focus = 1 - self.focus
        elif event.type == pygame.MOUSEMOTION:
            for i, button in enumerate(self.buttons):
                if button.contains(event.pos):
                    self.focus = i
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for i, button in enumerate(self.buttons):
                if button.contains(event.pos):
                    self.focus = i
                    return self._press(i)
        return None

    def update(self, delta):
        self.time += delta
        self.buttons[0].enabled = gifts.codes_left(self.progress) > 0
        for i, button in enumerate(self.buttons):
            button.focused = (i == self.focus)
            button.update(delta)
        self.sparks.update(delta)

    def render(self, surface):
        shade = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        shade.fill((0, 0, 0, 170))
        surface.blit(shade, (0, 0))
        add_halo(surface, CARD, VEXTAIL_ORANGE, 0.3, spread=18)
        surface.blit(panel(CARD.width, CARD.height, PANEL_THEME, depth=2), CARD.topleft)
        center_x = config.WINDOW_WIDTH // 2
        draw_text(surface, "GIFT VEXTAIL", (center_x, 70), 6, VEXTAIL_GOLD, VEXTAIL_ORANGE,
                  0.6 + 0.2 * math.sin(self.time * 2.5))
        bob = int(3 * math.sin(self.time * 3))
        surface.blit(self.stone, self.stone.get_rect(center=(center_x, 166 + bob)))

        add_halo(surface, self.code_box, VEXTAIL_GOLD, 0.35 + 0.1 * math.sin(self.time * 4), spread=16)
        surface.blit(panel(self.code_box.width, self.code_box.height, BOX_THEME, depth=2), self.code_box.topleft)
        if self.gift is None:
            draw_text(surface, "NO CODES LEFT", self.code_box.center, 4, (176, 176, 184))
        else:
            number, code = self.gift
            draw_text(surface, f"CODE {number} OF {gifts.CODE_COUNT - 1}", (center_x, 250), 2, COLOR_HIGHLIGHT)
            text = gifts.pretty(code)
            draw_text(surface, text, (self.code_box.centerx, self.code_box.centery - 2),
                      fit_scale(text, self.code_box.width - 40, 5), (255, 255, 255))
        draw_text(surface, "GIVE THIS CODE TO A FRIEND - ONLY YOU CAN MAKE THEM", (center_x, 390),
                  fit_scale("GIVE THIS CODE TO A FRIEND - ONLY YOU CAN MAKE THEM", 760, 2), (255, 255, 255))
        draw_text(surface, "THEY OPEN SKINS, CHOOSE VEXTAIL AND TYPE IT IN", (center_x, 420),
                  fit_scale("THEY OPEN SKINS, CHOOSE VEXTAIL AND TYPE IT IN", 760, 2), (255, 255, 255))
        draw_text(surface, f"{gifts.codes_left(self.progress)} NEW CODES LEFT", (center_x, 462), 2, COLOR_HIGHLIGHT)
        for button in self.buttons:
            button.render(surface)
        self.sparks.render(surface)
