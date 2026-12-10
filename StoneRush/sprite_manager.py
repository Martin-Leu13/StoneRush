"""
Sprite Manager for loading and managing game sprites
"""
import pygame
import os
import config
from world.biome import BIOMES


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

        # Blöcke und Hintergrundbild jeder Welt (world/biome.py). Fehlt ein Bild, nimmt die Welt
        # das Bild von Welt 1. Die alten Namen ("block_ground", "background", ...) sind Welt 1.
        print("[SPRITE MANAGER] Lade Block-Sprites...")
        self._sprites["biomes"] = []
        for biome in BIOMES:
            sprites = {}
            for name, key in (("block_ground", "ground"), ("block_cracked", "cracked"),
                              ("block_background", "back")):  # Hintergrund-Block (ohne Hitbox)
                filename = biome[key]
                if not os.path.exists(os.path.join(assets_path, filename)):
                    print(f"[WARNUNG] {filename} fehlt - nehme das Bild von Welt 1")
                    sprites[name] = self._sprites["biomes"][0][name]
                    continue
                image = load(filename)
                sprites[name] = image.subsurface(image.get_bounding_rect()).copy()
                print(f"[OK] {filename} geladen: {sprites[name].get_size()}")
            path = os.path.join(assets_path, biome["background"])
            if os.path.exists(path):
                sprites["background"] = pygame.image.load(path).convert()
            else:
                sprites["background"] = self._sprites["biomes"][0]["background"]
            self._sprites["biomes"].append(sprites)
        self._sprites.update(self._sprites["biomes"][0])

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

        # Gleitstein (gleitet hin und her, zerbricht rissige Blöcke) - optional wie der Schleim
        if os.path.exists(os.path.join(assets_path, "slidingblock.png")):
            self._sprites["sliding_block"] = load("slidingblock.png")

        # Wall Demon (Boss von Welt 3: eine Wand aus Gleitsteinen mit einem großen Auge)
        if os.path.exists(os.path.join(assets_path, "wall_demon.png")):
            self._sprites["wall_demon"] = load("wall_demon.png")

        # Boss (Schleim in fliegender Maschine): zwei Bilder, zwischen denen er ständig wechselt
        # (das Feuer flackert). Ein hellgrüner Hintergrund (wie in Martins Originalen) wird durchsichtig.
        frames = []
        for name in ("boss_fire1.png", "boss_fire2.png"):
            if os.path.exists(os.path.join(assets_path, name)):
                frames.append(_without_green(load(name)))
        if frames:
            self._sprites["boss_frames"] = frames

        # Waldwächter: zwei Bilder (Flügel offen / angelegt), zwischen denen er beim Fliegen wechselt
        frames = [load(name) for name in ("forest_guard1.png", "forest_guard2.png")
                  if os.path.exists(os.path.join(assets_path, name))]
        if frames:
            self._sprites["guard_frames"] = frames

        # Wild Empress (Boss von Welt 2, erzeugt mit make_empress.py): Flügel ausgebreitet / unten
        frames = [load(name) for name in ("wild_empress1.png", "wild_empress2.png")
                  if os.path.exists(os.path.join(assets_path, name))]
        if frames:
            self._sprites["empress_frames"] = frames

    def get_sprite(self, name):
        """Get a sprite by name"""
        return self._sprites.get(name)

    def get_biome_sprite(self, biome_index, name):
        """Bild einer Welt: "background", "block_ground", "block_cracked" oder "block_background"
        (biome_index 0 = Welt 1, siehe world/biome.py)"""
        biomes = self._sprites["biomes"]
        return biomes[max(0, min(len(biomes) - 1, biome_index))].get(name)

    def get_flipped_sprite(self, name, flip_x=False, flip_y=False):
        """Get a flipped version of a sprite"""
        sprite = self._sprites.get(name)
        if sprite:
            return pygame.transform.flip(sprite, flip_x, flip_y)
        return None
