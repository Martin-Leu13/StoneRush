"""
Welt 7: FINAL (Level 61) - das letzte Level. Es wird hier im Programm gebaut (es gibt keine Datei
dafür, und eine Datei levels/level_61.json würde nicht benutzt):

Ganz leer - nur die 5 untersten Schichten sind Boden. Es sieht aus wie Welt 1 (Steinberge) und hat
ihre normale Physik. Es ist still (keine Musik) ... bis der Stein THE CUBE zu nahe kommt, der weiter
vorne in der Luft schwebt und sich dreht: Dann kommt Lord Slimer, holt sich THE CUBE und wird zu
THE CORRUPTOR (entities/corruptor.py).
"""
import config
from world.level_file import LevelLayout, GROUND

GROUND_ROWS = 5  # so viele Schichten Boden (ganz unten)
PLAYER_COL = 4  # hier fängt der Stein an ...
CUBE_COL = 40  # ... und hier schwebt THE CUBE (ein ganzes Stück weiter: erst ist es still)
CUBE_ABOVE_GROUND = 4  # Felder über dem Boden


def is_final(level_number):
    return level_number is not None and int(level_number) == config.FINAL_LEVEL


def final_layout():
    """Das Level FINAL als Raster (100 Blöcke lang, wie die kürzesten Level)"""
    layout = LevelLayout(config.LEVEL_WIDTH_BLOCKS)
    top = layout.height - GROUND_ROWS
    for row in range(top, layout.height):
        for col in range(layout.width):
            layout.set(col, row, GROUND)
    layout.player = (PLAYER_COL, top - 1)
    layout.goal = (layout.width - 4, top - 1)  # (gibt es nicht: der Boss ersetzt das Ziel)
    layout.boss = (CUBE_COL, top - CUBE_ABOVE_GROUND)
    layout.boss_type = "corruptor"  # THE CUBE - und daraus THE CORRUPTOR (world/level.py)
    layout.biome = "stone"
    return layout
