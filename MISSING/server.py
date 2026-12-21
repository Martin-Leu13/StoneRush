"""Kleiner lokaler Server fuer MISSING. Wird von start.bat unsichtbar gestartet (pythonw).

Sendet .js immer als JavaScript (unter Windows ist das sonst manchmal falsch)
und verbietet den Cache, damit nach jeder Aenderung die neue Version laedt.

Das Spiel meldet sich alle paar Sekunden ("/__alive"). Kommt eine Weile nichts mehr
(Browser-Tab zu), beendet sich der Server von selbst. So bleibt nichts im Hintergrund haengen.
"""
import http.server
import os
import socketserver
import sys
import threading
import time
import urllib.request
import webbrowser

HERE = os.path.dirname(os.path.abspath(__file__))
FIRST_PORT = 8471
# So lange ohne Lebenszeichen -> Server beendet sich. Lang, weil Chrome Tabs im
# Hintergrund einfriert (dann meldet sich das Spiel nicht, ist aber noch offen).
IDLE_SECONDS = 2 * 60 * 60

last_seen = time.monotonic()


def log(*args):
    # Mit pythonw gibt es kein Konsolenfenster (sys.stdout ist dann None).
    if sys.stdout is not None:
        print(*args, flush=True)


class Handler(http.server.SimpleHTTPRequestHandler):
    extensions_map = {
        **http.server.SimpleHTTPRequestHandler.extensions_map,
        ".js": "text/javascript",
        ".mjs": "text/javascript",
        ".html": "text/html",
        ".css": "text/css",
        ".json": "application/json",
        ".png": "image/png",
        ".ogg": "audio/ogg",
        ".mp3": "audio/mpeg",
        ".wav": "audio/wav",
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=HERE, **kwargs)

    def do_GET(self):
        global last_seen
        last_seen = time.monotonic()
        if self.path.startswith("/__alive"):
            self.send_response(204)
            self.end_headers()
            return
        super().do_GET()

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, *args):
        pass


def watchdog(server):
    while True:
        time.sleep(5)
        if time.monotonic() - last_seen > IDLE_SECONDS:
            server.shutdown()
            return


def already_running():
    """Läuft schon ein MISSING-Server? Dann den einfach weiterbenutzen."""
    try:
        with urllib.request.urlopen(f"http://localhost:{FIRST_PORT}/__alive", timeout=2) as r:
            return r.status == 204
    except Exception:
        return False


def main():
    no_browser = "--no-browser" in sys.argv
    if already_running():
        log("MISSING laeuft schon auf", f"http://localhost:{FIRST_PORT}/")
        if not no_browser:
            webbrowser.open(f"http://localhost:{FIRST_PORT}/")
        return
    for port in range(FIRST_PORT, FIRST_PORT + 20):
        try:
            server = socketserver.ThreadingTCPServer(("127.0.0.1", port), Handler)
        except OSError:
            continue
        server.daemon_threads = True
        url = f"http://localhost:{port}/"
        log("MISSING laeuft auf", url)
        if not no_browser:
            webbrowser.open(url)
        threading.Thread(target=watchdog, args=(server,), daemon=True).start()
        with server:
            server.serve_forever()
        return
    log("Kein freier Port gefunden.")


if __name__ == "__main__":
    main()
