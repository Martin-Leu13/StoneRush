"""
Block entity
Ported from Block.java
"""
import pygame
from entities.game_object import GameObject
from enums import BlockType
from sprite_manager import SpriteManager
import config


class Block(GameObject):
    """Represents a platform block in the level"""

    # Bilder pro Welt (Biom), einmal geladen und auf Blockgröße gebracht: {Biom: {BlockType: Bild}}
    _sprites = {}

    @classmethod
    def _sprites_for(cls, biome):
        sprites = cls._sprites.get(biome)
        if sprites is None:
            manager = SpriteManager()
            size = (int(config.BLOCK_SIZE), int(config.BLOCK_SIZE))
            sprites = {}
            for block_type, name in ((BlockType.GROUND, "block_ground"), (BlockType.CRACKED, "block_cracked")):
                image = manager.get_biome_sprite(biome, name)
                if image is not None:
                    sprites[block_type] = pygame.transform.scale(image, size)
                else:
                    print(f"[WARNUNG] {name} (Welt {biome + 1}) NICHT gefunden!")
            cls._sprites[biome] = sprites
        return sprites

    def __init__(self, x, y, block_type, biome=0):
        """biome: Welt, deren Bilder der Block benutzt (0 = Welt 1, siehe world/biome.py)"""
        super().__init__(x, y, config.BLOCK_SIZE, config.BLOCK_SIZE)
        self.block_type = block_type
        self.is_destroyed = False
        self.sprite = Block._sprites_for(biome).get(block_type)

    def is_solid(self):
        """Returns True if the block is solid (not destroyed)"""
        return not self.is_destroyed

    def destroy(self):
        """Mark block as destroyed"""
        self.is_destroyed = True

    def get_type(self):
        return self.block_type

    def render(self, surface, camera_offset):
        """Render the block"""
        if self.is_destroyed:
            return

        # Calculate screen position with camera offset
        screen_x = self.position.x - camera_offset[0]
        screen_y = self.position.y - camera_offset[1]

        # Draw sprite if available
        if self.sprite:
            surface.blit(self.sprite, (int(screen_x), int(screen_y)))
        else:
            # Fallback to colored rectangles if sprites not loaded
            if self.block_type == BlockType.GROUND:
                color = config.COLOR_GROUND
            elif self.block_type == BlockType.CRACKED:
                color = config.COLOR_CRACKED_BLOCK
            else:
                return

            pygame.draw.rect(surface, color, (screen_x, screen_y, self.width, self.height))

            # Draw border for cracked blocks
            if self.block_type == BlockType.CRACKED:
                pygame.draw.rect(surface, config.COLOR_BLACK,
                               (screen_x, screen_y, self.width, self.height), 2)
