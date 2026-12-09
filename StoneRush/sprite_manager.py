"""
Sprite Manager for loading and managing game sprites
"""
import pygame
import os
import config


GREEN_BACKGROUND = (168, 230, 29)  # Hintergrundfarbe in Martins Boss-Bildern


def _without_green(image):
    """Hellgrünen Hintergrund durchsichtig machen"""
    image = image.copy()
    for x in range(image.get_width()):
        for y in range(image.get_height()):
            if image.get_at((x, y))[:3] == GREEN_BACKGROUND:
                image.set_at((x, y), (0, 0, 0, 0))
    return image


class SpriteManager:
    """Manages loading and caching of sprite images"""

    _instance = None
    _sprites = {}

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(SpriteManager, cls).__new__(cls)
        return cls._instance

    def __init__(self):
        if not self._sprites:
            self._load_sprites()

    def _load_sprites(self):
        """Load all sprite images"""
        assets_path = os.path.join(os.path.dirname(__file__), "assets")

        def load(name):
            return pygame.image.load(os.path.join(assets_path, name)).convert_alpha()

        # Die Pixel-Art liegt klein auf einer großen durchsichtigen Leinwand (100x100):
        # hier wird nur der gezeichnete Teil ausgeschnitten

        # Load player sprites (Stein) - alle mit demselben Ausschnitt, damit nichts verrutscht
        idle = load("idle.png")
        walk = load("walk.png")
        dash = load("dash.png")
        body = idle.get_bounding_rect().union(walk.get_bounding_rect())
        self._sprites["player_idle"] = idle.subsurface(body).copy()
        self._sprites["player_walk"] = walk.subsurface(body).copy()
        # Dash: derselbe Ausschnitt plus die Speed-Linien links vom Stein
        # (der Stein schaut im Bild nach rechts, die Linien sind hinter ihm)
        left = min(dash.get_bounding_rect().left, body.left)
        self._sprites["player_dash"] = dash.subsurface(
            (left, body.top, body.right - left, body.height)).copy()

        # Load block sprites
        print("[SPRITE MANAGER] Lade Block-Sprites...")
        for name, filename in (("block_ground", "rock.png"), ("block_cracked", "crackedrock.png"),
                               ("block_background", "bgrock.png")):  # Hintergrund-Stein (ohne Hitbox)
            image = load(filename)
            self._sprites[name] = image.subsurface(image.get_bounding_rect()).copy()
            print(f"[OK] {filename} geladen: {self._sprites[name].get_size()}")

        # Ziel: animiertes Portal - der Streifen wird in die einzelnen Bilder zerlegt
        portal_path = os.path.join(assets_path, "portal.png")
        if os.path.exists(portal_path):
            strip = load("portal.png")
            width, height = config.PORTAL_FRAME_WIDTH, strip.get_height()
            self._sprites["portal_frames"] = [strip.subsurface((x, 0, width, height)).copy()
                                              for x in range(0, strip.get_width() - width + 1, width)]

        # Load enemy sprite (Schleim) - optional: fehlt die Datei, zeichnet der Gegner ein Rechteck
        enemy_path = os.path.join(assets_path, "enemy.png")
        if os.path.exists(enemy_path):
            self._sprites["enemy"] = pygame.image.load(enemy_path).convert_alpha()

        # Verdächtiger Lotus (springt aus verdächtigem Wasser) - optional wie der Schleim
        lotus_path = os.path.join(assets_path, "suspicious_lotus.png")
        if os.path.exists(lotus_path):
            self._sprites["lotus"] = load("suspicious_lotus.png")

        # Boss (Schleim in fliegender Maschine): zwei Bilder, zwischen denen er ständig wechselt
        # (das Feuer flackert). Ein hellgrüner Hintergrund (wie in Martins Originalen) wird durchsichtig.
        frames = []
        for name in ("boss_fire1.png", "boss_fire2.png"):
            if os.path.exists(os.path.join(assets_path, name)):
                frames.append(_without_green(load(name)))
        if frames:
            self._sprites["boss_frames"] = frames

        # Load background
        self._sprites["background"] = pygame.image.load(
            os.path.join(assets_path, "background.png")
        ).convert()

    def get_sprite(self, name):
        """Get a sprite by name"""
        return self._sprites.get(name)

    def get_flipped_sprite(self, name, flip_x=False, flip_y=False):
        """Get a flipped version of a sprite"""
        sprite = self._sprites.get(name)
        if sprite:
            return pygame.transform.flip(sprite, flip_x, flip_y)
        return None
