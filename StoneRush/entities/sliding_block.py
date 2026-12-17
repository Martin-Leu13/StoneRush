"""
Gleitstein (assets/slidingblock.png): ein Steinblock mit einem Auge, genau ein Feld groß.

- Er gleitet in seine Richtung (rechts, unten, links oder oben - im Editor gesetzt), bis er auf
  etwas Festes stößt: einen Boden-Block, einen anderen Gleitstein oder den Rand des Levels.
  Dann wackelt er kurz, gleitet langsam zurück an seinen Platz, wartet und gleitet wieder los.
- Rissige Blöcke zerbricht er einfach (das bremst ihn kurz) und gleitet weiter.
- Im Wasser gleitet er langsamer (wie der Stein: config.WATER_SPEED_FACTOR) - hin und zurück.
  In der Raumstation (Welt 6) überall, im Wasser dort noch langsamer.
  Taucht er ein, spritzt es.
- Schleime, die auf ihm stehen, trägt er mit. Stößt ein mitfahrender Schleim gegen eine Wand,
  bleibt er dort stehen und der Gleitstein rutscht unter ihm weg (gegen einen rissigen Block
  gedrückt, zerbricht der Block).
- Schleime vor ihm schiebt er vor sich her (auch mehrere hintereinander).
- Quetschen wie echt: Klemmt er einen Schleim gegen etwas Festes, wird der Schleim immer flacher
  gedrückt (der Gleitstein wird dabei langsam) - erst wenn er richtig platt ist, platzt er.
  Steckt der Schleim nur ein kleines Stück vor ihm, wird er stattdessen seitlich herausgedrückt
  (wenn dort Platz ist). Gegen einen rissigen Block gedrückt, zerbricht der Block.
- Waldwächter (Feen) fliegen nicht durch ihn hindurch, sondern um ihn herum. Gleitet er auf einen
  zu, schiebt er ihn vor sich her (auch, wenn ein geschobener Schleim gegen die Fee drückt). Kommt
  die Fee nicht weg (etwas Festes dahinter), flattert sie seitlich heraus - ist dafür kein Platz,
  wird sie zerquetscht. Gegen einen rissigen Block gedrückt, zerbricht der Block.
- Lotusse und der Boss sind für ihn fest wie Blöcke (kein Gegner steckt je in einem anderen,
  siehe systems/enemy_bodies.py).
- Berührt er den Stein, verliert der Stein ein Leben und wird weggeschubst. Rammen prallt an ihm
  ab (er ist aus Stein und geht nicht kaputt) - kostet dann aber auch kein Leben.
- Er wacht auf, sobald der Stein zum ersten Mal in die Nähe kommt (config.SLIDER_WAKE_RANGE) -
  so sieht man, was er anrichtet. Danach gleitet er immer weiter.
- Das Auge schaut dahin, wohin er gleitet (auf dem Rückweg geradeaus).

ALPHA-GLEITSTEIN (assets/alpha_sliding_block.png, AlphaSlidingBlock unten): kann alles wie der
Gleitstein, ist aber schneller - und gleitet erst los, wenn er den Stein sieht: Der Stein ist
vor ihm, in seiner Bahn oder bis zu 2 Felder daneben (config.ALPHA_SLIDER_SIDE_SIGHT), und kein
Boden-Block und kein anderer Gleitstein ist dazwischen (durch rissige Blöcke sieht er hindurch -
die zerbricht er ja auf dem Weg). Dann zittert er
kurz (config.ALPHA_SLIDER_REACTION) und schießt los. Zurück an seinem Platz lauert er wieder, das
Auge schaut die ganze Zeit in seine Bahn. Seine Zahlen stehen in config.py unter ALPHA_SLIDER_...
"""
import math
import random
import pygame
from entities.game_object import GameObject
from enums import BlockType
from sprite_manager import SpriteManager
from systems import enemy_bodies
from systems.physics_system import speed_factor, hop
import config

# Richtung -> Schritt (Spalte, Zeile); ROTATION: Reihenfolge beim Drehen im Editor (im Uhrzeigersinn)
DIRECTIONS = {"right": (1, 0), "down": (0, 1), "left": (-1, 0), "up": (0, -1)}
ROTATION = ["right", "down", "left", "up"]
DUST_COLORS = [(84, 109, 142), (53, 69, 91), (150, 160, 175)]  # Farben aus slidingblock.png (+ Staub)
WATER_COLORS = [(184, 226, 255), (84, 158, 244), (230, 245, 255)]  # Spritzer (wie beim Stein)
FALLBACK_COLOR = (84, 109, 142)


def next_direction(direction):
    """Die nächste Richtung im Uhrzeigersinn (rechts -> unten -> links -> oben -> rechts)"""
    return ROTATION[(ROTATION.index(direction) + 1) % len(ROTATION)]


def make_images(size, sprite="sliding_block"):
    """{"rest": Auge in der Mitte, "right"/"down"/"left"/"up": Auge schaut dorthin} - scharf auf
    size x size vergrößert. None ohne Bilddatei. sprite: "alpha_sliding_block" für den Alpha-Gleitstein"""
    image = SpriteManager().get_sprite(sprite)
    if image is None:
        return None
    w, h = image.get_size()

    def color(x, y):
        return tuple(image.get_at((x, y)))[:3] if 0 <= x < w and 0 <= y < h else None

    white, black = (255, 255, 255), (0, 0, 0)
    # Pupille: die schwarzen Pixel im weißen Auge
    pupil = [(x, y) for x in range(w) for y in range(h) if color(x, y) == black
             and any(color(x + dx, y + dy) == white for dx, dy in DIRECTIONS.values())]
    images = {"rest": pygame.transform.scale(image, (size, size))}
    for name, (dx, dy) in DIRECTIONS.items():
        looking = image.copy()
        if pupil and all(color(x + dx, y + dy) in (white, black) for x, y in pupil):
            for x, y in pupil:
                looking.set_at((x, y), white)
            for x, y in pupil:
                looking.set_at((x + dx, y + dy), black)
        images[name] = pygame.transform.scale(looking, (size, size))
    return images


class SlidingBlock(GameObject):
    MAX_STEP = 6.0  # px: weiter wird in einem Schritt nicht geprüft (sonst rutscht er durch Schleime)
    EPS = 0.5  # px Überlappung, die noch nicht zählt (Schleime stehen manchmal minimal im Boden)
    HITBOX_INSET = 2  # px: für den Stein etwas kleiner als das Bild (fair)
    BREAK_SLOWDOWN = 0.7  # ein zerbrochener Block bremst ihn auf diesen Anteil
    SHAKE = 2  # px: so stark wackelt er nach dem Aufprall
    CRUSH_LEFT = 0.3  # ein eingeklemmter Schleim platzt, wenn er auf diesen Anteil plattgedrückt ist
    SQUEEZE_OUT = 0.5  # steckt ein Schleim weniger als diesen Anteil vor ihm, wird er seitlich herausgedrückt
    CRUSH_SPEED = 45.0  # px/s: so langsam wird er, während er einen Schleim plattdrückt
    RIDE_TOLERANCE = 2.0  # px: so weit über ihm darf ein Schleim stehen und fährt noch mit
    SKY_OPEN = False  # True: oben ist der Levelrand offen (Gleitsteinregen fällt von dort herein)
    SOLID_KINDS = ("lotus", "boss")  # diese Gegner sind für ihn fest wie Blöcke
    CONFIG = "SLIDER"  # seine Zahlen in config.py: SLIDER_SPEED, ... (Alpha-Gleitstein: ALPHA_SLIDER_...)
    DUST_COLORS = DUST_COLORS
    WAKE_DELAY = 0.3  # s: so lange nach dem Aufwachen gleitet er los

    _images = None  # einmal geladen, von allen geteilt

    def __init__(self, col, row, direction, level):
        size = config.BLOCK_SIZE
        super().__init__(col * size, row * size, size, size)
        if SlidingBlock._images is None:
            SlidingBlock._images = make_images(int(size)) or {}
        self.level = level
        self.direction = direction if direction in DIRECTIONS else "right"
        self.dir = pygame.Vector2(DIRECTIONS[self.direction])
        self.home = pygame.Vector2(self.position)
        self.state = "sleep"  # sleep -> wait -> slide -> bump -> return -> wait -> slide ...
        self.timer = 0.0
        self.speed = 0.0
        self.shake_time = 0.0
        self.squeezed = []  # Schleime, die er gerade plattdrückt (die werden flach gezeichnet)
        self.in_water = False  # steckt er (mit seiner Mitte) im Wasser? Dann ist er langsamer
        self.particle_system = None  # wird vom GameScreen gesetzt
        self.is_dead = False  # (er geht nie kaputt)

    def set_particle_system(self, particle_system):
        self.particle_system = particle_system

    def _cfg(self, name):
        """Eine seiner Zahlen aus config.py (Gleitstein: SLIDER_..., Alpha-Gleitstein: ALPHA_SLIDER_...)"""
        return getattr(config, f"{self.CONFIG}_{name}")

    def _get_images(self):
        return SlidingBlock._images

    def is_solid(self):
        """Ist er für die anderen Gegner fest? (siehe systems/enemy_bodies.py)"""
        return True

    # ------------------------------------------------------------------ Ablauf

    def update(self, delta):
        self.shake_time = max(0.0, self.shake_time - delta)
        for enemy in self.squeezed:  # wird unten neu bestimmt (fährt er weg, ist der Schleim wieder rund)
            enemy.squeeze_rect = None
        self.squeezed = []
        self._check_water()
        slow = speed_factor(self.level, self.in_water)
        if self.state == "sleep":
            self.timer -= delta
            if self.timer <= 0 and self._should_wake():
                self.state, self.timer = "wait", self.WAKE_DELAY
                self._on_wake()
        elif self.state == "wait":
            self.timer -= delta
            if self.timer <= 0:
                self.state, self.speed = "slide", 0.0
        elif self.state == "slide":
            self.speed = min(self._cfg("SPEED"), self.speed + self._cfg("ACCELERATION") * delta)
            if self._move(self.dir, self.speed * slow * delta):
                self._bump()
            elif self.squeezed:
                self.speed = min(self.speed, self.CRUSH_SPEED)  # Plattdrücken bremst
        elif self.state == "bump":
            self.timer -= delta
            if self.timer <= 0:
                self.state = "return"
        elif self.state == "return":
            to_home = self.home - self.position
            step = min(to_home.length(), self._cfg("RETURN_SPEED") * slow * delta)
            if step > 0:
                self._move(-self.dir, step)  # (kommt er nicht weiter, versucht er es im nächsten Bild)
            if (self.home - self.position).length() < 0.01:
                self.position.update(self.home)
                self._back_home()
        self.update_bounds()

    def _check_water(self):
        """Ist er (mit seiner Mitte) im Wasser? Taucht er gerade ein: Platsch!"""
        in_water = self.level.is_water_at_point(self.position.x + self.width / 2,
                                                self.position.y + self.height / 2)
        if in_water and not self.in_water and self.state in ("slide", "return"):
            self._splash()
        self.in_water = in_water

    def _splash(self):
        if self.particle_system is None:
            return
        x, y = self.position.x + self.width / 2, self.position.y + self.height / 2
        for _ in range(12):
            self.particle_system.spawn_particle(
                x + random.uniform(-14, 14), y + random.uniform(-6, 4), random.choice(WATER_COLORS),
                vx=random.uniform(-90, 90), vy=random.uniform(-230, -90),
                lifetime=random.uniform(0.3, 0.5), size=random.uniform(2, 3.5), gravity=700.0)

    def _player_near(self):
        player = self.level.get_player()
        return abs(player.position.x + player.width / 2 - (self.position.x + self.width / 2)) <= config.SLIDER_WAKE_RANGE

    def _should_wake(self):
        """Gleitet er los? Der Gleitstein: sobald der Stein einmal nah ist (danach immer)"""
        return self._player_near()

    def _on_wake(self):
        pass

    def _back_home(self):
        """Wieder an seinem Platz: kurz warten, dann gleitet er wieder los"""
        self.state, self.timer = "wait", self._cfg("WAIT_TIME")

    def _bump(self):
        """Auf etwas Festes gestoßen: Staub, wackeln - gleich geht es zurück"""
        self.state, self.timer, self.speed = "bump", self._cfg("BUMP_TIME"), 0.0
        self.shake_time = self._cfg("BUMP_TIME")
        self._dust()

    # --------------------------------------------------------------- Bewegung

    def _move(self, direction, distance):
        """Ein Stück in direction gleiten (Blöcke zerbrechen, Schleime schieben, mittragen und
        quetschen). True, wenn er dabei auf etwas Festes gestoßen ist (dann steht er bündig davor)."""
        riders = self._riders() if direction.y >= 0 else []  # (nach oben schiebt er sie ja ohnehin)
        while distance > 0.001:
            step = min(self.MAX_STEP, distance)
            distance -= step
            old_x, old_y = self.position.x, self.position.y
            x, y = old_x + direction.x * step, old_y + direction.y * step
            limit = self._solid_limit(x, y, direction)
            if limit is not None:
                x, y = limit
            pushers = self._push_slimes(x, y, direction)
            self.position.update(x, y)
            self.update_bounds()
            self._push_guards(direction, pushers)
            for rider in riders:
                if not rider.is_dead:
                    self._carry(rider, x - old_x, y - old_y)
            if limit is not None:
                return True
        return False

    def _overlaps(self, x, y, w, h, left, top, right, bottom):
        eps = self.EPS
        return x + eps < right and x + w - eps > left and y + eps < bottom and y + h - eps > top

    def _blocks_at(self, x, y, w, h):
        """Feste Blöcke, die eine Box an dieser Stelle überlappen"""
        area = pygame.Rect(int(x) - 1, int(y) - 1, int(w) + 3, int(h) + 3)
        return [block for block in self.level.get_blocks_in_range(area)
                if self._overlaps(x, y, w, h, *self._edges(block.get_bounds()))]

    @staticmethod
    def _edges(rect):
        return rect.left, rect.top, rect.right, rect.bottom

    def _other_sliders_at(self, x, y, w, h):
        return [s for s in self.level.get_sliders() if s is not self and s.is_solid()
                and self._overlaps(x, y, w, h, *s.bounds_float())]

    def _obstacles(self, x, y, w, h, break_cracked=True):
        """Alles Feste, das eine Box an dieser Stelle überlappt: (links, oben, rechts, unten) -
        der Rand des Levels, Boden-Blöcke und die anderen Gleitsteine. Rissige Blöcke zerbrechen
        dabei (break_cracked) und zählen dann nicht."""
        level = self.level
        hits = []
        if x < 0:
            hits.append((-1e6, -1e6, 0.0, 1e6))
        if x + w > level.pixel_width:
            hits.append((level.pixel_width, -1e6, 1e6, 1e6))
        if y < 0 and not self.SKY_OPEN:
            hits.append((-1e6, -1e6, 1e6, 0.0))
        if y + h > level.pixel_height:
            hits.append((-1e6, level.pixel_height, 1e6, 1e6))
        for block in self._blocks_at(x, y, w, h):
            if block.get_type() == BlockType.CRACKED and break_cracked:
                self._break(block)
            else:
                hits.append(self._edges(block.get_bounds()))
        hits.extend(s.bounds_float() for s in self._other_sliders_at(x, y, w, h))
        # Lotusse und der Boss sind fest wie Blöcke
        hits.extend(body for _, _, body in enemy_bodies.hits(self.level, (x, y, x + w, y + h),
                                                              kinds=self.SOLID_KINDS, margin=self.EPS))
        return hits

    @staticmethod
    def _flush(x, y, w, h, obstacle, direction):
        """Stelle einer Box (w x h), die in direction gegen dieses Hindernis gestoßen ist (bündig davor)"""
        left, top, right, bottom = obstacle
        if direction.x > 0:
            x = left - w
        elif direction.x < 0:
            x = right
        if direction.y > 0:
            y = top - h
        elif direction.y < 0:
            y = bottom
        return x, y

    def _nearest_flush(self, start, x, y, w, h, obstacles, direction):
        """Von allen Hindernissen das, an das die Box zuerst stößt: ihre Stelle bündig davor"""
        stops = [self._flush(x, y, w, h, obstacle, direction) for obstacle in obstacles]
        return min(stops, key=lambda p: (p[0] - start[0]) * direction.x + (p[1] - start[1]) * direction.y)

    def _solid_limit(self, x, y, direction):
        """Ist an der neuen Stelle etwas Festes? Dann die Stelle bündig davor, sonst None.
        Rissige Blöcke im Weg zerbrechen dabei."""
        obstacles = self._obstacles(x, y, self.width, self.height)
        if not obstacles:
            return None
        return self._nearest_flush(self.position, x, y, self.width, self.height, obstacles, direction)

    def bounds_float(self):
        return (self.position.x, self.position.y, self.position.x + self.width, self.position.y + self.height)

    # ---------------------------------------------------------------- Schleime

    def _riders(self):
        """Schleime, die gerade auf ihm stehen (die trägt er mit)"""
        left, top, right, _ = self.bounds_float()
        riders = []
        for enemy in self.level.get_enemies():
            if enemy.is_dead or enemy.velocity.y < 0:
                continue
            feet = enemy.position.y + enemy.height
            if -self.EPS <= top - feet <= self.RIDE_TOLERANCE and \
                    enemy.position.x < right - 1 and enemy.position.x + enemy.width > left + 1:
                riders.append(enemy)
        return riders

    def _new_obstacles(self, enemy, x, y):
        """Hindernisse für den Schleim an der neuen Stelle - ohne die, in denen er schon vorher
        ein bisschen steckte (die halten ihn nicht auf)"""
        obstacles = self._obstacles(x, y, enemy.width, enemy.height)
        if not obstacles:
            return obstacles
        already = set(self._obstacles(enemy.position.x, enemy.position.y, enemy.width, enemy.height,
                                      break_cracked=False))
        return [o for o in obstacles if o not in already]

    def _carry(self, enemy, dx, dy):
        """Mitfahrenden Schleim mitnehmen - stößt er dabei gegen etwas Festes, bleibt er stehen
        (der Gleitstein rutscht unter ihm weg); einen rissigen Block drückt er dabei kaputt"""
        nx, ny = enemy.position.x + dx, enemy.position.y + dy
        if self._new_obstacles(enemy, nx, ny) or self._new_bodies(enemy, nx, ny):
            return
        self._place(enemy, nx, ny)

    def _new_bodies(self, enemy, x, y):
        """Andere Gegner (Schleime, Feen ...), in die der Schleim an der neuen Stelle hineinkäme -
        ohne die, in denen er schon vorher steckte"""
        w, h = enemy.width, enemy.height
        px, py = enemy.position.x, enemy.position.y
        inside = [owner for owner, _, _ in enemy_bodies.hits(self.level, (px, py, px + w, py + h), skip=(enemy,))]
        return enemy_bodies.hits(self.level, (x, y, x + w, y + h), skip=(enemy, self) + tuple(inside))

    @staticmethod
    def _place(enemy, x, y):
        """Schleim versetzen - für das Kollisionssystem zählt das nicht als eigene Bewegung"""
        enemy.prev_position.x += x - enemy.position.x
        enemy.prev_position.y += y - enemy.position.y
        enemy.position.update(x, y)
        enemy.update_bounds()

    def _push_slimes(self, x, y, direction):
        """Schleime vor sich herschieben - ein geschobener Schleim schiebt den nächsten mit.
        Ergebnis: alle Boxen, die schieben (er selbst und die geschobenen Schleime)"""
        pushers = {None: (x, y, self.width, self.height)}  # wer schiebt (None: er selbst) -> Box
        enemies = [e for e in self.level.get_enemies() if not e.is_dead]
        done = set()  # eingeklemmte oder herausgedrückte Schleime (die schieben nicht weiter)
        for _ in range(len(enemies)):
            pushed = False
            for enemy in enemies:
                if enemy.is_dead or id(enemy) in done:
                    continue
                for owner, pusher in list(pushers.items()):
                    if owner == id(enemy):
                        continue  # (ein Schleim schiebt sich nicht selbst)
                    amount = self._push_amount(pusher, enemy, direction)
                    if amount > 0:
                        box = self._shove(enemy, direction, amount, pusher)
                        if box is None:
                            done.add(id(enemy))
                            pushers.pop(id(enemy), None)
                        else:
                            pushers[id(enemy)] = box
                        pushed = True
                        break
            if not pushed:
                break
        return list(pushers.values())

    def _push_amount(self, pusher, enemy, direction):
        """So weit muss der Schleim weg, damit er nicht mehr im Schieber steckt (0: steckt nicht drin
        oder liegt dahinter / nur obendrauf)"""
        px, py, pw, ph = pusher
        ex, ey, ew, eh = enemy.position.x, enemy.position.y, enemy.width, enemy.height
        if direction.x:
            side_overlap = min(py + ph, ey + eh) - max(py, ey)  # obendrauf zählt nicht
            ahead = (ex + ew / 2 - (px + pw / 2)) * direction.x >= 0
            depth = (px + pw - ex) if direction.x > 0 else (ex + ew - px)
        else:
            side_overlap = min(px + pw, ex + ew) - max(px, ex)
            ahead = (ey + eh / 2 - (py + ph / 2)) * direction.y >= 0
            depth = (py + ph - ey) if direction.y > 0 else (ey + eh - py)
        if side_overlap <= 1.0 or not ahead:
            return 0.0
        return depth if depth > self.EPS else 0.0

    def _shove(self, enemy, direction, amount, pusher):
        """Schleim um amount in direction schieben. Kommt er nicht so weit (etwas Festes dahinter),
        wird er seitlich herausgedrückt oder plattgedrückt - None. Sonst seine neue Box."""
        w, h = enemy.width, enemy.height
        nx, ny = enemy.position.x + direction.x * amount, enemy.position.y + direction.y * amount
        obstacles = self._new_obstacles(enemy, nx, ny)  # (rissige Blöcke dahinter zerbrechen dabei)
        if not obstacles:
            self._place(enemy, nx, ny)
            if direction.y < 0:
                enemy.velocity.y = min(enemy.velocity.y, 0.0)  # wird hochgehoben
            elif direction.y > 0:
                enemy.velocity.y = max(enemy.velocity.y, 0.0)
            return nx, ny, w, h
        if self._squeeze_out(enemy, pusher, direction):
            return None
        # Eingeklemmt: so weit wie möglich ans Hindernis, der Rest wird plattgedrückt
        lx, ly = self._nearest_flush(enemy.position, nx, ny, w, h, obstacles, direction)
        if (lx - enemy.position.x) * direction.x + (ly - enemy.position.y) * direction.y > 0:
            self._place(enemy, lx, ly)
        self._squeeze(enemy, pusher, direction)
        return None

    def _squeeze_out(self, enemy, pusher, direction):
        """Steckt der Schleim nur ein kleines Stück vor dem Schieber, rutscht er seitlich heraus
        (wenn dort Platz ist) - True, wenn das geklappt hat"""
        px, py, pw, ph = pusher
        ex, ey, ew, eh = enemy.position.x, enemy.position.y, enemy.width, enemy.height
        if direction.x:
            overlap, size = min(py + ph, ey + eh) - max(py, ey), eh
            nx, ny = ex, (py - eh if ey + eh / 2 < py + ph / 2 else py + ph)  # oben drauf / unten vorbei
        else:
            overlap, size = min(px + pw, ex + ew) - max(px, ex), ew
            nx, ny = (px - ew if ex + ew / 2 < px + pw / 2 else px + pw), ey  # links / rechts vorbei
        if overlap >= size * self.SQUEEZE_OUT:
            return False
        if (self._obstacles(nx, ny, ew, eh, break_cracked=False) or self._touches_slider(nx, ny, ew, eh)
                or enemy_bodies.hits(self.level, (nx, ny, nx + ew, ny + eh), skip=(enemy,))):
            return False
        self._place(enemy, nx, ny)
        return True

    def _touches_slider(self, x, y, w, h):
        return self._overlaps(x, y, w, h, *self.bounds_float())

    def _squeeze(self, enemy, pusher, direction):
        """Eingeklemmten Schleim plattdrücken: er wird nur noch in den Platz zwischen Schieber und
        Hindernis gezeichnet - ist der zu schmal, platzt er"""
        px, py, pw, ph = pusher
        ex, ey, ew, eh = enemy.position.x, enemy.position.y, enemy.width, enemy.height
        if direction.x > 0:
            gap, size, rect = ex + ew - (px + pw), ew, (px + pw, ey, ex + ew - (px + pw), eh)
        elif direction.x < 0:
            gap, size, rect = px - ex, ew, (ex, ey, px - ex, eh)
        elif direction.y > 0:
            gap, size, rect = ey + eh - (py + ph), eh, (ex, py + ph, ew, ey + eh - (py + ph))
        else:
            gap, size, rect = py - ey, eh, (ex, ey, ew, py - ey)
        if gap <= size * self.CRUSH_LEFT:
            self._crush(enemy)
            return
        enemy.squeeze_rect = rect
        if direction.x:
            enemy.velocity.x = 0.0
        self.squeezed.append(enemy)

    def _crush(self, enemy):
        """Schleim ganz plattgedrückt: er platzt und spritzt zur Seite weg"""
        enemy.squeeze_rect = None
        enemy.die()
        self.shake_time = max(self.shake_time, 0.2)
        if self.particle_system is None:
            return
        cx, cy = enemy.position.x + enemy.width / 2, enemy.position.y + enemy.height / 2
        across = pygame.Vector2(self.dir.y, self.dir.x)  # quer zur Gleitrichtung
        for _ in range(26):
            side = random.choice((-1, 1))
            speed = random.uniform(80, 280)
            self.particle_system.spawn_particle(
                cx + random.uniform(-6, 6), cy + random.uniform(-6, 6), random.choice(enemy.PARTICLE_COLORS),
                vx=across.x * side * speed + random.uniform(-40, 40),
                vy=across.y * side * speed + random.uniform(-140, 20),
                lifetime=random.uniform(0.3, 0.65), size=random.uniform(2, 4), gravity=600.0)

    # ------------------------------------------------------------ Waldwächter

    def _push_guards(self, direction, pushers):
        """Feen, in die er (oder ein Schleim, den er schiebt) hineingeglitten ist, vor sich her-
        schieben - oder seitlich herausflattern lassen, wenn sie eingeklemmt sind. Geht beides
        nicht, werden sie zerquetscht."""
        for guard in self.level.get_guards():
            if guard.is_dead:
                continue
            g_left, g_top = guard.position.x, guard.position.y
            g_right, g_bottom = g_left + guard.width, g_top + guard.height
            # (genauer als bei Schleimen: die Fee selbst lässt keine Überlappung zu, sonst klebt sie fest)
            pusher = next(((px, py, px + pw, py + ph) for px, py, pw, ph in pushers
                           if g_left < px + pw - 0.01 and g_right > px + 0.01
                           and g_top < py + ph - 0.01 and g_bottom > py + 0.01), None)
            if pusher is None:
                continue
            left, top, right, bottom = pusher
            if direction.x:
                ahead = (right - g_left, 0.0) if direction.x > 0 else (left - g_right, 0.0)
                sideways = [(0.0, top - g_bottom), (0.0, bottom - g_top)]  # oben / unten vorbei
            else:
                ahead = (0.0, bottom - g_top) if direction.y > 0 else (0.0, top - g_bottom)
                sideways = [(left - g_right, 0.0), (right - g_left, 0.0)]  # links / rechts vorbei
            sideways.sort(key=lambda offset: abs(offset[0]) + abs(offset[1]))  # kürzerer Weg zuerst
            # Ein rissiger Block, gegen den er die Fee drückt, zerbricht
            self._obstacles(g_left + ahead[0], g_top + ahead[1], guard.width, guard.height)
            if not any(guard.shove(*offset) for offset in [ahead] + sideways):
                self._crush_guard(guard)

    def _crush_guard(self, guard):
        """Fee eingeklemmt und kein Platz zum Herausflattern: zerquetscht (zerfällt in Blätter)"""
        guard.die()
        self.shake_time = max(self.shake_time, 0.2)

    # ---------------------------------------------------------------- Blöcke

    def _break(self, block):
        """Rissigen Block zerbrechen: Brocken in den Farben des Blocks fliegen nach vorne weg"""
        if block.is_destroyed:
            return
        self.level.destroy_block(block)
        self.speed *= self.BREAK_SLOWDOWN
        self.shake_time = max(self.shake_time, 0.12)
        if self.particle_system is None:
            return
        sprite = block.sprite
        bx, by = block.position.x, block.position.y
        for _ in range(16):
            px, py = random.uniform(2, block.width - 2), random.uniform(2, block.height - 2)
            if sprite is not None:
                color = tuple(sprite.get_at((int(px), int(py))))[:3]
            else:
                color = config.COLOR_CRACKED_BLOCK
            self.particle_system.spawn_particle(
                bx + px, by + py, color,
                vx=self.dir.x * random.uniform(60, 220) + random.uniform(-70, 70),
                vy=self.dir.y * random.uniform(60, 220) + random.uniform(-200, -40),
                lifetime=random.uniform(0.35, 0.7), size=random.uniform(2.5, 4.5), gravity=800.0)

    def _dust(self):
        """Staub an der Vorderseite beim Aufprall"""
        if self.particle_system is None:
            return
        cx = self.position.x + self.width / 2 + self.dir.x * self.width / 2
        cy = self.position.y + self.height / 2 + self.dir.y * self.height / 2
        across = pygame.Vector2(self.dir.y, self.dir.x)
        for _ in range(12):
            t = random.uniform(-0.5, 0.5)
            self.particle_system.spawn_particle(
                cx + across.x * t * self.width, cy + across.y * t * self.height, random.choice(self.DUST_COLORS),
                vx=-self.dir.x * random.uniform(20, 90) + across.x * t * 160,
                vy=-self.dir.y * random.uniform(20, 90) + across.y * t * 160 - 30,
                lifetime=random.uniform(0.25, 0.5), size=random.uniform(2, 3.5), gravity=200.0)

    # ------------------------------------------------------------ Stein (Spieler)

    def get_hitbox(self):
        return self.bounds.inflate(-2 * self.HITBOX_INSET, -2 * self.HITBOX_INSET)

    def push_away(self, player):
        """Vom Kollisionssystem aufgerufen, wenn er den Stein berührt: den Stein auf der Seite mit
        der kleinsten Überlappung hinausschieben (nicht in Blöcke hinein) und hüpfen lassen"""
        box = self.get_hitbox()
        p = player.get_bounds()
        pushes = {(-1, 0): p.right - box.left, (1, 0): box.right - p.left,
                  (0, -1): p.bottom - box.top, (0, 1): box.bottom - p.top}
        for (dx, dy), _ in sorted(pushes.items(), key=lambda item: item[1]):
            if self._shift_player(player, dx, dy):
                break
        if player.velocity.y > hop(player, -240):
            player.velocity.y = hop(player, -240)  # kleiner Hüpfer weg vom Gleitstein (gleich hoch, auch im Weltraum)

    def _shift_player(self, player, dx, dy):
        """Den Stein in Schritten von 2 px aus dem Gleitstein schieben. False, wenn ein Block im Weg ist."""
        start = pygame.Vector2(player.position)
        for _ in range(40):
            if not player.get_bounds().colliderect(self.get_hitbox()):
                return True
            player.position.x += dx * 2
            player.position.y += dy * 2
            player.update_bounds()
            if self.level.get_blocks_in_range(player.get_bounds()) or player.position.x < 0 \
                    or player.position.x + player.width > self.level.pixel_width:
                break
        player.position.update(start)
        player.update_bounds()
        return False

    # ---------------------------------------------------------------- Zeichnen

    def render(self, surface, camera_offset):
        x = self.position.x - camera_offset[0]
        y = self.position.y - camera_offset[1]
        if self.shake_time > 0:
            x += random.randint(-self.SHAKE, self.SHAKE)
            y += random.randint(-self.SHAKE, self.SHAKE)
        images = self._get_images()
        if not images:
            pygame.draw.rect(surface, self.DUST_COLORS[0], (int(x), int(y), int(self.width), int(self.height)))
            return
        surface.blit(images[self.direction] if self._looking() else images["rest"], (int(x), int(y)))

    def _looking(self):
        """Schaut das Auge in seine Richtung? (sonst geradeaus)"""
        return self.state in ("wait", "slide", "bump")


ALPHA_DUST_COLORS = [(111, 49, 152), (146, 107, 183), (200, 180, 220)]  # Farben aus alpha_sliding_block.png (+ Staub)


class AlphaSlidingBlock(SlidingBlock):
    """Alpha-Gleitstein: wie der Gleitstein, aber schneller - und er gleitet erst los, wenn er den
    Stein sieht (siehe oben)"""

    CONFIG = "ALPHA_SLIDER"
    DUST_COLORS = ALPHA_DUST_COLORS
    _alpha_images = None  # einmal geladen, von allen Alpha-Gleitsteinen geteilt

    def __init__(self, col, row, direction, level):
        super().__init__(col, row, direction, level)
        self.WAKE_DELAY = config.ALPHA_SLIDER_REACTION

    def _get_images(self):
        if AlphaSlidingBlock._alpha_images is None:
            AlphaSlidingBlock._alpha_images = make_images(int(config.BLOCK_SIZE), "alpha_sliding_block") or {}
        return AlphaSlidingBlock._alpha_images

    def _should_wake(self):
        return self.sees_player()

    def _on_wake(self):
        self.shake_time = config.ALPHA_SLIDER_REACTION  # zittert kurz: gleich schießt er los!

    def _back_home(self):
        """Wieder an seinem Platz: kurz ausruhen, dann lauert er wieder, bis er den Stein sieht"""
        self.state, self.timer = "sleep", config.ALPHA_SLIDER_REST

    def _looking(self):
        return self.state != "return"  # beim Lauern schaut er in seine Bahn

    def sees_player(self):
        """Sieht er den Stein? Der Stein ist vor ihm - in seiner Bahn oder bis zu
        config.ALPHA_SLIDER_SIDE_SIGHT Felder daneben -, höchstens config.ALPHA_SLIDER_SIGHT weit
        weg, und die Sicht ist frei (siehe _clear_view)."""
        player = self.level.get_player()
        if player is None:
            return False
        size = config.BLOCK_SIZE
        side = config.ALPHA_SLIDER_SIDE_SIGHT * size  # so weit neben der Bahn sieht er auch noch
        px, py, pw, ph = player.position.x, player.position.y, player.width, player.height
        x, y, w, h = self.position.x, self.position.y, self.width, self.height
        dx, dy = int(self.dir.x), int(self.dir.y)
        if dx:  # waagrecht: der Stein muss in seiner Zeile sein (oder knapp darüber/darunter) ...
            if not (py < y + h + side and py + ph > y - side):
                return False
            gap = px - (x + w) if dx > 0 else x - (px + pw)  # ... und davor
        else:  # senkrecht: in seiner Spalte (oder knapp links/rechts daneben)
            if not (px < x + w + side and px + pw > x - side):
                return False
            gap = py - (y + h) if dy > 0 else y - (py + ph)
        if gap < -size / 2 or gap > config.ALPHA_SLIDER_SIGHT:
            return False
        return self._clear_view(player)

    def _clear_view(self, player):
        """Freie Sicht auf den Stein: Auf der Linie von seiner Mitte zur Mitte des Steins ist kein
        Boden-Block und kein anderer Gleitstein. Rissige Blöcke versperren ihm die Sicht nicht: die
        zerbricht er beim Hingleiten (sonst bliebe er hinter ihnen für immer liegen)."""
        size = config.BLOCK_SIZE
        sx, sy = self.position.x + self.width / 2, self.position.y + self.height / 2
        tx, ty = player.position.x + player.width / 2, player.position.y + player.height / 2
        own = (int(sx // size), int(sy // size))
        others = {(int(round(s.position.x / size)), int(round(s.position.y / size)))
                  for s in self.level.get_sliders() if s is not self and s.is_solid()}
        steps = max(1, int(math.hypot(tx - sx, ty - sy) / (size / 4)))  # alle Viertel-Felder nachsehen
        for i in range(1, steps + 1):
            t = i / steps
            cell = (int((sx + (tx - sx) * t) // size), int((sy + (ty - sy) * t) // size))
            if cell == own:
                continue
            block = self.level.block_grid.get(cell)
            if (block is not None and block.is_solid() and block.get_type() != BlockType.CRACKED) or cell in others:
                return False
        return True
