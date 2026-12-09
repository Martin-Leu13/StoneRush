"""
Welten (Biome): Je 10 Level teilen sich Hintergrundbild und Blöcke.

Welt 1 (Level 1-10):  Steinberge - Musik W1.wav, am Ende der Boss
Welt 2 (Level 11-20): Wald      - background2.png, Gras-Blöcke, Erde als rissiger Block,
                                   dunkle Erde als Hintergrund-Block, Musik forest.wav
"""
import config

BIOMES = [
    {
        "name": "STONE HILLS",  # Name in der Levelauswahl
        "editor_name": "Steinberge",  # Name im Level-Editor
        "background": "background.png",  # Hintergrundbild (100x100 Pixel-Art)
        "ground": "rock.png",  # normaler Block
        "cracked": "crackedrock.png",  # rissiger Block (zerbricht beim Rammen)
        "back": "bgrock.png",  # Hintergrund-Block (ohne Hitbox)
        "music": "W1.wav",  # Musik im Level (im Level mit Boss: boss.wav)
        "dark": False,  # helles Bild: schwarze Schrift im Spiel
        "clouds": True,  # Wolken ziehen durch den blauen Himmel
        # Farben in der Minimap des Editors
        "map": {"ground": (150, 150, 150), "cracked": (153, 102, 51), "back": (65, 65, 70)},
    },
    {
        "name": "FOREST",
        "editor_name": "Wald",
        "background": "background2.png",
        "ground": "grass.png",
        "cracked": "dirt.png",
        "back": "dirtbg.png",
        "music": "forest.wav",
        "dark": True,  # dunkler Wald: weiße Schrift mit Umriss
        "clouds": False,  # kein Himmel - dafür fallen Blätter
        "map": {"ground": (40, 150, 60), "cracked": (160, 90, 50), "back": (70, 38, 24)},
    },
]


def biome_of(level_number):
    """Nummer des Bioms (0 = Welt 1) für ein Level"""
    index = (int(level_number) - 1) // config.LEVELS_PER_WORLD
    return max(0, min(len(BIOMES) - 1, index))


def biome(level_number):
    """Das Biom (Dictionary aus BIOMES) für ein Level"""
    return BIOMES[biome_of(level_number)]


def world_of(level_number):
    """Welt-Nummer zum Anzeigen (1, 2, ...)"""
    return (int(level_number) - 1) // config.LEVELS_PER_WORLD + 1


def first_level(world):
    """Erstes Level einer Welt (world = 1, 2, ...)"""
    return (world - 1) * config.LEVELS_PER_WORLD + 1
