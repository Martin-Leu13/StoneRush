"""
Physics system for gravity and velocity
Ported from PhysicsSystem.java
"""
import config


def speed_factor(level, in_water):
    """So schnell bewegt man sich hier (1.0 = normal): im Wasser config.WATER_SPEED_FACTOR.
    In der Raumstation (Welt 6, level.space) ist man überall wie im Wasser - und im echten Wasser
    dort noch langsamer (config.SPACE_WATER_FACTOR)."""
    if getattr(level, "space", False):
        return config.WATER_SPEED_FACTOR * (config.SPACE_WATER_FACTOR if in_water else 1.0)
    return config.WATER_SPEED_FACTOR if in_water else 1.0


def thick_factor(game_object):
    """Raumstation: Im echten Wasser (game_object.in_water und in_space) ist Schwimmen und Sinken
    noch langsamer - sonst 1.0"""
    if getattr(game_object, "in_water", False) and getattr(game_object, "in_space", False):
        return config.SPACE_WATER_FACTOR
    return 1.0


def hop(game_object, velocity):
    """Hüpfer nach oben (velocity < 0) - in der Raumstation (schwache Schwerkraft wie im Wasser)
    schwächer, damit er genauso hoch geht wie sonst, nur langsamer"""
    if getattr(game_object, "in_space", False) and not getattr(game_object, "in_water", False):
        return velocity * config.WATER_GRAVITY_FACTOR ** 0.5
    return velocity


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
        # höchstens langsam - wer schnell hineinfällt, wird sanft abgebremst.
        # (Raumstation, in_space: dieselbe Physik überall - im echten Wasser noch langsamer)
        water = getattr(game_object, "in_water", False) or getattr(game_object, "in_space", False)
        thick = thick_factor(game_object)
        gravity = config.GRAVITY * (config.WATER_GRAVITY_FACTOR * thick if water else 1.0)
        # THE CORRUPTOR (entities/corruptor.py) kann die Schwerkraft verändern: gravity_scale
        # (1 = normal, größer = schwerer, kleiner als 0 = der Stein fällt nach oben)
        gravity *= getattr(game_object, "gravity_scale", 1.0)
        sink = config.WATER_MAX_SINK_SPEED * thick

        # Apply gravity
        game_object.velocity.y += gravity * delta

        if water and game_object.velocity.y > sink:
            game_object.velocity.y = max(sink,
                                         game_object.velocity.y - self.WATER_BRAKE * delta)

        # Terminal velocity (in Pygame, positive y = falling down)
        if game_object.velocity.y > self.MAX_FALL_SPEED:
            game_object.velocity.y = self.MAX_FALL_SPEED
        elif game_object.velocity.y < -self.MAX_FALL_SPEED:  # (nach oben fallen: genauso)
            game_object.velocity.y = -self.MAX_FALL_SPEED
