"""
SLIMERS MINION (assets/minion1.png und minion2.png - Martins Bilder): Lord Slimers kleiner Helfer, ein roter
Schleim in einer kleinen fliegenden Untertasse mit Düsenfeuer. Er gehört in die Raumstation (Welt 6):
Martin setzt ihn im Level-Editor (Taste Y), im Level-Maker gibt es ihn, sobald Welt 6 geschafft ist.
THE CORRUPTOR beschwört auch welche (entities/corruptor.py).

So jagt er den Stein:
- Er schwebt an seinem Platz, bis der Stein nah kommt (config.MINION_WAKE_RANGE).
- Dann fliegt er auf den Stein zu - um Blöcke herum (er sucht sich einen Weg wie der Waldwächter) -
  bis auf ein paar Blöcke heran (config.MINION_KEEP_DISTANCE), etwas über ihn.
- Von dort schießt er Lord Slimers rote Kugeln (entities/boss.py: BossShot) auf den Stein: Vorher
  glüht er rot auf, und rote Funken werden in ihn hineingesogen - dann knallt es, die Kugel fliegt
  los, und der Rückstoß wirft ihn ein Stück zurück. Er schießt nur, wenn keine Wand dazwischen ist
  (seine Kugeln zerplatzen an Blöcken). Die Kugeln kosten ein Leben - im Dash zerplatzen sie.
- Berührt er den Stein, kostet das ein Leben, und er prallt zurück.
- EIN Schlag erledigt ihn: Rammen (oder unschlagbar berühren) - die Untertasse fliegt in Stücke,
  roter Schleim spritzt.
- Rennt der Stein weit weg (config.MINION_LOSE_RANGE), fliegt er zurück an seinen Platz.

Seine zwei Bilder wechseln so schnell wie bei Lord Slimer (config.MINION_FRAME_TIME): Das Feuer
flackert. Aus der Düse sprühen Funken, und sie leuchtet orange.

Im Spiel ist er ein Waldwächter mit anderem Kopf (entities/forest_guard.py), wie der Killer Crystal:
Er steht in level.guards, fliegt um Blöcke, Gleitsteine und andere Gegner herum. In der Level-Datei
steht er bei den Wächtern mit "minion" dahinter (world/level_file.py). Seine Kugeln fliegen in
level.enemy_shots - so fliegen sie weiter, auch wenn er schon erledigt ist (der GameScreen bewegt
sie: update_shots, render_shots).
"""
import math
import random
import pygame
from entities.forest_guard import ForestGuard, make_light
from entities.boss import BossShot, make_glow, RED, DARK_RED, WHITE_HOT, SPARK_COLORS
from sprite_manager import SpriteManager
import config
import sound_effects

# Farben aus minion1.png
SLIME = (255, 0, 85)
SLIME_DARK = (196, 0, 65)
SLIME_DEEP = (153, 0, 48)
METAL = [(70, 70, 70), (115, 115, 115), (180, 180, 180)]  # die Untertasse
FLAME = [(255, 0, 13), (255, 126, 0), (255, 242, 0)]  # das Düsenfeuer
GOO = [SLIME, SLIME_DARK, (255, 130, 175)]  # spritzt beim Zerplatzen (wie bei den Schleimen)

# Der Körper in minion1.png (Grafik-Pixel): Schleim und Untertasse - darunter (ab Zeile 16) das Feuer
BODY = pygame.Rect(2, 1, 24, 15)
NOZZLE = (14.0, 17.0)  # hier kommt das Feuer aus der Untertasse
MUZZLE = 16  # px vor seiner Mitte (in Schussrichtung) kommt die Kugel heraus
HITBOX = (40, 26)  # px: so groß ist er für den Stein (Schleim und Untertasse, etwas kleiner als das Bild)
GLOW_STEPS = 6  # so viele Stufen hat das rote Aufglühen vor dem Schuss
SHOT_SOUND = "minion_shot"
BOOM_SOUND = "minion_boom"

_art = {}


def load_art():
    """Seine Bilder: {"frames": {False: [nach links], True: [nach rechts]} (None, wenn sie fehlen),
    "body_center": Mitte des Körpers im Bild (px), "body_size", "nozzle", "light", "glow"}.
    Die Bilder schauen nach links (das Auge ist links)."""
    if _art:
        return _art
    scale = config.MINION_SPRITE_SCALE
    frames = SpriteManager().get_sprite("minion_frames") or []
    _art["light"] = make_light(5, 4, (255, 120, 20), 0.2)  # die Düse leuchtet orange
    _art["glow"] = [make_glow(12, 3, RED, int(200 * (i + 1) / GLOW_STEPS)) for i in range(GLOW_STEPS)]
    if not frames:
        size = config.BLOCK_SIZE
        _art.update(frames=None, body_center=(size / 2, size / 2), body_size=(size * 0.75, size * 0.6),
                    nozzle=(size / 2, size * 0.8), image_size=(size, size))
        return _art
    body = BODY if frames[0].get_size() == (28, 28) else frames[0].get_bounding_rect()
    left = [pygame.transform.scale(f, (f.get_width() * scale, f.get_height() * scale)) for f in frames]
    right = [pygame.transform.flip(f, True, False) for f in left]
    _art.update(frames={False: left, True: right},
                body_center=((body.x + body.width / 2) * scale, (body.y + body.height / 2) * scale),
                body_size=(body.width * scale, body.height * scale),
                nozzle=(NOZZLE[0] * scale, NOZZLE[1] * scale),
                image_size=left[0].get_size())
    return _art


def preview_image():
    """Für die Editoren: das erste Bild (nach links schauend) - None, wenn es fehlt"""
    frames = load_art()["frames"]
    return None if frames is None else frames[False][0]


# ---------------------------------------------------------------- die Kugeln (für alle Minions)

def update_shots(level, delta, particle_system=None):
    """Die roten Kugeln der Minions bewegen (GameScreen; auf der Raumstation mit halber Zeit) -
    zerplatzte geben rote Funken"""
    for shot in level.enemy_shots:
        shot.update(delta)
        if shot.popped:
            shot.popped = False
            if particle_system is not None:
                for _ in range(8):
                    angle = random.uniform(0, 2 * math.pi)
                    v = random.uniform(30, 90)
                    particle_system.spawn_particle(shot.position.x, shot.position.y, random.choice([RED, DARK_RED, WHITE_HOT]),
                                                   vx=math.cos(angle) * v, vy=math.sin(angle) * v,
                                                   lifetime=random.uniform(0.25, 0.5), size=random.uniform(2, 3.5),
                                                   gravity=150.0)
    level.enemy_shots = [shot for shot in level.enemy_shots if not shot.is_dead]


def render_shots(level, surface, camera_offset):
    """Die Kugeln, die man gerade sieht"""
    left, top = camera_offset
    width, height = surface.get_size()
    for shot in level.enemy_shots:
        x, y = shot.position
        if left - 40 < x < left + width + 40 and top - 40 < y < top + height + 40:
            shot.render(surface, camera_offset)


# ---------------------------------------------------------------- der Minion

class SlimerMinion(ForestGuard):
    """Lord Slimers kleiner Helfer (siehe oben). center/width/height = sein Körper (Schleim und
    Untertasse - für Blöcke schmaler, damit er durch 1 Block breite Lücken passt)."""

    KIND = "minion"
    STEER = 3.5  # er fliegt gemütlicher als der Waldwächter (eine Untertasse, kein Flügel)
    RECOIL_TIME = 0.6
    KICK = 90.0  # px/s Rückstoß beim Schuss
    SPARK_INTERVAL = 0.05  # s: so oft sprüht ein Funke aus der Düse

    def __init__(self, col, row, level):
        super().__init__(col, row, level)
        art = load_art()
        size = config.BLOCK_SIZE
        self.width = min(art["body_size"][0], size - 8)  # passt immer durch eine 1 Block breite Lücke
        self.height = min(art["body_size"][1], size - 4)
        self.bounds = pygame.Rect(0, 0, int(self.width), int(self.height))
        self.position.update(self.center.x - self.width / 2, self.center.y - self.height / 2)
        self.update_bounds()
        self.frame_timer = random.uniform(0, config.MINION_FRAME_TIME)
        self.keep = random.uniform(*config.MINION_KEEP_DISTANCE)  # so nah kommt er heran
        self.side = random.choice((-1, 1))  # von dieser Seite (wechselt, wenn der Stein vorbeiläuft)
        self.shot_cooldown = random.uniform(0.6, 1.4)  # (nicht alle schießen gleichzeitig)
        self.spark_timer = 0.0
        self.suck_timer = 0.0
        self.flash = 0.0  # nach dem Schuss: leuchtet noch (1 -> 0)

    # ------------------------------------------------------------------ Ablauf

    def update(self, delta):
        if self.is_dead:
            return
        self.shot_cooldown -= delta
        self.flash = max(0.0, self.flash - delta * 3.0)
        super().update(delta)  # (ruft _home / _chase / _charge / _recoil, _animate, _drop_leaves)

    def _home(self, delta, target):
        """An seinem Platz schweben (oder dorthin zurückfliegen) - bis der Stein nah kommt"""
        offset = target - self.center
        if abs(offset.x) < config.MINION_WAKE_RANGE and abs(offset.y) < config.MINION_WAKE_RANGE_Y:
            self._back_to_chase()
            return
        self._fly_to(self.home, config.MINION_SPEED * self.HOME_SPEED_FACTOR, delta)

    def _chase(self, delta, target):
        """Auf den Stein zufliegen (bis auf ein paar Blöcke) - und schießen, wenn die Bahn frei ist"""
        if self.center.distance_to(target) > config.MINION_LOSE_RANGE:
            self._set_state("home")
            return
        self._fly_to(self._attack_spot(target), config.MINION_SPEED, delta)
        if self.shot_cooldown <= 0 and self._can_shoot(target):
            self._set_state("charge")

    def _charge(self, delta, target):
        """Rot aufglühen (Funken werden hineingesogen) - dann schießen"""
        self.velocity *= max(0.0, 1.0 - 5.0 * delta)
        self._move(delta)
        self._suck_sparks(delta)
        if self.state_time < config.MINION_CHARGE_TIME:
            return
        if self._can_shoot(target):
            self._fire(target)
        else:
            self.shot_cooldown = 0.4  # der Stein ist hinter einer Wand verschwunden: gleich nochmal
        self._back_to_chase()

    def _back_to_chase(self):
        super()._back_to_chase()
        self.keep = random.uniform(*config.MINION_KEEP_DISTANCE)

    def _attack_spot(self, target):
        """Wohin er fliegt: ein paar Blöcke neben den Stein (auf seiner Seite), etwas darüber - wenn dort
        kein Platz ist, näher heran oder niedriger, notfalls direkt zum Stein"""
        size = config.BLOCK_SIZE
        if abs(self.center.x - target.x) > 30:
            self.side = 1 if self.center.x > target.x else -1  # (bleibt auf seiner Seite)
        for keep in (self.keep, self.keep * 0.6, self.keep * 1.4):
            for above in (config.MINION_HOVER_ABOVE, config.MINION_HOVER_ABOVE * 0.5, 0.0):
                for side in (self.side, -self.side):
                    spot = pygame.Vector2(target.x + side * keep, target.y - above * size)
                    if self._box_free(spot) and self._clear_line(spot, target):
                        return spot
        return pygame.Vector2(target)

    # ---------------------------------------------------------------- Schießen

    def _can_shoot(self, target):
        """Ist der Stein nah genug und keine Wand dazwischen? (die Kugeln zerplatzen an Blöcken)"""
        offset = target - self.center
        if offset.length() > config.MINION_RANGE or offset.length() < 1:
            return False
        steps = max(1, int(offset.length() // 8))
        size = config.BLOCK_SIZE
        for i in range(1, steps):
            point = self.center + offset * (i / steps)
            if self.level.is_solid_at(int(point.x // size), int(point.y // size)):
                return False
        return True

    def _aim(self, target):
        """Richtung zum Stein - etwas vorgehalten (dahin, wo er gleich ist)"""
        player = self.level.get_player()
        aim = pygame.Vector2(target)
        flight = (aim - self.center).length() / config.MINION_SHOT_SPEED
        aim.x += player.velocity.x * config.MINION_SHOT_LEAD * min(flight, 1.0)
        direction = aim - self.center
        return direction.normalize() if direction.length() > 1 else pygame.Vector2(-1 if not self.facing_right else 1, 0)

    def _fire(self, target):
        direction = self._aim(target)
        origin = self.center + direction * MUZZLE
        velocity = direction * config.MINION_SHOT_SPEED
        self.level.enemy_shots.append(BossShot(origin.x, origin.y, velocity.x, velocity.y, self.level))
        self.velocity -= direction * self.KICK  # Rückstoß
        self.flash = 1.0
        self.shot_cooldown = random.uniform(*config.MINION_SHOT_INTERVAL)
        sound_effects.play(SHOT_SOUND, volume=0.35, limit=2)
        if self.particle_system is not None:  # Mündungsfeuer in Schussrichtung
            angle = math.atan2(direction.y, direction.x)
            for _ in range(8):
                a = angle + random.uniform(-0.6, 0.6)
                v = random.uniform(60, 170)
                self.particle_system.spawn_particle(origin.x, origin.y, random.choice(SPARK_COLORS),
                                                    vx=math.cos(a) * v, vy=math.sin(a) * v,
                                                    lifetime=random.uniform(0.1, 0.25), size=random.uniform(1.5, 2.5),
                                                    gravity=0.0)

    def _suck_sparks(self, delta):
        """Beim Aufladen: rote Funken fliegen von außen in ihn hinein"""
        self.suck_timer -= delta
        if self.particle_system is None or self.suck_timer > 0:
            return
        self.suck_timer = 0.04
        angle = random.uniform(0, 2 * math.pi)
        distance = random.uniform(22, 32)
        life = random.uniform(0.15, 0.22)
        c = self.center
        self.particle_system.spawn_particle(c.x + math.cos(angle) * distance, c.y + math.sin(angle) * distance,
                                            random.choice([RED, (255, 90, 70), WHITE_HOT]),
                                            vx=-math.cos(angle) * distance / life, vy=-math.sin(angle) * distance / life,
                                            lifetime=life, size=random.uniform(1.2, 2.0), gravity=0.0)

    def charge(self):
        """Wie stark er gerade rot glüht: 0 .. 1 (beim Aufladen immer mehr, beim Schuss ganz)"""
        if self.state == "charge":
            return max(self.flash, min(1.0, self.state_time / config.MINION_CHARGE_TIME) ** 1.5)
        return self.flash

    # ------------------------------------------------------- Stein berührt / gerammt

    def get_hitbox(self):
        w, h = HITBOX
        return pygame.Rect(int(self.center.x - w / 2), int(self.center.y - h / 2), w, h)

    def die(self):
        """Ein Schlag: Die Untertasse fliegt in Stücke, roter Schleim spritzt, die Düse verpufft"""
        if self.is_dead:
            return
        self.is_dead = True
        sound_effects.play(BOOM_SOUND, volume=0.6, limit=3)
        particles = self.particle_system
        if particles is None:
            return
        c = self.center
        for colors, count, speed, gravity, size in ((METAL, 14, 200, 700.0, (2.5, 4.5)),  # Blechstücke
                                                    (GOO, 16, 170, 500.0, (2.5, 4.0)),  # Schleim
                                                    (FLAME + [WHITE_HOT], 12, 230, 0.0, (1.5, 3.0))):  # Funken
            for _ in range(count):
                angle = random.uniform(0, 2 * math.pi)
                v = random.uniform(0.35, 1.0) * speed
                particles.spawn_particle(c.x + random.uniform(-8, 8), c.y + random.uniform(-6, 6), random.choice(colors),
                                         vx=math.cos(angle) * v, vy=math.sin(angle) * v - 60,
                                         lifetime=random.uniform(0.35, 0.8), size=random.uniform(*size),
                                         gravity=gravity)

    # ---------------------------------------------------------------- Zeichnen

    def _animate(self, delta):
        """Das Feuer flackert: so schnell wie bei Lord Slimer zwischen den beiden Bildern wechseln"""
        self.frame_timer += delta
        if self.frame_timer >= config.MINION_FRAME_TIME:
            self.frame_timer %= config.MINION_FRAME_TIME
            self.frame += 1

    def _drop_leaves(self, delta):
        """(statt Blättern) Funken sprühen aus der Düse nach unten"""
        self.spark_timer -= delta
        if self.particle_system is None or self.spark_timer > 0:
            return
        self.spark_timer = self.SPARK_INTERVAL * random.uniform(0.7, 1.4)
        x, y = self._nozzle_point()
        self.particle_system.spawn_particle(x + random.uniform(-3, 3), y + 6, random.choice(FLAME),
                                            vx=random.uniform(-25, 25) - self.velocity.x * 0.2,
                                            vy=random.uniform(60, 130), lifetime=random.uniform(0.12, 0.3),
                                            size=random.uniform(1.5, 2.8), gravity=0.0)

    def _draw_offset(self):
        """Wie weit das Bild gerade versetzt ist: sanftes Auf und Ab - beim Aufladen zittert er"""
        if self.state == "charge":
            return math.sin(self.time * 70.0) * 1.2, 0.0
        return 0.0, math.sin(self.time * 4.0) * 2.0

    def _image_origin(self, art, x, y):
        """Linke obere Ecke des Bilds, wenn seine Körpermitte bei (x, y) ist"""
        body_x, body_y = art["body_center"]
        if self.facing_right:
            body_x = art["image_size"][0] - body_x
        return x - body_x, y - body_y

    def _nozzle_point(self):
        art = load_art()
        dx, dy = self._draw_offset()
        left, top = self._image_origin(art, self.center.x + dx, self.center.y + dy)
        nx, ny = art["nozzle"]
        if self.facing_right:
            nx = art["image_size"][0] - nx
        return left + nx, top + ny

    def render(self, surface, camera_offset):
        if self.is_dead:
            return
        art = load_art()
        dx, dy = self._draw_offset()
        x = self.center.x - camera_offset[0] + dx
        y = self.center.y - camera_offset[1] + dy
        nozzle = self._nozzle_point()
        light = art["light"]  # die Düse leuchtet orange
        surface.blit(light, (int(nozzle[0] - camera_offset[0] - light.get_width() / 2),
                             int(nozzle[1] - camera_offset[1] + 8 - light.get_height() / 2)),
                     special_flags=pygame.BLEND_RGB_ADD)
        heat = self.charge()
        if heat > 0.05:  # glüht rot auf (vor dem Schuss)
            glow = art["glow"][min(GLOW_STEPS - 1, int(heat * GLOW_STEPS))]
            surface.blit(glow, (int(x - glow.get_width() / 2), int(y - glow.get_height() / 2)))
        frames = art["frames"]
        if frames is None:  # ohne Bilder: rote Untertasse
            rect = pygame.Rect(0, 0, int(self.width), int(self.height))
            rect.center = (int(x), int(y))
            pygame.draw.ellipse(surface, METAL[1], rect)
            pygame.draw.circle(surface, SLIME, (rect.centerx, rect.top + 4), 6)
            return
        images = frames[self.facing_right]
        image = images[self.frame % len(images)]
        left, top = self._image_origin(art, x, y)
        surface.blit(image, (int(left), int(top)))
