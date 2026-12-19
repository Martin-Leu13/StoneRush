"""
Rock Rush Level-Editor - nur für Martin (ist im Spiel nirgends verlinkt)

Starten:   .venv\\Scripts\\python level_editor.py
Optional mit Level und/oder Werkzeug, z.B.:
           .venv\\Scripts\\python level_editor.py hintergrund
           .venv\\Scripts\\python level_editor.py 3 rissig

Gespeicherte Level landen in levels/level_01.json ... level_20.json.
Das Spiel lädt sie automatisch statt der erzeugten Level.
Level 1-10 sind Welt 1 (Steinberge), 11-20 Welt 2 (Wald), 21-30 Welt 3 (Ruinen), 31-40 Welt 4 (Wüste),
41-50 Welt 5 (Zauberberge), 51-60 Welt 6 (Raumstation) - mit deren Bildern und Musik.
Mit der Biom-Auswahl unten links (Taste B) bekommt ein Level das Aussehen einer anderen Welt.
Taste W setzt Waldwächter (fliegen dem Stein hinterher) - die gibt es in jeder Welt.
Taste G setzt Gleitsteine, Taste L Alpha-Gleitsteine (schneller, gleiten erst los, wenn sie den Stein sehen).
Taste U setzt Wüstenschleime (ihr Treffer lässt den Bildschirm 5 Sekunden lang schief stehen).
Taste I setzt das Power-up INVINCIBLE: einen rosa Smiley, der vor dem Stein davonläuft - wer ihn rammt,
ist unschlagbar, solange invincible.wav läuft. Taste J setzt das Power-up HEART: ein rotes Herz - wer ein
Leben verloren hat und es berührt, bekommt es zurück.
Taste P setzt statt des Ziels die RETTUNGSKAPSEL (für die Raumstation): Der Stein muss in 120 Sekunden
drin sein, sonst fliegt sie ohne ihn weg (GAME OVER). Taste 4 macht daraus wieder das normale Ziel.
Taste T (oder F5) testet das Level.
Auf "LEVEL 9" unten klicken (oder Taste N): Level-Nummer eintippen, Enter öffnet das Level.
Taste K setzt Killer Crystals (zeigen immer auf den Stein und verfolgen ihn schlau) - auf einem Waldwächter
macht K ihn zum Killer Crystal (und W wieder zurück).
Taste Y setzt SLIMERS MINIONS (Lord Slimers kleine Helfer in fliegenden Untertassen - kommen auf den Stein
zu und schießen rote Kugeln, ein Schlag erledigt sie). Auch Y, W und K tauschen die Art.
Bosse: 0 = Lord Slimer, E = Wild Empress, M = Wall Demon, X = Mumien-Sphere, C = Super Crystal -
jeder Boss geht in jedem Biom.
Die Werkzeuge stehen rechts in einer Liste, die man mit dem Mausrad scrollen kann.
"""
import sys
import pygame
import config
from sprite_manager import SpriteManager
from entities.enemy import Enemy
from entities.lotus import Lotus
from entities.forest_guard import load_art as load_guard_art
from entities import killer_crystal
from entities import slimer_minion
from entities.sliding_block import make_images as make_slider_images, next_direction, FALLBACK_COLOR as SLIDER_COLOR
from entities.sliding_block import ALPHA_DUST_COLORS
from entities import power_up
from      entities.sliding_block import DIRECTIONS as SLIDER_DIRECTIONS
from screens.game_screen import GameScreen
from world.level import portal_frame, BOSS_TYPES, boss_id, layout_biome
from world import level_file
from world.level_file import EMPTY, GROUND, CRACKED, SHOOTER, BACK_ROCK, WATER, SUSPICIOUS_WATER, WATER_CHARS
from entities.shooter import Shooter
from entities.escape_pod import EscapePod
from world.water import water_frame
from world.biome import BIOMES, biome_of
from world.sky import Sky
from systems.effects import BlockShadows, PortalGlow, shadow_sides
from main import LEVEL_MUSIC, BOSS_MUSIC, INVINCIBLE_MUSIC  # dieselbe Musik wie im Spiel
from music_fix import loop_safe  # WAV ohne Knacken beim Wiederholen (der Editor läuft nur am PC)

CELL = int(config.BLOCK_SIZE)
VIEW_WIDTH = 1024  # so breit ist das Level im Bild
PANEL_WIDTH = 176  # rechts daneben: die Werkzeug-Liste
WINDOW_WIDTH = VIEW_WIDTH + PANEL_WIDTH
VIEW_HEIGHT = config.LEVEL_HEIGHT_BLOCKS * CELL  # 640: das ganze Level passt in der Höhe drauf
TOOLBAR_HEIGHT = 80
WINDOW_HEIGHT = VIEW_HEIGHT + TOOLBAR_HEIGHT
SCROLL_SPEED = 700  # px/s mit Pfeiltasten
WHEEL_STEP = 3 * CELL  # px pro Mausrad-Raster
PALETTE_WHEEL_STEP = 60  # px pro Mausrad-Raster in der Werkzeug-Liste
MINIMAP_MAX_WIDTH = 590  # px: so breit wird die Minimap höchstens - lange Level werden hineingestaucht
MINIMAP_COL_WIDTH = 3  # px pro Spalte (solange die Minimap nicht zu breit wird)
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
    ("boss", "Lord Slimer", pygame.K_0),  # Boss: ersetzt das Ziel, besiegt = Level geschafft
    ("empress", "Wild Empress", pygame.K_e),  # die anderen Bosse (jeder Boss geht in jeder Welt)
    ("demon", "Wall Demon", pygame.K_m),
    ("guard", "Wächter", pygame.K_w),  # Waldwächter: fliegt dem Stein hinterher
    ("slider", "Gleitstein", pygame.K_g),  # gleitet in eine Richtung und zurück (nochmal anklicken = drehen)
    ("alpha", "Alpha-Gleitstein", pygame.K_l),  # schneller, gleitet erst los, wenn er den Stein sieht
    ("desert", "Wüstenschleim", pygame.K_u),  # wie der Schleim - sein Treffer dreht den Bildschirm
    ("sphere", "Mumien-Sphere", pygame.K_x),  # Boss von Welt 4
    ("killer", "Killer Crystal", pygame.K_k),  # zeigt immer auf den Stein, verfolgt ihn schlau
    ("crystal", "Super Crystal", pygame.K_c),  # Boss von Welt 5
    ("shooter", "Shooter", pygame.K_o),  # unzerstörbarer Block, der rote Laserkugeln schießt
    ("minion", "Slimers Minion", pygame.K_y),  # Welt 6: fliegt auf den Stein zu, schießt rote Kugeln
    ("invincible", "Unschlagbar", pygame.K_i),  # Power-up: rosa Smiley - rammen = unschlagbar
    ("heart", "Herz", pygame.K_j),  # Power-up: rotes Herz - berühren = ein Leben zurück
    ("pod", "Rettungskapsel", pygame.K_p),  # statt des Ziels: in 120 s einsteigen, sonst fliegt sie weg
]
# Zu lange Wörter dürfen in der Werkzeug-Liste hier umbrochen werden ("Wüsten-" / "schleim")
WORD_BREAKS = {"Wüstenschleim": "Wüsten-schleim", "Rettungskapsel": "Rettungs-kapsel"}
SLIME_TOOLS = ("enemy", "desert")  # Schleim und Wüstenschleim (anklicken macht ihn zur anderen Art)
DESERT_SLIME_COLOR = (255, 242, 0)  # gelb (Minimap)
SLIDER_TOOLS = ("slider", "alpha")  # Gleitstein und Alpha-Gleitstein (werden gleich gesetzt und gedreht)
# Waldwächter, Killer Crystal, SLIMERS MINION: Werkzeug -> Art (anklicken macht ihn zur anderen Art)
GUARD_TOOLS = {"guard": "guard", "killer": "crystal", "minion": "minion"}
CRYSTAL_COLOR = killer_crystal.PINK  # rosa (Minimap)
MINION_COLOR = (180, 180, 180)  # hellgrau wie seine Untertasse (Minimap)
ALPHA_SLIDER_COLOR = ALPHA_DUST_COLORS[0]  # lila (Minimap, falls das Bild fehlt)
# Boss-Werkzeuge und welchen Boss sie setzen (Name wie in der Level-Datei, siehe world/biome.py)
BOSS_TOOLS = {"boss": "slimer", "empress": "empress", "demon": "demon", "sphere": "sphere", "crystal": "crystal"}
# Werkzeuge für die Hintergrund- und die Wasser-Ebene und was sie dort hinsetzen.
# Beide Ebenen sind getrennt: ein Hintergrund-Stein kann unter Wasser liegen.
BACK_TOOLS = {"background": BACK_ROCK}
WATER_TOOLS = {"water": WATER, "suspicious": SUSPICIOUS_WATER}
LAYER_TOOLS = {**BACK_TOOLS, **WATER_TOOLS}
SOLID_CHARS = {GROUND: "ground", CRACKED: "cracked", SHOOTER: "shooter"}  # feste Blöcke (werfen Schatten)
KEY_LABELS = [pygame.key.name(key).upper() for _, _, key in TOOLS]  # "1" ... "0", "E", "W"
TOOL_INDEX = {tool: i for i, (tool, _, _) in enumerate(TOOLS)}

# Die Werkzeug-Liste rechts: Überschriften und Werkzeuge untereinander (scrollbar)
PALETTE_GROUPS = [
    ("Blöcke", ["ground", "cracked", "eraser"]),
    ("Figuren", ["player", "goal", "pod", "enemy", "desert", "guard", "killer", "minion", "shooter", "slider",
                 "alpha"]),
    ("Ebenen ohne Hitbox", ["background", "water", "suspicious"]),
    ("Bosse", ["boss", "empress", "demon", "sphere", "crystal"]),
    ("Power-ups", ["invincible", "heart"]),
]
PALETTE_TOP = 30  # darüber steht "WERKZEUGE"
PALETTE_HEADING = 26  # Höhe einer Überschrift
PALETTE_ROW = 58  # Höhe eines Werkzeugs


def _palette_entries():
    """[(Art, Wert, y, Höhe)]: Art "heading" (Wert = Text) oder "tool" (Wert = Nummer in TOOLS)"""
    entries, y = [], 0
    for heading, tools in PALETTE_GROUPS:
        entries.append(("heading", heading, y, PALETTE_HEADING))
        y += PALETTE_HEADING
        for tool in tools:
            entries.append(("tool", TOOL_INDEX[tool], y, PALETTE_ROW))
            y += PALETTE_ROW
    listed = {value for kind, value, _, _ in entries if kind == "tool"}
    for i in range(len(TOOLS)):  # (falls ein Werkzeug in keiner Gruppe steht)
        if i not in listed:
            entries.append(("tool", i, y, PALETTE_ROW))
            y += PALETTE_ROW
    return entries, y


PALETTE_ENTRIES, PALETTE_HEIGHT = _palette_entries()

HELP_LINES = [
    "LEVEL-EDITOR",
    "",
    "Linke Maustaste (auch ziehen): setzen      Rechte Maustaste: löschen",
    "Werkzeuge: Liste rechts (Mausrad darüber = scrollen) oder Tasten:",
    "1-6: Boden, Rissig, Schleim, Ziel, Start, Radierer",
    "7: Hintergrund-Stein - ohne Hitbox, liegt hinter den Blöcken",
    "   (sichtbar, wenn der Block davor zerstört wird)",
    "8: Wasser - ohne Hitbox, halb durchsichtig, macht den Stein langsamer",
    "9: Verdächtiges Wasser - daraus springt ein Lotus, wenn der Stein nah ist",
    "   (Wasser auf einen Hintergrund-Stein setzen: der Stein liegt dann unter Wasser)",
    "0: Lord Slimer, E: Wild Empress, M: Wall Demon, X: Mumien-Sphere, C: Super Crystal - ein Boss",
    "   ersetzt das Ziel (besiegt = Level geschafft; jeder Boss geht in jeder Welt; Ziel setzen = Boss weg)",
    "W: Waldwächter - fliegt dem Stein hinterher und stößt herab (Rammen erledigt ihn)",
    "K: Killer Crystal - zeigt immer auf den Stein, verfolgt ihn schlau und stößt zu (K/W tauscht die Art)",
    "Y: Slimers Minion - fliegt auf den Stein zu und schießt rote Kugeln, ein Schlag erledigt ihn (Y/W/K tauscht)",
    "O: Shooter - unzerstörbarer Block (man kann draufstehen), schießt rote Laserkugeln durch Wände, wenn der Stein nah ist",
    "G: Gleitstein - gleitet in Pfeilrichtung bis zum nächsten Boden-Block und zurück,",
    "   zerbricht rissige Blöcke, schiebt Schleime und zerquetscht sie (nochmal anklicken = drehen)",
    "L: Alpha-Gleitstein - wie G, aber schneller: gleitet erst los, wenn er den Stein sieht",
    "U: Wüstenschleim - wie der Schleim, aber sein Treffer dreht den Bildschirm 5 Sekunden lang",
    "I: Power-up Unschlagbar - rosa Smiley, läuft davon; rammen = unschlagbar (so lang wie invincible.wav)",
    "J: Power-up Herz - rotes Herz; wer ein Leben verloren hat und es berührt, bekommt es zurück",
    "P: Rettungskapsel - statt des Ziels: in 2 Minuten einsteigen, sonst fliegt sie weg (4 = wieder das Ziel)",
    "Mausrad / Pfeiltasten: scrollen     Pos1 / Ende: Anfang / Ende     + / -: Level 10 Blöcke länger / kürzer",
    "Bild auf / Bild ab: anderes Level   N (oder Klick auf LEVEL): Nummer eintippen   Strg+S: speichern",
    "B: Biom (Aussehen, Blöcke, Musik) - unten links, auch zum Anklicken",
    "   (Standard: Level 1-10 Steinberge, 11-20 Wald, 21-30 Ruinen, 31-40 Wüste, 41-50 Zauberberge,",
    "    51-60 Raumstation: dort bewegt sich alles wie im Wasser)",
    "Strg+Z: rückgängig                         Strg+R: Original-Level laden",
    "T: Level testen (im Test: ESC = zurück, P = Pause)   H: Hilfe   ESC: beenden",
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

    ESC_LEAVES_LEVEL = True  # ESC im Test: gleich zurück in den Editor (P = Pause-Menü)
    PAUSE_EXIT_LABEL = "EDITOR"  # im Pause-Menü statt "LEVEL SELECT"

    def __init__(self, editor):
        self.editor = editor
        self.progress = _TestProgress()

    def show_level_select(self, selected=None):
        screen = self.editor.test_screen
        won = screen is not None and screen.level_complete
        boss = screen is not None and screen.level.boss is not None
        reached = "Boss besiegt!" if boss else "Ziel erreicht!"
        self.editor.end_test(f"{reached} Test beendet." if won else "Test beendet.")

    def show_game_over(self, level_number, reason=None):
        self.editor.end_test("Game Over im Test." if reason is None else "Game Over im Test: Kapsel weg!")

    def play_level_music(self, boss, biome=0):
        """Vom GameScreen: Level-Musik (läuft sie schon, läuft sie einfach weiter)"""
        self.editor._play_test_music()

    def play_invincible_music(self):
        """Vom GameScreen: Power-up INVINCIBLE gerammt - invincible.wav von vorne"""
        self.editor.test_music = None
        self.editor._play_test_music(INVINCIBLE_MUSIC)

    def show_title(self):
        self.editor.end_test("Test beendet.")

    def quit(self):
        self.editor.running = False


class LevelEditor:
    def __init__(self, level_number=1, tool=0):
        pygame.init()
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        pygame.display.set_caption("Rock Rush Level-Editor")
        self.clock = pygame.time.Clock()

        self.font = pygame.font.Font(None, 24)
        self.small_font = pygame.font.Font(None, 19)
        self.label_font = pygame.font.Font(None, 17)
        self.big_font = pygame.font.Font(None, 34)
        self.help_font = pygame.font.Font(None, 26)
        self._load_images()
        self.biome = 0  # _load_images hat die Bilder von Welt 1 geladen
        self.palette_scroll = 0.0  # wie weit die Werkzeug-Liste gescrollt ist (px)
        self.palette_target = 0.0  # dorthin gleitet sie
        self.palette_drag = None  # Maus-y beim Ziehen des Schiebers (sonst None)

        self.running = True
        self.tool = tool
        self.scroll_x = 0.0
        self.show_help = True
        self.test_music = None  # welches Stück beim Testen gerade läuft
        self.message = ""
        self.message_timer = 0.0
        self.confirm = None  # (Aktion, Beschreibung) während eine Rückfrage offen ist
        self.level_input = None  # Level-Nummer, die gerade eingetippt wird (Text) - None: keine Eingabe
        self.stroke_mode = None  # "paint" / "erase" solange eine Maustaste gedrückt ist
        self.stroke_start = False  # gerade erst geklickt (nicht gezogen): ein Gleitstein dreht sich dann
        self.slider_direction = "right"  # in diese Richtung gleitet der nächste gesetzte Gleitstein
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
        self.sky = Sky((VIEW_WIDTH, VIEW_HEIGHT), biome=0)  # wie im Spiel: Licht, Wolken, Vignette
        self.shadows = BlockShadows(CELL)  # Schatten der Blöcke nach rechts unten (wie im Spiel)
        self.portal_glow = None  # grünes Leuchten ums Portal (in der Größe des Portal-Bilds)
        self.img = {
            "ground": scale(sprites.get_sprite("block_ground"), (CELL, CELL)),
            "cracked": scale(sprites.get_sprite("block_cracked"), (CELL, CELL)),
            "background": scale(sprites.get_sprite("block_background"), (CELL, CELL)),
            "player": scale(sprites.get_sprite("player_idle"), (CELL, CELL)),
        }
        # Mit dem Hintergrund-Werkzeug werden die Blöcke durchsichtig,
        # damit man sieht, was dahinter liegt
        self.img["shooter"] = Shooter.images()[(0, 0)]  # Shooter: ein Block (in jeder Welt gleich)
        self.faded = {}
        for name in ("ground", "cracked", "shooter"):
            faded = self.img[name].copy()
            faded.set_alpha(90)
            self.faded[name] = faded
        slime = Enemy.make_sprite(config.ENEMY_SPRITE_SCALE)
        if slime is None:
            slime = pygame.Surface((CELL - 4, CELL // 2))
            slime.fill(config.COLOR_ENEMY)
        self.img["enemy"] = slime
        self.img["desert"] = Enemy.make_sprite(config.ENEMY_SPRITE_SCALE, "desert_slime") or slime
        self.img["goal"] = self._make_goal_image()
        self.lotus = Lotus.make_sprite()
        self.img["water"] = water_frame(CELL, True, ticks=0).copy()
        suspicious = pygame.Surface((CELL, CELL), pygame.SRCALPHA)
        if self.lotus is not None:
            suspicious.blit(self.lotus, (0, 4))
        suspicious.blit(self.img["water"], (0, 0))
        self.img["suspicious"] = suspicious
        self._load_boss_images()  # beide Bosse
        guard = load_guard_art()  # Waldwächter: flattert auch im Editor
        if guard["frames"] is not None:
            self.guard_frames = guard["frames"][False]
        else:
            image = pygame.Surface((int(guard["body_size"][0]), int(guard["body_size"][1])))
            image.fill((25, 126, 52))
            self.guard_frames = [image]
        self.guard_body = guard["body_center"]  # die Mitte seines Körpers liegt in der Mitte des Felds
        self.img["guard"] = self.guard_frames[0]
        self.img["killer"] = killer_crystal.preview_image()  # Killer Crystal: Spitze nach oben
        minion_art = slimer_minion.load_art()  # SLIMERS MINION: das Feuer flackert auch im Editor
        if minion_art["frames"] is not None:
            self.minion_frames = minion_art["frames"][False]
        else:
            image = pygame.Surface((int(minion_art["body_size"][0]), int(minion_art["body_size"][1])))
            image.fill(MINION_COLOR)
            self.minion_frames = [image]
        self.minion_body = minion_art["body_center"]  # die Mitte seines Körpers liegt in der Mitte des Felds
        self.img["minion"] = self.minion_frames[0]
        # Gleitstein und Alpha-Gleitstein: ein Bild pro Richtung (Auge schaut dorthin, dazu ein Pfeil)
        self.slider_imgs, self.slider_ghosts = {}, {}  # Werkzeug ("slider"/"alpha") -> {Richtung: Bild}
        for tool, sprite, color in (("slider", "sliding_block", SLIDER_COLOR),
                                    ("alpha", "alpha_sliding_block", ALPHA_SLIDER_COLOR)):
            slider_images = make_slider_images(CELL, sprite)
            self.slider_imgs[tool], self.slider_ghosts[tool] = {}, {}
            for direction in SLIDER_DIRECTIONS:
                if slider_images is not None:
                    image = slider_images[direction].copy()
                else:
                    image = pygame.Surface((CELL, CELL), pygame.SRCALPHA)
                    image.fill(color)
                self._draw_slider_arrow(image, direction)
                self.slider_imgs[tool][direction] = image
                ghost = image.copy()
                ghost.set_alpha(130)
                self.slider_ghosts[tool][direction] = ghost
            self.img[tool] = self.slider_imgs[tool]["right"]

        # Power-up INVINCIBLE: der rosa Smiley (wie im Spiel etwas kleiner als ein Feld)
        smiley = power_up.smiley_image()
        if smiley is None:
            smiley = pygame.Surface((power_up.SIZE, power_up.SIZE))
            smiley.fill(power_up.COLOR)
        self.img["invincible"] = smiley
        self.img["heart"] = power_up.heart_image()  # Power-up HEART: das rote Herz
        self.img["pod"] = self._make_pod_image()  # Rettungskapsel (statt des Ziels)

        # Halbdurchsichtige Vorschau unter dem Mauszeiger
        self.ghost = {}
        for name, image in self.img.items():
            ghost = image.copy()
            ghost.set_alpha(130)
            self.ghost[name] = ghost

        # Symbole für die Werkzeugleiste
        self.icons = {name: self._fit(image, 40) for name, image in self.img.items()}
        self.icons["eraser"] = self._make_eraser_icon()
        for tool, boss in BOSS_TOOLS.items():
            frames, box = self.boss_art[boss]
            self.icons[tool] = self._fit(frames[0].subsurface(box), 44)
            ghost = frames[0].copy()
            ghost.set_alpha(130)
            self.ghost[tool] = ghost

        # Raster-Linien
        self.grid_overlay = pygame.Surface((VIEW_WIDTH + CELL, VIEW_HEIGHT), pygame.SRCALPHA)
        for x in range(0, VIEW_WIDTH + CELL, CELL):
            pygame.draw.line(self.grid_overlay, (255, 255, 255, 35), (x, 0), (x, VIEW_HEIGHT))
        for y in range(0, VIEW_HEIGHT, CELL):
            pygame.draw.line(self.grid_overlay, (255, 255, 255, 35), (0, y), (VIEW_WIDTH + CELL, y))

    @staticmethod
    def _draw_slider_arrow(image, direction):
        """Kleiner weißer Pfeil am Rand des Gleitsteins: in diese Richtung gleitet er"""
        dx, dy = SLIDER_DIRECTIONS[direction]
        c = pygame.Vector2(image.get_width() / 2, image.get_height() / 2)
        d, across = pygame.Vector2(dx, dy), pygame.Vector2(-dy, dx)
        tip, base = c + d * (CELL / 2 - 2), c + d * (CELL / 2 - 9)
        points = [tip, base + across * 6, base - across * 6]
        pygame.draw.polygon(image, (255, 255, 255), points)
        pygame.draw.polygon(image, (0, 0, 0), points, 1)

    def _slider_path(self, col, row, direction):
        """Die Felder, über die ein Gleitstein gleitet (bis vor den nächsten Boden-Block, den Rand
        oder einen anderen Gleitstein - rissige Blöcke zerbricht er unterwegs)"""
        dx, dy = SLIDER_DIRECTIONS[direction]
        layout, cells = self.layout, []
        c, r = col + dx, row + dy
        while layout.in_bounds(c, r) and layout.get(c, r) != GROUND and (c, r) not in layout.sliders:
            cells.append((c, r))
            c, r = c + dx, r + dy
        return cells

    def _render_slider_path(self, surface, col, row, direction, scroll, alpha=90):
        """Gepunktete Linie: so weit gleitet der Gleitstein"""
        dot = pygame.Surface((6, 6), pygame.SRCALPHA)
        dot.fill((190, 210, 255, alpha))
        for c, r in self._slider_path(col, row, direction):
            surface.blit(dot, (c * CELL - scroll + CELL // 2 - 3, r * CELL + CELL // 2 - 3))

    @staticmethod
    def _make_pod_image():
        """Die Rettungskapsel (wie im Spiel, mit offener Tür)"""
        width = level_file.GOAL_WIDTH_CELLS * CELL
        height = level_file.GOAL_HEIGHT_CELLS * CELL
        pod = EscapePod(pygame.Rect(0, 0, width, height))
        image = pygame.Surface(pod.rect.size, pygame.SRCALPHA)
        pod.render(image, (pod.rect.x, pod.rect.y))
        return image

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
        """Hintergrund und Blöcke der Welt (biome, siehe world/biome.py) - ab Level 11 der Wald,
        oder was in der Biom-Auswahl eingestellt ist"""
        if biome == self.biome:
            return
        self.biome = biome
        sprites = SpriteManager()
        scale = pygame.transform.scale
        self.sky = Sky((VIEW_WIDTH, VIEW_HEIGHT), biome=biome)  # Himmel der Welt (Wüste: Sonne, Flimmern)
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
        self.biome_icon = self._fit(self.img["ground"], 30)
        # Wächter: in den Zauberbergen mit Schmetterlingsflügeln (entities/forest_guard.py)
        guard = load_guard_art(BIOMES[biome].get("guard"))
        if guard["frames"] is not None:
            self.guard_frames = guard["frames"][False]
            self.guard_body = guard["body_center"]
            self.img["guard"] = self.guard_frames[0]
            ghost = self.img["guard"].copy()
            ghost.set_alpha(130)
            self.ghost["guard"] = ghost
            self.icons["guard"] = self._fit(self.img["guard"], 40)

    def _load_boss_images(self):
        """Bilder beider Bosse (flattern / flackern auch im Editor)"""
        self.boss_art = {}  # "slimer"/"empress"/"demon"/"sphere"/"crystal" -> (Bilder, sichtbarer Teil der Bilder)
        for name, boss_type in BOSS_TYPES.items():
            art = boss_type._load_art()
            frames = art.get("preview") or art["frames"][False]  # (der Super Crystal mit seinem Rand)
            box = frames[0].get_bounding_rect()
            for frame in frames[1:]:
                box = box.union(frame.get_bounding_rect())
            self.boss_art[name] = (frames, box)  # (die Empress hat Platz für ihre Flügel)
        self.biome_icon = self._fit(self.img["ground"], 30)

    def _load_level(self, level_number):
        layout = level_file.load_layout(level_number)
        self.has_file = layout is not None
        self.layout = layout if layout is not None else level_file.generated_layout(level_number)
        self.level_number = level_number
        self._sync_biome()
        self.undo_stack = []
        self.dirty = False
        self.version += 1
        self._scroll_to(self.scroll_x)  # das neue Level ist vielleicht kürzer
        source = "eigene Datei" if self.has_file else "erzeugtes Original"
        world = BIOMES[self.biome]["editor_name"]
        self._show_message(f"Level {level_number} geladen ({world}, {source}, {self.layout.width} Blöcke lang)")

    def _sync_biome(self):
        """Bilder passend zum Biom des Levels (Standard oder in der Biom-Auswahl eingestellt)"""
        self._apply_biome(layout_biome(self.layout, self.level_number))

    def _placed_boss(self):
        """Welcher Boss im Level steht ("slimer"/"empress"/"demon"/"sphere"/"crystal") - oder None"""
        if self.layout.boss is None:
            return None
        return boss_id(self.layout.boss_type, self.biome)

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
        self.sky.update(delta)  # Wolken, Blätter, Sterne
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
        self.palette_scroll += (self.palette_target - self.palette_scroll) * min(1.0, delta * 16)
        if abs(self.palette_target - self.palette_scroll) < 0.5:
            self.palette_scroll = self.palette_target

    def _max_scroll(self):
        return self.layout.width * CELL - VIEW_WIDTH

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
            if hasattr(event, "pos"):
                # das Spiel ist in der Mitte des Editor-Fensters: Maus auf das Spielbild umrechnen
                # (sonst trifft man im Pause-Menü keinen Knopf)
                left, top = self._game_rect().topleft
                event = pygame.event.Event(event.type, {**event.dict, "pos": (event.pos[0] - left, event.pos[1] - top)})
            self.test_screen.handle_event(event)
            return
        if self.confirm is not None:
            self._handle_confirm(event)
            return
        if self.level_input is not None and event.type == pygame.KEYDOWN:
            self._handle_level_input(event)  # (Ziffern sind gerade keine Werkzeuge)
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
            elif self.palette_drag is not None:
                self._drag_palette(event.pos)
        elif event.type == pygame.MOUSEWHEEL:
            if self._palette_rect().collidepoint(pygame.mouse.get_pos()):
                self._scroll_palette_to(self.palette_target - event.y * PALETTE_WHEEL_STEP)
            else:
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
        elif event.key in (pygame.K_t, pygame.K_F5):  # T: manche Tastaturen schicken F5 gar nicht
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
        elif event.key == pygame.K_b:
            self._change_biome(-1 if event.mod & pygame.KMOD_SHIFT else 1)
        elif event.key == pygame.K_n:
            self._start_level_input()
        else:
            for i, (_, _, key) in enumerate(TOOLS):
                if event.key == key:
                    self._select_tool(i)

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

    def _start_level_input(self):
        """Level-Nummer eintippen (unten, wo "LEVEL 9" steht)"""
        self.level_input = ""
        self.show_help = False
        self._show_message(f"Level-Nummer eintippen (1-{config.LEVEL_COUNT}) - Enter: öffnen, ESC: abbrechen")

    def _handle_level_input(self, event):
        if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            text, self.level_input = self.level_input, None
            if text:
                self._go_to_level(int(text))
        elif event.key == pygame.K_ESCAPE:
            self.level_input = None
            self.message_timer = 0
        elif event.key == pygame.K_BACKSPACE:
            self.level_input = self.level_input[:-1]
        elif len(event.unicode) == 1 and event.unicode in "0123456789":
            if len(self.level_input) < len(str(config.LEVEL_COUNT)):
                self.level_input = (self.level_input + event.unicode).lstrip("0")

    def _go_to_level(self, target):
        if not 1 <= target <= config.LEVEL_COUNT:
            self._show_message(f"Level {target} gibt es nicht (1-{config.LEVEL_COUNT})")
        elif target == self.level_number:
            self._show_message(f"Level {target} ist schon offen")
        else:
            self._request(lambda: self._load_level(target), f"Level {target} öffnen")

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
        if self.level_input is not None and not self._level_title_rect().collidepoint(pos):
            self.level_input = None  # woanders hingeklickt: Eingabe abbrechen
        if self._palette_rect().collidepoint(pos) or self._scrollbar_rect().collidepoint(pos):
            if button == 1:
                self._palette_click(pos)
        elif pos[1] < VIEW_HEIGHT and pos[0] < VIEW_WIDTH:
            self.show_help = False
            self.stroke_mode = "erase" if button == 3 else "paint"
            # Mit dem Hintergrund-Werkzeug löscht man nur den Hintergrund, mit den Wasser-Werkzeugen
            # nur Wasser. Sonst entscheidet das erste Feld mit etwas darauf: liegt vorne etwas, wird
            # (den ganzen Strich lang) nur vorne gelöscht - Wasser und Hintergrund bleiben.
            tool = TOOLS[self.tool][0]
            self.erase_layer = ("back" if tool in BACK_TOOLS else "water" if tool in WATER_TOOLS
                                else "boss" if tool in BOSS_TOOLS else None)
            self.stroke_snapshot = self.layout.copy()
            self.stroke_changed = False
            self.stroke_start = True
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
        self.palette_drag = None

    def _cell_at(self, pos):
        x, y = pos
        if not (0 <= x < VIEW_WIDTH and 0 <= y < VIEW_HEIGHT):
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
        self.stroke_start = False
        if changed:
            self.stroke_changed = True
            self.version += 1

    def _apply_tool(self, tool, col, row):
        layout = self.layout
        cell = (col, row)
        if tool in ("ground", "cracked", "shooter"):  # (der Shooter ist ein Block)
            char = {"ground": GROUND, "cracked": CRACKED, "shooter": SHOOTER}[tool]
            if cell == layout.player or layout.get(col, row) == char:
                return False
            layout.set(col, row, char)
            layout.enemies.discard(cell)
            layout.desert_slimes.discard(cell)
            layout.remove_guard(cell)
            layout.sliders.pop(cell, None)
            layout.alpha_sliders.discard(cell)
            layout.powerups.pop(cell, None)
            return True
        if tool in SLIME_TOOLS:
            desert = tool == "desert"
            if cell in layout.enemies:
                # ein Schleim der anderen Art wird zu dieser Art
                if layout.is_desert_slime(cell) == desert:
                    return False
                self._set_desert(cell, desert)
                return True
            if (layout.get(col, row) != EMPTY or cell == layout.player
                    or cell in layout.guards or cell in layout.sliders or cell in layout.powerups):
                return False
            layout.enemies.add(cell)
            self._set_desert(cell, desert)
            return True
        if tool in GUARD_TOOLS:
            # schwebt in der Mitte des Felds: nicht in einem Block, nicht auf Start oder Schleim
            kind = GUARD_TOOLS[tool]
            if cell in layout.guards:
                # ein Wächter der anderen Art wird zu dieser Art
                if layout.guard_kind(cell) == kind:
                    return False
                layout.set_guard_kind(cell, kind)
                return True
            if (layout.get(col, row) != EMPTY or cell == layout.player or cell in layout.enemies
                    or cell in layout.sliders or cell in layout.powerups):
                return False
            layout.set_guard_kind(cell, kind)
            return True
        if tool in power_up.KINDS:
            # steht unten mittig im Feld (wie ein Schleim): nicht in einem Block, nicht auf anderen Figuren
            if cell in layout.powerups:  # ein anderes Power-up wird zu diesem
                if layout.powerups[cell] == tool:
                    return False
                layout.powerups[cell] = tool
                return True
            if (layout.get(col, row) != EMPTY or cell == layout.player or cell in layout.enemies
                    or cell in layout.guards or cell in layout.sliders):
                return False
            layout.powerups[cell] = tool
            return True
        if tool in SLIDER_TOOLS:
            alpha = tool == "alpha"
            if cell in layout.sliders:
                # Anklicken (nicht beim Ziehen) dreht ihn im Uhrzeigersinn - die nächsten gleiten auch so.
                # Ein Gleitstein der anderen Art wird stattdessen zu dieser Art (Richtung bleibt).
                if not self.stroke_start:
                    return False
                if layout.is_alpha_slider(cell) != alpha:
                    self._set_alpha(cell, alpha)
                    return True
                layout.sliders[cell] = self.slider_direction = next_direction(layout.sliders[cell])
                return True
            if (layout.get(col, row) != EMPTY or cell == layout.player or cell in layout.enemies
                    or cell in layout.guards or cell in layout.powerups):
                return False
            layout.sliders[cell] = self.slider_direction
            self._set_alpha(cell, alpha)
            return True
        if tool == "player":
            if layout.get(col, row) != EMPTY or cell == layout.player:
                return False
            layout.enemies.discard(cell)
            layout.desert_slimes.discard(cell)
            layout.remove_guard(cell)
            layout.sliders.pop(cell, None)
            layout.alpha_sliders.discard(cell)
            layout.powerups.pop(cell, None)
            layout.player = cell
            return True
        if tool in ("goal", "pod"):
            goal = layout.clamp_goal(col, row)
            pod = tool == "pod"  # Rettungskapsel statt des Portals
            if goal == layout.goal and layout.boss is None and layout.escape_pod == pod:
                return False
            layout.goal = goal
            layout.escape_pod = pod
            layout.boss = None  # Ziel statt Boss
            return True
        if tool in BOSS_TOOLS:
            boss = layout.clamp_boss(col, row)
            if boss == layout.boss and self._placed_boss() == BOSS_TOOLS[tool]:
                return False
            layout.boss = boss  # das Ziel ist damit weg (bleibt aber gespeichert, falls der Boss geht)
            layout.boss_type = BOSS_TOOLS[tool]  # Lord Slimer, Wild Empress, Wall Demon, Mumien-Sphere oder Super Crystal (in jedem Biom)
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
                     or (col, row) in layout.guards or (col, row) in layout.sliders
                     or (col, row) in layout.powerups)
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
            layout.desert_slimes.discard((col, row))
            return True
        if (col, row) in layout.guards:
            layout.remove_guard((col, row))
            return True
        if (col, row) in layout.sliders:
            del layout.sliders[(col, row)]
            layout.alpha_sliders.discard((col, row))
            return True
        if (col, row) in layout.powerups:
            del layout.powerups[(col, row)]
            return True
        return False

    def _set_desert(self, cell, desert):
        """Schleim auf diesem Feld zum Wüstenschleim machen (oder zum normalen)"""
        if desert:
            self.layout.desert_slimes.add(cell)
        else:
            self.layout.desert_slimes.discard(cell)

    def _set_alpha(self, cell, alpha):
        """Gleitstein auf diesem Feld zum Alpha-Gleitstein machen (oder zum normalen)"""
        if alpha:
            self.layout.alpha_sliders.add(cell)
        else:
            self.layout.alpha_sliders.discard(cell)

    def _slider_tool(self, cell):
        """Welche Art Gleitstein steht hier? ("slider" oder "alpha")"""
        return "alpha" if self.layout.is_alpha_slider(cell) else "slider"

    def _boss_image_rect(self, col, row, boss):
        """Wo das Bild des Bosses ("slimer"/"empress", Mitte auf diesem Feld) im Level liegt, in Pixeln"""
        rect = self.boss_art[boss][0][0].get_rect()
        rect.center = (int((col + 0.5) * CELL), int((row + 0.5) * CELL))
        return rect

    def _boss_rect(self, col, row, boss):
        """Der sichtbare Teil des Bosses (ohne den leeren Rand seines Bilds), in Pixeln"""
        return self.boss_art[boss][1].move(self._boss_image_rect(col, row, boss).topleft)

    def _boss_at(self, col, row):
        """Liegt der Boss auf diesem Feld?"""
        boss = self.layout.boss
        return boss is not None and self._boss_rect(*boss, self._placed_boss()).collidepoint(
            (col + 0.5) * CELL, (row + 0.5) * CELL)

    # -------------------------------------------------------- Werkzeug-Liste (rechts)

    def _palette_rect(self):
        """Der Bereich der Liste, in dem die Werkzeuge stehen (darin wird gescrollt)"""
        return pygame.Rect(VIEW_WIDTH, PALETTE_TOP, PANEL_WIDTH - 12, VIEW_HEIGHT - PALETTE_TOP)

    def _scrollbar_rect(self):
        return pygame.Rect(WINDOW_WIDTH - 11, PALETTE_TOP + 2, 8, VIEW_HEIGHT - PALETTE_TOP - 4)

    def _max_palette_scroll(self):
        return max(0, PALETTE_HEIGHT - self._palette_rect().height + 6)

    def _scroll_palette_to(self, y):
        self.palette_target = float(max(0, min(self._max_palette_scroll(), y)))

    def _thumb_rect(self):
        """Schieber der Bildlaufleiste"""
        track = self._scrollbar_rect()
        visible = self._palette_rect().height
        height = max(30, int(track.height * min(1.0, visible / max(1, PALETTE_HEIGHT))))
        top = track.y
        if self._max_palette_scroll() > 0:
            top += int((track.height - height) * self.palette_scroll / self._max_palette_scroll())
        return pygame.Rect(track.x, top, track.width, height)

    def _tool_rect(self, index):
        """Wo das Werkzeug gerade in der Liste steht (kann aus dem sichtbaren Bereich gescrollt sein)"""
        for kind, value, y, height in PALETTE_ENTRIES:
            if kind == "tool" and value == index:
                return pygame.Rect(VIEW_WIDTH + 6, PALETTE_TOP + y - int(self.palette_scroll), PANEL_WIDTH - 24,
                                   height - 6)
        return pygame.Rect(0, 0, 0, 0)

    def _select_tool(self, index):
        """Werkzeug wählen (auch mit der Taste) - die Liste scrollt hin, wenn es nicht zu sehen ist"""
        self.tool = index
        rect = self._tool_rect(index)
        area = self._palette_rect()
        if rect.top < area.top:
            self._scroll_palette_to(self.palette_target - (area.top - rect.top) - PALETTE_HEADING)
        elif rect.bottom > area.bottom:
            self._scroll_palette_to(self.palette_target + (rect.bottom - area.bottom) + 6)

    def _palette_click(self, pos):
        if self._scrollbar_rect().collidepoint(pos):
            thumb = self._thumb_rect()
            if not thumb.collidepoint(pos):  # neben den Schieber: dorthin springen
                track = self._scrollbar_rect()
                share = (pos[1] - track.y - thumb.height / 2) / max(1, track.height - thumb.height)
                self._scroll_palette_to(share * self._max_palette_scroll())
                self.palette_scroll = self.palette_target
            self.palette_drag = (pos[1], self.palette_scroll)
            return
        for i in range(len(TOOLS)):
            if self._tool_rect(i).collidepoint(pos):
                self.tool = i
                return

    def _drag_palette(self, pos):
        start_y, start_scroll = self.palette_drag
        track = self._scrollbar_rect()
        free = max(1, track.height - self._thumb_rect().height)
        self._scroll_palette_to(start_scroll + (pos[1] - start_y) * self._max_palette_scroll() / free)
        self.palette_scroll = self.palette_target

    # -------------------------------------------------------- Leiste unten

    def _biome_rect(self):
        """Biom-Auswahl unten links: linke Hälfte = voriges Biom, rechte Hälfte = nächstes"""
        return pygame.Rect(10, VIEW_HEIGHT + 24, 250, 46)

    def _prev_rect(self):
        return pygame.Rect(284, VIEW_HEIGHT + 8, 22, 34)

    def _next_rect(self):
        return pygame.Rect(436, VIEW_HEIGHT + 8, 22, 34)

    def _level_title_rect(self):
        """"LEVEL 9" zwischen den Pfeilen - anklicken: Level-Nummer eintippen"""
        prev_rect, next_rect = self._prev_rect(), self._next_rect()
        return pygame.Rect(prev_rect.right + 4, prev_rect.y, next_rect.left - prev_rect.right - 8, prev_rect.height)

    def _minimap_rect(self):
        width = min(MINIMAP_MAX_WIDTH, self.layout.width * MINIMAP_COL_WIDTH)
        return pygame.Rect(484, VIEW_HEIGHT + 10, width, MINIMAP_HEIGHT)

    def _minimap_scale(self):
        """px pro Spalte in der Minimap (lange Level werden schmaler gezeichnet)"""
        return self._minimap_rect().width / self.layout.width

    def _save_rect(self):
        return pygame.Rect(WINDOW_WIDTH - 108, VIEW_HEIGHT + 6, 100, 32)

    def _test_rect(self):
        return pygame.Rect(WINDOW_WIDTH - 108, VIEW_HEIGHT + 42, 100, 32)

    def _toolbar_click(self, pos):
        biome_rect = self._biome_rect()
        if biome_rect.collidepoint(pos):
            self._change_biome(-1 if pos[0] < biome_rect.centerx else 1)
        elif self._prev_rect().collidepoint(pos):
            self._change_level(-1)
        elif self._next_rect().collidepoint(pos):
            self._change_level(1)
        elif self._level_title_rect().collidepoint(pos):
            self._start_level_input()
        elif self._save_rect().collidepoint(pos):
            self._save()
        elif self._test_rect().collidepoint(pos):
            self._start_test()
        elif self._minimap_rect().collidepoint(pos):
            self.minimap_drag = True
            self._scroll_from_minimap(pos)

    def _scroll_from_minimap(self, pos):
        col = (pos[0] - self._minimap_rect().x) / self._minimap_scale()
        self._scroll_to(col * CELL - VIEW_WIDTH / 2)  # angeklickte Stelle in die Mitte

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
        self._sync_biome()  # (vielleicht war es eine Änderung des Bioms)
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
        self._sync_biome()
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

    def _change_biome(self, step):
        """Anderes Biom für dieses Level: Hintergrund, Blöcke und Musik einer anderen Welt"""
        new = (self.biome + step) % len(BIOMES)
        if new == self.biome:
            return
        self._push_undo(self.layout.copy())
        if self.layout.boss is not None and self.layout.boss_type is None:
            # der Boss bleibt, wer er ist (sonst käme mit dem Biom ein anderer Boss)
            self.layout.boss_type = self._placed_boss()
        default = biome_of(self.level_number)
        self.layout.biome = None if new == default else BIOMES[new]["id"]
        self.dirty = True
        self.version += 1
        self._sync_biome()
        note = " (Standard)" if new == default else ""
        self._show_message(f"Biom: {BIOMES[new]['editor_name']}{note} - Aussehen, Blöcke und Musik")

    def _change_level(self, step):
        target = self.level_number + step
        if 1 <= target <= config.LEVEL_COUNT:
            self._request(lambda: self._load_level(target), f"Level {target} öffnen")

    def _start_test(self):
        self.stroke_mode = None
        self.test_end_message = None
        self.test_music = None  # (jeder Test fängt die Musik von vorne an)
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

    def _play_test_music(self, path=None):
        """Beim Testen läuft die Level-Musik (jedes Mal von vorne), im Editor ist es still.
        path: ein anderes Stück (invincible.wav nach dem Power-up) - läuft es schon, passiert nichts"""
        boss = self.layout.boss is not None or self.layout.escape_pod  # (Rettungskapsel: auch Boss-Musik)
        path = path or (BOSS_MUSIC if boss else LEVEL_MUSIC[self.biome])
        if path == getattr(self, "test_music", None):
            return
        self.test_music = path
        try:
            music = loop_safe(path)
            self._music_source = music  # aufheben: pygame liest beim Spielen daraus
            if isinstance(music, str):
                pygame.mixer.music.load(music)
            else:
                pygame.mixer.music.load(music, "wav")
            pygame.mixer.music.play(-1)  # -1 = Endlosschleife
        except (pygame.error, OSError) as e:
            print(f"[WARNUNG] Musik konnte nicht gestartet werden: {e}")

    def _stop_test_music(self):
        self.test_music = None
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

    @staticmethod
    def _game_rect():
        """Wo das Spiel beim Testen im Editor-Fenster ist (in der Mitte)"""
        return pygame.Rect((WINDOW_WIDTH - config.WINDOW_WIDTH) // 2, (WINDOW_HEIGHT - config.WINDOW_HEIGHT) // 2,
                           config.WINDOW_WIDTH, config.WINDOW_HEIGHT)

    def _render_test(self):
        self.screen.fill(config.COLOR_BLACK)
        game_rect = self._game_rect()
        self.test_screen.render(self.screen.subsurface(game_rect))
        caption = self.font.render(f"TEST Level {self.level_number}  -  ESC: zurück zum Editor", True, COLOR_TEXT)
        self.screen.blit(caption, caption.get_rect(center=(WINDOW_WIDTH // 2, game_rect.top // 2)))

    def _render_view(self):
        surface = self.screen
        surface.set_clip(pygame.Rect(0, 0, VIEW_WIDTH, VIEW_HEIGHT))
        self.sky.render(surface)  # Himmel wie im Spiel (Lichtstrahlen, Vignette, Wolken ...)

        layout = self.layout
        scroll = int(self.scroll_x)
        first_col = scroll // CELL
        last_col = min(layout.width - 1, (scroll + VIEW_WIDTH) // CELL)

        # Blöcke: erst der Hintergrund, dann die Blöcke davor
        # (mit dem Hintergrund-Werkzeug halb durchsichtig, damit man den Hintergrund sieht)
        blocks = self.faded if TOOLS[self.tool][0] in LAYER_TOOLS else self.img
        for col in range(first_col, last_col + 1):
            x = col * CELL - scroll
            for row in range(layout.height):
                if layout.back[row][col] == BACK_ROCK:
                    surface.blit(self.img["background"], (x, row * CELL))
        # (Schatten wie im Spiel - nicht, wenn die Blöcke gerade durchsichtig sind)
        shadows = self.shadows if config.EFFECTS and blocks is self.img else None
        for col in range(first_col, last_col + 1):
            x = col * CELL - scroll
            for row in range(layout.height):
                char = layout.cells[row][col]
                if char not in SOLID_CHARS:
                    continue
                surface.blit(blocks[SOLID_CHARS[char]], (x, row * CELL))
                if shadows is not None:
                    free = shadow_sides(self._is_solid, col, row)
                    if free:
                        shadows.render(surface, x, row * CELL, *free)

        surface.blit(self.grid_overlay, (-(scroll % CELL), 0))

        # Ziel (oder Boss statt Ziel), Schleime, Start
        if layout.boss is None:
            goal_col, goal_row = layout.goal
            if layout.escape_pod:  # Rettungskapsel statt des Portals
                surface.blit(self.img["pod"], self._pod_screen_pos(goal_col, goal_row, scroll))
            else:
                goal_image = portal_frame(self.img["goal"].get_size()) or self.img["goal"]  # Portal dreht sich
                pos = self._goal_screen_pos(goal_col, goal_row, scroll)
                if config.EFFECTS:  # grünes Leuchten ums Portal (wie im Spiel)
                    if self.portal_glow is None:
                        self.portal_glow = PortalGlow(goal_image.get_size())
                    self.portal_glow.render(surface, pygame.Rect(pos, goal_image.get_size()))
                surface.blit(goal_image, pos)
        for col, row in layout.enemies:
            if first_col - 1 <= col <= last_col:
                image = self.img["desert" if layout.is_desert_slime((col, row)) else "enemy"]
                surface.blit(image, self._enemy_screen_pos(col, row, scroll))
        player_col, player_row = layout.player
        surface.blit(self.img["player"], (player_col * CELL - scroll, player_row * CELL))
        guard = self.guard_frames[pygame.time.get_ticks() // int(config.GUARD_FRAME_TIME * 1000)
                                  % len(self.guard_frames)]
        crystal = self.img["killer"]
        minion = self.minion_frames[pygame.time.get_ticks() // int(config.MINION_FRAME_TIME * 1000)
                                    % len(self.minion_frames)]
        for col, row in layout.guards:
            if first_col - 1 <= col <= last_col + 1:
                if layout.is_crystal((col, row)):  # Killer Crystal: Mitte in der Mitte des Felds
                    surface.blit(crystal, crystal.get_rect(center=((col + 0.5) * CELL - scroll, (row + 0.5) * CELL)))
                elif layout.is_minion((col, row)):  # SLIMERS MINION: sein Körper in der Mitte des Felds
                    surface.blit(minion, self._minion_screen_pos(col, row, scroll))
                else:
                    surface.blit(guard, self._guard_screen_pos(col, row, scroll))
        for (col, row), kind in layout.powerups.items():  # Power-ups: leuchten wie im Spiel
            if first_col - 1 <= col <= last_col + 1:
                x, y = self._power_up_screen_pos(col, row, scroll)
                glow = power_up.glow_image(0.7, kind)
                center = (x + power_up.SIZE // 2, y + power_up.SIZE // 2)
                surface.blit(glow, glow.get_rect(center=center), special_flags=pygame.BLEND_RGB_ADD)
                image = self.img[kind if kind in self.img else "invincible"]
                surface.blit(image, image.get_rect(midbottom=(center[0], y + power_up.SIZE)))
        for (col, row), direction in layout.sliders.items():  # erst die Wege, dann die Gleitsteine
            self._render_slider_path(surface, col, row, direction, scroll)
        for (col, row), direction in layout.sliders.items():
            if first_col - 1 <= col <= last_col + 1:
                surface.blit(self.slider_imgs[self._slider_tool((col, row))][direction], (col * CELL - scroll, row * CELL))
        if layout.boss is not None:
            boss = self._placed_boss()
            frames = self.boss_art[boss][0]
            frame_time = BOSS_TYPES[boss]._cfg("FRAME_TIME")
            frame = frames[pygame.time.get_ticks() // int(frame_time * 1000) % len(frames)]
            surface.blit(frame, self._boss_image_rect(*layout.boss, boss).move(-scroll, 0))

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

    def _is_solid(self, col, row):
        """Ist dort ein fester Block? (für die Schatten)"""
        layout = self.layout
        return 0 <= col < layout.width and 0 <= row < layout.height and layout.cells[row][col] in SOLID_CHARS

    def _goal_screen_pos(self, col, row, scroll):
        return col * CELL - scroll, (row + 1) * CELL - self.img["goal"].get_height()

    def _pod_screen_pos(self, col, row, scroll):
        """Die Kapsel steht unten mittig auf dem Ziel-Feld (sie ist etwas breiter als das Portal)"""
        x, y = self._goal_screen_pos(col, row, scroll)
        width = level_file.GOAL_WIDTH_CELLS * CELL
        return x + (width - self.img["pod"].get_width()) // 2, (row + 1) * CELL - self.img["pod"].get_height()

    def _guard_screen_pos(self, col, row, scroll):
        """Wie im Spiel: die Mitte seines Körpers liegt in der Mitte des Felds (der Flügel steht über)"""
        body_x, body_y = self.guard_body
        return int((col + 0.5) * CELL - body_x) - scroll, int((row + 0.5) * CELL - body_y)

    def _minion_screen_pos(self, col, row, scroll):
        """Wie im Spiel: die Mitte seines Körpers (Schleim und Untertasse) liegt in der Mitte des Felds"""
        body_x, body_y = self.minion_body
        return int((col + 0.5) * CELL - body_x) - scroll, int((row + 0.5) * CELL - body_y)

    def _power_up_screen_pos(self, col, row, scroll):
        """Wie im Spiel: unten mittig im Feld"""
        return col * CELL - scroll + (CELL - power_up.SIZE) // 2, (row + 1) * CELL - power_up.SIZE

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
        if tool in ("goal", "pod"):
            goal_col, goal_row = self.layout.clamp_goal(col, row)
            pos = (self._goal_screen_pos if tool == "goal" else self._pod_screen_pos)(goal_col, goal_row, scroll)
            surface.blit(self.ghost[tool], pos)
            pygame.draw.rect(surface, config.COLOR_WHITE, pygame.Rect(pos, self.img[tool].get_size()), 2)
            return
        if tool in BOSS_TOOLS:
            cell = self.layout.clamp_boss(col, row)
            boss = BOSS_TOOLS[tool]
            surface.blit(self.ghost[tool], self._boss_image_rect(*cell, boss).move(-scroll, 0))
            pygame.draw.rect(surface, config.COLOR_WHITE, self._boss_rect(*cell, boss).move(-scroll, 0), 2)
            return
        if tool in SLIME_TOOLS:
            surface.blit(self.ghost[tool], self._enemy_screen_pos(col, row, scroll))
        elif tool == "guard":
            surface.blit(self.ghost["guard"], self._guard_screen_pos(col, row, scroll))
        elif tool == "killer":
            ghost = self.ghost["killer"]
            surface.blit(ghost, ghost.get_rect(center=((col + 0.5) * CELL - scroll, (row + 0.5) * CELL)))
        elif tool == "minion":
            surface.blit(self.ghost["minion"], self._minion_screen_pos(col, row, scroll))
        elif tool in power_up.KINDS:
            x, y = self._power_up_screen_pos(col, row, scroll)
            ghost = self.ghost[tool]
            surface.blit(ghost, ghost.get_rect(midbottom=(x + power_up.SIZE // 2,
                                                          y + power_up.SIZE)))
        elif tool in SLIDER_TOOLS:
            # Vorschau: so gleitet er (auf einem Gleitstein derselben Art: so gleitet er nach dem Drehen)
            existing = self.layout.sliders.get((col, row))
            if existing and self._slider_tool((col, row)) == tool:
                direction = next_direction(existing)
            else:
                direction = existing or self.slider_direction
            self._render_slider_path(surface, col, row, direction, scroll, alpha=170)
            surface.blit(self.slider_ghosts[tool][direction], (col * CELL - scroll, row * CELL))
        else:
            surface.blit(self.ghost[tool], (col * CELL - scroll, row * CELL))
        pygame.draw.rect(surface, config.COLOR_WHITE, (col * CELL - scroll, row * CELL, CELL, CELL), 2)

    def _render_toolbar(self):
        surface = self.screen
        pygame.draw.rect(surface, COLOR_TOOLBAR, (0, VIEW_HEIGHT, WINDOW_WIDTH, TOOLBAR_HEIGHT))
        pygame.draw.line(surface, config.COLOR_BLACK, (0, VIEW_HEIGHT), (WINDOW_WIDTH, VIEW_HEIGHT), 2)
        self._render_palette(surface)
        self._render_biome_choice(surface)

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
        title_rect = self._level_title_rect()
        if self.level_input is not None:
            # Eingabe: Kasten mit der getippten Nummer und blinkendem Strich
            pygame.draw.rect(surface, (40, 40, 40), title_rect)
            pygame.draw.rect(surface, COLOR_FOCUS, title_rect, 2)
            cursor = "_" if pygame.time.get_ticks() // 400 % 2 == 0 else " "
            title = self.big_font.render(f"LEVEL {self.level_input}{cursor}", True, COLOR_FOCUS)
        else:
            if title_rect.collidepoint(pygame.mouse.get_pos()) and self.confirm is None:
                pygame.draw.rect(surface, (90, 90, 90), title_rect, 1)  # zum Anklicken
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
            info = f"{self.layout.width} Blöcke lang"
        text = self.small_font.render(info, True, COLOR_DIM)
        surface.blit(text, text.get_rect(center=(center_x, VIEW_HEIGHT + 70)))

        self._render_minimap(surface)

        for rect, label in ((self._save_rect(), "Speichern"), (self._test_rect(), "Testen (T)")):
            pygame.draw.rect(surface, (153, 102, 51), rect)
            pygame.draw.rect(surface, config.COLOR_BLACK, rect, 2)
            text = self.font.render(label, True, config.COLOR_WHITE)
            surface.blit(text, text.get_rect(center=rect.center))

    def _render_biome_choice(self, surface):
        """Biom-Auswahl unten links: < Bild + Name >"""
        rect = self._biome_rect()
        default = biome_of(self.level_number)
        changed = self.biome != default
        label = "Biom (Taste B):  " + ("geändert" if changed else "Standard dieser Welt")
        text = self.small_font.render(label, True, COLOR_FOCUS if changed else COLOR_DIM)
        surface.blit(text, (rect.x + 2, VIEW_HEIGHT + 6))
        mouse = pygame.mouse.get_pos()
        hover = rect.collidepoint(mouse) and self.confirm is None
        pygame.draw.rect(surface, (90, 90, 90) if hover else COLOR_SLOT, rect)
        pygame.draw.rect(surface, COLOR_FOCUS if changed else config.COLOR_BLACK, rect, 2)
        for left in (True, False):  # Pfeile links und rechts
            x = rect.x + 14 if left else rect.right - 14
            d = -1 if left else 1
            color = COLOR_FOCUS if hover and (mouse[0] < rect.centerx) == left else COLOR_TEXT
            pygame.draw.polygon(surface, color, [(x + 6 * d, rect.centery), (x - 5 * d, rect.centery - 8),
                                                 (x - 5 * d, rect.centery + 8)])
        icon = self.biome_icon
        surface.blit(icon, icon.get_rect(midleft=(rect.x + 32, rect.centery)))
        name = self.font.render(BIOMES[self.biome]["editor_name"], True, COLOR_TEXT)
        surface.blit(name, name.get_rect(midleft=(rect.x + 72, rect.centery)))

    def _render_palette(self, surface):
        """Werkzeug-Liste rechts: Gruppen mit Überschrift, Mausrad scrollt, Schieber rechts"""
        panel = pygame.Rect(VIEW_WIDTH, 0, PANEL_WIDTH, VIEW_HEIGHT)
        pygame.draw.rect(surface, COLOR_TOOLBAR, panel)
        pygame.draw.line(surface, config.COLOR_BLACK, panel.topleft, panel.bottomleft, 2)
        title = self.font.render("WERKZEUGE", True, COLOR_TEXT)
        surface.blit(title, title.get_rect(midleft=(VIEW_WIDTH + 10, PALETTE_TOP // 2 + 1)))

        area = self._palette_rect()
        surface.set_clip(area)
        mouse = pygame.mouse.get_pos()
        for kind, value, y, height in PALETTE_ENTRIES:
            top = area.y + y - int(self.palette_scroll)
            if top + height < area.y or top > area.bottom:
                continue
            if kind == "heading":
                text = self.small_font.render(value.upper(), True, COLOR_DIM)
                surface.blit(text, (VIEW_WIDTH + 8, top + 10))
                pygame.draw.line(surface, (70, 70, 70), (VIEW_WIDTH + 8, top + 23),
                                 (area.right - 4, top + 23))
                continue
            i = value
            tool, label, _ = TOOLS[i]
            rect = self._tool_rect(i)
            selected = (i == self.tool)
            hover = rect.collidepoint(mouse) and area.collidepoint(mouse) and self.confirm is None
            pygame.draw.rect(surface, (96, 80, 60) if selected else (84, 84, 84) if hover else COLOR_SLOT, rect)
            pygame.draw.rect(surface, COLOR_FOCUS if selected else config.COLOR_BLACK, rect, 3 if selected else 1)
            slot = pygame.Rect(rect.x + 4, rect.y + 3, 46, rect.height - 6)
            pygame.draw.rect(surface, (52, 52, 52), slot)
            icon = self.icons[tool]
            surface.blit(icon, icon.get_rect(center=slot.center))
            # Name (lange Namen in zwei Zeilen, sehr lange Wörter kleiner) und Taste
            space = rect.width - 62
            if self.font.size(label)[0] > space:
                label = WORD_BREAKS.get(label, label)
            lines = label.split(" ") if self.font.size(label)[0] > space else [label]
            lines = [part for line in lines  # zu lange Wörter nach dem Bindestrich umbrechen
                     for part in (line.replace("-", "-\n").split("\n") if self.font.size(line)[0] > space else [line])]
            font = self.font if all(self.font.size(line)[0] <= space for line in lines) else self.small_font
            step = 17 if len(lines) == 1 else 15  # zwei Zeilen enger, damit die Taste noch hineinpasst
            text_y = rect.centery - 10 if len(lines) == 1 else rect.centery - (len(lines) * step + 11) // 2
            for n, line in enumerate(lines):
                text = font.render(line, True, COLOR_FOCUS if selected else COLOR_TEXT)
                surface.blit(text, (slot.right + 7, text_y + n * step))
            key = self.label_font.render(f"Taste {KEY_LABELS[i]}", True, COLOR_DIM)
            surface.blit(key, (slot.right + 7, text_y + len(lines) * step + 1))
        surface.set_clip(None)

        # Bildlaufleiste (nur, wenn die Liste nicht ganz hineinpasst)
        if self._max_palette_scroll() > 0:
            pygame.draw.rect(surface, (28, 28, 28), self._scrollbar_rect())
            thumb = self._thumb_rect()
            dragging = self.palette_drag is not None
            pygame.draw.rect(surface, COLOR_FOCUS if dragging else (130, 130, 130), thumb)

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
                    elif char == SHOOTER:
                        image.fill((255, 0, 13), cell(col, row))  # Shooter: rot
            if layout.boss is not None:
                top, bottom = BOSS_TYPES[self._placed_boss()].MAP_COLORS  # Lord Slimer pink/grau, Empress grün
                image.fill(top, cell(layout.boss[0] - 1, layout.boss[1] - 2, 3, 4))
                image.fill(bottom, cell(layout.boss[0] - 1, layout.boss[1] - 1, 3, 1))
            else:
                goal_col, goal_row = layout.goal
                image.fill(config.COLOR_GOAL, cell(goal_col, goal_row - 2, 2, 3))
            for col, row in layout.enemies:  # Schleime pink, Wüstenschleime gelb
                image.fill(DESERT_SLIME_COLOR if layout.is_desert_slime((col, row)) else (255, 0, 85), cell(col, row))
            for col, row in layout.guards:  # Waldwächter: orange, Killer Crystals: rosa, Minions: hellgrau
                kind = layout.guard_kind((col, row))
                image.fill(CRYSTAL_COLOR if kind == "crystal" else MINION_COLOR if kind == "minion" else (255, 170, 60),
                           cell(col, row))
            for (col, row), kind in layout.powerups.items():  # Power-ups: rosa, das Herz rot
                image.fill((255, 0, 85) if kind == "heart" else (255, 150, 255), cell(col, row))
            for col, row in layout.sliders:
                # Gleitsteine: blaugrau, Alpha-Gleitsteine: lila
                image.fill(ALPHA_SLIDER_COLOR if layout.is_alpha_slider((col, row)) else SLIDER_COLOR, cell(col, row))
            image.fill(config.COLOR_WHITE, cell(layout.player[0], layout.player[1]))
            self._minimap_cache = (self.version, image)
        surface.blit(image, rect)
        scale = self._minimap_scale()
        view = pygame.Rect(rect.x + int(self.scroll_x / CELL * scale), rect.y,
                           max(2, int(VIEW_WIDTH / CELL * scale)), rect.height)
        pygame.draw.rect(surface, (255, 230, 0), view, 1)
        pygame.draw.rect(surface, config.COLOR_BLACK, rect, 1)

    def _render_box(self, lines, font, width, spacing=2):
        widest = max(font.size(line)[0] for line in lines) + 40  # breit genug für die längste Zeile
        width = min(max(width, widest), VIEW_WIDTH - 16)
        line_height = font.get_linesize() + spacing
        height = len(lines) * line_height + 30
        box = pygame.Rect(0, 0, width, height)
        box.center = (VIEW_WIDTH // 2, VIEW_HEIGHT // 2)
        shade = pygame.Surface(box.size, pygame.SRCALPHA)
        shade.fill((0, 0, 0, 210))
        self.screen.blit(shade, box)
        pygame.draw.rect(self.screen, COLOR_FOCUS, box, 2)
        for i, line in enumerate(lines):
            color = COLOR_FOCUS if i == 0 else COLOR_TEXT
            text = font.render(line, True, color)
            self.screen.blit(text, (box.x + 20, box.y + 15 + i * line_height))

    def _render_help(self):
        self._render_box(HELP_LINES, self.help_font, 760, spacing=1)  # (enger: die Hilfe ist lang)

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
        box = text.get_rect(center=(VIEW_WIDTH // 2, VIEW_HEIGHT - 24)).inflate(20, 10)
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
