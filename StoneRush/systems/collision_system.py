"""
Collision system for AABB collision detection
Ported from CollisionSystem.java
"""
import pygame
from enums import BlockType
from systems import enemy_bodies
import config
import sound_effects


class CollisionSystem:
    """Handles all collision detection and resolution"""

    def __init__(self, level):
        self.level = level

    def update(self, delta):
        """Update all collisions"""
        player = self.level.get_player()

        # Player vs Level Boundaries
        self._handle_player_boundary_collisions(player)

        # Player vs Blocks
        self._handle_player_block_collisions(player)

        # Player vs Power-ups (fest wie ein Block - Rammen zerbricht sie)
        self._handle_player_power_ups(player)

        # Player vs Enemies
        self._handle_player_enemy_collisions(player)

        # Enemies vs Enemies (nicht alle zu einem Klumpen verschmelzen)
        self._separate_enemies()

        # Enemies vs Blocks (nur die wachen - schlafende liegen still, siehe config.ENEMY_SLEEP_MARGIN)
        for enemy in self.level.get_awake_enemies():
            self._handle_enemy_block_collisions(enemy)

        # Kein Gegner steckt in einem anderen (systems/enemy_bodies.py)
        self._resolve_overlaps()

    def _handle_player_boundary_collisions(self, player):
        """Handle collisions between player and level boundaries (invisible walls)"""
        import config

        pos = player.get_position()
        vel = player.get_velocity()
        bounds = player.get_bounds()

        # Calculate level boundaries
        level_width = self.level.pixel_width
        level_height = config.LEVEL_HEIGHT_BLOCKS * config.BLOCK_SIZE

        # Left boundary (x = 0)
        if pos.x < 0:
            pos.x = 0
            vel.x = 0

        # Right boundary (x = level_width - player_width)
        if pos.x + bounds.width > level_width:
            pos.x = level_width - bounds.width
            vel.x = 0

        # Top boundary (y = 0)
        if pos.y < 0:
            pos.y = 0
            vel.y = 0

        # Update bounds after position changes
        player.update_bounds()

    def _handle_player_block_collisions(self, player):
        """Handle collisions between player and blocks"""
        player_bounds = player.get_bounds()

        # Expand search area slightly
        search_area = pygame.Rect(
            player_bounds.x - 32,
            player_bounds.y - 32,
            player_bounds.width + 64,
            player_bounds.height + 64
        )

        nearby_blocks = self.level.get_blocks_in_range(search_area)

        # Ground check: Prüfe ob der Spieler DIREKT auf einem Block steht
        # Der Spieler muss mindestens zur Hälfte horizontal auf dem Block sein
        is_on_ground = False
        player_center_x = player_bounds.centerx
        player_bottom = player_bounds.bottom

        for block in nearby_blocks:
            b_bounds = block.get_bounds()

            # 1. Vertikale Prüfung: Spieler muss direkt auf dem Block stehen (max 3 Pixel Abstand)
            vertical_distance = player_bottom - b_bounds.top
            if vertical_distance < 0 or vertical_distance > 3:
                continue  # Nicht nah genug am Block

            # 2. Horizontale Prüfung: Spieler-Mitte muss über dem Block sein
            if player_center_x >= b_bounds.left and player_center_x <= b_bounds.right:
                is_on_ground = True
                break

        player.set_grounded(is_on_ground)

        for block in nearby_blocks:
            player_bounds = player.get_bounds()  # Refresh bounds after each collision
            if player_bounds.colliderect(block.get_bounds()):
                self._resolve_player_block_collision(player, block)

    def _resolve_player_block_collision(self, player, block):
        """
        Resolve collision using minimum overlap method.
        Resolves the axis with the SMALLEST overlap first.
        """
        p_bounds = player.get_bounds()
        b_bounds = block.get_bounds()
        pos = player.get_position()
        vel = player.get_velocity()

        # Calculate overlap on each side
        overlap_left = p_bounds.right - b_bounds.left
        overlap_right = b_bounds.right - p_bounds.left
        overlap_top = p_bounds.bottom - b_bounds.top
        overlap_bottom = b_bounds.bottom - p_bounds.top

        # Find the minimum overlap - this tells us which direction to push
        min_overlap = min(overlap_left, overlap_right, overlap_top, overlap_bottom)

        # Unschlagbar (Power-up): rissige Blöcke zerbrechen, wenn er dagegen läuft oder mit dem Kopf
        # dagegen springt - nicht die, auf denen er steht (sonst fiele er vielleicht in einen Abgrund)
        if (player.is_invincible() and block.get_type() == BlockType.CRACKED
                and min_overlap != overlap_top):
            push = ((vel.x > 0) - (vel.x < 0), -1 if min_overlap == overlap_bottom else 0)
            self.level.destroy_block(block, push=push)
            return

        # Resolve based on minimum overlap
        if min_overlap == overlap_top:
            # Push player UP (landing on block)
            pos.y = b_bounds.top - p_bounds.height
            if vel.y > 220:  # gelandet (nicht nur stehen geblieben): Plock - lauter, je schneller
                sound_effects.play("land", volume=min(0.35, 0.1 + (vel.y - 220) / 2000), limit=1)
            vel.y = 0
            player.set_grounded(True)
            player.update_bounds()
            # Blöcke, auf denen man steht oder landet, gehen nicht kaputt -
            # auch nicht im Dash (gerammt wird nur seitlich, siehe unten)

        elif min_overlap == overlap_bottom:
            # Push player DOWN (hitting ceiling)
            pos.y = b_bounds.bottom
            vel.y = 0
            player.update_bounds()

        elif min_overlap == overlap_left:
            # Push player LEFT (hitting wall from left side)
            pos.x = b_bounds.left - p_bounds.width
            vel.x = 0
            player.update_bounds()

            if player.is_ramming():
                if block.get_type() == BlockType.CRACKED:
                    self.level.destroy_block(block, push=(1, 0))
                else:
                    player.stop_ram()

        elif min_overlap == overlap_right:
            # Push player RIGHT (hitting wall from right side)
            pos.x = b_bounds.right
            vel.x = 0
            player.update_bounds()

            if player.is_ramming():
                if block.get_type() == BlockType.CRACKED:
                    self.level.destroy_block(block, push=(-1, 0))
                else:
                    player.stop_ram()

    def _handle_player_power_ups(self, player):
        """Power-ups (entities/power_up.py): Der Stein kommt nicht durch sie hindurch (wie bei einem
        Block: auf der Seite mit der kleinsten Überlappung hinaus, man kann auch darauf stehen) -
        im Dash zerbricht er sie und bekommt ihre Kraft"""
        for power_up in self.level.get_power_ups():
            if power_up.collected or power_up.lost:
                continue
            p_bounds, b_bounds = player.get_bounds(), power_up.get_bounds()
            if not p_bounds.colliderect(b_bounds):
                continue
            if not getattr(power_up, "SOLID", True):  # HEART: nicht fest - berühren genügt
                power_up.touch(player)
                continue
            if player.is_ramming():
                power_up.collect(player)
                player.trigger_impact_freeze()
                continue
            pos, vel = player.get_position(), player.get_velocity()
            overlap = {"top": p_bounds.bottom - b_bounds.top, "bottom": b_bounds.bottom - p_bounds.top,
                       "left": p_bounds.right - b_bounds.left, "right": b_bounds.right - p_bounds.left}
            side = min(overlap, key=overlap.get)
            if side == "top" and vel.y >= 0:
                pos.y = b_bounds.top - p_bounds.height  # steht darauf
                vel.y = 0
                player.set_grounded(True)
            elif side == "bottom" and vel.y < 0:
                pos.y = b_bounds.bottom
                vel.y = 0
            elif side in ("left", "top", "bottom") and p_bounds.centerx < b_bounds.centerx:
                pos.x = b_bounds.left - p_bounds.width
                vel.x = min(vel.x, 0)
            else:
                pos.x = b_bounds.right
                vel.x = max(vel.x, 0)
            player.update_bounds()
        self.level.remove_used_power_ups()

    def _handle_player_enemy_collisions(self, player):
        """Handle collisions between player and enemies (unschlagbar nach einem Power-up: Berühren
        erledigt Schleime, Lotusse und Waldwächter wie Rammen)"""
        player_bounds = player.get_bounds()
        mighty = player.is_invincible()

        for enemy in self.level.get_enemies():
            if enemy.is_dead:
                continue

            if player_bounds.colliderect(enemy.get_bounds()):
                if player.is_ramming():
                    # Destroy enemy and trigger impact freeze (unschlagbar: ohne zu stocken)
                    enemy.die()
                    if not mighty:
                        player.trigger_impact_freeze()
                elif mighty:
                    enemy.die()
                elif player.take_damage() and enemy.MAKES_DIZZY:
                    player.dizzy_hit = True  # Wüstenschleim: der Bildschirm kippt (GameScreen)

        # Clean up dead enemies
        self.level.remove_dead_enemies()

        # Verdächtige Lotusse: nur gefährlich, solange sie draußen sind (unter Wasser nicht)
        for lotus in self.level.get_lotuses():
            if lotus.is_dangerous() and player_bounds.colliderect(lotus.get_hitbox()):
                if player.is_ramming():
                    lotus.die()
                    if not mighty:
                        player.trigger_impact_freeze()
                elif mighty:
                    lotus.die()
                else:
                    player.take_damage()
        self.level.remove_dead_lotuses()

        # Waldwächter: Rammen erledigt ihn, Berühren kostet ein Leben (dann prallt er zurück)
        for guard in self.level.get_guards():
            if guard.is_dead or not player_bounds.colliderect(guard.get_hitbox()):
                continue
            if player.is_ramming():
                guard.die()
                if not mighty:
                    player.trigger_impact_freeze()
            elif mighty:
                guard.die()
            elif guard.can_hurt():
                player.take_damage()
                guard.bounce_off(player)
        self.level.remove_dead_guards()

        # Gleitsteine: Berühren kostet ein Leben, Rammen prallt ab (ohne Leben zu kosten) -
        # beides schubst den Stein weg. Kaputt geht ein Gleitstein nie.
        for slider in self.level.get_sliders():
            if player.get_bounds().colliderect(slider.get_hitbox()):
                if player.is_ramming():
                    player.stop_ram()
                else:
                    player.take_damage()
                slider.push_away(player)

        # Shooter: er selbst ist ein Block (siehe oben) - seine Kugeln kosten ein Leben, im Dash
        # zerplatzen sie einfach (wie die von Lord Slimer)
        for shooter in self.level.get_shooters():
            for shot in shooter.shots:
                if not shot.is_dead and player.get_bounds().colliderect(shot.get_hitbox()):
                    shot.pop()
                    if not player.is_ramming():
                        player.take_damage()
        # die roten Kugeln der SLIMERS MINIONS (entities/slimer_minion.py): genauso
        for shot in self.level.enemy_shots:
            if not shot.is_dead and player.get_bounds().colliderect(shot.get_hitbox()):
                shot.pop()
                if not player.is_ramming():
                    player.take_damage()

        self._handle_boss(player)

    def _handle_boss(self, player):
        """Boss (entities/boss.py): seine Kugeln, seine Schutzblase - und Rammen ohne Blase"""
        boss = self.level.boss
        if boss is None or boss.is_defeated():
            return
        player_bounds = player.get_bounds()

        # Kugeln: kosten ein Leben - im Dash zerplatzen sie einfach
        for shot in boss.shots:
            if not shot.is_dead and player_bounds.colliderect(shot.get_hitbox()):
                shot.pop()
                if not player.is_ramming():
                    player.take_damage()

        if boss.grace > 0:
            return  # gerade getroffen: kurz zählt keine Berührung
        if boss.shielded:
            # Schutzblase: Rammen prallt ab, Berühren tut weh - beides schubst den Stein weg
            if boss.bubble_touches(player_bounds):
                if player.is_ramming():
                    player.stop_ram()
                else:
                    player.take_damage()
                boss.push_away(player)
        elif player.is_ramming() and player_bounds.colliderect(boss.get_hitbox()):
            # Ohne Blase: Rammen trifft (Berühren ohne Rammen tut nicht weh - er ist wehrlos)
            direction = player.locked_dash_direction.get_value() if player.locked_dash_direction else (
                1 if boss.center().x >= player_bounds.centerx else -1)
            if boss.take_hit(direction):
                player.trigger_impact_freeze()
                if boss.HIT_SOUND:
                    sound_effects.play(boss.HIT_SOUND, volume=0.6, limit=2)

    ENEMY_SEPARATION_STEP = 1.5  # px pro Frame, mit denen sich überlappende Gegner wegschieben
    ENEMY_SLIDE_STEP = 2.5  # px pro Frame, mit denen ein Schleim vom Kopf eines anderen rutscht
    ENEMY_OVERLAP_TOLERANCE = 1.0  # px Überlappung, die noch als "berühren" gilt, nicht als "drinstecken"
    EPSILON = 0.01

    def _separate_enemies(self):
        """Überlappende Gegner sanft auseinanderschieben - und Schleime, die auf einem anderen
        stehen, zur Seite abrutschen lassen (Schleime sind rund: keine Türme)"""
        enemies = [e for e in self.level.get_awake_enemies() if not e.is_dead]
        for enemy in enemies:
            other = enemy.standing_on
            if other is None or other.is_dead:
                continue
            # Der untere nimmt ihn ein Stück mit (sonst läuft er unter ihm weg, und der obere
            # fällt senkrecht runter - im schlimmsten Fall in den Abgrund) ...
            carried = other.position.x - other.prev_position.x
            # ... und dabei rutscht er zur sicheren Seite herunter
            self._push_enemy(enemy, carried + enemy.off_head_side() * self.ENEMY_SLIDE_STEP)
        for i, a in enumerate(enemies):
            for b in enemies[i + 1:]:
                overlap_x = (min(a.position.x + a.width, b.position.x + b.width)
                             - max(a.position.x, b.position.x))
                overlap_y = (min(a.position.y + a.height, b.position.y + b.height)
                             - max(a.position.y, b.position.y))
                if overlap_x <= 0 or overlap_y <= 0:
                    continue
                push = min(overlap_x / 2, self.ENEMY_SEPARATION_STEP)
                direction = -1 if a.position.x <= b.position.x else 1
                self._push_enemy(a, direction * push)
                self._push_enemy(b, -direction * push)

    def _push_enemy(self, enemy, amount):
        """Gegner seitlich schieben - aber nie über eine Kante in den Abgrund"""
        new_center = enemy.position.x + amount + enemy.width / 2
        feet_row = int((enemy.position.y + enemy.height + 2) // config.BLOCK_SIZE)
        if not self.level.column_has_floor(int(new_center // config.BLOCK_SIZE), feet_row):
            return
        enemy.position.x += amount

    def _enemy_block_hits(self, x, y, width, height):
        """Umrisse aller festen Blöcke, die eine Gegner-Box an dieser Stelle überlappen"""
        eps = self.EPSILON
        area = pygame.Rect(int(x) - 1, int(y) - 1, int(width) + 3, int(height) + 3)
        hits = []
        for block in self.level.get_blocks_in_range(area):
            b = block.get_bounds()
            if (x + eps < b.right and x + width - eps > b.left and
                    y + eps < b.bottom and y + height - eps > b.top):
                hits.append(b)
        return hits

    def _enemy_obstacles(self, enemy, x, y, slime_margin=0.0, others=None):
        """Alles Feste, das die Box des Gegners an dieser Stelle überlappt: Blöcke UND die
        anderen Schleime (so können Schleime nicht ineinander laufen oder fallen).
        slime_margin: so viele px dürfen sich Schleime überlappen, ohne dass es zählt.
        others: die anderen Gegner (keine Schleime) in der Nähe, schon vorsortiert - sonst alle.
        Ergebnis: Liste von (Schlüssel, links, oben, rechts, unten)"""
        width, height = enemy.width, enemy.height
        hits = [((b.x, b.y), b.left, b.top, b.right, b.bottom)
                for b in self._enemy_block_hits(x, y, width, height)]
        eps = self.EPSILON + slime_margin
        for other in self.level.get_enemies():
            if other is enemy or other.is_dead:
                continue
            ox, oy = other.position.x, other.position.y
            if (x + eps < ox + other.width and x + width - eps > ox and
                    y + eps < oy + other.height and y + height - eps > oy):
                hits.append((id(other), ox, oy, ox + other.width, oy + other.height))
        # Gleitsteine sind für Schleime wie Blöcke (Schlüssel ist kein int: zählt nicht als Schleim),
        # Feen, Lotusse und der Boss auch - in keinen Gegner kann ein Schleim hinein
        eps = self.EPSILON
        for owner, kind in (enemy_bodies.all_bodies(self.level) if others is None else others):
            if kind == "slime":
                continue  # (die stehen oben schon)
            left, top, right, bottom = enemy_bodies.box(owner, kind)
            if x + eps < right and x + width - eps > left and y + eps < bottom and y + height - eps > top:
                hits.append(((kind, id(owner)), left, top, right, bottom))
        return hits

    def _handle_enemy_block_collisions(self, enemy):
        """Gegner aus Blöcken (und anderen Schleimen) herausschieben - erst waagrecht, dann senkrecht.

        Waagrecht wird auf der alten Höhe geprüft (Wände), senkrecht an der neuen
        x-Position (Boden/Decke). So hält ein Schleim, der an einer hohen Wand
        hochspringt oder herunterrutscht, die Fugen zwischen den Wandblöcken nicht
        für Boden oder Decke und klebt nicht in der Luft an der Wand fest."""
        if enemy.is_dead:
            return

        pos = enemy.get_position()
        vel = enemy.get_velocity()
        prev = enemy.prev_position
        width, height = enemy.width, enemy.height

        # Unsichtbare Wände links und rechts
        if pos.x < 0:
            pos.x = 0
            vel.x = 0
        elif pos.x + width > self.level.pixel_width:
            pos.x = self.level.pixel_width - width
            vel.x = 0

        # Was schon vor diesem Frame überlappt hat, wird hier nicht aufgelöst:
        # Blöcke löst Schritt 3 auf, Schleime schiebt _separate_enemies sanft auseinander.
        # Bei Schleimen zählt erst echtes Ineinanderstecken (über 1 px): Ein Schleim, auf dem
        # einer gelandet ist, sinkt pro Bild ein paar Zehntel-Pixel in den Boden ein und wird
        # wieder herausgeschoben - ohne Toleranz würde der obere dann durch ihn durchfallen
        # Die anderen Gegner (keine Schleime), die ihm in diesem Bild nahe kommen können
        others = enemy_bodies.near(self.level, (min(pos.x, prev.x), min(pos.y, prev.y),
                                                max(pos.x, prev.x) + width, max(pos.y, prev.y) + height),
                                   4.0, skip=(enemy,), kinds=("fee", "lotus", "slider", "boss"))
        stuck_before = {hit[0] for hit in self._enemy_obstacles(enemy, prev.x, prev.y,
                                                                 slime_margin=self.ENEMY_OVERLAP_TOLERANCE,
                                                                 others=others)}

        # Gezählt wird bei jedem Schritt nur, was in Bewegungsrichtung VOR dem Schleim lag
        # (z.B. nicht der Schleim, auf dem er mit ein paar Zehntel-Pixel Überlappung steht)
        tol = self.ENEMY_OVERLAP_TOLERANCE

        # 1) Waagrecht (auf der alten Höhe): Wände und andere Schleime
        if pos.x != prev.x:
            hits = [h for h in self._enemy_obstacles(enemy, pos.x, prev.y, others=others)
                    if h[0] not in stuck_before
                    and (h[1] >= prev.x + width - tol if pos.x > prev.x else h[3] <= prev.x + tol)]
            self._note_air_bump(enemy, hits)
            if hits:
                if pos.x > prev.x:
                    pos.x = min(left for _, left, _, _, _ in hits) - width
                    if vel.x > 0:
                        vel.x = 0
                else:
                    pos.x = max(right for _, _, _, right, _ in hits)
                    if vel.x < 0:
                        vel.x = 0

        # 2) Senkrecht (an der neuen x-Position): landen / Kopf stoßen - auch auf/unter einem Schleim
        if pos.y != prev.y:
            hits = [h for h in self._enemy_obstacles(enemy, pos.x, pos.y, others=others)
                    if h[0] not in stuck_before
                    and (h[2] >= prev.y + height - tol if pos.y > prev.y else h[4] <= prev.y + tol)]
            self._note_air_bump(enemy, hits)
            if hits:
                if pos.y > prev.y:
                    pos.y = min(top for _, _, top, _, _ in hits) - height
                    if vel.y > 0:
                        vel.y = 0
                else:
                    pos.y = max(bottom for _, _, _, _, bottom in hits)
                    if vel.y < 0:
                        vel.y = 0

        # 3) Steckte schon vorher in einem Block -> kürzester Weg raus (links, rechts oder nach oben)
        for b in self._enemy_block_hits(pos.x, pos.y, width, height):
            if not (pos.x < b.right and pos.x + width > b.left and
                    pos.y < b.bottom and pos.y + height > b.top):
                continue  # schon durch einen anderen Block herausgeschoben
            push_left = pos.x + width - b.left
            push_right = b.right - pos.x
            push_up = pos.y + height - b.top
            smallest = min(push_left, push_right, push_up)
            if smallest == push_up:
                pos.y = b.top - height
                if vel.y > 0:
                    vel.y = 0
            elif smallest == push_left:
                pos.x = b.left - width
            else:
                pos.x = b.right

        enemy.update_bounds()
        support = self._enemy_support(enemy, others)
        enemy.standing_on = None if support in (None, "block") else support  # steht auf einem Schleim?
        enemy.set_grounded(support is not None)

    # ------------------------------------------------- kein Gegner in einem anderen

    OVERLAP_ROUNDS = 4  # so oft wird nachgeschaut (ein herausgeschobener kann in den nächsten rutschen)

    def _resolve_overlaps(self):
        """Steckt ein Gegner in einem anderen, wird er auf dem kürzesten freien Weg herausgeschoben
        (Schleime und Feen - Gleitsteine, Lotusse und der Boss bewegen sich nicht weg)"""
        level = self.level
        for _ in range(self.OVERLAP_ROUNDS):
            bodies = [(owner, kind, enemy_bodies.box(owner, kind)) for owner, kind in enemy_bodies.all_bodies(level)]
            bodies.sort(key=lambda body: body[2][0])
            moved = False
            for i, (a, kind_a, box_a) in enumerate(bodies):
                for b, kind_b, box_b in bodies[i + 1:]:
                    if box_b[0] >= box_a[2]:
                        break  # (nach links sortiert: alle weiteren liegen weiter rechts)
                    if not enemy_bodies.overlaps(enemy_bodies.box(a, kind_a), enemy_bodies.box(b, kind_b)):
                        continue
                    if self._push_apart((a, kind_a), (b, kind_b)):
                        moved = True
            if not moved:
                return

    def _push_apart(self, first, second):
        """Zwei ineinandersteckende Gegner trennen: der bewegliche (oder einer von beiden) rückt auf
        dem kürzesten Weg heraus, dorthin, wo Platz ist. True, wenn es geklappt hat."""
        moves = []
        for (owner, kind), (other, other_kind) in ((first, second), (second, first)):
            if kind not in enemy_bodies.MOVABLE or (kind == "slime" and owner.squeeze_rect is not None):
                continue
            l, t, r, b = enemy_bodies.box(owner, kind)
            ol, ot, o_r, ob = enemy_bodies.box(other, other_kind)
            down_cost = 3.0 if kind == "slime" else 1.0  # Schleime lieber nicht in den Boden drücken
            for dx, dy, cost in ((ol - r, 0.0, 1.0), (o_r - l, 0.0, 1.0), (0.0, ot - b, 1.0), (0.0, ob - t, down_cost)):
                moves.append((abs(dx + dy) * cost, owner, kind, dx, dy))
        moves.sort(key=lambda move: move[0])
        for strict in (True, False):  # erst nur dorthin, wo ganz frei ist - sonst darf er einen
            for _, owner, kind, dx, dy in moves:  # anderen beweglichen anschubsen (der rückt dann weiter)
                if self._free_for(owner, kind, dx, dy, strict):
                    enemy_bodies.nudge(owner, kind, dx, dy)
                    return True
        return False

    def _free_for(self, owner, kind, dx, dy, strict):
        """Passt der Gegner um (dx, dy) verschoben hin? (im Level, kein Block, kein Körper -
        wenn nicht strict, zählen nur die festen Körper)"""
        level = self.level
        l, t, r, b = enemy_bodies.box(owner, kind)
        l, t, r, b = l + dx, t + dy, r + dx, b + dy
        if l < 0 or r > level.pixel_width or b > level.pixel_height or (kind == "fee" and t < 0):
            return False
        size = config.BLOCK_SIZE
        eps = self.EPSILON
        for col in range(int((l + eps) // size), int((r - eps) // size) + 1):
            for row in range(int((t + eps) // size), int((b - eps) // size) + 1):
                if level.is_solid_at(col, row):
                    return False
        if kind == "slime" and dx and owner.is_grounded:
            # (nie über eine Kante in den Abgrund schieben - wie _push_enemy)
            feet_row = int((b + 2) // size)
            if not level.column_has_floor(int(((l + r) / 2) // size), feet_row):
                return False
        kinds = None if strict else ("lotus", "slider", "boss")
        return not enemy_bodies.hits(level, (l, t, r, b), skip=(owner,), kinds=kinds)

    @staticmethod
    def _note_air_bump(enemy, hits):
        """Im Sprung gegen einen anderen Gegner gestoßen? Dann zielt die KI neu (siehe Enemy)"""
        if not enemy.is_grounded and any(isinstance(hit[0], int) or hit[0][0] in ("fee", "lotus", "boss")
                                         for hit in hits):
            enemy.bumped_in_air = True

    def _enemy_support(self, enemy, others=None):
        """Worauf steht der Gegner (0-2 px Toleranz)? "block", ein anderer Schleim oder None.
        Ein Schleim zählt nur als Boden, wenn er selbst steht - wer auf einem fliegenden
        Schleim landet, fliegt weiter (und rutscht mit seinem Schwung von ihm herunter)"""
        if enemy.velocity.y < 0:
            return None
        pos = enemy.position
        feet = pos.y + enemy.height
        probe = pygame.Rect(int(pos.x), int(feet) - 1, int(enemy.width) + 1, 4)
        for block in self.level.get_blocks_in_range(probe):
            b = block.get_bounds()
            if pos.x < b.right and pos.x + enemy.width > b.left and -0.5 <= b.top - feet <= 2:
                return "block"
        # Auf einem Gleitstein, einer Fee, einem Lotus oder dem Boss steht man wie auf einem Block
        for owner, kind in (enemy_bodies.all_bodies(self.level) if others is None else others):
            if kind == "slime":
                continue
            left, top, right, _ = enemy_bodies.box(owner, kind)
            if pos.x < right and pos.x + enemy.width > left and -0.5 <= top - feet <= 2:
                return "block"
        for other in self.level.get_enemies():
            if other is enemy or other.is_dead or not other.is_grounded:
                continue
            if (pos.x < other.position.x + other.width and pos.x + enemy.width > other.position.x
                    and -0.5 <= other.position.y - feet <= 2):
                return other
        return None
