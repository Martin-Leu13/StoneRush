"""
Levelauswahl: eine Seite pro Welt (Welt 1: Level 1-10, Welt 2: Level 11-20), gesperrte Level
mit Schloss. Die Pfeile links und rechts neben den Kacheln (oder die Pfeiltasten am Rand der
Kacheln) blättern zur anderen Welt - im Hintergrund ist dann deren Landschaft.
Welt 7 (FINAL) hat nur ein Level: eine große Kachel in der Mitte, auf der "FINAL" steht (dahinter
die Steinberge, schon etwas schwarz-lila: dort wartet THE CORRUPTOR).
"""
import math
import pygame
from screens.base_screen import BaseScreen
from screens.ui import (Button, Delayed, Sparks, draw_text, draw_icon, panel, add_halo, fit_scale,
                        U, DEPTH, THEMES, PRESS_DOWN, COLOR_HIGHLIGHT, GLOW_GOLD)
from world.sky import Sky
from world.biome import world_of, first_level, world_name, world_biome, FINAL_NAME
import config
import sound_effects


class LevelSelectScreen(BaseScreen):
    """Levelauswahl"""

    COLUMNS = 5
    TILE_SIZE = 99  # (ein Vielfaches der UI-Pixel, siehe screens/ui.py)
    TILE_GAP = 24
    GRID_TOP = 160
    ARROW_SIZE = (44, 64)
    # Auswahl-Werte, die kein Level sind
    BACK = 0  # BACK-Button
    PREV_WORLD = -1  # Pfeil links: vorige Welt
    NEXT_WORLD = -2  # Pfeil rechts: nächste Welt

    def __init__(self, game, selected=None):
        super().__init__(game)
        progress = game.progress
        if selected is None or not 1 <= selected <= config.LEVEL_COUNT:
            selected = progress.unlocked_level
        self.selected = selected
        self.last_tile = selected  # wohin "hoch" vom BACK-Button aus springt
        self.world = world_of(selected)  # angezeigte Welt (Seite)
        self.sky = None

        # Die Kacheln jeder Welt liegen an denselben Stellen (es wird immer nur eine Welt gezeigt)
        grid_width = self.COLUMNS * self.TILE_SIZE + (self.COLUMNS - 1) * self.TILE_GAP
        rows = (config.LEVELS_PER_WORLD + self.COLUMNS - 1) // self.COLUMNS
        grid_height = rows * self.TILE_SIZE + (rows - 1) * self.TILE_GAP
        left = (config.WINDOW_WIDTH - grid_width) // 2
        self.tiles = {}
        for n in range(1, config.LEVEL_COUNT + 1):
            index = (n - 1) % config.LEVELS_PER_WORLD
            col = index % self.COLUMNS
            row = index // self.COLUMNS
            x = left + col * (self.TILE_SIZE + self.TILE_GAP)
            y = self.GRID_TOP + row * (self.TILE_SIZE + self.TILE_GAP)
            self.tiles[n] = pygame.Rect(x, y, self.TILE_SIZE, self.TILE_SIZE)
        if config.FINAL_LEVEL in self.tiles:
            # Das Level FINAL: eine große Kachel in der Mitte (3 Kacheln breit, 2 hoch)
            width = 3 * self.TILE_SIZE + 2 * self.TILE_GAP
            self.tiles[config.FINAL_LEVEL] = pygame.Rect((config.WINDOW_WIDTH - width) // 2, self.GRID_TOP,
                                                         width, grid_height)
        arrow_w, arrow_h = self.ARROW_SIZE
        arrow_y = self.GRID_TOP + grid_height // 2 - arrow_h // 2
        self.arrows = {
            self.PREV_WORLD: pygame.Rect(left - 30 - arrow_w, arrow_y, arrow_w, arrow_h),
            self.NEXT_WORLD: pygame.Rect(left + grid_width + 30, arrow_y, arrow_w, arrow_h),
        }
        self.dots_y = self.GRID_TOP + grid_height + 18  # Punkte: welche Seite gerade zu sehen ist
        self.back_button = Button("BACK", (config.WINDOW_WIDTH // 2, 530), size=(201, 60), scale=4)

        # Animationen
        self.time = 0.0
        self.sparks = Sparks()
        self.delayed = Delayed()  # Aktion kurz nach dem Drücken (Animation ansehen)
        self.tile_anim = {}  # Level -> ["press" oder "denied", Sekunden]
        self.arrow_anim = {}  # Pfeil -> Sekunden seit dem Drücken
        self.slide = 0.0  # Kacheln gleiten beim Weltwechsel herein (+1 von rechts, -1 von links)

    def show(self):
        self.sky = Sky.shared(biome=world_biome(self.world))  # Hintergrund der Welt (Wolken bzw. Blätter)
        self.overlay = pygame.Surface((config.WINDOW_WIDTH, config.WINDOW_HEIGHT), pygame.SRCALPHA)
        self.overlay.fill((0, 0, 0, 130))

    # ------------------------------------------------------------------ Welten

    def _world_levels(self, world=None):
        """Die Level einer Welt (Standard: die angezeigte)"""
        first = first_level(world or self.world)
        return range(first, min(config.LEVEL_COUNT, first + config.LEVELS_PER_WORLD - 1) + 1)

    def _has_world(self, item):
        """Gibt es die Welt, zu der der Pfeil blättert?"""
        if item == self.PREV_WORLD:
            return self.world > 1
        return self.world < config.WORLD_COUNT

    def _go_to_world(self, world, level=None):
        """Andere Welt zeigen. level: dieses Level auswählen (sonst dasselbe Feld wie bisher)"""
        if not 1 <= world <= config.WORLD_COUNT or world == self.world:
            return
        if level is None:
            offset = (self.last_tile - 1) % config.LEVELS_PER_WORLD
            level = first_level(world) + offset
        level = max(first_level(world), min(self._world_levels(world)[-1], level))
        self.slide = 1.0 if world > self.world else -1.0
        self.world = world
        self.last_tile = level
        if self.selected > 0:
            self.selected = level  # Auswahl mit den Tasten: bleibt auf einer Kachel
        elif self.selected < 0 and not self._has_world(self.selected):
            # Mit dem Pfeil zur ersten/letzten Welt geblättert: dahinter gibt es keine Welt mehr und
            # der Pfeil ist weg - dann ist die Kachel ausgewählt (sonst stürzte das Spiel hier ab)
            self.selected = level
        if self.sky is not None:
            self.sky = Sky.shared(biome=world_biome(world))

    # ------------------------------------------------------------------ Eingabe

    def handle_event(self, event):
        if self.delayed.busy:
            return  # ein Knopf oder Level wurde gerade gedrückt
        if event.type == pygame.MOUSEMOTION:
            hovered = self._item_at(event.pos)
            if hovered is not None:
                self._select(hovered)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            clicked = self._item_at(event.pos)
            if clicked is not None:
                self._select(clicked)
                self._activate(clicked)
        elif event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
                self._activate(self.BACK)
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                self._activate(self.selected)
            elif event.key == pygame.K_PAGEUP:
                self._go_to_world(self.world - 1)
            elif event.key == pygame.K_PAGEDOWN:
                self._go_to_world(self.world + 1)
            else:
                self._move(event.key)

    def _item_at(self, pos):
        if self.back_button.contains(pos):
            return self.BACK
        for item, rect in self.arrows.items():
            if self._has_world(item) and rect.collidepoint(pos):
                return item
        for n in self._world_levels():
            if self.tiles[n].collidepoint(pos):
                return n
        return None

    def _select(self, item):
        self.selected = item
        if item > 0:
            self.last_tile = item

    def _move(self, key):
        if self.selected == self.BACK:
            if key == pygame.K_UP:
                self._select(self.last_tile)
            return
        if self.selected < 0:  # ein Pfeil (mit der Maus ausgewählt): jede Pfeiltaste zurück zu den Kacheln
            self._select(self.last_tile)
            return
        first = first_level(self.world)
        count = len(self._world_levels())
        index = self.selected - first
        col, row = index % self.COLUMNS, index // self.COLUMNS
        last_row = (count - 1) // self.COLUMNS
        if key == pygame.K_LEFT:
            if col > 0:
                self._select(self.selected - 1)
            elif self.world > 1:  # am linken Rand: vorige Welt, gleiche Reihe ganz rechts
                self._go_to_world(self.world - 1, first_level(self.world - 1) + row * self.COLUMNS + self.COLUMNS - 1)
        elif key == pygame.K_RIGHT:
            if col < self.COLUMNS - 1 and index + 1 < count:
                self._select(self.selected + 1)
            elif self.world < config.WORLD_COUNT:  # am rechten Rand: nächste Welt, gleiche Reihe ganz links
                self._go_to_world(self.world + 1, first_level(self.world + 1) + row * self.COLUMNS)
        elif key == pygame.K_UP and row > 0:
            self._select(self.selected - self.COLUMNS)
        elif key == pygame.K_DOWN:
            if row < last_row and index + self.COLUMNS < count:
                self._select(self.selected + self.COLUMNS)
            else:
                self.selected = self.BACK

    def _activate(self, item):
        if item == self.BACK:
            self.back_button.press(self.sparks)
            self.delayed.start(self.game.show_title)
        elif item in (self.PREV_WORLD, self.NEXT_WORLD):
            if self._has_world(item):
                self.arrow_anim[item] = 0.0
                rect = self.arrows[item]
                self.sparks.burst(rect, [GLOW_GOLD, COLOR_HIGHLIGHT, (255, 255, 255)], count=14, speed=(60, 200))
                sound_effects.play("click", volume=0.45, limit=2)
                self._go_to_world(self.world - 1 if item == self.PREV_WORLD else self.world + 1)
        elif self.game.progress.is_unlocked(item):
            # Kachel wird eingedrückt, blitzt und sprüht Funken - dann geht es los
            self.tile_anim[item] = ["press", 0.0]
            sound_effects.play("click", volume=0.45, limit=2)
            rect = self.tiles[item]
            theme = THEMES["done" if self.game.progress.is_completed(item) else "button"]
            self.sparks.burst(rect, [theme[2], GLOW_GOLD, COLOR_HIGHLIGHT, (255, 255, 255)], count=40,
                              speed=(120, 380))
            self.delayed.start(lambda: self.game.start_level(item), 0.3)
        else:
            # gesperrt: Kachel schüttelt sich (nein!)
            self.tile_anim[item] = ["denied", 0.0]
            sound_effects.play("locked", volume=0.5, limit=1)
            add_click = getattr(self.game.progress, "add_locked_click", None)
            if add_click is not None:
                add_click()  # nach 100 Mal: Spur WRONG LEVEL (skins.py)
            self.sparks.burst(self.tiles[item].inflate(-40, -40), [(255, 0, 13), (153, 0, 48)], count=10,
                              speed=(40, 140), gravity=200)

    # ------------------------------------------------------------- Update/Render

    def update(self, delta):
        self.time += delta
        self.sky.update(delta)
        self.back_button.focused = (self.selected == self.BACK)
        self.back_button.update(delta)
        for anim in self.tile_anim.values():
            anim[1] += delta
        self.tile_anim = {n: a for n, a in self.tile_anim.items() if a[1] < 0.6}
        self.arrow_anim = {k: t + delta for k, t in self.arrow_anim.items() if t + delta < 0.35}
        self.slide += (0.0 - self.slide) * min(1.0, delta * 14)
        if abs(self.slide) < 0.01:
            self.slide = 0.0
        self.sparks.update(delta)
        self.delayed.update(delta)

    def render(self, surface):
        progress = self.game.progress
        self.sky.render(surface)
        if self._is_final_world():  # dort wartet THE CORRUPTOR: alles schon etwas schwarz-lila
            surface.fill((150, 96, 190), special_flags=pygame.BLEND_RGB_MULT)
        surface.blit(self.overlay, (0, 0))

        center_x = config.WINDOW_WIDTH // 2
        draw_text(surface, "SELECT LEVEL", (center_x, 74), 6, (255, 255, 255), GLOW_GOLD,
                  0.6 + 0.2 * math.sin(self.time * 2.5))
        title = f"WORLD {self.world}: {world_name(self.world)}"
        draw_text(surface, title, (center_x, 128), 3, COLOR_HIGHLIGHT, GLOW_GOLD, 0.7)

        slide_x = int(self.slide * 90)
        for n in self._world_levels():
            self._render_tile(surface, n, self.tiles[n].move(slide_x, 0), progress)
        for item, rect in self.arrows.items():
            if self._has_world(item):
                self._render_arrow(surface, item, rect)
        self._render_dots(surface)

        # Infozeile zur Auswahl
        if self.selected == self.BACK:
            info = "BACK TO THE TITLE SCREEN"
        elif self.selected in (self.PREV_WORLD, self.NEXT_WORLD) and self._has_world(self.selected):
            world = self.world - 1 if self.selected == self.PREV_WORLD else self.world + 1
            info = f"WORLD {world}: {world_name(world)}"
            if not progress.is_unlocked(first_level(world)):
                info += " (LOCKED)"
        elif self.selected < 0:
            info = ""
        elif not progress.is_unlocked(self.selected):
            if self.selected == first_level(self.world) and self.world > 1:
                info = f"LOCKED - COMPLETE WORLD {self.world - 1} FIRST"
            else:
                info = f"LOCKED - COMPLETE LEVEL {self.selected - 1} FIRST"
        elif progress.is_completed(self.selected):
            info = f"{self._level_name(self.selected)} - COMPLETED!"
        else:
            info = f"{self._level_name(self.selected)} - {'TAP' if self.uses_touch() else 'PRESS ENTER'} TO PLAY"
        draw_text(surface, info, (center_x, 432), fit_scale(info, 760, 3), (255, 255, 255))
        draw_text(surface, f"COMPLETED: {len(progress.completed)} / {config.LEVEL_COUNT}",
                  (center_x, 464), 2, (180, 180, 180))

        self.back_button.render(surface)
        self.sparks.render(surface)

    def _is_final_world(self):
        return config.FINAL_LEVEL in self._world_levels()

    @staticmethod
    def _level_name(n):
        return FINAL_NAME if n == config.FINAL_LEVEL else f"LEVEL {n}"

    def _render_tile(self, surface, n, rect, progress):
        unlocked = progress.is_unlocked(n)
        completed = progress.is_completed(n)
        selected = (n == self.selected)
        theme = "locked" if not unlocked else "done" if completed else "button"

        pressed, flash, shake, denied = False, 0.0, 0, 0.0
        anim = self.tile_anim.get(n)
        if anim is not None:
            kind, t = anim
            if kind == "press":
                pressed = t < PRESS_DOWN * 1.5
                flash = max(0.0, 1.0 - t * 3.5)
            else:  # gesperrt: schütteln und rot aufblitzen
                fade = max(0.0, 1.0 - t / 0.5)
                shake = int(math.sin(t * 55) * 7 * fade)
                denied = fade

        final = n == config.FINAL_LEVEL
        if final and unlocked:  # das Level FINAL leuchtet unheimlich lila
            add_halo(surface, rect.move(shake, 0), (168, 92, 255), 0.45 + 0.25 * math.sin(self.time * 2), spread=22)
        lift = 0
        if selected and not pressed:
            lift = -3 - int(2 + 2 * math.sin(self.time * 4))  # ausgewählt: schwebt leicht
            add_halo(surface, rect.move(shake, lift), THEMES[theme][3] or GLOW_GOLD,
                     0.65 + 0.25 * math.sin(self.time * 5), spread=16)
        border = (255, 255, 255) if selected else None
        if denied > 0:
            border = (255, 0, 13)
        image = panel(rect.width, rect.height, theme, pressed, border)
        surface.blit(image, (rect.x + shake, rect.y + lift))
        body = rect.move(shake, lift + (DEPTH * U if pressed else 0))
        inner = body.inflate(-2 * U, -2 * U)
        if flash > 0:
            k = int(200 * flash)
            surface.fill((k, k, k), inner, special_flags=pygame.BLEND_RGB_ADD)
        if denied > 0:
            surface.fill((int(120 * denied), 0, 0), inner, special_flags=pygame.BLEND_RGB_ADD)

        if final:  # große Kachel: "FINAL" statt der Nummer
            if unlocked:
                glow = THEMES[theme][3] if selected else (168, 92, 255)
                draw_text(surface, FINAL_NAME, (body.centerx, body.centery - 4),
                          fit_scale(FINAL_NAME, body.width - 60, 11), (255, 255, 255), glow, 0.8)
            else:
                draw_icon(surface, "lock", (body.centerx, body.centery + 6), 9)
                draw_text(surface, FINAL_NAME, (body.left + 12, body.top + 12), 3, (180, 180, 180), anchor="topleft")
        elif unlocked:
            glow = THEMES[theme][3] if selected else None
            draw_text(surface, str(n), (body.centerx, body.centery - 2), 6, (255, 255, 255), glow, 0.8)
        else:
            draw_icon(surface, "lock", (body.centerx, body.centery + 3), 5)
            draw_text(surface, str(n), (body.left + 8, body.top + 8), 2, (180, 180, 180), anchor="topleft")

        if completed:
            draw_icon(surface, "check", (body.right - 14, body.top + 14), 3)

    def _render_arrow(self, surface, item, rect):
        """Pixel-Pfeil zum Blättern (nach links oder rechts), leuchtet, wenn er ausgewählt ist"""
        left = item == self.PREV_WORLD
        selected = item == self.selected
        direction = -1 if left else 1
        nudge = 0
        t = self.arrow_anim.get(item)
        if t is not None:
            nudge = int(math.sin(t / 0.35 * math.pi) * 12) * direction
        elif selected:
            nudge = int(math.sin(self.time * 6) * 3) * direction
        center = (rect.centerx + nudge, rect.centery)
        if selected:
            colors = {"h": (255, 255, 255), "y": (255, 176, 0)}
            add_halo(surface, pygame.Rect(center[0] - 18, center[1] - 28, 36, 56), GLOW_GOLD,
                     0.7 + 0.3 * math.sin(self.time * 5), spread=14)
        else:
            colors = {"h": (255, 194, 14), "y": (255, 126, 0)}
        draw_icon(surface, "arrow_right", center, 5, colors, flip=left)

    def _render_dots(self, surface):
        """Ein Pixel-Quadrat pro Welt, das der angezeigten Welt leuchtet"""
        if config.WORLD_COUNT < 2:
            return
        spacing = 27
        x0 = config.WINDOW_WIDTH // 2 - (config.WORLD_COUNT - 1) * spacing // 2
        for i in range(config.WORLD_COUNT):
            rect = pygame.Rect(0, 0, 15, 15)
            rect.center = (x0 + i * spacing, self.dots_y)
            current = i + 1 == self.world
            if current:
                add_halo(surface, rect, GLOW_GOLD, 0.8, spread=10)
            surface.fill((0, 0, 0), rect)
            surface.fill(COLOR_HIGHLIGHT if current else (115, 115, 115), rect.inflate(-6, -6))
