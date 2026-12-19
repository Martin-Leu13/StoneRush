"""
Erzeugt screens/pixel_font_ja.py: die japanischen Zeichen für die Pixel-Schrift (screens/pixel_font.py).

Nur am PC (braucht die Schrift-Datei): die freie 8x8-Pixel-Schrift "Misaki" (美咲フォント) von
Num Kadoma - https://littlelimit.net/misaki.htm - Datei misaki_gothic_2nd.ttf aus
https://littlelimit.net/arc/misaki/misaki_ttf_2021-05-05.zip in den Ordner fonts/ legen.
Jedes Zeichen ist dort 7 x 7 Pixel groß - genau so hoch wie unsere Großbuchstaben.

Hinein kommen alle Hiragana und Katakana, ein paar Satzzeichen und jedes andere japanische Zeichen
(Kanji), das in texts.py vorkommt. Nach neuen japanischen Texten in texts.py: nochmal laufen lassen.

    python make_font_ja.py
"""
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(ROOT, "fonts", "misaki_gothic_2nd.ttf")
OUT = os.path.join(ROOT, "screens", "pixel_font_ja.py")
SIZE = 7  # Pixel (Breite und Höhe)

KANA = ([chr(c) for c in range(0x3041, 0x3097)]  # Hiragana
        + [chr(c) for c in range(0x30A1, 0x30FB)]  # Katakana
        + list("ー、。・「」〜"))


def wanted_chars():
    """Alle Kana und jedes japanische Zeichen aus texts.py und settings.py (Namen der Sprachen)"""
    chars = set(KANA)
    for name in ("texts.py", "settings.py"):
        path = os.path.join(ROOT, name)
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                chars.update(c for c in f.read() if ord(c) >= 0x3000 and not 0xFF00 <= ord(c) <= 0xFFEF)
    return sorted(chars)


def glyph_rows(font, char):
    """Das Zeichen als 7 Zeilen aus "." und "#" (None: die Schrift hat es nicht)"""
    import pygame
    if not font.metrics(char) or font.metrics(char)[0] is None:
        return None
    image = font.render(char, False, (255, 255, 255), (0, 0, 0))
    rows = []
    for y in range(8):
        rows.append("".join("#" if x < image.get_width() and y < image.get_height()
                            and image.get_at((x, y))[0] > 127 else "." for x in range(8)))
    lost = sum(row[7] == "#" for row in rows) + rows[7].count("#")
    if lost:
        print(f"  [WARNUNG] {char} ragt über 7 x 7 hinaus ({lost} Pixel fallen weg)")
    rows = [row[:SIZE] for row in rows[:SIZE]]
    if all(set(row) == {"."} for row in rows) and char not in " \u3000":
        return None
    return rows


def main():
    if not os.path.exists(FONT):
        print(f"Schrift fehlt: {FONT}\n(siehe oben im Kommentar von make_font_ja.py, woher sie kommt)")
        sys.exit(1)
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    import pygame
    pygame.font.init()
    font = pygame.font.Font(FONT, 8)
    glyphs, missing = {}, []
    for char in wanted_chars():
        rows = glyph_rows(font, char)
        if rows is None:
            missing.append(char)
        else:
            glyphs[char] = rows
    lines = ['"""',
             "Japanische Zeichen für die Pixel-Schrift (screens/pixel_font.py) - ERZEUGT von make_font_ja.py,",
             "nicht von Hand ändern.",
             "",
             'Aus der freien Pixel-Schrift "Misaki" (美咲フォント, misaki_gothic_2nd) - Copyright (C) 2002-2021',
             "Num Kadoma, https://littlelimit.net/misaki.htm - Lizenz: \"These fonts are free softwares.",
             "Unlimited permission is granted to use, copy, and distribute it, with or without modification,",
             "either commercially and noncommercially. THESE FONTS ARE PROVIDED \"AS IS\" WITHOUT WARRANTY.\"",
             '"""',
             "",
             "JA_GLYPHS = {"]
    for char, rows in glyphs.items():
        lines.append(f'    "{char}": [{", ".join(repr(r) for r in rows)}],')
    lines.append("}")
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    print(f"{len(glyphs)} Zeichen -> {OUT}")
    if missing:
        print("  nicht in der Schrift:", "".join(missing))


if __name__ == "__main__":
    main()
