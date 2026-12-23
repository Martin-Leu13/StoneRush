"""
Baut die Browser-Version von Rock Rush (Python läuft als WebAssembly, mit pygbag).

Einmalig installieren:   .venv\\Scripts\\python -m pip install pygbag soundfile
Bauen:                   .venv\\Scripts\\python build_web.py
Bauen + am PC testen:    .venv\\Scripts\\python build_web.py --test   (dann http://localhost:8000 öffnen)

Ergebnis:
  build/web/              -> diesen ganzen Ordner auf den Webspace hochladen (z.B. als Ordner "stonerush")
  build/stonerush_web.zip -> dasselbe als ZIP, z.B. zum Hochladen auf itch.io
  build/web/rockrush_loading.gif -> Lade-GIF für die Website (aus web_extras/, macht make_loading_gif.py)
  build/web/einbinden.html -> Beispielseite: so baut man das Spiel in eine eigene Webseite ein
                              (mit dem Code zum Kopieren)

Der Level-Editor und die Hilfsskripte kommen nicht mit in die Browser-Version.
"""
import argparse
import functools
import http.server
import os
import re
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
BUILD_DIR = os.path.join(ROOT, "build")
STAGE_DIR = os.path.join(BUILD_DIR, "stonerush")  # Ordnername = Name der App im Browser
OUT_DIR = os.path.join(BUILD_DIR, "web")
ZIP_PATH = os.path.join(BUILD_DIR, "stonerush_web.zip")

# Python-Dateien im Hauptordner, die NICHT ins Browser-Spiel gehören
EXCLUDE_SCRIPTS = {"level_editor.py", "build_web.py", "extract_blocks.py", "process_sprites.py",
                   "level_extend.py", "make_portal.py", "make_empress.py", "make_background3.py",
                   "make_space.py",  # braucht numpy (nur am PC: rechnet assets/space_sky.png aus)
                   "make_sounds.py",  # braucht numpy (nur am PC: rechnet assets/sounds/*.wav aus)
                   "music_fix.py",  # braucht 'wave' (gibt es im Browser nicht) - die .ogg sind schon korrigiert
                   "make_font_ja.py",  # braucht die Schrift-Datei in fonts/ (nur am PC: schreibt screens/pixel_font_ja.py)
                   "make_loading_gif.py"}  # (nur am PC: macht web_extras/rockrush_loading.gif)
# Ordner mit Spiel-Code
CODE_PACKAGES = ["entities", "screens", "systems", "world"]
# Musik: wird für den Browser in das viel kleinere OGG-Format umgewandelt
MUSIC_FILES = ["title.wav", "W1.wav", "boss.wav", "W2.wav", "W3.wav", "W4.wav", "W5.wav", "W6.wav", "invincible.wav", "final.wav",
               "editor.wav"]
# Die Stücke sind bis an die Grenze laut (Spitzen bei 100 %). Nach dem Umwandeln in OGG ragen
# einzelne Spitzen sogar darüber (bis 105 %) - das Handy schneidet sie ab, das kratzt. Etwas
# leiser (-1 dB, hört man kaum) bleibt alles darunter.
MUSIC_WEB_GAIN = 0.89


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
    add_generated_levels()


def add_generated_levels():
    """Level ab Welt 2 ohne eigene Datei: am PC baut das Spiel sie mit level_extend.py, das im
    Browser fehlt. Deshalb kommen sie hier als Datei dazu - NUR in den Bau-Ordner, levels/ bleibt,
    wie es ist."""
    import json
    import config
    import level_extend
    target = os.path.join(STAGE_DIR, "levels")
    os.makedirs(target, exist_ok=True)
    for n in range(config.LEVELS_PER_WORLD + 1, config.LEVEL_COUNT + 1):
        path = os.path.join(target, f"level_{n:02d}.json")
        if os.path.exists(path):
            continue
        with open(path, "w", encoding="utf-8") as f:
            json.dump(level_extend.new_level(n).to_dict(), f, indent=1)
        print(f"  Level {n}: keine eigene Datei - erzeugtes Level für die Browser-Version")


def convert_music():
    import soundfile
    from music_fix import loop_safe

    for wav in MUSIC_FILES:
        source = os.path.join(ROOT, wav)
        if not os.path.exists(source):
            print(f"  [WARNUNG] Musik fehlt: {wav}")
            continue
        target = os.path.join(STAGE_DIR, os.path.splitext(wav)[0] + ".ogg")
        os.makedirs(os.path.dirname(target), exist_ok=True)
        # Anfang/Ende weich, falls das Stück nicht leise anfängt (sonst knackt jede Wiederholung)
        fixed = loop_safe(source)
        # blockweise schreiben: der OGG-Encoder stürzt bei langen Stücken in einem Rutsch ab
        with soundfile.SoundFile(fixed) as wav_file, \
                soundfile.SoundFile(target, "w", samplerate=wav_file.samplerate, channels=wav_file.channels,
                                    format="OGG", subtype="VORBIS",
                                    compression_level=0.3) as ogg_file:  # 0 = beste Qualität, 1 = kleinste Datei
            for block in wav_file.blocks(blocksize=wav_file.samplerate):
                ogg_file.write(block * MUSIC_WEB_GAIN)
        print(f"  {wav}: {os.path.getsize(source) / 1e6:.1f} MB -> "
              f"{os.path.relpath(target, STAGE_DIR)}: {os.path.getsize(target) / 1e6:.1f} MB")


def convert_sounds():
    """Soundeffekte (assets/sounds/*.wav, siehe make_sounds.py und sound_effects.py) als OGG - viel kleiner"""
    import soundfile

    source_dir = os.path.join(ROOT, "assets", "sounds")
    if not os.path.isdir(source_dir):
        print("  [WARNUNG] keine Soundeffekte (assets/sounds fehlt - make_sounds.py starten)")
        return
    target_dir = os.path.join(STAGE_DIR, "assets", "sounds")
    os.makedirs(target_dir, exist_ok=True)
    before = after = 0
    for name in sorted(os.listdir(source_dir)):
        if not name.endswith(".wav"):
            continue
        source = os.path.join(source_dir, name)
        target = os.path.join(target_dir, os.path.splitext(name)[0] + ".ogg")
        data, rate = soundfile.read(source)
        gain = MUSIC_WEB_GAIN
        for _ in range(4):  # OGG schießt bei harten Knallen etwas über 100 % - dann etwas leiser nochmal
            soundfile.write(target, data * gain, rate, format="OGG", subtype="VORBIS")
            peak = abs(soundfile.read(target)[0]).max()
            if peak <= 0.99:
                break
            gain *= 0.97 / peak
        before += os.path.getsize(source)
        after += os.path.getsize(target)
    print(f"  Soundeffekte: {before / 1e6:.1f} MB -> {after / 1e6:.2f} MB")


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
               "--title", "Rock Rush", "--icon", icon_path, STAGE_DIR]
    subprocess.run(command, check=True)
    shutil.rmtree(OUT_DIR, ignore_errors=True)
    shutil.copytree(os.path.join(STAGE_DIR, "build", "web"), OUT_DIR)


# Ergänzungen für die Webseite, vor allem fürs Smartphone
MOBILE_CSS = """
<style id="rockrush-mobile">
    /* Spielen mit dem Finger: kein Scrollen, Zoomen, Markieren oder Kontextmenü */
    html, body {{
        overscroll-behavior: none; touch-action: none;
        -webkit-user-select: none; user-select: none;
        -webkit-touch-callout: none; -webkit-tap-highlight-color: transparent;
    }}
    /* Spielfläche immer im richtigen Seitenverhältnis einpassen
       (pygbag rechnet es auf manchen Handys falsch und quetscht das Bild).
       --game-aspect setzt das Spiel selbst: auf dem Handy quer ist die Anzeige breiter als 4:3,
       links und rechts neben dem Spiel sind dann die Touch-Knöpfe (main.py) */
    :root {{ --game-aspect: {aspect}; }}
    canvas.emscripten#canvas {{
        touch-action: none;
        width: min(100vw, calc(100vh * var(--game-aspect))) !important;
        height: min(100vh, calc(100vw / var(--game-aspect))) !important;
    }}
    @supports (height: 100dvh) {{
        canvas.emscripten#canvas {{
            width: min(100vw, calc(100dvh * var(--game-aspect))) !important;
            height: min(100dvh, calc(100vw / var(--game-aspect))) !important;
        }}
    }}
    /* Auf Handy/Tablet: Seitenhintergrund wie die Streifen neben dem Spiel */
    @media (pointer: coarse) {{
        html, body {{ background: {side_color} !important; }}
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
VIEWPORT = ('<meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1, '
            'user-scalable=no">\n')
ROTATE_HINT = '<div id="rotate-hint"><span>&#x21bb; Turn your device sideways for a bigger view</span></div>'

# Ist das Spiel in eine andere Webseite eingebettet (iframe), sollen Pfeiltasten und Leertaste
# nur das Spiel steuern und nicht die Webseite drumherum scrollen
NO_SCROLL_KEYS = """
<script id="rockrush-keys">
    window.addEventListener("keydown", function (event) {
        if (["ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight", " ", "Spacebar", "PageUp", "PageDown",
             "Home", "End"].indexOf(event.key) >= 0) {
            event.preventDefault();
        }
    }, true);
</script>
"""

# Musik direkt vom Browser abspielen (Web Audio). Normalerweise mischt pygame die Musik zwischen
# zwei Bildern des Spiels - auf dem Handy kommt es damit oft zu spät, und die Musik knackt. Der
# Browser spielt sie dagegen in einem eigenen Faden ab, unabhängig davon, wie viel das Spiel gerade
# zu tun hat, und wiederholt sie nahtlos. main.py ruft window.rockrushMusic.play(pfad) auf.
# Kann der Browser das Format nicht (state() == "failed"), nimmt main.py wieder pygame.
# Die Soundeffekte (sound_effects.py) spielt er genauso: effect(pfad, lautstärke, höchstens gleichzeitig),
# preloadEffect, stopEffects, pauseEffects (Pause-Menü: anhalten und an derselben Stelle weiter).
WEB_MUSIC = """
<script id="rockrush-music">
window.rockrushMusic = (function () {
    var ctx = null, out = null, current = null, token = 0, state = "idle", cache = [];
    function context() {
        if (!ctx) {
            var AC = window.AudioContext || window.webkitAudioContext;
            if (!AC) { state = "failed"; return null; }
            ctx = new AC();
            out = ctx.createGain();
            out.connect(ctx.destination);
        }
        return ctx;
    }
    // Browser spielen Ton erst nach einem Tipp/Klick/Tastendruck
    function unlock() {
        var c = context();
        if (c && c.state !== "running" && !document.hidden) { c.resume(); }
    }
    ["pointerdown", "touchend", "mousedown", "keydown"].forEach(function (type) {
        window.addEventListener(type, unlock, true);
    });
    // Tab/App im Hintergrund: Musik anhalten
    document.addEventListener("visibilitychange", function () {
        if (!ctx) { return; }
        if (document.hidden) { ctx.suspend(); } else { ctx.resume(); }
    });
    function readFile(path) {
        var fs = (window.Module && window.Module.FS) || window.FS;
        return fs.readFile(path);
    }
    function decode(path) {
        for (var i = 0; i < cache.length; i++) {
            if (cache[i].path === path) { return cache[i].promise; }
        }
        var promise = new Promise(function (resolve, reject) {
            var bytes = readFile(path);
            var data = bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength);
            var result = context().decodeAudioData(data, resolve, reject);
            if (result && result.catch) { result.catch(function () {}); }
        });
        cache.push({path: path, promise: promise});
        if (cache.length > 2) { cache.shift(); }  // höchstens zwei Stücke im Speicher
        return promise;
    }
    function fadeOut() {
        if (!current) { return; }
        var t = ctx.currentTime;
        current.gain.gain.setValueAtTime(current.gain.gain.value, t);
        current.gain.gain.linearRampToValueAtTime(0, t + 0.25);
        current.source.stop(t + 0.3);
        current = null;
    }
    // Soundeffekte: kurze Töne, einmal entpackt bleiben sie im Speicher
    var effects = {}, playing = [], effectsPaused = false;
    function effectBuffer(path) {
        if (!effects[path]) {
            effects[path] = new Promise(function (resolve, reject) {
                var bytes = readFile(path);
                var data = bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength);
                var result = context().decodeAudioData(data, resolve, reject);
                if (result && result.catch) { result.catch(function () {}); }
            });
            effects[path].catch(function (error) {
                console.warn("Rock Rush: Browser kann den Soundeffekt nicht abspielen", path, error);
            });
        }
        return effects[path];
    }
    function startEffect(item, offset) {
        var source = ctx.createBufferSource();
        source.buffer = item.buffer;
        source.connect(item.gain);
        source.onended = function () {
            var i = playing.indexOf(item);
            if (item.source === source && i >= 0) { playing.splice(i, 1); }
        };
        item.source = source;
        item.started = ctx.currentTime - offset;
        source.start(0, offset);
    }
    function silence(item) {
        if (!item.source) { return; }
        item.source.onended = null;
        try { item.source.stop(); } catch (e) {}
        item.source = null;
    }
    return {
        play: function (path) {
            var my = ++token;
            if (!context()) { return; }
            fadeOut();
            state = "loading";
            try {
                decode(path).then(function (buffer) {
                    if (my !== token) { return; }
                    var source = ctx.createBufferSource();
                    var gain = ctx.createGain();
                    source.buffer = buffer;
                    source.loop = true;  // nahtlos von vorne
                    source.connect(gain);
                    gain.connect(out);
                    source.start(0);
                    current = {source: source, gain: gain};
                    state = "playing";
                }, function (error) {
                    console.warn("Rock Rush: Browser kann die Musik nicht abspielen", path, error);
                    if (my === token) { state = "failed"; }
                });
            } catch (error) {
                console.warn("Rock Rush: Musik nicht gefunden", path, error);
                state = "failed";
            }
        },
        stop: function () { token++; if (ctx) { fadeOut(); } state = "idle"; },
        state: function () { return state; },
        effect: function (path, volume, limit) {
            if (!context()) { return; }
            try {
                effectBuffer(path).then(function (buffer) {
                    if (effectsPaused) { return; }
                    var count = 0;
                    for (var i = 0; i < playing.length; i++) { if (playing[i].path === path) { count++; } }
                    if (limit > 0 && count >= limit) { return; }
                    var gain = ctx.createGain();
                    gain.gain.value = volume;
                    gain.connect(out);
                    var item = {path: path, buffer: buffer, gain: gain, source: null, started: 0, offset: 0};
                    playing.push(item);
                    startEffect(item, 0);
                }, function () {});
            } catch (error) {
                console.warn("Rock Rush: Soundeffekt nicht gefunden", path, error);
            }
        },
        preloadEffect: function (path) {
            if (!context()) { return; }
            try { effectBuffer(path); } catch (error) { console.warn("Rock Rush: Soundeffekt nicht gefunden", path, error); }
        },
        stopEffects: function () {
            effectsPaused = false;
            var old = playing;
            playing = [];
            old.forEach(silence);
        },
        pauseEffects: function (on) {
            on = !!on;
            if (!ctx || on === effectsPaused) { effectsPaused = on; return; }
            effectsPaused = on;
            if (on) {
                playing.forEach(function (item) { item.offset = ctx.currentTime - item.started; silence(item); });
            } else {
                playing = playing.filter(function (item) { return item.offset < item.buffer.duration; });
                playing.forEach(function (item) { startEffect(item, item.offset); });
            }
        },
        effectsReady: function () { return "yes"; }
    };
})();
</script>
"""

# Vollbild für das Pause-Menü (main.py: toggle_fullscreen). Browser erlauben Vollbild nur direkt
# nach einem Klick/Tipp - das Spiel ruft toggle() deshalb gleich beim Drücken des Knopfs auf.
# Eingebettet (iframe) braucht der iframe allow="fullscreen" (siehe EMBED_CODE).
# Auf dem iPhone gibt es kein Vollbild für Webseiten: available() ist dann false.
WEB_FULLSCREEN = """
<script id="rockrush-fullscreen">
window.rockrushFullscreen = (function () {
    var doc = document;
    function active() { return !!(doc.fullscreenElement || doc.webkitFullscreenElement); }
    return {
        available: function () { return !!(doc.fullscreenEnabled || doc.webkitFullscreenEnabled); },
        active: active,
        toggle: function () {
            try {
                var result = null;
                if (active()) {
                    var exit = doc.exitFullscreen || doc.webkitExitFullscreen;
                    if (exit) { result = exit.call(doc); }
                } else {
                    var el = doc.documentElement;
                    var request = el.requestFullscreen || el.webkitRequestFullscreen;
                    if (request) { result = request.call(el); }
                }
                if (result && result.catch) { result.catch(function (e) { console.warn("Rock Rush: Vollbild", e); }); }
            } catch (e) {
                console.warn("Rock Rush: Vollbild geht nicht", e);
            }
        }
    };
})();
</script>
"""

# Code zum Einbinden in eine eigene Webseite: das Spiel im Seitenverhältnis 4:3, höchstens 1200 px breit
EMBED_MAX_WIDTH = 1200
EMBED_CODE = """<div style="max-width: {max_w}px; margin: 0 auto;">
  <iframe src="{src}" title="Rock Rush"
          style="display: block; width: 100%; aspect-ratio: {w} / {h}; border: 0;"
          allow="autoplay; fullscreen" allowfullscreen></iframe>
</div>"""

EMBED_PAGE = """<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Rock Rush einbinden</title>
<link rel="icon" href="favicon.png">
<style>
    body {{ font: 16px/1.5 arial, sans-serif; max-width: 860px; margin: 24px auto; padding: 0 16px;
           color: #222; background: #f4f4f4; }}
    pre {{ background: #fff; border: 1px solid #ccc; padding: 12px; overflow-x: auto; font-size: 14px; }}
    h1 {{ font-size: 26px; }}  h2 {{ font-size: 19px; margin-top: 32px; }}
</style>
</head>
<body>
<h1>Rock Rush auf der eigenen Webseite</h1>
<p>So sieht das Spiel eingebettet in eine Webseite aus (einmal ins Spiel klicken zum Starten):</p>

{demo}

<h2>Code zum Kopieren</h2>
<p>Den ganzen Ordner mit dem Spiel als <b>stonerush</b> auf den Webspace hochladen und dann diesen
Code an der Stelle in die eigene Seite setzen, wo das Spiel erscheinen soll:</p>
<pre>{code}</pre>
<p>Liegt der Ordner woanders, den Pfad bei <code>src</code> anpassen, z.B.
<code>src="https://meine-seite.de/spiele/stonerush/index.html"</code>.</p>

<h2>Gut zu wissen</h2>
<ul>
  <li>Die Seite muss über <b>http://</b> oder <b>https://</b> geöffnet werden &ndash; ein Doppelklick auf die
      Datei am PC (file://) funktioniert nicht.</li>
  <li>Beim ersten Start lädt der Browser Python aus dem Internet (von pygame-web.github.io), das dauert
      ein paar Sekunden.</li>
  <li>Musik und Tasten gehen erst, nachdem man einmal ins Spiel geklickt hat (so wollen es die Browser).</li>
  <li>Der Spielstand wird im Browser gespeichert.</li>
  <li>Auf dem Handy erscheinen Touch-Knöpfe.</li>
</ul>
</body>
</html>
"""


def patch_page():
    """index.html von pygbag fürs Smartphone ergänzen"""
    import config

    path = os.path.join(OUT_DIR, "index.html")
    with open(path, encoding="utf-8") as f:
        html = f.read()
    if "</head>" not in html or "<body>" not in html:
        print("  [WARNUNG] index.html hat ein unerwartetes Format - Handy-Anpassungen fehlen")
        return
    import main
    css = MOBILE_CSS.format(aspect=f"{config.WINDOW_WIDTH / config.WINDOW_HEIGHT:.5f}",
                            side_color="#%02x%02x%02x" % main.SIDE_BAR_COLOR)
    # pygbag schreibt zwei viewport-Angaben, die zweite ohne Breite - Safari (iPhone, iPad) nimmt die
    # letzte. Eine einzige, klare Angabe: so breit wie das Gerät, kein Zoomen beim Spielen
    html = re.sub(r'<meta name="viewport"[^>]*>\s*', "", html)
    html = html.replace("</head>", VIEWPORT + css + NO_SCROLL_KEYS + WEB_MUSIC + WEB_FULLSCREEN + "</head>", 1)
    html = html.replace("<body>", "<body>\n" + ROTATE_HINT, 1)
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)


def make_embed_page():
    """Beispielseite einbinden.html: das Spiel eingebettet, darunter der Code zum Kopieren"""
    import html
    import config

    size = {"w": config.WINDOW_WIDTH, "h": config.WINDOW_HEIGHT, "max_w": EMBED_MAX_WIDTH}
    page = EMBED_PAGE.format(demo=EMBED_CODE.format(src="index.html", **size),
                             code=html.escape(EMBED_CODE.format(src="stonerush/index.html", **size)))
    with open(os.path.join(OUT_DIR, "einbinden.html"), "w", encoding="utf-8") as f:
        f.write(page)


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
    parser = argparse.ArgumentParser(description="Browser-Version von Rock Rush bauen")
    parser.add_argument("--test", action="store_true", help="danach einen Test-Server starten")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()

    os.makedirs(BUILD_DIR, exist_ok=True)
    print("1/4 Spieldateien zusammenstellen ...")
    copy_game_files()
    print("2/4 Musik und Soundeffekte umwandeln (WAV -> OGG) ...")
    convert_music()
    convert_sounds()
    print("3/4 Symbol für den Browser-Tab ...")
    icon_path = make_icon()
    print("4/4 Browser-Version bauen (pygbag) ...")
    run_pygbag(icon_path)
    patch_page()
    make_embed_page()
    loading_gif = os.path.join(ROOT, "web_extras", "rockrush_loading.gif")  # Lade-GIF für die Website
    if os.path.exists(loading_gif):  # (machen: make_loading_gif.py)
        shutil.copy2(loading_gif, OUT_DIR)
    make_zip()

    size = sum(os.path.getsize(os.path.join(d, f)) for d, _, files in os.walk(OUT_DIR) for f in files)
    print(f"\nFertig: {OUT_DIR} ({size / 1e6:.1f} MB) und {ZIP_PATH}")
    print("Zum Veröffentlichen den kompletten Ordner build/web hochladen (oder die ZIP bei itch.io).")
    print("In eine eigene Webseite einbinden: siehe build/web/einbinden.html (Beispiel + Code zum Kopieren).")
    if args.test:
        serve(args.port)


if __name__ == "__main__":
    main()
