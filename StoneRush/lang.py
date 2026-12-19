"""
Sprachen: tr(text) übersetzt einen englischen Text in die gewählte Sprache (settings.py).

Die Übersetzungen stehen in texts.py: zu jedem englischen Text die deutsche, spanische,
italienische, rumänische und japanische Fassung. Die Pixel-Schrift (screens/pixel_font.py) ruft
tr() für jeden Text auf, den sie zeichnet - so ist jeder Text im Spiel übersetzt, ohne dass man
überall etwas ändern muss. Was nicht in texts.py steht (Namen von Spielern und Leveln, Zahlen,
ROCK RUSH, LORD SLIMER ...), bleibt, wie es ist.

Texte mit Zahlen oder Namen darin ("LEVEL 12", "BY ANNA") stehen in texts.py mit {} an der Stelle
("LEVEL {}"): was dort steht, wird selbst auch übersetzt (falls es ein bekannter Text ist). Braucht eine
Sprache die Werte in anderer Reihenfolge, steht in der Übersetzung {1} {2} ... statt {}.

Raw(text): ein Text, der nie übersetzt wird (z.B. der Name eines Spielers, der zufällig PLAY heißt).
"""
import re

CODES = ("en", "de", "es", "it", "ro", "ja")  # Reihenfolge der Spalten in texts.py (ohne "en")

_language = ["en"]
_memo = {}
_MEMO_LIMIT = 4000
_table = []  # (Texte, Muster) - erst beim ersten Übersetzen geladen


class Raw(str):
    """Text, der nie übersetzt wird"""


def set_language(code):
    if code not in CODES:
        code = "en"
    if code != _language[0]:
        _language[0] = code
        _memo.clear()


def language():
    return _language[0]


def is_japanese():
    return _language[0] == "ja"


def tr(text):
    """Text in der gewählten Sprache (unbekannte Texte bleiben, wie sie sind)"""
    code = _language[0]
    if code == "en" or not text or isinstance(text, Raw) or not isinstance(text, str):
        return text
    result = _memo.get(text)
    if result is None:
        if len(_memo) > _MEMO_LIMIT:
            _memo.clear()
        try:
            result = _translate(text, CODES.index(code) - 1)
        except Exception as e:  # (ein kaputter Eintrag in texts.py darf das Spiel nie abstürzen lassen)
            print(f"[WARNUNG] Übersetzung von {text!r} geht nicht: {e}")
            result = text
        _memo[text] = result
    return result


def _load():
    if not _table:
        try:
            from texts import TEXTS
        except Exception as e:  # (fehlt oder kaputt: dann eben alles auf Englisch - nie abstürzen)
            print(f"[WARNUNG] texts.py fehlt oder ist kaputt - alles bleibt Englisch: {e}")
            TEXTS = {}
        exact = {}
        patterns = []
        for english, translations in TEXTS.items():
            if "{}" in english:
                parts = [re.escape(part) for part in english.split("{}")]
                regex = re.compile("(.+?)".join(parts) + r"\Z")
                patterns.append((len(english.replace("{}", "")), regex, translations))
            else:
                exact[english] = translations
        patterns.sort(key=lambda item: -item[0])  # die genauesten Muster zuerst
        _table.append((exact, patterns))
    return _table[0]


def _translate(text, column):
    exact, patterns = _load()
    entry = exact.get(text)
    if entry is not None:
        return entry[column] or text
    for _, regex, translations in patterns:
        match = regex.match(text)
        if match:
            template = translations[column]
            if not template:
                return text
            values = [_translate(value, column) for value in match.groups()]
            order = iter(values)
            return re.sub(r"\{(\d?)\}", lambda m: values[int(m.group(1)) - 1] if m.group(1) else next(order),
                          template)
    return text
