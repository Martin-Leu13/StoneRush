"""
Sprite Manager for loading and managing game sprites
"""
import pygame
import os
import math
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


def art_pixels(image):
    """Martins Pixel-Art in ihrer echten Auflösung: ein Kästchen ist im Bild mehrere Pixel groß
    (THE CUBE: 112 x 112 Pixel, Kästchen 4 x 4 - also 28 x 28 Kästchen). Wie groß, wird nachgemessen:
    da, wo die Farbe wechselt. Von jedem Kästchen ein Pixel aus der Mitte - so bleibt alles genau wie
    im Original (auch symmetrisch)"""
    w, h = image.get_size()
    step = math.gcd(w, h)
    for y in range(h):
        for x in range(1, w):
            if image.get_at((x, y)) != image.get_at((x - 1, y)):
                step = math.gcd(step, x)
    for x in range(w):
        for y in range(1, h):
            if image.get_at((x, y)) != image.get_at((x, y - 1)):
                step = math.gcd(step, y)
    tiny = pygame.Surface((w // step, h // step), pygame.SRCALPHA)
    for x in range(w // step):
        for y in range(h // step):
            tiny.set_at((x, y), image.get_at((x * step + step // 2, y * step + step // 2)))
    return tiny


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
        # (für die Skins, siehe get_player_sprites)
        self._player_canvases = (idle, walk, dash, body, (left, body.top, body.right - left, body.height))
        self._skin_sprites = {}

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
            elif self._sprites["biomes"]:
                print(f"[WARNUNG] {biome['background']} fehlt - nehme den Hintergrund von Welt 1")
                sprites["background"] = self._sprites["biomes"][0]["background"]
            else:
                # Fehlt sogar das Bild von Welt 1: blauer Himmel statt Absturz
                print(f"[WARNUNG] {biome['background']} fehlt - nehme einen blauen Himmel")
                sprites["background"] = pygame.Surface((100, 100)).convert()
                sprites["background"].fill((0, 51, 255))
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
        # Wüstenschleim (blau-gelb) - fehlt die Datei, sieht er aus wie der Schleim
        desert_slime_path = os.path.join(assets_path, "desert_slime.png")
        if os.path.exists(desert_slime_path):
            self._sprites["desert_slime"] = pygame.image.load(desert_slime_path).convert_alpha()

        # Verdächtiger Lotus (springt aus verdächtigem Wasser) - optional wie der Schleim
        lotus_path = os.path.join(assets_path, "suspicious_lotus.png")
        if os.path.exists(lotus_path):
            self._sprites["lotus"] = load("suspicious_lotus.png")

        # Power-up INVINCIBLE (rosa Smiley, entities/power_up.py) - optional wie der Schleim
        if os.path.exists(os.path.join(assets_path, "invincible_smiley.png")):
            self._sprites["invincible_smiley"] = load("invincible_smiley.png")

        # Gleitstein (gleitet hin und her, zerbricht rissige Blöcke) - optional wie der Schleim
        if os.path.exists(os.path.join(assets_path, "slidingblock.png")):
            self._sprites["sliding_block"] = load("slidingblock.png")
        # Alpha-Gleitstein (schneller, gleitet erst los, wenn er den Stein sieht)
        if os.path.exists(os.path.join(assets_path, "alpha_sliding_block.png")):
            self._sprites["alpha_sliding_block"] = load("alpha_sliding_block.png")

        # Wall Demon (Boss von Welt 3: eine Wand aus Gleitsteinen mit einem großen Auge)
        if os.path.exists(os.path.join(assets_path, "wall_demon.png")):
            self._sprites["wall_demon"] = load("wall_demon.png")
        # Mumien-Sphere (Boss von Welt 4: bandagierte Kugel mit drei Augenlöchern). Martins Bild
        # heißt mumified_sphere.png; der rote Rand wird erst in entities/mummified_sphere.py durchsichtig.
        if os.path.exists(os.path.join(assets_path, "mumified_sphere.png")):
            self._sprites["mummified_sphere"] = load("mumified_sphere.png")
        # Killer Crystal (fliegt dem Stein hinterher) und Super Crystal (Boss von Welt 5): Pastell-Kristalle
        for name in ("crystal", "super_crystal"):
            if os.path.exists(os.path.join(assets_path, name + ".png")):
                self._sprites[name] = load(name + ".png")
        # Shooter: unzerstörbares Geschütz, so groß wie ein Block (14x14 wie die Blöcke)
        if os.path.exists(os.path.join(assets_path, "shooter.png")):
            self._sprites["shooter"] = load("shooter.png")
        # Level FINAL (Welt 7): THE CUBE (14x14-Pixel-Art, achtmal so groß gemalt) und THE CORRUPTOR
        # (Lord Slimer in seiner neuen Maschine - der hellgrüne Hintergrund wird durchsichtig)
        if os.path.exists(os.path.join(assets_path, "cube.png")):
            self._sprites["cube"] = load("cube.png")
        if os.path.exists(os.path.join(assets_path, "corruptor.png")):
            self._sprites["corruptor"] = _without_green(load("corruptor.png"))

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

        # SLIMERS MINION (Welt 6): Lord Slimers kleiner Helfer - zwei Bilder, das Feuer flackert
        frames = [load(name) for name in ("minion1.png", "minion2.png")
                  if os.path.exists(os.path.join(assets_path, name))]
        if frames:
            self._sprites["minion_frames"] = frames

        # Wild Empress (Boss von Welt 2, erzeugt mit make_empress.py): Flügel ausgebreitet / unten
        frames = [load(name) for name in ("wild_empress1.png", "wild_empress2.png")
                  if os.path.exists(os.path.join(assets_path, name))]
        if frames:
            self._sprites["empress_frames"] = frames

    def get_sprite(self, name):
        """Get a sprite by name"""
        return self._sprites.get(name)

    def get_player_sprites(self, skin_image=None):
        """Bilder des Steins mit einem Skin (skins.py): {"idle", "walk", "dash"} - ausgeschnitten wie
        "player_idle", "player_walk" und "player_dash". skin_image: Martins Bild des stehenden Steins
        mit Skin (z.B. "mossy.png", gleich große Leinwand wie idle.png) - None = normaler Stein.
        Laufen und Dash bekommen den Skin automatisch: Überall, wo walk.png / dash.png genauso
        aussehen wie idle.png (der Körper), kommt das Pixel aus dem Skin-Bild - die Beine beim
        Laufen und die Speed-Linien beim Dash bleiben."""
        cached = self._skin_sprites.get(skin_image)
        if cached is not None:
            return cached
        idle, walk, dash, body, dash_rect = self._player_canvases
        path = os.path.join(os.path.dirname(__file__), "assets", skin_image) if skin_image else None
        if path is None or not os.path.exists(path):
            sprites = {"idle": self._sprites["player_idle"], "walk": self._sprites["player_walk"],
                       "dash": self._sprites["player_dash"]}
        else:
            skin = pygame.image.load(path).convert_alpha()
            dressed = []
            for pose in (idle, walk, dash):
                image = pose.copy()
                for x in range(min(pose.get_width(), skin.get_width())):
                    for y in range(min(pose.get_height(), skin.get_height())):
                        if pose.get_at((x, y)) == idle.get_at((x, y)):
                            image.set_at((x, y), skin.get_at((x, y)))
                dressed.append(image)
            sprites = {"idle": dressed[0].subsurface(body).copy(), "walk": dressed[1].subsurface(body).copy(),
                       "dash": dressed[2].subsurface(dash_rect).copy()}
        self._skin_sprites[skin_image] = sprites
        return sprites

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
