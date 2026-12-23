"""
Verdächtiger Lotus (assets/suspicious_lotus.png): wohnt in einem Feld "verdächtiges Wasser".

- Er wartet unter Wasser (schaukelt leicht, ab und zu steigen Blasen auf - verdächtig!).
- Kommt der Stein nah heran, springt er senkrecht heraus, weit über den Stein hinaus
  (config.LOTUS_MIN_JUMP bis LOTUS_MAX_JUMP) - und zwar durch alle Blöcke hindurch.
- Danach fällt er kopfüber zurück, taucht wieder unter und wartet kurz (config.LOTUS_COOLDOWN).
- Berührt er den Stein, während er draußen ist, verliert der Stein ein Leben.
  Rammt der Stein ihn, ist er erledigt (wie die Schleime).
- Durch andere Gegner springt er nicht hindurch (systems/enemy_bodies.py): Ist beim Hochspringen
  einer über ihm, stößt er sich den Kopf und fällt zurück. Ist beim Herunterfallen einer unter
  ihm, bleibt er auf ihm liegen, bis der Weg frei ist.
"""
import math
import random
import pygame
from entities.game_object import GameObject
from sprite_manager import SpriteManager
from systems import enemy_bodies
import config
import sound_effects


class Lotus(GameObject):
    HITBOX_INSET = 4  # px: Hitbox etwas kleiner als das Bild (fair beim Ausweichen)
    SINK = 4  # px: so tief liegt er in seinem Wasserfeld
    BUBBLE_INTERVAL = (0.5, 1.4)  # s zwischen zwei Blasen
    WATER_COLORS = [(184, 226, 255), (84, 158, 244), (230, 245, 255)]

    _sprites = None  # (aufrecht, kopfüber) - einmal geladen, von allen geteilt

    @classmethod
    def make_sprite(cls):
        """Lotus-Bild auf Blockgröße (wie die Steine: 14 x 14 Pixel -> 32 x 32), None ohne Bild"""
        image = SpriteManager().get_sprite("lotus")
        if image is None:
            return None
        size = int(config.BLOCK_SIZE)
        return pygame.transform.scale(image, (size, size))

    def __init__(self, col, row, level):
        if Lotus._sprites is None:
            up = Lotus.make_sprite()
            Lotus._sprites = (up, pygame.transform.flip(up, False, True) if up is not None else None)
        size = config.BLOCK_SIZE
        self.rest_x = col * size
        self.rest_y = row * size + self.SINK
        super().__init__(self.rest_x, self.rest_y, size, size)
        self.level = level
        self.home = (col, row)
        self.is_dead = False
        self.is_out = False  # gerade draußen (springt) - nur dann ist er gefährlich
        self.cooldown = random.uniform(0.0, 0.6)
        self.bubble_timer = random.uniform(*self.BUBBLE_INTERVAL)
        self.time = random.uniform(0, 10)  # fürs Schaukeln
        self.particle_system = None  # wird vom GameScreen gesetzt
        # Wasseroberfläche über ihm (für den Platscher beim Auftauchen und Untertauchen)
        top = row
        while (col, top - 1) in level.water_cells:
            top -= 1
        self.surface_y = top * size
        self.update_bounds()

    def set_particle_system(self, particle_system):
        self.particle_system = particle_system

    # ------------------------------------------------------------------ Ablauf

    def update(self, delta):
        if self.is_dead:
            return
        self.time += delta
        if not self.is_out:
            self.cooldown -= delta
            self.position.y = self.rest_y + math.sin(self.time * 2.2) * 1.5  # schaukeln
            self._bubbles(delta)
            if self.cooldown <= 0 and self._player_near():
                self._jump()
        else:
            was_above = self.position.y + self.height / 2 < self.surface_y
            self._fly(self.velocity.y * delta)
            self.velocity.y += self._gravity() * delta
            now_above = self.position.y + self.height / 2 < self.surface_y
            if was_above != now_above:
                self._splash()  # aus dem Wasser raus / wieder rein
            if self.velocity.y > 0 and self.position.y >= self.rest_y:
                # wieder zu Hause angekommen: untertauchen und kurz ausruhen
                self.position.y = self.rest_y
                self.velocity.y = 0
                self.is_out = False
                self.cooldown = config.LOTUS_COOLDOWN
        self.update_bounds()

    def _fly(self, step):
        """Senkrecht um step weiter - aber nicht in einen anderen Gegner hinein (dann bündig davor
        anhalten; nach oben: Kopf gestoßen, er fällt zurück)"""
        inset = self.HITBOX_INSET
        left, right = self.position.x + inset, self.position.x + self.width - inset
        top, bottom = self.position.y + inset, self.position.y + self.height - inset
        inside = [owner for owner, _, _ in enemy_bodies.hits(self.level, (left, top, right, bottom), skip=(self,))]
        hits = enemy_bodies.hits(self.level, (left, top + step, right, bottom + step), skip=(self,) + tuple(inside))
        if not hits:
            self.position.y += step
            return
        if step < 0:
            self.position.y = max(body[3] for _, _, body in hits) - inset
            self.velocity.y = max(self.velocity.y, 0.0)
        else:
            self.position.y = min(body[1] for _, _, body in hits) - self.height + inset
            self.velocity.y = 0.0

    def _here(self):
        """Seine Mitte, da wo er gerade ist (beim Springen hoch über dem Wasser)"""
        return self.position.x + self.width / 2, self.position.y + self.height / 2

    def _center(self):
        """Seine Mitte zu Hause (unter Wasser) - fürs Auslösen des Sprungs"""
        return self.position.x + self.width / 2, self.rest_y + self.height / 2

    def _player_near(self):
        player = self.level.get_player()
        cx, cy = self._center()
        dx = abs(player.position.x + player.width / 2 - cx)
        above = cy - (player.position.y + player.height / 2)  # > 0: Stein ist weiter oben
        return dx <= config.LOTUS_TRIGGER_RANGE_X and -config.BLOCK_SIZE * 2 <= above <= config.LOTUS_TRIGGER_RANGE_Y

    def _jump(self):
        """Senkrecht hochspringen - hoch über den Stein hinaus (mindestens LOTUS_MIN_JUMP)"""
        player = self.level.get_player()
        _, cy = self._center()
        wanted = cy - (player.position.y + player.height / 2) + config.LOTUS_JUMP_ABOVE_PLAYER
        height = max(config.LOTUS_MIN_JUMP, min(config.LOTUS_MAX_JUMP, wanted))
        self.velocity.y = -math.sqrt(2 * self._gravity() * height)
        self.is_out = True
        x, y = self._center()
        sound_effects.play_at("splash", x, y, volume=0.4, limit=2)  # springt aus dem Wasser

    def _gravity(self):
        """Raumstation (Welt 6): schwache Schwerkraft wie im Wasser - er springt genauso hoch,
        aber langsamer (wie in Zeitlupe)"""
        if getattr(self.level, "space", False):
            return config.GRAVITY * config.WATER_GRAVITY_FACTOR
        return config.GRAVITY

    def is_dangerous(self):
        """Nur draußen (beim Springen) tut er dem Stein weh - unter Wasser nicht"""
        return self.is_out and not self.is_dead

    def get_hitbox(self):
        return self.bounds.inflate(-2 * self.HITBOX_INSET, -2 * self.HITBOX_INSET)

    def die(self):
        """Gerammt: sein eigenes Plopp (lotus_pop), Blütenblätter fliegen - genau da, wo er gerade ist
        (kein Wasserspritzer: er ist ja gerade draußen)"""
        if not self.is_dead:
            x, y = self._here()
            sound_effects.play_at("lotus_pop", x, y, volume=0.6, limit=3)
            self._burst()
        self.is_dead = True  # kein Wasserspritzer: er ist ja gerade draußen, nicht im Wasser

    # ---------------------------------------------------------------- Partikel

    _petal_colors = None

    @classmethod
    def petal_colors(cls):
        """Die Farben aus seinem Bild (für die Blütenblätter beim Zerplatzen)"""
        if cls._petal_colors is None:
            image = cls._sprites[0] if cls._sprites else None
            colors = set()
            if image is not None:
                for x in range(0, image.get_width(), 2):
                    for y in range(0, image.get_height(), 2):
                        pixel = image.get_at((x, y))
                        if pixel.a > 200:
                            colors.add(tuple(pixel)[:3])
            cls._petal_colors = sorted(colors) or [(255, 150, 200), (120, 200, 90)]
        return cls._petal_colors

    def _burst(self):
        """Gerammt: er zerplatzt in Blütenblätter (in seinen Farben) - kein Wasserspritzer, er ist ja
        gerade draußen, nicht im Wasser"""
        if self.particle_system is None:
            return
        x, y = self._here()
        colors = self.petal_colors()
        for _ in range(24):
            angle = random.uniform(0, 2 * math.pi)
            v = random.uniform(70, 230)
            self.particle_system.spawn_particle(x + random.uniform(-6, 6), y + random.uniform(-6, 6), random.choice(colors),
                                                vx=math.cos(angle) * v, vy=math.sin(angle) * v - 90,
                                                lifetime=random.uniform(0.5, 0.9), size=random.uniform(2.5, 4.5),
                                                gravity=420.0)

    def _bubbles(self, delta):
        """Ab und zu steigt eine Blase auf - so merkt man, dass in dem Wasser etwas wohnt"""
        self.bubble_timer -= delta
        if self.bubble_timer > 0 or self.particle_system is None:
            return
        self.bubble_timer = random.uniform(*self.BUBBLE_INTERVAL)
        x = self.position.x + random.uniform(8, self.width - 8)
        rise = max(8.0, self.position.y - self.surface_y + 4)  # bis knapp unter die Oberfläche
        self.particle_system.spawn_particle(x, self.position.y + 6, (225, 240, 255), vx=random.uniform(-6, 6),
                                            vy=-rise * 1.6, lifetime=0.6, size=random.uniform(1.5, 2.5),
                                            gravity=0.0)

    def _splash(self, count=10):
        if self.particle_system is None:
            return
        x = self.position.x + self.width / 2
        for _ in range(count):
            self.particle_system.spawn_particle(
                x + random.uniform(-12, 12), self.surface_y + random.uniform(-2, 2),
                random.choice(self.WATER_COLORS),
                vx=random.uniform(-80, 80), vy=random.uniform(-220, -80),
                lifetime=random.uniform(0.3, 0.55), size=random.uniform(2, 3.5), gravity=700.0)

    # ---------------------------------------------------------------- Zeichnen

    def render(self, surface, camera_offset):
        if self.is_dead:
            return
        x = int(self.position.x - camera_offset[0])
        y = int(self.position.y - camera_offset[1])
        up, down = Lotus._sprites
        if up is None:  # ohne Bild: grünes Quadrat
            pygame.draw.rect(surface, (98, 135, 12), (x + 4, y + 4, int(self.width) - 8, int(self.height) - 8))
            return
        # beim Herunterfallen kopfüber: er taucht mit dem Kopf voran ins Wasser
        surface.blit(down if self.is_out and self.velocity.y > 0 else up, (x, y))
