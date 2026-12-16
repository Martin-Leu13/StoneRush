"""
Der Skin VEXTAIL (vextail.png) gehört Martin (seinem Spieler VEXTAIL) - und nur er kann ihn
verschenken: mit Geschenk-Codes wie "ABCDE-FGHJK-LMNPQ".

So geht es:
- Auf Martins PC liegt die geheime Datei GEHEIM_vextail_schluessel.json (SECRET_PATH). Sie ist nicht
  in git und nicht in der Browser-Version - nur wer sie hat, kann Codes erzeugen. Weg ist weg: neue
  Codes gibt es dann nicht mehr (die schon verschenkten gelten weiter) - also eine Kopie aufheben.
- Martins Spieler bekommt den Code Nummer 0 selbst (claim) - mit ihm hat er den Skin und im Skin-Menü
  den Knopf GIFT. Das bleibt auch, wenn er seinen Spieler umbenennt.
- GIFT zeigt den nächsten Code (Nummer 1 bis CODE_COUNT - 1). Der Freund tippt ihn im Skin-Menü bei
  VEXTAIL ein (redeem) - dann steht der Code in seinem Spielstand (progress.py: "gift_codes").
- Das Spiel kennt von den Codes nur Prüfsummen (CODE_HASHES): aus denen kann niemand einen Code
  zurückrechnen, und Ausprobieren dauert bei 15 Zeichen viel zu lange. Einen Code in den Spielstand
  zu schreiben hilft also nur, wenn man einen echten hat.

Ohne Server im Internet merkt das Spiel nicht, ob ein Code schon benutzt wurde: Gibt ein Freund seinen
Code weiter, gilt er auch beim nächsten.
"""
import hashlib
import json
import os
import config

SECRET_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "GEHEIM_vextail_schluessel.json")
CODE_CHARS = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # 32 Zeichen - ohne I, O, 0 und 1 (sehen sich zu ähnlich)
CODE_LENGTH = 15  # Zeichen (75 Bit)
GROUP = 5  # angezeigt in Fünfer-Gruppen: ABCDE-FGHJK-LMNPQ
CODE_COUNT = 100  # Code 0 hat Martin selbst, 1 bis 99 kann er verschenken
SALT = b"stonerush-vextail-gift:"

# Prüfsummen der Codes 0 bis CODE_COUNT - 1 (aus dem geheimen Schlüssel, siehe make_code und code_hash)
CODE_HASHES = frozenset({
    "04273152318ccd3a9ca19f91261e8421", "0455e1b75eaa94d914138ef520751e88", "07e88e1b011c2923744244d18d1671b7",
    "08b66bd0ffb5c661aec53f9991fe9397", "091a00a71dc36c2fb2b69ad229764c74", "0d01b0a553d08431145b472ed0d4fb1c",
    "0fa2441d66f1c5e4e7a3435ea07299c4", "13a8eec46e4dd950c8fb8ae50d79fa1c", "1b95bc18cbb18e98203a4adea59e61ea",
    "1c226ac87fd747aa27a12767b1a51dd4", "1cce6b1dbbe3c1c63933e4fed5067357", "1d16b2acbac3c14ab60062a83c37ba24",
    "215ca5f61d84b2e33cfb569c7a35d219", "235ae23d15cb1020e48fb153c7de8d83", "23a909d80463c203e413692dbda769d4",
    "29ef317dd136250008b834663e1c4688", "2a2e1261b6072c96d04645876a2e4cf7", "2afa934dadf2c141503b916cdf0b2c61",
    "2d60a174e612ceba7fc0ca6c57d76ffe", "30ae0e4b4bd1067be7b1150b4e0896e9", "33b9e568b37345945228992b95b4c628",
    "386247f2dc2cc598acbd4c1850edadee", "3b1474e42aa2bdbfb9e4b7de1f90b0ca", "3d47b24f1e5fcefd0f031b989ebcfa7c",
    "3f30fad01516d96c86437f86bb37a7a4", "40572fa9ba6e924ffa5e001e1f1545ae", "485cb00cf85615cf0a57680ae1e427cd",
    "4b8479c90d5778404c883e818a79f55b", "4f1939d0c65a6ac197355279a9eced76", "50f920c5506286d9197cec932bc2f258",
    "59c588e47a94d3f75023a5b7f0592014", "5bef96d502d3ace25ed009c1d307ea21", "5c086885c214052e63fe9bbf17fd5540",
    "5c84aaf6b725a359f7d9bc5e0b905334", "5e0af974f6a40b0cd13d294e0afc230c", "62f6a31c625540abdd68c31d6fecca94",
    "691398bd8d53f37a42c6598608d2b4b2", "692f221ae151d66dded27c3d1101aa5d", "6b01387cdef64921dc1a7d03ea122984",
    "6c5d3c10c642bb4ac1434502a163a641", "6df43cbdd339bf496f1af6e87f1f1aef", "732d353fd9411b75584a94971782dbd7",
    "74091a32bac672adcd9bc65dc4a4ddd0", "7704cd3c846476928c66e78adb14b6e1", "7825e1090af7f094c6cd0ab859d2efbd",
    "7895a993fad9fc0b162b7e109c67c019", "791774fb3caa1315e919c5b5871e83d4", "79f2854f3efdcae8f3bb914ecd2fba3a",
    "84ff693fce5be291d18edc9e89976292", "8588c4b775e17192a2d7c8f0f51089f5", "85b701f403381f8aa4937e98d0e1c053",
    "85be536e55cbe4730d03533b1fbed420", "864691cbdb738ece6e580c5f64b58e16", "87471d28d5c7b922fae0cc7cda2f9ee9",
    "87c22286e912c8c74ebe7daf4b5624b8", "88702a3229af56322182e7a3b995c1a1", "88b6a0f369e56832378ca4342aa2a977",
    "8c02ae76d25ab9e56ffa28ac99a88980", "8da19e54dbb7c5f74d8c6867a7bff19a", "8ed52f5e2748a8d9b627154af35798a8",
    "8f9a8e45017d9f36901521ff5d80f163", "942768149a7b09e8b4f40927117f91e0", "9789ba8d1e2248e458524746b783682a",
    "99fca7bd483578e231ac25ca28166665", "9deaf11a8002267466653987ca1dd8d9", "a0474484ea3e040dc01c427b172b13ad",
    "a3d8c7bf3887af37b21255d4ba81d076", "a434ffb250600bb2c1e82434910d6ea8", "a555e1a997e9553c4b3909c87b8b71d1",
    "a6197fc748cb38a3a9b4279e465441ef", "a86fb0415c9abade5aed3153e88fc450", "a9174443700d82c0c34d2f8099b34322",
    "adf69e7cfb8ca53b5e4bdccf09aecdc4", "ae4a2aadf73c3c99cc0ae2421530b233", "afecffb869c35e9235fad973ba841794",
    "b4de814122b952855d73b4889d6253bc", "b756915fc7fa4bfb78dff2c4743149a9", "b8376ec8d4661b57e91d5b1e7b147b69",
    "ba1dbaf02956dd98c30168fcd4d45bf5", "bbc5d13161c7503f948887b8afa84618", "bca226bafa747a49c11e60894d303e15",
    "c3052e676f70863463d4c6506e9f6f21", "c38f33ca8f9ed1f3939e2473941cdd38", "c4d873907680b9f404c4b532370fbcab",
    "c906cb339720edae66fd9d92e90782cd", "c91efd74f46ebabf9bee4022f618eb94", "c9a1c4ff1e7eb8c2d773d5996a3a2deb",
    "d549342f5d428ab25340475c02164b35", "d73b79dec83e3dff5762721f13d90116", "d765deeda8ddf782155d12a59772ffaa",
    "d822cf2b4a1cd5fdfd2cdd9f2014b17b", "dfb146dcb790260019d3621f90aecc78", "e2d5b02afd20a7e000dafd3a57fad598",
    "eaeb068726690ff967d247fbec961000", "ebdb86146c340792bf77fcb5db48a9eb", "ecf76577b34b8a94a252a15ff4df8765",
    "f609bc0732d0228ecaf65bcc613db7ea", "f8ae0a12c8c31070718d765291f30b62", "fa917f3fb4a3d1691999ba73a225559b",
    "fc3cce0dc86b1c3eaf0662922525f219",
})

_secrets = {}  # SECRET_PATH -> Inhalt der geheimen Datei (oder None)


# ------------------------------------------------------------------ Codes


def clean(text):
    """Nur die Zeichen, die in Codes vorkommen (Großbuchstaben, ohne Striche und Leerzeichen)"""
    return "".join(c for c in str(text).upper() if c in CODE_CHARS)


def pretty(code):
    """ABCDEFGHJKLMNPQ -> ABCDE-FGHJK-LMNPQ"""
    code = clean(code)
    return "-".join(code[i:i + GROUP] for i in range(0, len(code), GROUP))


def code_hash(code):
    return hashlib.sha256(SALT + clean(code).encode("ascii")).hexdigest()[:32]


def is_valid(text):
    code = clean(text)
    return len(code) == CODE_LENGTH and code_hash(code) in CODE_HASHES


def make_code(secret_hex, number):
    """Code Nummer number - nur mit dem geheimen Schlüssel zu berechnen"""
    digest = hashlib.sha256(bytes.fromhex(secret_hex) + b"|vextail-code|" + str(number).encode()).digest()
    bits = int.from_bytes(digest[:10], "big") >> (80 - 5 * CODE_LENGTH)
    return "".join(CODE_CHARS[(bits >> (5 * (CODE_LENGTH - 1 - i))) & 31] for i in range(CODE_LENGTH))


# ------------------------------------------------------------------ Martins geheime Datei


def _secret():
    """Inhalt der geheimen Datei: {"owner": "VEXTAIL", "secret": "..."} - nur auf Martins PC, sonst None.
    Das Spiel liest sie nur, es schreibt sie nie."""
    if config.IS_WEB:
        return None
    if SECRET_PATH not in _secrets:
        try:
            with open(SECRET_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
            bytes.fromhex(data["secret"])
            _secrets[SECRET_PATH] = data
        except Exception:
            _secrets[SECRET_PATH] = None
    return _secrets[SECRET_PATH]


def _own_code():
    secret = _secret()
    return make_code(secret["secret"], 0) if secret else None


def claim(progress):
    """Beim Laden eines Spielstands: Ist es Martins Spieler (Name aus der geheimen Datei) auf seinem PC,
    bekommt er seinen eigenen Code 0 - gleich gespeichert, damit er ihn auch nach dem Umbenennen hat"""
    own = _own_code()
    if own is None or getattr(progress, "name", None) != _secret().get("owner"):
        return
    codes = getattr(progress, "gift_codes", None)
    if codes is not None and own not in codes:
        codes.append(own)
        progress.save()


def is_owner(progress):
    """Darf dieser Spieler VEXTAIL verschenken? (Nur Martin: geheime Datei + sein Code 0)"""
    own = _own_code()
    return own is not None and own in getattr(progress, "gift_codes", ())


def has_skin(progress):
    """Hat dieser Spieler VEXTAIL (einen echten Code im Spielstand)?"""
    return any(is_valid(code) for code in getattr(progress, "gift_codes", ()))


# ------------------------------------------------------------------ Verschenken und einlösen


def redeem(progress, text):
    """Ein Freund tippt einen Code ein: True, wenn er stimmt (dann hat er VEXTAIL - gleich gespeichert)"""
    code = clean(text)
    if not is_valid(code):
        return False
    if code not in progress.gift_codes:
        progress.gift_codes.append(code)
        progress.save()
    return True


def codes_left(progress):
    return max(0, CODE_COUNT - 1 - getattr(progress, "gifts_given", 0))


def last_given(progress):
    """Der zuletzt verschenkte Code: (Nummer, Code) - oder None"""
    number = getattr(progress, "gifts_given", 0)
    if not is_owner(progress) or number < 1:
        return None
    return number, make_code(_secret()["secret"], number)


def give(progress):
    """Martin drückt GIFT: der nächste Code (Nummer, Code) - None, wenn er nicht darf oder alle weg sind"""
    if not is_owner(progress) or codes_left(progress) <= 0:
        return None
    progress.gifts_given += 1
    progress.save()
    return last_given(progress)
