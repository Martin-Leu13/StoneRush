"""
Power-ups: Dinge im Level, die der Stein einsammeln kann (in der Level-Datei: "powerups", siehe
world/level_file.py): INVINCIBLE und HEART.

HEART: ein rotes Pixel-Herz, das an seinem Platz schwebt, im Herzschlag leuchtet und rote Funken
sprüht. Der Stein geht hindurch (es ist nicht fest). Fehlt ihm ein Leben, heilt es ihn: ein Herz
zurück (oben in der Anzeige ploppt es wieder auf, screens/hud.py) - das Herz zerplatzt in rote Funken,
dazu ein heller Klang (assets/sounds/heart_heal.wav). Hat er alle Herzen, bleibt es einfach da (man
kann später wiederkommen). Im Level Maker gibt es das Herz, sobald Welt 2 (FOREST) geschafft ist.

INVINCIBLE (assets/invincible_smiley.png): ein rosa Smiley, der leuchtet und glitzert.
- Er fliegt (und schwebt dabei sanft auf und ab) und flieht vor dem Stein, sobald der ungefähr im
  Bild ist. Er ist schlau: Alle paar Augenblicke sucht er sich im Raster einen Fluchtweg weg vom
  Stein - um Wände herum, über Stufen und Abgründe, unter Überhängen durch. Durch Wände und Gegner
  kommt er nicht. Er bleibt aber niedrig (höchstens 3 Felder über dem Boden), damit man ihn mit
  einem Sprung erreicht. Sitzt er in einer Sackgasse, schlüpft er über den Kopf des Steins hinweg
  (nie näher als 2 Felder - da kann man hochspringen). Dasht der Stein direkt auf ihn zu, weicht er
  ein Feld nach oben oder unten aus - danach kann er das ein paar Sekunden lang nicht.
- Der Stein kommt nicht durch ihn hindurch - er ist fest wie ein Block (man kann auch auf ihm stehen).
- Erst Rammen (Dash) zerbricht ihn. Dann ist der Stein unschlagbar, solange invincible.wav läuft
  (entities/player.py): Er flackert rosa, leuchtet wie der Smiley und zieht seinen Glitzer hinter
  sich her. Gegner, die er berührt, sind erledigt (ohne zu stocken), rissige Blöcke zerbrechen, wenn
  er dagegen läuft oder springt, die Ausdauer geht nicht aus, die Herzen füllen sich wieder auf
  (Leiste und Herzen werden pink, screens/hud.py) - nur Herunterfallen kostet noch ein Leben.
"""
import math
import os
import random
import struct
from collections import deque
import pygame
import config
from sprite_manager import SpriteManager
from systems.effects import make_glow
from entities.forest_guard import DustParticle
from systems.physics_system import speed_factor

INVINCIBLE = "invincible"
HEART = "heart"
KINDS = (INVINCIBLE, HEART)  # alle Arten (Namen wie in der Level-Datei)

SIZE = 28  # px: das Bild hat 14 x 14 Pixel, im Spiel doppelt so groß (etwas kleiner als ein Block)
COLOR = (255, 187, 255)  # rosa wie das Bild - in dieser Farbe flackert der Stein
GLOW_COLOR = (150, 60, 140)  # sein Leuchten (wird zum Bild dazugezählt: rosa Licht)
GLOW_SIZE = 96  # px: so groß ist der Lichtschein
GLITTER_COLORS = [(255, 170, 255), (255, 204, 255), (255, 140, 230), (255, 225, 250)]
GLITTER_WHITE = (255, 255, 255)
GLITTER_PIXEL = 2
GLITTER_SHAPES = [("L", 4), ("LL\nLL", 2), (".L.\nLWL\n.L.", 3)]  # (Form, Gewicht) - oft ein Glitzer-Kreuz

SEE_X = 15 * config.BLOCK_SIZE  # so nah (waagrecht, px - etwa ein halbes Bild) ist der Stein, dann fliegt er weg ...
SEE_Y = 8 * config.BLOCK_SIZE  # ... wenn der nicht viel höher oder tiefer ist
FLEE_SPEED = 150.0  # px/s - langsamer als der Stein (200), aber der kommt nicht durch ihn durch
FLEE_ACCELERATION = 600.0  # px/s²: so schnell kommt er in Fahrt (und bremst wieder) - kein Ruckeln
THINK_TIME = 0.25  # so oft (Sekunden) sucht er sich einen neuen Fluchtweg
PLAN_COLS = 12  # so weit (Felder) schaut er nach links und rechts
PLAN_STEPS = 16  # so lang (Felder) darf ein Fluchtweg sein
MAX_HEIGHT = 3  # so viele Felder fliegt er höchstens über dem Boden (sonst käme der Stein nicht an ihn heran)
SUPPORT_REACH = 3  # über einem Abgrund reicht Boden in so vielen Spalten daneben
DANGER = 2.0  # Felder: näher fliegt er nie am Stein vorbei
DODGE_RANGE = 4 * config.BLOCK_SIZE  # px: so nah muss ein Dash kommen, dann weicht er aus ...
DODGE_SPEED = 320.0  # ... so schnell ...
DODGE_COOLDOWN = 3.0  # ... und danach so lange nicht mehr
NEIGHBORS = [(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)]
BOB = 3.0  # px: so weit schwebt er auf und ab (nur im Bild - er stößt dabei nirgends an)
GLITTER_RATE = 7.0  # so viele Glitzer pro Sekunde, wenn er nur schwebt

INVINCIBLE_MUSIC = "invincible.wav"
INVINCIBLE_FALLBACK_SECONDS = 10.67  # so lang ist invincible.wav (falls sie nicht zu lesen ist, z.B. im Browser)
PLAYER_GLITTER_RATE = (8.0, 34.0)  # so viele Glitzer pro Sekunde lässt der unschlagbare Stein hinter sich (steht / läuft)
WARNING_SECONDS = 2.0  # so lange vor dem Ende flackert er schneller (gleich ist es vorbei)
HEAL_SECONDS = 1.5  # so oft bekommt der unschlagbare Stein ein Herz zurück
PINK = (255, 110, 220)  # Herzen und Ausdauer-Leiste, solange er unschlagbar ist (screens/hud.py)

_images = {}


def smiley_image():
    """Das Bild des Smileys in Spielgröße (None, wenn die Datei fehlt)"""
    if "smiley" not in _images:
        image = SpriteManager().get_sprite("invincible_smiley")
        _images["smiley"] = pygame.transform.scale(image, (SIZE, SIZE)) if image is not None else None
    return _images["smiley"]


def glow_image(strength=1.0, kind=INVINCIBLE):
    """Lichtschein (rosa, beim Herz rot - mit BLEND_RGB_ADD zeichnen) - strength 0..1, in 8 Stufen vorbereitet"""
    step = max(0, min(8, int(round(strength * 8))))
    key = ("glow", kind, step)
    if key not in _images:
        color = tuple(int(c * step / 8) for c in (HEART_GLOW_COLOR if kind == HEART else GLOW_COLOR))
        _images[key] = make_glow((GLOW_SIZE, GLOW_SIZE), color)
    return _images[key]


def image_of(kind):
    """Das Bild eines Power-ups in Spielgröße (für die Editoren) - None, wenn es fehlt"""
    return heart_image() if kind == HEART else smiley_image()


# ------------------------------------------------------------------ HEART

# Das Herz sieht genau so aus wie die Leben oben links (screens/hud.py): das Symbol "heart" aus
# screens/ui.py, mit schwarzem Umriss, dreifach vergrößert (27 x 24 px)
HEART_SCALE = 3
HEART_GLOW_COLOR = (150, 0, 50)  # rotes Licht (wie der Schein um die Leben oben links)
HEART_SPARK_COLORS = [(255, 0, 85), (255, 90, 150), (255, 190, 215), (196, 0, 65)]
HEART_BEAT = 1.1  # Sekunden pro Herzschlag (zwei schnelle Schläge: bumm-bumm)
HEART_SPARK_RATE = 3.0  # so viele Funken pro Sekunde, wenn es nur schwebt
HEART_SOUND = "heart_heal"


def heart_image():
    """Das rote Herz in Spielgröße: wie ein Leben oben links"""
    if "heart" not in _images:
        from screens.ui import icon
        _images["heart"] = icon("heart", HEART_SCALE)
    return _images["heart"]


def _heart_sparks():
    """Rote Funken (Pixel-Kreuze und Körner)"""
    if "heart_sparks" not in _images:
        images = []
        for shape, weight in GLITTER_SHAPES:
            rows = shape.split("\n")
            for color in HEART_SPARK_COLORS:
                image = pygame.Surface((len(rows[0]) * GLITTER_PIXEL, len(rows) * GLITTER_PIXEL), pygame.SRCALPHA)
                for y, row in enumerate(rows):
                    for x, char in enumerate(row):
                        if char in "LW":
                            image.fill(color if char == "L" else GLITTER_WHITE,
                                       (x * GLITTER_PIXEL, y * GLITTER_PIXEL, GLITTER_PIXEL, GLITTER_PIXEL))
                images.extend([image] * weight)
        _images["heart_sparks"] = images
    return _images["heart_sparks"]


def heartbeat(time):
    """0..1: wie stark das Herz gerade schlägt (bumm-bumm, Pause)"""
    t = time % HEART_BEAT
    return max(math.exp(-((t - 0.08) / 0.06) ** 2), 0.7 * math.exp(-((t - 0.3) / 0.06) ** 2))


def glitter_images():
    """Die rosa Glitzer-Körner (einmal gezeichnet)"""
    if "glitter" not in _images:
        images = []
        for shape, weight in GLITTER_SHAPES:
            rows = shape.split("\n")
            for color in GLITTER_COLORS:
                image = pygame.Surface((len(rows[0]) * GLITTER_PIXEL, len(rows) * GLITTER_PIXEL), pygame.SRCALPHA)
                for y, row in enumerate(rows):
                    for x, char in enumerate(row):
                        if char in "LW":
                            image.fill(color if char == "L" else GLITTER_WHITE,
                                       (x * GLITTER_PIXEL, y * GLITTER_PIXEL, GLITTER_PIXEL, GLITTER_PIXEL))
                images.extend([image] * weight)
        _images["glitter"] = images
    return _images["glitter"]


class GlitterParticle(DustParticle):
    """Ein rosa Glitzerkorn: schwebt wie der Zauberstaub (entities/forest_guard.py), glitzert und verblasst"""

    def __init__(self, x, y, vx, vy, lifetime, drag=2.5):
        super().__init__(x, y, vx, vy, lifetime, drag)
        self.image = random.choice(glitter_images())


def spawn_glitter(particle_system, rect, count, speed=40.0, lifetime=(0.6, 1.3), images=None):
    """count Glitzer irgendwo in rect, die langsam auseinander fliegen (images: andere Körner, z.B. rote)"""
    if particle_system is None:
        return
    for _ in range(count):
        angle = random.uniform(0, 2 * math.pi)
        v = random.uniform(0.3, 1.0) * speed
        particle = GlitterParticle(random.uniform(rect.left, rect.right), random.uniform(rect.top, rect.bottom),
                                   math.cos(angle) * v, math.sin(angle) * v - speed * 0.3,
                                   random.uniform(*lifetime))
        if images:
            particle.image = random.choice(images)
        particle_system.add(particle)


def music_path():
    return os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), INVINCIBLE_MUSIC)


def wav_seconds(path):
    """Wie lang eine WAV-Datei ist (Sekunden) - gelesen aus dem Kopf der Datei (ohne das Modul wave,
    das es im Browser nicht gibt). None, wenn es nicht geht"""
    try:
        with open(path, "rb") as file:
            if file.read(4) != b"RIFF":
                return None
            file.read(8)  # Größe, "WAVE"
            byte_rate = None
            while True:
                header = file.read(8)
                if len(header) < 8:
                    return None
                name, size = header[:4], struct.unpack("<I", header[4:])[0]
                if name == b"fmt ":
                    fmt = file.read(size)
                    byte_rate = struct.unpack("<I", fmt[8:12])[0]
                elif name == b"data":
                    return size / byte_rate if byte_rate else None
                else:
                    file.seek(size + (size & 1), 1)
    except (OSError, struct.error):
        return None


_seconds = []


def invincible_seconds():
    """So lange ist der Stein unschlagbar: so lang wie invincible.wav"""
    if not _seconds:
        _seconds.append(wav_seconds(music_path()) or INVINCIBLE_FALLBACK_SECONDS)
    return _seconds[0]


class InvinciblePowerUp:
    """Der rosa Smiley (siehe oben). Schwebt unten mittig in seinem Feld (in dieser Höhe fliegt er)."""

    KIND = INVINCIBLE

    def __init__(self, col, row, level):
        size = config.BLOCK_SIZE
        self.level = level
        self.width = self.height = SIZE
        self.position = pygame.Vector2(col * size + (size - SIZE) / 2, (row + 1) * size - SIZE)
        self.velocity = pygame.Vector2(0, 0)
        self.bounds = pygame.Rect(int(self.position.x), int(self.position.y), SIZE, SIZE)
        self.facing = 1
        self.fleeing = False  # fliegt gerade vor dem Stein davon
        self.stuck = False  # will weg, kommt aber nicht weiter (Wand, Gegner)
        self.collected = False  # zerbrochen (eingesammelt)
        self.lost = False  # weg, ohne eingesammelt zu sein (kann ein fliegender nicht - für spätere Power-ups)
        self.particle_system = None
        self.time = random.uniform(0, 10)
        self.glitter = 0.0
        self.path = []  # Fluchtweg: Felder (Spalte, Zeile), die er nacheinander anfliegt
        self.think = 0.0  # bis zum nächsten Nachdenken
        self.speed = 0.0  # px/s gerade
        self.dodge = 0.0  # weicht gerade einem Dash aus (Sekunden)
        self.dodge_cooldown = 0.0

    def set_particle_system(self, particle_system):
        self.particle_system = particle_system

    def get_bounds(self):
        return self.bounds

    def update(self, delta, player):
        if self.collected or self.lost:
            return
        self.time += delta
        me, rock = self.bounds, player.get_bounds()
        dx, dy = me.centerx - rock.centerx, me.centery - rock.centery
        self.fleeing = abs(dx) < SEE_X and abs(dy) < SEE_Y
        self.dodge = max(0.0, self.dodge - delta)
        self.dodge_cooldown = max(0.0, self.dodge_cooldown - delta)
        if self.fleeing:
            self.facing = 1 if dx > 0 else -1 if dx < 0 else self.facing
            if not self._try_dodge(player, dx, dy):
                self.think -= delta
                if self.think <= 0 or not self.path:
                    self.think = THINK_TIME
                    self.path = self._plan(player)
        elif self.dodge <= 0:
            self.path = []
        target = DODGE_SPEED if self.dodge > 0 else FLEE_SPEED if self.path else 0.0
        step = FLEE_ACCELERATION * delta * (3.0 if self.dodge > 0 else 1.0)
        self.speed = max(self.speed - step, min(self.speed + step, target))  # weich anfahren / bremsen
        moved = self._follow_path(delta)
        self.stuck = self.fleeing and bool(self.path) and not moved
        if self.stuck:
            self.think = 0.0  # gleich neu nachdenken
        self.glitter += delta * GLITTER_RATE * (2.0 if self.fleeing else 1.0)
        count = int(self.glitter)
        if count:
            self.glitter -= count
            spawn_glitter(self.particle_system, me.inflate(6, 6), count, speed=25.0, lifetime=(0.5, 1.0))

    # ------------------------------------------------------------ Nachdenken

    def _cell(self):
        size = config.BLOCK_SIZE
        return int(self.bounds.centerx // size), int(self.bounds.centery // size)

    def _blocked_cells(self):
        """Felder, in denen gerade Gegner sind (da fliegt er nicht durch)"""
        size = config.BLOCK_SIZE
        cells = set()
        for rect in self._enemy_rects():
            for c in range(int(rect.left // size), int((rect.right - 1) // size) + 1):
                for r in range(int(rect.top // size), int((rect.bottom - 1) // size) + 1):
                    cells.add((c, r))
        return cells

    def _plan(self, player):
        """Fluchtweg suchen: das Feld in der Nähe, das am weitesten vom Stein weg ist (und wie er
        hinkommt) - nur durch freie, niedrige Felder, nie dicht am Stein vorbei"""
        level, size = self.level, config.BLOCK_SIZE
        start = self._cell()
        center = player.get_bounds().center
        px, py = center[0] / size, center[1] / size
        blocked = self._blocked_cells()
        blocked.discard(start)
        low = {}

        def ground(c, r, reach):
            """Liegt in Spalte c unter Zeile r Boden oder Wasser (höchstens reach Felder tiefer)?"""
            return any(level.is_solid_at(c, rr) or (c, rr) in level.water_cells
                       for rr in range(r + 1, min(level.height_blocks, r + 1 + reach)))

        def is_low(cell):
            """Höchstens MAX_HEIGHT Felder über dem Boden seiner Spalte - über einem Abgrund zählt der
            Boden der Spalten daneben (eine hohe Wand daneben ist kein Boden: an ihr fliegt er nicht hoch)"""
            if cell not in low:
                c, r = cell
                if ground(c, r, level.height_blocks):
                    low[cell] = ground(c, r, MAX_HEIGHT + 1)
                else:
                    low[cell] = any(ground(cc, r, MAX_HEIGHT + 1) for cc in range(c - SUPPORT_REACH, c + SUPPORT_REACH + 1)
                                    if cc != c)
            return low[cell]

        def free(cell):
            c, r = cell
            return (0 <= c < level.width_blocks and 0 <= r < level.height_blocks
                    and not level.is_solid_at(c, r) and cell not in blocked)

        def score(cell, steps):
            c, r = cell
            away = math.hypot(c + 0.5 - px, (r + 0.5 - py) * 0.7)
            ahead = 0.3 if (c - start[0]) * self.facing > 0 else 0.0  # lieber weiter in seine Richtung
            return away + ahead - 0.12 * steps

        came = {start: None}
        steps = {start: 0}
        queue = deque([start])
        best, best_score = start, score(start, 0)
        while queue:
            cell = queue.popleft()
            if steps[cell] >= PLAN_STEPS:
                continue
            c, r = cell
            for dc, dr in NEIGHBORS:
                nxt = (c + dc, r + dr)
                if nxt in came or abs(nxt[0] - start[0]) > PLAN_COLS:
                    continue
                if not free(nxt) or not is_low(nxt):
                    continue
                if math.hypot(nxt[0] + 0.5 - px, nxt[1] + 0.5 - py) < DANGER:
                    continue  # zu nah am Stein
                if dc and dr and not (free((c + dc, r)) and free((c, r + dr))):
                    continue  # nicht um Ecken schneiden
                came[nxt] = cell
                steps[nxt] = steps[cell] + 1
                queue.append(nxt)
                value = score(nxt, steps[nxt])
                if value > best_score:
                    best, best_score = nxt, value
        path = []
        while best is not None and best != start:
            path.append(best)
            best = came[best]
        return path[::-1]

    def _try_dodge(self, player, dx, dy):
        """Dasht der Stein direkt auf ihn zu: ein Feld nach oben (oder unten) ausweichen"""
        if self.dodge > 0:
            return True
        if self.dodge_cooldown > 0 or not player.is_ramming():
            return False
        direction = player.locked_dash_direction.get_value() if player.locked_dash_direction else 0
        if direction * dx <= 0 or abs(dx) > DODGE_RANGE or abs(dy) > config.BLOCK_SIZE:
            return False
        c, r = self._cell()
        level = self.level
        for dr in (-1, 1):
            cell = (c, r + dr)
            if 0 <= r + dr < level.height_blocks and not level.is_solid_at(*cell) and cell not in self._blocked_cells():
                self.path = [cell]
                self.dodge = 0.35
                self.dodge_cooldown = DODGE_COOLDOWN
                return True
        return False

    def _follow_path(self, delta):
        """Zum nächsten Feld des Fluchtwegs fliegen - False, wenn er nicht weiterkommt"""
        if not self.path or self.speed <= 0:
            return True
        size = config.BLOCK_SIZE
        c, r = self.path[0]
        goal = pygame.Vector2(c * size + size / 2 - self.width / 2, r * size + size / 2 - self.height / 2)
        way = goal - self.position
        distance = way.length()
        travel = self.speed * delta
        level = self.level
        if getattr(level, "space", False):
            # Raumstation: auch er ist langsamer, wie im Wasser (sonst holt ihn der Stein nie ein)
            travel *= speed_factor(level, level.is_water_at_point(*self.bounds.center))
        if distance <= max(travel, 0.5):
            move = way
            self.path.pop(0)
        else:
            move = way * (travel / distance)
        moved_x = self._move_x(move.x)
        moved_y = self._move_y(move.y)
        return moved_x or moved_y

    def _free(self, rect, dx=0, dy=0):
        """Ist hier Platz? (keine Wand, kein Gegner in Flugrichtung dx/dy, Rand des Levels)"""
        level = self.level
        if rect.left < 0 or rect.right > level.pixel_width:
            return False
        if any(rect.colliderect(block.get_bounds()) for block in level.get_blocks_in_range(rect)):
            return False
        if dx or dy:
            me = self.bounds
            for other in self._enemy_rects():
                # nur Gegner vor ihm halten ihn auf (fliegt einer in ihn hinein, kann er weg)
                if rect.colliderect(other) and ((other.centerx - me.centerx) * dx > 0
                                                or (other.centery - me.centery) * dy > 0):
                    return False
        return True

    def _enemy_rects(self):
        level = self.level
        rects = [enemy.get_bounds() for enemy in level.get_enemies() if not enemy.is_dead]
        rects += [guard.get_hitbox() for guard in level.get_guards() if not guard.is_dead]
        rects += [slider.get_hitbox() for slider in level.get_sliders()]
        rects += [lotus.get_hitbox() for lotus in level.get_lotuses() if lotus.is_dangerous()]
        return rects

    def _move_x(self, dx):
        """Waagrecht weiter - False, wenn es nicht geht (Wand, Gegner, Rand des Levels)"""
        if abs(dx) < 1e-6:
            return True
        new_x = self.position.x + dx
        rect = pygame.Rect(math.floor(new_x), self.bounds.y, self.width, self.height)
        if not self._free(rect, dx=1 if dx > 0 else -1):
            return False
        self.position.x = new_x
        self.bounds.x = int(math.floor(new_x))
        return True

    def _move_y(self, dy):
        """Senkrecht weiter - False, wenn es nicht geht"""
        if abs(dy) < 1e-6:
            return True
        new_y = self.position.y + dy
        rect = pygame.Rect(self.bounds.x, math.floor(new_y), self.width, self.height)
        if rect.top < 0 or not self._free(rect, dy=1 if dy > 0 else -1):
            return False
        self.position.y = new_y
        self.bounds.y = int(math.floor(new_y))
        return True

    def push_out_of(self, rect):
        """Ein Gleitstein schiebt ihn: waagrecht hinaus (wenn dort Platz ist)"""
        if not self.bounds.colliderect(rect):
            return
        dx = rect.right - self.bounds.left if self.bounds.centerx >= rect.centerx else rect.left - self.bounds.right
        moved = self.bounds.move(dx, 0)
        if self._free(moved):
            self.position.x += dx
            self.bounds.x = moved.x

    def collect(self, player):
        """Gerammt: Er zerbricht in eine Glitzerwolke - der Stein ist unschlagbar"""
        if self.collected:
            return
        self.collected = True
        spawn_glitter(self.particle_system, self.bounds, 46, speed=160.0, lifetime=(0.7, 1.6))
        player.start_invincible(invincible_seconds())
        import sound_effects
        sound_effects.play("powerup", volume=0.6)

    def render(self, surface, camera_offset):
        if self.collected or self.lost:
            return
        x = self.bounds.x - camera_offset[0]
        y = self.bounds.y - camera_offset[1]
        if not (-GLOW_SIZE < x < surface.get_width() + GLOW_SIZE):
            return
        bob = round(math.sin(self.time * 2.5) * BOB)  # schwebt sanft auf und ab
        pulse = 0.75 + 0.25 * math.sin(self.time * 5.0)
        glow = glow_image(pulse)
        surface.blit(glow, (x + SIZE // 2 - GLOW_SIZE // 2, y + bob + SIZE // 2 - GLOW_SIZE // 2),
                     special_flags=pygame.BLEND_RGB_ADD)
        image = smiley_image()
        if image is None:
            pygame.draw.circle(surface, COLOR, (int(x + SIZE / 2), int(y + bob + SIZE / 2)), SIZE // 2)
            return
        surface.blit(image, (int(x), int(y + bob)))


class HeartPowerUp:
    """Das rote Herz (siehe oben): schwebt an seinem Platz (unten mittig im Feld), nicht fest - wer
    ein Leben verloren hat und es berührt, bekommt eins zurück"""

    KIND = HEART
    SOLID = False  # der Stein geht hindurch (systems/collision_system.py)

    def __init__(self, col, row, level):
        size = config.BLOCK_SIZE
        self.level = level
        self.width = self.height = SIZE
        self.position = pygame.Vector2(col * size + (size - SIZE) / 2, (row + 1) * size - SIZE)
        self.bounds = pygame.Rect(int(self.position.x), int(self.position.y), SIZE, SIZE)
        self.collected = False
        self.lost = False
        self.particle_system = None
        self.time = random.uniform(0, 10)
        self.sparks = 0.0

    def set_particle_system(self, particle_system):
        self.particle_system = particle_system

    def get_bounds(self):
        return self.bounds

    def update(self, delta, player):
        if self.collected:
            return
        self.time += delta
        self.sparks += delta * HEART_SPARK_RATE
        count = int(self.sparks)
        if count:
            self.sparks -= count
            spawn_glitter(self.particle_system, self.bounds.inflate(-6, -6), count, speed=22.0,
                          lifetime=(0.5, 1.0), images=_heart_sparks())

    def push_out_of(self, rect):
        """(Gleitsteine schieben es nicht - es schwebt an seinem Platz)"""

    def touch(self, player):
        """Der Stein berührt es: fehlt ihm ein Leben, bekommt er es zurück (sonst bleibt das Herz da)"""
        if self.collected or not player.heal():
            return False
        self.collected = True
        spawn_glitter(self.particle_system, self.bounds, 40, speed=150.0, lifetime=(0.6, 1.3), images=_heart_sparks())
        import sound_effects
        sound_effects.play(HEART_SOUND)
        return True

    collect = touch  # (auch im Dash: einfach berühren)

    def render(self, surface, camera_offset):
        if self.collected:
            return
        x = self.bounds.x - camera_offset[0]
        y = self.bounds.y - camera_offset[1]
        if not (-GLOW_SIZE < x < surface.get_width() + GLOW_SIZE):
            return
        bob = round(math.sin(self.time * 2.5) * BOB)
        beat = heartbeat(self.time)
        glow = glow_image(0.55 + 0.45 * beat, HEART)
        surface.blit(glow, (x + SIZE // 2 - GLOW_SIZE // 2, y + bob + SIZE // 2 - GLOW_SIZE // 2),
                     special_flags=pygame.BLEND_RGB_ADD)
        image = heart_image()
        lift = round(beat * 2)  # bei jedem Schlag hüpft es ein kleines Stück
        surface.blit(image, image.get_rect(midbottom=(int(x + SIZE / 2), int(y + SIZE + bob - lift))))


POWER_UPS = {INVINCIBLE: InvinciblePowerUp, HEART: HeartPowerUp}
