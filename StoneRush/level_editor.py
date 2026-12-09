"""
StoneRush Level-Editor - nur für Martin (ist im Spiel nirgends verlinkt)

Starten:   .venv\\Scripts\\python level_editor.py
Optional mit Level und/oder Werkzeug, z.B.:
           .venv\\Scripts\\python level_editor.py hintergrund
           .venv\\Scripts\\python level_editor.py 3 rissig

Gespeicherte Level landen in levels/level_01.json ... level_20.json.
Das Spiel lädt sie automatisch statt der erzeugten Level.
Level 1-10 sind Welt 1 (Steinberge), Level 11-20 Welt 2 (Wald) - mit deren Bildern und Musik.
Taste W setzt Waldwächter (fliegen dem Stein hinterher) - die gibt es in jeder Welt.
"""
import sys
import pygame
import config
from sprite_manager import SpriteManager
from entities.enemy import Enemy
from entities.lotus import Lotus
from entities.boss import Boss
from entities.forest_guard import load_art as load_guard_art
from screens.game_screen import GameScreen
from world.level import portal_frame
from world import level_file
from world.level_file import EMPTY, GROUND, CRACKED, BACK_ROCK, WATER, SUSPICIOUS_WATER, WATER_CHARS
from world.water import water_frame
from world.biome import BIOMES, biome_of
from main import LEVEL_MUSIC, BOSS_MUSIC  # dieselbe Level-Musik wie im Spiel
from music_fix import loop_safe  # WAV ohne Knacken beim Wiederholen (der Editor läuft nur am PC)

CELL = int(config.BLOCK_SIZE)
WINDOW_WIDTH = 1024
VIEW_HEIGHT = config.LEVEL_HEIGHT_BLOCKS * CELL  # 640: das ganze Level passt in der Höhe drauf
TOOLBAR_HEIGHT = 80
WINDOW_HEIGHT = VIEW_HEIGHT + TOOLBAR_HEIGHT
SCROLL_SPEED = 700  # px/s mit Pfeiltasten
WHEEL_STEP = 3 * CELL  # px pro Mausrad-Raster
MINIMAP_WIDTH = 180  # px: so breit ist die Minimap - lange Level werden hineingestaucht
MINIMAP_HEIGHT = config.LEVEL_HEIGHT_BLOCKS * 3
RESIZE_STEP = 10  # Spalten pro Druck auf + / -
UNDO_LIMIT = 100

TOOLS = [
    # (id, Name, Taste)
    ("ground", "Boden", pygame.K_1),
    ("cracked", "Rissig", pygame.K_2),
    ("enemy", "Schleim", pygame.K_3),
    ("goal", "Ziel", pygame.K_4),
    ("player", "Start", pygame.K_5),
    ("eraser", "Radierer", pygame.K_6),
    # Ab hier: eigene Ebenen ohne Hitbox - Hintergrund hinter den Blöcken, Wasser darüber
    ("background", "Hintergrund", pygame.K_7),
    ("water", "Wasser", pygame.K_8),  # halb durchsichtig, macht den Stein langsamer
    ("suspicious", "Verdächtiges Wasser", pygame.K_9),  # wie Wasser - darin wohnt ein Lotus
    ("boss", "Boss", pygame.K_0),  # ersetzt das Ziel: besiegt = Level geschafft
    ("guard", "Wächter", pygame.K_w),  # Waldwächter: fliegt dem Stein hinterher
]
# Werkzeuge für die Hintergrund- und die Wasser-Ebene und was sie dort hinsetzen.
# Beide Ebenen sind getrennt: ein Hintergrund-Stein kann unter Wasser liegen.
BACK_TOOLS = {"background": BACK_ROCK}
WATER_TOOLS = {"water": WATER, "suspicious": SUSPICIOUS_WATER}
LAYER_TOOLS = {**BACK_TOOLS, **WATER_TOOLS}
FIRST_BACK_TOOL = next(i for i, (tool, _, _) in enumerate(TOOLS) if tool in LAYER_TOOLS)
KEY_LABELS = [pygame.key.name(key).upper() for _, _, key in TOOLS]  # "1" ... "0", "W"


def _tool_positions():
    """x-Position jedes Werkzeugs in der Leiste: Die Ebenen-Werkzeuge haben lange Namen
    (Hintergrund, Verdächtiges Wasser) und bekommen mehr Platz, davor etwas Abstand
    (eigene Ebenen). Alles muss links von den Level-Pfeilen (x = 576) bleiben."""
    positions, x = [], 2
    for i, (tool, _, _) in enumerate(TOOLS):
        if i > 0:
            x += 56 if tool in LAYER_TOOLS or TOOLS[i - 1][0] in LAYER_TOOLS else 49
            if i == FIRST_BACK_TOOL:
                x += 4
        positions.append(x)
    return positions


TOOL_X = _tool_positions()

HELP_LINES = [
    "LEVEL-EDITOR",
    "",
    "Linke Maustaste (auch ziehen): setzen      Rechte Maustaste: löschen",
    "1-6: Werkzeug (Boden, Rissig, Schleim, Ziel, Start, Radierer)",
    "7: Hintergrund-Stein - ohne Hitbox, liegt hinter den Blöcken",
    "   (sichtbar, wenn der Block davor zerstört wird)",
    "8: Wasser - ohne Hitbox, halb durchsichtig, macht den Stein langsamer",
    "9: Verdächtiges Wasser - daraus springt ein Lotus, wenn der Stein nah ist",
    "   (Wasser auf einen Hintergrund-Stein setzen: der Stein liegt dann unter Wasser)",
    "0: Boss - ersetzt das Ziel: Ist er besiegt (10x rammen), ist das Level geschafft",
    "   (Ziel wieder setzen = Boss weg)",
    "W: Waldwächter - fliegt dem Stein hinterher und stößt herab (Rammen erledigt ihn)",
    "Mausrad / Pfeiltasten: scrollen            Pos1 / Ende: Anfang / Ende",
    "+ / -: Level 10 Blöcke länger / kürzer (rechts)",
    "Bild auf / Bild ab: anderes Level          Strg+S: speichern",
    "   (Level 1-10: Welt 1 Steinberge, Level 11-20: Welt 2 Wald)",
    "Strg+Z: rückgängig                         Strg+R: Original-Level laden",
    "F5: Level testen (im Test: ESC = zurück)   H: Hilfe an/aus   ESC: beenden",
    "",
    "Start und Ziel gibt es genau einmal - setzen verschiebt sie.",
    "Löschen nimmt erst den Block weg, dann das Wasser, dann den Hintergrund.",
    "Gespeicherte Level spielt das Spiel automatisch.",
]

COLOR_TOOLBAR = (40, 40, 40)
COLOR_SLOT = (70, 70, 70)
COLOR_FOCUS = (255, 165, 0)
COLOR_TEXT = (230, 230, 230)
COLOR_DIM = (150, 150, 150)


class _TestProgress:
    """Beim Testen wird nichts freigeschaltet oder gespeichert"""

    def complete_level(self, level_number):
        pass


class _TestHost:
    """Stellt sich für den GameScreen als 'Spiel' hin und bringt einen zurück in den Editor"""

    def __init__(self, editor):
        self.editor = editor
        self.progress = _TestProgress()

    def show_level_select(self, selected=None):
        screen = self.editor.test_screen
        won = screen is not None and screen.level_complete
        boss = screen is not None and screen.level.boss is not None
        reached = "Boss besiegt!" if boss else "Ziel erreicht!"
        self.editor.end_test(f"{reached} Test beendet." if won else "Test beendet.")

    def show_game_over(self, level_number):
        self.editor.end_test("Game Over im Test.")

    def show_title(self):
        self.editor.end_test("Test beendet.")

    def quit(self):
        self.editor.running = False


class LevelEditor:
    def __init__(self, level_number=1, tool=0):
        pygame.init()
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        pygame.display.set_caption("StoneRush Level-Editor")
        self.clock = pygame.time.Clock()

        self.font = pygame.font.Font(None, 24)
        self.small_font = pygame.font.Font(None, 19)
        self.label_font = pygame.font.Font(None, 17)
        self.big_font = pygame.font.Font(None, 34)
        self.help_font = pygame.font.Font(None, 26)
        self._load_images()
        self.biome = 0  # _load_images hat die Bilder von Welt 1 geladen

        self.running = True
        self.tool = tool
        self.scroll_x = 0.0
        self.show_help = True
        self.message = ""
        self.message_timer = 0.0
        self.confirm = None  # (Aktion, Beschreibung) während eine Rückfrage offen ist
        self.stroke_mode = None  # "paint" / "erase" solange eine Maustaste gedrückt ist
        self.erase_layer = None  # was ein Lösch-Strich wegnimmt: "front" (Block/Schleim) oder "back"
        self.stroke_snapshot = None
        self.stroke_changed = False
        self.minimap_drag = False
        self.test_screen = None
        self.test_end_message = None
        self.version = 0  # zählt Änderungen (für die Minimap)
        self._minimap_cache = (None, None)

        self._load_level(level_number)

    # ------------------------------------------------------------- Laden

    def _load_images(self):
        sprites = SpriteManager()
        scale = pygame.transform.scale
        self.background = scale(sprites.get_sprite("background"), (WINDOW_WIDTH, VIEW_HEIGHT))
        self.img = {
            "ground": scale(sprites.get_sprite("block_ground"), (CELL, CELL)),
            "cracked": scale(sprites.get_sprite("block_cracked"), (CELL, CELL)),
            "background": scale(sprites.get_sprite("block_background"), (CELL, CELL)),
            "player": scale(sprites.get_sprite("player_idle"), (CELL, CELL)),
        }
        # Mit dem Hintergrund-Werkzeug werden die Blöcke durchsichtig,
        # damit man sieht, was dahinter liegt
        self.faded = {}
        for name in ("ground", "cracked"):
            faded = self.img[name].copy()
            faded.set_alpha(90)
            self.faded[name] = faded
        slime = Enemy.make_sprite(config.ENEMY_SPRITE_SCALE)
        if slime is None:
            slime = pygame.Surface((CELL - 4, CELL // 2))
            slime.fill(config.COLOR_ENEMY)
        self.img["enemy"] = slime
        self.img["goal"] = self._make_goal_image()
        self.lotus = Lotus.make_sprite()
        self.img["water"] = water_frame(CELL, True, ticks=0).copy()
        suspicious = pygame.Surface((CELL, CELL), pygame.SRCALPHA)
        if self.lotus is not None:
            suspicious.blit(self.lotus, (0, 4))
        suspicious.blit(self.img["water"], (0, 0))
        self.img["suspicious"] = suspicious
        self.boss_frames = Boss._load_art()["frames"][False]  # das Feuer flackert auch im Editor
        self.img["boss"] = self.boss_frames[0]
        guard = load_guard_art()  # Waldwächter: flattert auch im Editor
        if guard["frames"] is not None:
            self.guard_frames = guard["frames"][False]
        else:
            image = pygame.Surface((int(guard["body_size"][0]), int(guard["body_size"][1])))
            image.fill((25, 126, 52))
            self.guard_frames = [image]
        self.guard_body = guard["body_center"]  # die Mitte seines Körpers liegt in der Mitte des Felds
        self.img["guard"] = self.guard_frames[0]

        # Halbdurchsichtige Vorschau unter dem Mauszeiger
        self.ghost = {}
        for name, image in self.img.items():
            ghost = image.copy()
            ghost.set_alpha(130)
            self.ghost[name] = ghost

        # Symbole für die Werkzeugleiste
        self.icons = {name: self._fit(image, 40) for name, image in self.img.items()}
        self.icons["eraser"] = self._make_eraser_icon()

        # Raster-Linien
        self.grid_overlay = pygame.Surface((WINDOW_WIDTH + CELL, VIEW_HEIGHT), pygame.SRCALPHA)
        for x in range(0, WINDOW_WIDTH + CELL, CELL):
            pygame.draw.line(self.grid_overlay, (255, 255, 255, 35), (x, 0), (x, VIEW_HEIGHT))
        for y in range(0, VIEW_HEIGHT, CELL):
            pygame.draw.line(self.grid_overlay, (255, 255, 255, 35), (0, y), (WINDOW_WIDTH + CELL, y))

    @staticmethod
    def _make_goal_image():
        width = level_file.GOAL_WIDTH_CELLS * CELL
        height = level_file.GOAL_HEIGHT_CELLS * CELL
        portal = portal_frame((width, height), ticks=0)
        if portal is not None:
            return portal.copy()  # erstes Bild des Portals (im Level läuft es animiert)
        image = pygame.Surface((width, height), pygame.SRCALPHA)
        image.fill(config.COLOR_GOAL)  # wie im Spiel: grünes Rechteck mit Fahnenstange
        pygame.draw.rect(image, config.COLOR_DARK_GRAY, (10, 0, 4, height))
        return image

    @staticmethod
    def _make_eraser_icon():
        icon = pygame.Surface((40, 40), pygame.SRCALPHA)
        pygame.draw.rect(icon, (240, 150, 170), (6, 12, 28, 16))
        pygame.draw.rect(icon, (70, 110, 200), (6, 12, 10, 16))
        pygame.draw.rect(icon, config.COLOR_BLACK, (6, 12, 28, 16), 2)
        return icon

    @staticmethod
    def _fit(image, size):
        width, height = image.get_size()
        factor = min(size / width, size / height)
        return pygame.transform.scale(image, (max(1, int(width * factor)), max(1, int(height * factor))))

    def _apply_biome(self, biome):
        """Hintergrund und Blöcke der Welt (biome, siehe world/biome.py) - ab Level 11 der Wald"""
        if biome == self.biome:
            return
        self.biome = biome
        sprites = SpriteManager()
        scale = pygame.transform.scale
        self.background = scale(sprites.get_biome_sprite(biome, "background"), (WINDOW_WIDTH, VIEW_HEIGHT))
        for name, sprite in (("ground", "block_ground"), ("cracked", "block_cracked"),
                             ("background", "block_background")):
            image = scale(sprites.get_biome_sprite(biome, sprite), (CELL, CELL))
            self.img[name] = image
            ghost = image.copy()
            ghost.set_alpha(130)
            self.ghost[name] = ghost
            self.icons[name] = self._fit(image, 40)
            if name in self.faded:
                faded = image.copy()
                faded.set_alpha(90)
                self.faded[name] = faded

    def _load_level(self, level_number):
        layout = level_file.load_layout(level_number)
        self.has_file = layout is not None
        self.layout = layout if layout is not None else level_file.generated_layout(level_number)
        self.level_number = level_number
        self._apply_biome(biome_of(level_number))
        self.undo_stack = []
        self.dirty = False
        self.version += 1
        self._scroll_to(self.scroll_x)  # das neue Level ist vielleicht kürzer
        source = "eigene Datei" if self.has_file else "erzeugtes Original"
        world = BIOMES[self.biome]["editor_name"]
        self._show_message(f"Level {level_number} geladen ({world}, {source}, {self.layout.width} Blöcke lang)")

    # ------------------------------------------------------------ Hauptschleife

    def run(self):
        while self.running:
            delta = min(self.clock.tick(config.TARGET_FPS) / 1000.0, config.MAX_DELTA)
            for event in pygame.event.get():
                self._handle_event(event)
            self._check_test_end()

            if self.test_screen is not None:
                self.test_screen.update(delta)
                self._check_test_end()
            else:
                self._update_editor(delta)

            self._render()
            pygame.display.flip()
        pygame.quit()
        sys.exit()

    def _update_editor(self, delta):
        keys = pygame.key.get_pressed()
        if self.confirm is None:
            if keys[pygame.K_LEFT] or keys[pygame.K_a]:
                self._scroll_to(self.scroll_x - SCROLL_SPEED * delta)
            if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
                self._scroll_to(self.scroll_x + SCROLL_SPEED * delta)
            if self.stroke_mode is not None:
                self._apply_at(pygame.mouse.get_pos())  # weitermalen, auch beim Scrollen
        if self.message_timer > 0:
            self.message_timer -= delta

    def _max_scroll(self):
        return self.layout.width * CELL - WINDOW_WIDTH

    def _scroll_to(self, x):
        self.scroll_x = max(0.0, min(float(self._max_scroll()), x))

    def _show_message(self, text):
        self.message = text
        self.message_timer = 3.0

    # ------------------------------------------------------------------ Eingabe

    def _handle_event(self, event):
        if event.type == pygame.QUIT:
            self._request(self._quit_now, "Editor beenden")
            return
        if self.test_screen is not None:
            self.test_screen.handle_event(event)
            return
        if self.confirm is not None:
            self._handle_confirm(event)
            return

        if event.type == pygame.KEYDOWN:
            self._handle_key(event)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button in (1, 3):
            self._mouse_down(event.pos, event.button)
        elif event.type == pygame.MOUSEBUTTONUP and event.button in (1, 3):
            self._mouse_up()
        elif event.type == pygame.MOUSEMOTION:
            if self.stroke_mode is not None:
                self._apply_at(event.pos)
            elif self.minimap_drag:
                self._scroll_from_minimap(event.pos)
        elif event.type == pygame.MOUSEWHEEL:
            self._scroll_to(self.scroll_x - (event.y - event.x) * WHEEL_STEP)

    def _handle_key(self, event):
        ctrl = event.mod & pygame.KMOD_CTRL
        if event.key == pygame.K_ESCAPE:
            if self.show_help:
                self.show_help = False
            else:
                self._request(self._quit_now, "Editor beenden")
        elif event.key == pygame.K_h:
            self.show_help = not self.show_help
        elif ctrl and event.key == pygame.K_s:
            self._save()
        elif ctrl and event.key == pygame.K_z:
            self._undo()
        elif ctrl and event.key == pygame.K_r:
            self._load_original()
        elif event.key == pygame.K_F5:
            self._start_test()
        elif event.key == pygame.K_PAGEUP:
            self._change_level(-1)
        elif event.key == pygame.K_PAGEDOWN:
            self._change_level(1)
        elif event.key == pygame.K_HOME:
            self._scroll_to(0)
        elif event.key == pygame.K_END:
            self._scroll_to(self._max_scroll())
        elif event.key in (pygame.K_PLUS, pygame.K_KP_PLUS):
            self._resize(RESIZE_STEP)
        elif event.key in (pygame.K_MINUS, pygame.K_KP_MINUS):
            self._resize(-RESIZE_STEP)
        else:
            for i, (_, _, key) in enumerate(TOOLS):
                if event.key == key:
                    self.tool = i

    def _handle_confirm(self, event):
        if event.type != pygame.KEYDOWN:
            return
        action, _ = self.confirm
        if event.key == pygame.K_s:
            self.confirm = None
            if self._save():
                action()
        elif event.key == pygame.K_n:
            self.confirm = None
            action()
        elif event.key == pygame.K_ESCAPE:
            self.confirm = None

    def _request(self, action, description):
        """Aktion ausführen - bei ungespeicherten Änderungen vorher nachfragen"""
        if self.dirty:
            self.confirm = (action, description)
        else:
            action()

    def _quit_now(self):
        self.running = False

    # -------------------------------------------------------------------- Maus

    def _mouse_down(self, pos, button):
        if pos[1] < VIEW_HEIGHT:
            self.show_help = False
            self.stroke_mode = "erase" if button == 3 else "paint"
            # Mit dem Hintergrund-Werkzeug löscht man nur den Hintergrund, mit den Wasser-Werkzeugen
            # nur Wasser. Sonst entscheidet das erste Feld mit etwas darauf: liegt vorne etwas, wird
            # (den ganzen Strich lang) nur vorne gelöscht - Wasser und Hintergrund bleiben.
            tool = TOOLS[self.tool][0]
            self.erase_layer = ("back" if tool in BACK_TOOLS else "water" if tool in WATER_TOOLS
                                else "boss" if tool == "boss" else None)
            self.stroke_snapshot = self.layout.copy()
            self.stroke_changed = False
            self._apply_at(pos)
        elif button == 1:
            self._toolbar_click(pos)

    def _mouse_up(self):
        if self.stroke_mode is not None and self.stroke_changed:
            self._push_undo(self.stroke_snapshot)
            self.dirty = True
        self.stroke_mode = None
        self.stroke_snapshot = None
        self.minimap_drag = False

    def _cell_at(self, pos):
        x, y = pos
        if not (0 <= x < WINDOW_WIDTH and 0 <= y < VIEW_HEIGHT):
            return None
        col = int((x + self.scroll_x) // CELL)
        row = int(y // CELL)
        return (col, row) if self.layout.in_bounds(col, row) else None

    def _apply_at(self, pos):
        cell = self._cell_at(pos)
        if cell is None:
            return
        if self.stroke_mode == "erase":
            changed = self._erase(*cell)
        else:
            changed = self._apply_tool(TOOLS[self.tool][0], *cell)
        if changed:
            self.stroke_changed = True
            self.version += 1

    def _apply_tool(self, tool, col, row):
        layout = self.layout
        cell = (col, row)
        if tool in ("ground", "cracked"):
            char = GROUND if tool == "ground" else CRACKED
            if cell == layout.player or layout.get(col, row) == char:
                return False
            layout.set(col, row, char)
            layout.enemies.discard(cell)
            layout.guards.discard(cell)
            return True
        if tool == "enemy":
            if (layout.get(col, row) != EMPTY or cell == layout.player or cell in layout.enemies
                    or cell in layout.guards):
                return False
            layout.enemies.add(cell)
            return True
        if tool == "guard":
            # schwebt in der Mitte des Felds: nicht in einem Block, nicht auf Start oder Schleim
            if (layout.get(col, row) != EMPTY or cell == layout.player or cell in layout.enemies
                    or cell in layout.guards):
                return False
            layout.guards.add(cell)
            return True
        if tool == "player":
            if layout.get(col, row) != EMPTY or cell == layout.player:
                return False
            layout.enemies.discard(cell)
            layout.guards.discard(cell)
            layout.player = cell
            return True
        if tool == "goal":
            goal = layout.clamp_goal(col, row)
            if goal == layout.goal and layout.boss is None:
                return False
            layout.goal = goal
            layout.boss = None  # Ziel statt Boss
            return True
        if tool == "boss":
            boss = layout.clamp_boss(col, row)
            if boss == layout.boss:
                return False
            layout.boss = boss  # das Ziel ist damit weg (bleibt aber gespeichert, falls der Boss geht)
            return True
        if tool in BACK_TOOLS:
            # Hintergrund-Stein darf überall hin: hinter Blöcke, Schleime, Start, Ziel und unter Wasser
            char = BACK_TOOLS[tool]
            if layout.get_back(col, row) == char:
                return False
            layout.set_back(col, row, char)
            return True
        if tool in WATER_TOOLS:
            # Wasser auch: über einen Hintergrund-Stein (der bleibt liegen), Schleime, Start und Ziel
            char = WATER_TOOLS[tool]
            if layout.get_water(col, row) == char:
                return False
            layout.set_water(col, row, char)
            return True
        return self._erase(col, row)  # Radierer

    def _erase(self, col, row):
        layout = self.layout
        if self.erase_layer in (None, "boss") and self._boss_at(col, row):
            self.erase_layer = "boss"
            layout.boss = None  # das Ziel ist wieder da
            return True
        if self.erase_layer == "boss":
            return False
        has_front = (layout.get(col, row) != EMPTY or (col, row) in layout.enemies
                     or (col, row) in layout.guards)
        has_water = layout.get_water(col, row) != EMPTY
        has_back = layout.get_back(col, row) != EMPTY
        if self.erase_layer is None:  # noch nicht entschieden: das vorderste Ding zählt
            if has_front:
                self.erase_layer = "front"
            elif has_water:
                self.erase_layer = "water"
            elif has_back:
                self.erase_layer = "back"
            else:
                return False

        if self.erase_layer == "water":
            if not has_water:
                return False
            layout.set_water(col, row, EMPTY)
            return True
        if self.erase_layer == "back":
            if not has_back:
                return False
            layout.set_back(col, row, EMPTY)
            return True
        if layout.get(col, row) != EMPTY:
            layout.set(col, row, EMPTY)
            return True
        if (col, row) in layout.enemies:
            layout.enemies.discard((col, row))
            return True
        if (col, row) in layout.guards:
            layout.guards.discard((col, row))
            return True
        return False

    def _boss_rect(self, col, row):
        """Wo der Boss (Mitte auf diesem Feld) im Level liegt, in Pixeln"""
        rect = self.img["boss"].get_rect()
        rect.center = (int((col + 0.5) * CELL), int((row + 0.5) * CELL))
        return rect

    def _boss_at(self, col, row):
        """Liegt der Boss auf diesem Feld?"""
        boss = self.layout.boss
        return boss is not None and self._boss_rect(*boss).collidepoint((col + 0.5) * CELL, (row + 0.5) * CELL)

    # -------------------------------------------------------- Werkzeugleiste

    def _tool_rect(self, index):
        return pygame.Rect(TOOL_X[index], VIEW_HEIGHT + 5, 46, 48)

    def _prev_rect(self):
        return pygame.Rect(576, VIEW_HEIGHT + 8, 22, 34)

    def _next_rect(self):
        return pygame.Rect(706, VIEW_HEIGHT + 8, 22, 34)

    def _minimap_rect(self):
        return pygame.Rect(734, VIEW_HEIGHT + 10, MINIMAP_WIDTH, MINIMAP_HEIGHT)

    def _minimap_scale(self):
        """px pro Spalte in der Minimap (lange Level werden schmaler gezeichnet)"""
        return MINIMAP_WIDTH / self.layout.width

    def _save_rect(self):
        return pygame.Rect(922, VIEW_HEIGHT + 6, 96, 32)

    def _test_rect(self):
        return pygame.Rect(922, VIEW_HEIGHT + 42, 96, 32)

    def _toolbar_click(self, pos):
        for i in range(len(TOOLS)):
            if self._tool_rect(i).collidepoint(pos):
                self.tool = i
                return
        if self._prev_rect().collidepoint(pos):
            self._change_level(-1)
        elif self._next_rect().collidepoint(pos):
            self._change_level(1)
        elif self._save_rect().collidepoint(pos):
            self._save()
        elif self._test_rect().collidepoint(pos):
            self._start_test()
        elif self._minimap_rect().collidepoint(pos):
            self.minimap_drag = True
            self._scroll_from_minimap(pos)

    def _scroll_from_minimap(self, pos):
        col = (pos[0] - self._minimap_rect().x) / self._minimap_scale()
        self._scroll_to(col * CELL - WINDOW_WIDTH / 2)  # angeklickte Stelle in die Mitte

    # ------------------------------------------------------------ Aktionen

    def _push_undo(self, snapshot):
        self.undo_stack.append(snapshot)
        if len(self.undo_stack) > UNDO_LIMIT:
            self.undo_stack.pop(0)

    def _undo(self):
        if not self.undo_stack:
            self._show_message("Nichts mehr rückgängig zu machen")
            return
        self.layout = self.undo_stack.pop()
        self.dirty = True
        self.version += 1
        self._show_message("Rückgängig")

    def _save(self):
        try:
            level_file.save_layout(self.level_number, self.layout)
        except OSError as e:
            self._show_message(f"Speichern fehlgeschlagen: {e}")
            return False
        self.dirty = False
        self.has_file = True
        self._show_message(f"Level {self.level_number} gespeichert -> levels/level_{self.level_number:02d}.json")
        return True

    def _load_original(self):
        self._push_undo(self.layout.copy())
        self.layout = level_file.generated_layout(self.level_number)
        self.dirty = True
        self.version += 1
        self._show_message("Original-Level geladen (Strg+Z = rückgängig, Strg+S = speichern)")

    def _resize(self, step):
        """Level rechts um ein paar Spalten länger oder kürzer machen"""
        width = self.layout.width + step
        if not level_file.MIN_WIDTH <= width <= level_file.MAX_WIDTH:
            limit = level_file.MIN_WIDTH if step < 0 else level_file.MAX_WIDTH
            self._show_message(f"Geht nicht: ein Level ist {limit} Blöcke {'kurz' if step < 0 else 'lang'} "
                               f"{'oder länger' if step < 0 else 'oder kürzer'}")
            return
        self._push_undo(self.layout.copy())
        self.layout.resize(width)
        self.dirty = True
        self.version += 1
        if step > 0:
            self._scroll_to(self._max_scroll())  # zeigen, wo es Platz gibt
            self._show_message(f"Level ist jetzt {width} Blöcke lang (neue Spalten rechts)")
        else:
            self._scroll_to(self.scroll_x)
            self._show_message(f"Level ist jetzt {width} Blöcke lang (Strg+Z holt das Abgeschnittene zurück)")

    def _change_level(self, step):
        target = self.level_number + step
        if 1 <= target <= config.LEVEL_COUNT:
            self._request(lambda: self._load_level(target), f"Level {target} öffnen")

    def _start_test(self):
        self.stroke_mode = None
        self.test_end_message = None
        self.test_screen = GameScreen(_TestHost(self), self.level_number, layout=self.layout.copy())
        self.test_screen.show()
        self._play_test_music()

    def end_test(self, message):
        """Vom Test-Spiel aufgerufen (ESC, Ziel erreicht, Game Over)"""
        self.test_end_message = message

    def _check_test_end(self):
        if self.test_end_message is not None:
            self.test_screen = None
            self._show_message(self.test_end_message)
            self.test_end_message = None
            self._stop_test_music()

    def _play_test_music(self):
        """Beim Testen läuft die Level-Musik (jedes Mal von vorne), im Editor ist es still"""
        try:
            music = loop_safe(BOSS_MUSIC if self.layout.boss is not None else LEVEL_MUSIC[self.biome])
            self._music_source = music  # aufheben: pygame liest beim Spielen daraus
            if isinstance(music, str):
                pygame.mixer.music.load(music)
            else:
                pygame.mixer.music.load(music, "wav")
            pygame.mixer.music.play(-1)  # -1 = Endlosschleife
        except (pygame.error, OSError) as e:
            print(f"[WARNUNG] Musik konnte nicht gestartet werden: {e}")

    @staticmethod
    def _stop_test_music():
        try:
            pygame.mixer.music.fadeout(400)  # kurz ausblenden statt hart abschneiden
        except pygame.error:
            pass

    # ----------------------------------------------------------------- Zeichnen

    def _render(self):
        if self.test_screen is not None:
            self._render_test()
            return
        self._render_view()
        self._render_toolbar()
        if self.show_help:
            self._render_help()
        if self.message_timer > 0:
            self._render_message()
        if self.confirm is not None:
            self._render_confirm()

    def _render_test(self):
        self.screen.fill(config.COLOR_BLACK)
        game_rect = pygame.Rect((WINDOW_WIDTH - config.WINDOW_WIDTH) // 2,
                                (WINDOW_HEIGHT - config.WINDOW_HEIGHT) // 2,
                                config.WINDOW_WIDTH, config.WINDOW_HEIGHT)
        self.test_screen.render(self.screen.subsurface(game_rect))
        caption = self.font.render(f"TEST Level {self.level_number}  -  ESC: zurück zum Editor", True, COLOR_TEXT)
        self.screen.blit(caption, caption.get_rect(center=(WINDOW_WIDTH // 2, game_rect.top // 2)))

    def _render_view(self):
        surface = self.screen
        surface.set_clip(pygame.Rect(0, 0, WINDOW_WIDTH, VIEW_HEIGHT))
        surface.blit(self.background, (0, 0))

        layout = self.layout
        scroll = int(self.scroll_x)
        first_col = scroll // CELL
        last_col = min(layout.width - 1, (scroll + WINDOW_WIDTH) // CELL)

        # Blöcke: erst der Hintergrund, dann die Blöcke davor
        # (mit dem Hintergrund-Werkzeug halb durchsichtig, damit man den Hintergrund sieht)
        blocks = self.faded if TOOLS[self.tool][0] in LAYER_TOOLS else self.img
        for col in range(first_col, last_col + 1):
            x = col * CELL - scroll
            for row in range(layout.height):
                if layout.back[row][col] == BACK_ROCK:
                    surface.blit(self.img["background"], (x, row * CELL))
                char = layout.cells[row][col]
                if char == GROUND:
                    surface.blit(blocks["ground"], (x, row * CELL))
                elif char == CRACKED:
                    surface.blit(blocks["cracked"], (x, row * CELL))

        surface.blit(self.grid_overlay, (-(scroll % CELL), 0))

        # Ziel (oder Boss statt Ziel), Schleime, Start
        if layout.boss is None:
            goal_col, goal_row = layout.goal
            goal_image = portal_frame(self.img["goal"].get_size()) or self.img["goal"]  # Portal dreht sich
            surface.blit(goal_image, self._goal_screen_pos(goal_col, goal_row, scroll))
        for col, row in layout.enemies:
            if first_col - 1 <= col <= last_col:
                surface.blit(self.img["enemy"], self._enemy_screen_pos(col, row, scroll))
        player_col, player_row = layout.player
        surface.blit(self.img["player"], (player_col * CELL - scroll, player_row * CELL))
        guard = self.guard_frames[pygame.time.get_ticks() // int(config.GUARD_FRAME_TIME * 1000)
                                  % len(self.guard_frames)]
        for col, row in layout.guards:
            if first_col - 1 <= col <= last_col + 1:
                surface.blit(guard, self._guard_screen_pos(col, row, scroll))
        if layout.boss is not None:
            frame = self.boss_frames[pygame.time.get_ticks() // int(config.BOSS_FRAME_TIME * 1000)
                                     % len(self.boss_frames)]
            surface.blit(frame, self._boss_rect(*layout.boss).move(-scroll, 0))

        # Wasser halb durchsichtig darüber (im verdächtigen Wasser sieht man den Lotus)
        ticks = pygame.time.get_ticks()
        body, top = water_frame(CELL, False, ticks), water_frame(CELL, True, ticks)
        for col in range(first_col, last_col + 1):
            x = col * CELL - scroll
            for row in range(layout.height):
                water = layout.water[row][col]
                if water in WATER_CHARS:
                    if water == SUSPICIOUS_WATER and self.lotus is not None:
                        surface.blit(self.lotus, (x, row * CELL + 4))
                    above = layout.water[row - 1][col] if row > 0 else EMPTY
                    surface.blit(body if above in WATER_CHARS else top, (x, row * CELL))

        self._render_hover(surface, scroll)
        surface.set_clip(None)

    def _goal_screen_pos(self, col, row, scroll):
        return col * CELL - scroll, (row + 1) * CELL - self.img["goal"].get_height()

    def _guard_screen_pos(self, col, row, scroll):
        """Wie im Spiel: die Mitte seines Körpers liegt in der Mitte des Felds (der Flügel steht über)"""
        body_x, body_y = self.guard_body
        return int((col + 0.5) * CELL - body_x) - scroll, int((row + 0.5) * CELL - body_y)

    def _enemy_screen_pos(self, col, row, scroll):
        image = self.img["enemy"]
        return col * CELL - scroll + (CELL - image.get_width()) // 2, (row + 1) * CELL - image.get_height()

    def _render_hover(self, surface, scroll):
        if self.confirm is not None:
            return
        cell = self._cell_at(pygame.mouse.get_pos())
        if cell is None:
            return
        col, row = cell
        tool = TOOLS[self.tool][0]
        erasing = self.stroke_mode == "erase" or tool == "eraser"

        if erasing:
            outline = pygame.Rect(col * CELL - scroll, row * CELL, CELL, CELL)
            pygame.draw.rect(surface, (255, 60, 60), outline, 2)
            return
        if tool == "goal":
            goal_col, goal_row = self.layout.clamp_goal(col, row)
            pos = self._goal_screen_pos(goal_col, goal_row, scroll)
            surface.blit(self.ghost["goal"], pos)
            pygame.draw.rect(surface, config.COLOR_WHITE, pygame.Rect(pos, self.img["goal"].get_size()), 2)
            return
        if tool == "boss":
            rect = self._boss_rect(*self.layout.clamp_boss(col, row)).move(-scroll, 0)
            surface.blit(self.ghost["boss"], rect)
            pygame.draw.rect(surface, config.COLOR_WHITE, rect, 2)
            return
        if tool == "enemy":
            surface.blit(self.ghost["enemy"], self._enemy_screen_pos(col, row, scroll))
        elif tool == "guard":
            surface.blit(self.ghost["guard"], self._guard_screen_pos(col, row, scroll))
        else:
            surface.blit(self.ghost[tool], (col * CELL - scroll, row * CELL))
        pygame.draw.rect(surface, config.COLOR_WHITE, (col * CELL - scroll, row * CELL, CELL, CELL), 2)

    def _render_toolbar(self):
        surface = self.screen
        pygame.draw.rect(surface, COLOR_TOOLBAR, (0, VIEW_HEIGHT, WINDOW_WIDTH, TOOLBAR_HEIGHT))
        pygame.draw.line(surface, config.COLOR_BLACK, (0, VIEW_HEIGHT), (WINDOW_WIDTH, VIEW_HEIGHT), 2)

        # Werkzeuge
        for i, (name, label, _) in enumerate(TOOLS):
            rect = self._tool_rect(i)
            selected = (i == self.tool)
            pygame.draw.rect(surface, COLOR_SLOT, rect)
            pygame.draw.rect(surface, COLOR_FOCUS if selected else config.COLOR_BLACK, rect, 3 if selected else 1)
            icon = self.icons[name]
            surface.blit(icon, icon.get_rect(center=rect.center))
            number = self.small_font.render(KEY_LABELS[i], True, COLOR_DIM)  # Taste 1-9, 0, W
            surface.blit(number, (rect.x + 3, rect.y + 2))
            # lange Namen (Verdächtiges Wasser) in zwei Zeilen
            lines = label.split(" ") if self.label_font.size(label)[0] > 60 else [label]
            for n, line in enumerate(lines):
                text = self.label_font.render(line, True, COLOR_FOCUS if selected else COLOR_TEXT)
                surface.blit(text, text.get_rect(midtop=(rect.centerx, rect.bottom + 1 + n * 12)))

        # Level-Auswahl mit Pfeilen
        prev_rect, next_rect = self._prev_rect(), self._next_rect()
        arrow_color = COLOR_TEXT if self.level_number > 1 else (80, 80, 80)
        pygame.draw.polygon(surface, arrow_color, [(prev_rect.right - 6, prev_rect.top + 4),
                                                   (prev_rect.left + 6, prev_rect.centery),
                                                   (prev_rect.right - 6, prev_rect.bottom - 4)])
        arrow_color = COLOR_TEXT if self.level_number < config.LEVEL_COUNT else (80, 80, 80)
        pygame.draw.polygon(surface, arrow_color, [(next_rect.left + 6, next_rect.top + 4),
                                                   (next_rect.right - 6, next_rect.centery),
                                                   (next_rect.left + 6, next_rect.bottom - 4)])
        center_x = (prev_rect.right + next_rect.left) // 2
        title = self.big_font.render(f"LEVEL {self.level_number}", True, COLOR_TEXT)
        surface.blit(title, title.get_rect(center=(center_x, prev_rect.centery)))

        if self.dirty:
            status, color = "ungespeichert *", COLOR_FOCUS
        elif self.has_file:
            status, color = "gespeichert", (120, 220, 120)
        else:
            status, color = "Original (erzeugt)", COLOR_DIM
        text = self.small_font.render(status, True, color)
        surface.blit(text, text.get_rect(center=(center_x, VIEW_HEIGHT + 54)))
        cell = self._cell_at(pygame.mouse.get_pos())
        if cell is not None:
            info = f"Feld {cell[0]} / {cell[1]}"
        else:
            info = f"{BIOMES[self.biome]['editor_name']}, {self.layout.width} Blöcke"
        text = self.small_font.render(info, True, COLOR_DIM)
        surface.blit(text, text.get_rect(center=(center_x, VIEW_HEIGHT + 70)))

        self._render_minimap(surface)

        for rect, label in ((self._save_rect(), "Speichern"), (self._test_rect(), "Testen (F5)")):
            pygame.draw.rect(surface, (153, 102, 51), rect)
            pygame.draw.rect(surface, config.COLOR_BLACK, rect, 2)
            text = self.font.render(label, True, config.COLOR_WHITE)
            surface.blit(text, text.get_rect(center=rect.center))

    def _render_minimap(self, surface):
        rect = self._minimap_rect()
        version, image = self._minimap_cache
        if version != self.version:
            image = pygame.Surface(rect.size)
            image.fill((20, 30, 80))
            scale = self._minimap_scale()
            s = MINIMAP_HEIGHT // config.LEVEL_HEIGHT_BLOCKS  # px pro Zeile

            def cell(col, row, cols=1, rows=1):
                # jede Spalte mindestens 1 px breit, auch wenn das Level sehr lang ist
                x0 = int(col * scale)
                x1 = max(x0 + 1, int((col + cols) * scale))
                return (x0, row * s, x1 - x0, rows * s)

            layout = self.layout
            colors = BIOMES[self.biome]["map"]  # Farben der Blöcke dieser Welt
            for row in range(layout.height):
                for col in range(layout.width):
                    if layout.back[row][col] == BACK_ROCK:
                        image.fill(colors["back"], cell(col, row))
                    water = layout.water[row][col]
                    if water == WATER:
                        image.fill((50, 110, 220), cell(col, row))
                    elif water == SUSPICIOUS_WATER:
                        image.fill((98, 160, 40), cell(col, row))
                    char = layout.cells[row][col]
                    if char == GROUND:
                        image.fill(colors["ground"], cell(col, row))
                    elif char == CRACKED:
                        image.fill(colors["cracked"], cell(col, row))
            if layout.boss is not None:
                image.fill((255, 0, 85), cell(layout.boss[0] - 1, layout.boss[1] - 2, 3, 4))
                image.fill((150, 150, 150), cell(layout.boss[0] - 1, layout.boss[1] - 1, 3, 1))
            else:
                goal_col, goal_row = layout.goal
                image.fill(config.COLOR_GOAL, cell(goal_col, goal_row - 2, 2, 3))
            for col, row in layout.enemies:
                image.fill((255, 0, 85), cell(col, row))
            for col, row in layout.guards:
                image.fill((255, 170, 60), cell(col, row))  # Waldwächter: orange
            image.fill(config.COLOR_WHITE, cell(layout.player[0], layout.player[1]))
            self._minimap_cache = (self.version, image)
        surface.blit(image, rect)
        scale = self._minimap_scale()
        view = pygame.Rect(rect.x + int(self.scroll_x / CELL * scale), rect.y,
                           max(2, int(WINDOW_WIDTH / CELL * scale)), rect.height)
        pygame.draw.rect(surface, (255, 230, 0), view, 1)
        pygame.draw.rect(surface, config.COLOR_BLACK, rect, 1)

    def _render_box(self, lines, font, width):
        line_height = font.get_linesize() + 2
        height = len(lines) * line_height + 30
        box = pygame.Rect(0, 0, width, height)
        box.center = (WINDOW_WIDTH // 2, VIEW_HEIGHT // 2)
        shade = pygame.Surface(box.size, pygame.SRCALPHA)
        shade.fill((0, 0, 0, 210))
        self.screen.blit(shade, box)
        pygame.draw.rect(self.screen, COLOR_FOCUS, box, 2)
        for i, line in enumerate(lines):
            color = COLOR_FOCUS if i == 0 else COLOR_TEXT
            text = font.render(line, True, color)
            self.screen.blit(text, (box.x + 20, box.y + 15 + i * line_height))

    def _render_help(self):
        self._render_box(HELP_LINES, self.help_font, 760)

    def _render_confirm(self):
        _, description = self.confirm
        self._render_box([
            f"Level {self.level_number} hat ungespeicherte Änderungen!",
            "",
            f"S = speichern, dann {description}",
            f"N = nicht speichern, {description}",
            "ESC = abbrechen",
        ], self.help_font, 560)

    def _render_message(self):
        text = self.font.render(self.message, True, config.COLOR_WHITE)
        box = text.get_rect(center=(WINDOW_WIDTH // 2, VIEW_HEIGHT - 24)).inflate(20, 10)
        shade = pygame.Surface(box.size, pygame.SRCALPHA)
        shade.fill((0, 0, 0, 180))
        self.screen.blit(shade, box)
        self.screen.blit(text, text.get_rect(center=box.center))


def _parse_args(args):
    """Level-Nummer und/oder Werkzeug von der Kommandozeile, z.B. ["3", "hintergrund"]"""
    level_number, tool = 1, 0
    tools = {}
    for i, (tool_id, label, _) in enumerate(TOOLS):
        tools[tool_id.lower()] = i
        tools[label.lower()] = i
    for arg in args:
        word = arg.lower()
        if word.isdigit() and 1 <= int(word) <= config.LEVEL_COUNT:
            level_number = int(word)
        elif word in tools:
            tool = tools[word]
        else:
            print(f"[WARNUNG] Unbekannte Angabe '{arg}' - möglich: Level 1-{config.LEVEL_COUNT} "
                  f"oder {', '.join(label for _, label, _ in TOOLS)}")
    return level_number, tool


if __name__ == "__main__":
    LevelEditor(*_parse_args(sys.argv[1:])).run()
