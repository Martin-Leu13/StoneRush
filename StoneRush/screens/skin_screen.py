"""
Skin-Menü (Knopf SKINS auf dem Titelbildschirm): Oben dasht der Stein hin und her - so sieht man
sich und seine Spur beim Dash. Darunter wählt man den Skin und die Dash-Spur (skins.py).

Gesperrtes hat ein Schloss: Dafür muss man erst den passenden Boss besiegen (die Zeile darunter
sagt, welchen). Auch Gesperrtes kann man sich in der Vorschau schon ansehen. Was man wählt, wird
gleich gespeichert (progress.py) und gilt ab dem nächsten Level.

Neu Freigeschaltetes hat einen roten Punkt - bis man es auswählt (Maus darüber, Pfeiltasten oder
antippen). Dann platzt der Punkt und es ist nicht mehr neu (progress.py: "seen").

Den Skin VEXTAIL haben nur Martin und die Spieler, denen er folgt (gifts.py).

Die Kacheln sind immer gleich groß. Passen nicht alle in eine Reihe, scrollt die Reihe nach links
und rechts: ziehen (Maus / Finger), Mausrad, Pfeiltasten - oder die Pfeile am Rand antippen. Die
Pfeile zeigen, dass dort noch mehr kommt (mit rotem Punkt, wenn dort etwas Neues ist).

Steuerung: Pfeiltasten + ENTER (oder Maus / Finger), ESC = zurück zum Titelbildschirm.
"""
import math
import pygame
from screens.base_screen import BaseScreen
from screens.ui import (Button, Delayed, Sparks, draw_text, draw_icon, draw_new_dot, panel, add_halo, fit_scale,
                        U, DEPTH, THEMES, PRESS_DOWN, COLOR_HIGHLIGHT, GLOW_GOLD)
from entities.rock_look import RockLook
from particle_system import ParticleSystem
from sprite_manager import SpriteManager
from world.sky import Sky
import skins
import config

PREVIEW = pygame.Rect(100, 92, 600, 180)  # die Vorschau auf dem Bildschirm
ZOOM = 2  # ... doppelt so groß wie im Spiel
GROUND = 22  # Spiel-Pixel: so hoch ist der Boden in der Vorschau
DASH_FROM, DASH_TO = 40, 190  # Spiel-Pixel: zwischen hier und da dasht der Stein hin und her
STAND_TIME = 0.7  # s steht er, dann dasht er (so lange wie im Spiel)
TILE_SIZE = (142, 54)  # so groß ist jede Kachel (immer gleich groß) ...
TILE_GAP = 12
VISIBLE = 5  # ... so viele passen nebeneinander - sind es mehr, scrollt die Reihe nach links / rechts
STEP = TILE_SIZE[0] + TILE_GAP  # px: eine Kachel weiter
DRAG_START = 8  # px: so weit muss man ziehen, damit es Scrollen statt Antippen ist
SCROLL_SPEED = 14  # so schnell gleitet die Reihe an ihren Platz
NAME_SCALE = 2  # Schriftgröße der Namen auf den Kacheln (lange Namen: zwei Zeilen)
ROWS = [("SKIN", skins.SKINS, "skin", 342), ("DASH TRAIL", skins.TRAILS, "trail", 438)]
BACK_ROW = len(ROWS)
PANEL_THEME = ((70, 70, 70), (62, 62, 62), (255, 126, 0), None)  # dunkler Stein mit orangem Rand
VEXTAIL_GOLD, VEXTAIL_ORANGE = skins.GIFT_COLORS


class SkinScreen(BaseScreen):
    """Skins und Dash-Spuren"""

    def __init__(self, game, back=None):
        super().__init__(game)
        self.back = back or game.show_title  # BACK führt hierhin (vom ACCOUNT: zurück zum ACCOUNT)
        self.time = 0.0
        self.sparks = Sparks()
        self.delayed = Delayed()
        self.back_button = Button("BACK", (config.WINDOW_WIDTH // 2, 545), size=(201, 54), scale=4)
        self.tiles = [[] for _ in ROWS]  # pro Zeile: Rechtecke der Kacheln (wandern beim Scrollen mit)
        self.scroll = [0.0] * len(ROWS)  # px: so weit ist jede Reihe nach links geschoben ...
        self.scroll_to = [0.0] * len(ROWS)  # ... und dahin gleitet sie (immer genau an eine Kachel)
        self.press = None  # Maus / Finger gedrückt: [Zeile, Kachel oder None, x, scroll, wird gezogen?]
        chosen = skins.find(skins.SKINS, skins.chosen_skin())
        self.focus = (0, skins.SKINS.index(chosen))
        for row in range(len(ROWS)):
            self._reveal(row, self._chosen_col(row))  # das Gewählte ist gleich zu sehen
        self.scroll = list(self.scroll_to)
        self._layout()
        self.tile_anim = {}  # (Zeile, Spalte) -> ["press" oder "denied", Sekunden]
        self.new = skins.new_keys(getattr(game, "progress", None))  # NEU freigeschaltet: roter Punkt (skins.key)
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

    # ------------------------------------------------------------------ Scrollen

    @staticmethod
    def _max_scroll(row):
        return max(0, len(ROWS[row][1]) - VISIBLE) * STEP

    @staticmethod
    def _view(row):
        """Der sichtbare Streifen einer Reihe (links und rechts daneben: die Pfeile)"""
        count = min(VISIBLE, len(ROWS[row][1]))
        width = count * TILE_SIZE[0] + (count - 1) * TILE_GAP
        return pygame.Rect((config.WINDOW_WIDTH - width) // 2, ROWS[row][3] - TILE_SIZE[1] // 2,
                           width, TILE_SIZE[1])

    def _layout(self):
        """Wo die Kacheln gerade sind"""
        for row in range(len(ROWS)):
            view = self._view(row)
            left = view.left - int(round(self.scroll[row]))
            self.tiles[row] = [pygame.Rect(left + col * STEP, view.top, *TILE_SIZE)
                               for col in range(len(ROWS[row][1]))]

    def _scroll_row(self, row, target):
        self.scroll_to[row] = float(max(0, min(self._max_scroll(row), target)))

    def _first(self, row):
        """Die erste ganz sichtbare Kachel (wenn die Reihe an ihrem Platz ist)"""
        return int(round(self.scroll_to[row] / STEP))

    def _reveal(self, row, col):
        """Die Reihe so scrollen, dass diese Kachel ganz zu sehen ist"""
        first = min(self._first(row), col)
        first = max(first, col - VISIBLE + 1)
        self._scroll_row(row, first * STEP)

    def _scroll_steps(self, row, steps):
        self._scroll_row(row, (self._first(row) + steps) * STEP)

    def _can_scroll(self, row, direction):
        if direction < 0:
            return self.scroll_to[row] > 0
        return self.scroll_to[row] < self._max_scroll(row)

    def _arrow_rect(self, row, direction):
        """Der Rand neben den Kacheln: Dort ist der Pfeil - antippen scrollt eine Kachel weiter"""
        view = self._view(row)
        if direction < 0:
            return pygame.Rect(0, view.top, view.left, view.height)
        return pygame.Rect(view.right, view.top, config.WINDOW_WIDTH - view.right, view.height)

    def _row_at(self, pos):
        for row in range(len(ROWS)):
            view = self._view(row)
            if view.top <= pos[1] < view.bottom and 0 <= pos[0] < config.WINDOW_WIDTH:
                return row
        return None

    # ------------------------------------------------------------------ Auswahl

    def _progress(self):
        return self.game.progress

    def _item(self, row, col):
        return ROWS[row][1][col]

    def _key(self, row, col):
        return skins.key(ROWS[row][2], self._item(row, col))

    def _dot_center(self, rect):
        return rect.right - 4, rect.top + 4

    def _check_seen(self):
        """Neues, das man gerade auswählt, ist angeschaut: der rote Punkt platzt"""
        self.new = skins.new_keys(self._progress())
        row, col = self.focus
        if row == BACK_ROW or self._key(row, col) not in self.new:
            return
        self.new.discard(self._key(row, col))
        mark_seen = getattr(self._progress(), "mark_seen", None)
        if mark_seen is not None:
            mark_seen({self._key(row, col)})
        self.sparks.burst(self._dot_center(self.tiles[row][col]), [(255, 0, 13), (153, 0, 48), (255, 255, 255)],
                          count=16, speed=(60, 200), size=(2, 5), gravity=300)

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
        if event.type == pygame.MOUSEMOTION:
            if self.press is not None:
                self._drag(event.pos)
                return
            hovered = self._item_at(event.pos)
            if hovered is not None:
                self.focus = hovered
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self._press(event.pos)
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self._release(event.pos)
        elif event.type == pygame.MOUSEWHEEL:
            row = self._row_at(pygame.mouse.get_pos())  # die Reihe unter der Maus ...
            if row is None:
                row = self.focus[0] if self.focus[0] < BACK_ROW else 0  # ... sonst die ausgewählte
            steps = event.x if event.x else -event.y
            if steps:
                self._scroll_steps(row, 1 if steps > 0 else -1)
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
        for row, rects in enumerate(self.tiles):
            view = self._view(row)
            if not view.left <= pos[0] < view.right:
                continue  # (halb hinausgeschobene Kacheln: nur, was man von ihnen sieht)
            for col, rect in enumerate(rects):
                if rect.collidepoint(pos):
                    return (row, col)
        return None

    def _press(self, pos):
        """Maus / Finger runter: BACK gleich - eine Kachel erst beim Loslassen (vielleicht wird gezogen)"""
        if self.back_button.contains(pos):
            self.focus = (BACK_ROW, 0)
            self._activate()
            return
        for row in range(len(ROWS)):
            for direction in (-1, 1):
                if self._can_scroll(row, direction) and self._arrow_rect(row, direction).collidepoint(pos):
                    self._scroll_steps(row, direction)  # Pfeil: eine Kachel weiter
                    return
        row = self._row_at(pos)
        if row is None:
            return
        tile = self._item_at(pos)
        if tile is not None:
            self.focus = tile
        self.press = [row, tile, pos[0], self.scroll[row], False]

    def _drag(self, pos):
        """Gezogen: die Reihe folgt dem Finger"""
        row, tile, x, start, dragging = self.press
        if self._max_scroll(row) == 0 or (not dragging and abs(pos[0] - x) <= DRAG_START):
            return  # (die Reihe passt ganz auf den Bildschirm - oder noch nicht weit genug gezogen)
        self.press[4] = True
        self.scroll[row] = max(0.0, min(float(self._max_scroll(row)), start - (pos[0] - x)))
        self.scroll_to[row] = self.scroll[row]
        self._layout()

    def _release(self, pos):
        if self.press is None:
            return
        row, tile, x, start, dragging = self.press
        self.press = None
        if dragging:  # an einer Kachel einrasten - weiter in die Richtung, in die man geschoben hat
            first = self.scroll[row] / STEP
            moved = self.scroll[row] - start
            if abs(moved) > STEP * 0.2:
                first = math.ceil(first) if moved > 0 else math.floor(first)
            self._scroll_row(row, round(first) * STEP)
        elif tile is not None and self._item_at(pos) == tile:
            self.focus = tile
            self._activate()

    def _move(self, key):
        row, col = self.focus
        if key in (pygame.K_LEFT, pygame.K_a) and row < BACK_ROW:
            col = max(0, col - 1)
        elif key in (pygame.K_RIGHT, pygame.K_d) and row < BACK_ROW:
            col = min(len(ROWS[row][1]) - 1, col + 1)
        elif key in (pygame.K_UP, pygame.K_w) and row > 0:
            row -= 1
            col = self._chosen_col(row) if row < BACK_ROW else 0
        elif key in (pygame.K_DOWN, pygame.K_s, pygame.K_TAB) and row < BACK_ROW:
            row += 1
            col = self._chosen_col(row) if row < BACK_ROW else 0
        self.focus = (row, col)
        if row < BACK_ROW:
            self._reveal(row, col)  # die Reihe scrollt mit

    def _chosen_col(self, row):
        """In einer Zeile: die Spalte des Gewählten (dort landet man mit hoch / runter)"""
        for col in range(len(ROWS[row][1])):
            if self._is_chosen(row, col):
                return col
        return 0

    def _activate(self):
        row, col = self.focus
        if row == BACK_ROW:
            self.back_button.press(self.sparks)
            self.delayed.start(self.back)
            return
        item = self._item(row, col)
        rect = self.tiles[row][col]
        if not skins.is_unlocked(item, self._progress()):
            # gesperrt: Kachel schüttelt sich (nein!)
            self.tile_anim[(row, col)] = ["denied", 0.0]
            self.sparks.burst(rect.inflate(-60, -20), [(255, 0, 13), (153, 0, 48)], count=10,
                              speed=(40, 140), gravity=200)
            return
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

    # ------------------------------------------------------------- Update/Render

    def update(self, delta):
        self.time += delta
        self.sky.update(delta)
        self.back_button.focused = (self.focus[0] == BACK_ROW)
        self.back_button.update(delta)
        for anim in self.tile_anim.values():
            anim[1] += delta
        self.tile_anim = {k: a for k, a in self.tile_anim.items() if a[1] < 0.6}
        for row in range(len(ROWS)):
            if self.press is not None and self.press[0] == row and self.press[4]:
                continue  # (wird gerade gezogen: folgt dem Finger)
            gap = self.scroll_to[row] - self.scroll[row]
            self.scroll[row] = (self.scroll_to[row] if abs(gap) < 0.5 else
                                self.scroll[row] + gap * min(1.0, delta * SCROLL_SPEED))
        self._layout()
        self._update_preview(delta)
        self._check_seen()
        self.sparks.update(delta)
        self.delayed.update(delta)

    def _rock(self):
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
            self.look = RockLook(*key)
            self.particles.clear()
        x, right, dashing = self._rock()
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
            self._render_row(surface, row)

        draw_text(surface, self._info(), (center_x, 492), fit_scale(self._info(), 760, 2), (255, 255, 255))
        self.back_button.render(surface)
        self.sparks.render(surface)

    def _info(self):
        row, col = self.focus
        if row == BACK_ROW:
            return "BACK TO THE TITLE SCREEN"
        item = self._item(row, col)
        what = "SKIN" if ROWS[row][2] == "skin" else "TRAIL"
        if not skins.is_unlocked(item, self._progress()):
            return f"LOCKED - {skins.unlock_text(item, self._progress())}"
        if self._is_chosen(row, col):
            return f"{item['name']} {what} - SELECTED"
        return f"{item['name']} {what} - {'TAP' if self.uses_touch() else 'PRESS ENTER'} TO SELECT"

    def _render_preview(self, surface):
        frame = PREVIEW.inflate(4 * U, 4 * U)
        add_halo(surface, frame, GLOW_GOLD, 0.25, spread=16)
        surface.blit(panel(frame.width, frame.height, PANEL_THEME, depth=2), frame.topleft)

        small = self.preview
        small.blit(self.preview_back, (0, 0))
        x, right, dashing = self._rock()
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

    @staticmethod
    def _draw_name(surface, name, center, width, color, glow=None):
        """Name auf einer Kachel - ist er zu lang für eine Zeile (z.B. WRONG LEVEL), in zwei Zeilen"""
        lines = [name]
        scale = fit_scale(name, width, NAME_SCALE)
        if scale < NAME_SCALE and " " in name:
            lines = name.split(" ", 1)
            scale = min(fit_scale(line, width, NAME_SCALE) for line in lines)
        for i, line in enumerate(lines):
            y = center[1] - 1 + (i - (len(lines) - 1) / 2) * 8 * scale
            draw_text(surface, line, (center[0], int(round(y))), scale, color, glow, 0.8)

    def _render_row(self, surface, row):
        """Die Kacheln einer Reihe - scrollt sie, nur im sichtbaren Streifen (dazu die Pfeile)"""
        if self._max_scroll(row) == 0:
            for col in range(len(ROWS[row][1])):
                self._render_tile(surface, row, col)
            return
        view = self._view(row)
        clip = pygame.Rect(view.left - TILE_GAP + 1, view.top - 24, view.width + 2 * TILE_GAP - 2, view.height + 48)
        old_clip = surface.get_clip()
        surface.set_clip(clip.clip(old_clip))
        for col, rect in enumerate(self.tiles[row]):
            if rect.right > clip.left - 20 and rect.left < clip.right + 20:
                self._render_tile(surface, row, col)
        surface.set_clip(old_clip)
        first = self._first(row)
        for direction in (-1, 1):
            if not self._can_scroll(row, direction):
                continue
            area = self._arrow_rect(row, direction)
            nudge = int(round(2 * (0.5 + 0.5 * math.sin(self.time * 5)))) * direction  # wippt nach außen
            draw_icon(surface, "arrow_right", (area.centerx + nudge, area.centery), 2, flip=direction < 0)
            hidden = range(0, first) if direction < 0 else range(first + VISIBLE, len(ROWS[row][1]))
            if any(self._key(row, col) in self.new for col in hidden):  # dort ist etwas NEU
                draw_new_dot(surface, (area.centerx, area.top - 4), self.time)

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
            self._draw_name(surface, name, body.center, rect.width - 30, color, glow)
        else:
            draw_icon(surface, "lock", (body.left + 20, body.centery + 1), 2)
            self._draw_name(surface, name, (body.centerx + 13, body.centery), rect.width - 42, (176, 176, 184))
        if chosen:
            draw_icon(surface, "check", (body.right - 8, body.top + 6), 2)
        if self._key(row, col) in self.new:
            draw_new_dot(surface, self._dot_center(rect.move(shake, lift)), self.time)
