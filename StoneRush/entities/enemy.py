"""
Enemy entity (Schleim)
Ported from Enemy.java - erweitert: verfolgt den Spieler, springt hoch,
zieht Partikel in seiner Farbe hinter sich her und schaut den Spieler immer an.
Im Wasser ist er halb so schnell und schwimmt (siehe _swim).

Wüstenschleim (DesertSlime, ganz unten): blau-gelb, sonst wie der Schleim - trifft er den Stein,
steht der Bildschirm ein paar Sekunden schief (GameScreen, systems/effects.py ScreenSpin).
"""
import math
import random
import pygame
from entities.game_object import GameObject
from enums import Direction
from sprite_manager import SpriteManager
import config
import sound_effects


class Enemy(GameObject):
    """Schleim-Gegner"""

    STOP_DISTANCE = 6  # px: so nah am Spieler -> nicht mehr hin und her zappeln
    TRAIL_INTERVAL = 0.03  # Sekunden zwischen Partikeln in der Luft
    LANDING_COOLDOWN = 0.25  # kurze Pause nach der Landung, bevor er wieder springt

    SPRITE = "enemy"  # Grafik (sprite_manager.py)
    PARTICLE_COLORS = config.ENEMY_PARTICLE_COLORS  # Sprung-Partikel in seiner Farbe
    MAKES_DIZZY = False  # Wüstenschleim: sein Treffer dreht den Bildschirm

    # Grafiken werden einmal geladen und von allen Schleimen geteilt: Name -> (nach links, nach rechts).
    # Die Original-Grafik schaut nach LINKS (Auge links).
    _sprites = {}

    @staticmethod
    def make_sprite(scale, name="enemy"):
        """Schleim-Grafik auf die sichtbaren Pixel zuschneiden und vergrößern (None, falls nicht vorhanden)"""
        image = SpriteManager().get_sprite(name) or SpriteManager().get_sprite("enemy")
        if image is None:
            return None
        image = image.subsurface(image.get_bounding_rect()).copy()
        width, height = image.get_size()
        # pygame.transform.scale = Nearest Neighbour -> Pixel bleiben scharf
        return pygame.transform.scale(image, (width * scale, height * scale))

    @classmethod
    def _get_sprites(cls):
        """(nach links, nach rechts) - beim ersten Mal geladen"""
        pair = Enemy._sprites.get(cls.SPRITE)
        if pair is None:
            left = cls.make_sprite(config.ENEMY_SPRITE_SCALE, cls.SPRITE)
            right = None if left is None else pygame.transform.flip(left, True, False)
            pair = Enemy._sprites[cls.SPRITE] = (left, right)
        return pair

    def __init__(self, x, y, level):
        sprite_left = self._get_sprites()[0]
        if sprite_left is not None:
            width, height = sprite_left.get_size()  # Hitbox = sichtbarer Schleim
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
        # Gehirn (systems/slime_brain.py): Umweg, wenn er nicht direkt zum Stein kommt
        self.route = None  # Liste von Schritten, solange er einem Umweg folgt
        self.route_index = 0  # aktueller Schritt
        self.route_step_time = 0.0  # so lange hängt er schon an diesem Schritt
        self.route_age = 0.0  # so alt ist der Umweg (wird ab und zu neu geplant: der Stein bewegt sich)
        self.thinking = None  # laufende Wegsuche
        self.think_cooldown = 0.0  # bis dahin nicht schon wieder nachdenken
        self.stuck_anchor = pygame.Vector2(x, y)  # hier stand er, seit er nicht mehr vorankommt
        self.stuck_time = 0.0
        self.in_water = False  # vom GameScreen gesetzt (Mitte im Wasser) - dann wirkt auch die Schwerkraft schwächer
        # Von einem Gleitstein plattgedrückt: (x, y, Breite, Höhe) - dahinein wird er gequetscht gezeichnet
        self.squeeze_rect = None
        self.swim_cooldown = 0.0
        self.sleep_spot = None  # schläft er (weit weg, tut nichts): hier lag er beim Einschlafen (GameScreen)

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

        if self.in_water:
            self._swim(delta, dx, dy)
            super().update(delta)
            return

        dodged = self._update_dodge(delta)
        self._update_brain(delta)
        if self.is_grounded:
            self.bumped_in_air = False
            if not dodged and not self._follow_route(delta):
                blocked = self._think_on_ground(dx, dy)
                self._watch_progress(dx, dy, blocked)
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
        """Direkt auf den Stein zu (laufen, über Wände und Lücken springen).
        Ergebnis: True, wenn ihn eine Wand oder Lücke aufhält (dann hilft vielleicht das Gehirn)"""
        move_dir = 0
        blocked = False
        if self.is_chasing and abs(dx) > self.STOP_DISTANCE:
            move_dir = 1 if dx > 0 else -1
        elif self.is_chasing and dy > config.BLOCK_SIZE / 2:
            # Stein steht direkt unter uns, wir stehen auf der Kante darüber -> runterlassen
            move_dir = self._overhang_side()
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
                    blocked = True
        elif move_dir != 0:
            if can_jump and (wall  # Hindernis -> drüberspringen
                             or (dy < -40 and abs(dx) < 140)  # Spieler steht über uns -> hochspringen
                             or self.hop_timer <= 0):  # Schleim-Hüpfer während der Verfolgung
                jump_vx = self._plan_jump(dx, move_dir)
            if wall and jump_vx is None:
                blocked = blocker is None  # (ein Schleim davor ist kein Fall fürs Gehirn)
                move_dir = 0  # Wand zu hoch -> davor stehen bleiben, nicht dagegen hüpfen

        if jump_vx is None and move_dir == 0 and not wall and can_jump and self.hop_timer <= 0:
            jump_vx = self._plan_jump(0.0, 0)  # im Stand ab und zu senkrecht hochhüpfen

        self.velocity.x = move_dir * config.ENEMY_CHASE_SPEED
        if jump_vx is not None:
            self._jump(jump_vx)
        return blocked

    # ------------------------------------------------------- Schwimmen

    SWIM_UP_MARGIN = 8  # px: so weit muss der Stein höher sein, damit er nach oben schwimmt

    def _swim(self, delta, dx, dy):
        """Im Wasser: halb so schnell zum Stein hin paddeln. Ist der Stein weiter oben (oder eine
        Wand im Weg), schwimmt er mit Schwimmzügen nach oben - und an der Oberfläche springt er
        mit einem richtigen Sprung heraus, wenn er damit an Land kommt (z.B. aufs Ufer)."""
        self.route = self.thinking = None  # im Wasser plant das Gehirn nicht (da kann er nicht stehen)
        self.stuck_time = 0.0
        self.dodge_timer = None
        self.bumped_in_air = False
        self.swim_cooldown = max(0.0, self.swim_cooldown - delta)

        move_dir = 0
        if self.is_chasing and abs(dx) > self.STOP_DISTANCE:
            move_dir = 1 if dx > 0 else -1
        self.velocity.x = move_dir * config.ENEMY_CHASE_SPEED * config.WATER_SPEED_FACTOR
        if not self.is_chasing or self.swim_cooldown > 0:
            return  # (wer nicht verfolgt, sinkt langsam auf den Grund)

        size = config.BLOCK_SIZE
        wall = move_dir != 0 and self._wall_ahead(move_dir)
        if dy >= -self.SWIM_UP_MARGIN and not wall:
            return
        center_x = self.position.x + self.width / 2
        center_y = self.position.y + self.height / 2
        near_surface = not self.level.is_water_at_point(center_x, center_y - size * 1.5)
        leap_vx = self._leap_out(move_dir) if near_surface else None
        if leap_vx is not None:
            self.velocity.y = config.ENEMY_JUMP_VELOCITY  # aus dem Wasser heraus an Land
            self.air_velocity_x = leap_vx
        else:
            self.velocity.y = config.WATER_SWIM_VELOCITY  # Schwimmzug nach oben
            self.air_velocity_x = self.velocity.x  # (taucht er kurz auf: weiter mit Schwimm-Tempo)
        self.is_grounded = False
        self.swim_cooldown = config.ENEMY_SWIM_COOLDOWN
        self._spawn_bubbles(3)

    def _leap_out(self, move_dir):
        """x-Geschwindigkeit für einen Sprung aus dem Wasser, mit dem er an Land kommt
        (None: würde nur wieder im Wasser landen oder abstürzen - dann lieber schwimmen)"""
        if move_dir == 0:
            return None
        others = self._other_slimes()
        for velocity_x in (move_dir * config.ENEMY_CHASE_SPEED, move_dir * config.ENEMY_CHASE_SPEED / 2):
            landing = self._predict_jump(velocity_x, others)
            if landing is None or landing[3]:
                continue
            size = config.BLOCK_SIZE
            land_x = landing[0]
            land_y = round((landing[1] + self.height) / size) * size - self.height  # auf dem Block
            if self.level.is_water_at_point(land_x + self.width / 2, land_y + self.height / 2):
                continue  # nur wieder ins Wasser
            if self._brain().landing_node(land_x, land_y) is not None:
                return velocity_x
        return None

    def set_in_water(self, in_water):
        """Vom GameScreen jedes Bild gesetzt: steckt der Schleim (mit seiner Mitte) im Wasser?"""
        if in_water and not self.in_water and self.velocity.y > 150:
            self._spawn_splash()  # Platsch! (beim Hineinfallen)
        elif not in_water and self.in_water and not self.is_grounded and not self.is_dead:
            # Aus dem Wasser gesprungen: so weiterfliegen, dass er sicher landet (oder wieder im Wasser)
            self._replan_in_air()
        self.in_water = in_water

    # ------------------------------------------------------- Gehirn: Umwege

    STUCK_TIME = 1.2  # s: so lange nicht vorangekommen -> nachdenken
    STUCK_MOVE = 24  # px: weniger bewegt zählt als "nicht vorangekommen"
    FAR = 40  # px: so weit muss der Stein noch weg sein, damit sich Nachdenken lohnt
    THINK_PAUSE = 1.0  # s: nach dem Nachdenken nicht gleich schon wieder
    ROUTE_REFRESH = 1.2  # s: Umweg neu planen (der Stein läuft ja weiter)
    STEP_TIMEOUT = 3.0  # s: hängt er so lange an einem Schritt fest, gibt er den Umweg auf

    def _brain(self):
        return self.level.get_slime_brain(self.width, self.height)

    def _update_brain(self, delta):
        """Weiterdenken (eine Wegsuche kann ein paar Bilder dauern) und den Umweg aufgeben,
        wenn er den Stein nicht mehr verfolgt"""
        self.think_cooldown = max(0.0, self.think_cooldown - delta)
        if not config.ENEMY_BRAIN or not self.is_chasing:
            self.route = self.thinking = None
            self.stuck_time = 0.0
            return
        if self.route is None:
            self.stuck_time += delta
        else:
            self.route_age += delta
            if self.route_age > self.ROUTE_REFRESH and self.thinking is None:
                self._start_thinking()  # der Stein ist vielleicht woanders hin: neu planen
        if self.thinking is not None:
            try:
                next(self.thinking)
            except StopIteration as result:
                self.thinking = None
                self._set_route(result.value)

    def _set_route(self, path):
        self.route = path or None
        self.route_index = 0
        self.route_step_time = 0.0
        self.route_age = 0.0
        self.stuck_time = 0.0
        self.stuck_anchor.update(self.position)

    def _start_thinking(self):
        """Wegsuche von hier zum Stein starten (läuft in _update_brain weiter)"""
        brain = self._brain()
        start = brain.node_at(self.position.x, self.position.y)
        self.think_cooldown = self.THINK_PAUSE
        self.route_age = 0.0
        if start is None:
            return
        player = self.level.get_player()
        goal = brain.goal_node(player.position.x, player.position.y, player.width, player.height)
        self.thinking = brain.search(start, player.position.x + player.width / 2,
                                     player.position.y + player.height, goal)

    def _watch_progress(self, dx, dy, blocked):
        """Kommt er direkt nicht weiter (Wand zu hoch, Lücke zu breit, hüpft nur auf der Stelle
        unter einer Decke ...)? Dann nachdenken."""
        if not config.ENEMY_BRAIN or not self.is_chasing or self.standing_on is not None:
            return
        if self.position.distance_to(self.stuck_anchor) > self.STUCK_MOVE:
            self.stuck_anchor.update(self.position)
            self.stuck_time = 0.0
        far = abs(dx) > self.FAR or abs(dy) > self.FAR
        if (far and (blocked or self.stuck_time > self.STUCK_TIME)
                and self.thinking is None and self.think_cooldown <= 0):
            self._start_thinking()

    def _follow_route(self, delta):
        """Dem Umweg folgen (False = gerade kein Umweg, dann direkt auf den Stein zu)"""
        if self.route is None or self.standing_on is not None:
            return False
        brain = self._brain()
        node = brain.node_at(self.position.x, self.position.y)
        if node == self.route[-1].target:
            self.route = None  # angekommen
            self.think_cooldown = self.THINK_PAUSE / 2
            return False
        for i in range(self.route_index, len(self.route)):
            if self.route[i].start == node:
                if i != self.route_index:
                    self.route_index, self.route_step_time = i, 0.0
                break
        else:
            # Woanders gelandet als geplant (z.B. von einem Schleim gestört) -> neu nachdenken
            self.route = None
            if self.thinking is None:
                self._start_thinking()
            self.velocity.x = 0
            return self.thinking is not None
        step = self.route[self.route_index]
        self.route_step_time += delta
        if self.route_step_time > self.STEP_TIMEOUT:
            self.route = None  # kommt nicht weiter (z.B. ein Schleim steht im Weg)
            self.think_cooldown = 2 * self.THINK_PAUSE
            return False

        speed = config.ENEMY_CHASE_SPEED
        if step.kind != "jump":
            # laufen (bei "drop" über die Kante: er fällt dann von allein senkrecht runter)
            direction = 1 if brain.stand_x(step.target[0]) > self.position.x else -1
            if self._slime_ahead(direction) is not None:
                self.velocity.x = 0  # anstellen
            else:
                self.velocity.x = direction * speed
            return True

        # Springen: erst genau an die Absprung-Stelle, dann so springen wie berechnet
        gap = brain.stand_x(step.start[0]) - self.position.x
        if abs(gap) > 0.5:
            self.velocity.x = max(-speed, min(speed, gap / delta)) if delta > 0 else 0.0
            return True
        self.velocity.x = 0.0
        if self.jump_cooldown > 0:
            return True
        landing = brain.fly(self.position.x, self.position.y, step.vx)
        if landing is None or landing[3] or brain.landing_node(landing[0], landing[1]) != step.target:
            # Der Sprung geht so nicht mehr (z.B. ist inzwischen ein Block zerbrochen) -> neu nachdenken
            self.route = None
            if self.thinking is None:
                self._start_thinking()
            return self.thinking is not None
        # Ist die Flugbahn frei von anderen Schleimen? Sonst kurz warten
        x, y = self.position
        others = [(o.position.x, o.position.y, o.position.x + o.width, o.position.y + o.height)
                  for o in self._other_slimes()]
        others = [box for box in others  # (einer, der schon an ihm klebt, zählt nicht)
                  if not (box[0] < x + self.width and box[2] > x and box[1] < y + self.height and box[3] > y)]
        if others and brain.fly(x, y, step.vx, others=others) is None:
            self.jump_cooldown = self.REPLAN_DELAY
            return True
        self._jump(step.vx)
        return True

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
        sound_effects.play_at("slime_hop", self.position.x + self.width / 2, self.position.y + self.height,
                              volume=0.35, limit=2)  # Schlurp-Boing (glibberig)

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
            if not self._lands_safely(velocity_x):
                continue  # genau gerechnet bleibt er an einer Kante hängen und stürzt ab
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
                    and self._predict_jump(velocity_x, (), self.velocity.y) is not None
                    and self._lands_safely(velocity_x, self.velocity.y)):
                self.air_velocity_x = velocity_x
                return

    def _lands_safely(self, velocity_x, velocity_y=config.ENEMY_JUMP_VELOCITY):
        """Gegenprobe mit der genauen Sprung-Rechnung des Gehirns (volle Körperbreite, wie im Spiel):
        Die schnelle Vorhersage oben rechnet mit einem etwas schmaleren Körper und kommt dadurch
        manchmal an einer Mauerecke vorbei, an der der echte Schleim hängen bleibt und abrutscht"""
        brain = self._brain()
        landing = brain.fly(self.position.x, self.position.y, velocity_x, velocity_y)
        if landing is not None and landing[3]:
            return True  # landet im Wasser: da kann er schwimmen
        return landing is not None and brain.landing_node(landing[0], landing[1]) is not None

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
        # Nur die Schleime, die der Sprung überhaupt erreichen kann (in 5 Sekunden kommt er höchstens
        # |velocity_x| * 5 px weit) - das Ergebnis ist dasselbe, aber viel schneller
        reach = abs(velocity_x) * 300 * dt + self.width + 1
        others = [o for o in others if abs(o.position.x - x) < reach + o.width]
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

    def _overhang_side(self):
        """Seite (-1/1), auf der er über eine Kante hinaussteht (0, wenn er ganz auf Blöcken steht)"""
        row = self._feet_row()
        size = config.BLOCK_SIZE
        if not self.level.is_solid_at(int((self.position.x + self.width - 0.01) // size), row):
            return 1
        if not self.level.is_solid_at(int(self.position.x // size), row):
            return -1
        return 0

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
                random.choice(self.PARTICLE_COLORS),
                vx=back_x * push + random.uniform(-15, 15),
                vy=back_y * push + random.uniform(-15, 15),
                lifetime=random.uniform(0.25, 0.45),
                size=random.uniform(2, 3.5),
                gravity=150.0,
            )

    def _spawn_burst(self):
        """Zerplatzt: Schleim spritzt in alle Richtungen (in seinen Farben) - große Tropfen und kleine"""
        if self.particle_system is None:
            return
        cx, cy = self.position.x + self.width / 2, self.position.y + self.height / 2
        for count, speed, size, gravity in ((18, (90, 260), (2.5, 4.0), 650.0), (7, (40, 140), (4.0, 6.0), 500.0)):
            for _ in range(count):
                angle = random.uniform(0, 2 * math.pi)
                v = random.uniform(*speed)
                self.particle_system.spawn_particle(
                    cx + random.uniform(-5, 5), cy + random.uniform(-4, 4), random.choice(self.PARTICLE_COLORS),
                    vx=math.cos(angle) * v, vy=math.sin(angle) * v * 0.7 - 110,
                    lifetime=random.uniform(0.4, 0.8), size=random.uniform(*size), gravity=gravity)

    def _spawn_puff(self, count):
        """Kleine Wolke an den Füßen (beim Absprung und bei der Landung)"""
        if self.particle_system is None:
            return
        feet_y = self.position.y + self.height
        for _ in range(count):
            self.particle_system.spawn_particle(
                self.position.x + random.uniform(0, self.width),
                feet_y - random.uniform(0, 3),
                random.choice(self.PARTICLE_COLORS),
                vx=random.uniform(-70, 70),
                vy=random.uniform(-60, -10),
                lifetime=random.uniform(0.2, 0.35),
                size=random.uniform(2, 3),
                gravity=300.0,
            )

    WATER_COLORS = [(184, 226, 255), (84, 158, 244), (230, 245, 255)]

    def _spawn_splash(self):
        if self.particle_system is None:
            return
        x, y = self.position.x + self.width / 2, self.position.y + self.height / 2
        for _ in range(8):
            self.particle_system.spawn_particle(
                x + random.uniform(-12, 12), y + random.uniform(-4, 2), random.choice(self.WATER_COLORS),
                vx=random.uniform(-80, 80), vy=random.uniform(-210, -80),
                lifetime=random.uniform(0.3, 0.5), size=random.uniform(2, 3), gravity=700.0)

    def _spawn_bubbles(self, count):
        """Ein paar Luftblasen beim Schwimmzug"""
        if self.particle_system is None:
            return
        for _ in range(count):
            self.particle_system.spawn_particle(
                self.position.x + random.uniform(4, self.width - 4), self.position.y + self.height,
                (225, 240, 255), vx=random.uniform(-10, 10), vy=random.uniform(-60, -30),
                lifetime=random.uniform(0.3, 0.5), size=random.uniform(1.5, 2.5), gravity=0.0)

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
        """Kill the enemy (er zerplatzt: schmatzt, gurgelt, Blorp, Tropfen klatschen)"""
        if not self.is_dead:
            sound_effects.play_at("slime_splat", self.position.x + self.width / 2, self.position.y + self.height / 2,
                                  volume=0.6, limit=3)
            self._spawn_burst()
        self.is_dead = True
        self.velocity.x = 0
        self.velocity.y = 0

    def _render_squeezed(self, surface, camera_offset, sprite):
        """Von einem Gleitstein plattgedrückt: in den Platz gequetscht, der ihm noch bleibt - und
        dafür quer dazu etwas breiter (er quillt nach oben bzw. zu den Seiten heraus)"""
        x, y, w, h = self.squeeze_rect
        if w < self.width - 0.5:  # waagrecht gedrückt: wird schmal und höher (unten bleibt er am Boden)
            grow = (self.width - w) * 0.45
            y, h = y - grow, h + grow
        else:  # senkrecht gedrückt: wird flach und breiter
            grow = (self.height - h) * 0.9
            x, w = x - grow / 2, w + grow
        image = pygame.transform.scale(sprite, (max(1, int(round(w))), max(1, int(round(h)))))
        surface.blit(image, (int(x - camera_offset[0]), int(y - camera_offset[1])))

    def render(self, surface, camera_offset):
        """Render the enemy (schaut immer zum Spieler)"""
        if self.is_dead:
            return

        self._look_at_player()  # nach allen Bewegungen dieses Frames -> schaut immer genau zum Spieler

        screen_x = int(self.position.x - camera_offset[0])
        screen_y = int(self.position.y - camera_offset[1])

        sprite_left, sprite_right = self._get_sprites()
        if sprite_left is not None:
            sprite = sprite_right if self.facing_direction == Direction.RIGHT else sprite_left
            if self.squeeze_rect is not None:
                self._render_squeezed(surface, camera_offset, sprite)
                return
            surface.blit(sprite, (screen_x, screen_y))
            return

        # Fallback ohne Grafik: rotes Rechteck, Auge auf der Seite des Spielers
        pygame.draw.rect(surface, config.COLOR_ENEMY, (screen_x, screen_y, self.width, self.height))
        eye_x = screen_x + (self.width - 8 if self.facing_direction == Direction.RIGHT else 8)
        pygame.draw.circle(surface, config.COLOR_BLACK, (int(eye_x), screen_y + 12), 3)


class DesertSlime(Enemy):
    """Wüstenschleim: hüpft, verfolgt und schwimmt wie der Schleim, ist aber blau-gelb (auch seine
    Partikel). Trifft er den Stein, steht der Bildschirm config.DIZZY_TIME Sekunden lang schief -
    in eine zufällige Richtung, leicht schräg bis kopfüber (der Spieler wird verwirrt)."""

    SPRITE = "desert_slime"
    PARTICLE_COLORS = config.DESERT_SLIME_PARTICLE_COLORS
    MAKES_DIZZY = True
