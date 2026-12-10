"""
Welten (Biome): Je 10 Level teilen sich Hintergrundbild und Blöcke.

Welt 1 (Level 1-10):  Steinberge - Musik W1.wav, am Ende der Boss Lord Slimer
Welt 2 (Level 11-20): Wald      - background2.png, Gras-Blöcke, Erde als rissiger Block,
                                   dunkle Erde als Hintergrund-Block, Musik W2.wav,
                                   Boss: die Wild Empress
Welt 3 (Level 21-30): Ruinen    - pipes.png (Martins Kanalisation mit Rohren, aus denen Abwasser
                                   läuft), Ziegel mit Moos als Boden,
                                   Moos als zerbrechlicher Block, dunkle Ziegel als Hintergrund-Block,
                                   ohne Sonnenstrahlen, statt Blättern fallen Moos-Flocken, Musik W3.wav,
                                   Boss: der Wall Demon

Im Level-Editor kann jedes Level auch das Aussehen (Biom) einer anderen Welt bekommen und jeden
Boss haben ("biome" und "boss_type" in der Level-Datei, siehe world/level_file.py).
"""
import config

# Die Bosse (world/level.py: BOSS_TYPES) - Name in der Level-Datei -> Name im Editor
BOSS_IDS = {"slimer": "Lord Slimer", "empress": "Wild Empress", "demon": "Wall Demon"}

BIOMES = [
    {
        "id": "stone",  # so steht es in der Level-Datei ("biome")
        "name": "STONE HILLS",  # Name in der Levelauswahl
        "editor_name": "Steinberge",  # Name im Level-Editor
        "background": "background.png",  # Hintergrundbild (100x100 Pixel-Art)
        "ground": "rock.png",  # normaler Block
        "cracked": "crackedrock.png",  # rissiger Block (zerbricht beim Rammen)
        "back": "bgrock.png",  # Hintergrund-Block (ohne Hitbox)
        "music": "W1.wav",  # Musik im Level (im Level mit Boss: boss.wav)
        "boss": "slimer",  # Lord Slimer (entities/boss.py) - der Boss, wenn die Level-Datei keinen anderen sagt
        "dark": False,  # helles Bild: schwarze Schrift im Spiel
        "clouds": True,  # Wolken ziehen durch den blauen Himmel
        "light_rays": True,  # Sonnenstrahlen von oben
        # Farben in der Minimap des Editors
        "map": {"ground": (150, 150, 150), "cracked": (153, 102, 51), "back": (65, 65, 70)},
    },
    {
        "id": "forest",
        "name": "FOREST",
        "editor_name": "Wald",
        "background": "background2.png",
        "ground": "grass.png",
        "cracked": "dirt.png",
        "back": "dirtbg.png",
        "music": "W2.wav",
        "boss": "empress",  # die Wild Empress (entities/wild_empress.py)
        "dark": True,  # dunkler Wald: weiße Schrift mit Umriss
        "clouds": False,  # kein Himmel - dafür fallen Blätter
        "light_rays": True,
        "map": {"ground": (40, 150, 60), "cracked": (160, 90, 50), "back": (70, 38, 24)},
    },
    {
        "id": "ruins",
        "name": "MOSSY RUINS",
        "editor_name": "Ruinen",
        "background": "pipes.png",  # Martins Kanalisation
        "ground": "bricks.png",  # Ziegel mit Moos
        "cracked": "moss.png",  # Moos-Block (zerbricht beim Rammen)
        "back": "brickbg.png",  # dunkle Ziegel (ohne Hitbox)
        "music": "W3.wav",
        "boss": "demon",  # der Wall Demon (entities/wall_demon.py)
        "dark": True,
        "clouds": False,
        "light_rays": False,  # in den Ruinen keine Sonnenstrahlen
        # statt Blättern fallen Moos-Flocken (Gewicht, hell, dunkel) in den Farben von moss.png
        "leaves": [(3, (70, 94, 14), (47, 61, 12)), (2, (47, 61, 12), (36, 48, 7)),
                   (1, (115, 115, 115), (70, 70, 70))],
        "map": {"ground": (115, 115, 115), "cracked": (70, 94, 14), "back": (36, 36, 36)},
    },
]


def biome_of(level_number):
    """Nummer des Bioms (0 = Welt 1) für ein Level"""
    index = (int(level_number) - 1) // config.LEVELS_PER_WORLD
    return max(0, min(len(BIOMES) - 1, index))


def biome_index(biome_id, default=0):
    """Nummer des Bioms mit dieser id ("stone", "forest") - default, wenn es keins gibt"""
    for index, entry in enumerate(BIOMES):
        if entry["id"] == biome_id:
            return index
    return default


def biome(level_number):
    """Das Biom (Dictionary aus BIOMES) für ein Level"""
    return BIOMES[biome_of(level_number)]


def world_of(level_number):
    """Welt-Nummer zum Anzeigen (1, 2, ...)"""
    return (int(level_number) - 1) // config.LEVELS_PER_WORLD + 1


def first_level(world):
    """Erstes Level einer Welt (world = 1, 2, ...)"""
    return (world - 1) * config.LEVELS_PER_WORLD + 1
