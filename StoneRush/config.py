"""
Game constants and configuration
Ported from Constants.java
"""
import sys

# Läuft das Spiel im Browser (Web-Version, gebaut mit build_web.py / pygbag)?
IS_WEB = sys.platform == "emscripten"

# Musik im Browser: so viele Samples mischt das Spiel auf einmal (bei 48 kHz ca. 170 ms).
# Im Browser läuft das Mischen zwischen den Bildern - mit dem Standardwert (512 = 11 ms) kommt
# es auf dem Handy oft zu spät, dann knackt die Musik. Mit einem großen Puffer klingt sie glatt.
# (Es gibt nur Musik, keine Sound-Effekte - die kleine Verzögerung beim Start hört man nicht.)
WEB_AUDIO_BUFFER = 8192

# Window settings
WINDOW_WIDTH = 800
WINDOW_HEIGHT = 600
GAME_TITLE = "StoneRush"
TARGET_FPS = 60
MAX_DELTA = 1.0 / 30.0  # Größter Zeitschritt pro Frame (verhindert Durchfallen nach Lade-Rucklern)

# World settings
GRAVITY = 800.0  # Positive in Pygame (y increases downward)
PIXELS_PER_METER = 32.0

# Player settings
PLAYER_SIZE = 32.0  # Smaller sprites (32x32 pixels)
PLAYER_SPEED = 200.0
PLAYER_JUMP_VELOCITY = -400.0  # Negative in Pygame (y=0 at top, jumping goes up)
PLAYER_RAM_SPEED = 500.0
PLAYER_RAM_DURATION = 0.3
PLAYER_MAX_LIVES = 3

# Enemy settings (Schleim)
ENEMY_SIZE = 32.0  # Größe ohne Sprite; wird auch für die Spawn-Höhe benutzt
ENEMY_SPRITE_SCALE = 2  # 16x16-Pixel-Grafik -> 32x32 (passt zur Blockgröße)
ENEMY_CHASE_SPEED = 120.0  # px/s (Spieler: 200 px/s -> man kann weglaufen)
ENEMY_JUMP_VELOCITY = -540.0  # ca. 180 px hoch (Spieler springt ca. 100 px)
ENEMY_CHASE_RANGE = 450.0  # horizontaler Abstand, ab dem die Verfolgung startet
ENEMY_CHASE_RANGE_Y = 320.0  # vertikaler Abstand, ab dem die Verfolgung startet
ENEMY_LOSE_RANGE = 800.0  # ab diesem Abstand gibt der Schleim auf
ENEMY_BRAIN = True  # Schleime suchen sich einen Weg über schwere Hindernisse (systems/slime_brain.py)
ENEMY_SWIM_COOLDOWN = 0.45  # s zwischen zwei Schwimmzügen eines Schleims (im Wasser: halbe Geschwindigkeit)
ENEMY_PARTICLE_COLORS = [(255, 0, 85), (196, 0, 65), (153, 0, 48)]  # Farben aus enemy.png

# Wasser (Editor: Wasser / Verdächtiges Wasser) - ohne Hitbox, macht den Stein langsamer
WATER_ALPHA = 150  # 0 = unsichtbar, 255 = gar nicht durchsichtig
WATER_SPEED_FACTOR = 0.5  # Laufen und Rammen im Wasser: halb so schnell
WATER_GRAVITY_FACTOR = 0.4  # im Wasser sinkt man langsamer ...
WATER_MAX_SINK_SPEED = 110.0  # ... und höchstens so schnell (px/s)
WATER_SWIM_VELOCITY = -270.0  # Sprungtaste im Wasser: Schwimmzug nach oben (geht auch ohne Boden)
WATER_SWIM_COOLDOWN = 0.35  # s zwischen zwei Schwimmzügen

# Verdächtiger Lotus (springt aus verdächtigem Wasser, fliegt durch alle Blöcke)
LOTUS_TRIGGER_RANGE_X = 150.0  # px: so nah muss der Stein (waagrecht) sein, damit er springt
LOTUS_TRIGGER_RANGE_Y = 380.0  # px: und höchstens so weit darüber/darunter
LOTUS_MIN_JUMP = 288.0  # px: so hoch springt er mindestens (9 Blöcke) ...
LOTUS_MAX_JUMP = 480.0  # ... und höchstens (15 Blöcke)
LOTUS_JUMP_ABOVE_PLAYER = 96.0  # px: er zielt so weit über den Stein hinaus (3 Blöcke)
LOTUS_COOLDOWN = 1.2  # s: so lange bleibt er nach dem Untertauchen unten

# Waldwächter (entities/forest_guard.py): fliegt dem Stein hinterher, verliert dabei Blätter
GUARD_FRAME_TIME = 0.14  # s: so schnell wechseln die beiden Bilder im Schweben (Flügelschlag, beim Fliegen schneller)
GUARD_WAKE_RANGE = 380.0  # px: so nah (waagrecht) muss der Stein kommen, damit er losfliegt ...
GUARD_WAKE_RANGE_Y = 300.0  # px: ... und höchstens so weit darüber/darunter
GUARD_LOSE_RANGE = 750.0  # px: ist der Stein so weit weg, fliegt er zurück an seinen Platz
GUARD_SPEED = 125.0  # px/s beim Verfolgen (Stein: 200 px/s -> man kann wegrennen)
GUARD_HOVER_ABOVE = 3  # Blöcke: so hoch über dem Stein schwebt er, bevor er herabstößt
GUARD_DIVE_WAIT = (1.0, 2.0)  # s: so lange (zufällig) schwebt er über dem Stein, dann stößt er herab
GUARD_DIVE_SPEED = 270.0  # px/s beim Herabstoßen

# Boss (entities/boss.py): ein Schleim in einer fliegenden Maschine, ersetzt im Level das Ziel
BOSS_SPRITE_SCALE = 3  # 64x64-Pixel-Grafik -> dreimal so groß (sichtbar ca. 90 x 120 px)
BOSS_HITS = 10  # so oft muss man ihn rammen (nur ohne Schutzblase)
BOSS_FRAME_TIME = 0.07  # s: so schnell wechseln die beiden Bilder (das Feuer flackert)
BOSS_ACTIVATE_RANGE = 520.0  # px: so nah muss der Stein kommen, damit der Kampf beginnt
BOSS_SPEED = 150.0  # px/s: so schnell fliegt er
BOSS_HOVER_ABOVE = 270.0  # px: so hoch über dem Stein fliegt er beim Schießen
BOSS_SHIELD_TIME = 5.0  # s: so lange greift er mit Schutzblase an ...
BOSS_OPEN_TIME = 3.0  # s: ... und so lange ist er danach ohne Blase unten (jetzt rammen!)
BOSS_LOW_DISTANCE = 170.0  # px: so weit neben dem Stein kommt er dann herunter
BOSS_SHOT_INTERVAL = 0.8  # s zwischen zwei Schüssen (wird schneller, je weniger Leben er hat)
BOSS_SHOT_SPEED = 280.0  # px/s: so schnell fliegen seine Kugeln (schneller als der Stein läuft: 200)
BOSS_SHOT_LEAD = 1.0  # zielt dahin, wo der Stein gleich ist (0 = wo er gerade ist, 1 = genau dorthin, wo er beim Weiterlaufen ist)
BOSS_MAX_SLIMES = 3  # so viele seiner Schleime gibt es höchstens gleichzeitig
BOSS_SLIMES_PER_ATTACK = 1  # so viele Schleime wirft er pro Angriff ab (ab halber Kraft einen mehr)

# Wild Empress (entities/wild_empress.py): Boss von Welt 2, eine große Waldwächterin mit Krone.
# Sie kämpft im selben Takt wie Lord Slimer (oben im Blätterwirbel angreifen, dann unten rammbar).
EMPRESS_SPRITE_SCALE = 4  # 34x33-Pixel-Grafik -> viermal so groß (Körper ca. 70 x 110 px)
EMPRESS_HITS = 10  # so oft muss man sie rammen (nur ohne Blätterwirbel)
EMPRESS_FRAME_TIME = 0.16  # s: Flügelschlag (zwischen den beiden Bildern wechseln)
EMPRESS_ACTIVATE_RANGE = 520.0  # px: so nah muss der Stein kommen, damit der Kampf beginnt
EMPRESS_SPEED = 140.0  # px/s: so schnell fliegt sie
EMPRESS_HOVER_ABOVE = 250.0  # px: so hoch über dem Stein schwebt sie beim Angreifen
EMPRESS_SHIELD_TIME = 6.0  # s: so lange greift sie im Blätterwirbel an ...
EMPRESS_OPEN_TIME = 3.0  # s: ... und so lange ist sie danach erschöpft unten (jetzt rammen!)
EMPRESS_LOW_DISTANCE = 170.0  # px: so weit neben dem Stein kommt sie dann herunter
EMPRESS_SHOT_INTERVAL = 1.0  # s zwischen zwei Blatt-Salven (wird schneller, je weniger Leben sie hat)
EMPRESS_SHOT_SPEED = 250.0  # px/s: so schnell fliegen ihre scharfen Blätter
EMPRESS_SHOT_LEAD = 0.8  # zielt dahin, wo der Stein gleich ist (wie BOSS_SHOT_LEAD)
EMPRESS_MAX_GUARDS = 3  # so viele ihrer Waldwächter gibt es höchstens gleichzeitig
EMPRESS_GUARDS_PER_ATTACK = 1  # so viele Wächter ruft sie pro Angriff (ab halber Kraft einen mehr)

# Block settings
BLOCK_SIZE = 32.0

# Level settings
LEVEL_WIDTH_BLOCKS = 100
LEVEL_HEIGHT_BLOCKS = 20
# Welten (Biome) mit eigenem Hintergrund und eigenen Blöcken, je 10 Level (siehe world/biome.py):
# Welt 1 = Level 1-10 (Steinberge, am Ende der Boss), Welt 2 = Level 11-20 (Wald)
LEVELS_PER_WORLD = 10
WORLD_COUNT = 2
LEVEL_COUNT = LEVELS_PER_WORLD * WORLD_COUNT

# Colors (RGB format, 0-255)
# Converted from LibGDX Color (0.0-1.0) by multiplying by 255
COLOR_PLAYER = (128, 128, 128)  # Gray
COLOR_GROUND = (153, 102, 51)  # Brown (0.6, 0.4, 0.2)
COLOR_CRACKED_BLOCK = (127, 76, 25)  # Darker brown (0.5, 0.3, 0.1)
COLOR_ENEMY = (255, 0, 0)  # Red
COLOR_GOAL = (0, 255, 0)  # Green
# Licht-Effekte (Lichtstrahlen, Vignette, Schatten, Portal-Leuchten) - siehe systems/effects.py
EFFECTS = True

# Ziel = animiertes Portal (assets/portal.png, erzeugt mit make_portal.py):
# ein Streifen aus gleich großen Bildern nebeneinander
PORTAL_FRAME_WIDTH = 28
PORTAL_FPS = 12
COLOR_SKY = (135, 206, 235)  # Sky blue (0.53, 0.81, 0.92)
COLOR_BLACK = (0, 0, 0)
COLOR_WHITE = (255, 255, 255)
COLOR_DARK_GRAY = (64, 64, 64)
