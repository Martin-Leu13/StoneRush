"""
Gegner-Körper: Kein Gegner steckt je in einem anderen.

Jeder Gegner hat einen Körper (ein Rechteck): Schleime, Feen (Waldwächter), Lotusse, Gleitsteine
und der Boss. Zwei Körper dürfen sich berühren (TOLERANCE), aber nie ineinanderstecken.

- Schleime und Feen sind beweglich: Sie laufen und fliegen nicht in andere hinein, und steckt doch
  einmal einer drin (z.B. weil ein anderer auf ihn zukam), wird er auf dem kürzesten Weg
  herausgeschoben (siehe CollisionSystem._resolve_overlaps).
- Gleitsteine, Lotusse und der Boss sind fest: In sie hinein kommt keiner. Kommen sie selbst
  angeflogen, schieben sie die anderen weg.
"""

TOLERANCE = 1.0  # px Überlappung, die noch als "berühren" zählt (nicht als "drinstecken")
MOVABLE = ("slime", "fee")
SNAPSHOT_MARGIN = 24.0  # px: so weit kann sich ein Gegner innerhalb eines Bilds höchstens bewegen


def box(owner, kind):
    """Körper als (links, oben, rechts, unten)"""
    if kind == "slime":
        if owner.squeeze_rect is not None:  # plattgedrückt: nur noch so groß
            x, y, w, h = owner.squeeze_rect
            return x, y, x + w, y + h
    if kind in ("slime", "fee", "slider"):
        x, y = owner.position.x, owner.position.y
        return x, y, x + owner.width, y + owner.height
    rect = owner.get_hitbox()  # Lotus, Boss
    return rect.left, rect.top, rect.right, rect.bottom


def all_bodies(level):
    """Alle Gegner-Körper im Level: Liste von (Gegner, Art)"""
    bodies = [(e, "slime") for e in level.get_enemies() if not e.is_dead]
    bodies += [(g, "fee") for g in level.get_guards() if not g.is_dead]
    bodies += [(lotus, "lotus") for lotus in level.get_lotuses() if not lotus.is_dead]
    bodies += [(s, "slider") for s in level.get_sliders() if s.is_solid()]
    boss = level.boss
    if boss is not None and boss.has_body():
        bodies.append((boss, "boss"))
    return bodies


def _alive(owner, kind):
    if kind == "slider":
        return owner.is_solid()
    if kind == "boss":
        return owner.has_body()
    return not owner.is_dead


def _snapshot(level):
    """Alle Körper mit ihrer Stelle am Anfang dieses Bilds (einmal pro Bild gemerkt - neu, sobald
    ein Gegner dazukommt). None, wenn das Level keine Bilder zählt."""
    frame = getattr(level, "frame", None)
    if frame is None:
        return None
    key = (frame, len(level.get_enemies()), len(level.get_guards()), len(level.get_lotuses()),
           len(level.get_sliders()), level.boss is not None)
    cached = getattr(level, "_body_snapshot", None)
    if cached is not None and cached[0] == key:
        return cached[1]
    snapshot = [(owner, kind, box(owner, kind)) for owner, kind in all_bodies(level)]
    level._body_snapshot = (key, snapshot)
    return snapshot


def overlaps(a, b, margin=TOLERANCE):
    """Stecken die beiden Rechtecke um mehr als margin ineinander?"""
    return (a[0] + margin < b[2] and a[2] - margin > b[0]
            and a[1] + margin < b[3] and a[3] - margin > b[1])


def hits(level, rect, skip=(), kinds=None, margin=TOLERANCE, bodies=None):
    """Die Körper, in denen ein Rechteck (links, oben, rechts, unten) stecken würde:
    Liste von (Gegner, Art, Körper). skip: diese Gegner zählen nicht.
    bodies: nur unter diesen suchen (z.B. von near() - schneller, wenn oft gesucht wird)"""
    found = []
    skip_ids = {id(s) for s in skip}
    l, t, r, b = rect[0] + margin, rect[1] + margin, rect[2] - margin, rect[3] - margin
    for owner, kind in (all_bodies(level) if bodies is None else bodies):
        if (kinds is not None and kind not in kinds) or id(owner) in skip_ids:
            continue
        body = box(owner, kind)
        if l < body[2] and r > body[0] and t < body[3] and b > body[1]:
            found.append((owner, kind, body))
    return found


def near(level, rect, reach, skip=(), kinds=None):
    """Alle Körper (Gegner, Art), die höchstens reach px vom Rechteck entfernt sind - einmal
    vorsortiert, damit danach nur unter ihnen gesucht werden muss (hits(..., bodies=...))"""
    snapshot = _snapshot(level)
    if snapshot is None:
        return [(owner, kind) for owner, kind, _ in
                hits(level, (rect[0] - reach, rect[1] - reach, rect[2] + reach, rect[3] + reach),
                     skip=skip, kinds=kinds, margin=0.0)]
    # (mit den Stellen vom Anfang des Bilds - plus so viel, wie sich einer seitdem bewegt haben kann)
    reach += SNAPSHOT_MARGIN
    l, t, r, b = rect[0] - reach, rect[1] - reach, rect[2] + reach, rect[3] + reach
    skip_ids = {id(s) for s in skip}
    return [(owner, kind) for owner, kind, body in snapshot
            if l < body[2] and r > body[0] and t < body[3] and b > body[1]
            and (kinds is None or kind in kinds) and id(owner) not in skip_ids and _alive(owner, kind)]


def nudge(owner, kind, dx, dy):
    """Einen beweglichen Gegner verschieben (ohne Prüfung)"""
    if kind == "fee":
        owner.center.x += dx
        owner.center.y += dy
        owner.position.update(owner.center.x - owner.width / 2, owner.center.y - owner.height / 2)
    else:
        owner.position.x += dx
        owner.position.y += dy
    owner.update_bounds()
