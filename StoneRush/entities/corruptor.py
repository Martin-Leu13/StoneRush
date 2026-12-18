"""
THE CORRUPTOR - der Endboss in Welt 7 (Level 61 "FINAL", world/final_level.py).
Martins Bilder: cube.png (THE CUBE) und corruptor.png (Lord Slimer in seiner neuen Maschine,
der hellgrüne Hintergrund wird durchsichtig).

So läuft das Level:
1. Es ist still (keine Musik). Weiter vorne schwebt THE CUBE in der Luft und dreht sich.
2. Kommt der Stein ihm zu nahe (config.CORRUPTOR_CUBE_RANGE), kommt auf einmal Lord Slimer
   angeflogen und sammelt THE CUBE auf.
3. Die Verwandlung: Lord Slimer zittert, lila Blitze zucken, Energie strömt in ihn hinein, er
   flackert zwischen Lord Slimer und THE CORRUPTOR hin und her, und die ganze Welt wird schwarz-lila,
   als hätte er alles infiziert (world/corruption.py) - dann ein lila Knall: THE CORRUPTOR ist da.
   Jetzt läuft final.wav (der GameScreen schaut auf "music").
4. Der Kampf ist anders als bei den anderen Bossen (keine Schutzblase, die er ablegt) - und schwer:
   - Er ist gepanzert: Rammen prallt ab, Berühren kostet ein Leben.
   - Er greift in Runden an: erst config.CORRUPTOR_MOVES_PER_ROUND zufällige Angriffe (in der letzten
     Stufe einer mehr), dann die ÜBERLADUNG: Er lädt sich auf und schießt Ringe lila Kugeln in alle
     Richtungen - dabei überhitzt er, die Düsen stottern, er stürzt ab und liegt qualmend am Boden.
     JETZT rammen (höchstens config.CORRUPTOR_COMBO Treffer pro Mal).
     Dann zittert er, steht auf und schickt Schockwellen über den Boden: drüberspringen! (ab Stufe 2
     kommt gleich noch eine). Beim Aufstehen reißt er die Welt in ein anderes BIOM (Wald, Ruinen,
     Wüste, Zauberberge, Weltraum - dort gilt die Weltraum-Physik, Level.set_biome).
   - Seine Angriffe: lila Kugeln, Laser aus dem Auge (er zielt - blinkt die Linie weiß, schießt er),
     Schleime beschwören (normale und Wüstenschleime), Alpha-Gleitstein-Regen und der SLAM (er
     steigt hoch, ein Ziel am Boden folgt dem Stein, dann stürzt er herab: wegrennen, dann über die
     Schockwellen springen).
     Ab Stufe 2 auch: Killer Crystals, die Schwerkraft (der Stein fällt nach oben - oder wird ganz
     schwer), den Bildschirm verdrehen und Laser-Regen (lila Laser von oben - zwischen den Linien
     stehen!). In Stufe 3: der VORTEX (der ganze Bildschirm dreht sich einmal herum, dabei schießt er
     Kugeln in einer Spirale), und beim Laser-Regen kommt eine zweite Reihe genau dazwischen.
   - Stufen: Stufe 2 ab zwei Dritteln seiner Leben, Stufe 3 ab einem Drittel - dann brüllt er
     (PHASE 2 / FINAL PHASE), reißt die Welt in ein anderes Biom und wird schneller und gemeiner.
   - Ab und zu (wenn dem Stein ein Herz fehlt) kommt ein lila Herz geflogen: Rammt der Stein es,
     bekommt er ein Herz zurück (nur Berühren reicht nicht).
5. Besiegt: Der letzte Treffer in Zeitlupe. Er zittert, Blitze zucken, lauter Explosionen - dann eine
   gewaltige Explosion, die Maschine fliegt in Stücken davon. THE CUBE fällt heraus: Der Stein muss
   ihn aufsammeln. Dann wird die Welt wieder normal (wieder ROCK HILLS) - und das Level ist geschafft
   (der GameScreen macht den Bildschirm dunkler und zeigt VICTORY!).

Wie im Kino: Der GameScreen fragt ihn nach camera_roll (Kamera kippt und dreht sich), camera_zoom und
camera_focus (näher ran), letterbox (Kinobalken), time_scale (Zeitlupe), caption (großer Titel),
corruption (die Welt wird schwarz-lila) und fire (lila Feuer im Hintergrund, world/corruption.py).

Alles außer Martins zwei Bildern (Kugeln, Laser, Düsenfeuer, Herzen, Blitze, Tore) ist Pixel-Art,
die hier im Programm gezeichnet wird.

Töne (sound_effects.py, gemacht von make_sounds.py - die Längen passen zu den Zeiten hier): Anflug,
Aufsaugen + Lachen, Verwandlung mit Blitzen, der lila Knall, Brüllen, Biom-Wechsel, der letzte
Treffer, Aufheulen und Explosionen, die gewaltige Explosion, Nachbeben, THE CUBE springt und wird
aufgesammelt.
"""
import math
import random
import pygame
from entities.boss import Boss, BossShot, make_ball_frames, make_glow
from entities.enemy import Enemy, DesertSlime
from entities.killer_crystal import KillerCrystal
from entities.mummified_sphere import AlphaRainBlock
from sprite_manager import SpriteManager
from systems import enemy_bodies
from systems.physics_system import hop
from world.biome import BIOMES
import config
import sound_effects

# Farben: Lila in allen Helligkeiten (wie das Auge und der Kern in corruptor.png)
PALE = (246, 230, 255)  # fast weiß
LIGHT_PURPLE = (215, 170, 255)
PURPLE = (168, 92, 255)  # der Kern in Martins Bild
MAGENTA = (222, 70, 255)
DEEP_PURPLE = (110, 40, 200)
DARK_PURPLE = (58, 12, 98)
BLACK_PURPLE = (22, 6, 36)
SPARKS = [PALE, LIGHT_PURPLE, PURPLE, MAGENTA]
CORRUPT_COLORS = [BLACK_PURPLE, DARK_PURPLE, DEEP_PURPLE, PURPLE, MAGENTA]  # Energie, die in ihn strömt
EXPLOSION = [PALE, LIGHT_PURPLE, PURPLE, MAGENTA, (255, 226, 130), (255, 150, 50), DEEP_PURPLE]
CUBE_COLORS = [(247, 237, 244), (233, 216, 229), (226, 174, 215), (214, 148, 201), (179, 94, 165)]
HEAL_COLORS = [(255, 255, 255), (255, 236, 160), (255, 210, 90), PALE]  # die Welt wird wieder gesund
SLIMER_SPARKS = [(255, 238, 228), (255, 150, 140), (255, 32, 32)]  # Lord Slimers Düsen beim Anflug
FIRE = [PALE, LIGHT_PURPLE, MAGENTA, PURPLE]  # Düsenfeuer (hell)
EMBERS = [LIGHT_PURPLE, PURPLE, MAGENTA, (190, 120, 255)]  # Glut, die aus dem Feuer im Hintergrund steigt
PURPLE_BALL = {"rim": (44, 0, 74), "core": PALE, "light": LIGHT_PURPLE, "mid": PURPLE, "dark": DEEP_PURPLE}

# Stellen in corruptor.png (64 x 64 Pixel, Martins Bild schaut nach LINKS)
EYE = (28.0, 12.0)  # Mitte des lila Auges (Pixel 27-28, Zeile 11-12) - hier kommen die Laser raus
EYE_PIXELS = [(27, 11), (28, 11), (27, 12), (28, 12)]
CORE = (31.0, 19.0)  # der lila Kern im Bauch - hier kommen die Kugeln raus
NOZZLES = [31.0]  # die Düse: der breite Fuß unten in der Mitte (x) - wie bei Lord Slimer
NOZZLE_BOTTOM = 39  # erste Zeile unter dem Fuß: hier kommt das Feuer heraus (wie in boss_fire1.png)
# (die Ringe an den Armen sind GREIFER mit Fingern - da kommt kein Feuer heraus, sie bleiben offen)
PILOT = (24, 8, 14, 8)  # Lord Slimers roter Kopf oben (fliegt bei der Explosion ganz hoch)
HITBOX = (18, 9, 26, 30)  # Körper mit den Armen (x, y, Breite, Höhe)

# Lila Herz (zum Heilen): # Umriss, l hell, m lila, d dunkel
HEART = [
    ".##.##.",
    "#ll#lm#",
    "#lmmmm#",
    "#mmmmd#",
    ".#mmd#.",
    "..#d#..",
    "...#...",
]
HEART_COLORS = {"#": DARK_PURPLE, "l": (250, 215, 255), "m": (205, 100, 255), "d": (140, 45, 215)}

# Schockwelle (läuft nach rechts; nach links gespiegelt): ein Wellenkamm, vorne steil, hinten flach.
# k Umriss, w weiß glühend, l hell, m magenta, p lila, d dunkel - drei Bilder, der Kamm flackert
WAVE_FRAMES = [
    [".......kk..",
     "......kwwk.",
     ".....kwllmk",
     "....kwlmmpk",
     "..kklmmppdk",
     ".kllmmppddk",
     "kmmppdddddk"],
    ["......kkk..",
     ".....kwwlk.",
     "....kwllmmk",
     "....klmmppk",
     "..kkmmmppdk",
     ".kllmppdddk",
     "kmmpppddddk"],
    ["........k..",
     ".......kwk.",
     ".....kkwlmk",
     "....kwllmpk",
     "..kklmmppdk",
     ".klmmmppddk",
     "kmppppdddkk"],
]
WAVE_COLORS = {"k": BLACK_PURPLE, "w": (255, 255, 255), "l": PALE, "m": LIGHT_PURPLE, "p": MAGENTA,
               "d": PURPLE}  # heller als das lila Feuer dahinter: die Welle sieht man immer
WAVE_PIXEL = 4  # so groß ist ein Pixel der Welle (wie die Pixel von THE CORRUPTOR)
WAVE_BODY = 4  # die ersten 4 Spalten sind der flache Schweif hinten (nur zum Anschauen)

CUBE_SCALE = 3  # THE CUBE: 14 x 14 Pixel, dreimal so groß
CUBE_FRAMES = 36  # Bilder für eine ganze Drehung

# Abläufe
FIGHT_STATES = ("emerge", "fight", "overload", "crash", "down", "wake", "roar")
HEART_STATES = ("fight", "overload", "crash", "down", "wake", "roar")
CINEMA_STATES = ("arrive", "grab", "transform", "emerge", "roar", "defeated")  # Kinobalken
CUTSCENE_SOUNDS = ["slimer_arrive", "cube_grab", "slimer_laugh", "transform", "zap", "emerge_boom", "roar",
                   "biome_shift", "final_hit", "death_rumble", "blast", "aftershock", "cube_bounce", "cube_collect"]
MOVES = {1: ["orbs", "laser", "slimes", "rain", "slam"],
         2: ["orbs", "laser", "slimes", "rain", "slam", "crystals", "gravity", "twist", "laser_rain"],
         3: ["orbs", "laser", "slimes", "rain", "slam", "crystals", "gravity", "twist", "laser_rain", "vortex"]}


class CorruptOrb(BossShot):
    """Sich drehende lila Kugel (in seiner Farbe)"""
    LIFETIME = 8.0
    _frames = None
    _glow = None

    @classmethod
    def frames(cls):
        if cls._frames is None:
            cls._frames = make_ball_frames(colors=PURPLE_BALL)
            cls._glow = make_glow(9, 2, PURPLE, 140)
        return cls._frames


def _whiteout(image, color=(255, 255, 255)):
    """Gleiche Form, eine Farbe"""
    image = image.copy()
    image.fill((0, 0, 0, 255), special_flags=pygame.BLEND_RGBA_MIN)
    image.fill((*color, 0), special_flags=pygame.BLEND_RGBA_MAX)
    return image


def _fallback_corruptor():
    """Ohne corruptor.png: ein lila Klotz mit Auge (damit das Spiel trotzdem läuft)"""
    image = pygame.Surface((64, 64), pygame.SRCALPHA)
    image.fill((70, 70, 70), (18, 9, 26, 30))
    image.fill((255, 0, 85), (24, 8, 14, 7))
    image.fill(PURPLE, (27, 11, 2, 2))
    return image


def _slimer_fire():
    """Lord Slimers Düsenfeuer (unter dem Fuß seiner Maschine in boss_fire1.png / boss_fire2.png):
    für jedes Bild die Pixel [(x, y, Art)] - Art 0 = Rand (rot), 1 = Mitte (orange), 2 = Kern (gelb).
    Seine Maschine ist dieselbe wie in corruptor.png - also passt das Feuer genau unter den Fuß."""
    frames = []
    for frame in SpriteManager().get_sprite("boss_frames") or []:
        pixels = []
        for y in range(NOZZLE_BOTTOM, frame.get_height()):
            for x in range(frame.get_width()):
                c = frame.get_at((x, y))
                if c.a >= 128 and c.r > 180 and c.b < 90:  # rot, orange, gelb
                    pixels.append((x, y, 0 if c.g < 70 else 1 if c.g < 170 else 2))
        if pixels:
            frames.append(pixels)
    if not frames:  # ohne Lord Slimers Bilder: eine einfache Flamme
        rows = ["011110", "012210", "011110", ".0110.", ".0110.", "..00..", "..0...", "..0..."]
        frames.append([(28 + x, NOZZLE_BOTTOM + y, int(ch)) for y, row in enumerate(rows)
                       for x, ch in enumerate(row) if ch != "."])
    return frames


class Corruptor(Boss):
    """Der Endboss (siehe oben). position = linke obere Ecke seines Bilds"""

    CONFIG = "CORRUPTOR_"
    ID = "corruptor"
    NAME = "THE CORRUPTOR"
    BAR_COLORS = (PURPLE, LIGHT_PURPLE)
    MAP_COLORS = (PURPLE, (70, 70, 70))
    DROPS_SLIMES = True  # beschwört Schleime (das Level bereitet dafür das Schleim-Gehirn vor)
    FINALE = True  # das Ende des Spiels: der GameScreen macht danach den Bildschirm dunkler (VICTORY!)
    SPARK_COLORS = SPARKS
    STEER = 3.2

    ARRIVE_TIME = 1.5  # s: so lange fliegt Lord Slimer heran ...
    GRAB_TIME = 0.9  # ... sammelt THE CUBE auf ...
    TRANSFORM_TIME = 3.4  # ... und verwandelt sich
    EMERGE_TIME = 1.3  # s: THE CORRUPTOR ist da - die Leiste füllt sich, dann geht es los
    MOVE_PAUSES = {1: 0.55, 2: 0.4, 3: 0.28}  # s Pause zwischen zwei Angriffen (je Stufe)
    OVERLOAD_CHARGE = 1.0  # s lädt er sich vor der Überladung auf
    WAKE_TIME = 0.8  # s zittert er, bevor er wieder aufsteht (dann die Schockwelle)
    WAVE_ECHO = 0.55  # s: ab Stufe 2 kommt danach gleich noch eine Schockwelle
    ROAR_TIME = 2.2  # s brüllt er bei einer neuen Stufe
    HIT_GRACE = 0.3  # s nach einem Treffer: so schnell kann der nächste kommen
    HIT_FLASH = 0.12
    DEATH_BREAK = 2.8  # s: besiegt - zittern, Blitze, Explosionen, dann die gewaltige Explosion
    BLAST_FLASH = 0.8  # s: Lichtblitz der gewaltigen Explosion
    RESTORE_TIME = 2.2  # s: so lange wird die Welt wieder normal
    DEBRIS_GRAVITY = 900.0
    LASER_AIM = {1: 0.85, 2: 0.75, 3: 0.6}  # s zielt der Laser (die Linie folgt dem Stein etwas langsamer) ...
    LASER_LOCK = 0.3  # ... dann blinkt sie weiß und bleibt stehen ...
    LASER_FIRE = 0.45  # ... dann schießt er
    LASER_TURN = 2.6  # rad/s: so schnell dreht sich die Linie beim Zielen
    LASER_WIDTH = 9  # px: halbe Breite des Strahls (Treffer)
    COLUMN_WARN = 0.8  # Laser-Regen: so lange blinkt die Linie ...
    COLUMN_FIRE = 0.35  # ... so lange brennt der Strahl
    COLUMN_GAP = 112  # px zwischen zwei Strahlen (dazwischen ist Platz für den Stein)
    COLUMN_SECOND = 1.45  # s: in Stufe 3 kommt dann die zweite Reihe - genau zwischen die erste
    SUMMON_WARN = 0.8  # s leuchtet ein Tor, dann kommt der Schleim / Killer Crystal heraus
    WAVE_HEIGHT = 26  # px: so hoch ist die Schockwelle (man springt locker drüber)
    SLAM_HEIGHT = 330  # px über dem Boden: von hier stürzt er herab ...
    SLAM_AIM = {1: 1.0, 2: 0.85, 3: 0.7}  # ... so lange folgt das Ziel am Boden dem Stein ...
    SLAM_LOCK = 0.35  # ... dann bleibt es stehen und blinkt ...
    SLAM_SPEED = 1500.0  # ... und er stürzt so schnell herab (px/s)
    SLAM_REST = 0.45  # s bleibt er nach dem Aufprall unten
    VORTEX_TIME = 3.4  # s: so lange dreht sich der Bildschirm einmal herum
    FIGHT_CORRUPTION = 0.8  # im Kampf: so infiziert ist die Welt (man soll die Biome noch erkennen)
    SLOWMO = 0.3  # Zeitlupe beim letzten Treffer: so schnell läuft die Zeit ...
    SLOWMO_TIME = 0.38  # ... so lange (Spielzeit - in echt dreimal so lange)
    BIOME_FLASH = 0.45  # s: lila Blitz, wenn er die Welt in ein anderes Biom reißt

    _art = {}  # einmal gezeichnet, von allen geteilt

    def __init__(self, col, row, level):
        self.level = level
        art = self._load_art()
        self.width, self.height = art["body"][False].get_size()
        size = config.BLOCK_SIZE
        self.home = pygame.Vector2((col + 0.5) * size, (row + 0.5) * size)  # hier schwebt THE CUBE
        self.position = pygame.Vector2(self.home.x - self.width / 2, self.home.y - self.height / 2)
        self.velocity = pygame.Vector2(0, 0)
        self.ground_y = self._find_ground(col, row)

        self.health = self._cfg("HITS")
        self.max_health = self._cfg("HITS")
        self.state = "cube"
        self.state_time = 0.0
        self.active = False  # Kampf läuft (Boss-Leiste sichtbar)
        self.shielded = False  # gepanzert: Rammen prallt ab, Berühren tut weh
        self.shield_anim = None
        self.shots = []
        self.slimes = []  # beschworene Schleime
        self.crystals = []  # beschworene Killer Crystals
        self.rain = []  # Alpha-Gleitsteine aus seinem Regen
        self.portals = []  # Tore, aus denen gleich etwas kommt: {"x", "y", "time", "kind"}
        self.lasers = []  # Laser aus dem Auge: {"angle", "phase", "time"}
        self.columns = []  # Laser-Regen: {"x", "time"}
        self.waves = []  # Schockwellen am Boden: {"x", "dir", "age"}
        self.hearts = []  # lila Herzen: {"pos", "vx", "age"}
        self.strikes = []  # Blitze in den Boden (Verwandlung): [x, y, Alter]
        self.rings = []  # Druckwellen nach außen: [x, y, Alter, Dauer, Radius, Farbe]
        self.implosions = []  # Ringe nach innen (Verwandlung, Aufladen)
        self.debris = []
        self.time = random.uniform(0, 10)
        self.facing_right = False
        self.flash = 0.0
        self.grace = 0.0
        self.shake = 0.0
        self.screen_flash = 0.0
        self.flash_time = self.BLAST_FLASH
        self.flash_color = (255, 255, 255)
        self._flash_surface = None
        self.blown_up = False
        self.explosion_timer = 0.0
        self.finished = False
        self.particle_system = None
        self.slime_particle_system = None

        # Für den GameScreen: wie infiziert die Welt ist (world/corruption.py) und welche Musik läuft
        self.corruption = 0.0  # 0 = normale Welt, 1 = alles schwarz-lila
        self.corruption_pulse = 0.0  # kurz noch dunkler/lilaner (Brüllen, Knall)
        self.music = "silent"  # "silent" (Stille) - sobald THE CORRUPTOR erscheint: "final" (final.wav)

        # THE CUBE
        self.cube = pygame.Vector2(self.home)
        self.cube_velocity = pygame.Vector2(0, 0)
        self.cube_angle = 0.0
        self.cube_scale = 1.0
        self.cube_visible = True
        self.cube_landed = False
        self.cube_float_y = None
        # Lord Slimer (Anflug, Aufsammeln, Verwandlung)
        self.slimer = None  # Mitte
        self.slimer_from = None
        self.slimer_to = None

        # Kampf
        self.stage = 1  # 1: über 20 Leben, 2: über 10, 3: darunter
        self.move = None
        self.move_time = 0.0
        self.move_data = {}
        self.moves_done = 0
        self.last_move = None
        self.pause = 0.0
        self.combo = 0
        self.down_time = 0.0
        self.eye_glow = 0.0  # 0..1 extra Leuchten (Laser laden)
        self.core_glow = 0.0  # 0..1 extra Leuchten des Kerns (Kugeln, Überladung)
        self.jets = 1.0  # Düsenfeuer: 1 = an, 0 = aus (überhitzt)
        self.pop = 0.0  # gerade erschienen: kurz größer
        self.heart_timer = self._cfg("HEART_INTERVAL") * 0.6
        self.gravity_mode = None  # "up" / "heavy" - die Schwerkraft gehört gerade ihm
        self.gravity_count = 0
        self.aftershocks = []  # s nach der gewaltigen Explosion: noch mehr Knalle
        self.wave_echo = None  # ab Stufe 2: [s bis zur zweiten Schockwelle, x links, x rechts]
        self.slam_mark = None  # SLAM: hier schlägt er gleich auf (x am Boden)

        # Kino (der GameScreen fragt danach)
        self.fire = 0.0  # lila Feuer im Hintergrund (world/corruption.py)
        self.roll = 0.0  # Grad: so weit dreht er die Kamera gerade (VORTEX)
        self.kick_amp = 0.0  # Grad: Ruck beim Aufprall (die Kamera kippt und schwingt aus) ...
        self.kick_age = 9.0  # ... vor so vielen Sekunden
        self.zoom = 1.0
        self.zoom_target = 1.0
        self.letterbox = 0.0  # Kinobalken: 0 = weg, 1 = ganz da
        self.slowmo = 0.0  # s Zeitlupe (der letzte Treffer)
        self.caption = None  # großer Titel: {"text", "sub", "time", "duration", "color", "glow"}
        self.rumbling = False  # besiegt: heult die Maschine schon auf (Ton)?
        sound_effects.preload(CUTSCENE_SOUNDS)  # sonst käme der erste Ton zu spät

    # ------------------------------------------------------------ Bilder

    @classmethod
    def _load_art(cls):
        if cls._art:
            return cls._art
        scale = cls._cfg("SPRITE_SCALE")
        source = SpriteManager().get_sprite("corruptor") or _fallback_corruptor()
        box = source.get_bounding_rect()
        small = source.subsurface(box).copy()
        left = pygame.transform.scale(small, (box.width * scale, box.height * scale))
        art = cls._art
        art["origin"] = (box.x, box.y)  # die Stellen oben (EYE, ...) sind im ganzen 64x64-Bild gezählt
        art["body"] = {False: left, True: pygame.transform.flip(left, True, False)}
        art["white"] = {side: _whiteout(image) for side, image in art["body"].items()}
        art["shadow"] = {side: _whiteout(image, DARK_PURPLE) for side, image in art["body"].items()}
        art["eye"] = [make_glow(r, scale, PURPLE, 230) for r in range(1, 8)]
        art["core"] = [make_glow(r, scale, MAGENTA, 210) for r in range(1, 7)]
        art["jet_glow"] = make_glow(5, scale, PURPLE, 170)
        art["jet_tail"] = make_glow(4, scale, MAGENTA, 90)
        art["fire"] = _slimer_fire()

        # Lord Slimer (aus entities/boss.py) - für den Anflug und die Verwandlung
        slimer = Boss._load_art()
        art["slimer"] = slimer["frames"]
        art["slimer_white"] = slimer["white"]
        art["slimer_shadow"] = {side: [_whiteout(f, DARK_PURPLE) for f in frames]
                                for side, frames in slimer["frames"].items()}

        # THE CUBE: Martins 14x14 Pixel (in cube.png achtmal so groß gemalt) - gedreht wird das
        # kleine Bild, dann vergrößert (so bleiben es scharfe Pixel)
        cube = SpriteManager().get_sprite("cube")
        if cube is not None:
            step = cube.get_width() // 14
            tiny = pygame.Surface((14, 14), pygame.SRCALPHA)
            for x in range(14):
                for y in range(14):
                    tiny.set_at((x, y), cube.get_at((x * step + step // 2, y * step + step // 2)))
        else:
            tiny = pygame.Surface((14, 14), pygame.SRCALPHA)
            tiny.fill(CUBE_COLORS[3])
            tiny.fill(CUBE_COLORS[0], (4, 4, 6, 6))
        frames = []
        for i in range(CUBE_FRAMES):
            turned = pygame.transform.rotate(tiny, i * 360 / CUBE_FRAMES)
            frames.append(pygame.transform.scale(turned, (turned.get_width() * CUBE_SCALE,
                                                          turned.get_height() * CUBE_SCALE)))
        art["cube"] = frames
        art["cube_glow"] = make_glow(9, CUBE_SCALE, (226, 174, 215), 150)

        heart = pygame.Surface((len(HEART[0]), len(HEART)), pygame.SRCALPHA)
        for y, row in enumerate(HEART):
            for x, char in enumerate(row):
                if char in HEART_COLORS:
                    heart.set_at((x, y), HEART_COLORS[char])
        art["heart"] = pygame.transform.scale(heart, (heart.get_width() * 3, heart.get_height() * 3))
        art["heart_white"] = _whiteout(art["heart"])
        art["heart_glow"] = make_glow(6, 3, MAGENTA, 150)

        waves = []
        for rows in WAVE_FRAMES:
            small = pygame.Surface((len(rows[0]), len(rows)), pygame.SRCALPHA)
            for y, row in enumerate(rows):
                for x, char in enumerate(row):
                    if char in WAVE_COLORS:
                        small.set_at((x, y), WAVE_COLORS[char])
            waves.append(pygame.transform.scale(small, (small.get_width() * WAVE_PIXEL, small.get_height() * WAVE_PIXEL)))
        art["wave"] = {True: waves, False: [pygame.transform.flip(w, True, False) for w in waves]}  # True = nach rechts
        art["wave_hot"] = {side: [_whiteout(w, (255, 255, 255)) for w in images] for side, images in art["wave"].items()}
        art["wave_glow"] = make_glow(9, 3, LIGHT_PURPLE, 150)
        return art

    # ------------------------------------------------------------ Abfragen

    def _find_ground(self, col, row):
        """Oberkante des Bodens unter THE CUBE (px)"""
        level = self.level
        size = config.BLOCK_SIZE
        for r in range(row, level.height_blocks):
            if level.is_solid_at(col, r):
                return r * size
        return level.pixel_height - 5 * size

    def _bob(self):
        if self.state in ("crash", "down", "wake", "defeated"):
            return 0.0
        return math.sin(self.time * 2.2) * 4

    def _art_point(self, x, y):
        """Stelle in corruptor.png (64x64, schaut nach links) -> Welt-Koordinaten"""
        scale = self._cfg("SPRITE_SCALE")
        ox, oy = self._art["origin"]
        px = (x - ox) * scale
        if self.facing_right:
            px = self.width - px
        return pygame.Vector2(self.position.x + px, self.position.y + (y - oy) * scale + self._bob())

    def _art_pixel(self, x, y, camera_offset=(0, 0)):
        """Ein Pixel von corruptor.png als Rechteck (Bildschirm)"""
        scale = self._cfg("SPRITE_SCALE")
        corner = self._art_point(x + 1 if self.facing_right else x, y)
        return pygame.Rect(int(corner.x - camera_offset[0]), int(corner.y - camera_offset[1]), scale, scale)

    def eye(self):
        return self._art_point(*EYE)

    def core(self):
        return self._art_point(*CORE)

    def chest(self):
        return self.core()

    def get_hitbox(self):
        if self.state in ("cube", "arrive", "grab"):
            half = 7 * CUBE_SCALE
            return pygame.Rect(self.cube.x - half, self.cube.y - half, 2 * half, 2 * half)
        x, y, w, h = HITBOX
        a = self._art_point(x, y)
        b = self._art_point(x + w, y + h)
        return pygame.Rect(min(a.x, b.x), a.y, abs(b.x - a.x), b.y - a.y)

    def bubble_touches(self, rect):
        """Gepanzert: Berührt der Stein seinen Körper?"""
        return self.shielded and rect.colliderect(self.get_hitbox().inflate(-14, -14))

    def is_defeated(self):
        return self.state in ("defeated", "loot", "restore")

    def has_body(self):
        return self.state in FIGHT_STATES

    def is_vulnerable(self):
        return self.state == "down" and self.grace <= 0 and self.combo < self._cfg("COMBO")

    def _player_center(self, player):
        return pygame.Vector2(player.position.x + player.width / 2, player.position.y + player.height / 2)

    # ------------------------------------------------------------ Kino (fragt der GameScreen)

    @property
    def camera_roll(self):
        """Grad: so weit kippt die Kamera - VORTEX, der Ruck beim Aufprall, und beim Wackeln ein bisschen"""
        kick = self.kick_amp * math.exp(-4.5 * self.kick_age) * math.cos(17.0 * self.kick_age)
        shake = min(self.shake, 24.0) / 24.0
        wobble = shake * 4.0 * math.sin(self.time * 29.0) if shake > 0.05 else 0.0
        return self.roll + kick + wobble

    @property
    def camera_zoom(self):
        return self.zoom

    @property
    def camera_focus(self):
        """Worauf die Kamera zoomt (Welt-px)"""
        if self.state in ("arrive", "grab") and self.slimer is not None:
            return (self.cube + self.slimer) / 2
        if self.state == "transform" and self.slimer is not None:
            return pygame.Vector2(self.slimer)
        if self.state in ("cube", "loot", "restore"):
            return pygame.Vector2(self.cube)
        return self.center()

    @property
    def time_scale(self):
        return self.SLOWMO if self.slowmo > 0 else 1.0

    def _kick(self, degrees):
        """Ruck: die Kamera kippt kurz und schwingt aus"""
        self.kick_amp = degrees * random.choice((-1, 1))
        self.kick_age = 0.0

    def _show_caption(self, text, sub=None, duration=2.4, scale=7, color=LIGHT_PURPLE, glow=MAGENTA):
        self.caption = {"text": text, "sub": sub, "time": 0.0, "duration": duration, "scale": scale,
                        "color": color, "glow": glow}

    def _update_cinema(self, delta):
        """Kinobalken, Zoom, Feuer im Hintergrund und wie infiziert die Welt ist - weich nachführen"""
        state, t = self.state, self.state_time
        self.slowmo = max(0.0, self.slowmo - delta)
        self.kick_age += delta
        if self.caption is not None:
            self.caption["time"] += delta
            if self.caption["time"] >= self.caption["duration"]:
                self.caption = None

        cinema = state in CINEMA_STATES or (state == "loot" and t < 1.6)
        self.letterbox += ((1.0 if cinema else 0.0) - self.letterbox) * min(1.0, 5.0 * delta)

        zoom = 1.0
        if state == "arrive":
            zoom = 1.08
        elif state == "grab":
            zoom = 1.15
        elif state == "transform":
            zoom = 1.15 + 0.22 * min(1.0, t / self.TRANSFORM_TIME)
        elif state == "roar":
            zoom = 1.18
        elif state == "defeated":
            zoom = 1.12 + 0.2 * min(1.0, t / self.DEATH_BREAK)
        self.zoom_target = zoom
        self.zoom += (zoom - self.zoom) * min(1.0, 3.0 * delta)

        if state in ("cube", "arrive", "grab"):
            fire = 0.0
        elif state == "transform":
            fire = self.corruption
        elif state == "restore":
            fire = self.corruption
        elif state in ("roar", "defeated"):
            fire = 1.3
        else:
            fire = 1.15 if self.stage == 3 else 1.0
        self.fire += (fire - self.fire) * min(1.0, 2.0 * delta)

        if state in FIGHT_STATES or state in ("defeated", "loot"):
            # im Kampf etwas weniger infiziert (man soll die Biome erkennen) - beim Brüllen ganz
            target = 1.0 if state in ("roar", "defeated", "loot") else self.FIGHT_CORRUPTION
            self.corruption += (target - self.corruption) * min(1.0, 1.5 * delta)

    # ------------------------------------------------------------ Ablauf

    def update(self, delta):
        self.time += delta
        self.state_time += delta
        self.flash = max(0.0, self.flash - delta)
        self.grace = max(0.0, self.grace - delta)
        self.shake = max(0.0, self.shake - 14 * delta)
        self.screen_flash = max(0.0, self.screen_flash - delta)
        self.pop = max(0.0, self.pop - delta / 0.35)
        self.corruption_pulse = max(0.0, self.corruption_pulse - delta * 1.4)
        self.core_glow = max(0.0, self.core_glow - delta * 2.5)

        player = self.level.get_player()
        target = self._player_center(player)
        if self.state in ("emerge", "fight", "overload", "roar", "wake"):
            self.facing_right = target.x > self.center().x

        getattr(self, "_update_" + self.state)(delta, player, target)
        self._update_cinema(delta)
        self._update_wave_echo(delta)

        self._update_shots(delta)
        self._update_lasers(delta, player)
        self._update_columns(delta, player)
        self._update_waves(delta, player)
        self._update_hearts(delta, player)
        self._update_portals(delta)
        self._forget_rain()
        self.slimes = [slime for slime in self.slimes if not slime.is_dead]
        self.crystals = [crystal for crystal in self.crystals if not crystal.is_dead]
        for ring in self.rings + self.implosions:
            ring[2] += delta
        self.rings = [ring for ring in self.rings if ring[2] < ring[3]]
        self.implosions = [ring for ring in self.implosions if ring[2] < ring[3]]
        for strike in self.strikes:
            strike[2] += delta
        self.strikes = [strike for strike in self.strikes if strike[2] < 0.18]
        self._emit_spores(delta, target)
        self._emit_jets(delta)

    def _set_state(self, state):
        self.state = state
        self.state_time = 0.0

    # --- 1. THE CUBE schwebt und dreht sich

    def _update_cube(self, delta, player, target):
        self._float_cube(delta, self.home.y)
        if random.random() < delta * 6:
            self._glitter(self.cube, 1, 50)
        reach = self._cfg("CUBE_RANGE")
        if abs(target.x - self.home.x) < reach and abs(target.y - self.home.y) < reach * 1.5:
            # Zu nah! Lord Slimer kommt von oben rechts angeflogen (von der Seite, wo der Stein nicht ist)
            side = 1 if target.x <= self.home.x else -1
            self.slimer_from = pygame.Vector2(self.home.x + side * 520, -90)
            self.slimer = pygame.Vector2(self.slimer_from)
            self.slimer_to = self._grab_spot(side)
            sound_effects.play("slimer_arrive")
            self._set_state("arrive")

    def _float_cube(self, delta, y, spin=70.0):
        self.cube_angle = (self.cube_angle + spin * delta) % 360
        self.cube.y = y + math.sin(self.time * 1.6) * 8

    def _grab_spot(self, side):
        """Wo Lord Slimers Mitte sein muss, damit THE CUBE genau vor seiner Brust ist"""
        frames = self._art["slimer"][side < 0]
        w, h = frames[0].get_size()
        scale = config.BOSS_SPRITE_SCALE
        chest_x = Boss.CHEST[0] * scale
        if side < 0:  # schaut nach rechts (gespiegelt)
            chest_x = w - chest_x
        return pygame.Vector2(self.home.x - chest_x + w / 2, self.home.y - Boss.CHEST[1] * scale + h / 2)

    def _slimer_facing_right(self):
        return self.slimer_to is not None and self.slimer_from.x < self.slimer_to.x

    # --- 2. Lord Slimer kommt und sammelt THE CUBE auf

    def _update_arrive(self, delta, player, target):
        t = min(1.0, self.state_time / self.ARRIVE_TIME)
        ease = 1 - (1 - t) ** 3
        self.slimer = self.slimer_from.lerp(self.slimer_to, ease)
        self.slimer.y -= math.sin(t * math.pi) * 60  # im Bogen
        self._float_cube(delta, self.home.y, spin=70 + 300 * t)
        self.cube.x = self.home.x + random.uniform(-1, 1) * 3 * t  # THE CUBE zittert
        if self.particle_system is not None and random.random() < 0.8:
            frames = self._art["slimer"][False]
            bottom = self.slimer.y + frames[0].get_height() / 2 - 8
            self.particle_system.spawn_particle(self.slimer.x + random.uniform(-14, 14), bottom,
                                                random.choice(SLIMER_SPARKS), vx=random.uniform(-30, 30),
                                                vy=random.uniform(60, 160), lifetime=random.uniform(0.15, 0.3),
                                                size=random.uniform(2, 3), gravity=0.0)
        if t >= 1.0:
            self.shake = max(self.shake, 4)
            sound_effects.play("cube_grab")
            sound_effects.play("slimer_laugh")
            self._set_state("grab")

    def _update_grab(self, delta, player, target):
        t = min(1.0, self.state_time / self.GRAB_TIME)
        self.slimer = self.slimer_to + pygame.Vector2(0, math.sin(self.state_time * 30) * 2)  # lacht
        chest = self._slimer_chest()
        self.cube = pygame.Vector2(self.home).lerp(chest, t * t)
        self.cube_scale = 1.0 - 0.75 * t
        self.cube_angle = (self.cube_angle + (300 + 700 * t) * delta) % 360
        if random.random() < 0.6:
            self._glitter(self.cube, 2, 90)
        if t >= 1.0:
            self.cube_visible = False
            self.shake = max(self.shake, 6)
            self._puff(chest, 24, CUBE_COLORS + [PURPLE], speed=200)
            self.rings.append([chest.x, chest.y, 0.0, 0.35, 70.0, MAGENTA])
            sound_effects.play("transform")
            self._set_state("transform")

    def _slimer_chest(self):
        frames = self._art["slimer"][self._slimer_facing_right()]
        w, h = frames[0].get_size()
        scale = config.BOSS_SPRITE_SCALE
        x = Boss.CHEST[0] * scale
        if self._slimer_facing_right():
            x = w - x
        return pygame.Vector2(self.slimer.x - w / 2 + x, self.slimer.y - h / 2 + Boss.CHEST[1] * scale)

    # --- 3. Die Verwandlung

    def _update_transform(self, delta, player, target):
        p = min(1.0, self.state_time / self.TRANSFORM_TIME)
        center = self.slimer_to - pygame.Vector2(0, 50 * (1 - (1 - p) ** 2))  # steigt langsam auf
        self.slimer = center + pygame.Vector2(random.uniform(-1, 1), random.uniform(-1, 1)) * (1 + 5 * p)
        self.shake = max(self.shake, 1 + 7 * p)
        k = min(1.0, max(0.0, (p - 0.1) / 0.85))
        self.corruption = k * k * (3 - 2 * k)  # die Welt wird schwarz-lila
        # Energie strömt von überall in ihn hinein
        if self.particle_system is not None:
            for _ in range(int(delta * 90 * (1 + 3 * p)) + (1 if random.random() < 0.5 else 0)):
                angle = random.uniform(0, 2 * math.pi)
                r = random.uniform(130, 240)
                travel = random.uniform(0.3, 0.45)
                self.particle_system.spawn_particle(center.x + math.cos(angle) * r, center.y + math.sin(angle) * r,
                                                    random.choice(CORRUPT_COLORS),
                                                    vx=-math.cos(angle) * r / travel, vy=-math.sin(angle) * r / travel,
                                                    lifetime=travel, size=random.uniform(2, 4), gravity=0.0)
        if int((self.state_time - delta) / 0.35) != int(self.state_time / 0.35):
            self.implosions.append([center.x, center.y, 0.0, 0.4, 190.0, PURPLE if p < 0.7 else PALE])
        if random.random() < delta * (2 + 10 * p):  # Blitze schlagen in den Boden
            x = center.x + random.uniform(-260, 260)
            self.strikes.append([x, self.ground_y, 0.0])
            self._puff(pygame.Vector2(x, self.ground_y - 4), 8, CORRUPT_COLORS + [PALE], speed=140)
            sound_effects.play("zap", volume=0.5, limit=2)
        if p >= 1.0:
            self._emerge(center)

    def _emerge(self, center):
        """Lila Knall: THE CORRUPTOR ist da - jetzt läuft final.wav und die Leiste erscheint"""
        self.position.update(center.x - self.width / 2, center.y - self.height / 2)
        self.velocity.update(0, 0)
        self.corruption = 1.0
        self.corruption_pulse = 1.0
        self.music = "final"
        self.active = True
        self.shielded = True
        self.pop = 1.0
        self.shake = 16
        self.zoom = 1.0  # im Blitz: die Kamera springt zurück (wie ein Schlag)
        self._kick(7.0)
        self.screen_flash = self.flash_time = 0.5
        self.flash_color = LIGHT_PURPLE
        self._show_caption("THE CORRUPTOR", "LORD SLIMER HAS THE CUBE", duration=2.8)
        sound_effects.play("emerge_boom")
        for radius, duration, color in ((420, 0.8, PALE), (280, 0.6, MAGENTA), (160, 0.45, PURPLE)):
            self.rings.append([center.x, center.y, 0.0, duration, float(radius), color])
        self._puff(center, 90, SPARKS + CORRUPT_COLORS, speed=420)
        self._sparks(center, 40, speed=380)
        self._set_state("emerge")

    def _update_emerge(self, delta, player, target):
        self._hover(delta, target, speed=0.5)
        self.eye_glow = 1.0 - self.state_time / self.EMERGE_TIME * 0.6
        if self.state_time >= self.EMERGE_TIME:
            self.eye_glow = 0.0
            self.moves_done = 0
            self._set_state("fight")
            self.pause = 0.2
            self.move = None

    # --- 4. Der Kampf

    def _hover(self, delta, target, speed=1.0, x=None, y=None):
        """Hoch über dem Stein hin und her schweben"""
        weave = math.sin(self.time * 0.7) * 170
        hx = target.x + weave if x is None else x
        hy = self.ground_y - self._cfg("HOVER_ABOVE") if y is None else y
        fast = 1.0 + 0.15 * (self.stage - 1)
        self._fly_to(hx, hy, delta, self._cfg("SPEED") * speed * fast)

    def _update_fight(self, delta, player, target):
        if self.move is None:
            self._hover(delta, target)
            self.pause -= delta
            if self.pause <= 0:
                self._next_move(player)
            return
        self.move_time += delta
        done = getattr(self, "_move_" + self.move)(delta, player, target)
        if done:
            self.last_move = self.move
            self.move = None
            self.pause = self.MOVE_PAUSES[self.stage]

    def _next_move(self, player):
        """Nächster Angriff - oder nach genug Angriffen die Überladung"""
        if self.moves_done >= self._cfg("MOVES_PER_ROUND") + (1 if self.stage == 3 else 0):
            self._set_state("overload")
            self.move_data = {"rings": 0}
            return
        pool = [m for m in MOVES[self.stage] if m != self.last_move]
        if len(self.slimes) >= self._cfg("MAX_SLIMES") and "slimes" in pool:
            pool.remove("slimes")
        if len(self.crystals) >= self._cfg("MAX_CRYSTALS") and "crystals" in pool:
            pool.remove("crystals")
        self.move = random.choice(pool)
        self.moves_done += 1
        self.move_time = 0.0
        self.move_data = {}
        getattr(self, "_start_" + self.move, lambda p: None)(player)

    # Kugeln: Fächer aus dem Kern

    def _move_orbs(self, delta, player, target):
        self._hover(delta, target)
        volleys = 3 if self.stage == 1 else 4
        gap = {1: 0.5, 2: 0.45, 3: 0.38}[self.stage]
        fired = self.move_data.get("fired", 0)
        until = 0.35 + fired * gap - self.move_time  # Kern leuchtet vor jedem Fächer auf
        if until < 0.3:
            self.core_glow = max(self.core_glow, 1 - max(0.0, until) / 0.3)
        if fired < volleys and until <= 0:
            self.move_data["fired"] = fired + 1
            self._fire_fan(player, {1: 4, 2: 5, 3: 7}[self.stage], spread=0.22)
        return fired >= volleys and self.move_time > 0.35 + volleys * gap

    def _fire_fan(self, player, count, spread=0.24, speed=None):
        origin = self.core()
        aim = self._aim_at(origin, player)
        speed = speed or self._cfg("SHOT_SPEED")
        for k in range(count):
            angle = aim + (k - (count - 1) / 2) * spread
            self.shots.append(CorruptOrb(origin.x, origin.y, math.cos(angle) * speed, math.sin(angle) * speed,
                                         self.level))
        self._sparks(origin, 8, speed=140)

    def _fire_ring(self, count, offset=0.0, speed=170.0):
        origin = self.core()
        for k in range(count):
            angle = (k + offset) / count * 2 * math.pi
            self.shots.append(CorruptOrb(origin.x, origin.y, math.cos(angle) * speed, math.sin(angle) * speed,
                                         self.level))
        self.rings.append([origin.x, origin.y, 0.0, 0.35, 90.0, MAGENTA])
        self._sparks(origin, 16, speed=200)

    # Laser aus dem Auge

    def _move_laser(self, delta, player, target):
        self._hover(delta, target, speed=0.35)  # beim Zielen schwebt er langsam
        count = self.stage
        started = self.move_data.get("started", 0)
        if started < count and not self.lasers:
            self.move_data["started"] = started + 1
            to = target - self.eye()
            self.lasers.append({"angle": math.atan2(to.y, to.x), "phase": "aim", "time": 0.0})
        aiming = any(laser["phase"] != "fire" for laser in self.lasers)
        self.eye_glow = max(self.eye_glow - delta * 3, 1.0 if aiming else 0.0)
        return started >= count and not self.lasers

    def _laser_end(self, origin, angle):
        """Wo der Strahl endet: am ersten Block oder am Rand des Levels"""
        level = self.level
        size = config.BLOCK_SIZE
        step = pygame.Vector2(math.cos(angle), math.sin(angle)) * 6
        point = pygame.Vector2(origin)
        for _ in range(400):
            point += step
            if not (-40 < point.x < level.pixel_width + 40 and -40 < point.y < level.pixel_height + 40):
                break
            if level.is_solid_at(int(point.x // size), int(point.y // size)):
                break
        return point

    def _update_lasers(self, delta, player):
        if not self.lasers:
            return
        origin = self.eye()
        target = self._player_center(player)
        for laser in self.lasers:
            laser["time"] += delta
            if laser["phase"] == "aim":
                wanted = math.atan2(target.y - origin.y, target.x - origin.x)
                turn = (wanted - laser["angle"] + math.pi) % (2 * math.pi) - math.pi
                laser["angle"] += max(-self.LASER_TURN * delta, min(self.LASER_TURN * delta, turn))
                if laser["time"] >= self.LASER_AIM[self.stage]:
                    laser["phase"], laser["time"] = "lock", 0.0
            elif laser["phase"] == "lock":
                if laser["time"] >= self.LASER_LOCK:
                    laser["phase"], laser["time"] = "fire", 0.0
                    self.shake = max(self.shake, 7)
                    self._sparks(origin, 14, speed=220)
            else:
                end = self._laser_end(origin, laser["angle"])
                if random.random() < 0.7:
                    self._puff(end, 3, SPARKS, speed=160)
                if self.particle_system is not None and random.random() < 0.8:  # lila Funken am Strahl
                    k = random.random()
                    self.particle_system.spawn_particle(origin.x + (end.x - origin.x) * k, origin.y + (end.y - origin.y) * k,
                                                        random.choice(SPARKS), vx=random.uniform(-60, 60),
                                                        vy=random.uniform(-90, 20), lifetime=random.uniform(0.2, 0.4),
                                                        size=random.uniform(2, 3), gravity=0.0)
                if self._beam_hits(origin, end, player.get_bounds(), self.LASER_WIDTH):
                    player.take_damage()
                if laser["time"] >= self.LASER_FIRE:
                    laser["phase"] = "done"
        self.lasers = [laser for laser in self.lasers if laser["phase"] != "done"]

    @staticmethod
    def _beam_hits(a, b, rect, half_width):
        box = rect.inflate(2 * half_width, 2 * half_width)
        length = a.distance_to(b)
        steps = max(1, int(length / 4))
        return any(box.collidepoint(a.x + (b.x - a.x) * i / steps, a.y + (b.y - a.y) * i / steps)
                   for i in range(steps + 1))

    # Laser-Regen (ab 10 Leben): lila Strahlen von oben, dazwischen ist Platz

    def _start_laser_rain(self, player):
        x0 = player.position.x + player.width / 2 + random.uniform(-0.2, 0.2) * self.COLUMN_GAP
        self.move_data["x0"] = x0
        self.move_data["reverse"] = random.random() < 0.5
        self._column_row(x0, self.move_data["reverse"])

    def _column_row(self, x0, reverse):
        """Eine Reihe Strahlen (nacheinander): der Stein bei x0 steht genau zwischen zwei Strahlen"""
        count = 9
        order = list(range(-(count // 2), count // 2 + 1))
        if reverse:
            order.reverse()
        for i, k in enumerate(order):
            x = x0 + (k + 0.5) * self.COLUMN_GAP
            if 0 < x < self.level.pixel_width:
                self.columns.append({"x": x, "time": -i * 0.12})

    def _move_laser_rain(self, delta, player, target):
        self._hover(delta, target, speed=0.6)
        self.eye_glow = max(self.eye_glow - delta * 3, 0.7 if self.columns else 0.0)
        if self.stage == 3 and "second" not in self.move_data and self.move_time >= self.COLUMN_SECOND:
            # zweite Reihe genau dazwischen: wo eben noch Platz war, kommt jetzt ein Strahl
            self.move_data["second"] = True
            self._column_row(self.move_data.get("x0", target.x) + self.COLUMN_GAP / 2, self.move_data.get("reverse", False))
        waiting = self.stage == 3 and "second" not in self.move_data
        return not self.columns and not waiting and self.move_time > 0.3

    def _update_columns(self, delta, player):
        for column in self.columns:
            column["time"] += delta
            t = column["time"] - self.COLUMN_WARN
            if 0 <= t < self.COLUMN_FIRE:
                if t - delta < 0:
                    self.shake = max(self.shake, 3)
                    self._puff(pygame.Vector2(column["x"], self.ground_y - 2), 8, SPARKS, speed=150)
                rect = pygame.Rect(column["x"] - self.LASER_WIDTH, 0, 2 * self.LASER_WIDTH, self.ground_y)
                if rect.colliderect(player.get_bounds()):
                    player.take_damage()
        self.columns = [c for c in self.columns if c["time"] < self.COLUMN_WARN + self.COLUMN_FIRE]

    # Schleime beschwören (normale und Wüstenschleime)

    def _start_slimes(self, player):
        count = self.stage + 1
        count = min(count, self._cfg("MAX_SLIMES") - len(self.slimes))
        kinds = [Enemy, DesertSlime][:count] + [random.choice((Enemy, DesertSlime)) for _ in range(count - 2)]
        random.shuffle(kinds)
        for (x, y), kind in zip(self._ground_spots(player, count), kinds):
            self.portals.append({"x": x, "y": y, "time": 0.0, "kind": kind})
        self.core_glow = 1.0
        self._sparks(self.eye(), 12, speed=170)

    def _move_slimes(self, delta, player, target):
        self._hover(delta, target)
        return self.move_time > self.SUMMON_WARN + 0.4

    def _ground_spots(self, player, count):
        """Stellen auf dem Boden links und rechts vom Stein: [(x Mitte, y Boden)]"""
        size = config.BLOCK_SIZE
        level = self.level
        here = int((player.position.x + player.width / 2) // size)
        first = random.choice((-1, 1))
        spots, used = [], []
        for d in (4, 5, 3, 6, 7, 8):
            for side in (first, -first):
                if len(spots) >= count:
                    return spots
                col = here + side * d
                if not 1 <= col < level.width_blocks - 1 or any(abs(col - c) < 2 for c in used):
                    continue
                floor = next((r for r in range(2, level.height_blocks)
                              if level.is_solid_at(col, r) and not level.is_solid_at(col, r - 1)
                              and not level.is_solid_at(col, r - 2)), None)
                if floor is None:
                    continue
                spots.append(((col + 0.5) * size, floor * size))
                used.append(col)
        return spots

    def _spawn_slime(self, portal):
        level = self.level
        slime = portal["kind"](0, 0, level)
        x, y = portal["x"] - slime.width / 2, portal["y"] - slime.height - 1
        size = config.BLOCK_SIZE
        cols = range(int(x // size), int((x + slime.width - 1) // size) + 1)
        rows = range(int(y // size), int((y + slime.height - 1) // size) + 1)
        if any(level.is_solid_at(c, r) for c in cols for r in rows):
            return
        if enemy_bodies.hits(level, (x, y, x + slime.width, y + slime.height)):
            return
        slime.position.update(x, y)
        slime.prev_position.update(slime.position)
        slime.velocity.update(random.uniform(-40, 40), -340)  # springt aus dem Tor
        slime.air_velocity_x = slime.velocity.x
        slime.is_chasing = True
        slime.from_boss = True
        slime.update_bounds()
        slime.set_particle_system(self.slime_particle_system)
        level.enemies.append(slime)
        self.slimes.append(slime)
        self._puff(pygame.Vector2(portal["x"], portal["y"] - 8), 18, CORRUPT_COLORS + [PALE], speed=170)
        self.rings.append([portal["x"], portal["y"] - 6, 0.0, 0.3, 34.0, MAGENTA])

    # Killer Crystals beschwören (ab 20 Leben)

    def _start_crystals(self, player):
        count = 1 if self.stage == 1 else 2
        count = min(count, self._cfg("MAX_CRYSTALS") - len(self.crystals))
        probe = KillerCrystal(0, 0, self.level)
        px, py = self._player_center(player)
        size = config.BLOCK_SIZE
        first = random.choice((-1, 1))
        spots = []
        for dx in (5, 4, 6, 3):
            for side in (first, -first):
                if len(spots) >= count:
                    break
                point = pygame.Vector2(px + side * dx * size, py - 3 * size)
                if not (size <= point.x <= self.level.pixel_width - size and size <= point.y):
                    continue
                if any(point.distance_to(other) < 2.5 * size for other in spots) or not probe.fits_at(point):
                    continue
                spots.append(point)
        for point in spots:
            self.portals.append({"x": point.x, "y": point.y, "time": 0.0, "kind": KillerCrystal})
        self.core_glow = 1.0

    def _move_crystals(self, delta, player, target):
        self._hover(delta, target)
        return self.move_time > self.SUMMON_WARN + 0.4

    def _spawn_crystal(self, portal):
        level = self.level
        size = config.BLOCK_SIZE
        point = pygame.Vector2(portal["x"], portal["y"])
        self._puff(point, 18, SPARKS + [(255, 205, 222)], speed=160)
        if len(self.crystals) >= self._cfg("MAX_CRYSTALS"):
            return
        crystal = KillerCrystal(int(point.x // size), int(point.y // size), level)
        if not crystal.fits_at(point):
            return
        crystal.center.update(point)
        crystal.home.update(point)
        crystal.position.update(point.x - crystal.width / 2, point.y - crystal.height / 2)
        crystal.update_bounds()
        to = self._player_center(level.get_player()) - point
        if to.length() > 1:
            crystal.angle = math.degrees(math.atan2(-to.y, to.x))
        crystal.set_particle_system(self.slime_particle_system)
        crystal.wake()
        level.guards.append(crystal)
        self.crystals.append(crystal)
        self.rings.append([point.x, point.y, 0.0, 0.3, 36.0, PALE])

    def _update_portals(self, delta):
        for portal in self.portals:
            portal["time"] += delta
            if self.particle_system is not None and random.random() < delta * 35:
                angle = random.uniform(0, 2 * math.pi)
                r = 22
                self.particle_system.spawn_particle(portal["x"] + math.cos(angle) * r,
                                                    portal["y"] + math.sin(angle) * r * 0.4,
                                                    random.choice(CORRUPT_COLORS), vx=-math.cos(angle) * 30,
                                                    vy=random.uniform(-90, -40), lifetime=random.uniform(0.3, 0.6),
                                                    size=random.uniform(2, 3.5), gravity=0.0)
            if portal["time"] >= self.SUMMON_WARN and self.state in FIGHT_STATES:
                if portal["kind"] is KillerCrystal:
                    self._spawn_crystal(portal)
                else:
                    self._spawn_slime(portal)
        self.portals = [portal for portal in self.portals if portal["time"] < self.SUMMON_WARN]

    # Alpha-Gleitstein-Regen

    def _start_rain(self, player):
        size = config.BLOCK_SIZE
        level = self.level
        count = 4 + self.stage
        here = int((player.position.x + player.width / 2) // size)
        others = [here + d for d in range(-7, 8) if d]
        random.shuffle(others)
        columns = []
        for col in [here] + others:
            if len(columns) >= count:
                break
            if not 0 <= col < level.width_blocks or level.is_solid_at(col, 0) or not level.column_has_floor(col, 0):
                continue
            if any(abs(col - c) < 2 for c in columns):
                continue
            columns.append(col)
        warn, gap = config.SPHERE_RAIN_WARN, config.SPHERE_RAIN_GAP
        for k, col in enumerate(columns):
            block = AlphaRainBlock(col, level, warn + k * gap)
            block.set_particle_system(self.particle_system)
            level.sliders.append(block)
            self.rain.append(block)
        self.move_data["wait"] = warn + len(columns) * gap
        self.core_glow = 1.0
        center = self.center()
        self.rings.append([center.x, center.y, 0.0, 0.4, 150.0, LIGHT_PURPLE])

    def _move_rain(self, delta, player, target):
        self._hover(delta, target)
        return self.move_time > self.move_data.get("wait", 1.0) + 0.3

    def _forget_rain(self):
        """Alpha-Gleitsteine, die oben verschwunden sind, aus dem Level nehmen"""
        gone = [block for block in self.rain if block.is_gone()]
        if not gone:
            return
        self.rain = [block for block in self.rain if not block.is_gone()]
        self.level.sliders = [s for s in self.level.sliders if not any(s is block for block in gone)]

    # Schwerkraft (ab 20 Leben): der Stein fällt nach oben - oder wird ganz schwer

    def _start_gravity(self, player):
        self.gravity_count += 1
        self.gravity_mode = "up" if self.gravity_count % 2 == 1 else "heavy"
        player.gravity_scale = -0.35 if self.gravity_mode == "up" else 2.3
        if self.gravity_mode == "up":
            player.velocity.y = min(player.velocity.y, -60)
            player.is_grounded = False
        center = self.center()
        self.rings.append([center.x, center.y, 0.0, 0.6, 520.0, LIGHT_PURPLE])
        self.eye_glow = 1.0
        self.shake = max(self.shake, 5)

    def _move_gravity(self, delta, player, target):
        self._hover(delta, target)
        t = self.move_time
        fired = self.move_data.get("fired", 0)
        if t >= 0.9 + fired * 1.0 and t < self._cfg("GRAVITY_TIME") - 0.3:
            self.move_data["fired"] = fired + 1
            self._fire_fan(player, 3 if self.stage < 3 else 4, speed=self._cfg("SHOT_SPEED") * 0.8)
        if self.particle_system is not None and random.random() < 0.7:  # lila Fäden ziehen am Stein
            up = self.gravity_mode == "up"
            self.particle_system.spawn_particle(target.x + random.uniform(-40, 40), target.y + random.uniform(-40, 40),
                                                random.choice([LIGHT_PURPLE, PURPLE, MAGENTA]), vx=0.0,
                                                vy=-160.0 if up else 260.0, lifetime=random.uniform(0.25, 0.5),
                                                size=random.uniform(2, 3), gravity=0.0)
        if t >= self._cfg("GRAVITY_TIME"):
            self._release_gravity()
            return True
        return False

    def _release_gravity(self):
        if self.gravity_mode is None:
            return
        self.gravity_mode = None
        player = self.level.get_player()
        if player is not None:
            player.gravity_scale = 1.0

    # Bildschirm verdrehen (ab 10 Leben)

    def _start_twist(self, player):
        player.dizzy_hit = True  # der GameScreen kippt die Welt (systems/screen_spin.py)
        eye = self.eye()
        for k in range(3):
            self.rings.append([eye.x, eye.y, -0.12 * k, 0.6, 360.0, (MAGENTA, PURPLE, PALE)[k]])
        self.eye_glow = 1.0
        self.shake = max(self.shake, 8)
        if self.particle_system is not None:
            for i in range(48):  # Spirale aus dem Auge
                angle = i / 48 * 4 * math.pi
                v = 80 + i * 5
                self.particle_system.spawn_particle(eye.x, eye.y, random.choice(SPARKS),
                                                    vx=math.cos(angle) * v, vy=math.sin(angle) * v,
                                                    lifetime=0.6, size=3, gravity=0.0)

    def _move_twist(self, delta, player, target):
        self._hover(delta, target)
        if self.move_data.get("ring") is None and self.move_time > 0.5:
            self.move_data["ring"] = True
            self._fire_ring(10 + 2 * self.stage, offset=random.random(), speed=150.0)
        return self.move_time > 1.3

    # SLAM: hoch hinauf, ein Ziel am Boden folgt dem Stein - dann stürzt er herab

    def _start_slam(self, player):
        self.move_data = {"phase": "rise", "x": self._player_center(player).x, "time": 0.0}
        self.slam_mark = self.move_data["x"]
        self.eye_glow = 0.5

    def _move_slam(self, delta, player, target):
        data = self.move_data
        data["time"] += delta
        phase, t = data["phase"], data["time"]
        box = self.get_hitbox()
        if phase == "rise":  # steigt hoch, das Ziel folgt dem Stein
            data["x"] += (target.x - data["x"]) * min(1.0, 5.0 * delta)
            data["x"] = min(max(data["x"], box.width / 2), self.level.pixel_width - box.width / 2)
            self._fly_to(data["x"], self.ground_y - self.SLAM_HEIGHT, delta, self._cfg("SPEED") * 1.6)
            self.eye_glow = min(1.0, 0.5 + t)
            if t >= self.SLAM_AIM[self.stage]:
                data["phase"], data["time"] = "lock", 0.0
                self.velocity.update(0, 0)
        elif phase == "lock":  # das Ziel bleibt stehen und blinkt - er zittert in der Luft
            self.position.x += ((data["x"] - box.centerx) * min(1.0, 8.0 * delta)) + random.uniform(-2, 2)
            self.shake = max(self.shake, 2)
            if t >= self.SLAM_LOCK:
                data["phase"], data["time"] = "dive", 0.0
                self.velocity.update(0, self.SLAM_SPEED)
        elif phase == "dive":  # stürzt herab
            self.position.x += (data["x"] - box.centerx) * min(1.0, 10.0 * delta)
            self.position.y += self.SLAM_SPEED * delta
            if self.particle_system is not None:
                for _ in range(3):  # lila Feuer-Schweif nach oben
                    self.particle_system.spawn_particle(random.uniform(box.left, box.right), box.top + random.uniform(0, 30),
                                                        random.choice(FIRE), vx=random.uniform(-40, 40),
                                                        vy=random.uniform(-260, -120), lifetime=random.uniform(0.2, 0.4),
                                                        size=random.uniform(3, 5), gravity=0.0)
            box = self.get_hitbox()
            if box.bottom >= self.ground_y:
                self.position.y -= box.bottom - self.ground_y
                self.velocity.update(0, 0)
                self._slam_impact()
                data["phase"], data["time"] = "rest", 0.0
        elif phase == "rest":
            if t >= self.SLAM_REST:
                data["phase"], data["time"] = "lift", 0.0
                self.velocity.update(0, -380)
        else:  # lift: wieder hoch
            self._hover(delta, target)
            if t >= 0.5:
                return True
        return False

    def _slam_impact(self):
        """Aufprall: die Kamera ruckt, Druckwellen, Feuer - und Schockwellen nach beiden Seiten"""
        self.slam_mark = None
        self.eye_glow = 0.0
        box = self.get_hitbox()
        feet = pygame.Vector2(box.centerx, self.ground_y)
        self.shake = max(self.shake, 16)
        self._kick(6.0)
        self.corruption_pulse = max(self.corruption_pulse, 0.8)
        for radius, duration, color in ((260, 0.5, PALE), (170, 0.4, MAGENTA)):
            self.rings.append([feet.x, feet.y - 4, 0.0, duration, float(radius), color])
        self._puff(feet, 40, FIRE + [DEEP_PURPLE, (120, 120, 120)], speed=320)
        self._sparks(feet, 20, speed=300)
        for side in (-1, 1):
            self.waves.append({"x": box.centerx + side * box.width / 2, "dir": side, "age": 0.0})
        if self.stage >= 2:
            self.wave_echo = [self.WAVE_ECHO, box.centerx - box.width / 2, box.centerx + box.width / 2]

    # VORTEX (Stufe 3): der ganze Bildschirm dreht sich einmal herum - dabei eine Spirale aus Kugeln

    def _start_vortex(self, player):
        self.move_data = {"dir": random.choice((-1, 1)), "fired": 0}
        self.eye_glow = 1.0
        eye = self.eye()
        for k in range(3):
            self.rings.append([eye.x, eye.y, -0.15 * k, 0.7, 420.0, (PALE, MAGENTA, PURPLE)[k]])
        self.shake = max(self.shake, 6)

    def _move_vortex(self, delta, player, target):
        self._hover(delta, target, speed=0.3)
        data = self.move_data
        p = min(1.0, self.move_time / self.VORTEX_TIME)
        self.roll = data["dir"] * 360.0 * p * p * (3 - 2 * p)  # weich los, weich wieder gerade
        gap = 0.16
        while data["fired"] < int(self.move_time / gap) and p < 0.9:
            data["fired"] += 1
            origin = self.core()
            base = data["fired"] * 0.55 * data["dir"]
            for k in range(2):  # zwei Arme der Spirale
                angle = base + k * math.pi
                self.shots.append(CorruptOrb(origin.x, origin.y, math.cos(angle) * 170, math.sin(angle) * 170,
                                             self.level))
            self.core_glow = 1.0
        if self.particle_system is not None and random.random() < 0.8:  # Wirbel aus lila Funken
            c = self.center()
            angle = self.time * 6 * data["dir"]
            for k in range(2):
                a = angle + k * math.pi
                self.particle_system.spawn_particle(c.x + math.cos(a) * 70, c.y + math.sin(a) * 70, random.choice(SPARKS),
                                                    vx=-math.sin(a) * 160 * data["dir"], vy=math.cos(a) * 160 * data["dir"],
                                                    lifetime=0.4, size=3, gravity=0.0)
        if p >= 1.0:
            self.roll = 0.0
            self.eye_glow = 0.0
            return True
        return False

    # --- Überladung: zwei Ringe Kugeln, dann überhitzt er und stürzt ab

    def _update_overload(self, delta, player, target):
        self._hover(delta, target, speed=0.4)
        t = self.state_time
        charge = self.OVERLOAD_CHARGE
        if t < charge:
            self.core_glow = max(self.core_glow, t / charge)
            self.eye_glow = t / charge
            if self.particle_system is not None:
                core = self.core()
                for _ in range(3):
                    angle = random.uniform(0, 2 * math.pi)
                    r = random.uniform(60, 110)
                    self.particle_system.spawn_particle(core.x + math.cos(angle) * r, core.y + math.sin(angle) * r,
                                                        random.choice(SPARKS), vx=-math.cos(angle) * r / 0.3,
                                                        vy=-math.sin(angle) * r / 0.3, lifetime=0.3,
                                                        size=random.uniform(2, 3), gravity=0.0)
            if int((t - delta) / 0.3) != int(t / 0.3):
                core = self.core()
                self.implosions.append([core.x, core.y, 0.0, 0.3, 110.0, MAGENTA])
            self.shake = max(self.shake, 2 * t / charge)
        rings = self.move_data.get("rings", 0)
        count = 14 + 2 * self.stage
        if rings == 0 and t >= charge:
            self.move_data["rings"] = 1
            self._fire_ring(count, speed=165.0)
            self.shake = max(self.shake, 7)
        elif rings == 1 and t >= charge + 0.35:
            self.move_data["rings"] = 2
            self._fire_ring(count, offset=0.5, speed=165.0)
        elif rings == 2 and self.stage == 3 and t >= charge + 0.7:
            self.move_data["rings"] = 3
            self._fire_ring(count, offset=0.25, speed=190.0)
            self.shake = max(self.shake, 7)
        elif rings >= 2 and (self.stage < 3 or rings == 3) and t >= charge + (0.85 if self.stage < 3 else 1.2):
            self.eye_glow = 0.0
            self.velocity.update(self.velocity.x * 0.3, -60)
            self._set_state("crash")

    def _update_crash(self, delta, player, target):
        """Überhitzt: die Düsen stottern, er stürzt ab"""
        self.jets = 1.0 if random.random() < max(0.0, 0.5 - self.state_time) else 0.0
        self.velocity.x *= max(0.0, 1.0 - 2.0 * delta)
        self.velocity.y += 1100 * delta
        self.position += self.velocity * delta
        self.position.x = min(max(self.position.x, 0), self.level.pixel_width - self.width)
        if random.random() < 0.5:
            for x in NOZZLES:
                self._smoke(self._art_point(x, NOZZLE_BOTTOM), 1)
        bottom = self.get_hitbox().bottom
        if bottom >= self.ground_y:
            self.position.y -= bottom - self.ground_y
            self.velocity.update(0, 0)
            self.shake = max(self.shake, 10)
            feet = pygame.Vector2(self.center().x, self.ground_y)
            self._puff(feet, 30, [(120, 120, 120), (90, 90, 90), PURPLE, DEEP_PURPLE], speed=240)
            self.rings.append([feet.x, feet.y - 4, 0.0, 0.4, 120.0, LIGHT_PURPLE])
            self.jets = 0.0
            self.shielded = False  # JETZT rammen!
            self.combo = 0
            self.down_time = self._cfg("DOWN_TIME") - (0.6 if self.stage == 3 else 0.0)
            self._set_state("down")

    def _update_down(self, delta, player, target):
        """Liegt überhitzt am Boden: qualmt, Funken sprühen - wehrlos"""
        self.velocity.x *= max(0.0, 1.0 - 5.0 * delta)
        self.position.x += self.velocity.x * delta
        self.position.x = min(max(self.position.x, 0), self.level.pixel_width - self.width)
        if random.random() < delta * 8:
            self._smoke(self._art_point(random.choice(NOZZLES), NOZZLE_BOTTOM - 2), 2)
        if random.random() < delta * 5:
            box = self.get_hitbox()
            self._sparks(pygame.Vector2(random.uniform(box.left, box.right), random.uniform(box.top, box.bottom)),
                         5, speed=140)
        if self.state_time >= self.down_time or self.combo >= self._cfg("COMBO"):
            self._start_wake()

    def _start_wake(self):
        self.shielded = True  # Panzerung wieder an
        self._set_state("wake")

    def _update_wake(self, delta, player, target):
        """Zittert, die Düsen zünden wieder - dann Schockwelle und hoch in die Luft"""
        t = self.state_time / self.WAKE_TIME
        self.shake = max(self.shake, 1 + 3 * t)
        self.jets = 1.0 if random.random() < t else 0.0
        self.eye_glow = t
        if self.state_time >= self.WAKE_TIME:
            box = self.get_hitbox()
            for side in (-1, 1):
                x = box.centerx + side * box.width / 2
                self.waves.append({"x": x, "dir": side, "age": 0.0})
            if self.stage >= 2:
                self.wave_echo = [self.WAVE_ECHO, box.centerx - box.width / 2, box.centerx + box.width / 2]
            feet = pygame.Vector2(box.centerx, self.ground_y)
            self.rings.append([feet.x, feet.y - 4, 0.0, 0.45, 160.0, MAGENTA])
            self._puff(feet, 26, SPARKS + [(120, 120, 120)], speed=260)
            self.shake = max(self.shake, 10)
            self._kick(4.0)
            self._shift_biome()
            self.jets = 1.0
            self.eye_glow = 0.0
            self.velocity.update(0, -420)
            self.moves_done = 0
            self.move = None
            self.pause = 1.0
            self._set_state("fight")

    def _stage_for(self, health):
        """Stufe 2 ab zwei Dritteln seiner Leben, Stufe 3 ab einem Drittel"""
        if health > self.max_health * 2 // 3:
            return 1
        return 2 if health > self.max_health // 3 else 3

    def _update_wave_echo(self, delta):
        """Ab Stufe 2: gleich nach der ersten Schockwelle noch eine"""
        if self.wave_echo is None:
            return
        self.wave_echo[0] -= delta
        if self.wave_echo[0] <= 0:
            _, left, right = self.wave_echo
            self.wave_echo = None
            if self.state in FIGHT_STATES:
                self.waves.append({"x": left, "dir": -1, "age": 0.0})
                self.waves.append({"x": right, "dir": 1, "age": 0.0})
                self.rings.append([(left + right) / 2, self.ground_y - 4, 0.0, 0.4, 120.0, PURPLE])
                self.shake = max(self.shake, 6)

    def _shift_biome(self, biome=None):
        """Er reißt die Welt in ein anderes Biom (Level.set_biome): lila Blitz, Druckwellen, der Name
        des Bioms erscheint groß - im Weltraum gilt dann die Weltraum-Physik"""
        level = self.level
        if not hasattr(level, "set_biome"):
            return
        if biome is None:
            others = [b for b in range(len(BIOMES)) if b != level.biome]
            if not others:
                return
            biome = random.choice(others)
        level.set_biome(biome)
        self.screen_flash = self.flash_time = self.BIOME_FLASH
        self.flash_color = MAGENTA
        self.corruption_pulse = 1.0
        c = self.center()
        for radius, duration, color in ((700, 0.8, MAGENTA), (480, 0.6, PALE)):
            self.rings.append([c.x, c.y, 0.0, duration, float(radius), color])
        if self.state != "restore":
            self._show_caption(BIOMES[biome]["name"], "CORRUPTED", duration=1.8, scale=5)
            sound_effects.play("biome_shift")

    def _start_roar(self):
        """Neue Stufe: er brüllt - schneller und gemeiner - und reißt die Welt in ein anderes Biom"""
        self.stage = self._stage_for(self.health)
        self._shift_biome()
        self._show_caption("FINAL PHASE" if self.stage == 3 else "PHASE 2", "THE CORRUPTOR IS FURIOUS", duration=2.2)
        sound_effects.play("roar")
        self._kick(8.0)
        self.shielded = True
        self.jets = 1.0
        self.velocity.update(0, -380)
        self.corruption_pulse = 1.0
        self.shake = max(self.shake, 12)
        self._set_state("roar")

    def _update_roar(self, delta, player, target):
        self._hover(delta, target, speed=0.8)
        self.eye_glow = 1.0
        if int((self.state_time - delta) / 0.3) != int(self.state_time / 0.3):
            eye = self.eye()
            self.rings.append([eye.x, eye.y, 0.0, 0.5, 300.0, (MAGENTA, PURPLE, PALE)[int(self.state_time / 0.3) % 3]])
            self.shake = max(self.shake, 9)
            self._puff(eye, 16, SPARKS, speed=260)
        if self.state_time >= self.ROAR_TIME:
            self.eye_glow = 0.0
            self.moves_done = 0
            self.move = None
            self.pause = 0.4
            self._set_state("fight")

    # Schockwelle am Boden (drüberspringen)

    def _update_waves(self, delta, player):
        if not self.waves:
            return
        bounds = player.get_bounds()
        for wave in self.waves:
            wave["age"] += delta
            wave["x"] += wave["dir"] * self._cfg("WAVE_SPEED") * delta
            if self.particle_system is not None and random.random() < 0.8:  # Gischt vorne am Kamm
                front = wave["x"] + wave["dir"] * 12
                self.particle_system.spawn_particle(front, self.ground_y - random.uniform(self.WAVE_HEIGHT * 0.5, self.WAVE_HEIGHT),
                                                    random.choice(SPARKS), vx=wave["dir"] * random.uniform(30, 120),
                                                    vy=random.uniform(-200, -90), lifetime=random.uniform(0.25, 0.45),
                                                    size=random.uniform(2, 3.5), gravity=700.0)
            if self.particle_system is not None and random.random() < 0.4:  # Glut bleibt hinten liegen
                self.particle_system.spawn_particle(wave["x"] - wave["dir"] * 20, self.ground_y - random.uniform(0, 8),
                                                    random.choice([MAGENTA, PURPLE, DEEP_PURPLE]), vx=0.0,
                                                    vy=random.uniform(-40, -10), lifetime=random.uniform(0.3, 0.6),
                                                    size=random.uniform(2, 3), gravity=0.0)
            if self._wave_rect(wave).colliderect(bounds):
                player.take_damage()
        self.waves = [w for w in self.waves if w["age"] < 3.0 and -40 < w["x"] < self.level.pixel_width + 40]

    def _wave_rect(self, wave):
        return pygame.Rect(wave["x"] - 14, self.ground_y - self.WAVE_HEIGHT, 28, self.WAVE_HEIGHT)

    # Lila Herzen: Rammen = ein Herz zurück

    def _update_hearts(self, delta, player):
        if self.state in HEART_STATES:
            self.heart_timer -= delta
            if (self.heart_timer <= 0 and not self.hearts
                    and player.get_lives() < config.PLAYER_MAX_LIVES):
                self._spawn_heart(player)
        bounds = player.get_bounds()
        for heart in self.hearts:
            heart["age"] += delta
            heart["pos"].x += heart["vx"] * delta
            heart["vx"] += (heart["drift"] - heart["vx"]) * min(1.0, 2.0 * delta)
            heart["pos"].x = min(max(heart["pos"].x, 20), self.level.pixel_width - 20)
            heart["pos"].y = heart["y"] + math.sin(heart["age"] * 3) * 5
            if self._heart_rect(heart).colliderect(bounds):
                if player.is_ramming():
                    heart["taken"] = True
                    player.lives = min(config.PLAYER_MAX_LIVES, player.get_lives() + 1)
                    self._puff(heart["pos"], 30, [HEART_COLORS["l"], HEART_COLORS["m"], MAGENTA, PALE], speed=220)
                    self.rings.append([heart["pos"].x, heart["pos"].y, 0.0, 0.35, 50.0, MAGENTA])
                elif heart.get("bump", 0) <= 0:  # nur berührt: es hüpft weg - man muss es rammen!
                    side = 1 if heart["pos"].x >= bounds.centerx else -1
                    heart["vx"] = side * 140
                    heart["bump"] = 0.4
            heart["bump"] = heart.get("bump", 0) - delta
        if any(h.get("taken") or h["age"] >= self._cfg("HEART_TIME") for h in self.hearts):
            self.hearts = [h for h in self.hearts if not h.get("taken") and h["age"] < self._cfg("HEART_TIME")]
            self.heart_timer = self._cfg("HEART_INTERVAL")

    def _spawn_heart(self, player):
        px = player.position.x + player.width / 2
        sides = [s for s in (1, -1) if 40 < px + s * 260 < self.level.pixel_width - 40] or [1]
        side = random.choice(sides)
        x = px + side * random.uniform(200, 300)
        y = self.ground_y - 30  # so tief, dass der Stein es am Boden rammen kann
        self.hearts.append({"pos": pygame.Vector2(x, y), "y": y, "vx": 0.0, "drift": -side * 18.0, "age": 0.0})
        self._puff(pygame.Vector2(x, y), 16, [HEART_COLORS["l"], MAGENTA, PALE], speed=120)

    def _heart_rect(self, heart):
        image = self._art["heart"]
        rect = image.get_rect()
        rect.center = (int(heart["pos"].x), int(heart["pos"].y))
        return rect

    # ------------------------------------------------------------ Treffer

    def take_hit(self, direction):
        """Vom Stein gerammt - nur, wenn er überhitzt am Boden liegt"""
        if not self.is_vulnerable():
            return False
        self.health -= 1
        self.combo += 1
        self.flash = self.HIT_FLASH
        self.grace = self.HIT_GRACE
        self.shake = max(self.shake, 7)
        self.velocity.x = direction * 240  # rutscht etwas weg
        self._puff(self.center(), 22, [(255, 255, 255)] + SPARKS, speed=240)
        self._kick(2.5)
        if self.health <= 0:
            self.slowmo = self.SLOWMO_TIME  # der letzte Treffer: Zeitlupe
            sound_effects.play("final_hit")
            self.screen_flash = self.flash_time = 0.25
            self.flash_color = (255, 255, 255)
            self._start_death()
        elif self._stage_for(self.health) > self.stage:
            self._start_roar()
        elif self.combo >= self._cfg("COMBO"):
            self._start_wake()
        return True

    def push_away(self, player):
        """Panzerung: den Stein wegschubsen (mit einem kleinen Hüpfer) - lila Funken"""
        bounds = player.get_bounds()
        box = self.get_hitbox()
        contact = pygame.Vector2(min(max(box.centerx, bounds.left), bounds.right),
                                 min(max(box.centery, bounds.top), bounds.bottom))
        self._sparks(contact, 18, speed=200)
        self.shake = max(self.shake, 3)
        side = 1 if bounds.centerx >= box.centerx else -1
        for _ in range(60):
            if not self.bubble_touches(player.get_bounds()):
                break
            player.position.x += side * 3
            player.update_bounds()
        player.velocity.y = min(player.velocity.y, hop(player, -240))

    # ------------------------------------------------------------ Besiegt

    def _start_death(self):
        self._set_state("defeated")
        self.shielded = False
        self.move = None
        self._release_gravity()
        for shot in self.shots:
            shot.pop()
        for slime in self.slimes:
            if not slime.is_dead:
                slime.die()
                self._puff(pygame.Vector2(slime.position.x + slime.width / 2, slime.position.y + slime.height / 2),
                           16, CORRUPT_COLORS, speed=160)
        for crystal in self.crystals:
            if not crystal.is_dead:
                crystal.die()
        self.slimes, self.crystals = [], []
        self.lasers, self.columns, self.waves, self.portals, self.hearts = [], [], [], [], []
        self.wave_echo, self.slam_mark = None, None
        self.roll = 0.0
        self.explosion_timer = 0.0
        self.jets = 0.0

    def _update_defeated(self, delta, player, target):
        """Zittert immer stärker, Blitze und Explosionen - dann die gewaltige Explosion"""
        t = self.state_time
        if not self.rumbling and self.slowmo <= 0:  # nach der Zeitlupe: Aufheulen + Explosionen bis zum Knall
            self.rumbling = True
            sound_effects.play("death_rumble")
        self.shake = max(self.shake, 2 + 6 * t / self.DEATH_BREAK)
        self.corruption_pulse = max(self.corruption_pulse, 0.5 + 0.5 * math.sin(t * 20))
        self.explosion_timer -= delta
        if self.explosion_timer <= 0:
            self.explosion_timer = random.uniform(0.05, 0.12)
            box = self.get_hitbox()
            point = pygame.Vector2(random.uniform(box.left, box.right), random.uniform(box.top, box.bottom))
            self._puff(point, 14, EXPLOSION, speed=190)
            self._smoke(point, 3)
            self.rings.append([point.x, point.y, 0.0, 0.3, random.uniform(20, 40),
                               random.choice([(255, 200, 80), LIGHT_PURPLE, MAGENTA])])
            if random.random() < 0.5:
                self._sparks(point, 8, speed=170)
        if t >= self.DEATH_BREAK:
            self._blow_up()

    def _blow_up(self):
        """Die gewaltige Explosion: Lichtblitz, Druckwellen, die Maschine fliegt in Stücken davon -
        und THE CUBE fällt heraus"""
        self.blown_up = True
        self.active = False  # Leiste weg
        sound_effects.play("blast")
        c = self.center()
        self.screen_flash = self.flash_time = self.BLAST_FLASH
        self.flash_color = (255, 255, 255)
        self.shake = 24
        self.zoom = 1.0  # im Blitz: die Kamera springt zurück
        self._kick(10.0)
        self.corruption_pulse = 1.0
        for radius, duration, color in ((620, 1.3, DEEP_PURPLE), (520, 0.9, (255, 255, 255)), (380, 0.7, PALE),
                                        (260, 0.55, MAGENTA), (160, 0.4, PURPLE)):
            self.rings.append([c.x, c.y, 0.0, duration, float(radius), color])
        self._puff(c, 180, EXPLOSION, speed=520)
        self._sparks(c, 60, speed=480)
        self._smoke(c, 24)
        self.debris = self._make_debris()
        self.aftershocks = [0.2, 0.45, 0.75, 1.1]
        self.cube = pygame.Vector2(c)
        self.cube_velocity.update(random.uniform(-50, 50), -470)
        self.cube_visible = True
        self.cube_scale = 1.0
        self.cube_landed = False
        self._set_state("loot")

    def _make_debris(self):
        scale = self._cfg("SPRITE_SCALE")
        image = self._art["body"][self.facing_right].copy()
        ox, oy = self._art["origin"]
        px, py, pw, ph = PILOT
        x = (px - ox) * scale
        if self.facing_right:
            x = self.width - x - pw * scale
        pilot_rect = pygame.Rect(x, (py - oy) * scale, pw * scale, ph * scale)
        pieces = [(image.subsurface(pilot_rect).copy(), pilot_rect, True)]
        image.fill((0, 0, 0, 0), pilot_rect)
        columns, rows = 4, 4
        w, h = self.width // columns, self.height // rows
        for i in range(columns):
            for j in range(rows):
                rect = pygame.Rect(i * w, j * h, w if i < columns - 1 else self.width - i * w,
                                   h if j < rows - 1 else self.height - j * h)
                piece = image.subsurface(rect).copy()
                if piece.get_bounding_rect().width > 0:
                    pieces.append((piece, rect, False))
        debris = []
        middle = pygame.Vector2(self.width / 2, self.height / 2)
        for piece, rect, pilot in pieces:
            offset = pygame.Vector2(rect.centerx, rect.centery) - middle
            if pilot:  # Lord Slimer fliegt ganz hoch hinaus
                velocity = pygame.Vector2(random.uniform(-80, 80), -700)
                spin = random.uniform(-300, 300)
            else:
                direction = offset.normalize() if offset.length() > 1 else pygame.Vector2(0, -1)
                velocity = direction * random.uniform(200, 420) + pygame.Vector2(0, -300)
                spin = random.uniform(-620, 620)
            debris.append({"image": piece, "position": self.position + pygame.Vector2(rect.center),
                           "velocity": velocity, "angle": 0.0, "spin": spin, "smoke": random.uniform(0, 0.05)})
        return debris

    def _update_loot(self, delta, player, target):
        """Nach der Explosion: THE CUBE fällt heraus - der Stein muss ihn aufsammeln"""
        for piece in self.debris:
            piece["velocity"].y += self.DEBRIS_GRAVITY * delta
            piece["position"] += piece["velocity"] * delta
            piece["angle"] += piece["spin"] * delta
            piece["smoke"] -= delta
            if piece["smoke"] <= 0:
                piece["smoke"] = 0.05
                self._smoke(piece["position"], 1)
        self.debris = [p for p in self.debris if p["position"].y < self.level.pixel_height + 200]
        while self.aftershocks and self.state_time >= self.aftershocks[0]:
            self.aftershocks.pop(0)
            c = self.center() + pygame.Vector2(random.uniform(-90, 90), random.uniform(-70, 40))
            self._puff(c, 40, EXPLOSION, speed=300)
            self.rings.append([c.x, c.y, 0.0, 0.45, random.uniform(90, 150), random.choice([PALE, MAGENTA])])
            self.shake = max(self.shake, 9)
            sound_effects.play("aftershock", volume=random.uniform(0.6, 0.85))

        half = 7 * CUBE_SCALE
        if not self.cube_landed:
            self.cube_angle = (self.cube_angle + 540 * delta) % 360
            self.cube_velocity.y += 1000 * delta
            self.cube += self.cube_velocity * delta
            self.cube.x = min(max(self.cube.x, half), self.level.pixel_width - half)
            if self.cube.y + half >= self.ground_y and self.cube_velocity.y > 0:
                self.cube.y = self.ground_y - half
                self._puff(pygame.Vector2(self.cube.x, self.ground_y), 10, CUBE_COLORS, speed=120)
                sound_effects.play("cube_bounce", volume=min(1.0, 0.3 + self.cube_velocity.y / 700))
                if self.cube_velocity.y < 160:
                    self.cube_landed = True
                    self.cube_float_y = self.ground_y - half - 22
                else:
                    self.cube_velocity.y *= -0.45
                    self.cube_velocity.x *= 0.6
        else:
            self.cube_float_y += (self.ground_y - half - 22 - self.cube_float_y) * min(1.0, 3 * delta)
            self._float_cube(delta, self.cube_float_y, spin=90)
        if random.random() < delta * 14:
            self._glitter(self.cube, 1, 70)
        if self.state_time > 0.5 and self.cube_visible:
            if self.get_hitbox_cube().inflate(8, 8).colliderect(player.get_bounds()):
                self._collect_cube()

    def get_hitbox_cube(self):
        half = 7 * CUBE_SCALE * self.cube_scale
        return pygame.Rect(self.cube.x - half, self.cube.y - half, 2 * half, 2 * half)

    def _collect_cube(self):
        """Aufgesammelt: Glitzer - und die Welt wird wieder normal"""
        self.cube_visible = False
        sound_effects.play("cube_collect")
        self._puff(self.cube, 50, CUBE_COLORS + HEAL_COLORS, speed=260)
        self.rings.append([self.cube.x, self.cube.y, 0.0, 0.5, 120.0, (255, 255, 255)])
        self.rings.append([self.cube.x, self.cube.y, 0.0, 0.8, 700.0, (255, 236, 160)])
        self._set_state("restore")
        self._shift_biome(0)  # wieder ROCK HILLS (das Biom von Welt 1)
        self.screen_flash = self.flash_time = 0.5
        self.flash_color = (255, 236, 160)

    def _update_restore(self, delta, player, target):
        for piece in self.debris:
            piece["velocity"].y += self.DEBRIS_GRAVITY * delta
            piece["position"] += piece["velocity"] * delta
            piece["angle"] += piece["spin"] * delta
        t = min(1.0, self.state_time / self.RESTORE_TIME)
        self.corruption = 1.0 - t * t * (3 - 2 * t)
        if self.particle_system is not None and random.random() < 0.9:  # Licht steigt aus dem Boden
            self.particle_system.spawn_particle(target.x + random.uniform(-420, 420), self.ground_y - 2,
                                                random.choice(HEAL_COLORS), vx=random.uniform(-10, 10),
                                                vy=random.uniform(-90, -40), lifetime=random.uniform(0.8, 1.4),
                                                size=random.uniform(2, 3), gravity=-20.0)
        if t >= 1.0:
            self.corruption = 0.0
            self.finished = True

    # ------------------------------------------------------------ Partikel

    def _glitter(self, position, count, speed):
        if self.particle_system is None:
            return
        for _ in range(count):
            angle = random.uniform(0, 2 * math.pi)
            v = random.uniform(0.3, 1.0) * speed
            self.particle_system.spawn_particle(position.x + random.uniform(-14, 14), position.y + random.uniform(-14, 14),
                                                random.choice(CUBE_COLORS + [(255, 255, 255)]),
                                                vx=math.cos(angle) * v, vy=math.sin(angle) * v,
                                                lifetime=random.uniform(0.3, 0.7), size=random.uniform(1.5, 3),
                                                gravity=0.0)

    def _emit_spores(self, delta, target):
        """Infizierte Welt: schwarz-lila Sporen steigen aus dem Boden"""
        if self.particle_system is None or self.corruption < 0.3 or self.state == "restore":
            return
        for _ in range(int(delta * 30 * self.corruption) + (1 if random.random() < delta * 30 % 1 else 0)):
            self.particle_system.spawn_particle(target.x + random.uniform(-450, 450), self.ground_y - 2,
                                                random.choice([BLACK_PURPLE, DARK_PURPLE, DEEP_PURPLE, PURPLE]),
                                                vx=random.uniform(-12, 12), vy=random.uniform(-60, -25),
                                                lifetime=random.uniform(1.4, 2.6), size=random.uniform(2, 3.5),
                                                gravity=-8.0)
        # Glut aus dem lila Feuer im Hintergrund: steigt hoch und weht (hinter allen Figuren)
        behind = self.slime_particle_system or self.particle_system
        for _ in range(int(delta * 26 * self.fire) + (1 if random.random() < (delta * 26 * self.fire) % 1 else 0)):
            behind.spawn_particle(target.x + random.uniform(-460, 460), self.ground_y - random.uniform(10, 150),
                                  random.choice(EMBERS), vx=random.uniform(-40, 40) + 20 * math.sin(self.time),
                                  vy=random.uniform(-120, -50), lifetime=random.uniform(0.9, 1.8),
                                  size=random.uniform(1.5, 3), gravity=-15.0)

    def _emit_jets(self, delta):
        """Düsenfeuer (unten aus dem Fuß): Funken schießen nach unten, Feuer quillt heraus und steigt
        wieder auf (wie echtes Feuer), am Fuß züngeln Flammen hoch (hinter ihm). Dazu lila Schwaden um ihn."""
        if self.particle_system is None or self.state not in FIGHT_STATES:
            return
        behind = self.slime_particle_system or self.particle_system
        if self.state in ("fight", "roar", "overload") and random.random() < 0.5:
            box = self.get_hitbox()  # lila Schwaden steigen von ihm auf (hinter ihm)
            behind.spawn_particle(random.uniform(box.left, box.right), random.uniform(box.top + 10, box.bottom),
                                  random.choice([DEEP_PURPLE, PURPLE, DARK_PURPLE, MAGENTA]), vx=random.uniform(-15, 15),
                                  vy=random.uniform(-70, -30), lifetime=random.uniform(0.5, 0.9),
                                  size=random.uniform(3, 5), gravity=-30.0)
        if self.jets <= 0:
            return
        for x in NOZZLES:
            point = self._art_point(x, NOZZLE_BOTTOM + 3)
            if random.random() < 0.6:  # Funken
                self.particle_system.spawn_particle(point.x + random.uniform(-6, 6), point.y,
                                                    random.choice([LIGHT_PURPLE, PURPLE, MAGENTA, PALE]),
                                                    vx=random.uniform(-25, 25), vy=random.uniform(140, 240),
                                                    lifetime=random.uniform(0.12, 0.28), size=random.uniform(2, 3),
                                                    gravity=0.0)
            if random.random() < 0.8:  # Feuer quillt heraus, wird langsamer und steigt auf
                self.particle_system.spawn_particle(point.x + random.uniform(-8, 8), point.y + random.uniform(0, 16),
                                                    random.choice(FIRE + [DEEP_PURPLE]),
                                                    vx=random.uniform(-45, 45), vy=random.uniform(90, 200),
                                                    lifetime=random.uniform(0.3, 0.55), size=random.uniform(3, 5),
                                                    gravity=-620.0)
            if random.random() < 0.6:  # Flammen züngeln am Fuß hoch (hinter ihm)
                side = random.choice((-1, 1))
                foot = self._art_point(x + side * 5.5, NOZZLE_BOTTOM - 1)
                behind.spawn_particle(foot.x + random.uniform(-3, 3), foot.y, random.choice([MAGENTA, PURPLE, LIGHT_PURPLE]),
                                      vx=side * random.uniform(5, 30) * (-1 if self.facing_right else 1),
                                      vy=random.uniform(-150, -80), lifetime=random.uniform(0.2, 0.4),
                                      size=random.uniform(2, 4), gravity=-80.0)

    def _update_shots(self, delta):
        behind = self.slime_particle_system or self.particle_system
        trail = min(0.35, 6.0 / max(1, len(self.shots)))  # viele Kugeln: seltener (höchstens ~6 Partikel pro Bild)
        for shot in self.shots:
            shot.update(delta)
            if behind is not None and not shot.is_dead and random.random() < trail:  # lila Schweif
                behind.spawn_particle(shot.position.x + random.uniform(-3, 3), shot.position.y + random.uniform(-3, 3),
                                      random.choice([PURPLE, MAGENTA, DEEP_PURPLE]), vx=-shot.velocity.x * 0.15,
                                      vy=-shot.velocity.y * 0.15, lifetime=random.uniform(0.2, 0.35),
                                      size=random.uniform(2, 3), gravity=0.0)
            if shot.popped:
                self._puff(shot.position, 8, [PURPLE, DEEP_PURPLE, PALE], speed=90)
                shot.popped = False
        self.shots = [shot for shot in self.shots if not shot.is_dead]

    # ------------------------------------------------------------ Zeichnen

    def render(self, surface, camera_offset):
        self._render_portals(surface, camera_offset)
        if self.cube_visible and self.state in ("cube", "arrive", "grab", "loot"):
            self._render_cube(surface, camera_offset)
        if self.state in ("arrive", "grab"):
            self._render_slimer(surface, camera_offset)
        elif self.state == "transform":
            self._render_transform(surface, camera_offset)
        elif self.state in FIGHT_STATES:
            self._render_body(surface, camera_offset)
        elif self.state == "defeated":
            self._render_dying(surface, camera_offset)

    def _render_cube(self, surface, camera_offset):
        art = self._art
        x = self.cube.x - camera_offset[0]
        y = self.cube.y - camera_offset[1]
        glow = art["cube_glow"]
        pulse = 0.85 + 0.15 * math.sin(self.time * 4)
        if self.cube_scale != 1.0 or pulse != 1.0:
            size = max(1, int(glow.get_width() * self.cube_scale * pulse))
            glow = pygame.transform.scale(glow, (size, size))
        surface.blit(glow, (int(x - glow.get_width() / 2), int(y - glow.get_height() / 2)))
        image = art["cube"][int(self.cube_angle / 360 * CUBE_FRAMES) % CUBE_FRAMES]
        if self.cube_scale != 1.0:
            image = pygame.transform.scale(image, (max(1, int(image.get_width() * self.cube_scale)),
                                                   max(1, int(image.get_height() * self.cube_scale))))
        surface.blit(image, (int(x - image.get_width() / 2), int(y - image.get_height() / 2)))

    def _slimer_frame(self, white=False, shadow=False):
        art = self._art
        frames = art["slimer_white"] if white else art["slimer_shadow"] if shadow else art["slimer"]
        side = self._slimer_facing_right()
        images = frames[side]
        return images[int(self.time / config.BOSS_FRAME_TIME) % len(images)]

    def _render_slimer(self, surface, camera_offset):
        image = self._slimer_frame()
        surface.blit(image, (int(self.slimer.x - image.get_width() / 2 - camera_offset[0]),
                             int(self.slimer.y - image.get_height() / 2 - camera_offset[1])))

    def _render_transform(self, surface, camera_offset):
        p = min(1.0, self.state_time / self.TRANSFORM_TIME)
        cx, cy = self.slimer.x - camera_offset[0], self.slimer.y - camera_offset[1]
        # flackert zwischen Lord Slimer und THE CORRUPTOR - immer schneller, am Ende fast nur noch er
        corrupt = math.sin(self.state_time * (5 + 45 * p * p)) > 1 - 1.8 * p
        white = math.sin(self.state_time * (9 + 30 * p)) > 0.75
        if corrupt:
            art = self._art
            side = self._slimer_facing_right()
            image = (art["white"] if white else art["shadow"] if p < 0.6 and random.random() < 0.5 else art["body"])[side]
        else:
            image = self._slimer_frame(white=white, shadow=(not white and random.random() < p * 0.7))
        surface.blit(image, (int(cx - image.get_width() / 2), int(cy - image.get_height() / 2)))
        # lila Blitze um ihn herum
        for _ in range(1 + int(4 * p)):
            angle = random.uniform(0, 2 * math.pi)
            r = random.uniform(50, 150)
            self._draw_bolt(surface, (cx, cy), (cx + math.cos(angle) * r, cy + math.sin(angle) * r), 6)

    def _render_body(self, surface, camera_offset):
        art = self._art
        x = self.position.x - camera_offset[0]
        y = self.position.y - camera_offset[1] + self._bob()
        if self.state == "wake":
            x += random.uniform(-2, 2) * (1 + 2 * self.state_time / self.WAKE_TIME)
        self._render_jets(surface, camera_offset)
        image = (art["white"] if self.flash > 0 else art["body"])[self.facing_right]
        if self.pop > 0:  # gerade erschienen: kurz größer
            grow = 1.0 + 0.35 * self.pop
            image = pygame.transform.scale(image, (int(self.width * grow), int(self.height * grow)))
            surface.blit(image, (int(x + self.width / 2 - image.get_width() / 2),
                                 int(y + self.height / 2 - image.get_height() / 2)))
            return
        surface.blit(image, (int(x), int(y)))
        if self.flash > 0:
            return
        self._render_eye(surface, camera_offset)
        self._render_core(surface, camera_offset)

    def _render_eye(self, surface, camera_offset):
        """Das Auge leuchtet (beim Laden der Laser stärker) - überhitzt ist es grau"""
        art = self._art
        if self.state in ("down", "crash"):
            flicker = random.random() < 0.08
            for px, py in EYE_PIXELS:
                surface.fill(PURPLE if flicker else (80, 74, 92), self._art_pixel(px, py, camera_offset))
            return
        pulse = 0.5 + 0.5 * math.sin(self.time * 5)
        level = min(len(art["eye"]) - 1, int(1 + pulse * 2 + self.eye_glow * 4))
        glow = art["eye"][level]
        eye = self.eye()
        surface.blit(glow, (int(eye.x - camera_offset[0] - glow.get_width() / 2),
                            int(eye.y - camera_offset[1] - glow.get_height() / 2)))
        bright = PALE if self.eye_glow > 0.5 or pulse > 0.8 else LIGHT_PURPLE
        for px, py in EYE_PIXELS:
            surface.fill(bright, self._art_pixel(px, py, camera_offset))

    def _render_core(self, surface, camera_offset):
        art = self._art
        if self.state in ("down", "crash"):
            return
        pulse = 0.5 + 0.5 * math.sin(self.time * 3 + 1)
        level = min(len(art["core"]) - 1, int(pulse * 1.5 + self.core_glow * 5))
        glow = art["core"][level]
        core = self.core()
        surface.blit(glow, (int(core.x - camera_offset[0] - glow.get_width() / 2),
                            int(core.y - camera_offset[1] - glow.get_height() / 2)))

    def _render_jets(self, surface, camera_offset):
        """Lila Düsenfeuer - genau da, wo es bei Lord Slimer herauskommt: unten aus dem breiten Fuß der
        Maschine, in der Form seines Feuers (boss_fire1.png / boss_fire2.png), nur lila: heller Kern,
        lila Rand, es flackert, wird beim Steigen länger, und helle Energie-Ringe laufen hinunter.
        Die Greifer an den Armen bleiben leer und offen (wie in Martins Bild)."""
        if self.jets <= 0:
            return  # überhitzt: kein Feuer (nur Rauch, siehe _update_crash)
        scale = self._cfg("SPRITE_SCALE")
        top = self._art_point(NOZZLES[0], NOZZLE_BOTTOM)
        sx, sy = top.x - camera_offset[0], top.y - camera_offset[1]
        glow = self._art["jet_glow"]
        surface.blit(glow, (int(sx - glow.get_width() / 2), int(sy + 2 * scale - glow.get_height() / 2)))
        boost = self.state in ("overload", "roar", "emerge") or (self.state == "fight" and self.velocity.y < -150)
        length = self._render_flame(surface, camera_offset, boost)
        tail = self._art["jet_tail"]  # weiches Leuchten um die Flamme
        for k in (0.3, 0.75):
            surface.blit(tail, (int(sx - tail.get_width() / 2), int(sy + k * length * scale - tail.get_height() / 2)))
        # Energie-Ringe laufen an der Flamme hinunter (futuristisch)
        for k in range(3):
            phase = (self.time * 3.2 + k / 3) % 1.0
            ry = sy + phase * length * scale
            half = (2.5 + 1.5 * phase) * scale
            color = PALE if phase < 0.35 else LIGHT_PURPLE if phase < 0.7 else PURPLE
            surface.fill(color, (int(sx - half), int(ry), int(scale), int(scale)))
            surface.fill(color, (int(sx + half - scale), int(ry), int(scale), int(scale)))

    def _render_flame(self, surface, camera_offset, boost):
        """Lord Slimers Feuer in Lila (Grafik-Pixel von corruptor.png, damit es genau unter den Fuß passt).
        Gibt zurück, wie viele Zeilen lang die Flamme gerade ist."""
        frames = self._art["fire"]
        pixels = frames[int(self.time / config.BOSS_FRAME_TIME) % len(frames)]
        rng = random.random
        bottom = NOZZLE_BOTTOM
        for px, py, kind in pixels:
            if kind == 0:  # Rand (bei Lord Slimer rot)
                color = MAGENTA if py - NOZZLE_BOTTOM < 4 else PURPLE if rng() < 0.7 else DEEP_PURPLE
            elif kind == 1:  # Mitte (orange)
                color = LIGHT_PURPLE if rng() < 0.8 else MAGENTA
            else:  # Kern (gelb)
                color = PALE
            surface.fill(color, self._art_pixel(px, py, camera_offset))
            bottom = max(bottom, py)
        # die Spitze lodert weiter: beim Steigen und Brüllen länger
        extra = (4 if boost else 2) + random.randint(-1, 1)
        tip = [p for p in pixels if p[1] == bottom]
        x = sum(p[0] for p in tip) / len(tip) if tip else NOZZLES[0]
        for k in range(1, extra + 1):
            x += random.choice((-0.5, 0, 0.5))
            if rng() < 0.75:
                color = PURPLE if k <= extra // 2 else DEEP_PURPLE
                surface.fill(color, self._art_pixel(int(round(x)), bottom + k, camera_offset))
        return bottom - NOZZLE_BOTTOM + 1 + extra

    def _render_dying(self, surface, camera_offset):
        art = self._art
        progress = self.state_time / self.DEATH_BREAK
        x = self.position.x - camera_offset[0]
        y = self.position.y - camera_offset[1]
        blink = math.sin(self.state_time * (12 + 45 * progress)) > 0.3
        image = (art["white"] if blink else art["body"])[self.facing_right]
        tilt = math.sin(self.state_time * 17) * (4 + 14 * progress)
        image = pygame.transform.rotate(image, tilt)
        cx, cy = x + self.width / 2, y + self.height / 2
        surface.blit(image, (int(cx - image.get_width() / 2), int(cy - image.get_height() / 2)))
        box = self.get_hitbox().move(-camera_offset[0], -camera_offset[1])
        for _ in range(random.choice((1, 2, 2, 3))):
            a = (random.uniform(box.left, box.right), random.uniform(box.top, box.bottom))
            b = (random.uniform(box.left, box.right), random.uniform(box.top, box.bottom))
            self._draw_bolt(surface, a, b, 8)

    @staticmethod
    def _draw_bolt(surface, a, b, jitter):
        points = [a]
        for k in range(1, 6):
            t = k / 6
            points.append((a[0] + (b[0] - a[0]) * t + random.uniform(-jitter, jitter),
                           a[1] + (b[1] - a[1]) * t + random.uniform(-jitter, jitter)))
        points.append(b)
        pygame.draw.lines(surface, DEEP_PURPLE, False, points, 6)
        pygame.draw.lines(surface, MAGENTA, False, points, 3)
        pygame.draw.lines(surface, PALE, False, points, 1)

    def _render_portals(self, surface, camera_offset):
        for portal in self.portals:
            t = min(1.0, portal["time"] / self.SUMMON_WARN)
            x = int(portal["x"] - camera_offset[0])
            y = int(portal["y"] - camera_offset[1])
            if portal["kind"] is KillerCrystal:  # Tor in der Luft
                r = int(8 + 14 * t)
                pygame.draw.circle(surface, BLACK_PURPLE, (x, y), r)
                pygame.draw.circle(surface, MAGENTA if int(self.time * 12) % 2 else PURPLE, (x, y), r, 3)
            else:  # Tor im Boden
                w, h = int(20 + 36 * t), int(6 + 8 * t)
                rect = pygame.Rect(0, 0, w, h)
                rect.center = (x, y)
                pygame.draw.ellipse(surface, BLACK_PURPLE, rect)
                pygame.draw.ellipse(surface, MAGENTA if int(self.time * 12) % 2 else PURPLE, rect, 3)
            for k in range(4):  # Funken kreisen um das Tor
                angle = self.time * 6 + k * math.pi / 2
                surface.fill(PALE, (int(x + math.cos(angle) * (14 + 12 * t)) - 2,
                                    int(y + math.sin(angle) * (6 + 6 * t)) - 2, 4, 4))

    def render_shots(self, surface, camera_offset):
        """Vor allem anderen: Druckwellen, Laser, Schockwellen, Herzen, Kugeln, Trümmer"""
        ox, oy = camera_offset
        for x, y, age, duration, radius, color in self.rings:
            if age < 0:
                continue
            progress = age / duration
            r = int(radius * (1 - (1 - progress) ** 2))
            width = max(1, int(8 * (1 - progress)))
            if r > width:
                pygame.draw.circle(surface, color, (int(x - ox), int(y - oy)), r, width)
        for x, y, age, duration, radius, color in self.implosions:
            progress = age / duration
            r = int(radius * (1 - progress) ** 1.5)
            width = max(1, int(2 + 5 * progress))
            if r > width:
                pygame.draw.circle(surface, color, (int(x - ox), int(y - oy)), r, width)
        for x, y, age in self.strikes:
            self._draw_bolt(surface, (self.slimer.x - ox, self.slimer.y - oy) if self.slimer else (x - ox, 0),
                            (x - ox, y - oy), 14)
        self._render_lasers(surface, camera_offset)
        self._render_columns(surface, camera_offset)
        self._render_slam_mark(surface, camera_offset)
        for wave in self.waves:
            self._render_wave(surface, wave, camera_offset)
        for heart in self.hearts:
            self._render_heart(surface, heart, camera_offset)
        for shot in self.shots:
            shot.render(surface, camera_offset)
        for piece in self.debris:
            image = pygame.transform.rotate(piece["image"], piece["angle"])
            surface.blit(image, (int(piece["position"].x - ox - image.get_width() / 2),
                                 int(piece["position"].y - oy - image.get_height() / 2)))

    def _render_wave(self, surface, wave, camera_offset):
        """Schockwelle: ein lila Wellenkamm mit weiß glühender Spitze, dahinter eine glühende Spur am
        Boden. Der Kamm sitzt genau auf der Trefferfläche (_wave_rect) - der Schweif hinten ist nur Glut."""
        art = self._art
        right = wave["dir"] > 0
        rect = self._wave_rect(wave).move(-camera_offset[0], -camera_offset[1])
        # glühende Spur am Boden (wird nach hinten dunkler)
        tail = WAVE_BODY * WAVE_PIXEL
        edge = rect.left - tail if right else rect.right + tail  # hier hört der Schweif der Welle auf
        for k, color in enumerate((MAGENTA, PURPLE, DEEP_PURPLE, DARK_PURPLE)):
            length = 14 + k * 4
            x = edge - length if right else edge
            edge = edge - length if right else edge + length
            surface.fill(color, (int(x), rect.bottom - 4, length, 4))
        glow = art["wave_glow"]
        crest = (rect.right - 6, rect.top + 6) if right else (rect.left + 6, rect.top + 6)
        surface.blit(glow, (int(crest[0] - glow.get_width() / 2), int(crest[1] - glow.get_height() / 2)))
        frame = int(self.time * 14 + wave["x"] * 0.02) % len(WAVE_FRAMES)
        hot = wave["age"] < 0.08 or (int(self.time * 30) % 7 == 0)  # blitzt kurz weiß auf
        image = (art["wave_hot"] if hot else art["wave"])[right][frame]
        x = rect.left - WAVE_BODY * WAVE_PIXEL if right else rect.left
        surface.blit(image, (int(x), rect.bottom - image.get_height()))

    def _render_slam_mark(self, surface, camera_offset):
        """SLAM: hier schlägt er gleich auf - ein Ziel am Boden (blinkt, wenn es stehen bleibt)"""
        if self.slam_mark is None or self.move != "slam":
            return
        data = self.move_data
        x = int(data.get("x", self.slam_mark) - camera_offset[0])
        y = int(self.ground_y - camera_offset[1])
        locked = data.get("phase") != "rise"
        color = (PALE if int(self.time * 24) % 2 else MAGENTA) if locked else (MAGENTA if int(self.time * 8) % 2 else PURPLE)
        half = self.get_hitbox().width // 2
        rect = pygame.Rect(x - half, y - 9, 2 * half, 18)
        pygame.draw.ellipse(surface, BLACK_PURPLE, rect.inflate(8, 6))
        pygame.draw.ellipse(surface, color, rect, 4)
        pygame.draw.ellipse(surface, color, rect.inflate(-half, -8), 3)
        for k in range(3):  # Pfeile nach unten
            ay = y - 70 - k * 16 + int((self.time * 90) % 16)
            pygame.draw.polygon(surface, color, [(x - 10, ay), (x + 10, ay), (x, ay + 10)])

    def _render_lasers(self, surface, camera_offset):
        if not self.lasers:
            return
        origin = self.eye()
        a = (origin.x - camera_offset[0], origin.y - camera_offset[1])
        for laser in self.lasers:
            end = self._laser_end(origin, laser["angle"])
            b = (end.x - camera_offset[0], end.y - camera_offset[1])
            if laser["phase"] == "aim":  # dünne flackernde Ziel-Linie
                if int(self.time * 24) % 3:
                    pygame.draw.line(surface, MAGENTA, a, b, 2)
            elif laser["phase"] == "lock":  # blinkt weiß: gleich!
                pygame.draw.line(surface, PALE if int(self.time * 30) % 2 else MAGENTA, a, b, 3)
            else:
                wobble = random.randint(-2, 2)
                for color, width in ((DARK_PURPLE, 26), (DEEP_PURPLE, 20), (PURPLE, 14), (LIGHT_PURPLE, 8), (PALE, 4)):
                    pygame.draw.line(surface, color, a, b, max(1, width + wobble))
                pygame.draw.circle(surface, PALE, (int(b[0]), int(b[1])), 10 + wobble)

    def _render_columns(self, surface, camera_offset):
        ox, oy = camera_offset
        top = -oy  # Oberkante des Levels auf dem Bildschirm
        for column in self.columns:
            x = int(column["x"] - ox)
            if column["time"] < 0:
                continue
            if column["time"] < self.COLUMN_WARN:  # Warnung: flackernde Linie und Glühen am Boden
                if int(self.time * 20) % 2:
                    pygame.draw.line(surface, MAGENTA, (x, top), (x, self.ground_y - oy), 2)
                glow = self._art["eye"][2]
                surface.blit(glow, (x - glow.get_width() // 2, int(self.ground_y - oy - glow.get_height() / 2)))
            else:
                wobble = random.randint(-2, 2)
                for color, width in ((DARK_PURPLE, 26), (DEEP_PURPLE, 20), (PURPLE, 14), (LIGHT_PURPLE, 8), (PALE, 4)):
                    w = max(1, width + wobble)
                    surface.fill(color, (x - w // 2, top, w, int(self.ground_y - oy - top)))

    def _render_heart(self, surface, heart, camera_offset):
        art = self._art
        left = self._cfg("HEART_TIME") - heart["age"]
        if left < 1.5 and int(heart["age"] * 10) % 2:  # verblasst bald: blinkt
            return
        x = heart["pos"].x - camera_offset[0]
        y = heart["pos"].y - camera_offset[1]
        glow = art["heart_glow"]
        surface.blit(glow, (int(x - glow.get_width() / 2), int(y - glow.get_height() / 2)))
        image = art["heart_white"] if math.sin(heart["age"] * 6) > 0.85 else art["heart"]
        surface.blit(image, (int(x - image.get_width() / 2), int(y - image.get_height() / 2)))

    def render_flash(self, surface):
        """Lichtblitz (lila beim Erscheinen, weiß bei der gewaltigen Explosion)"""
        if self.screen_flash <= 0:
            return
        if self._flash_surface is None or self._flash_surface.get_size() != surface.get_size():
            self._flash_surface = pygame.Surface(surface.get_size())
        self._flash_surface.fill(self.flash_color)
        self._flash_surface.set_alpha(int(235 * min(1.0, self.screen_flash / self.flash_time)))
        surface.blit(self._flash_surface, (0, 0))
