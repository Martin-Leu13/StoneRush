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
GAME_TITLE = "Rock Rush"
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
# Gegner, die so weit außerhalb des Bildes sind und gerade nichts tun (Schleim hüpft nur auf der Stelle,
# Waldwächter schwebt an seinem Platz), schlafen: Sie werden nicht berechnet, bis man näher kommt.
# Das sieht man nicht, spart aber viel Zeit (Handy!). Muss größer sein als ENEMY_CHASE_RANGE.
ENEMY_SLEEP_MARGIN = 450.0
ENEMY_BRAIN = True  # Schleime suchen sich einen Weg über schwere Hindernisse (systems/slime_brain.py)
ENEMY_SWIM_COOLDOWN = 0.45  # s zwischen zwei Schwimmzügen eines Schleims (im Wasser: halbe Geschwindigkeit)
ENEMY_PARTICLE_COLORS = [(255, 0, 85), (196, 0, 65), (153, 0, 48)]  # Farben aus enemy.png

# Wüstenschleim (Editor: Taste U) - wie der Schleim, aber trifft er dich, steht der Bildschirm
# DIZZY_TIME Sekunden lang schief: zufällig nach links oder rechts gedreht, leicht schräg bis kopfüber
DESERT_SLIME_PARTICLE_COLORS = [(0, 51, 255), (0, 43, 220), (255, 242, 0), (191, 181, 0)]  # aus desert_slime.png
DIZZY_TIME = 5.0  # Sekunden
DIZZY_MIN_ANGLE = 20.0  # Grad: leicht schräg ...
DIZZY_MAX_ANGLE = 180.0  # ... bis kopfüber

# Wasser (Editor: Wasser / Verdächtiges Wasser) - ohne Hitbox, macht den Stein langsamer
WATER_ALPHA = 150  # 0 = unsichtbar, 255 = gar nicht durchsichtig
WATER_SPEED_FACTOR = 0.5  # Laufen und Rammen im Wasser: halb so schnell
WATER_GRAVITY_FACTOR = 0.4  # im Wasser sinkt man langsamer ...
WATER_MAX_SINK_SPEED = 110.0  # ... und höchstens so schnell (px/s)
WATER_SWIM_VELOCITY = -270.0  # Sprungtaste im Wasser: Schwimmzug nach oben (geht auch ohne Boden)
WATER_SWIM_COOLDOWN = 0.35  # s zwischen zwei Schwimmzügen
# Raumstation (Welt 6): Dort ist die Physik überall wie im Wasser - langsamer laufen, schwache
# Schwerkraft, langsam fallen. Schwimmen (Sprung in der Luft) geht aber nur im echten Wasser.
# Ein Sprung ist so hoch wie sonst (100 px), dauert aber länger.
SPACE_JUMP_VELOCITY = PLAYER_JUMP_VELOCITY * WATER_GRAVITY_FACTOR ** 0.5
# Echtes Wasser bremst dort noch einmal: Laufen, Schwimmzüge und Sinken x 0.6
# (systems/physics_system.py: speed_factor). Die Schleime sind in der Raumstation überall halb so
# schnell (ihre Zeit läuft langsamer, screens/game_screen.py) - im Wasser kommt das Wasser dazu.
SPACE_WATER_FACTOR = 0.6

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

# Killer Crystal (entities/killer_crystal.py): zeigt immer mit der Spitze auf den Stein, verfolgt ihn
# schlau (sagt voraus, wohin er läuft, kesselt ihn mit anderen ein, weicht Dashs aus) und stößt zu
CRYSTAL_WAKE_RANGE = 420.0  # px: so nah (waagrecht) muss der Stein kommen, damit er losfliegt ...
CRYSTAL_WAKE_RANGE_Y = 320.0  # px: ... und höchstens so weit darüber/darunter
CRYSTAL_LOSE_RANGE = 800.0  # px: ist der Stein so weit weg, fliegt er zurück an seinen Platz
CRYSTAL_SPEED = 165.0  # px/s beim Verfolgen (Stein: 200 px/s, Waldwächter: 125)
CRYSTAL_STRIKE_RANGE = 140.0  # px: aus so viel Abstand stößt er zu (gut 4 Blöcke)
CRYSTAL_LUNGE_SPEED = 420.0  # px/s beim Zustoßen
CRYSTAL_LEAD = 0.9  # wie sehr er vorhersagt, wohin der Stein läuft (0 = gar nicht)
CRYSTAL_DODGE_RANGE = 160.0  # px: so nah muss ein Dash kommen, dann weicht er aus (5 Blöcke) ...
CRYSTAL_DODGE_COOLDOWN = 2.5  # s: ... und danach so lange nicht mehr

# Gleitstein (entities/sliding_block.py): gleitet in eine Richtung, bis er auf etwas Festes stößt,
# dann langsam zurück an seinen Platz - zerbricht rissige Blöcke, schiebt und zerquetscht Schleime
SLIDER_WAKE_RANGE = 700.0  # px: so nah (waagrecht) muss der Stein einmal kommen, dann gleitet er immer
SLIDER_SPEED = 260.0  # px/s beim Hingleiten (Stein: 200 px/s)
SLIDER_ACCELERATION = 1000.0  # px/s²: so schnell kommt er in Fahrt
SLIDER_RETURN_SPEED = 90.0  # px/s zurück an seinen Platz
SLIDER_BUMP_TIME = 0.45  # s: so lange wackelt er nach dem Aufprall, bevor er zurückgleitet
SLIDER_WAIT_TIME = 0.9  # s: so lange wartet er an seinem Platz, bevor er wieder losgleitet
# Alpha-Gleitstein (entities/sliding_block.py: AlphaSlidingBlock): kann alles wie der Gleitstein, ist aber
# schneller - und gleitet erst los, wenn er den Stein sieht (vor sich in seiner Bahn oder knapp daneben,
# nichts dazwischen)
ALPHA_SLIDER_SPEED = 430.0  # px/s beim Hingleiten (Gleitstein: 260)
ALPHA_SLIDER_ACCELERATION = 2400.0  # px/s²: so schnell kommt er in Fahrt (Gleitstein: 1000)
ALPHA_SLIDER_RETURN_SPEED = 160.0  # px/s zurück an seinen Platz (Gleitstein: 90)
ALPHA_SLIDER_BUMP_TIME = 0.3  # s: so lange wackelt er nach dem Aufprall (Gleitstein: 0.45)
ALPHA_SLIDER_REACTION = 0.2  # s: sieht er den Stein, zittert er so lange - dann schießt er los
ALPHA_SLIDER_REST = 0.4  # s: zurück an seinem Platz ruht er so lange, dann lauert er wieder
ALPHA_SLIDER_SIGHT = 700.0  # px: so weit sieht er
ALPHA_SLIDER_SIDE_SIGHT = 2  # Felder: so weit neben seiner Bahn sieht er den Stein auch noch

# Boss (entities/boss.py): ein Schleim in einer fliegenden Maschine, ersetzt im Level das Ziel
BOSS_SPRITE_SCALE = 3  # 64x64-Pixel-Grafik -> dreimal so groß (sichtbar ca. 90 x 120 px)
BOSS_HITS = 10  # so oft muss man ihn rammen (nur ohne Schutzblase)
BOSS_FRAME_TIME = 0.07  # s: so schnell wechseln die beiden Bilder (das Feuer flackert)
BOSS_ACTIVATE_RANGE = 520.0  # px: so nah muss der Stein kommen, damit der Kampf beginnt
BOSS_SPEED = 150.0  # px/s: so schnell fliegt er
BOSS_HOVER_ABOVE = 270.0  # px: so hoch über dem Stein fliegt er beim Schießen
BOSS_SHIELD_TIME = 5.5  # s: so lange greift er mit Schutzblase an ...
BOSS_OPEN_TIME = 2.5  # s: ... und so lange ist er danach ohne Blase unten (jetzt rammen!)
BOSS_LOW_DISTANCE = 170.0  # px: so weit neben dem Stein kommt er dann herunter
BOSS_SHOT_INTERVAL = 0.65  # s zwischen zwei Schüssen (wird schneller, je weniger Leben er hat)
BOSS_SHOT_SPEED = 310.0  # px/s: so schnell fliegen seine Kugeln (schneller als der Stein läuft: 200)
BOSS_SHOT_LEAD = 1.0  # zielt dahin, wo der Stein gleich ist (0 = wo er gerade ist, 1 = genau dorthin, wo er beim Weiterlaufen ist)
BOSS_MAX_SLIMES = 4  # so viele seiner Schleime gibt es höchstens gleichzeitig
BOSS_SLIMES_PER_ATTACK = 1  # so viele Schleime wirft er pro Angriff ab (ab halber Kraft einen mehr)

# Wild Empress (entities/wild_empress.py): Boss von Welt 2, eine große Waldwächterin mit Krone.
# Sie kämpft im selben Takt wie Lord Slimer (oben im Blätterwirbel angreifen, dann unten rammbar).
EMPRESS_SPRITE_SCALE = 4  # 34x33-Pixel-Grafik -> viermal so groß (Körper ca. 70 x 110 px)
EMPRESS_HITS = 8  # so oft muss man sie rammen (nur ohne Blätterwirbel)
EMPRESS_FRAME_TIME = 0.16  # s: Flügelschlag (zwischen den beiden Bildern wechseln)
EMPRESS_ACTIVATE_RANGE = 520.0  # px: so nah muss der Stein kommen, damit der Kampf beginnt
EMPRESS_SPEED = 140.0  # px/s: so schnell fliegt sie
EMPRESS_HOVER_ABOVE = 250.0  # px: so hoch über dem Stein schwebt sie beim Angreifen
EMPRESS_SHIELD_TIME = 5.0  # s: so lange greift sie im Blätterwirbel an ...
EMPRESS_OPEN_TIME = 3.8  # s: ... und so lange ist sie danach erschöpft unten (jetzt rammen!)
EMPRESS_LOW_DISTANCE = 170.0  # px: so weit neben dem Stein kommt sie dann herunter
EMPRESS_SHOT_INTERVAL = 1.3  # s zwischen zwei Blatt-Salven (wird schneller, je weniger Leben sie hat)
EMPRESS_SHOT_SPEED = 220.0  # px/s: so schnell fliegen ihre scharfen Blätter
EMPRESS_SHOT_LEAD = 0.6  # zielt dahin, wo der Stein gleich ist (wie BOSS_SHOT_LEAD)
EMPRESS_MAX_GUARDS = 2  # so viele ihrer Waldwächter gibt es höchstens gleichzeitig
EMPRESS_GUARDS_PER_ATTACK = 1  # so viele Wächter ruft sie pro Angriff (ab halber Kraft einen mehr)

# Wall Demon (Boss von Welt 3, entities/wall_demon.py) - wie bei Lord Slimer
DEMON_SPRITE_SCALE = 32 / 14  # 56x56-Pixel-Grafik -> 4 x 4 Blöcke (so groß wie 16 Gleitsteine)
DEMON_HITS = 10  # so oft muss man ihn rammen (nur ohne Schutzfeld)
DEMON_FRAME_TIME = 0.2  # (er hat nur ein Bild - die Pupille bewegt sich von selbst)
DEMON_ACTIVATE_RANGE = 520.0  # px: so nah muss der Stein kommen, damit der Kampf beginnt
DEMON_SPEED = 120.0  # px/s: so schnell schwebt er
DEMON_HOVER_ABOVE = 290.0  # px: so hoch über dem Stein schwebt er beim Angreifen
DEMON_SHIELD_TIME = 6.5  # s: so lange greift er mit Schutzfeld an ...
DEMON_OPEN_TIME = 3.0  # s: ... und so lange ist er danach ohne Schutzfeld unten (jetzt rammen!)
DEMON_LOW_DISTANCE = 190.0  # px: so weit neben dem Stein kommt er dann herunter
DEMON_LASER_INTERVAL = 1.8  # s zwischen zwei Laserstrahlen (wird schneller, je weniger Leben er hat)
DEMON_LASER_CHARGE = 0.8  # s zielt er (dünner Strahl, folgt dem Stein) ...
DEMON_LASER_LOCK = 0.3  # ... die letzten so vielen s davon zielt er nicht mehr nach (jetzt ausweichen!)
DEMON_LASER_TIME = 0.35  # s: so lange brennt der Laserstrahl
DEMON_SHOT_INTERVAL = 1.2  # s zwischen zwei blauen Laserkugeln (wird schneller, je weniger Leben er hat)
DEMON_SHOT_SPEED = 270.0  # px/s: so schnell fliegen seine Laserkugeln
DEMON_SHOT_LEAD = 0.8  # zielt dahin, wo der Stein gleich ist (wie BOSS_SHOT_LEAD)
DEMON_RAIN_AT = (1.6, 4.2)  # s nach Beginn des Angriffs: Gleitsteinregen (zweimal - erst nach einem Laserstrahl)
DEMON_RAIN_BLOCKS = 5  # so viele Gleitsteine fallen pro Regen (ab halber Kraft zwei mehr)
DEMON_RAIN_SPREAD = 7  # Spalten: so weit links und rechts vom Stein können sie fallen
DEMON_RAIN_WARN = 0.9  # s vorher leuchtet unten auf, wo sie landen
DEMON_RAIN_GAP = 0.15  # s zwischen zwei Gleitsteinen
DEMON_RAIN_GRAVITY = 1500.0  # px/s²: so schnell werden sie beim Fallen schneller ...
DEMON_RAIN_SPEED = 720.0  # px/s: ... höchstens so schnell
DEMON_RAIN_RISE_SPEED = 650.0  # px/s: so schnell fliegen sie danach zum Himmel

# Mumien-Sphere (Boss von Welt 4, entities/mummified_sphere.py) - wie beim Wall Demon
SPHERE_SPRITE_SCALE = 3  # 44x46 Grafik-Pixel (ohne den roten Rand) -> 132 x 138 px
SPHERE_HITS = 10  # so oft muss man sie rammen (nur ohne Schutzfeld)
SPHERE_FRAME_TIME = 0.2  # (sie hat nur ein Bild - die Pupillen bewegen sich von selbst)
SPHERE_ACTIVATE_RANGE = 520.0  # px: so nah muss der Stein kommen, damit der Kampf beginnt
SPHERE_SPEED = 140.0  # px/s: so schnell schwebt sie
SPHERE_HOVER_ABOVE = 270.0  # px: so hoch über dem Stein schwebt sie beim Angreifen
SPHERE_SHIELD_TIME = 7.5  # s: so lange greift sie mit Schutzfeld an ...
SPHERE_OPEN_TIME = 3.0  # s: ... und so lange ist sie danach ohne Schutzfeld unten (jetzt rammen!)
SPHERE_LOW_DISTANCE = 190.0  # px: so weit neben dem Stein kommt sie dann herunter
SPHERE_SHOT_INTERVAL = 1.9  # s zwischen zwei Salven aus den drei Pupillen (schneller, je weniger Leben)
SPHERE_SHOT_CHARGE = 0.45  # s: so lange leuchtet eine Pupille auf, bevor ihr Blitzring kommt
SPHERE_SHOT_GAP = 0.22  # s zwischen den Blitzringen einer Salve (eine Pupille nach der anderen)
SPHERE_SHOT_SPEED = 230.0  # px/s: so schnell fliegen die Blitzringe
SPHERE_SHOT_LEAD = 0.7  # zielt dahin, wo der Stein gleich ist (wie BOSS_SHOT_LEAD)
SPHERE_SUMMON_AT = 1.8  # s nach Beginn des Angriffs beschwört sie Wüstenschleime ...
SPHERE_SUMMON_SLIMES = 2  # ... so viele (ab halber Kraft einen mehr) ...
SPHERE_MAX_SLIMES = 4  # ... aber nie mehr als so viele gleichzeitig
SPHERE_SUMMON_WARN = 0.9  # s leuchtet der Zauberkreis im Sand, dann springt der Schleim heraus
SPHERE_RAIN_AT = 4.4  # s nach Beginn des Angriffs: Alpha-Gleitsteinregen
SPHERE_RAIN_BLOCKS = 4  # so viele Alpha-Gleitsteine pro Regen (ab halber Kraft zwei mehr)
SPHERE_RAIN_SPREAD = 7  # Spalten: so weit links und rechts vom Stein können sie fallen
SPHERE_RAIN_WARN = 0.9  # s vorher blinkt unten (lila), wo sie landen
SPHERE_RAIN_GAP = 0.15  # s zwischen zwei Alpha-Gleitsteinen
SPHERE_RAIN_GRAVITY = 1800.0  # px/s²: so schnell werden sie beim Fallen schneller ...
SPHERE_RAIN_SPEED = 820.0  # px/s: ... höchstens so schnell
SPHERE_RAIN_RISE_SPEED = 650.0  # px/s: so schnell fliegen sie danach zum Himmel
SPHERE_RAIN_LURK = 0.6  # s: so lange schauen sie nach dem Aufprall links und rechts nach dem Stein ...
SPHERE_RAIN_REACTION = 0.3  # ... sehen sie ihn, zittern sie so lange und schießen dann zu ihm hin
SPHERE_RAIN_SIGHT = 224.0  # px: so weit sehen sie dabei (7 Blöcke)
SPHERE_RAIN_DASH = 288.0  # px: so weit schießen sie höchstens (9 Blöcke) - dann bremsen sie und gleiten zurück

# Super Crystal (Boss von Welt 5, entities/super_crystal.py) - im selben Takt wie die Mumien-Sphere
SUPER_CRYSTAL_SPRITE_SCALE = 3  # 28x41 Grafik-Pixel -> 84 x 123 px
SUPER_CRYSTAL_HITS = 10  # so oft muss man ihn rammen (nur ohne Schutzfeld)
SUPER_CRYSTAL_FRAME_TIME = 0.2  # (er hat nur ein Bild - er glänzt von selbst)
SUPER_CRYSTAL_ACTIVATE_RANGE = 520.0  # px: so nah muss der Stein kommen, damit der Kampf beginnt
SUPER_CRYSTAL_SPEED = 145.0  # px/s: so schnell schwebt er
SUPER_CRYSTAL_HOVER_ABOVE = 260.0  # px: so hoch über dem Stein schwebt er beim Angreifen
SUPER_CRYSTAL_SHIELD_TIME = 7.5  # s: so lange greift er mit Schutzfeld an ...
SUPER_CRYSTAL_OPEN_TIME = 3.0  # s: ... und so lange ist er danach ohne Schutzfeld unten (jetzt rammen!)
SUPER_CRYSTAL_LOW_DISTANCE = 190.0  # px: so weit neben dem Stein kommt er dann herunter
SUPER_CRYSTAL_SHOT_INTERVAL = 1.8  # s zwischen zwei Fächern aus Kristallsplittern (schneller, je weniger Leben)
SUPER_CRYSTAL_SHOT_CHARGE = 0.5  # s: so lange leuchtet sein Herz auf, bevor der Fächer kommt
SUPER_CRYSTAL_SHOT_SPEED = 250.0  # px/s: so schnell fliegen die Splitter
SUPER_CRYSTAL_SHOT_LEAD = 0.7  # zielt dahin, wo der Stein gleich ist (wie BOSS_SHOT_LEAD)
SUPER_CRYSTAL_SUMMON_AT = 1.6  # s nach Beginn des Angriffs beschwört er Killer Crystals ...
SUPER_CRYSTAL_SUMMON_CRYSTALS = 2  # ... so viele (ab halber Kraft einen mehr) ...
SUPER_CRYSTAL_MAX_CRYSTALS = 3  # ... aber nie mehr als so viele gleichzeitig
SUPER_CRYSTAL_SUMMON_WARN = 0.9  # s funkelt das Kristall-Tor, dann fliegt der Killer Crystal heraus
SUPER_CRYSTAL_NOVA_AT = 4.6  # s nach Beginn des Angriffs: Kristall-Stern (Splitter in alle Richtungen)
SUPER_CRYSTAL_NOVA_WARN = 0.7  # s funkelt er vorher hell auf
SUPER_CRYSTAL_NOVA_SHOTS = 8  # so viele Splitter (ab halber Kraft vier mehr)
SUPER_CRYSTAL_NOVA_SPEED = 170.0  # px/s: langsamer als die Fächer

# Shooter (entities/shooter.py): unzerstörbares Geschütz, schießt Lord Slimers rote Laserkugeln
SHOOTER_RANGE = 420.0  # px: so nah muss der Stein sein (und kein Block dazwischen), damit er schießt
SHOOTER_CHARGE_TIME = 0.6  # s: so lange glüht die Linse auf, bevor die Kugel losfliegt
SHOOTER_SHOT_INTERVAL = 1.5  # s Pause nach jedem Schuss
SHOOTER_SHOT_SPEED = 240.0  # px/s: so schnell fliegen seine Kugeln (Lord Slimers: 310)
SHOOTER_SHOT_LEAD = 0.5  # zielt etwas dahin, wo der Stein gleich ist (wie BOSS_SHOT_LEAD)

# SLIMERS MINION (entities/slimer_minion.py): Lord Slimers kleiner Helfer in einer fliegenden Untertasse
MINION_SPRITE_SCALE = 2  # minion1.png / minion2.png (28 x 28 Pixel) -> doppelt so groß (Pixel wie die Schleime)
MINION_FRAME_TIME = 0.07  # s: so schnell wechseln die beiden Bilder (das Feuer flackert - wie bei Lord Slimer)
MINION_WAKE_RANGE = 420.0  # px: so nah (waagrecht) muss der Stein kommen, damit er losfliegt ...
MINION_WAKE_RANGE_Y = 320.0  # px: ... und höchstens so weit darüber/darunter
MINION_LOSE_RANGE = 800.0  # px: ist der Stein so weit weg, fliegt er zurück an seinen Platz
MINION_SPEED = 115.0  # px/s: so schnell kommt er auf den Stein zu (Stein: 200 - man kann wegrennen)
MINION_KEEP_DISTANCE = (90.0, 150.0)  # px: so nah kommt er heran (zufällig dazwischen), dann schießt er von dort
MINION_HOVER_ABOVE = 1.5  # Blöcke: so hoch über dem Stein schwebt er dabei
MINION_RANGE = 400.0  # px: so nah muss der Stein sein (und keine Wand dazwischen), damit er schießt
MINION_CHARGE_TIME = 0.5  # s: so lange glüht er rot auf, bevor die Kugel losfliegt
MINION_SHOT_INTERVAL = (1.6, 2.6)  # s Pause nach jedem Schuss (zufällig dazwischen)
MINION_SHOT_SPEED = 220.0  # px/s: seine roten Kugeln (Lord Slimers: 310, Shooter: 240)
MINION_SHOT_LEAD = 0.4  # zielt etwas dahin, wo der Stein gleich ist

# THE CORRUPTOR (entities/corruptor.py): der Endboss in Welt 7 (Level 61 "FINAL")
CORRUPTOR_SPRITE_SCALE = 4  # corruptor.png (30 x 31 Pixel) -> viermal so groß
CORRUPTOR_HITS = 25  # Leben (Schaden nur, solange THE CUBE draußen ist - höchstens CORRUPTOR_COMBO Treffer am Stück)
CORRUPTOR_FURIOUS_AT = 15  # bei so vielen Leben wird er WÜTEND (Stufe 2: "THE CORRUPTOR IS FURIOUS") ...
CORRUPTOR_BERSERK_AT = 5  # ... und bei so vielen AGGRESSIV (Stufe 3: "THE CORRUPTOR GOES BERSERK") - gleich beim
#                           Treffer: er holt sich THE CUBE sofort zurück und brüllt
CORRUPTOR_CUBE_RANGE = 230.0  # px: kommt der Stein THE CUBE so nah, kommt Lord Slimer
CORRUPTOR_SPEED = 290.0  # px/s: so schnell fliegt er
CORRUPTOR_HOVER_ABOVE = 240.0  # px: so hoch über dem Boden schwebt er beim Angreifen
CORRUPTOR_SHOT_SPEED = 265.0  # px/s: seine lila Kugeln
CORRUPTOR_SHOT_LEAD = 0.5  # zielt etwas dahin, wo der Stein gleich ist (wie BOSS_SHOT_LEAD)
CORRUPTOR_MOVES_PER_ROUND = 5  # so viele Angriffe (Stufe 3: einer mehr), dann die Überladung (danach liegt er überhitzt am Boden)
CORRUPTOR_DOWN_TIME = 3.4  # s liegt er überhitzt am Boden (in Stufe 3 etwas kürzer) ...
CORRUPTOR_CUBE_KNOCKS = 3  # ... so oft rammen, dann fliegt THE CUBE (seine Rüstung) aus seiner Brust ...
CORRUPTOR_CHASE_TIME = 7.0  # ... so lange jagt er THE CUBE höchstens hinterher (dann holt er ihn mit dem Strahl) ...
CORRUPTOR_CHASE_SPEED = 150.0  # ... so schnell (px/s, ohne THE CUBE ist er langsam) ...
CORRUPTOR_COMBO = 5  # ... und höchstens so viele Treffer gibt es, solange THE CUBE draußen ist
CORRUPTOR_MAX_SLIMES = 3  # so viele beschworene Schleime gleichzeitig
CORRUPTOR_MAX_CRYSTALS = 2  # so viele beschworene Killer Crystals gleichzeitig
CORRUPTOR_MAX_MINIONS = 2  # so viele beschworene SLIMERS MINIONS gleichzeitig
CORRUPTOR_MAX_SUMMONS = 4  # ... und so viele beschworene Gegner gibt es höchstens zusammen
CORRUPTOR_GRAVITY_TIME = 4.0  # s: so lange hat er die Schwerkraft im Griff
CORRUPTOR_HEART_INTERVAL = 17.0  # s: so oft kommt ein lila Herz (nur, wenn dem Stein ein Herz fehlt) ...
CORRUPTOR_HEART_TIME = 8.0  # ... und so lange bleibt es, bis es verblasst
CORRUPTOR_WAVE_SPEED = 400.0  # px/s: die Schockwelle am Boden, wenn er wieder aufsteht (drüberspringen!)

# Block settings
BLOCK_SIZE = 32.0

# Level settings
LEVEL_WIDTH_BLOCKS = 100
LEVEL_HEIGHT_BLOCKS = 20
# Welten (Biome) mit eigenem Hintergrund und eigenen Blöcken, je 10 Level (siehe world/biome.py):
# Welt 1 = Level 1-10 (Steinberge, am Ende der Boss), Welt 2 = Level 11-20 (Wald),
# Welt 3 = Level 21-30 (Ruinen), Welt 4 = Level 31-40 (Wüste), Welt 5 = Level 41-50 (Zauberberge),
# Welt 6 = Level 51-60 (Raumstation),
# Welt 7 = nur Level 61 "FINAL" (ein großes Level: THE CUBE und der Endboss THE CORRUPTOR)
LEVELS_PER_WORLD = 10
WORLD_COUNT = 7
FINAL_LEVEL = LEVELS_PER_WORLD * (WORLD_COUNT - 1) + 1  # das letzte Level (Welt 7 hat nur dieses)
ESCAPE_POD_TIME = 120.0  # s: so lange wartet die Rettungskapsel (entities/escape_pod.py), dann fliegt sie weg
LEVEL_COUNT = FINAL_LEVEL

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
