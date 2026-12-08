"""
Physics system for gravity and velocity
Ported from PhysicsSystem.java
"""
import config


class PhysicsSystem:
    """Applies physics (gravity) to game objects"""

    MAX_FALL_SPEED = 1000.0
    WATER_BRAKE = 1800.0  # px/s²: so stark bremst Wasser, wer schnell hineinfällt

    def update(self, delta, game_object):
        """Apply physics to a game object

        Args:
            delta: Time delta in seconds
            game_object: GameObject to apply physics to
        """
        # Im Wasser (siehe Player.in_water) wirkt die Schwerkraft schwächer, und man sinkt
        # höchstens langsam - wer schnell hineinfällt, wird sanft abgebremst
        water = getattr(game_object, "in_water", False)
        gravity = config.GRAVITY * (config.WATER_GRAVITY_FACTOR if water else 1.0)

        # Apply gravity
        game_object.velocity.y += gravity * delta

        if water and game_object.velocity.y > config.WATER_MAX_SINK_SPEED:
            game_object.velocity.y = max(config.WATER_MAX_SINK_SPEED,
                                         game_object.velocity.y - self.WATER_BRAKE * delta)

        # Terminal velocity (in Pygame, positive y = falling down)
        if game_object.velocity.y > self.MAX_FALL_SPEED:
            game_object.velocity.y = self.MAX_FALL_SPEED
