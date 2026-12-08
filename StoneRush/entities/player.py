"""
Player entity
Ported from Player.java
"""
import pygame
import math
import random
from entities.game_object import GameObject
from enums import PlayerState, Direction
from sprite_manager import SpriteManager
import config


class AnimationController:
    """Animation controller for sprite-based walk animation"""

    ANIMATION_SPEED = 6.0  # Animation speed (higher = faster)

    def __init__(self):
        self.walk_timer = 0.0
        self.current_frame = 0  # 0 = idle frame, 1 = walk frame

    def update(self, delta, state):
        """Update animation timer"""
        if state == PlayerState.WALKING:
            self.walk_timer += delta * self.ANIMATION_SPEED
            # Toggle between frame 0 and 1 every 1.0 units
            old_frame = self.current_frame
            self.current_frame = int(self.walk_timer) % 2
            # Print when frame changes
            if old_frame != self.current_frame:
                print(f"Animation Frame: {self.current_frame}")
        else:
            # Reset to idle frame when not walking
            self.walk_timer = 0.0
            if self.current_frame != 0:
                self.current_frame = 0
                print(f"Animation Frame: {self.current_frame} (stopped)")

    def get_current_frame(self):
        """Get current animation frame (0 or 1)"""
        return self.current_frame

    def is_walking_frame(self):
        """Returns True if currently showing walk frame"""
        return self.current_frame == 1


class Player(GameObject):
    """Player character with states, lives, and ramming ability"""

    INVULNERABILITY_DURATION = 1.5

    def __init__(self, x, y):
        super().__init__(x, y, config.PLAYER_SIZE, config.PLAYER_SIZE)
        self.state = PlayerState.IDLE
        self.facing_direction = Direction.RIGHT
        self.lives = config.PLAYER_MAX_LIVES
        self.is_grounded = False
        self.ram_timer = 0
        self.is_invulnerable = False
        self.invulnerability_timer = 0
        self.animation_controller = AnimationController()
        self.particle_system = None  # Will be set by game screen
        self.ram_particle_timer = 0  # Timer for spawning particles while ramming
        self.debug_frame_counter = 0  # Debug: Count frames for less verbose output
        self.last_sprite_shown = None  # Debug: Track last sprite shown
        self.ram_blocked = False  # Prevent dash from restarting immediately after collision

        # Wasser (vom GameScreen gesetzt): langsamer laufen/rammen, langsam sinken, schwimmen
        self.in_water = False
        self.swim_cooldown = 0.0

        # Dash energy system
        self.dash_energy = 100.0  # Max energy is 100
        self.max_dash_energy = 100.0
        self.dash_drain_rate = 50.0  # Drains 50 energy per second while dashing
        self.dash_regen_rate = 33.33  # Regenerates 100 energy in 3 seconds (100/3)

        # Impact freeze system (for dash impact feel)
        self.impact_freeze_timer = 0.0
        self.impact_freeze_duration = 0.15  # 0.15-0.2 seconds pause on impact
        self.is_impact_frozen = False
        self.was_ramming_before_freeze = False  # Track if we should continue dash

        # Dash direction lock - die Richtung wird beim Dash-Start gespeichert
        self.locked_dash_direction = None  # Direction beim Dash-Start

        # Grounded stabilization system (verhindert Flackern)
        self.coyote_time = 0.0  # Zeit seit letztem Bodenkontakt
        self.coyote_time_max = 0.08  # 80ms Coyote Time (ca. 5 Frames bei 60 FPS)
        self.last_grounded_state = False  # Letzter stabiler Grounded-Status
        self.state_change_timer = 0.0  # Timer für State-Wechsel-Verzögerung
        self.state_change_delay = 0.03  # 30ms Verzögerung (ca. 2 Frames)
        self.pending_state = None  # Anstehender State-Wechsel

        # Load sprites
        self.sprite_manager = SpriteManager()
        self.sprite_idle = self.sprite_manager.get_sprite("player_idle")
        self.sprite_walk = self.sprite_manager.get_sprite("player_walk")

        # Target size for both sprites (must be exactly the same)
        target_size = (int(config.PLAYER_SIZE), int(config.PLAYER_SIZE))

        # Scale sprites to match player size
        if self.sprite_idle:
            original_size = self.sprite_idle.get_size()
            print(f"idle.png original size: {original_size}")
            self.sprite_idle = pygame.transform.scale(self.sprite_idle, target_size)
            final_size = self.sprite_idle.get_size()
            print(f"[OK] idle.png scaled to: {final_size}")
        else:
            print("[ERROR] idle.png NOT loaded!")

        if self.sprite_walk:
            original_size = self.sprite_walk.get_size()
            print(f"walk.png original size: {original_size}")
            self.sprite_walk = pygame.transform.scale(self.sprite_walk, target_size)
            final_size = self.sprite_walk.get_size()
            print(f"[OK] walk.png scaled to: {final_size}")
        else:
            print("[ERROR] walk.png NOT loaded!")

        self.sprite_dash, self.dash_trail_width = self._make_dash_sprite(target_size)

        # Verify both sprites are exactly the same size
        if self.sprite_idle and self.sprite_walk:
            if self.sprite_idle.get_size() == self.sprite_walk.get_size():
                print(f"[OK] Both sprites are the same size: {target_size}")
            else:
                print(f"[WARNING] Sprite sizes don't match!")
                print(f"  idle: {self.sprite_idle.get_size()}")
                print(f"  walk: {self.sprite_walk.get_size()}")

    def _make_dash_sprite(self, target_size):
        """Dash-Bild: der Stein wird genau wie beim Stehen skaliert (damit nichts springt),
        die Speed-Linien hängen links daneben. Gibt (Bild, Breite der Linien) zurück."""
        dash = self.sprite_manager.get_sprite("player_dash")
        idle = self.sprite_manager.get_sprite("player_idle")  # unskaliert
        if dash is None or idle is None:
            return None, 0
        body_w, height = idle.get_width(), dash.get_height()
        trail_w = dash.get_width() - body_w  # Pixel links vom Stein (Speed-Linien)
        trail_px = round(trail_w * target_size[0] / body_w)

        image = pygame.Surface((trail_px + target_size[0], target_size[1]), pygame.SRCALPHA)
        body = dash.subsurface((trail_w, 0, body_w, height))
        image.blit(pygame.transform.scale(body, target_size), (trail_px, 0))
        if trail_w > 0:
            trail = dash.subsurface((0, 0, trail_w, height))
            image.blit(pygame.transform.scale(trail, (trail_px, target_size[1])), (0, 0))
        return image, trail_px

    def update(self, delta):
        """Update player state and timers"""
        # Update impact freeze timer
        if self.is_impact_frozen:
            self.impact_freeze_timer -= delta
            if self.impact_freeze_timer <= 0:
                self.is_impact_frozen = False
                self.impact_freeze_timer = 0
                # Note: Dash continuation is handled by InputSystem checking shift key
            # During freeze, skip most updates
            self.animation_controller.update(delta, self.state)
            return

        # Update ram timer
        if self.ram_timer > 0:
            self.ram_timer -= delta
            if self.ram_timer <= 0:
                self._stop_ramming()

        if self.swim_cooldown > 0:
            self.swim_cooldown -= delta

        # Update invulnerability
        if self.is_invulnerable:
            self.invulnerability_timer -= delta
            if self.invulnerability_timer <= 0:
                self.is_invulnerable = False

        # Drain dash energy while ramming
        if self.state == PlayerState.RAMMING:
            self.dash_energy -= self.dash_drain_rate * delta
            if self.dash_energy <= 0:
                self.dash_energy = 0
                self._stop_ramming()  # Stop ramming when energy runs out

        # Regenerate dash energy (only when not ramming)
        elif self.dash_energy < self.max_dash_energy:
            self.dash_energy += self.dash_regen_rate * delta
            if self.dash_energy > self.max_dash_energy:
                self.dash_energy = self.max_dash_energy

        # Spawn particles while ramming
        if self.state == PlayerState.RAMMING and self.particle_system:
            self.ram_particle_timer += delta
            # Spawn particles every 0.05 seconds (20 times per second)
            if self.ram_particle_timer >= 0.05:
                self.ram_particle_timer = 0
                # Spawn particles at player's center
                spawn_x = self.position.x + self.width / 2
                spawn_y = self.position.y + self.height / 2
                self.particle_system.spawn_ram_particles(spawn_x, spawn_y, self.facing_direction.get_value())

        # Update grounded stabilization timers
        if self.is_grounded:
            self.coyote_time = self.coyote_time_max  # Reset Coyote Time
        else:
            # Countdown Coyote Time wenn nicht am Boden
            if self.coyote_time > 0:
                self.coyote_time -= delta

        # Update state change delay timer
        if self.state_change_timer > 0:
            self.state_change_timer -= delta

        # Update state based on velocity and grounded status FIRST
        self._update_state()

        # THEN update animation with the new state
        self.animation_controller.update(delta, self.state)

        super().update(delta)

    def _update_state(self):
        """Update player state based on current conditions with stabilization"""
        if self.state == PlayerState.RAMMING:
            self.pending_state = None
            self.state_change_timer = 0
            return  # Ramming overrides other states

        # Bestimme den gewünschten neuen State
        # Verwende stabilisierten Grounded-Status (mit Coyote Time)
        effective_grounded = self._is_effectively_grounded()

        if not effective_grounded:
            # In Pygame: negative y velocity = going up (jumping), positive = going down (falling)
            desired_state = PlayerState.JUMPING if self.velocity.y < 0 else PlayerState.FALLING
        elif abs(self.velocity.x) > 10:
            desired_state = PlayerState.WALKING
        else:
            desired_state = PlayerState.IDLE

        # State Change Delay: Nur wechseln wenn Bedingung stabil ist
        if desired_state != self.state:
            if self.pending_state == desired_state:
                # Gleicher pending state - Timer weiterlaufen lassen
                # Timer wird in update() aktualisiert
                if self.state_change_timer <= 0:
                    # Verzögerung abgelaufen - State wechseln
                    old_state = self.state
                    self.state = desired_state
                    self.pending_state = None
                    print(f"State changed: {old_state.name} -> {self.state.name}")
            else:
                # Neuer pending state - Timer starten
                self.pending_state = desired_state
                self.state_change_timer = self.state_change_delay
        else:
            # State ist stabil - pending zurücksetzen
            self.pending_state = None
            self.state_change_timer = 0

    def _is_effectively_grounded(self):
        """Prüft ob Spieler effektiv am Boden ist (mit Coyote Time)"""
        # Direkt am Boden
        if self.is_grounded:
            return True
        # Coyote Time: Kurz nach Verlassen des Bodens noch als grounded behandeln
        if self.coyote_time > 0:
            return True
        return False

    def set_in_water(self, in_water):
        """Vom GameScreen jedes Bild gesetzt: steckt der Stein (mit seiner Mitte) im Wasser?"""
        if in_water and not self.in_water and self.velocity.y > 150 and self.particle_system:
            # Platsch! (beim Hineinfallen)
            x, y = self.position.x + self.width / 2, self.position.y + self.height / 2
            for _ in range(10):
                self.particle_system.spawn_particle(
                    x + random.uniform(-14, 14), y + random.uniform(-4, 2),
                    random.choice(((184, 226, 255), (84, 158, 244), (230, 245, 255))),
                    vx=random.uniform(-90, 90), vy=random.uniform(-230, -90),
                    lifetime=random.uniform(0.3, 0.5), size=random.uniform(2, 3.5), gravity=700.0)
        self.in_water = in_water

    def _speed_factor(self):
        """Im Wasser ist man langsamer"""
        return config.WATER_SPEED_FACTOR if self.in_water else 1.0

    def move_left(self):
        """Move player left"""
        if self.state != PlayerState.RAMMING:
            self.velocity.x = -config.PLAYER_SPEED * self._speed_factor()
            self.facing_direction = Direction.LEFT

    def move_right(self):
        """Move player right"""
        if self.state != PlayerState.RAMMING:
            self.velocity.x = config.PLAYER_SPEED * self._speed_factor()
            self.facing_direction = Direction.RIGHT

    def stop_horizontal_movement(self):
        """Stop horizontal movement"""
        if self.state != PlayerState.RAMMING:
            self.velocity.x = 0

    def jump(self):
        """Make player jump (mit Coyote Time Support)"""
        if self.in_water:
            # Im Wasser: Schwimmzug nach oben - geht auch ohne Boden (Taste halten = hochschwimmen)
            if self.swim_cooldown <= 0 and self.state != PlayerState.RAMMING:
                self.velocity.y = config.WATER_SWIM_VELOCITY
                self.swim_cooldown = config.WATER_SWIM_COOLDOWN
                self.is_grounded = False
                self.coyote_time = 0
            return
        # Sprung erlaubt wenn am Boden ODER innerhalb Coyote Time
        can_jump = self._is_effectively_grounded() and self.state != PlayerState.RAMMING
        if can_jump:
            self.velocity.y = config.PLAYER_JUMP_VELOCITY
            self.is_grounded = False
            self.coyote_time = 0  # Coyote Time sofort verbrauchen nach Sprung

    def start_ram(self):
        """Start ramming attack"""
        # Debug: Zeige warum Dash nicht startet
        if self.state == PlayerState.RAMMING:
            pass  # Bereits am Dashen - normal
        elif self.dash_energy <= 0:
            print(f"[DASH BLOCKED] Keine Energie: {self.dash_energy:.1f}")
        elif self.ram_blocked:
            print(f"[DASH BLOCKED] ram_blocked=True (Shift loslassen zum Reset)")

        if self.state != PlayerState.RAMMING and self.dash_energy > 0 and not self.ram_blocked:
            self.state = PlayerState.RAMMING
            self.ram_timer = config.PLAYER_RAM_DURATION
            # Dash-Richtung beim Start einmalig speichern
            self.locked_dash_direction = self.facing_direction
            self.velocity.x = self.locked_dash_direction.get_value() * config.PLAYER_RAM_SPEED * self._speed_factor()
            print(f"[DASH START] Energy: {self.dash_energy:.1f}, Direction: {self.locked_dash_direction.name}")

    def keep_ramming(self):
        """Keep ramming while shift is held - reset timer to keep going"""
        if self.state == PlayerState.RAMMING and self.locked_dash_direction is not None:
            # Reset timer to keep ramming
            self.ram_timer = config.PLAYER_RAM_DURATION
            # Gesperrte Dash-Richtung beibehalten (ignoriert alle Pfeiltasten)
            self.velocity.x = self.locked_dash_direction.get_value() * config.PLAYER_RAM_SPEED * self._speed_factor()

    def stop_ram_if_active(self):
        """Stop ramming if currently ramming (called when shift is released)"""
        if self.state == PlayerState.RAMMING:
            self._stop_ramming()
        # Clear the ram block when shift is released
        self.ram_blocked = False

    def clear_ram_block(self):
        """Clear the ram block flag (called when shift is released, even after collision)"""
        self.ram_blocked = False

    def _stop_ramming(self):
        """Stop ramming"""
        self.state = PlayerState.IDLE
        self.velocity.x = 0
        self.locked_dash_direction = None  # Dash-Richtung freigeben

    def stop_ram(self):
        """Public method to stop ramming (called from collision system)"""
        self._stop_ramming()
        # Block ram from restarting until shift is released
        self.ram_blocked = True

    def trigger_impact_freeze(self):
        """Trigger impact freeze when hitting something while dashing"""
        if self.state == PlayerState.RAMMING or self.was_ramming_before_freeze:
            # Dash-Richtung vor dem Freeze speichern (falls noch nicht gesetzt)
            saved_direction = self.locked_dash_direction
            self.was_ramming_before_freeze = True
            self.is_impact_frozen = True
            self.impact_freeze_timer = self.impact_freeze_duration
            self.velocity.x = 0  # Stop movement during freeze
            self._stop_ramming()  # Stop ramming state
            # Dash-Richtung wiederherstellen für continue_dash
            self.locked_dash_direction = saved_direction
            self.ram_blocked = False  # Allow dash to continue after freeze

    def can_continue_dash_after_freeze(self):
        """Check if dash can continue after impact freeze ends"""
        return (not self.is_impact_frozen and
                self.was_ramming_before_freeze and
                self.dash_energy > 0)

    def continue_dash(self):
        """Continue dash after impact freeze (called when shift is still held)"""
        if self.can_continue_dash_after_freeze():
            self.was_ramming_before_freeze = False
            self.state = PlayerState.RAMMING
            self.ram_timer = config.PLAYER_RAM_DURATION
            # Gesperrte Richtung beibehalten, falls vorhanden (sonst facing_direction)
            if self.locked_dash_direction is None:
                self.locked_dash_direction = self.facing_direction
            self.velocity.x = self.locked_dash_direction.get_value() * config.PLAYER_RAM_SPEED * self._speed_factor()

    def cancel_dash_continuation(self):
        """Cancel dash continuation (called when shift is released during freeze)"""
        self.was_ramming_before_freeze = False
        self.locked_dash_direction = None  # Dash-Richtung freigeben

    def is_frozen(self):
        """Check if player is in impact freeze state"""
        return self.is_impact_frozen

    def take_damage(self):
        """Take damage (lose a life)"""
        if not self.is_invulnerable:
            self.lives -= 1
            self.is_invulnerable = True
            self.invulnerability_timer = self.INVULNERABILITY_DURATION

    def set_grounded(self, grounded):
        """Set grounded status"""
        self.is_grounded = grounded

    def is_ramming(self):
        """Returns True if player is ramming"""
        return self.state == PlayerState.RAMMING

    def get_state(self):
        return self.state

    def get_lives(self):
        return self.lives

    def get_facing_direction(self):
        return self.facing_direction

    def get_dash_energy(self):
        """Get current dash energy"""
        return self.dash_energy

    def get_max_dash_energy(self):
        """Get maximum dash energy"""
        return self.max_dash_energy

    def set_particle_system(self, particle_system):
        """Set the particle system for spawning particles"""
        self.particle_system = particle_system

    def render(self, surface, camera_offset):
        """Render the player with sprites"""
        # Calculate screen position with camera offset
        screen_x = self.position.x - camera_offset[0]
        screen_y = self.position.y - camera_offset[1]

        # Choose sprite based on state and animation frame
        sprite_name = ""
        direction = self.facing_direction
        # auch beim kurzen Einfrieren nach einem Treffer im Dash bleibt das Dash-Bild
        dashing = self.state == PlayerState.RAMMING or (self.is_impact_frozen and self.was_ramming_before_freeze)
        if dashing and self.sprite_dash:
            current_sprite = self.sprite_dash.copy()
            sprite_name = "dash"
            direction = self.locked_dash_direction or self.facing_direction
            if direction == Direction.RIGHT:
                screen_x -= self.dash_trail_width  # Speed-Linien hinter dem Stein
        elif self.state == PlayerState.WALKING:
            # Alternate between idle and walk sprite when walking
            if self.animation_controller.is_walking_frame():
                current_sprite = self.sprite_walk.copy()
                sprite_name = "walk"
            else:
                current_sprite = self.sprite_idle.copy()
                sprite_name = "idle"
        else:
            # Use idle sprite for all other states (idle, jumping, falling)
            current_sprite = self.sprite_idle.copy()
            sprite_name = "idle"

        # Debug: Print when sprite changes
        if sprite_name != self.last_sprite_shown:
            print(f"Showing: {sprite_name} sprite (state: {self.state.name})")
            self.last_sprite_shown = sprite_name

        if current_sprite:
            # Flip sprite if facing left
            if direction == Direction.LEFT:
                current_sprite = pygame.transform.flip(current_sprite, True, False)

            # Apply flashing effect if invulnerable
            if self.is_invulnerable and int(self.invulnerability_timer * 10) % 2 == 0:
                # Create white tinted version for flash effect
                # (nur die Farbe aufhellen - durchsichtige Pixel bleiben durchsichtig, sonst blinkt ein Kasten)
                current_sprite.fill((255, 255, 255), special_flags=pygame.BLEND_RGB_ADD)

            # Draw the sprite (die Speed-Linien beim Dash sind im Bild dash.png)
            surface.blit(current_sprite, (int(screen_x), int(screen_y)))
