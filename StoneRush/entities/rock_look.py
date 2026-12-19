"""
Wie der Stein aussieht (Skin) und was er beim Dash hinter sich lässt (Spur) - siehe skins.py.
Der Stein im Spiel (entities/player.py) und das Skin-Menü (screens/skin_screen.py) zeichnen damit.

Spuren:
- STANDARD   die weißen Speed-Linien aus dash.png und grau-brauner Steinstaub
- LIGHTNING  ein roter Laserstrahl mit zuckenden Blitzen drumherum (animiert, in Lord Slimers Farben)
             und rote Funken
- LEAVES     keine Linien - der Stein schießt Blätter nach hinten heraus (ganz normale Blätter, wie sie
             auch die Waldwächter und die Wild Empress verlieren), die dann zu Boden segeln
- MAGIC DUST keine Linien - hinter dem Stein bleibt babyblauer, glitzernder Staub in der Luft hängen
             (derselbe Staub, den die Wächter der Zauberberge verlieren) und sinkt langsam herab
- WRONG LEVEL keine Linien - hinter dem Stein sprühen rote Funken-Quadrate heraus, genau die, die ein
             gesperrtes Level in der Levelauswahl versprüht (screens/ui.py: Sparks)
- CORRUPTED  die verseuchte Welt von THE CORRUPTOR: ein schwarz-lila Flammen-Schweif (animiert, Pixel-Art:
             dunkler Kern, magenta Rand, am Stein weiß glühend, ein lila Blitz zuckt hindurch, Zungen
             lodern nach oben) - dazu verseuchte Pixel, die zwischen Schwarz und Lila flackern (Glitch)
             und aufsteigen, lila Funken, zuckende lila Blitze und ab und zu ein weißer Splitter von
             THE CUBE
Der Blitz wird hier im Programm als Pixel-Art gezeichnet, in den Grafik-Pixeln des Steins.
"""
import math
import random
import pygame
import skins
from sprite_manager import SpriteManager
from entities.forest_guard import _make_leaf_images, LEAF_GRAVITY, LEAF_MAX_FALL  # die Blätter des Waldwächters
from entities.forest_guard import DustParticle, DUST_COLORS, DUST_WHITE  # der Staub der Wächter (Welt 5)
import config

RED = (255, 32, 32)  # wie die Kugeln und Blitze von Lord Slimer
DARK_RED = (165, 0, 0)
LIGHT_RED = (255, 150, 140)
WHITE_HOT = (255, 238, 228)
SPARK_COLORS = [WHITE_HOT, LIGHT_RED, RED, (255, 90, 70)]

DENIED_COLORS = [(255, 0, 13), (153, 0, 48)]  # die Funken eines gesperrten Levels (Levelauswahl)

# CORRUPTED: die Farben von THE CORRUPTOR (entities/corruptor.py)
VOID = (22, 6, 36)  # schwarz-lila
DEEP = (92, 24, 156)
VIOLET = (150, 44, 226)
MAGENTA = (222, 74, 255)
LILAC = (200, 140, 255)
PALE = (246, 230, 255)
CORRUPT_SPARKS = [PALE, LILAC, VIOLET, MAGENTA]
CORRUPT_LENGTH = 30  # Grafik-Pixel: so lang ist die Flamme
CORRUPT_MID = 4  # Zeile: Mitte des Steins (der Körper: Zeile 0 - 8)

LIGHTNING_LENGTH = 20  # Grafik-Pixel: so lang ist die Blitz-Spur (die weißen Linien: 9)
LIGHTNING_FRAMES = 8
LIGHTNING_FPS = 20
EMIT_INTERVAL = 0.05  # s: so oft kommen beim Dash neue Partikel (wie bisher der Steinstaub)


class RockLook:
    """Bilder des Steins mit Skin und seine Dash-Spur. Alle Bilder schauen nach rechts."""

    _cache = {}  # (Skin, Spur, Größe) -> Bilder (einmal gemacht, von allen geteilt)

    def __init__(self, skin_id=None, trail_id=None, size=None):
        self.skin = skins.find(skins.SKINS, skin_id or skins.chosen_skin())["id"]
        self.trail = skins.find(skins.TRAILS, trail_id or skins.chosen_trail())["id"]
        size = size or (int(config.PLAYER_SIZE), int(config.PLAYER_SIZE))
        key = (self.skin, self.trail, tuple(size))
        images = self._cache.get(key)
        if images is None:
            images = self._cache[key] = _make_images(self.skin, self.trail, size)
        self.idle = images["idle"]
        self.walk = images["walk"]
        self.dash_frames = images["dash"]  # [(Bild, Breite der Spur links vom Stein)]
        self.emit_timer = 0.0

    def dash_image(self, time):
        """Der Stein beim Dash mit der Spur links dahinter: (Bild, Breite der Spur).
        time: Sekunden (für die Animation des Blitzes)"""
        frames = self.dash_frames
        return frames[int(time * LIGHTNING_FPS) % len(frames)]

    def emit(self, particles, x, y, direction, delta):
        """Beim Dash: Partikel der Spur (x, y = Mitte des Steins, direction: 1 = rechts, -1 = links)"""
        if particles is None:
            return
        self.emit_timer += delta
        if self.emit_timer < EMIT_INTERVAL:
            return
        self.emit_timer = 0.0
        if self.trail == "lightning":
            for _ in range(random.randint(3, 5)):
                particles.spawn_particle(x - direction * random.uniform(14, 40), y + random.uniform(-9, 5),
                                         random.choice(SPARK_COLORS), vx=-direction * random.uniform(30, 150),
                                         vy=random.uniform(-110, 110), lifetime=random.uniform(0.12, 0.3),
                                         size=random.uniform(1.2, 2.6), gravity=0.0)
        elif self.trail == "leaves":
            for _ in range(random.randint(2, 3)):
                particles.add(ShotLeaf(x - direction * 12, y + random.uniform(-8, 4), direction))
        elif self.trail == "wrong_level":
            # wie beim Klick auf ein gesperrtes Level: rote Funken fliegen auseinander und fallen
            for _ in range(random.randint(3, 5)):
                angle = random.uniform(-1.3, 1.3)  # nach hinten, nach oben und unten gestreut
                speed = random.uniform(40, 140)
                particles.add(DeniedSpark(x - direction * random.uniform(6, 16), y + random.uniform(-10, 8),
                                          -direction * speed * math.cos(angle) - direction * 30,
                                          speed * math.sin(angle)))
        elif self.trail == "corrupted":
            # verseuchte Pixel flackern und steigen auf, lila Funken, ein zuckender Blitz - und selten
            # ein weißer Splitter von THE CUBE
            for _ in range(random.randint(4, 6)):
                particles.add(CorruptPixel(x - direction * random.uniform(8, 30), y + random.uniform(-11, 8),
                                           -direction * random.uniform(20, 100), random.uniform(-70, 10)))
            for _ in range(2):
                particles.spawn_particle(x - direction * random.uniform(10, 24), y + random.uniform(-8, 6),
                                         random.choice(CORRUPT_SPARKS), vx=-direction * random.uniform(60, 220),
                                         vy=random.uniform(-120, 120), lifetime=random.uniform(0.12, 0.28),
                                         size=random.uniform(1.2, 2.6), gravity=0.0)
            if random.random() < 0.55:
                start = (x - direction * random.uniform(8, 14), y + random.uniform(-6, 4))
                end = (start[0] - direction * random.uniform(26, 60), start[1] + random.uniform(-18, 18))
                particles.add(CorruptBolt(start, end))
            if random.random() < 0.15:
                particles.add(CorruptPixel(x - direction * random.uniform(10, 20), y + random.uniform(-8, 4),
                                           -direction * random.uniform(10, 40), random.uniform(-90, -40), cube=True))
        elif self.trail == "magic_dust":
            # der Staub bleibt fast stehen, wo der Stein war (so wird es eine Spur), und sinkt langsam
            for _ in range(random.randint(4, 6)):
                particles.add(DustParticle(x - direction * random.uniform(6, 22), y + random.uniform(-11, 9),
                                           -direction * random.uniform(10, 60), random.uniform(-25, 15),
                                           random.uniform(0.7, 1.3), drag=3.0))
            for _ in range(2):  # dazu ein paar Funken, die schnell verglühen
                particles.spawn_particle(x - direction * random.uniform(10, 18), y + random.uniform(-8, 6),
                                         random.choice(DUST_COLORS + [DUST_WHITE]),
                                         vx=-direction * random.uniform(20, 90), vy=random.uniform(-50, 30),
                                         lifetime=random.uniform(0.15, 0.3), size=random.uniform(1.0, 2.0),
                                         gravity=0.0)
        else:
            particles.spawn_ram_particles(x, y, direction)

    def reset(self):
        self.emit_timer = 0.0


class DeniedSpark:
    """Ein rotes, leuchtendes Funken-Quadrat wie die, die ein gesperrtes Level versprüht (screens/ui.py:
    Sparks - gleiche Farben, Größen, Lebenszeit und Schwerkraft): fliegt davon, fällt, wird kleiner und
    verglüht. Damit es auch vor hellem Himmel rot bleibt, ist es deckend (nur der Kern leuchtet dazu).
    Passt in jedes ParticleSystem."""

    GRAVITY = 200
    _squares = {}  # (Farbe, Größe) -> Bild

    def __init__(self, x, y, vx, vy):
        self.x, self.y = x, y
        self.vx, self.vy = vx, vy
        self.color = random.choice(DENIED_COLORS)
        self.size = random.randint(3, 6)
        self.lifetime = self.max_lifetime = random.uniform(0.35, 0.75)

    def update(self, delta):
        self.lifetime -= delta
        self.vx *= 0.985 ** (delta * 60)  # (wie Sparks: pro Bild 1,5 % langsamer)
        self.vy += self.GRAVITY * delta
        self.x += self.vx * delta
        self.y += self.vy * delta

    def is_dead(self):
        return self.lifetime <= 0

    def render(self, surface, camera_offset):
        k = max(0.0, self.lifetime / self.max_lifetime)
        s = max(1, int(self.size * (0.4 + 0.6 * k)))
        rect = (int(self.x - camera_offset[0]) - s // 2, int(self.y - camera_offset[1]) - s // 2, s, s)
        square = self._squares.get((self.color, s))
        if square is None:
            square = self._squares[(self.color, s)] = pygame.Surface((s, s))
            square.fill(self.color)
        square.set_alpha(int(255 * min(1.0, k * 2.5)))  # verglüht am Ende
        surface.blit(square, rect[:2])
        if k > 0.5:  # heller Kern (leuchtet wie bei Sparks)
            surface.fill(tuple(int(c * k * 0.6) for c in self.color), rect, special_flags=pygame.BLEND_RGB_ADD)


class CorruptPixel:
    """Ein Pixel der verseuchten Welt (Spur CORRUPTED): wird langsamer, steigt auf, flackert zwischen
    Schwarz-Lila und Lila (Glitch), wird dunkler und zerfällt. Mit cube=True: ein weißer Splitter von
    THE CUBE (ein kleines leuchtendes Kreuz). Passt in jedes ParticleSystem."""

    def __init__(self, x, y, vx, vy, cube=False):
        self.x, self.y = x, y
        self.vx, self.vy = vx, vy
        self.cube = cube
        self.size = 2 if cube else random.choice((2, 3, 3, 4))
        self.lifetime = self.max_lifetime = random.uniform(0.5, 1.0) if not cube else random.uniform(0.6, 0.9)

    def update(self, delta):
        self.lifetime -= delta
        self.vx -= self.vx * min(1.0, 3.0 * delta)  # die Luft bremst ...
        self.vy -= 60 * delta  # ... und es steigt auf
        self.x += self.vx * delta
        self.y += self.vy * delta

    def is_dead(self):
        return self.lifetime <= 0

    def render(self, surface, camera_offset):
        k = max(0.0, self.lifetime / self.max_lifetime)
        x, y, s = int(self.x - camera_offset[0]), int(self.y - camera_offset[1]), self.size
        if x < s or y < s:
            return  # (am Rand: fill() würde das Rechteck verschieben)
        if self.cube:  # weißer Splitter: ein Kreuz, das blinkt
            if random.random() < 0.2:
                return
            surface.fill((255, 255, 255), (x, y, s, s))
            arm = LILAC if k > 0.4 else VIOLET
            for dx, dy in ((-s, 0), (s, 0), (0, -s), (0, s)):
                surface.fill(arm, (x + dx, y + dy, s, s))
            return
        if random.random() < 0.22:  # Glitch: kurz schwarz
            color = VOID
        else:
            color = PALE if k > 0.85 else MAGENTA if k > 0.6 else VIOLET if k > 0.35 else DEEP
        surface.fill(color, (x, y, s, s))


class CorruptBolt:
    """Ein lila Blitz, der hinter dem Stein kurz zuckt (Spur CORRUPTED) - jedes Bild anders"""

    def __init__(self, start, end):
        self.start, self.end = start, end
        self.lifetime = random.uniform(0.06, 0.12)

    def update(self, delta):
        self.lifetime -= delta

    def is_dead(self):
        return self.lifetime <= 0

    def render(self, surface, camera_offset):
        ax, ay = self.start[0] - camera_offset[0], self.start[1] - camera_offset[1]
        bx, by = self.end[0] - camera_offset[0], self.end[1] - camera_offset[1]
        points = [(ax, ay)]
        for k in range(1, 5):
            t = k / 5
            points.append((ax + (bx - ax) * t + random.uniform(-5, 5), ay + (by - ay) * t + random.uniform(-5, 5)))
        points.append((bx, by))
        pygame.draw.lines(surface, DEEP, False, points, 4)
        pygame.draw.lines(surface, MAGENTA, False, points, 2)
        pygame.draw.lines(surface, PALE, False, points, 1)


class ShotLeaf:
    """Ein ganz normales Blatt (wie die der Waldwächter und der Wild Empress), das der Stein beim Dash
    nach hinten herausschießt: fliegt erst schnell davon, die Luft bremst es - dann segelt es
    pendelnd (und kippend) zu Boden und verblasst. Es tut niemandem etwas. Passt in jedes ParticleSystem."""

    FADE = 0.35  # die letzten 35 % seiner Zeit verblasst es

    def __init__(self, x, y, direction):
        self.images = random.choice(_make_leaf_images())
        self.x, self.y = x, y
        angle = random.uniform(-0.6, 0.35)  # nach hinten, etwas nach oben oder unten gestreut
        speed = random.uniform(200, 340)
        self.vx = -direction * speed * math.cos(angle)
        self.vy = speed * math.sin(angle)
        self.lifetime = self.max_lifetime = random.uniform(0.7, 1.1)
        self.swing = random.uniform(3, 7)  # so weit pendelt es (px)
        self.swing_speed = random.uniform(3.5, 5.5)
        self.phase = random.uniform(0, 2 * math.pi)
        self.time = 0.0

    def update(self, delta):
        self.time += delta
        self.lifetime -= delta
        self.vx -= self.vx * min(1.0, 4.0 * delta)  # die Luft bremst
        self.vy -= self.vy * min(1.0, 3.0 * delta)
        self.vy = min(self.vy + LEAF_GRAVITY * delta, LEAF_MAX_FALL)  # ... und es sinkt langsam
        self.x += self.vx * delta
        self.y += self.vy * delta

    def is_dead(self):
        return self.lifetime <= 0

    def render(self, surface, camera_offset):
        angle = self.time * self.swing_speed + self.phase
        image = self.images[0 if math.cos(angle) > 0 else 1]  # beim Umkehren kippt das Blatt
        swing = math.sin(angle) * self.swing * min(1.0, self.time * 3)  # erst geradeaus, dann pendeln
        fade = self.lifetime / self.max_lifetime
        image.set_alpha(255 if fade > self.FADE else max(0, int(255 * fade / self.FADE)))
        surface.blit(image, (int(self.x + swing - camera_offset[0]) - image.get_width() // 2,
                             int(self.y - camera_offset[1]) - image.get_height() // 2))


# ---------------------------------------------------------------- Bilder

def _make_images(skin_id, trail_id, size):
    skin = skins.find(skins.SKINS, skin_id)
    sprites = SpriteManager().get_player_sprites(skin["image"])
    idle, walk, dash = sprites["idle"], sprites["walk"], sprites["dash"]
    images = {"idle": pygame.transform.scale(idle, size), "walk": pygame.transform.scale(walk, size)}

    # Dash-Bild: der Stein wird genau wie beim Stehen skaliert (damit nichts springt), die Spur
    # hängt links daneben
    body_w, height = idle.get_width(), dash.get_height()
    lines_w = dash.get_width() - body_w  # Grafik-Pixel links vom Stein (die weißen Speed-Linien)
    scale_x = size[0] / body_w
    body = pygame.transform.scale(dash.subsurface((lines_w, 0, body_w, height)), size)
    if trail_id == "standard" and lines_w > 0:
        trails = [pygame.transform.scale(dash.subsurface((0, 0, lines_w, height)),
                                         (round(lines_w * scale_x), size[1]))]
    elif trail_id == "lightning":
        trails = [pygame.transform.scale(_lightning_frame(k, height), (round(LIGHTNING_LENGTH * scale_x), size[1]))
                  for k in range(LIGHTNING_FRAMES)]
    elif trail_id == "corrupted":
        trails = [pygame.transform.scale(_corrupted_frame(k, height), (round(CORRUPT_LENGTH * scale_x), size[1]))
                  for k in range(LIGHTNING_FRAMES)]
    else:
        trails = [None]  # Blätter und Staub: nur der Stein (die Blätter und der Staub sind Partikel)
    frames = []
    for trail in trails:
        width = trail.get_width() if trail is not None else 0
        image = pygame.Surface((width + size[0], size[1]), pygame.SRCALPHA)
        if trail is not None:
            image.blit(trail, (0, 0))
        image.blit(body, (width, 0))
        frames.append((image, width))
    images["dash"] = frames
    return images


def _corrupted_frame(k, height):
    """Ein Bild der Spur CORRUPTED (Grafik-Pixel, der Stein ist rechts davon): eine schwarz-lila Flamme -
    so hoch wie der Stein, ein schwarzer Kern (die verseuchte Welt), lila und magenta Schichten, ganz
    außen ein dunkler Rand, am Stein weiß glühend. Sie lodert nach oben (Zungen), steigt nach hinten
    auf, zerfällt hinten in Pixel und Glitch-Streifen, ein Blitz zuckt hindurch - in jedem Bild anders"""
    rng = random.Random(2000 + k)
    length = CORRUPT_LENGTH
    image = pygame.Surface((length, height), pygame.SRCALPHA)
    floor = height - 4  # (darunter: die Beine)
    tops = []
    for x in range(length):
        t = x / (length - 1)  # 0 = ganz hinten (links), 1 = am Stein
        half = 0.7 + 4.1 * t ** 1.15
        center = CORRUPT_MID - 1.8 * (1 - t) ** 1.5 + math.sin(x * 0.62 - k * 0.785) * 1.3 * (1 - t)
        top, bottom = center - half, center + half
        tops.append(top)
        for y in range(0, floor + 1):
            d = abs(y - center) / half
            if d > 1.0:
                continue
            if t < 0.4 and rng.random() < (0.4 - t) * 1.8:
                continue  # hinten zerfällt sie in Pixel
            if d > 0.78:
                color = DEEP  # dunkler Rand
            elif d > 0.5:
                color = MAGENTA if t > 0.3 else VIOLET
            elif d > 0.24:
                color = PALE if t > 0.9 else LILAC if t > 0.72 else VIOLET
            else:  # der Kern: schwarz (die verseuchte Welt) - am Stein weiß glühend
                color = (255, 255, 255) if t > 0.9 else PALE if t > 0.8 else \
                    DEEP if (x + 3 * y + k) % 7 == 0 else VOID
            image.set_at((x, y), color)
    for _ in range(7):  # Zungen lodern nach oben (und wehen nach hinten)
        x = rng.randrange(length // 5, length - 4)
        y0 = int(math.floor(tops[x]))
        tall = rng.randint(2, 4) if x > length // 2 else rng.randint(1, 3)
        for dy in range(1, tall + 1):
            px, py = x - dy // 2, y0 - dy + 1
            if 0 <= py < height and 0 <= px:
                image.set_at((px, py), LILAC if dy == tall else MAGENTA)
                if dy < tall and px + 1 < length:
                    image.set_at((px + 1, py), DEEP)
    for _ in range(2):  # Glitch-Streifen hinten
        y = rng.randrange(1, floor)
        x0 = rng.randrange(0, length // 3)
        for x in range(x0, min(length, x0 + rng.randint(3, 6))):
            image.set_at((x, y), rng.choice((VOID, VOID, MAGENTA)))
    for _ in range(6):  # lose Pixel ganz hinten
        image.set_at((rng.randrange(0, length // 4), rng.randrange(0, floor)), rng.choice((VOID, DEEP, MAGENTA, VIOLET)))
    y = CORRUPT_MID  # ein Blitz zuckt vom Stein aus durch die Flamme
    for x in range(length - 2, length - 2 - rng.randint(length // 2, length - 4), -1):
        y = max(0, min(floor - 1, y + rng.choice((-1, 0, 0, 1))))
        image.set_at((x, y), (255, 255, 255) if rng.random() < 0.35 else PALE)
    return image


def _lightning_frame(k, height):
    """Ein Bild der Blitz-Spur (Grafik-Pixel, der Stein ist rechts davon): ein roter Laserstrahl
    mit weiß glühendem Kern, um ihn herum zucken zwei Blitze - in jedem Bild anders"""
    rng = random.Random(1000 + k)
    length = LIGHTNING_LENGTH
    image = pygame.Surface((length, height), pygame.SRCALPHA)
    core_y = 3  # Höhe des Strahls (der Körper des Steins: Zeile 0-8, die Speed-Linien: 2 und 5)
    flicker = k % 2  # jedes zweite Bild ist der Kern etwas kürzer (er pulsiert)

    # Laserstrahl: hinten am Stein hell und dick, nach links dünner und dunkler
    for x in range(length):
        t = x / (length - 1)  # 0 = ganz hinten (links), 1 = am Stein
        if t < 0.15 and rng.random() < 0.5:
            continue  # das Ende flackert
        edge = RED if t > 0.3 else DARK_RED
        image.set_at((x, core_y - 1), edge)
        image.set_at((x, core_y + 1), edge)
        if t > 0.35 + 0.1 * flicker:
            core = WHITE_HOT
        elif t > 0.15:
            core = LIGHT_RED
        else:
            core = RED
        image.set_at((x, core_y), core)

    # Zwei Blitze zucken vom Stein aus nach hinten (über und unter dem Strahl)
    for bolt in range(2):
        y = core_y + (-2 if bolt == 0 else 2)
        reach = rng.randint(length // 2, length - 1)
        for x in range(length - 1, length - 1 - reach, -1):
            y = max(0, min(height - 5, y + rng.choice((-1, -1, 0, 1, 1))))
            if abs(y - core_y) <= 1:
                continue  # (der Strahl bleibt zu sehen)
            near_rock = x > length * 0.5
            image.set_at((x, y), WHITE_HOT if near_rock and rng.random() < 0.35 else
                         (LIGHT_RED if near_rock else RED))

    # Funken
    for _ in range(3):
        x, y = rng.randrange(length), rng.randrange(0, height - 4)
        if image.get_at((x, y))[3] == 0:
            image.set_at((x, y), rng.choice((LIGHT_RED, WHITE_HOT, RED)))
    return image
