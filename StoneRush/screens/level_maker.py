"""
LEVEL MAKER - der Level-Editor im Spiel (CUSTOM LEVELS -> CREATE). Für alle Spieler, auch am Handy:
alles geht mit Antippen und Ziehen. (Martins eigener Editor ist level_editor.py.)

Oben:   BACK, Name des Levels (antippen = umbenennen), UNDO, TEST, PUBLISH
Mitte:  das Level - Werkzeug wählen, dann antippen oder darüber ziehen. Rechte Maustaste löscht.
        Mit MOVE (oder Mausrad, Pfeiltasten, A / D) schiebt man das Level hin und her.
Rechts: die Werkzeuge. Was zu einer Welt gehört, gibt es erst, wenn man diese Welt im normalen
        Spiel geschafft hat (community.WORLD_TOOLS) - sonst ist ein Schloss darauf.
Unten:  Welt (Aussehen und Musik), Länge (100 bis 2000 Blöcke: mit - / + in Zehnerschritten, oder die
        Zahl antippen und genau eintippen) und die Mini-Karte (antippen/ziehen).

Veröffentlichen geht erst, wenn man sein Level im TEST geschafft hat (VERIFIED) - jede Änderung
danach heißt: nochmal testen. Ohne Namen bekommt das Level einen ausgedachten (community.generated_name).
Entwürfe speichert das Spieler-Profil (profiles.py), auch zwischendurch von selbst.

Tasten: Strg+Z rückgängig, T testen, ESC zurück.
Musik: editor.wav (main.py: EDITOR_MUSIC) - beim TEST die Musik der gewählten Welt.
"""
import math
import time
import pygame
from screens.base_screen import BaseScreen
from screens import pixel_font
from screens.ui import (Button, Sparks, draw_text, draw_icon, draw_popped_text, icon, panel, add_halo, fit_scale,
                        lighten, U, COLOR_HIGHLIGHT, GLOW_GOLD)
from screens.custom_ui import (Keyboard, PlayHost, rock_icon, level_picture, draw_picture, draw_face,
                               GRAY, DIM, ERROR_COLOR, GOOD_COLOR, BOX_THEME, CARD_THEME, CARD_HOVER, TAB_THEME)
from screens.game_screen import GameScreen
from sprite_manager import SpriteManager
from entities.enemy import Enemy
from entities.lotus import Lotus
from entities.forest_guard import load_art as load_guard_art
from entities import killer_crystal
from entities import slimer_minion
from entities.shooter import Shooter
from entities.boss import RED as SHOT_RED
from entities.sliding_block import make_images as make_slider_images, DIRECTIONS as SLIDER_DIRECTIONS
from entities import power_up
from world.level import portal_frame, BOSS_TYPES
from world.level_file import (LevelLayout, MIN_WIDTH, MAX_WIDTH, EMPTY, GROUND, CRACKED, SHOOTER, BACK_ROCK,
                              WATER, SUSPICIOUS_WATER, GOAL_WIDTH_CELLS, GOAL_HEIGHT_CELLS)
from world.layout_tools import Placer, BOSS_TOOLS, BACK_TOOLS, WATER_TOOLS, POWERUP_TOOLS, boss_cells
from world.water import water_frame
from world.biome import BIOMES
from world.sky import Sky
from systems.effects import BlockShadows, PortalGlow, shadow_sides, SHADOW_OFFSET
import community
import skins
import config
import sound_effects

CELL = 24  # Pixel pro Feld (im Spiel 32)
ZOOM = CELL / config.BLOCK_SIZE
TOP_H = 52
VIEW = pygame.Rect(0, TOP_H, 680, config.LEVEL_HEIGHT_BLOCKS * CELL)  # das Level
PALETTE = pygame.Rect(VIEW.right, TOP_H, config.WINDOW_WIDTH - VIEW.right, config.WINDOW_HEIGHT - TOP_H)
BOTTOM = pygame.Rect(0, VIEW.bottom, VIEW.width, config.WINDOW_HEIGHT - VIEW.bottom)
MINIMAP = pygame.Rect(428, BOTTOM.y + 8, 244, BOTTOM.height - 16)
NAME_BOX = pygame.Rect(102, 6, 270, 40)
LENGTH_BOX = pygame.Rect(301, BOTTOM.y + 31, 76, 30)  # die Länge (antippen = genau eintippen)
TILE, TILE_STEP = 54, (58, 60)  # Werkzeug-Kacheln rechts (2 Spalten) - passen sie nicht alle, scrollt man
PALETTE_WHEEL_STEP = 40  # px pro Mausrad-Raste in der Werkzeug-Liste
PALETTE_DRAG = 8  # px: so weit muss man in der Werkzeug-Liste ziehen, dann scrollt sie (statt zu wählen)
SCROLL_SPEED = 600  # px/s mit Pfeiltasten
WHEEL_STEP = 3 * CELL
LENGTH_STEP = 10
UNDO_LIMIT = 60
AUTOSAVE_DELAY = 1.0  # so lange nach der letzten Änderung wird der Entwurf gespeichert
PUBLISH_BOX = pygame.Rect(config.WINDOW_WIDTH // 2 - 320, 40, 640, 520)  # Kasten "PUBLISH LEVEL?"
PUBLISH_BUTTON_Y = PUBLISH_BOX.bottom - 46
DIFFICULTY_ROW = 2  # Fokus auf der Reihe mit den Schwierigkeiten (0, 1 = Knöpfe)
DIFFICULTY_NAMES = [entry[0] for entry in community.DIFFICULTIES]


def difficulty_tiles():
    """Die 5 Kacheln zum Aussuchen der Schwierigkeit (Rechtecke)"""
    width, height, gap = 110, 70, 8
    left = config.WINDOW_WIDTH // 2 - (len(DIFFICULTY_NAMES) * (width + gap) - gap) // 2
    return [pygame.Rect(left + i * (width + gap), 336, width, height) for i in range(len(DIFFICULTY_NAMES))]


DARK_BAR = ((34, 32, 42), (28, 26, 34), (70, 66, 84), None)

TOOLS = [  # (id, Name) - zwei nebeneinander, in der Reihenfolge der Welten
    ("move", "MOVE"), ("eraser", "ERASER"),
    ("ground", "GROUND"), ("cracked", "CRACKED BLOCK"),
    ("background", "BACKGROUND"), ("player", "START"),
    ("goal", "GOAL"), ("enemy", "SLIME"),
    ("slimer", "LORD SLIMER"), ("guard", "FOREST GUARD"),
    ("water", "WATER"), ("suspicious", "SUSPICIOUS WATER"),
    ("empress", "WILD EMPRESS"), ("heart", "HEART"),
    ("slider", "SLIDING ROCK"),
    ("demon", "WALL DEMON"), ("alpha", "ALPHA SLIDER"),
    ("desert", "DESERT SLIME"), ("sphere", "MUMMIFIED SPHERE"),
    ("killer", "KILLER CRYSTAL"), ("crystal", "SUPER CRYSTAL"),
    ("shooter", "SHOOTER"), ("minion", "SLIMERS MINION"),
    ("invincible", "INVINCIBLE"),
]
TOOL_NAMES = dict(TOOLS)
LAYER_TOOLS = set(BACK_TOOLS) | set(WATER_TOOLS)  # damit werden die Blöcke durchsichtig
SOLID_CHARS = {GROUND: "ground", CRACKED: "cracked", SHOOTER: "shooter"}  # feste Blöcke (werfen Schatten)
SPARK_COLORS = {  # Funken beim Setzen
    "enemy": [(255, 0, 85), (196, 0, 65), (255, 255, 255)],
    "desert": list(config.DESERT_SLIME_PARTICLE_COLORS),
    "guard": [(60, 200, 90), (255, 220, 120)],
    "water": [(80, 160, 255), (200, 230, 255)], "suspicious": [(98, 200, 60), (255, 160, 220)],
    "player": [(255, 255, 255), COLOR_HIGHLIGHT], "goal": [(0, 230, 70), (255, 255, 255)],
    "slider": [(150, 170, 200), (255, 255, 255)], "alpha": [(146, 107, 183), (255, 200, 255)],
    "slimer": [(255, 126, 0), (255, 194, 14)], "empress": [(255, 90, 160), (60, 200, 90)],
    "demon": [(255, 60, 30), (120, 0, 0)],
    "sphere": [(255, 126, 0), (255, 249, 189)],
    "killer": [killer_crystal.PINK, killer_crystal.YELLOW, (255, 255, 255)],
    "crystal": [killer_crystal.PINK, killer_crystal.PEACH, (255, 255, 255)],
    "invincible": [power_up.COLOR, (255, 140, 230), (255, 255, 255)],
    "heart": power_up.HEART_SPARK_COLORS + [(255, 255, 255)],
    "shooter": [SHOT_RED, (180, 180, 180), (255, 255, 255)],
    "minion": [(255, 0, 85), (180, 180, 180), (255, 126, 0), (255, 242, 0)],
}


def new_draft(biome_id="stone"):
    """Ein neuer, leerer Entwurf: 100 Blöcke lang, nur Start und Ziel"""
    return {"id": f"D{int(time.time() * 1000)}", "name": "", "verified": False, "updated": time.time(),
            "layout": community.empty_layout(MIN_WIDTH, biome_id).to_dict()}


class LevelMakerScreen(BaseScreen):
    MUSIC = "editor"  # hier läuft editor.wav (main.py: open_screen)

    def __init__(self, game, draft=None, back=None):
        super().__init__(game)
        self.back = back  # Bildschirm, zu dem BACK führt (sonst CUSTOM LEVELS -> CREATE)
        self.is_new = draft is None
        self.draft = dict(draft) if draft is not None else new_draft()
        self.layout = LevelLayout.from_dict(self.draft["layout"])
        if self.layout.biome is None:
            self.layout.biome = "stone"
        self.placer = Placer(self.layout)
        self.progress = game.progress
        self.tool = "ground"
        self.scroll_x = self.scroll_target = 0.0
        self.undo_stack = []
        self.stroke = None  # "paint", "erase", "move" oder "minimap" (solange gedrückt)
        self.stroke_snapshot = None
        self.stroke_changed = False
        self.last_cell = None
        self.drag = None  # (Maus-x, scroll_x) beim Schieben
        self.hover_cell = None
        self.hover_tool = None
        self.palette_scroll = 0.0  # so weit (px) ist die Werkzeug-Liste nach unten gescrollt
        self.palette_press = None  # (Maus-y, palette_scroll, Werkzeug) beim Drücken in der Liste
        self.mouse = (0, 0)
        self.save_timer = None  # läuft nach einer Änderung (dann wird gespeichert)
        self.changed = False  # wurde überhaupt etwas geändert (ein neuer, leerer Entwurf wird nicht gespeichert)
        self.version = 0
        self.minimap_version = -1
        self.minimap_timer = 0.0
        self.keyboard = None  # Tastatur: Namen oder Länge eintippen
        self.keyboard_for = None  # "name" oder "length"
        self.confirm = None  # Veröffentlichen: {"name", "request", "pan", "focus", "suggested", "chosen", ...}
        self.message, self.message_color, self.message_timer = "", GRAY, 0.0
        self.celebrate = None  # Sekunden seit "VERIFIED!"
        self.time = 0.0
        self.sparks = Sparks()
        self.art_biome = None
        self.tip = True  # Hinweis, bis man das erste Mal etwas setzt

        self.back_button = Button("BACK", (52, 26), size=(90, 42), scale=3)
        self.undo_button = Button("", (420, 26), size=(66, 42), scale=3, icon_name="undo")
        self.test_button = Button("TEST", (510, 26), size=(102, 42), scale=3)
        self.publish_button = Button("PUBLISH", (689, 26), size=(210, 42), scale=3)
        self.publish_button.text_inset = 36  # links ein Schloss / Haken
        y = BOTTOM.centery
        self.world_prev = Button("<", (24, y), size=(36, 42), scale=3)
        self.world_next = Button(">", (238, y), size=(36, 42), scale=3)
        self.shorter = Button("-", (278, y), size=(36, 42), scale=3)
        self.longer = Button("+", (400, y), size=(36, 42), scale=3)
        self.top_buttons = [self.back_button, self.undo_button, self.test_button, self.publish_button]
        self.bottom_buttons = [self.world_prev, self.world_next, self.shorter, self.longer]
        self.publish_buttons = [Button("CANCEL", (config.WINDOW_WIDTH // 2 - 120, PUBLISH_BUTTON_Y), size=(204, 54), scale=4),
                                Button("PUBLISH", (config.WINDOW_WIDTH // 2 + 120, PUBLISH_BUTTON_Y), size=(204, 54),
                                       scale=4)]

    # ------------------------------------------------------------------ Bilder

    def show(self):
        self._load_art()
        self._load_biome_art()

    def _load_art(self):
        if getattr(self, "img", None) is not None:
            return
        scale = pygame.transform.scale
        self.img = {}
        for tool, sprite in (("enemy", "enemy"), ("desert", "desert_slime")):
            image = Enemy.make_sprite(config.ENEMY_SPRITE_SCALE, sprite)
            if image is None:
                image = pygame.Surface((CELL - 4, CELL // 2))
                image.fill(config.COLOR_ENEMY)
            self.img[tool] = self._zoom(image)
        self.img["player"] = rock_icon(skins.chosen_skin(), CELL)
        self.lotus = Lotus.make_sprite()
        if self.lotus is not None:
            self.lotus = self._zoom(self.lotus)
        guard = load_guard_art()
        if guard["frames"] is not None:
            self.guard_frames = [self._zoom(f) for f in guard["frames"][False]]
        else:
            image = pygame.Surface((CELL, CELL))
            image.fill((25, 126, 52))
            self.guard_frames = [image]
        self.guard_body = (guard["body_center"][0] * ZOOM, guard["body_center"][1] * ZOOM)
        self.img["guard"] = self.guard_frames[0]
        self.img["shooter"] = scale(Shooter.images()[(0, 0)], (CELL, CELL))  # Shooter: wie ein Block
        minion = slimer_minion.load_art()  # SLIMERS MINION: das Feuer flackert auch hier
        if minion["frames"] is not None:
            self.minion_frames = [self._zoom(f) for f in minion["frames"][False]]
        else:
            image = pygame.Surface((CELL, CELL * 2 // 3))
            image.fill((180, 180, 180))
            self.minion_frames = [image]
        self.minion_body = (minion["body_center"][0] * ZOOM, minion["body_center"][1] * ZOOM)
        self.img["minion"] = self.minion_frames[0]
        small = killer_crystal.load_art()["small"]  # Killer Crystal: doppelt so groß (bleibt scharf)
        self.img["killer"] = killer_crystal.outlined(scale(small, (small.get_width() * 2, small.get_height() * 2)))
        self.slider_imgs = {}
        for tool, sprite in (("slider", "sliding_block"), ("alpha", "alpha_sliding_block")):
            images = make_slider_images(CELL, sprite)
            self.slider_imgs[tool] = {}
            for direction in SLIDER_DIRECTIONS:
                if images is not None:
                    image = images[direction].copy()
                else:
                    image = pygame.Surface((CELL, CELL))
                    image.fill((110, 130, 160) if tool == "slider" else (146, 107, 183))
                self._arrow(image, direction)
                self.slider_imgs[tool][direction] = image
            self.img[tool] = self.slider_imgs[tool]["right"]
        self.boss_art = {}
        for name, boss_type in BOSS_TYPES.items():
            art = boss_type._load_art()
            frames = [self._zoom(f) for f in art.get("preview") or art["frames"][False]]  # (Super Crystal mit Rand)
            self.boss_art[name] = (frames, boss_type._cfg("FRAME_TIME"))
        goal_size = (GOAL_WIDTH_CELLS * CELL, GOAL_HEIGHT_CELLS * CELL)
        goal = portal_frame(goal_size, ticks=0)
        if goal is None:
            goal = pygame.Surface(goal_size)
            goal.fill(config.COLOR_GOAL)
        self.img["goal"] = goal
        self.img["water"] = water_frame(CELL, True, ticks=0).copy()
        suspicious = pygame.Surface((CELL, CELL), pygame.SRCALPHA)
        if self.lotus is not None:
            suspicious.blit(self.lotus, (0, 3))
        suspicious.blit(self.img["water"], (0, 0))
        self.img["suspicious"] = suspicious
        for name in ("slimer", "empress", "demon", "sphere", "crystal"):
            frame = self.boss_art[name][0][0]
            self.img[name] = frame.subsurface(frame.get_bounding_rect()).copy()
        for tool, kind in POWERUP_TOOLS.items():
            image = power_up.image_of(kind)
            if image is None:
                image = pygame.Surface((power_up.SIZE, power_up.SIZE))
                image.fill(power_up.COLOR)
            self.img[tool] = self._zoom(image)

        self.grid = pygame.Surface((VIEW.width + CELL, VIEW.height), pygame.SRCALPHA)
        for x in range(0, VIEW.width + CELL, CELL):
            self.grid.fill((255, 255, 255, 22), (x, 0, 1, VIEW.height))
        for y in range(0, VIEW.height, CELL):
            self.grid.fill((255, 255, 255, 22), (0, y, VIEW.width + CELL, 1))
        self.lock_icon = icon("lock", 3)

    def _load_biome_art(self):
        biome = community.biome_index_of(self.layout.biome)
        if biome == self.art_biome:
            return
        self.art_biome = biome
        sprites = SpriteManager()
        scale = pygame.transform.scale
        self.sky = Sky(VIEW.size, biome=biome)  # wie im Spiel: Licht, Wolken, Vignette (Wüste: Sonne, Flimmern)
        self.dark = pygame.Surface(VIEW.size, pygame.SRCALPHA)
        self.dark.fill((10, 8, 20, 85))  # etwas dunkler: die Blöcke davor fallen auf
        self.shadows = BlockShadows(CELL, offset=max(2, round(SHADOW_OFFSET * ZOOM)))  # wie im Spiel, kleiner
        self.portal_glow = None  # grünes Leuchten ums Portal (in der Größe des Portal-Bilds)
        for name, sprite in (("ground", "block_ground"), ("cracked", "block_cracked"),
                             ("background", "block_background")):
            self.img[name] = scale(sprites.get_biome_sprite(biome, sprite), (CELL, CELL))
        self.faded = {}
        for name in ("ground", "cracked", "shooter"):
            faded = self.img[name].copy()
            faded.set_alpha(80)
            self.faded[name] = faded
        guard = load_guard_art(BIOMES[biome].get("guard"))  # Zauberberge: Schmetterlingsflügel
        if guard["frames"] is not None:
            self.guard_frames = [self._zoom(f) for f in guard["frames"][False]]
            self.guard_body = (guard["body_center"][0] * ZOOM, guard["body_center"][1] * ZOOM)
            self.img["guard"] = self.guard_frames[0]
        self.icons = {}
        for tool, _ in TOOLS:
            if tool in self.img:
                self.icons[tool] = self._fit(self.img[tool], 38)
        self.icons["move"] = icon("move", 3)
        self.icons["eraser"] = icon("eraser", 4)
        self.ghosts = {}
        self.minimap_version = -1

    @staticmethod
    def _zoom(image):
        w, h = image.get_size()
        return pygame.transform.scale(image, (max(1, round(w * ZOOM)), max(1, round(h * ZOOM))))

    @staticmethod
    def _fit(image, size):
        w, h = image.get_size()
        k = min(size / w, size / h)
        return pygame.transform.scale(image, (max(1, int(w * k)), max(1, int(h * k))))

    @staticmethod
    def _arrow(image, direction):
        """Kleiner weißer Pfeil: in diese Richtung gleitet der Gleitstein"""
        dx, dy = SLIDER_DIRECTIONS[direction]
        c = pygame.Vector2(image.get_width() / 2, image.get_height() / 2)
        d, across = pygame.Vector2(dx, dy), pygame.Vector2(-dy, dx)
        tip, base = c + d * (CELL / 2 - 2), c + d * (CELL / 2 - 7)
        points = [tip, base + across * 4, base - across * 4]
        pygame.draw.polygon(image, (255, 255, 255), points)
        pygame.draw.polygon(image, (0, 0, 0), points, 1)

    def _ghost(self, name, image):
        ghost = self.ghosts.get(name)
        if ghost is None:
            ghost = self.ghosts[name] = image.copy()
            ghost.set_alpha(140)
        return ghost

    # ----------------------------------------------------------------- Zustand

    @property
    def name(self):
        return self.draft.get("name", "")

    @property
    def verified(self):
        return bool(self.draft.get("verified"))

    def tool_locked(self, tool):
        return not community.tool_unlocked(tool, self.progress)

    def _unlock_world(self, tool):
        world = community.WORLD_TOOLS.get(tool)
        return 1 if world is None else world + 1

    def _player(self):
        return self.game.profiles.current

    def _changed(self):
        """Das Level hat sich geändert: nochmal testen, bald speichern"""
        self.version += 1
        self.changed = True
        self.save_timer = AUTOSAVE_DELAY
        if self.verified:
            self.draft["verified"] = False
            self._say("CHANGED - TEST AGAIN BEFORE YOU PUBLISH", GRAY)

    def _save(self):
        """Entwurf ins Spieler-Profil"""
        self.save_timer = None
        if not self.changed and self.is_new:
            return  # leer und unberührt: kein Entwurf
        self.draft["layout"] = self.layout.to_dict()
        self.draft["updated"] = time.time()
        self.game.profiles.save_draft(dict(self.draft))
        self.is_new = False

    def _say(self, text, color=GRAY, seconds=2.6):
        self.message, self.message_color, self.message_timer = text, color, seconds
        if color == ERROR_COLOR:
            sound_effects.play("locked", volume=0.5, limit=1)  # gesperrt / geht nicht

    # ------------------------------------------------------------------ Scrollen

    def _max_scroll(self):
        return max(0, self.layout.width * CELL - VIEW.width)

    def _scroll_to(self, x, instant=False):
        self.scroll_target = max(0.0, min(float(self._max_scroll()), x))
        if instant:
            self.scroll_x = self.scroll_target

    def _cell_at(self, pos):
        if not VIEW.collidepoint(pos):
            return None
        col = int((pos[0] - VIEW.x + self.scroll_x) // CELL)
        row = int((pos[1] - VIEW.y) // CELL)
        return (col, row) if self.layout.in_bounds(col, row) else None

    def _is_solid(self, col, row):
        """Ist dort ein fester Block? (für die Schatten)"""
        layout = self.layout
        return 0 <= col < layout.width and 0 <= row < layout.height and layout.cells[row][col] in SOLID_CHARS

    def _cell_rect(self, col, row, cols=1, rows=1):
        """Feld auf dem Bildschirm"""
        return pygame.Rect(VIEW.x + col * CELL - int(self.scroll_x), VIEW.y + row * CELL, cols * CELL, rows * CELL)

    # ------------------------------------------------------------------ Eingabe

    def handle_event(self, event):
        if self.keyboard is not None:
            self._handle_keyboard(event)
            return
        if self.confirm is not None:
            self._handle_publish(event)
            return
        if event.type == pygame.MOUSEMOTION:
            self.mouse = event.pos
            self._motion(event.pos)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button in (1, 2, 3):
            self.mouse = event.pos
            self._mouse_down(event.pos, event.button)
        elif event.type == pygame.MOUSEBUTTONUP and event.button in (1, 2, 3):
            self._mouse_up()
        elif event.type == pygame.MOUSEWHEEL:
            if PALETTE.collidepoint(self.mouse):
                self._scroll_palette(self.palette_scroll - event.y * PALETTE_WHEEL_STEP)
            else:
                self._scroll_to(self.scroll_target - (event.y - event.x) * WHEEL_STEP)
        elif event.type == pygame.KEYDOWN:
            ctrl = event.mod & pygame.KMOD_CTRL if hasattr(event, "mod") else False
            if event.key == pygame.K_z and ctrl:
                self._undo()
            elif event.key == pygame.K_t:
                self._press(self.test_button, self._start_test)
            elif event.key == pygame.K_ESCAPE:
                self._press(self.back_button, self._leave)
            elif event.key in (pygame.K_HOME,):
                self._scroll_to(0)
            elif event.key in (pygame.K_END,):
                self._scroll_to(self._max_scroll())

    def _press(self, button, action):
        if button.enabled:
            button.press(self.sparks)
            action()
        elif button is self.publish_button:
            action()  # (gesperrt: sagt, dass man erst testen muss)

    def _mouse_down(self, pos, button):
        for b, action in ((self.back_button, self._leave), (self.undo_button, self._undo),
                          (self.test_button, self._start_test), (self.publish_button, self._ask_publish),
                          (self.world_prev, lambda: self._change_world(-1)),
                          (self.world_next, lambda: self._change_world(1)),
                          (self.shorter, lambda: self._resize(-LENGTH_STEP)),
                          (self.longer, lambda: self._resize(LENGTH_STEP))):
            if b.contains(pos):
                if button == 1:
                    self._press(b, action)
                return
        if NAME_BOX.collidepoint(pos) and button == 1:
            self._open_keyboard()
            return
        if LENGTH_BOX.collidepoint(pos) and button == 1:
            self._open_length_keyboard()
            return
        if PALETTE.collidepoint(pos):
            if button == 1:  # Werkzeug wählen beim Loslassen - zieht man, scrollt die Liste
                self.stroke = "palette"
                self.palette_press = (pos[1], self.palette_scroll, self._tool_at(pos), False)
            return
        if MINIMAP.collidepoint(pos) and button == 1:
            self.stroke = "minimap"
            self._scroll_from_minimap(pos)
            return
        if not VIEW.collidepoint(pos):
            return
        if button == 2 or (button == 1 and self.tool == "move"):
            self.stroke = "move"
            self.drag = (pos[0], self.scroll_x)
            return
        self.stroke = "erase" if button == 3 or self.tool == "eraser" else "paint"
        self.placer.begin_stroke(self.tool)
        self.stroke_snapshot = self.layout.copy()
        self.stroke_changed = False
        self.last_cell = None
        self._paint_to(self._cell_at(pos))

    def _motion(self, pos):
        self.hover_cell = self._cell_at(pos)
        self.hover_tool = self._tool_at(pos) if PALETTE.collidepoint(pos) else None
        if self.stroke == "palette" and self.palette_press is not None:
            start_y, start_scroll, tool, dragged = self.palette_press
            if dragged or abs(pos[1] - start_y) > PALETTE_DRAG:
                self.palette_press = (start_y, start_scroll, tool, True)
                self._scroll_palette(start_scroll - (pos[1] - start_y))
        elif self.stroke == "move" and self.drag is not None:
            self._scroll_to(self.drag[1] - (pos[0] - self.drag[0]), instant=True)
        elif self.stroke == "minimap":
            self._scroll_from_minimap(pos)
        elif self.stroke in ("paint", "erase"):
            self._paint_to(self.hover_cell)

    def _mouse_up(self):
        if self.stroke == "palette" and self.palette_press is not None:
            _, _, tool, dragged = self.palette_press
            if tool is not None and not dragged:
                self._select_tool(tool)
            self.palette_press = None
        if self.stroke in ("paint", "erase") and self.stroke_changed:
            self.undo_stack.append(self.stroke_snapshot)
            del self.undo_stack[:-UNDO_LIMIT]
            self._changed()
        self.stroke = None
        self.stroke_snapshot = None
        self.drag = None

    def _paint_to(self, cell):
        """Alle Felder vom letzten bis zu diesem (schnell gezogen: keine Lücken)"""
        if cell is None:
            return
        start = self.last_cell or cell
        steps = max(abs(cell[0] - start[0]), abs(cell[1] - start[1]), 1)
        for i in range(1, steps + 1) if self.last_cell is not None else [steps]:
            c = (round(start[0] + (cell[0] - start[0]) * i / steps), round(start[1] + (cell[1] - start[1]) * i / steps))
            self._apply(c)
        self.last_cell = cell

    def _apply(self, cell):
        tool = self.tool
        if self.stroke == "erase":
            changed = self.placer.erase(*cell)
        else:
            changed = self.placer.apply(tool, *cell)
        if not changed:
            return
        self.stroke_changed = True
        sound_effects.play("place_pop", volume=0.3 if self.stroke == "erase" else 0.4, limit=1)
        self.version += 1
        self.tip = False
        rect = self._cell_rect(*cell)
        if self.stroke == "erase":
            self.sparks.burst(rect, [(200, 200, 210), (140, 140, 150)], count=6, speed=(30, 90), size=(2, 4),
                              gravity=200, life=(0.2, 0.4))
        else:
            colors = SPARK_COLORS.get(tool)
            if colors is None:
                biome = BIOMES[community.biome_index_of(self.layout.biome)]
                base = biome["map"]["ground" if tool != "cracked" else "cracked"]
                colors = [lighten(base, 0.4), (255, 255, 255)]
            self.sparks.burst(rect, colors, count=8, speed=(40, 140), size=(2, 4), gravity=260, up=40,
                              life=(0.25, 0.5))

    def _tool_rect(self, index):
        col, row = index % 2, index // 2
        return pygame.Rect(PALETTE.x + 4 + col * TILE_STEP[0], PALETTE.y + 8 + row * TILE_STEP[1] - int(self.palette_scroll),
                           TILE, TILE)

    @staticmethod
    def _max_palette_scroll():
        rows = (len(TOOLS) + 1) // 2
        return max(0, 8 + rows * TILE_STEP[1] + 2 - PALETTE.height)

    def _scroll_palette(self, value):
        self.palette_scroll = max(0.0, min(float(self._max_palette_scroll()), value))

    def _tool_at(self, pos):
        if not PALETTE.collidepoint(pos):
            return None
        for i, (tool, _) in enumerate(TOOLS):
            if self._tool_rect(i).collidepoint(pos):
                return tool
        return None

    def _select_tool(self, tool):
        rect = self._tool_rect(next(i for i, (t, _) in enumerate(TOOLS) if t == tool))
        if rect.bottom > PALETTE.bottom or rect.top < PALETTE.top:  # halb verdeckt: ganz ins Bild scrollen
            self._scroll_palette(self.palette_scroll + (rect.bottom - PALETTE.bottom + 4 if rect.bottom > PALETTE.bottom
                                                        else rect.top - PALETTE.top - 8))
            rect = self._tool_rect(next(i for i, (t, _) in enumerate(TOOLS) if t == tool))
        if self.tool_locked(tool):
            world = BIOMES[self._unlock_world(tool) - 1]["name"]
            self._say(f"BEAT WORLD {self._unlock_world(tool)} ({world}) TO UNLOCK", ERROR_COLOR)
            return
        self.tool = tool
        self.sparks.burst(rect, [GLOW_GOLD, COLOR_HIGHLIGHT, (255, 255, 255)], count=12, speed=(50, 150), size=(2, 4))

    def _scroll_from_minimap(self, pos):
        k = (pos[0] - MINIMAP.x) / MINIMAP.width
        self._scroll_to(k * self.layout.width * CELL - VIEW.width / 2, instant=True)

    # -------------------------------------------------------------- Aktionen

    def _undo(self):
        if not self.undo_stack:
            self._say("NOTHING TO UNDO")
            return
        self.layout = self.undo_stack.pop()
        self.placer.layout = self.layout
        self._load_biome_art()
        self._scroll_to(self.scroll_target)
        self._changed()

    def _resize(self, step):
        self._set_width(self.layout.width + step)

    def _set_width(self, width):
        """Level genau so lang machen (rechts Spalten dazu oder weg). Gibt False zurück, wenn es nicht geht"""
        if not MIN_WIDTH <= width <= MAX_WIDTH:
            self._say(f"LEVELS ARE {MIN_WIDTH} TO {MAX_WIDTH} BLOCKS LONG", ERROR_COLOR)
            return False
        if width == self.layout.width:
            return True
        longer = width > self.layout.width
        self.undo_stack.append(self.layout.copy())
        self.layout.resize(width)
        self._changed()
        if longer:
            self._scroll_to(self._max_scroll())  # zeigen, wo es Platz gibt
        else:
            self._scroll_to(self.scroll_target)
        self._say(f"{width} BLOCKS - {community.length_name(width)}", (255, 255, 255))
        self.sparks.burst(LENGTH_BOX, [GLOW_GOLD, COLOR_HIGHLIGHT, (255, 255, 255)], count=16)
        return True

    def _worlds(self):
        worlds = community.unlocked_worlds(self.progress)
        current = community.biome_index_of(self.layout.biome)
        return sorted(set(worlds) | {0, current})

    def _change_world(self, step):
        worlds = self._worlds()
        current = community.biome_index_of(self.layout.biome)
        if len(worlds) < 2:
            self._say("BEAT WORLD 2 TO UNLOCK MORE WORLDS", ERROR_COLOR)
            return
        new = worlds[(worlds.index(current) + step) % len(worlds)]
        self.undo_stack.append(self.layout.copy())
        self.layout.biome = BIOMES[new]["id"]
        self._load_biome_art()
        self._changed()
        self._say(BIOMES[new]["name"], COLOR_HIGHLIGHT)

    def _leave(self):
        if self.stroke is not None:
            self._mouse_up()
        self._save()
        if self.back is not None:
            self.game.open_screen(self.back)
        else:
            self.game.show_custom("CREATE")

    # Umbenennen
    def _open_keyboard(self):
        allowed = community.LEVEL_NAME_CHARS

        def only_allowed(text):
            return "".join(c for c in text.upper() if c in allowed)
        self.keyboard = Keyboard("LEVEL NAME", text=self.name, max_length=community.LEVEL_NAME_LENGTH,
                                 char_filter=only_allowed, hint="NO NAME? YOU GET A RANDOM ONE", shade_alpha=225)
        self.keyboard_for = "name"

    # Länge genau eintippen
    def _open_length_keyboard(self):
        def digits(text):
            return "".join(c for c in text if c.isdigit())
        self.keyboard = Keyboard("LEVEL LENGTH", text=str(self.layout.width), max_length=len(str(MAX_WIDTH)), char_filter=digits,
                                 hint=f"{MIN_WIDTH} TO {MAX_WIDTH} BLOCKS - SHORTER CUTS OFF THE RIGHT END",
                                 shade_alpha=225)
        self.keyboard_for = "length"

    def _handle_keyboard(self, event):
        result = self.keyboard.handle_event(event)
        if result == "ok" and self.keyboard_for == "length":
            text = self.keyboard.text
            width = int(text) if text.isdigit() else 0
            if not MIN_WIDTH <= width <= MAX_WIDTH:
                self.keyboard.show_error(f"ONLY {MIN_WIDTH} TO {MAX_WIDTH} BLOCKS")
                return
            self.keyboard = None
            self._set_width(width)
        elif result == "ok":
            self.draft["name"] = community.clean_level_name(self.keyboard.text)
            self.keyboard = None
            self.changed = True
            self._save()
            self.sparks.burst(NAME_BOX, [GLOW_GOLD, COLOR_HIGHLIGHT, (255, 255, 255)], count=20)
        elif result == "cancel":
            self.keyboard = None

    # Testen
    def _start_test(self):
        if self.stroke is not None:
            self._mouse_up()
        self._save()
        host = PlayHost(self.game, self._end_test, test=True)
        screen = GameScreen(host, 1, layout=self.layout.copy(), title=self.name or "TEST")
        host.screen = screen
        self.game.change_screen(screen)

    def _end_test(self, won):
        self.game.open_screen(self)
        if won:
            first = not self.verified
            self.draft["verified"] = True
            self.changed = True
            self._save()
            if first:
                self.celebrate = 0.0
            self._say("VERIFIED! NOW YOU CAN PUBLISH IT", GOOD_COLOR, 4.0)
        else:
            self._say("NOT BEATEN - REACH THE GOAL TO VERIFY", ERROR_COLOR, 3.5)

    # Veröffentlichen
    def _ask_publish(self):
        if not self.verified:
            self._say("BEAT YOUR LEVEL IN TEST FIRST", ERROR_COLOR)
            self.sparks.burst(self.test_button.rect, [GOOD_COLOR, (255, 255, 255)], count=16)
            return
        name = self.name or community.generated_name(self.layout.biome)
        suggested = community.difficulty(self.layout)  # einmal ausrechnen (sucht Wege durchs ganze Level)
        # focus: 0 = CANCEL, 1 = PUBLISH, DIFFICULTY_ROW = die Reihe mit den Schwierigkeiten
        self.confirm = {"name": name, "request": None, "pan": 0.0, "focus": DIFFICULTY_ROW,
                        "picture": level_picture(self.layout, 8), "suggested": suggested, "chosen": suggested,
                        "hover": None}

    def _choose_difficulty(self, name):
        self.confirm["chosen"] = name
        rect = difficulty_tiles()[DIFFICULTY_NAMES.index(name)]
        self.sparks.burst(rect, [community.difficulty_color(name), (255, 255, 255)], count=12)

    def _handle_publish(self, event):
        confirm = self.confirm
        if confirm["request"] is not None:
            return  # wird gerade veröffentlicht
        tiles = difficulty_tiles()
        if event.type == pygame.MOUSEMOTION:
            confirm["hover"] = next((i for i, tile in enumerate(tiles) if tile.collidepoint(event.pos)), None)
            if confirm["hover"] is not None:
                confirm["focus"] = DIFFICULTY_ROW
            for i, button in enumerate(self.publish_buttons):
                if button.contains(event.pos):
                    confirm["focus"] = i
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for i, tile in enumerate(tiles):
                if tile.collidepoint(event.pos):
                    confirm["focus"] = DIFFICULTY_ROW
                    self._choose_difficulty(DIFFICULTY_NAMES[i])
            for i, button in enumerate(self.publish_buttons):
                if button.contains(event.pos):
                    self._answer_publish(i == 1)
        elif event.type == pygame.KEYDOWN:
            in_row = confirm["focus"] == DIFFICULTY_ROW
            number = event.key - pygame.K_1
            if 0 <= number < len(DIFFICULTY_NAMES):  # Tasten 1 bis 5
                confirm["focus"] = DIFFICULTY_ROW
                self._choose_difficulty(DIFFICULTY_NAMES[number])
            elif event.key in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_a, pygame.K_d):
                step = 1 if event.key in (pygame.K_RIGHT, pygame.K_d) else -1
                if in_row:
                    i = DIFFICULTY_NAMES.index(confirm["chosen"]) + step
                    if 0 <= i < len(DIFFICULTY_NAMES):
                        self._choose_difficulty(DIFFICULTY_NAMES[i])
                else:
                    confirm["focus"] = 1 - confirm["focus"]
            elif event.key in (pygame.K_UP, pygame.K_w):
                confirm["focus"] = DIFFICULTY_ROW
            elif event.key in (pygame.K_DOWN, pygame.K_s) and in_row:
                confirm["focus"] = 1
            elif event.key == pygame.K_TAB:  # Reihe -> CANCEL -> PUBLISH -> Reihe
                confirm["focus"] = {DIFFICULTY_ROW: 0, 0: 1}.get(confirm["focus"], DIFFICULTY_ROW)
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                if in_row:
                    confirm["focus"] = 1  # ausgesucht - weiter zu PUBLISH
                else:
                    self._answer_publish(confirm["focus"] == 1)
            elif event.key == pygame.K_ESCAPE:
                self._answer_publish(False)

    def _answer_publish(self, publish):
        if not publish:
            self.publish_buttons[0].press(self.sparks)
            self.confirm = None
            return
        self.publish_buttons[1].press(self.sparks)
        self.confirm["request"] = self.game.community.publish(self._player(), self.layout.to_dict(),
                                                              self.confirm["name"], self.confirm["chosen"])

    def _check_publish(self):
        request = self.confirm["request"] if self.confirm is not None else None
        if request is None or not request.done:
            return
        self.confirm = None
        if request.error:
            self._say(request.error, ERROR_COLOR, 4.0)
            return
        self.game.profiles.delete_draft(self.draft["id"])
        self.game.show_level_page(request.result["id"], back=self.back, published=True)

    # ------------------------------------------------------------- Update

    def update(self, delta):
        self.time += delta
        self.sky.update(delta)  # Wolken, Blätter, Sterne
        keys = pygame.key.get_pressed()
        if self.keyboard is None and self.confirm is None:
            direction = (keys[pygame.K_RIGHT] or keys[pygame.K_d]) - (keys[pygame.K_LEFT] or keys[pygame.K_a])
            if direction:
                self._scroll_to(self.scroll_target + direction * SCROLL_SPEED * delta)
        self.scroll_x += (self.scroll_target - self.scroll_x) * min(1.0, delta * 14)
        if abs(self.scroll_target - self.scroll_x) < 0.5:
            self.scroll_x = self.scroll_target
        if self.save_timer is not None and self.stroke is None:
            self.save_timer -= delta
            if self.save_timer <= 0:
                self._save()
        self.undo_button.enabled = bool(self.undo_stack)
        self.publish_button.enabled = self.verified
        self.publish_button.focused = self.verified and int(self.time * 2) % 2 == 0
        self.test_button.focused = not self.verified and self.version > 0 and int(self.time * 2) % 2 == 0
        worlds = len(self._worlds()) > 1
        self.world_prev.enabled = self.world_next.enabled = worlds
        self.shorter.enabled = self.layout.width > MIN_WIDTH
        self.longer.enabled = self.layout.width < MAX_WIDTH
        hover = self.mouse
        for button in self.top_buttons + self.bottom_buttons:
            if button not in (self.publish_button, self.test_button):
                button.focused = button.enabled and button.contains(hover) and self.keyboard is None
            button.update(delta)
        if self.message_timer > 0:
            self.message_timer -= delta
        if self.celebrate is not None:
            self.celebrate += delta
            if self.celebrate > 3.0:
                self.celebrate = None
        if self.keyboard is not None:
            self.keyboard.update(delta)
        if self.confirm is not None:
            self.confirm["pan"] += delta
            for i, button in enumerate(self.publish_buttons):
                button.focused = i == self.confirm["focus"]
                button.update(delta)
            self._check_publish()
        self.minimap_timer -= delta
        self.sparks.update(delta)

    # ------------------------------------------------------------- Zeichnen

    def render(self, surface):
        self._render_view(surface)
        self._render_top(surface)
        self._render_palette(surface)
        self._render_bottom(surface)
        self.sparks.render(surface)
        self._render_message(surface)
        if self.confirm is not None:
            self._render_publish(surface)
        if self.keyboard is not None:
            self.keyboard.render(surface)

    def _render_view(self, surface):
        layout = self.layout
        surface.set_clip(VIEW)
        self.sky.render(surface.subsurface(VIEW))  # Himmel wie im Spiel
        surface.blit(self.dark, VIEW.topleft)
        scroll = int(self.scroll_x)
        first = max(0, scroll // CELL)
        last = min(layout.width - 1, (scroll + VIEW.width) // CELL)
        ticks = int(self.time * 1000)
        blocks = self.faded if self.tool in LAYER_TOOLS else self.img
        for col in range(first, last + 1):
            x = VIEW.x + col * CELL - scroll
            for row in range(layout.height):
                if layout.back[row][col] == BACK_ROCK:
                    surface.blit(self.img["background"], (x, VIEW.y + row * CELL))
        # (Schatten wie im Spiel - nicht, wenn die Blöcke gerade durchsichtig sind)
        shadows = self.shadows if config.EFFECTS and blocks is self.img else None
        for col in range(first, last + 1):
            x = VIEW.x + col * CELL - scroll
            for row in range(layout.height):
                char = layout.cells[row][col]
                if char not in SOLID_CHARS:
                    continue
                y = VIEW.y + row * CELL
                surface.blit(blocks[SOLID_CHARS[char]], (x, y))
                if shadows is not None:
                    free = shadow_sides(self._is_solid, col, row)
                    if free:
                        shadows.render(surface, x, y, *free)
        surface.blit(self.grid, (VIEW.x - scroll % CELL, VIEW.y))

        def visible(col, margin=2):
            return first - margin <= col <= last + margin

        if layout.boss is None:
            col, row = layout.goal
            image = portal_frame(self.img["goal"].get_size(), ticks) or self.img["goal"]
            pos = (VIEW.x + col * CELL - scroll, VIEW.y + (row + 1) * CELL - image.get_height())
            if config.EFFECTS:  # grünes Leuchten ums Portal (wie im Spiel)
                if self.portal_glow is None:
                    self.portal_glow = PortalGlow(image.get_size())
                self.portal_glow.render(surface, pygame.Rect(pos, image.get_size()))
            surface.blit(image, pos)
        for (col, row), direction in layout.sliders.items():
            if visible(col, 30):
                self._render_slider_path(surface, col, row, direction, scroll)
        for (col, row), direction in layout.sliders.items():
            if visible(col):
                kind = "alpha" if layout.is_alpha_slider((col, row)) else "slider"
                surface.blit(self.slider_imgs[kind][direction], self._cell_rect(col, row))
        for col, row in layout.enemies:
            if visible(col):
                image = self.img["desert" if layout.is_desert_slime((col, row)) else "enemy"]
                hop = abs(math.sin(self.time * 4 + col * 0.7)) * 3
                rect = self._cell_rect(col, row)
                surface.blit(image, (rect.centerx - image.get_width() // 2, rect.bottom - image.get_height() - hop))
        guard = self.guard_frames[ticks // int(config.GUARD_FRAME_TIME * 1000) % len(self.guard_frames)]
        crystal = self.img["killer"]
        minion = self.minion_frames[ticks // int(config.MINION_FRAME_TIME * 1000) % len(self.minion_frames)]
        for col, row in layout.guards:
            if visible(col):
                rect = self._cell_rect(col, row)
                if layout.is_crystal((col, row)):  # Killer Crystal: schwebt in der Mitte des Felds
                    bob = round(math.sin(self.time * 4 + col) * 1.5)
                    surface.blit(crystal, crystal.get_rect(center=(rect.centerx, rect.centery + bob)))
                elif layout.is_minion((col, row)):  # SLIMERS MINION: sein Körper in der Mitte des Felds
                    bob = round(math.sin(self.time * 4 + col) * 1.5)
                    surface.blit(minion, (rect.centerx - self.minion_body[0], rect.centery - self.minion_body[1] + bob))
                else:
                    surface.blit(guard, (rect.centerx - self.guard_body[0], rect.centery - self.guard_body[1]))
        for (col, row), kind in layout.powerups.items():
            if visible(col):
                image = self.img.get(kind, self.img["invincible"])
                rect = self._cell_rect(col, row)
                bob = round(math.sin(self.time * 3 + col) * 1.5)
                glow = power_up.glow_image(0.5 + 0.15 * math.sin(self.time * 5), kind)
                glow = pygame.transform.scale(glow, (int(glow.get_width() * ZOOM), int(glow.get_height() * ZOOM)))
                surface.blit(glow, glow.get_rect(center=(rect.centerx, rect.bottom - image.get_height() // 2 + bob)),
                             special_flags=pygame.BLEND_RGB_ADD)
                surface.blit(image, image.get_rect(midbottom=(rect.centerx, rect.bottom + bob)))
        col, row = layout.player
        surface.blit(self.img["player"], self._cell_rect(col, row))
        if layout.boss is not None:
            frames, frame_time = self.boss_art[layout.boss_type or "slimer"]
            frame = frames[ticks // int(frame_time * 1000) % len(frames)]
            rect = self._cell_rect(*layout.boss)
            surface.blit(frame, frame.get_rect(center=rect.center))

        body, top = water_frame(CELL, False, ticks), water_frame(CELL, True, ticks)
        for col in range(first, last + 1):
            x = VIEW.x + col * CELL - scroll
            for row in range(layout.height):
                water = layout.water[row][col]
                if water in (WATER, SUSPICIOUS_WATER):
                    if water == SUSPICIOUS_WATER and self.lotus is not None:
                        surface.blit(self.lotus, (x, VIEW.y + row * CELL + 3))
                    above = layout.water[row - 1][col] if row > 0 else EMPTY
                    surface.blit(body if above in (WATER, SUSPICIOUS_WATER) else top, (x, VIEW.y + row * CELL))

        self._render_hover(surface)
        surface.set_clip(None)

        # Welches Werkzeug (oben links im Level)
        label = TOOL_NAMES[self.tool]
        pill = pygame.Rect(VIEW.x + 8, VIEW.y + 8, 0, 30)
        pill.width = len(label) * 12 + 50
        surface.blit(panel(pill.width, pill.height, CARD_THEME, depth=1), pill.topleft)
        tool_icon = self.icons.get(self.tool)
        if tool_icon is not None:
            small = self._fit(tool_icon, 22)
            surface.blit(small, small.get_rect(center=(pill.x + 20, pill.centery - 1)))
        draw_text(surface, label, (pill.x + 36, pill.centery - 1), 2, COLOR_HIGHLIGHT, anchor="midleft")
        if self.tip:
            text = "PICK A TOOL ON THE RIGHT, THEN TAP OR DRAG HERE"
            draw_text(surface, text, (VIEW.centerx, VIEW.y + 60), 2, (255, 255, 255), GLOW_GOLD,
                      0.4 + 0.2 * math.sin(self.time * 3))

    def _slider_path(self, col, row, direction):
        dx, dy = SLIDER_DIRECTIONS[direction]
        layout, cells = self.layout, []
        c, r = col + dx, row + dy
        while layout.in_bounds(c, r) and layout.get(c, r) != GROUND and (c, r) not in layout.sliders:
            cells.append((c, r))
            c, r = c + dx, r + dy
        return cells

    def _render_slider_path(self, surface, col, row, direction, scroll):
        for c, r in self._slider_path(col, row, direction):
            rect = self._cell_rect(c, r)
            surface.fill((190, 210, 255), (rect.centerx - 2, rect.centery - 2, 4, 4))

    def _render_hover(self, surface):
        cell = self.hover_cell
        if cell is None or self.stroke in ("move", "minimap") or self.tool == "move" or self.keyboard or self.confirm:
            return
        col, row = cell
        pulse = 0.6 + 0.4 * math.sin(self.time * 8)
        color = (255, 80, 60) if self.tool == "eraser" else tuple(int(c * pulse) for c in (255, 220, 80))
        rect = self._cell_rect(col, row)
        image = None
        if self.tool == "goal":
            gc, gr = self.layout.clamp_goal(col, row)
            rect = self._cell_rect(gc, gr - GOAL_HEIGHT_CELLS + 1, GOAL_WIDTH_CELLS, GOAL_HEIGHT_CELLS)
            image = self.img["goal"]
        elif self.tool in BOSS_TOOLS:
            bc, br = self.layout.clamp_boss(col, row)
            cells = boss_cells((bc, br))
            rect = self._cell_rect(cells[0][0], cells[0][1], 3, 4)
            image = self.img[self.tool]
        elif self.tool in self.img and self.tool not in ("eraser",):
            image = self.img[self.tool]
        if image is not None:
            ghost = self._ghost(self.tool, image)
            surface.blit(ghost, ghost.get_rect(midbottom=rect.midbottom)
                         if self.tool in ("enemy", "desert") or self.tool in POWERUP_TOOLS
                         else ghost.get_rect(center=rect.center))
        pygame.draw.rect(surface, color, rect.inflate(2, 2), 2)

    def _render_top(self, surface):
        surface.blit(panel(config.WINDOW_WIDTH, TOP_H, DARK_BAR, depth=1), (0, 0))
        for button in self.top_buttons:
            button.render(surface)
        # Name des Levels (antippen = umbenennen)
        hover = NAME_BOX.collidepoint(self.mouse) and self.keyboard is None
        if hover:
            add_halo(surface, NAME_BOX, GLOW_GOLD, 0.4, spread=10)
        surface.blit(panel(NAME_BOX.width, NAME_BOX.height, BOX_THEME, depth=1), NAME_BOX.topleft)
        name = self.name or "UNNAMED LEVEL"
        draw_text(surface, name, (NAME_BOX.x + 12, NAME_BOX.centery - 1), fit_scale(name, NAME_BOX.width - 50, 3),
                  (255, 255, 255) if self.name else DIM, anchor="midleft")
        draw_icon(surface, "pencil", (NAME_BOX.right - 20, NAME_BOX.centery), 3)
        # PUBLISH: Haken, wenn geprüft - sonst Schloss
        rect = self.publish_button.rect
        mark = "check" if self.verified else "lock"
        draw_icon(surface, mark, (rect.x + 24, rect.centery + (U * 2 if self.publish_button.pressed else 0) - 1), 2)

    def _render_palette(self, surface):
        surface.blit(panel(PALETTE.width, PALETTE.height, DARK_BAR, depth=1), PALETTE.topleft)
        surface.set_clip(PALETTE.inflate(0, -4))
        for i, (tool, _) in enumerate(TOOLS):
            rect = self._tool_rect(i)
            if rect.bottom < PALETTE.top or rect.top > PALETTE.bottom:
                continue
            locked = self.tool_locked(tool)
            selected = tool == self.tool
            if selected:
                add_halo(surface, rect, GLOW_GOLD, 0.55 + 0.2 * math.sin(self.time * 5), spread=10)
            theme = "focus" if selected else ("locked" if locked else (TAB_THEME if tool != self.hover_tool else "button"))
            surface.blit(panel(rect.width, rect.height, theme, depth=1), rect.topleft)
            image = self.icons.get(tool)
            if image is not None:
                if locked:
                    image = image.copy()
                    image.fill((90, 90, 90), special_flags=pygame.BLEND_RGB_MULT)
                surface.blit(image, image.get_rect(center=rect.center))
            if locked:
                surface.blit(self.lock_icon, self.lock_icon.get_rect(center=(rect.right - 12, rect.bottom - 13)))
        surface.set_clip(None)
        self._render_palette_scroll(surface)
        # Name des Werkzeugs unter der Maus (links neben der Liste)
        if self.hover_tool is not None:
            tool = self.hover_tool
            text = TOOL_NAMES[tool]
            if self.tool_locked(tool):
                text += f" - BEAT WORLD {self._unlock_world(tool)}"
            index = next(i for i, (t, _) in enumerate(TOOLS) if t == tool)
            rect = self._tool_rect(index)
            width = pixel_font.text_width(text, 2) + 20  # (übersetzt vielleicht länger)
            tip = pygame.Rect(PALETTE.x - width - 6, rect.centery - 15, width, 30)
            surface.blit(panel(tip.width, tip.height, CARD_THEME, depth=1), tip.topleft)
            draw_text(surface, text, (tip.centerx, tip.centery - 1), 2,
                      ERROR_COLOR if self.tool_locked(tool) else (255, 255, 255))

    def _render_palette_scroll(self, surface):
        """Scrollt die Werkzeug-Liste: dünner Balken am rechten Rand, Pfeile, wo es weitergeht"""
        most = self._max_palette_scroll()
        if most <= 0:
            return
        track = pygame.Rect(PALETTE.right - 4, PALETTE.y + 6, 3, PALETTE.height - 12)
        thumb_h = max(24, int(track.height * PALETTE.height / (PALETTE.height + most)))
        thumb_y = track.y + int((track.height - thumb_h) * self.palette_scroll / most)
        surface.fill((60, 58, 70), track)
        surface.fill(COLOR_HIGHLIGHT, (track.x, thumb_y, track.width, thumb_h))
        blink = 0.6 + 0.4 * math.sin(self.time * 4)
        color = tuple(int(c * blink) for c in COLOR_HIGHLIGHT)
        cx = PALETTE.centerx - 2
        if self.palette_scroll < most:  # unten geht es weiter
            y = PALETTE.bottom - 4
            pygame.draw.polygon(surface, (0, 0, 0), [(cx - 10, y - 9), (cx + 10, y - 9), (cx, y + 1)])
            pygame.draw.polygon(surface, color, [(cx - 7, y - 7), (cx + 7, y - 7), (cx, y - 1)])
        if self.palette_scroll > 0:  # oben auch
            y = PALETTE.top + 4
            pygame.draw.polygon(surface, (0, 0, 0), [(cx - 10, y + 9), (cx + 10, y + 9), (cx, y - 1)])
            pygame.draw.polygon(surface, color, [(cx - 7, y + 7), (cx + 7, y + 7), (cx, y + 1)])

    def _render_bottom(self, surface):
        surface.blit(panel(BOTTOM.width, BOTTOM.height, DARK_BAR, depth=1), BOTTOM.topleft)
        for button in self.bottom_buttons:
            button.render(surface)
        biome = BIOMES[community.biome_index_of(self.layout.biome)]
        cx = (self.world_prev.rect.right + self.world_next.rect.left) // 2
        draw_text(surface, "WORLD", (cx, BOTTOM.y + 18), 2, DIM)
        draw_text(surface, biome["name"], (cx, BOTTOM.y + 42), fit_scale(biome["name"], 150, 2), (255, 255, 255))
        cx = (self.shorter.rect.right + self.longer.rect.left) // 2
        draw_text(surface, "LENGTH", (cx, BOTTOM.y + 16), 2, DIM)
        if LENGTH_BOX.collidepoint(self.mouse) and self.keyboard is None and self.confirm is None:
            add_halo(surface, LENGTH_BOX, GLOW_GOLD, 0.45, spread=8)
        surface.blit(panel(LENGTH_BOX.width, LENGTH_BOX.height, BOX_THEME, depth=1), LENGTH_BOX.topleft)
        draw_text(surface, str(self.layout.width), (LENGTH_BOX.centerx, LENGTH_BOX.centery - 1), 3, (255, 255, 255))
        self._render_minimap(surface)

    def _render_minimap(self, surface):
        if self.minimap_version != self.version and (self.minimap_timer <= 0 or self.stroke is None):
            picture = level_picture(self.layout, 2)
            self.minimap = pygame.transform.scale(picture, MINIMAP.size)
            self.minimap_version = self.version
            self.minimap_timer = 0.25  # beim Malen höchstens 4x pro Sekunde neu
        surface.blit(self.minimap, MINIMAP.topleft)
        pygame.draw.rect(surface, (0, 0, 0), MINIMAP, 2)
        k = MINIMAP.width / (self.layout.width * CELL)
        frame = pygame.Rect(MINIMAP.x + int(self.scroll_x * k), MINIMAP.y, max(6, int(VIEW.width * k)), MINIMAP.height)
        pulse = 0.7 + 0.3 * math.sin(self.time * 4)
        pygame.draw.rect(surface, tuple(int(c * pulse) for c in COLOR_HIGHLIGHT), frame, 2)

    def _render_message(self, surface):
        if self.celebrate is not None:
            draw_popped_text(surface, "VERIFIED!", (VIEW.centerx, VIEW.centery - 30), 7, GOOD_COLOR,
                             (0, 220, 60), self.celebrate)
        if self.message_timer > 0 and self.message:
            alpha = min(1.0, self.message_timer * 3)
            scale = fit_scale(self.message, VIEW.width - 40, 3)
            width = len(self.message) * 6 * scale + 40
            box = pygame.Rect(0, 0, min(VIEW.width - 16, width), 40)
            box.midbottom = (VIEW.centerx, VIEW.bottom - 10)
            layer = panel(box.width, box.height, CARD_THEME, depth=1).copy()
            layer.set_alpha(int(235 * alpha))
            surface.blit(layer, box.topleft)
            draw_text(surface, self.message, (box.centerx, box.centery - 1), scale, self.message_color)

    def _render_publish(self, surface):
        shade = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        shade.fill((0, 0, 0, 175))
        surface.blit(shade, (0, 0))
        box = PUBLISH_BOX
        add_halo(surface, box, GLOW_GOLD, 0.4, spread=18)
        surface.blit(panel(box.width, box.height, BOX_THEME, depth=2), box.topleft)
        draw_text(surface, "PUBLISH LEVEL?", (box.centerx, box.y + 32), 4, COLOR_HIGHLIGHT, GLOW_GOLD, 0.5)
        name = self.confirm["name"]
        draw_text(surface, name, (box.centerx, box.y + 72), fit_scale(name, box.width - 40, 4), (255, 255, 255))
        picture = self.confirm["picture"]
        pic = pygame.Rect(box.x + 30, box.y + 96, box.width - 60, 120)
        span = max(1, picture.get_width() - int(pic.width * picture.get_height() / pic.height))
        t = (math.sin(self.confirm["pan"] * 0.5 - math.pi / 2) + 1) / 2
        draw_picture(surface, picture, pic, t * span)
        info = f"{community.length_name(self.layout.width)} - {BIOMES[community.biome_index_of(self.layout.biome)]['name']}"
        draw_text(surface, info, (box.centerx, pic.bottom + 18), 2, GRAY)
        self._render_difficulty_row(surface)
        draw_text(surface, "EVERYONE CAN PLAY IT. YOU CAN'T CHANGE IT AFTERWARDS.",
                  (box.centerx, PUBLISH_BUTTON_Y - 52), 2, GRAY)
        if self.confirm["request"] is not None:
            dots = "." * (1 + int(self.time * 3) % 3)
            draw_text(surface, "PUBLISHING" + dots, (box.centerx, PUBLISH_BUTTON_Y), 3, (255, 255, 255))
        else:
            for button in self.publish_buttons:
                button.render(surface)

    def _render_difficulty_row(self, surface):
        """Die 5 Schwierigkeiten zum Aussuchen - die gewählte leuchtet, die vorgeschlagene hat einen Stern"""
        confirm = self.confirm
        tiles = difficulty_tiles()
        suggested = confirm["suggested"]
        label_y = tiles[0].y - 14
        draw_text(surface, "DIFFICULTY", (config.WINDOW_WIDTH // 2, label_y), 2,
                  COLOR_HIGHLIGHT if confirm["focus"] == DIFFICULTY_ROW else DIM)
        for i, (tile, name) in enumerate(zip(tiles, DIFFICULTY_NAMES)):
            chosen = name == confirm["chosen"]
            color = community.difficulty_color(name)
            if chosen and confirm["focus"] == DIFFICULTY_ROW:
                add_halo(surface, tile, GLOW_GOLD, 0.5 + 0.15 * math.sin(self.time * 5), spread=10)
            theme = CARD_HOVER if chosen or i == confirm["hover"] else CARD_THEME
            surface.blit(panel(tile.width, tile.height, theme, depth=2), tile.topleft)
            draw_face(surface, name, (tile.centerx, tile.y + 26), 3)
            draw_text(surface, name, (tile.centerx, tile.bottom - 13), 2, color if chosen else tuple(c * 3 // 4 for c in color))
            if name == suggested:
                draw_icon(surface, "star", (tile.right - 12, tile.y + 11), 2, colors={"w": COLOR_HIGHLIGHT})
        hint = f"= SUGGESTED BY THE GAME: {suggested}"
        star_x = config.WINDOW_WIDTH // 2 - (pixel_font.text_width(hint, 2) + 16) // 2 + 5
        hint_y = tiles[0].bottom + 14
        draw_icon(surface, "star", (star_x, hint_y), 2, colors={"w": COLOR_HIGHLIGHT})
        draw_text(surface, hint, (star_x + 11, hint_y), 2, DIM, anchor="midleft")
