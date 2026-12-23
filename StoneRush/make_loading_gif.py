"""
Macht das Lade-GIF von ROCK RUSH für die Website: der Stein rennt über Grasblöcke, ein Schleim hüpft
hinterher, im Hintergrund Berge und Himmel - darüber "LOADING..." in der Pixel-Schrift des Spiels.
Alles aus den echten Bildern des Spiels (assets/), als Pixel-Art (jeder Pixel SCALE x SCALE groß).

Machen:   .venv\\Scripts\\python make_loading_gif.py
Ergebnis: web_extras/rockrush_loading.gif (build_web.py legt es mit in build/web/)

Braucht nur pygame (kein Pillow): das GIF schreibt write_gif() unten selbst.
Nur am PC - kommt nicht mit ins Browser-Spiel (build_web.py, EXCLUDE_SCRIPTS).
"""
import os
import struct

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import pygame

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT_PATH = os.path.join(ROOT, "web_extras", "rockrush_loading.gif")
W, H = 112, 64  # Größe in Spiel-Pixeln ...
SCALE = 4  # ... jeder 4 x 4 groß: 448 x 256
FRAMES = 14  # (der Boden läuft 2 Pixel pro Bild: nach 14 Bildern genau zwei Blöcke - nahtlos)
DELAY = 7  # Hundertstelsekunden pro Bild (knapp 1 Sekunde für eine Runde)
TILE = 14  # ein Block ist 14 x 14 Pixel


# ---------------------------------------------------------------- GIF schreiben (ohne Pillow)

def _lzw(indices, min_bits):
    """GIF-LZW: die Farbnummern eines Bildes als Bytes"""
    clear, end = 1 << min_bits, (1 << min_bits) + 1
    out, bits, value = bytearray(), 0, 0
    size = min_bits + 1

    def emit(code):
        nonlocal bits, value
        value |= code << bits
        bits += size
        while bits >= 8:
            out.append(value & 0xFF)
            value >>= 8
            bits -= 8

    table = {(i,): i for i in range(clear)}
    nxt = end + 1
    emit(clear)
    word = ()
    for index in indices:
        grown = word + (index,)
        if grown in table:
            word = grown
            continue
        emit(table[word])
        if nxt < 4096:
            table[grown] = nxt
            nxt += 1
            if nxt > (1 << size) and size < 12:
                size += 1
        else:  # Tabelle voll: von vorne
            emit(clear)
            table = {(i,): i for i in range(clear)}
            nxt = end + 1
            size = min_bits + 1
        word = (index,)
    if word:
        emit(table[word])
    emit(end)
    if bits:
        out.append(value & 0xFF)
    return bytes(out)


def write_gif(path, frames, width, height, palette, delay):
    """frames: Listen von Farbnummern (width * height, Zeile für Zeile); palette: [(r, g, b)] (höchstens 256).
    Ein GIF, das endlos läuft"""
    bits = max(1, (len(palette) - 1).bit_length())
    table = list(palette) + [(0, 0, 0)] * ((1 << bits) - len(palette))
    data = bytearray(b"GIF89a")
    data += struct.pack("<HHBBB", width, height, 0x80 | (bits - 1), 0, 0)
    for r, g, b in table:
        data += bytes((r, g, b))
    data += b"\x21\xFF\x0BNETSCAPE2.0\x03\x01\x00\x00\x00"  # endlos wiederholen
    min_bits = max(2, bits)
    for frame in frames:
        data += struct.pack("<BBBBHBB", 0x21, 0xF9, 4, 0x04, delay, 0, 0)  # Pause, Bild bleibt stehen
        data += struct.pack("<BHHHHB", 0x2C, 0, 0, width, height, 0)
        data.append(min_bits)
        packed = _lzw(frame, min_bits)
        for i in range(0, len(packed), 255):
            chunk = packed[i:i + 255]
            data.append(len(chunk))
            data += chunk
        data.append(0)
    data.append(0x3B)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as file:
        file.write(data)


def to_gif_frames(surfaces, scale):
    """pygame-Bilder -> (Farbnummern je Bild, vergrößert, gemeinsame Palette)"""
    palette, lookup, frames = [], {}, []
    for surface in surfaces:
        w, h = surface.get_size()
        rows = []
        for y in range(h):
            row = []
            for x in range(w):
                color = tuple(surface.get_at((x, y)))[:3]
                if color not in lookup:
                    lookup[color] = len(palette)
                    palette.append(color)
                row.extend([lookup[color]] * scale)
            for _ in range(scale):
                rows.extend(row)
        frames.append(rows)
    if len(palette) > 256:
        raise ValueError(f"zu viele Farben für ein GIF: {len(palette)}")
    return frames, palette


# ---------------------------------------------------------------- das Bild

def load(name):
    image = pygame.image.load(os.path.join(ROOT, "assets", name)).convert_alpha()
    return image.subsurface(image.get_bounding_rect()).copy()


def draw_background(surface):
    """Himmel, Berge mit Schnee, grüne Hügel (wie die Landschaft im Lade-Bildschirm der Website)"""
    for y in range(H):  # Himmel: oben dunkler
        k = y / H
        surface.fill((int(40 + 50 * k), int(80 + 70 * k), int(200 + 30 * k)), (0, y, W, 1))
    for peak_x, peak_y, half in ((14, 22, 16), (40, 16, 18), (66, 24, 15), (92, 18, 17), (112, 23, 14)):
        for dx in range(-half, half + 1):
            top = peak_y + abs(dx) * 22 // half
            x = peak_x + dx
            if 0 <= x < W:
                surface.fill((120, 128, 140) if dx < 0 else (150, 156, 166), (x, top, 1, 46 - top))
                snow = top + max(1, 4 - abs(dx) // 3)
                if abs(dx) < half // 3:
                    surface.fill((236, 240, 248), (x, top, 1, snow - top))
    for base, color, wave in ((32, (36, 112, 74), 3), (36, (28, 96, 64), 2), (40, (22, 82, 56), 2)):
        for x in range(W):
            top = base + (wave if (x // 6) % 2 else 0)
            surface.fill(color, (x, top, 1, H - top))


def frame(i, art, text):
    surface = pygame.Surface((W, H))
    draw_background(surface)
    ground = H - TILE - 8  # oben Gras, darunter Erde
    shift = (2 * i) % TILE  # der Boden läuft nach links: der Stein rennt nach rechts
    for x in range(-TILE, W + TILE, TILE):
        surface.blit(art["grass"], (x - shift, ground))
        surface.blit(art["dirt"], (x - shift, ground + TILE))
    # der Stein: Schritt-Bild im Wechsel, hüpft bei jedem Schritt ein bisschen
    stone = art["walk"] if (i // 2) % 2 else art["idle"]
    bob = 1 if (i // 2) % 2 else 0
    sx = 62
    surface.blit(stone, (sx, ground - stone.get_height() - bob))
    # der Schleim hüpft hinterher (ein Sprung = 7 Bilder)
    t = (i % 7) / 7
    hop = int(9 * 4 * t * (1 - t))
    slime = art["slime"]
    if hop == 0:  # gelandet: etwas breit gedrückt
        slime = pygame.transform.scale(slime, (slime.get_width() + 2, slime.get_height() - 1))
    surface.blit(slime, (30 - slime.get_width() // 2 + art["slime"].get_width() // 2,
                         ground - slime.get_height() - hop))
    # LOADING mit Punkten, die nacheinander erscheinen
    dots = 1 + min(2, i // 5)
    label = text["LOADING" + "." * dots]
    surface.blit(label, ((W - text["LOADING..."].get_width()) // 2, 4))
    return surface


def main():
    pygame.init()
    pygame.display.set_mode((1, 1))
    from screens import pixel_font
    art = {"grass": load("grass.png"), "dirt": load("dirt.png"),
           "slime": pygame.transform.flip(load("enemy.png"), True, False)}  # (schaut dem Stein nach)
    from sprite_manager import SpriteManager
    stone = SpriteManager().get_player_sprites(None)
    art["idle"], art["walk"] = stone["idle"], stone["walk"]
    # (ohne Übersetzung: immer LOADING)
    text = {"LOADING" + "." * n: pixel_font._render_cached("LOADING" + "." * n, 1, (255, 255, 255), (0, 0, 0),
                                                           True, True) for n in range(1, 4)}
    surfaces = [frame(i, art, text) for i in range(FRAMES)]
    frames, palette = to_gif_frames(surfaces, SCALE)
    write_gif(OUT_PATH, frames, W * SCALE, H * SCALE, palette, DELAY)
    print(f"ok {os.path.relpath(OUT_PATH, ROOT)}: {W * SCALE} x {H * SCALE}, {FRAMES} Bilder, "
          f"{len(palette)} Farben, {os.path.getsize(OUT_PATH) // 1024} KB")


if __name__ == "__main__":
    main()
