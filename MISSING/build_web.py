"""
Baut die fertige Website-Version von MISSING.

Bauen:                 python build_web.py
Bauen + am PC testen:  python build_web.py --test   (öffnet den Browser)

Ergebnis:
  build/web/              -> das fertige Spiel (index.html, missing-....js, cover.png,
                             missing_loading.gif = Lade-GIF, macht tools/make_loading_gif.py)
  build/missing_web.zip   -> dasselbe als ZIP, z.B. für itch.io
  ../StoneRush/build/website/missing/
                          -> wird automatisch mit build/web aktualisiert. Auf der Startseite
                             (website/index.html) verlinkt die MISSING-Karte dorthin.
                             Einfach den ganzen website-Ordner hochladen.

Was passiert:
  Der ganze Code (Spiel + Three.js) wird mit esbuild zu EINER kleinen Datei zusammengepackt
  und verkleinert. Ihr Name enthält einen Fingerabdruck (missing-1a2b3c4d5e6f.js): nach jeder
  Änderung ändert sich der Name, so laden Besucher nie eine alte Version aus dem Cache.

esbuild wird beim ersten Mal automatisch von npm geladen (nach tools/esbuild/, ca. 10 MB)
und vorher mit der offiziellen Prüfsumme kontrolliert.
"""
import argparse
import base64
import functools
import hashlib
import http.server
import io
import os
import re
import shutil
import socketserver
import subprocess
import sys
import tarfile
import urllib.request
import webbrowser
import zipfile

ROOT = os.path.dirname(os.path.abspath(__file__))
BUILD_DIR = os.path.join(ROOT, "build")
STAGE_DIR = os.path.join(BUILD_DIR, "stage")
OUT_DIR = os.path.join(BUILD_DIR, "web")
ZIP_PATH = os.path.join(BUILD_DIR, "missing_web.zip")
COVER = os.path.join(ROOT, "cover.png")   # Bild für die Karte auf der Startseite
WEBSITE_DIR = os.path.join(ROOT, "..", "StoneRush", "build", "website")

ESBUILD_VERSION = "0.28.2"
ESBUILD_URL = f"https://registry.npmjs.org/@esbuild/win32-x64/-/win32-x64-{ESBUILD_VERSION}.tgz"
ESBUILD_SHA512 = "5ebpxr3nWMzrL/rnUI755Jkuee0bHL/Gq0WTF9lvcpv73wAp5eu8MfBUgWK9bhWvZjj7yX8etf/8tI8Ney695g=="
ESBUILD_EXE = os.path.join(ROOT, "tools", "esbuild", ESBUILD_VERSION, "esbuild.exe")

DESCRIPTION = "MISSING - a low quality horror game by Martin Leu."


def ensure_esbuild():
    if os.path.exists(ESBUILD_EXE):
        return ESBUILD_EXE
    print(f"Lade esbuild {ESBUILD_VERSION} ...")
    with urllib.request.urlopen(ESBUILD_URL, timeout=60) as r:
        data = r.read()
    digest = base64.b64encode(hashlib.sha512(data).digest()).decode()
    if digest != ESBUILD_SHA512:
        sys.exit("FEHLER: esbuild-Download hat die falsche Prüfsumme. Abbruch.")
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tar:
        member = tar.getmember("package/esbuild.exe")
        exe = tar.extractfile(member).read()
    os.makedirs(os.path.dirname(ESBUILD_EXE), exist_ok=True)
    with open(ESBUILD_EXE, "wb") as f:
        f.write(exe)
    return ESBUILD_EXE


def bundle(esbuild):
    shutil.rmtree(STAGE_DIR, ignore_errors=True)
    os.makedirs(STAGE_DIR)
    out = os.path.join(STAGE_DIR, "missing.js")
    subprocess.run([
        esbuild, "src/main.js",
        "--bundle",
        "--format=esm",
        "--minify",
        "--target=es2020",
        "--alias:three=./lib/three.module.js",
        "--legal-comments=eof",          # Lizenz-Hinweis von Three.js bleibt drin
        f"--outfile={out}",
        "--log-level=warning",
    ], cwd=ROOT, check=True)
    with open(out, "rb") as f:
        return f.read()


def make_page(js_name):
    with open(os.path.join(ROOT, "index.html"), encoding="utf-8") as f:
        html = f.read()
    with open(os.path.join(ROOT, "style.css"), encoding="utf-8") as f:
        css = f.read()

    # Import-Map wird nicht mehr gebraucht: Three.js steckt schon in der einen Datei
    html, n1 = re.subn(r'\s*<script type="importmap">.*?</script>', "", html, flags=re.S)
    html, n2 = re.subn(r'<link rel="stylesheet" href="style.css">',
                       lambda _: "<style>\n" + css + "</style>", html)
    html, n3 = re.subn(r'<script type="module" src="src/main.js"></script>',
                       f'<script type="module" src="{js_name}"></script>', html)
    if (n1, n2, n3) != (1, 1, 1):
        sys.exit("FEHLER: index.html sieht anders aus als erwartet - build_web.py anpassen.")

    html = html.replace(
        '<meta charset="utf-8">',
        '<meta charset="utf-8">\n'
        f'<meta name="description" content="{DESCRIPTION}">\n'
        '<meta name="theme-color" content="#0c1016">',
        1,
    )
    return html


def make_zip():
    if os.path.exists(ZIP_PATH):
        os.remove(ZIP_PATH)
    with zipfile.ZipFile(ZIP_PATH, "w", zipfile.ZIP_DEFLATED) as z:
        for name in sorted(os.listdir(OUT_DIR)):
            z.write(os.path.join(OUT_DIR, name), name)


def serve():
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=OUT_DIR)
    handler.extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map,
                              ".js": "text/javascript"}
    for port in range(8480, 8500):
        try:
            server = socketserver.TCPServer(("127.0.0.1", port), handler)
        except OSError:
            continue
        url = f"http://localhost:{port}/"
        print("Test-Version läuft auf", url, " (Beenden: Strg+C)")
        webbrowser.open(url)
        with server:
            server.serve_forever()
        return


def main():
    parser = argparse.ArgumentParser(description="Baut die Website-Version von MISSING.")
    parser.add_argument("--test", action="store_true", help="danach im Browser testen")
    args = parser.parse_args()

    js = bundle(ensure_esbuild())
    js_name = f"missing-{hashlib.sha256(js).hexdigest()[:12]}.js"

    shutil.rmtree(OUT_DIR, ignore_errors=True)
    os.makedirs(OUT_DIR)
    with open(os.path.join(OUT_DIR, js_name), "wb") as f:
        f.write(js)
    with open(os.path.join(OUT_DIR, "index.html"), "w", encoding="utf-8", newline="\n") as f:
        f.write(make_page(js_name))
    shutil.copy2(COVER, os.path.join(OUT_DIR, "cover.png"))
    loading_gif = os.path.join(ROOT, "web_extras", "missing_loading.gif")  # Lade-GIF für die Website
    if os.path.exists(loading_gif):  # (machen: python tools/make_loading_gif.py)
        shutil.copy2(loading_gif, OUT_DIR)
    shutil.rmtree(STAGE_DIR, ignore_errors=True)
    make_zip()

    print("Fertig!")
    print(f"  build/web/index.html")
    print(f"  build/web/{js_name}  ({len(js) // 1024} KB)")
    print(f"  build/missing_web.zip")

    if os.path.isdir(WEBSITE_DIR):
        target = os.path.join(WEBSITE_DIR, "missing")
        shutil.rmtree(target, ignore_errors=True)
        shutil.copytree(OUT_DIR, target)
        print("  StoneRush/build/website/missing/  (Website aktualisiert)")
        print("Den ganzen Ordner StoneRush/build/website auf den Webspace hochladen.")
    else:
        print("Den Ordner build/web auf den Webspace hochladen (z.B. als Ordner 'missing').")

    if args.test:
        serve()


if __name__ == "__main__":
    main()
