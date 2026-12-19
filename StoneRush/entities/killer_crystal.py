"""
KILLER CRYSTAL (assets/crystal.png): ein kleiner schwebender Kristall in Pastell (rosa, pfirsich,
gelb), der IMMER mit der Spitze auf den Stein zeigt. Martin setzt ihn im Level-Editor (Werkzeug K);
der SUPER CRYSTAL (entities/super_crystal.py) beschwört welche.

Er ist schlau (viel IQ):
- Er dreht sich ständig mit der Spitze zum Stein - auch wenn er nur an seinem Platz schwebt.
- Kommt der Stein nah (config.CRYSTAL_WAKE_RANGE), verfolgt er ihn - um Blöcke herum (er sucht sich
  einen Weg wie der Waldwächter) - und zieht dabei eine Spur aus glitzernden Kristall-Partikeln.
- Er sieht, wohin der Stein läuft, und fliegt dorthin, wo der Stein GLEICH ist.
- Mehrere Killer Crystals kesseln den Stein ein: Jeder greift aus einer anderen Richtung an
  (von schräg oben links bis schräg oben rechts).
- Er bleibt etwas entfernt (config.CRYSTAL_STRIKE_RANGE), bis die Bahn frei ist, lädt kurz auf
  (er glüht weiß und zittert - Achtung!) und schießt dann wie ein Pfeil dorthin, wo der Stein
  gleich sein wird.
- Danach ist er kurz außer Atem (jetzt rammen!) und bringt sich wieder in Stellung.
- Dasht der Stein auf ihn zu, weicht er nach oben oder unten aus - danach kann er das ein paar
  Sekunden lang nicht (config.CRYSTAL_DODGE_COOLDOWN). Beim Aufladen, Zustoßen und Verschnaufen
  kann er gar nicht ausweichen.
- Berühren kostet ein Leben (er prallt zurück), Rammen zerschmettert ihn in Glitzersplitter.
- Rennt der Stein weit weg (config.CRYSTAL_LOSE_RANGE), fliegt er zurück an seinen Platz.

Er glänzt wie ein Kristall: Ab und zu wandert ein Lichtstreifen über ihn, und er leuchtet rosa.
Im Spiel ist er ein Waldwächter mit anderem Kopf (entities/forest_guard.py): Er steht in
level.guards, fliegt um Blöcke, Gleitsteine und andere Gegner herum wie der - nur klüger.
In der Level-Datei steht er bei den Wächtern mit "crystal" dahinter (world/level_file.py).
"""
import math
import random
import pygame
from entities.forest_guard import ForestGuard, DustParticle, make_light
from sprite_manager import SpriteManager
import config
import sound_effects

# Farben aus crystal.png (und super_crystal.png)
PINK = (247, 174, 184)
PEACH = (247, 221, 174)
YELLOW = (247, 238, 174)
CORAL = (247, 186, 180)
WHITE = (255, 255, 255)
COLORS = [PINK, PEACH, YELLOW, CORAL, (255, 205, 222), (255, 246, 214)]  # Splitter
# Glitzer: kräftiger als der Kristall selbst, damit man die Spur auch vor den rosa Bergen sieht
GLITTER_COLORS = [(255, 90, 170), (255, 196, 40), (180, 120, 255), (255, 140, 200), PEACH, (255, 255, 255)]
GLOW = (255, 150, 190)  # sein Leuchten (rosa)
OUTLINE = (120, 40, 90)  # dunkles Beerenrot: Rand um den Kristall (sonst verschwimmt er vor rosa Bergen)
OUTLINE_WIDTH = 2  # px
SCALE = 3  # Grafik-Pixel -> Bildschirm-Pixel (10 x 10 Pixel -> 30 x 30, etwa ein Block)
ANGLES = 72  # so viele Drehungen werden vorbereitet (alle 5 Grad)
SHINE_FRAMES = 8  # so viele Bilder hat der Lichtstreifen, der über ihn wandert
GLITTER_PIXEL = 2
GLITTER_SHAPES = [("L", 3), ("LL\nLL", 2), (".L.\nLWL\n.L.", 5)]  # (Form, Gewicht): meist ein Glitzer-Kreuz
LIGHT_STRENGTH = {"low": 0.08, "high": 0.13, "dive": 0.22, "windup": 0.45}  # (auf hellem Himmel nicht zu stark)


# ---------------------------------------------------------------- Bilder

def pixel_art(image):
    """Martins Bild klein machen: nur der gezeichnete Teil - und ist es vergrößert gemalt (z.B. jedes
    Pixel 4 x 4 groß), wieder ein Bildschirm-Pixel pro Grafik-Pixel (scharf)"""
    image = image.subsurface(image.get_bounding_rect()).copy()
    w, h = image.get_size()
    for k in (8, 6, 5, 4, 3, 2):
        if w % k or h % k:
            continue
        if all(image.get_at((x, y)) == image.get_at((x - x % k, y - y % k)) for x in range(w) for y in range(h)):
            return pygame.transform.scale(image, (w // k, h // k))
    return image


def make_shine_frames(small, scale, count=SHINE_FRAMES, width=2.4, strength=0.85):
    """Ein Lichtstreifen, der schräg (von links oben nach rechts unten) über den Kristall wandert:
    count Bilder, nur auf seinen Pixeln (weiß, halb durchsichtig - darüber zeichnen)"""
    w, h = small.get_size()
    span = (w - 1) + (h - 1)
    frames = []
    for f in range(count):
        center = -width + (span + 2 * width) * f / max(1, count - 1)
        image = pygame.Surface((w, h), pygame.SRCALPHA)
        for x in range(w):
            for y in range(h):
                if small.get_at((x, y)).a == 0:
                    continue
                k = max(0.0, 1 - abs(x + y - center) / width)
                if k > 0:
                    image.set_at((x, y), (255, 255, 255, int(255 * strength * k ** 1.3)))
        frames.append(pygame.transform.scale(image, (w * scale, h * scale)))
    return frames


def outlined(image, color=OUTLINE, width=OUTLINE_WIDTH):
    """Das Bild mit einem dunklen Rand drumherum (ringsum width px größer)"""
    w, h = image.get_size()
    edge = pygame.mask.from_surface(image, 127).to_surface(setcolor=(*color, 255), unsetcolor=(0, 0, 0, 0))
    out = pygame.Surface((w + 2 * width, h + 2 * width), pygame.SRCALPHA)
    for dx in range(-width, width + 1):
        for dy in range(-width, width + 1):
            if (dx or dy) and dx * dx + dy * dy <= width * width + 1:
                out.blit(edge, (width + dx, width + dy))
    out.blit(image, (width, width))
    return out


def padded(image, width=OUTLINE_WIDTH):
    """Das Bild ringsum width px größer (durchsichtig) - passt dann genau auf outlined()"""
    w, h = image.get_size()
    out = pygame.Surface((w + 2 * width, h + 2 * width), pygame.SRCALPHA)
    out.blit(image, (width, width))
    return out


def white_copy(image):
    white = image.copy()
    white.fill((255, 255, 255, 0), special_flags=pygame.BLEND_RGBA_MAX)  # weiß, gleiche Form
    return white


def _fallback_small():
    """Ohne crystal.png: ein rosa Kristall mit Spitze nach oben"""
    rows = ["....##....", "...####...", "...####...", "..######..", "..######..",
            ".########.", ".########.", "##########", ".########.", "...####..."]
    image = pygame.Surface((10, 10), pygame.SRCALPHA)
    for y, row in enumerate(rows):
        for x, char in enumerate(row):
            if char == "#":
                image.set_at((x, y), (PEACH if (x + y) % 4 < 2 else PINK) + (255,))
    return image


_art = {}


def load_art():
    """Die Bilder des Killer Crystals (einmal gezeichnet, von allen geteilt):
    "small" (1 Pixel pro Grafik-Pixel), "image" (im Spiel, Spitze nach oben), "white", "shine",
    "light" und "rotated" (Zwischenspeicher der gedrehten Bilder)"""
    if _art:
        return _art
    source = SpriteManager().get_sprite("crystal")
    small = pixel_art(source) if source is not None else _fallback_small()
    w, h = small.get_size()
    image = pygame.transform.scale(small, (w * SCALE, h * SCALE))
    _art.update(small=small, image=image, white=white_copy(image),
                shine=make_shine_frames(small, SCALE),
                light={name: make_light(6, 4, GLOW, strength) for name, strength in LIGHT_STRENGTH.items()},
                rotated={})
    return _art


def rotated(kind, index, frame=0):
    """Gedrehtes Bild ("image" mit dunklem Rand, "white" oder "shine" - alle gleich groß) - index:
    Drehung (0 = Spitze nach rechts, ANGLES / 4 = nach oben), einmal gedreht und dann gemerkt"""
    art = load_art()
    key = (kind, index, frame)
    image = art["rotated"].get(key)
    if image is None:
        source = art["shine"][frame] if kind == "shine" else art[kind]
        image = pygame.transform.rotate(source, index * 360.0 / ANGLES - 90.0)  # das Bild zeigt nach oben
        image = outlined(image) if kind == "image" else padded(image)
        art["rotated"][key] = image
    return image


def preview_image():
    """Für die Editoren: der Kristall, Spitze nach oben (wie im Spiel groß, mit Rand)"""
    return rotated("image", ANGLES // 4)


_glitter = []


def glitter_images():
    """Die Kristall-Glitzerkörner (pink, gold, lila, rosa, pfirsich, weiß - meist ein Glitzer-Kreuz
    mit weißer Mitte)"""
    if _glitter:
        return _glitter
    for shape, weight in GLITTER_SHAPES:
        rows = shape.split("\n")
        for color in GLITTER_COLORS:
            image = pygame.Surface((len(rows[0]) * GLITTER_PIXEL, len(rows) * GLITTER_PIXEL), pygame.SRCALPHA)
            for y, row in enumerate(rows):
                for x, char in enumerate(row):
                    if char in "LW":
                        image.fill(color if char == "L" else WHITE,
                                   (x * GLITTER_PIXEL, y * GLITTER_PIXEL, GLITTER_PIXEL, GLITTER_PIXEL))
            _glitter.extend([image] * weight)
    return _glitter


class CrystalGlitter(DustParticle):
    """Ein Kristall-Glitzerkorn: schwebt wie Zauberstaub (entities/forest_guard.py), glitzert und verblasst"""

    def __init__(self, x, y, vx, vy, lifetime, drag=2.2):
        super().__init__(x, y, vx, vy, lifetime, drag)
        self.image = random.choice(glitter_images())


def add_particle(particle_system, particle):
    if particle_system is None:
        return
    if hasattr(particle_system, "add"):
        particle_system.add(particle)
    else:
        particle_system.particles.append(particle)


def glitter_burst(particle_system, point, count, speed, lifetime=(0.5, 1.1)):
    """count Glitzerkörner fliegen von point in alle Richtungen auseinander"""
    if particle_system is None:
        return
    for _ in range(count):
        angle = random.uniform(0, 2 * math.pi)
        v = random.uniform(0.3, 1.0) * speed
        add_particle(particle_system, CrystalGlitter(point[0] + random.uniform(-4, 4), point[1] + random.uniform(-4, 4),
                                                     math.cos(angle) * v, math.sin(angle) * v - speed * 0.2,
                                                     random.uniform(*lifetime)))


# ---------------------------------------------------------------- Killer Crystal

class KillerCrystal(ForestGuard):
    """Der Killer Crystal (siehe oben). center = Mitte seines Körpers (er dreht sich um sie)."""

    BODY = 22  # px: sein Körper (rundherum gleich - er dreht sich ja); passt durch 1 Block breite Lücken
    HITBOX_INSET = 3
    STEER = 7.0  # (wendiger als der Waldwächter)
    BRAKE_DISTANCE = 34.0
    SEPARATION = 36.0
    WINDUP_TIME = 0.42  # s aufladen (glüht weiß, zittert), dann zustoßen
    DIVE_MAX_TIME = 0.8
    DIVE_OVERSHOOT = 40.0  # px: so weit schießt er über die Stelle hinaus
    REST_TIME = 0.6  # s außer Atem nach dem Zustoßen (jetzt rammen!)
    RECOIL_TIME = 0.6
    RECOIL_SPEED = 250.0
    HOME_SPEED_FACTOR = 0.7
    PATH_REFRESH = 0.25
    STEER_REFRESH = 0.08
    SLOT_RANGE = (-160.0, -20.0)  # Grad (0 = rechts, -90 = oben): aus dieser Richtung greift er an
    SLOT_APART = 42.0  # Grad: so verschieden sind die Richtungen mehrerer Kristalle mindestens
    SPOT_REFRESH = 0.15  # s: so oft sucht er sich seine Angriffs-Stelle neu
    NEAR = 30.0  # px: so nah an seiner Angriffs-Stelle ist er "in Stellung"
    AIM_WAIT = (0.45, 1.0)  # s in Stellung, bevor er auflädt (zufällig dazwischen)
    TURN_SPEED = 720.0  # Grad pro Sekunde: so schnell dreht er die Spitze zum Stein
    DODGE_TIME = 0.32  # s weicht er aus ...
    DODGE_SPEED = 330.0  # ... so schnell
    DODGE_HEIGHT = 1.2  # Blöcke: nur Dashs, die so nah an seiner Höhe vorbeikommen, weicht er aus
    MAX_LEAD = 0.7  # s: weiter voraus sagt er nicht, wo der Stein ist
    SHINE_EVERY = (1.2, 2.6)  # s zwischen zwei Lichtstreifen
    SHINE_TIME = 0.35  # s: so schnell wandert ein Lichtstreifen über ihn

    def __init__(self, col, row, level):
        super().__init__(col, row, level)
        load_art()
        size = self.BODY
        self.width = self.height = size
        self.position.update(self.center.x - size / 2, self.center.y - size / 2)
        self.bounds = pygame.Rect(self.position.x, self.position.y, size, size)
        self.angle = 90.0  # Grad (90 = Spitze nach oben, 0 = nach rechts)
        self.slot = random.uniform(*self.SLOT_RANGE)  # aus dieser Richtung greift er an
        self.spot = None  # seine Angriffs-Stelle
        self.spot_timer = 0.0
        self.aim_time = 0.0
        self.aim_wait = random.uniform(*self.AIM_WAIT)
        self.dodge_cooldown = 0.0
        self.glitter_timer = random.uniform(0, 0.2)
        self.shine = None  # wandert gerade ein Lichtstreifen über ihn? (Zeit seit Beginn)
        self.shine_timer = random.uniform(*self.SHINE_EVERY)

    # ------------------------------------------------------------------ Ablauf

    def update(self, delta):
        if self.is_dead:
            return
        self.time += delta
        self.state_time += delta
        self.path_timer -= delta
        self.steer_timer -= delta
        self.spot_timer -= delta
        self.dodge_cooldown = max(0.0, self.dodge_cooldown - delta)
        player = self.level.get_player()
        target = pygame.Vector2(player.position.x + player.width / 2, player.position.y + player.height / 2)
        if self.state in ("home", "chase"):
            self._try_dodge(player, target)
        getattr(self, "_" + self.state)(delta, target)
        self._keep_apart(delta)
        self._point_at(target, delta)
        self._sparkle(delta)
        self._update_shine(delta)

    def _home(self, delta, target):
        """An seinem Platz schweben (oder dorthin zurückfliegen), bis der Stein nah kommt"""
        offset = target - self.center
        if abs(offset.x) < config.CRYSTAL_WAKE_RANGE and abs(offset.y) < config.CRYSTAL_WAKE_RANGE_Y:
            self._back_to_chase()
            return
        # (genau an seinen Platz - das Auf und Ab ist nur im Bild, so kann er außerhalb des Bilds schlafen)
        self._fly_to(self.home, config.CRYSTAL_SPEED * self.HOME_SPEED_FACTOR, delta)

    def _chase(self, delta, target):
        """In Stellung fliegen (schräg über den Stein, dahin, wo er gleich ist) - ist die Bahn frei,
        kurz zielen und dann aufladen"""
        if self.center.distance_to(target) > config.CRYSTAL_LOSE_RANGE:
            self._set_state("home")
            return
        player = self.level.get_player()
        lead = self._lead(player, target, config.CRYSTAL_SPEED, limit=0.5)
        self._spread_slot(delta)
        if self.spot_timer <= 0:
            self.spot_timer = self.SPOT_REFRESH * random.uniform(0.8, 1.2)
            self.spot = self._attack_spot(lead, target)
        goal = self.spot if self.spot is not None else lead
        self._fly_to(goal, config.CRYSTAL_SPEED, delta)
        close = self.center.distance_to(target) < config.CRYSTAL_STRIKE_RANGE * 1.15
        ready = (self.spot is not None and self.center.distance_to(self.spot) < self.NEAR) or close
        if ready and self._clear_line(self.center, target):
            self.aim_time += delta
            if self.aim_time >= self.aim_wait:
                self._set_state("windup")
                glitter_burst(self.particle_system, self.center, 6, 60)
        else:
            self.aim_time = max(0.0, self.aim_time - delta * 0.5)

    def _windup(self, delta, target):
        """Aufladen: in der Luft stehen, weiß glühen, zittern - dann zustoßen"""
        self.velocity *= max(0.0, 1.0 - 9.0 * delta)
        self._move(delta)
        if self.state_time < self.WINDUP_TIME:
            return
        aim = self._lead(self.level.get_player(), target, config.CRYSTAL_LUNGE_SPEED)
        offset = aim - self.center
        if offset.length() < 1 or not self._clear_line(self.center, target):
            self._back_to_chase()  # der Stein ist weg (z.B. hinter eine Wand gelaufen)
            return
        self.dive_direction = offset.normalize()
        self.dive_left = offset.length() + self.DIVE_OVERSHOOT
        self._set_state("dive")
        back = self.center - self.dive_direction * 10
        glitter_burst(self.particle_system, back, 10, 110)

    def _dive(self, delta, target):
        """Wie ein Pfeil geradeaus - bis er ankommt oder an einen Block stößt"""
        self.velocity = self.dive_direction * config.CRYSTAL_LUNGE_SPEED
        before = pygame.Vector2(self.center)
        self._move(delta)
        self.dive_left -= self.center.distance_to(before)
        if self.dive_left <= 0 or self.blocked or self.state_time > self.DIVE_MAX_TIME:
            self.velocity *= 0.25
            self._set_state("rest")

    def _dodge(self, delta, target):
        """Einem Dash ausweichen (nach oben oder unten)"""
        self.velocity *= max(0.0, 1.0 - 3.0 * delta)
        self._move(delta)
        if self.state_time >= self.DODGE_TIME:
            self._back_to_chase()

    def _back_to_chase(self):
        super()._back_to_chase()
        self.aim_time = 0.0
        self.aim_wait = random.uniform(*self.AIM_WAIT)
        self.spot_timer = 0.0
        if self.level.get_player() is not None:
            # Angriffs-Richtung: von der Seite, auf der er gerade ist (er fliegt nicht um den Stein herum)
            player = self.level.get_player()
            offset = self.center - pygame.Vector2(player.position.x + player.width / 2,
                                                  player.position.y + player.height / 2)
            if offset.length() > 1:
                angle = math.degrees(math.atan2(offset.y, offset.x))
                if angle > 90:
                    angle -= 360  # links unten zählt als links (-180), nicht als +180
                self.slot = max(self.SLOT_RANGE[0], min(self.SLOT_RANGE[1], angle))

    # ------------------------------------------------------------------ Schlau sein

    def _lead(self, player, target, speed, limit=None):
        """Wo der Stein gleich ist (wenn er so weiterläuft): so lange voraus, wie er bis dorthin
        braucht - höchstens MAX_LEAD (oder limit) Sekunden"""
        run = pygame.Vector2(player.velocity.x, player.velocity.y * 0.3)  # Sprünge sagt er kaum voraus
        time = min(limit or self.MAX_LEAD, self.center.distance_to(target) / max(1.0, speed))
        point = target + run * time * config.CRYSTAL_LEAD
        point.x = max(self.width, min(self.level.pixel_width - self.width, point.x))
        point.y = max(self.height, min(self.level.pixel_height - self.height, point.y))
        return point

    def _spread_slot(self, delta):
        """Mehrere Kristalle kesseln den Stein ein: Ihre Angriffs-Richtungen schieben sich auseinander"""
        for other in self.level.get_guards():
            if other is self or other.is_dead or not isinstance(other, KillerCrystal) or other.state == "home":
                continue
            diff = self.slot - other.slot
            if abs(diff) < self.SLOT_APART:
                side = 1 if diff > 0 or (diff == 0 and id(self) > id(other)) else -1
                self.slot += side * (self.SLOT_APART - abs(diff)) * min(1.0, 3.0 * delta)
        low, high = self.SLOT_RANGE
        self.slot = max(low, min(high, self.slot))

    def _attack_spot(self, lead, target):
        """Seine Angriffs-Stelle: in seiner Richtung (slot) CRYSTAL_STRIKE_RANGE vor dem Stein - mit
        Platz für ihn und freier Bahn zum Stein. Ist dort kein Platz, etwas näher oder etwas
        gedreht. None, wenn nichts passt (dann fliegt er direkt hin)."""
        low, high = self.SLOT_RANGE
        reach = config.CRYSTAL_STRIKE_RANGE
        for distance in (reach, reach * 0.75, reach * 0.5):
            for turn in (0, 25, -25, 55, -55):
                angle = math.radians(max(low, min(high, self.slot + turn)))
                point = lead + pygame.Vector2(math.cos(angle), math.sin(angle)) * distance
                if self._box_free(point) and self._clear_line(point, target):
                    return point
        return None

    def _try_dodge(self, player, target):
        """Dasht der Stein auf ihn zu: nach oben (oder unten) ausweichen"""
        if self.dodge_cooldown > 0 or not player.is_ramming():
            return False
        direction = player.locked_dash_direction.get_value() if player.locked_dash_direction else 0
        dx, dy = self.center.x - target.x, self.center.y - target.y
        if direction * dx <= 0 or abs(dx) > config.CRYSTAL_DODGE_RANGE or abs(dy) > self.DODGE_HEIGHT * config.BLOCK_SIZE:
            return False
        first = -1 if dy <= 0 else 1  # ist er etwas höher als der Stein: nach oben, sonst nach unten
        for sign in (first, -first):
            if all(self._box_free(self.center + pygame.Vector2(0, sign * step)) for step in (16, 32, 48)):
                self.velocity.update(direction * 50, sign * self.DODGE_SPEED)
                self.dodge_cooldown = config.CRYSTAL_DODGE_COOLDOWN
                self._set_state("dodge")
                glitter_burst(self.particle_system, self.center, 8, 90)
                return True
        return False

    def can_hurt(self):
        return not self.is_dead and self.state != "recoil"

    def die(self):
        """Gerammt: Er zerspringt in glitzernde Splitter"""
        if self.is_dead:
            return
        self.is_dead = True
        sound_effects.play_at("crystal_shatter", self.center.x, self.center.y, volume=0.5, limit=3)
        particles = self.particle_system
        if particles is None:
            return
        glitter_burst(particles, self.center, 26, 170, lifetime=(0.6, 1.4))
        for _ in range(14):  # Splitter (fallen herunter)
            angle = random.uniform(0, 2 * math.pi)
            v = random.uniform(90, 230)
            particles.spawn_particle(self.center.x + random.uniform(-6, 6), self.center.y + random.uniform(-6, 6),
                                     random.choice(COLORS + [WHITE]), vx=math.cos(angle) * v,
                                     vy=math.sin(angle) * v - 120, lifetime=random.uniform(0.35, 0.7),
                                     size=random.uniform(2.5, 4.5), gravity=520.0)

    # ------------------------------------------------------------------ Aussehen

    def _point_at(self, target, delta):
        """Die Spitze dreht sich zum Stein (schnell, aber nicht ruckartig)"""
        offset = target - self.center
        if offset.length() < 1:
            return
        wanted = math.degrees(math.atan2(-offset.y, offset.x))
        turn = (wanted - self.angle + 180) % 360 - 180
        step = self.TURN_SPEED * delta
        self.angle = (self.angle + max(-step, min(step, turn))) % 360

    def tip(self):
        """Wohin die Spitze zeigt (Richtung, Länge 1)"""
        a = math.radians(self.angle)
        return pygame.Vector2(math.cos(a), -math.sin(a))

    def _sparkle(self, delta):
        """Glitzer-Spur: je schneller er fliegt, desto mehr (hinten heraus)"""
        if self.particle_system is None:
            return
        speed = self.velocity.length()
        rate = 4.0 + min(70.0, speed * 0.25)  # (bei 165 px/s gut 45 Glitzer pro Sekunde)
        self.glitter_timer -= delta * rate
        back = self.center - self.tip() * 9
        while self.glitter_timer <= 0:
            self.glitter_timer += random.uniform(0.6, 1.4)
            add_particle(self.particle_system, CrystalGlitter(
                back.x + random.uniform(-5, 5), back.y + random.uniform(-5, 5),
                -self.velocity.x * 0.15 + random.uniform(-25, 25), -self.velocity.y * 0.15 + random.uniform(-25, 15),
                random.uniform(0.5, 1.0)))

    def _update_shine(self, delta):
        """Ab und zu wandert ein Lichtstreifen über ihn"""
        if self.shine is not None:
            self.shine += delta
            if self.shine >= self.SHINE_TIME:
                self.shine = None
            return
        self.shine_timer -= delta
        if self.shine_timer <= 0:
            self.shine = 0.0
            self.shine_timer = random.uniform(*self.SHINE_EVERY)

    def render(self, surface, camera_offset):
        if self.is_dead:
            return
        art = load_art()
        x = self.center.x - camera_offset[0]
        y = self.center.y - camera_offset[1]
        if self.state == "windup":
            x += math.sin(self.time * 80.0) * 1.5  # zittert beim Aufladen
            y += math.cos(self.time * 67.0) * 1.0
        elif self.state not in ("dive", "dodge"):
            y += math.sin(self.time * 4.0) * 2.0  # sanftes Auf und Ab
        if self.state == "windup":
            light = art["light"]["windup"]
        elif self.state == "dive":
            light = art["light"]["dive"]
        else:
            light = art["light"]["high" if math.sin(self.time * 3.0) > 0 else "low"]
        surface.blit(light, (int(x - light.get_width() / 2), int(y - light.get_height() / 2)),
                     special_flags=pygame.BLEND_RGB_ADD)
        index = int(round(self.angle / (360.0 / ANGLES))) % ANGLES
        image = rotated("image", index)
        spot = (int(x - image.get_width() / 2), int(y - image.get_height() / 2))
        surface.blit(image, spot)
        if self.shine is not None:
            frame = min(SHINE_FRAMES - 1, int(self.shine / self.SHINE_TIME * SHINE_FRAMES))
            surface.blit(rotated("shine", index, frame), spot)
        if self.state == "windup":  # glüht beim Aufladen immer heller weiß
            white = rotated("white", index)
            white.set_alpha(int(60 + 170 * min(1.0, self.state_time / self.WINDUP_TIME)))
            surface.blit(white, spot)
            white.set_alpha(None)
