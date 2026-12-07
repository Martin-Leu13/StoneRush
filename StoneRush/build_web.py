"""
Baut die Browser-Version von StoneRush (Python läuft als WebAssembly, mit pygbag).

Einmalig installieren:   .venv\\Scripts\\python -m pip install pygbag soundfile
Bauen:                   .venv\\Scripts\\python build_web.py
Bauen + am PC testen:    .venv\\Scripts\\python build_web.py --test   (dann http://localhost:8000 öffnen)

Ergebnis:
  build/web/              -> diesen ganzen Ordner auf den Webspace hochladen
  build/stonerush_web.zip -> dasselbe als ZIP, z.B. zum Hochladen auf itch.io

Der Level-Editor und die Hilfsskripte kommen nicht mit in die Browser-Version.
"""
import argparse
import functools
import http.server
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
BUILD_DIR = os.path.join(ROOT, "build")
STAGE_DIR = os.path.join(BUILD_DIR, "stonerush")  # Ordnername = Name der App im Browser
OUT_DIR = os.path.join(BUILD_DIR, "web")
ZIP_PATH = os.path.join(BUILD_DIR, "stonerush_web.zip")

# Python-Dateien im Hauptordner, die NICHT ins Browser-Spiel gehören
EXCLUDE_SCRIPTS = {"level_editor.py", "build_web.py", "extract_blocks.py", "process_sprites.py"}
# Ordner mit Spiel-Code
CODE_PACKAGES = ["entities", "screens", "systems", "world"]
# Musik: wird für den Browser in das viel kleinere OGG-Format umgewandelt
MUSIC_FILES = ["title.wav", os.path.join("import", "ovrworld.wav")]


def copy_game_files():
    shutil.rmtree(STAGE_DIR, ignore_errors=True)
    os.makedirs(STAGE_DIR)

    for name in sorted(os.listdir(ROOT)):
        if name.endswith(".py") and name not in EXCLUDE_SCRIPTS:
            shutil.copy2(os.path.join(ROOT, name), STAGE_DIR)

    for package in CODE_PACKAGES:
        for folder, _, files in os.walk(os.path.join(ROOT, package)):
            if "__pycache__" in folder:
                continue
            target = os.path.join(STAGE_DIR, os.path.relpath(folder, ROOT))
            os.makedirs(target, exist_ok=True)
            for f in files:
                if f.endswith(".py"):
                    shutil.copy2(os.path.join(folder, f), target)

    for folder, ext in (("assets", ".png"), ("levels", ".json")):
        source = os.path.join(ROOT, folder)
        if not os.path.isdir(source):
            continue
        os.makedirs(os.path.join(STAGE_DIR, folder), exist_ok=True)
        for f in os.listdir(source):
            if f.endswith(ext):
                shutil.copy2(os.path.join(source, f), os.path.join(STAGE_DIR, folder))


def convert_music():
    import soundfile

    for wav in MUSIC_FILES:
        source = os.path.join(ROOT, wav)
        if not os.path.exists(source):
            print(f"  [WARNUNG] Musik fehlt: {wav}")
            continue
        target = os.path.join(STAGE_DIR, os.path.splitext(wav)[0] + ".ogg")
        os.makedirs(os.path.dirname(target), exist_ok=True)
        # blockweise schreiben: der OGG-Encoder stürzt bei langen Stücken in einem Rutsch ab
        with soundfile.SoundFile(source) as wav_file, \
                soundfile.SoundFile(target, "w", samplerate=wav_file.samplerate, channels=wav_file.channels,
                                    format="OGG", subtype="VORBIS",
                                    compression_level=0.3) as ogg_file:  # 0 = beste Qualität, 1 = kleinste Datei
            for block in wav_file.blocks(blocksize=wav_file.samplerate):
                ogg_file.write(block)
        print(f"  {wav}: {os.path.getsize(source) / 1e6:.1f} MB -> "
              f"{os.path.relpath(target, STAGE_DIR)}: {os.path.getsize(target) / 1e6:.1f} MB")


def make_icon():
    """Browser-Tab-Symbol: der Schleim, mit scharfen Pixeln vergrößert"""
    os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
    import pygame

    icon_path = os.path.join(BUILD_DIR, "favicon.png")
    image = pygame.image.load(os.path.join(ROOT, "assets", "enemy.png"))
    image = image.subsurface(image.get_bounding_rect())
    side = max(image.get_size())
    square = pygame.Surface((side, side), pygame.SRCALPHA)
    square.blit(image, ((side - image.get_width()) // 2, (side - image.get_height()) // 2))
    pygame.image.save(pygame.transform.scale(square, (64, 64)), icon_path)
    return icon_path


def run_pygbag(icon_path):
    command = [sys.executable, "-m", "pygbag", "--build",
               "--title", "StoneRush", "--icon", icon_path, STAGE_DIR]
    subprocess.run(command, check=True)
    shutil.rmtree(OUT_DIR, ignore_errors=True)
    shutil.copytree(os.path.join(STAGE_DIR, "build", "web"), OUT_DIR)


# Ergänzungen für die Webseite, vor allem fürs Smartphone
MOBILE_CSS = """
<style id="stonerush-mobile">
    /* Spielen mit dem Finger: kein Scrollen, Zoomen, Markieren oder Kontextmenü */
    html, body {{
        overscroll-behavior: none; touch-action: none;
        -webkit-user-select: none; user-select: none;
        -webkit-touch-callout: none; -webkit-tap-highlight-color: transparent;
    }}
    /* Spielfläche immer im richtigen Seitenverhältnis einpassen
       (pygbag rechnet es auf manchen Handys falsch und quetscht das Bild) */
    canvas.emscripten#canvas {{
        touch-action: none;
        width: min(100vw, calc(100vh * {w} / {h})) !important;
        height: min(100vh, calc(100vw * {h} / {w})) !important;
    }}
    @supports (height: 100dvh) {{
        canvas.emscripten#canvas {{
            width: min(100vw, calc(100dvh * {w} / {h})) !important;
            height: min(100dvh, calc(100vw * {h} / {w})) !important;
        }}
    }}
    /* Handy im Hochformat: Hinweis zum Drehen (das Spiel ist im Querformat viel größer) */
    #rotate-hint {{ display: none; }}
    @media (orientation: portrait) and (pointer: coarse) {{
        #rotate-hint {{
            display: block; position: fixed; left: 0; right: 0; bottom: 6vh;
            text-align: center; z-index: 10; pointer-events: none;
        }}
        #rotate-hint span {{
            display: inline-block; padding: 10px 18px; border-radius: 20px;
            background: rgba(0, 0, 0, 0.6); color: #fff; font: bold 17px arial, sans-serif;
        }}
    }}
</style>
"""
ROTATE_HINT = '<div id="rotate-hint"><span>&#x21bb; Turn your phone sideways for a bigger view</span></div>'


def patch_page():
    """index.html von pygbag fürs Smartphone ergänzen"""
    import config

    path = os.path.join(OUT_DIR, "index.html")
    with open(path, encoding="utf-8") as f:
        html = f.read()
    if "</head>" not in html or "<body>" not in html:
        print("  [WARNUNG] index.html hat ein unerwartetes Format - Handy-Anpassungen fehlen")
        return
    css = MOBILE_CSS.format(w=config.WINDOW_WIDTH, h=config.WINDOW_HEIGHT)
    html = html.replace("</head>", css + "</head>", 1)
    html = html.replace("<body>", "<body>\n" + ROTATE_HINT, 1)
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)


def make_zip():
    """build/web als ZIP (z.B. für itch.io)"""
    if os.path.exists(ZIP_PATH):
        os.remove(ZIP_PATH)
    shutil.make_archive(os.path.splitext(ZIP_PATH)[0], "zip", OUT_DIR)


def serve(port):
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=OUT_DIR)
    with http.server.ThreadingHTTPServer(("localhost", port), handler) as server:
        print(f"\nTest-Server läuft: http://localhost:{port}  (beenden mit Strg+C)")
        server.serve_forever()


def main():
    parser = argparse.ArgumentParser(description="Browser-Version von StoneRush bauen")
    parser.add_argument("--test", action="store_true", help="danach einen Test-Server starten")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()

    os.makedirs(BUILD_DIR, exist_ok=True)
    print("1/4 Spieldateien zusammenstellen ...")
    copy_game_files()
    print("2/4 Musik umwandeln (WAV -> OGG) ...")
    convert_music()
    print("3/4 Symbol für den Browser-Tab ...")
    icon_path = make_icon()
    print("4/4 Browser-Version bauen (pygbag) ...")
    run_pygbag(icon_path)
    patch_page()
    make_zip()

    size = sum(os.path.getsize(os.path.join(d, f)) for d, _, files in os.walk(OUT_DIR) for f in files)
    print(f"\nFertig: {OUT_DIR} ({size / 1e6:.1f} MB) und {ZIP_PATH}")
    print("Zum Veröffentlichen den kompletten Ordner build/web hochladen (oder die ZIP bei itch.io).")
    if args.test:
        serve(args.port)


if __name__ == "__main__":
    main()
