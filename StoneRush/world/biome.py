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
Welt 4 (Level 31-40): Wüste     - desert.png (Martins Dünen mit Sonne): der gepunktete Himmel wird ein
                                   weicher Farbverlauf, Wolken, Strahlen aus der Sonne, Hitzeflimmern,
                                   Sandstein als Boden, Sand als zerbrechlicher Block, dunkler
                                   Sandstein als Hintergrund-Block, Musik W4.wav,
                                   Boss: die Mumien-Sphere
Welt 5 (Level 41-50): Zauberberge - magic.png (Martins rosa Berge und grüne Hügel): der hellblaue
                                   Himmel wird ein Farbverlauf, Wolken, klassische Sonnenstrahlen
                                   von oben, Zaubergras als Boden, rosa Fels als zerbrechlicher
                                   Block, lila Fels als Hintergrund-Block, Musik W5.wav.
                                   Die Wächter haben hier babyblaue Schmetterlingsflügel und
                                   verlieren babyblauen Staub statt Blättern (entities/forest_guard.py).
                                   Boss: der Super Crystal
Welt 6 (Level 51-60): Raumstation - space.png (Martins Weltraum mit der Erde) wird viel schöner
                                   (world/sky.py, assets/space_sky.png aus make_space.py): weicher
                                   Farbverlauf mit Nebel, funkelnde weiße Sterne, Sternschnuppen,
                                   die Erde mit Meeren, Land und Wolken und leuchtender Atmosphäre.
                                   Eisenplatten als Boden, Wandplatten als zerbrechlicher Block,
                                   dunkle Wandplatten als Hintergrund-Block, Musik W6.wav.
                                   Wie im Wasser: Der Stein und alle Gegner bewegen sich überall
                                   wie im Wasser, echtes Wasser bremst dort noch mehr
                                   ("space", config.SPACE_WATER_FACTOR).
                                   Noch kein eigener Boss: der Super Crystal
Welt 7 (nur Level 61): FINAL    - ein einziges großes Level (world/final_level.py): ganz leer, unten
                                   5 Schichten Boden, aussehen und Physik wie Welt 1. Es ist still -
                                   bis man THE CUBE zu nahe kommt: Dann holt ihn sich Lord Slimer und
                                   wird zu THE CORRUPTOR (entities/corruptor.py), der alles schwarz-lila
                                   färbt (world/corruption.py), und final.wav läuft.

Im Level-Editor kann jedes Level auch das Aussehen (Biom) einer anderen Welt bekommen und jeden
Boss haben ("biome" und "boss_type" in der Level-Datei, siehe world/level_file.py).
"""
import config

# Die Bosse (world/level.py: BOSS_TYPES) - Name in der Level-Datei -> Name im Editor
BOSS_IDS = {"slimer": "Lord Slimer", "empress": "Wild Empress", "demon": "Wall Demon",
            "sphere": "Mumien-Sphere", "crystal": "Super Crystal"}

BIOMES = [
    {
        "id": "stone",  # so steht es in der Level-Datei ("biome")
        "name": "ROCK HILLS",  # Name in der Levelauswahl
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
    {
        "id": "desert",
        "name": "HOT DESERT",
        "editor_name": "Wüste",
        "background": "desert.png",  # Martins Wüste: Dünen und Sonne
        "ground": "sandstone.png",  # Sandstein
        "cracked": "sand.png",  # Sand (zerbricht beim Rammen)
        "back": "sandbg.png",  # dunkler Sandstein (ohne Hitbox)
        "music": "W4.wav",
        "boss": "sphere",  # die Mumien-Sphere (entities/mummified_sphere.py)
        "dark": False,  # helles Bild: schwarze Schrift
        "clouds": True,
        "light_rays": True,  # die Strahlen kommen hier aus der Sonne (world/sky.py)
        "heat": True,  # Hitzeflimmern: die Luft über dem heißen Sand flimmert (systems/effects.py)
        # Himmel (world/sky.py): Martins gepunkteter Himmel (die zwei Blautöne) wird ein weicher
        # Farbverlauf - oben tiefblau, am Horizont hell und dunstig vor Hitze. Die Sonne (gelb,
        # hellgelb, weiß) bleibt, wie sie ist; die Wolken ziehen vor ihr vorbei.
        "sky": {"colors": [(0, 183, 239), (153, 217, 234)],
                "sun": [(255, 242, 61), (245, 228, 156), (255, 255, 255)],
                # Farbverlauf: (Höhe: 0 = ganz oben, 1 = Horizont, Farbe)
                "gradient": [(0.0, (0, 104, 210)), (0.38, (0, 170, 236)), (0.78, (128, 210, 238)),
                             (1.0, (240, 234, 196))],
                # Wolken: hinten blass (fast weiß statt lila), vorne weiß
                "cloud_colors": [{"L": (236, 250, 255), "B": (208, 238, 252), "S": (172, 216, 238)},
                                 {"L": (255, 255, 255), "B": (244, 250, 255), "S": (200, 226, 242)}],
                "vignette": (64, 28, 0)},  # Ecken warm statt dunkelblau
        "map": {"ground": (249, 210, 29), "cracked": (238, 224, 29), "back": (124, 105, 14)},
    },
    {
        "id": "magic",
        "name": "MAGIC MOUNTAINS",
        "editor_name": "Zauberberge",
        "background": "magic.png",  # Martins rosa Berge und grüne Hügel
        "ground": "magicgrass.png",  # Zaubergras
        "cracked": "magicrock.png",  # rosa Fels (zerbricht beim Rammen)
        "back": "magicbg.png",  # lila Fels (ohne Hitbox)
        "music": "W5.wav",
        "boss": "crystal",  # Super Crystal (entities/super_crystal.py)
        "dark": False,  # helles Bild: schwarze Schrift
        "clouds": True,
        "light_rays": True,  # die klassischen Sonnenstrahlen von oben
        # Himmel (world/sky.py): Martins hellblauer Himmel wird ein Farbverlauf wie in Welt 1
        "sky_color": (24, 209, 255),
        "sky_gradient": ((0, 150, 236), (150, 232, 255)),  # oben, Horizont
        "guard": "butterfly",  # Wächter mit babyblauen Schmetterlingsflügeln und Staub
        "map": {"ground": (122, 255, 122), "cracked": (255, 170, 255), "back": (164, 109, 164)},
    },
    {
        "id": "space",
        "name": "SPACE STATION",
        "editor_name": "Raumstation",
        "background": "space.png",  # Martins Weltraum mit der Erde (world/sky.py macht ihn schöner)
        "ground": "iron.png",  # Eisenplatte
        "cracked": "wall.png",  # Wandplatte (zerbricht beim Rammen)
        "back": "wallbg.png",  # dunkle Wandplatte (ohne Hitbox)
        "music": "W6.wav",
        "boss": "crystal",  # noch kein eigener Boss: der Super Crystal (entities/super_crystal.py)
        "dark": True,  # dunkler Weltraum: weiße Schrift mit Umriss
        "clouds": False,  # keine Wolken am Himmel (die Wolken sind auf der Erde)
        "light_rays": False,
        # Der Stein und alle Gegner bewegen sich überall wie im Wasser - echtes Wasser bremst noch
        # mehr (world/level.py: Level.space, systems/physics_system.py, config.SPACE_WATER_FACTOR)
        "space": True,
        # Weltraum (world/sky.py): das schöne Bild, das make_space.py aus space.png rechnet
        "space_sky": "space_sky.png",
        "map": {"ground": (180, 180, 180), "cracked": (120, 124, 138), "back": (50, 50, 50)},
    },
]


FINAL_NAME = "FINAL"  # Welt 7 und ihr einziges Level (Levelauswahl)


def biome_of(level_number):
    """Nummer des Bioms (0 = Welt 1) für ein Level - das Level FINAL (Welt 7) sieht aus wie Welt 1"""
    if int(level_number) >= config.FINAL_LEVEL:
        return 0
    index = (int(level_number) - 1) // config.LEVELS_PER_WORLD
    return max(0, min(len(BIOMES) - 1, index))


def world_biome(world):
    """Biom, dessen Landschaft man in der Levelauswahl hinter einer Welt sieht (Welt 7: Welt 1)"""
    return biome_of(first_level(world))


def world_name(world):
    """Name einer Welt in der Levelauswahl ("ROCK HILLS", ... "FINAL")"""
    if world >= config.WORLD_COUNT and first_level(world) >= config.FINAL_LEVEL:
        return FINAL_NAME
    return BIOMES[max(0, min(len(BIOMES) - 1, world - 1))]["name"]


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
