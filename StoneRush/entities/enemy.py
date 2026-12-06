"""
Enemy entity (Schleim)
Ported from Enemy.java - erweitert: verfolgt den Spieler, springt hoch,
zieht Partikel in seiner Farbe hinter sich her und schaut den Spieler immer an.
"""
import random
import pygame
from entities.game_object import GameObject
from enums import Direction
from sprite_manager import SpriteManager
import config


class Enemy(GameObject):
    """Schleim-Gegner"""

    STOP_DISTANCE = 6  # px: so nah am Spieler -> nicht mehr hin und her zappeln
    TRAIL_INTERVAL = 0.03  # Sekunden zwischen Partikeln in der Luft
    LANDING_COOLDOWN = 0.25  # kurze Pause nach der Landung, bevor er wieder springt

    # Grafik wird einmal geladen und von allen Gegnern geteilt.
    # Die Original-Grafik schaut nach LINKS (Auge links).
    _sprite_left = None
    _sprite_right = None

    @staticmethod
    def make_sprite(scale):
        """Schleim-Grafik auf die sichtbaren Pixel zuschneiden und vergrößern (None, falls nicht vorhanden)"""
        image = SpriteManager().get_sprite("enemy")
        if image is None:
            return None
        image = image.subsurface(image.get_bounding_rect()).copy()
        width, height = image.get_size()
        # pygame.transform.scale = Nearest Neighbour -> Pixel bleiben scharf
        return pygame.transform.scale(image, (width * scale, height * scale))

    @classmethod
    def _load_sprites(cls):
        if cls._sprite_left is None:
            cls._sprite_left = cls.make_sprite(config.ENEMY_SPRITE_SCALE)
            if cls._sprite_left is not None:
                cls._sprite_right = pygame.transform.flip(cls._sprite_left, True, False)

    def __init__(self, x, y, level):
        Enemy._load_sprites()
        if Enemy._sprite_left is not None:
            width, height = Enemy._sprite_left.get_size()  # Hitbox = sichtbarer Schleim
        else:
            width = height = config.ENEMY_SIZE
        super().__init__(x, y, width, height)

        self.level = level
        self.is_dead = False
        self.is_grounded = False
        self.is_chasing = False
        self.facing_direction = Direction.LEFT
        self.prev_position = pygame.Vector2(x, y)  # für die Kollisionsauflösung
        self.particle_system = None  # wird vom GameScreen gesetzt
        self.trail_timer = 0.0
        self.jump_cooldown = 0.0
        self.hop_timer = random.uniform(0.5, 2.0)  # zufällig, damit nicht alle gleichzeitig hüpfen
        self.air_velocity_x = 0.0  # geplante x-Geschwindigkeit des aktuellen Sprungs

    def set_particle_system(self, particle_system):
        self.particle_system = particle_system

    # ------------------------------------------------------------------ Update

    def update(self, delta):
        """KI: Spieler anschauen, verfolgen, springen"""
        if self.is_dead:
            return

        self.prev_position.update(self.position)

        # In den Abgrund gefallen
        if self.position.y > self.level.pixel_height + 100:
            self.die()
            return

        player = self.level.get_player()
        dx = self._look_at_player()
        dy = (player.position.y + player.height) - (self.position.y + self.height)  # > 0: Spieler steht tiefer

        # Verfolgung starten / aufgeben (zwei Grenzen, damit es nicht flackert)
        if self.is_chasing:
            if abs(dx) > config.ENEMY_LOSE_RANGE:
                self.is_chasing = False
        elif abs(dx) < config.ENEMY_CHASE_RANGE and abs(dy) < config.ENEMY_CHASE_RANGE_Y:
            self.is_chasing = True

        self.jump_cooldown = max(0.0, self.jump_cooldown - delta)
        self.hop_timer -= delta

        if self.is_grounded:
            self._think_on_ground(dx, dy)
        else:
            # Der Sprung wird so geflogen, wie er geplant wurde (drückt z.B. an einer Wand weiter
            # nach vorne und kommt so über sie drüber)
            self.velocity.x = self.air_velocity_x
            self._spawn_trail(delta)

        super().update(delta)

    def _look_at_player(self):
        """Blickrichtung zum Spieler setzen; gibt den horizontalen Abstand (Mitte zu Mitte) zurück"""
        player = self.level.get_player()
        dx = (player.position.x + player.width / 2) - (self.position.x + self.width / 2)
        if dx > 1:
            self.facing_direction = Direction.RIGHT
        elif dx < -1:
            self.facing_direction = Direction.LEFT
        return dx

    def _think_on_ground(self, dx, dy):
        move_dir = 0
        if self.is_chasing and abs(dx) > self.STOP_DISTANCE:
            move_dir = 1 if dx > 0 else -1

        jump_vx = None  # None = nicht springen, sonst x-Geschwindigkeit des geplanten Sprungs
        can_jump = self.jump_cooldown <= 0
        wall = move_dir != 0 and self._wall_ahead(move_dir)

        if move_dir != 0 and not wall and not self._ground_ahead(move_dir):
            # An einer Kante
            if dy > config.BLOCK_SIZE / 2 and self._floor_below_ahead(move_dir):
                pass  # Spieler ist weiter unten und unten ist Boden -> einfach runterfallen
            else:
                if can_jump:
                    jump_vx = self._plan_jump(dx, move_dir)  # über die Lücke, falls sicher
                if jump_vx is None:
                    move_dir = 0  # zu breit (oder Decke im Weg) -> an der Kante warten
        elif move_dir != 0:
            if can_jump and (wall  # Hindernis -> drüberspringen
                             or (dy < -40 and abs(dx) < 140)  # Spieler steht über uns -> hochspringen
                             or self.hop_timer <= 0):  # Schleim-Hüpfer während der Verfolgung
                jump_vx = self._plan_jump(dx, move_dir)
            if wall and jump_vx is None:
                move_dir = 0  # Wand zu hoch -> davor stehen bleiben, nicht dagegen hüpfen

        if jump_vx is None and move_dir == 0 and not wall and can_jump and self.hop_timer <= 0:
            jump_vx = self._plan_jump(0.0, 0)  # im Stand ab und zu senkrecht hochhüpfen

        self.velocity.x = move_dir * config.ENEMY_CHASE_SPEED
        if jump_vx is not None:
            self._jump(jump_vx)

    def _jump(self, velocity_x):
        self.velocity.y = config.ENEMY_JUMP_VELOCITY
        self.velocity.x = velocity_x
        self.air_velocity_x = velocity_x
        self.is_grounded = False
        self.hop_timer = random.uniform(1.0, 2.2) if self.is_chasing else random.uniform(2.0, 4.0)
        self._spawn_puff(count=8)

    # ------------------------------------------------------- Sprung planen

    AIR_TIME = 2 * abs(config.ENEMY_JUMP_VELOCITY) / config.GRAVITY  # Flugzeit bis zur Absprunghöhe
    REPLAN_DELAY = 0.25  # nach einem verworfenen Sprung kurz warten, bevor neu gerechnet wird
    PREDICT_INSET = 4  # px: Vorhersage mit etwas schmalerem Körper -> Landungen mit Sicherheitsabstand
    MIN_JUMP_PROGRESS = 16  # px: so weit (oder so viel höher) muss ein Sprung einen mindestens bringen

    def _plan_jump(self, dx, move_dir):
        """x-Geschwindigkeit für einen sicheren UND sinnvollen Sprung (None = keiner möglich).
        Zuerst wird direkt auf den Spieler gezielt, sonst mit voller Geschwindigkeit."""
        speed = config.ENEMY_CHASE_SPEED
        if move_dir == 0:
            candidates = [0.0]
        else:
            aimed = max(-speed, min(speed, dx / self.AIR_TIME))
            candidates = [aimed, move_dir * speed]
        for velocity_x in candidates:
            landing = self._predict_jump(velocity_x)
            if landing is None:
                continue  # würde im Abgrund landen
            land_x, land_y, bumped_head = landing
            if move_dir == 0:
                if bumped_head:
                    continue  # Decke direkt über uns -> nicht auf der Stelle dagegen hüpfen
            else:
                gained_x = (land_x - self.position.x) * move_dir
                gained_height = self.position.y - land_y
                if gained_x < self.MIN_JUMP_PROGRESS and gained_height < self.MIN_JUMP_PROGRESS:
                    continue  # bringt nichts (z.B. Wand zu hoch) -> nicht dagegen springen
            return velocity_x
        self.jump_cooldown = self.REPLAN_DELAY
        return None

    def _predict_jump(self, velocity_x):
        """Sprung grob vorausberechnen (mit Decken, Wänden, Lücken).
        Ergebnis: (x, y, Kopf gestoßen?) an der Landestelle - oder None, wenn er in den Abgrund fällt."""
        x, y = self.position.x, self.position.y
        velocity_y = config.ENEMY_JUMP_VELOCITY
        bumped_head = False
        dt = 1.0 / 30.0
        max_x = self.level.pixel_width - self.width
        for _ in range(150):  # höchstens 5 Sekunden
            velocity_y = min(velocity_y + config.GRAVITY * dt, 1000.0)
            new_x = min(max(x + velocity_x * dt, 0.0), max_x)
            if not self._box_blocked(new_x, y):
                x = new_x  # (an einer Wand: bleibt stehen, drückt aber weiter)
            new_y = y + velocity_y * dt
            if self._box_blocked(x, new_y):
                if velocity_y > 0:
                    return x, y, bumped_head  # gelandet
                velocity_y = 0.0  # Kopf gestoßen
                bumped_head = True
            else:
                y = new_y
                if y > self.level.pixel_height:
                    return None  # in den Abgrund gefallen
        return None

    def _box_blocked(self, x, y):
        """Überlappt der (etwas schmalere) Körper an dieser Stelle einen festen Block?"""
        size = config.BLOCK_SIZE
        left = x + self.PREDICT_INSET
        right = x + self.width - self.PREDICT_INSET
        for col in range(int(left // size), int((right - 0.01) // size) + 1):
            for row in range(int(y // size), int((y + self.height - 0.01) // size) + 1):
                if self.level.is_solid_at(col, row):
                    return True
        return False

    # ------------------------------------------------------- Umgebung prüfen

    def _feet_row(self):
        """Zeile der Blöcke direkt unter den Füßen"""
        return int((self.position.y + self.height + 2) // config.BLOCK_SIZE)

    def _front_x(self, move_dir, distance):
        if move_dir > 0:
            return self.position.x + self.width + distance
        return self.position.x - distance

    def _wall_ahead(self, move_dir):
        col = int(self._front_x(move_dir, 2) // config.BLOCK_SIZE)
        top_row = int((self.position.y + 2) // config.BLOCK_SIZE)
        bottom_row = int((self.position.y + self.height - 2) // config.BLOCK_SIZE)
        return any(self.level.is_solid_at(col, row) for row in range(top_row, bottom_row + 1))

    def _ground_ahead(self, move_dir):
        col = int(self._front_x(move_dir, 1) // config.BLOCK_SIZE)
        return self.level.is_solid_at(col, self._feet_row())

    def _floor_below_ahead(self, move_dir):
        col = int(self._front_x(move_dir, 1) // config.BLOCK_SIZE)
        return self.level.column_has_floor(col, self._feet_row())

    # -------------------------------------------------------------- Partikel

    def _spawn_trail(self, delta):
        """In der Luft Partikel hinter sich herziehen (entgegen der Flugrichtung)"""
        if self.particle_system is None:
            return
        self.trail_timer += delta
        if self.trail_timer < self.TRAIL_INTERVAL:
            return
        self.trail_timer = 0.0

        speed = self.velocity.length()
        if speed < 1:
            return
        back_x = -self.velocity.x / speed
        back_y = -self.velocity.y / speed
        center_x = self.position.x + self.width / 2
        center_y = self.position.y + self.height / 2
        for _ in range(2):
            push = random.uniform(20, 60)
            self.particle_system.spawn_particle(
                center_x + back_x * self.width * 0.4 + random.uniform(-4, 4),
                center_y + back_y * self.height * 0.4 + random.uniform(-3, 3),
                random.choice(config.ENEMY_PARTICLE_COLORS),
                vx=back_x * push + random.uniform(-15, 15),
                vy=back_y * push + random.uniform(-15, 15),
                lifetime=random.uniform(0.25, 0.45),
                size=random.uniform(2, 3.5),
                gravity=150.0,
            )

    def _spawn_puff(self, count):
        """Kleine Wolke an den Füßen (beim Absprung und bei der Landung)"""
        if self.particle_system is None:
            return
        feet_y = self.position.y + self.height
        for _ in range(count):
            self.particle_system.spawn_particle(
                self.position.x + random.uniform(0, self.width),
                feet_y - random.uniform(0, 3),
                random.choice(config.ENEMY_PARTICLE_COLORS),
                vx=random.uniform(-70, 70),
                vy=random.uniform(-60, -10),
                lifetime=random.uniform(0.2, 0.35),
                size=random.uniform(2, 3),
                gravity=300.0,
            )

    # ----------------------------------------------------------------- Status

    def set_grounded(self, grounded):
        """Vom Kollisionssystem gesetzt"""
        if grounded and not self.is_grounded:
            self.jump_cooldown = self.LANDING_COOLDOWN
            self._spawn_puff(count=5)
        elif not grounded and self.is_grounded:
            self.air_velocity_x = 0.0  # von einer Kante gelaufen (kein Sprung) -> gerade runterfallen
        self.is_grounded = grounded

    def die(self):
        """Kill the enemy"""
        self.is_dead = True
        self.velocity.x = 0
        self.velocity.y = 0

    def render(self, surface, camera_offset):
        """Render the enemy (schaut immer zum Spieler)"""
        if self.is_dead:
            return

        self._look_at_player()  # nach allen Bewegungen dieses Frames -> schaut immer genau zum Spieler

        screen_x = int(self.position.x - camera_offset[0])
        screen_y = int(self.position.y - camera_offset[1])

        if Enemy._sprite_left is not None:
            sprite = Enemy._sprite_right if self.facing_direction == Direction.RIGHT else Enemy._sprite_left
            surface.blit(sprite, (screen_x, screen_y))
            return

        # Fallback ohne Grafik: rotes Rechteck, Auge auf der Seite des Spielers
        pygame.draw.rect(surface, config.COLOR_ENEMY, (screen_x, screen_y, self.width, self.height))
        eye_x = screen_x + (self.width - 8 if self.facing_direction == Direction.RIGHT else 8)
        pygame.draw.circle(surface, config.COLOR_BLACK, (int(eye_x), screen_y + 12), 3)
