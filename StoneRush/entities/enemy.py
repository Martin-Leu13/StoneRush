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
        self.standing_on = None  # anderer Schleim, auf dessen Kopf er gerade steht (vom Kollisionssystem)
        self.is_chasing = False
        self.facing_direction = Direction.LEFT
        self.prev_position = pygame.Vector2(x, y)  # für die Kollisionsauflösung
        self.particle_system = None  # wird vom GameScreen gesetzt
        self.trail_timer = 0.0
        self.jump_cooldown = 0.0
        self.hop_timer = random.uniform(0.5, 2.0)  # zufällig, damit nicht alle gleichzeitig hüpfen
        self.air_velocity_x = 0.0  # geplante x-Geschwindigkeit des aktuellen Sprungs
        self.bumped_in_air = False  # in der Luft gegen einen anderen Schleim gestoßen (vom Kollisionssystem)
        self.dodge_timer = None  # Reaktionszeit, bis er einem Ramm-Angriff ausweicht (None = keine Gefahr)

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

        dodged = self._update_dodge(delta)
        if self.is_grounded:
            self.bumped_in_air = False
            if not dodged:
                self._think_on_ground(dx, dy)
        else:
            if self.bumped_in_air:
                # Ein anderer Schleim hat den Sprung gestört (z.B. Kopf gestoßen) -> neu zielen,
                # damit er nicht zu kurz springt und in einer Lücke landet
                self.bumped_in_air = False
                self._replan_in_air()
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
        if self.standing_on is not None:
            # Steht auf dem Kopf eines anderen Schleims -> zuerst runter, und zwar zu der Seite,
            # auf der er schon weiter übersteht (bleibt jedes Bild gleich -> kein Hin und Her)
            move_dir = self.off_head_side()

        jump_vx = None  # None = nicht springen, sonst x-Geschwindigkeit des geplanten Sprungs
        can_jump = self.jump_cooldown <= 0
        # Ein anderer Schleim, der vor uns steht (und nicht selbst weiterläuft), zählt wie eine
        # Wand: drüberspringen, wenn das sicher geht - sonst dahinter anstellen statt drängeln
        blocker = self._slime_ahead(move_dir) if move_dir != 0 else None
        wall = move_dir != 0 and (self._wall_ahead(move_dir) or blocker is not None)

        if move_dir != 0 and not wall and not self._ground_ahead(move_dir):
            # An einer Kante (oder am Rand des Kopfes, auf dem er steht)
            if ((dy > config.BLOCK_SIZE / 2 or self.standing_on is not None)
                    and self._floor_below_ahead(move_dir)):
                pass  # Spieler ist weiter unten (oder er steht auf einem Schleim) -> runter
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

    # ------------------------------------------------------- Ramm-Angriffen ausweichen

    DODGE_RANGE = 160  # px: ab diesem Abstand bemerkt er, dass der Stein im Dash auf ihn zukommt
    DODGE_REACTION = (0.10, 0.30)  # s: so lange braucht er (zufällig), bis er hochspringt
    DODGE_CLEARANCE = 4  # px: so viel Platz braucht er über dem Stein, damit der drunter durchrammt

    def _update_dodge(self, delta):
        """Weicht einem Ramm-Angriff aus, indem er senkrecht hochspringt (True = gerade gesprungen).
        Er braucht dafür eine kurze Reaktionszeit: Wer von weit weg anrammt, wird oft
        übersprungen - wer aus der Nähe rammt, trifft fast immer."""
        player = self.level.get_player()
        if self._ram_threat_distance(player) is None:
            self.dodge_timer = None
            return False
        if self.dodge_timer is None:
            self.dodge_timer = random.uniform(*self.DODGE_REACTION)  # gerade bemerkt
            return False
        self.dodge_timer -= delta
        if self.dodge_timer > 0 or not self.is_grounded or not self._can_dodge_up(player):
            return False
        self.dodge_timer = None
        self._jump(0.0)
        return True

    def _ram_threat_distance(self, player):
        """Kommt der Stein gerade im Dash auf unserer Höhe auf uns zu?
        Ergebnis: Abstand in px (zwischen den Kanten) - oder None, wenn keine Gefahr"""
        if not player.is_ramming() or player.locked_dash_direction is None:
            return None
        if (player.position.y >= self.position.y + self.height or
                player.position.y + player.height <= self.position.y):
            return None  # nicht auf unserer Höhe
        if player.locked_dash_direction.get_value() > 0:
            gap = self.position.x - (player.position.x + player.width)
        else:
            gap = player.position.x - (self.position.x + self.width)
        if gap < 0 or gap > self.DODGE_RANGE:
            return None  # schon vorbei / hinter ihm - oder noch zu weit weg
        return gap

    def _can_dodge_up(self, player):
        """Ist über ihm genug Platz, damit der Stein drunter durchpasst - und landet er wieder sicher?"""
        # So weit muss er hoch, bis seine Unterkante über der Oberkante des Steins ist
        needed = max(self.position.y + self.height - player.position.y, 0) + self.DODGE_CLEARANCE
        others = self._other_slimes()
        for lift in (needed / 2, needed):
            if self._box_blocked(self.position.x, self.position.y - lift, others):
                return False  # Decke (oder ein Schleim) direkt über ihm
        landing = self._predict_jump(0.0, others)
        return landing is not None and not landing[3]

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
        Zuerst wird direkt auf den Spieler gezielt, sonst mit voller Geschwindigkeit.
        Die anderen Schleime sind dabei Hindernisse: über sie drüber, aber nie auf ihnen landen."""
        speed = config.ENEMY_CHASE_SPEED
        if move_dir == 0:
            candidates = [0.0]
        else:
            aimed = max(-speed, min(speed, dx / self.AIR_TIME))
            candidates = [aimed, move_dir * speed]
        others = self._other_slimes()
        for velocity_x in candidates:
            landing = self._predict_jump(velocity_x, others)
            if landing is None:
                continue  # würde im Abgrund landen
            if others and self._predict_jump(velocity_x) is None:
                # Mit den anderen Schleimen als Hindernis bleibt der Sprung kurz - aber wenn sie
                # bis dahin weitergehen, fliegt er weiter und landet im Abgrund -> zu riskant
                continue
            land_x, land_y, bumped_head, on_slime = landing
            if on_slime:
                continue  # würde auf einem anderen Schleim landen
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

    def _replan_in_air(self):
        """Mitten im Flug eine x-Geschwindigkeit suchen, mit der er sicher landet - am liebsten
        weiter in die geplante Richtung, sonst langsamer, senkrecht oder zurück"""
        speed = config.ENEMY_CHASE_SPEED
        planned = self.air_velocity_x
        if planned == 0:
            candidates = [0.0, speed, -speed]
        else:
            candidates = [planned, planned / 2, 0.0, -planned / 2, -planned]
        others = self._other_slimes()
        for velocity_x in candidates:
            if (self._predict_jump(velocity_x, others, self.velocity.y) is not None
                    and self._predict_jump(velocity_x, (), self.velocity.y) is not None):
                self.air_velocity_x = velocity_x
                return

    def _predict_jump(self, velocity_x, others=(), velocity_y=config.ENEMY_JUMP_VELOCITY):
        """Sprung grob vorausberechnen (mit Decken, Wänden, Lücken und den anderen Schleimen),
        von der jetzigen Stelle aus mit dieser Anfangsgeschwindigkeit nach oben.
        Ergebnis: (x, y, Kopf gestoßen?, auf Schleim gelandet?) an der Landestelle
        - oder None, wenn er in den Abgrund fällt."""
        x, y = self.position.x, self.position.y
        bumped_head = False
        # Genau wie im Spiel: 60 Bilder pro Sekunde, erst bewegen, dann Schwerkraft.
        # (Gröbere Schritte rechnen den Bogen ein paar Pixel zu kurz - dann "landet"
        # er in der Vorhersage noch auf einer Kante, die er in echt verfehlt.)
        dt = 1.0 / 60.0
        max_x = self.level.pixel_width - self.width
        for _ in range(300):  # höchstens 5 Sekunden
            new_x = min(max(x + velocity_x * dt, 0.0), max_x)
            if not self._box_blocked(new_x, y, others):
                x = new_x  # (an einer Wand: bleibt stehen, drückt aber weiter)
            new_y = y + velocity_y * dt
            hit = self._box_blocked(x, new_y, others) if new_y != y else None
            if hit:
                if new_y > y:
                    return x, y, bumped_head, hit == "slime"  # gelandet
                velocity_y = 0.0  # Kopf gestoßen
                bumped_head = True
            else:
                y = new_y
                velocity_y = min(velocity_y + config.GRAVITY * dt, 1000.0)
                if y > self.level.pixel_height:
                    return None  # in den Abgrund gefallen
        return None

    def _box_blocked(self, x, y, others=()):
        """Überlappt der (etwas schmalere) Körper an dieser Stelle etwas Festes?
        Ergebnis: "block", "slime" (ein anderer Schleim) oder None"""
        size = config.BLOCK_SIZE
        left = x + self.PREDICT_INSET
        right = x + self.width - self.PREDICT_INSET
        for col in range(int(left // size), int((right - 0.01) // size) + 1):
            for row in range(int(y // size), int((y + self.height - 0.01) // size) + 1):
                if self.level.is_solid_at(col, row):
                    return "block"
        for other in others:
            if (left < other.position.x + other.width and right > other.position.x and
                    y < other.position.y + other.height and y + self.height > other.position.y):
                return "slime"
        return None

    def _other_slimes(self):
        return [e for e in self.level.get_enemies() if e is not self and not e.is_dead]

    def off_head_side(self):
        """Seite (-1/1), zu der er vom Schleim unter ihm runterrutscht (0, wenn er auf keinem steht).
        Am liebsten dorthin, wo er schon weiter übersteht (genau mittig: zum Spieler hin) -
        aber nicht gegen eine Wand oder über einen Abgrund, wenn die andere Seite frei ist."""
        if self.standing_on is None:
            return 0
        # Steht er auf zwei Schleimen zugleich (wie eine Brücke), zählen beide zusammen -
        # sonst will er je nach Bild mal nach links und mal nach rechts und zittert auf der Stelle
        below = self._slimes_below() or [self.standing_on]
        left = min(o.position.x for o in below)
        right = max(o.position.x + o.width for o in below)
        offset = (self.position.x + self.width / 2) - (left + right) / 2
        if abs(offset) >= 1:
            first = 1 if offset > 0 else -1
        else:
            player = self.level.get_player()
            first = 1 if player.position.x + player.width / 2 >= self.position.x + self.width / 2 else -1
        for side in (first, -first):
            if self._free_beside(left, right, below[0].position.y, side):
                return side
        return first

    def _slimes_below(self):
        """Alle Schleime, auf deren Kopf er gerade steht (gleiche Toleranz wie im Kollisionssystem)"""
        feet = self.position.y + self.height
        return [o for o in self._other_slimes()
                if o.is_grounded
                and self.position.x < o.position.x + o.width and self.position.x + self.width > o.position.x
                and -0.5 <= o.position.y - feet <= 2]

    def _free_beside(self, left, right, below_y, side):
        """Kann er neben den Schleimen unter ihm (auf dieser Seite) runter -
        ohne Wand, ohne einen weiteren Schleim dort und mit Boden darunter?"""
        size = config.BLOCK_SIZE
        x = right if side > 0 else left - self.width
        col = int((x + self.width / 2) // size)
        top_row = int(self.position.y // size)
        feet_row = int((self.position.y + self.height - 0.01) // size)
        if any(self.level.is_solid_at(col, row) for row in range(top_row, feet_row + 1)):
            return False  # Wand
        for o in self._other_slimes():
            if (x < o.position.x + o.width and x + self.width > o.position.x and
                    self.position.y < o.position.y + o.height and below_y + self.height > o.position.y):
                return False  # da steht schon ein Schleim (er würde nur auf dessen Kopf landen)
        return self.level.column_has_floor(col, feet_row + 1)

    SLIME_LOOKAHEAD = 4  # px: so nah muss ein anderer Schleim vor uns sein, damit er im Weg ist

    def _slime_ahead(self, move_dir):
        """Steht ein anderer Schleim direkt vor uns im Weg? (None, wenn nicht -
        oder wenn er selbst in unsere Richtung weiterläuft/springt: dann einfach hinterher)"""
        my_center = self.position.x + self.width / 2
        for other in self._other_slimes():
            if (other.position.y >= self.position.y + self.height - 2 or
                    other.position.y + other.height <= self.position.y + 2):
                continue  # nicht auf unserer Höhe
            if (other.position.x + other.width / 2 - my_center) * move_dir <= 0:
                continue  # hinter uns
            if move_dir > 0:
                gap = other.position.x - (self.position.x + self.width)
            else:
                gap = self.position.x - (other.position.x + other.width)
            if gap > self.SLIME_LOOKAHEAD:
                continue
            if not other.is_grounded or other.velocity.x * move_dir > 20:
                continue  # läuft oder springt selbst weiter
            return other
        return None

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
