"""
Particle system for visual effects
"""
import pygame
import random
import math


# Cache: one circle surface per (color, radius) instead of a new surface per particle per frame
_surface_cache = {}


def _get_particle_surface(color, radius):
    key = (color, radius)
    surface = _surface_cache.get(key)
    if surface is None:
        surface = pygame.Surface((radius * 2 + 1, radius * 2 + 1), pygame.SRCALPHA)
        pygame.draw.circle(surface, (*color, 255), (radius, radius), radius)
        _surface_cache[key] = surface
    return surface


class Particle:
    """Single particle with position, velocity, and lifetime"""

    def __init__(self, x, y, color, vx=None, vy=None, lifetime=0.5, size=None, gravity=400.0):
        self.x = x
        self.y = y
        self.vx = random.uniform(-150, 150) if vx is None else vx  # Random horizontal velocity
        self.vy = random.uniform(-200, -50) if vy is None else vy  # Random upward velocity
        self.color = color
        self.lifetime = lifetime
        self.max_lifetime = lifetime
        self.size = random.uniform(2, 4) if size is None else size  # Random size between 2-4 pixels
        self.gravity = gravity

    def update(self, delta):
        """Update particle position and lifetime"""
        # Apply velocity
        self.x += self.vx * delta
        self.y += self.vy * delta

        # Apply gravity
        self.vy += self.gravity * delta

        # Reduce lifetime
        self.lifetime -= delta

    def is_dead(self):
        """Check if particle should be removed"""
        return self.lifetime <= 0

    def render(self, surface, camera_offset):
        """Render the particle"""
        screen_x = self.x - camera_offset[0]
        screen_y = self.y - camera_offset[1]

        radius = int(self.size)
        if radius < 1:
            return
        if not (-radius - 2 < screen_x < surface.get_width() + radius + 2
                and -radius - 2 < screen_y < surface.get_height() + radius + 2):
            return  # außerhalb des Bildes: nicht zeichnen (spart Zeit, vor allem auf dem Handy)

        # Calculate alpha based on remaining lifetime (fade out)
        alpha_ratio = max(0.0, self.lifetime / self.max_lifetime)
        alpha = int(255 * alpha_ratio)

        particle_surface = _get_particle_surface(self.color, radius)
        particle_surface.set_alpha(alpha)
        surface.blit(particle_surface, (int(screen_x - self.size), int(screen_y - self.size)))


class ParticleSystem:
    """Manages all particles in the game"""

    MAX_PARTICLES = 400  # mehr gibt es nie gleichzeitig (sonst ruckelt es auf dem Handy) - die ältesten gehen zuerst

    def __init__(self):
        self.particles = []

    def spawn_ram_particles(self, x, y, direction):
        """Spawn particles when player rams

        Args:
            x: X position to spawn particles
            y: Y position to spawn particles
            direction: Direction player is facing (1 for right, -1 for left)
        """
        # Spawn 5-8 particles
        num_particles = random.randint(5, 8)

        # Colors: gray and brown particles
        colors = [
            (128, 128, 128),  # Gray
            (153, 102, 51),   # Brown
            (127, 76, 25),    # Dark brown
            (100, 100, 100),  # Dark gray
        ]

        for _ in range(num_particles):
            # Random offset around the spawn point
            offset_x = random.uniform(-10, 10)
            offset_y = random.uniform(-10, 10)

            particle = Particle(x + offset_x, y + offset_y, random.choice(colors))

            # Adjust velocity based on direction
            # Particles should fly in the direction of movement
            particle.vx = random.uniform(50, 200) * direction

            self.particles.append(particle)

    def spawn_particle(self, x, y, color, vx, vy, lifetime=0.5, size=None, gravity=400.0):
        """Spawn a single particle with explicit velocity"""
        self.particles.append(Particle(x, y, color, vx, vy, lifetime, size, gravity))

    def add(self, particle):
        """Eigenes Partikel hinzufügen (z.B. ein Blatt des Waldwächters) - es braucht nur
        update(delta), is_dead() und render(surface, camera_offset)"""
        self.particles.append(particle)

    def update(self, delta):
        """Update all particles"""
        # Update each particle
        for particle in self.particles:
            particle.update(delta)

        # Remove dead particles
        self.particles = [p for p in self.particles if not p.is_dead()]
        if len(self.particles) > self.MAX_PARTICLES:
            del self.particles[:len(self.particles) - self.MAX_PARTICLES]

    def render(self, surface, camera_offset):
        """Render all particles"""
        for particle in self.particles:
            particle.render(surface, camera_offset)

    def clear(self):
        """Remove all particles"""
        self.particles.clear()
