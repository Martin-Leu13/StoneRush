"""
Collision system for AABB collision detection
Ported from CollisionSystem.java
"""
import pygame
from enums import BlockType
import config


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

        # Player vs Enemies
        self._handle_player_enemy_collisions(player)

        # Enemies vs Enemies (nicht alle zu einem Klumpen verschmelzen)
        self._separate_enemies()

        # Enemies vs Blocks
        for enemy in self.level.get_enemies():
            self._handle_enemy_block_collisions(enemy)

    def _handle_player_boundary_collisions(self, player):
        """Handle collisions between player and level boundaries (invisible walls)"""
        import config

        pos = player.get_position()
        vel = player.get_velocity()
        bounds = player.get_bounds()

        # Calculate level boundaries
        level_width = config.LEVEL_WIDTH_BLOCKS * config.BLOCK_SIZE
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

        # Resolve based on minimum overlap
        if min_overlap == overlap_top:
            # Push player UP (landing on block)
            pos.y = b_bounds.top - p_bounds.height
            vel.y = 0
            player.set_grounded(True)
            player.update_bounds()

            if player.is_ramming() and block.get_type() == BlockType.CRACKED:
                block.destroy()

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
                    block.destroy()
                else:
                    player.stop_ram()

        elif min_overlap == overlap_right:
            # Push player RIGHT (hitting wall from right side)
            pos.x = b_bounds.right
            vel.x = 0
            player.update_bounds()

            if player.is_ramming():
                if block.get_type() == BlockType.CRACKED:
                    block.destroy()
                else:
                    player.stop_ram()

    def _handle_player_enemy_collisions(self, player):
        """Handle collisions between player and enemies"""
        player_bounds = player.get_bounds()

        for enemy in self.level.get_enemies():
            if enemy.is_dead:
                continue

            if player_bounds.colliderect(enemy.get_bounds()):
                if player.is_ramming():
                    # Destroy enemy and trigger impact freeze
                    enemy.die()
                    player.trigger_impact_freeze()
                else:
                    # Player takes damage
                    player.take_damage()

        # Clean up dead enemies
        self.level.remove_dead_enemies()

    ENEMY_SEPARATION_STEP = 1.5  # px pro Frame, mit denen sich überlappende Gegner wegschieben
    EPSILON = 0.01

    def _separate_enemies(self):
        """Überlappende Gegner sanft auseinanderschieben"""
        enemies = [e for e in self.level.get_enemies() if not e.is_dead]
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

    def _handle_enemy_block_collisions(self, enemy):
        """Gegner aus Blöcken herausschieben - erst waagrecht, dann senkrecht.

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

        # Blöcke, in denen er schon vor diesem Frame steckte, löst Schritt 3 auf
        stuck_before = self._enemy_block_hits(prev.x, prev.y, width, height)

        # 1) Waagrecht (auf der alten Höhe): Wände
        if pos.x != prev.x:
            hits = [b for b in self._enemy_block_hits(pos.x, prev.y, width, height)
                    if b not in stuck_before]
            if hits:
                if pos.x > prev.x:
                    pos.x = min(b.left for b in hits) - width
                    if vel.x > 0:
                        vel.x = 0
                else:
                    pos.x = max(b.right for b in hits)
                    if vel.x < 0:
                        vel.x = 0

        # 2) Senkrecht (an der neuen x-Position): landen / Kopf stoßen
        if pos.y != prev.y:
            hits = [b for b in self._enemy_block_hits(pos.x, pos.y, width, height)
                    if b not in stuck_before]
            if hits:
                if pos.y > prev.y:
                    pos.y = min(b.top for b in hits) - height
                    if vel.y > 0:
                        vel.y = 0
                else:
                    pos.y = max(b.bottom for b in hits)
                    if vel.y < 0:
                        vel.y = 0

        # 3) Steckte schon vorher drin -> kürzester Weg raus (links, rechts oder nach oben)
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
        enemy.set_grounded(self._is_enemy_on_ground(enemy))

    def _is_enemy_on_ground(self, enemy):
        """Steht der Gegner auf einem Block (0-2 px Toleranz)?"""
        if enemy.velocity.y < 0:
            return False
        pos = enemy.position
        feet = pos.y + enemy.height
        probe = pygame.Rect(int(pos.x), int(feet) - 1, int(enemy.width) + 1, 4)
        for block in self.level.get_blocks_in_range(probe):
            b = block.get_bounds()
            if pos.x < b.right and pos.x + enemy.width > b.left and -0.5 <= b.top - feet <= 2:
                return True
        return False
