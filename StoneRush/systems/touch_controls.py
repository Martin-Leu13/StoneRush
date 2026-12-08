"""
Touch-Steuerung fürs Smartphone: Knöpfe auf dem Bildschirm.

Die Knöpfe "drücken" einfach die passenden Tasten (Pfeile, Leertaste, Shift, ESC),
deshalb funktioniert die restliche Steuerung genau wie mit der Tastatur.
Mehrere Finger gleichzeitig gehen (z.B. rechts halten und springen).

Die Knöpfe erscheinen auf Handys/Tablets von Anfang an und am PC erst,
wenn jemand den Bildschirm berührt.

Ist die Anzeige breiter als das Spiel (Handy quer, siehe main.py), stehen die Knöpfe
in den Streifen links und rechts neben dem Spiel statt auf dem Spielfeld.
"""
import pygame
import config

# Gruppen: ein Finger darf innerhalb seiner Gruppe hin- und herrutschen
MOVE, ACTION, MENU = "move", "action", "menu"


class TouchButton:
    """Ein runder Knopf mit großzügiger Trefferfläche"""

    def __init__(self, name, key, group, center, radius, zone):
        self.name = name
        self.key = key
        self.group = group
        self.center = center
        self.radius = radius
        self.zone = pygame.Rect(zone)  # Trefferfläche (größer als der gezeichnete Knopf)


class _MergedKeys:
    """Tastatur + gedrückte Touch-Knöpfe, benutzbar wie pygame.key.get_pressed()"""

    def __init__(self, keys, touch_keys):
        self._keys = keys
        self._touch_keys = touch_keys

    def __getitem__(self, key):
        return bool(self._keys[key]) or key in self._touch_keys


class TouchControls:
    """Knöpfe auf dem Bildschirm + welche Finger gerade welchen Knopf halten"""

    # Liegen die Knöpfe auf dem Spielfeld, läuft der Stein weiter in der Mitte (Kamera-Abstand
    # zum linken Rand), sonst stünde er genau über dem Rechts-Knopf unter dem Daumen
    CAMERA_OFFSET_X = 330
    SIDE_MIN = 200  # so breit muss ein Streifen neben dem Spiel sein, damit die Knöpfe hineinpassen

    def __init__(self):
        self.active = _is_touch_device()
        self._fingers = {}  # (touch_id, finger_id) -> TouchButton oder None
        self._images = {}   # (Knopf, gedrückt) -> fertig gezeichnetes Bild
        self.layout(config.WINDOW_WIDTH, config.WINDOW_HEIGHT)

    def layout(self, width, height):
        """Knöpfe für eine Anzeige von width x height anordnen (das Spiel ist in der Mitte)"""
        self.width, self.height = width, height
        self.side = (width - config.WINDOW_WIDTH) // 2  # Streifen links und rechts neben dem Spiel
        self.beside_game = self.side >= self.SIDE_MIN
        self._fingers.clear()
        self._images.clear()
        w, h = width, height
        if self.beside_game:
            # Je zwei Knöpfe nebeneinander unten im linken und im rechten Streifen, außen am Rand
            # (dort sind die Daumen). Trefferflächen: der ganze Streifen unter dem Menü-Knopf
            s = self.side
            pad, gap = 16, 16
            r = int(min(56, (s - 48) / 4))
            jump_r = r + 6
            y, top = h - r - 34, 110
            left_x, right_x = pad + r, pad + 3 * r + gap
            jump_x = w - pad - jump_r
            ram_x = jump_x - jump_r - gap - r
            split_left, split_right = (left_x + right_x) // 2, (ram_x + jump_x) // 2
            self.buttons = [
                TouchButton("left", pygame.K_LEFT, MOVE, (left_x, y), r, (0, top, split_left, h - top)),
                TouchButton("right", pygame.K_RIGHT, MOVE, (right_x, y), r,
                            (split_left, top, s - split_left, h - top)),
                TouchButton("ram", pygame.K_LSHIFT, ACTION, (ram_x, y), r,
                            (w - s, top, split_right - (w - s), h - top)),
                TouchButton("jump", pygame.K_SPACE, ACTION, (jump_x, y - 14), jump_r,
                            (split_right, top, w - split_right, h - top)),
                TouchButton("menu", pygame.K_ESCAPE, MENU, (w - 44, 40), 28, (w - 110, 0, 110, 90)),
            ]
        else:
            top = h - 220  # Knöpfe nur im unteren Bereich
            self.buttons = [
                TouchButton("left", pygame.K_LEFT, MOVE, (64, h - 58), 46, (0, top, 122, 220)),
                TouchButton("right", pygame.K_RIGHT, MOVE, (174, h - 58), 46, (122, top, 132, 220)),
                TouchButton("ram", pygame.K_LSHIFT, ACTION, (w - 182, h - 56), 44, (w - 256, top, 122, 220)),
                TouchButton("jump", pygame.K_SPACE, ACTION, (w - 68, h - 72), 54, (w - 134, top, 134, 220)),
                TouchButton("menu", pygame.K_ESCAPE, MENU, (w - 40, 34), 26, (w - 90, 0, 90, 74)),
            ]

    def camera_offset_x(self):
        """Kamera-Abstand des Steins zum linken Spielrand - None = wie ohne Knöpfe"""
        if self.beside_game:
            return None  # die Knöpfe liegen neben dem Spiel, nichts verdeckt den Stein
        return max(0, self.CAMERA_OFFSET_X - self.side)

    # ---------------------------------------------------------------- Eingabe

    def handle_event(self, event):
        """Finger-Ereignisse auswerten (alle anderen Ereignisse werden ignoriert)"""
        if event.type == pygame.FINGERDOWN:
            self.active = True
            button = self._button_at(event)
            self._fingers[_finger(event)] = button
            if button is not None and button.group == MENU:
                # wie ESC drücken -> zurück zur Levelauswahl
                pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE, mod=0,
                                                     unicode="\x1b", scancode=0))
        elif event.type == pygame.FINGERMOTION:
            finger = _finger(event)
            current = self._fingers.get(finger)
            moved_to = self._button_at(event)
            # innerhalb der Gruppe rutschen (z.B. von links nach rechts); rutscht der Finger
            # aus der Fläche heraus, bleibt der Knopf gedrückt
            if current is not None and moved_to is not None and moved_to.group == current.group != MENU:
                self._fingers[finger] = moved_to
        elif event.type == pygame.FINGERUP:
            self._fingers.pop(_finger(event), None)
        elif event.type == pygame.WINDOWFOCUSLOST:
            self.reset()  # z.B. Tab gewechselt: nichts soll "hängen bleiben"

    def _button_at(self, event):
        # Finger-Positionen sind Bruchteile (0..1) der ganzen Anzeige
        x = event.x * self.width
        y = event.y * self.height
        for button in self.buttons:
            if button.zone.collidepoint(x, y):
                return button
        return None

    def reset(self):
        """Alle Knöpfe loslassen (z.B. beim Wechsel des Bildschirms)"""
        self._fingers.clear()

    def pressed_keys(self):
        return {b.key for b in self._fingers.values() if b is not None and b.group != MENU}

    def get_pressed(self):
        """Wie pygame.key.get_pressed(), aber mit den gedrückten Touch-Knöpfen"""
        return _MergedKeys(pygame.key.get_pressed(), self.pressed_keys())

    def is_held(self, name):
        return any(b is not None and b.name == name for b in self._fingers.values())

    # ---------------------------------------------------------------- Zeichnen

    def render(self, surface):
        """Knöpfe auf die ganze Anzeige zeichnen (nicht nur auf das Spielfeld)"""
        if not self.active:
            return
        for button in self.buttons:
            pressed = self.is_held(button.name)
            image = self._images.get((button.name, pressed))
            if image is None:
                image = self._images[(button.name, pressed)] = _draw_button(button, pressed)
            surface.blit(image, (button.center[0] - image.get_width() // 2,
                                 button.center[1] - image.get_height() // 2))


def _finger(event):
    return getattr(event, "touch_id", 0), event.finger_id


def _is_touch_device():
    """Im Browser auf Handy/Tablet (Finger als Haupt-Zeigegerät)?"""
    if not config.IS_WEB:
        return False
    try:
        import platform  # in der Web-Version (pygbag) kommt man hierüber an den Browser
        return bool(platform.window.matchMedia("(pointer: coarse)").matches)
    except Exception:
        return False


def _draw_button(button, pressed):
    """Halb durchsichtiger Kreis mit Symbol"""
    r = button.radius
    size = r * 2 + 4
    image = pygame.Surface((size, size), pygame.SRCALPHA)
    c = size // 2
    fill = (255, 255, 255, 150 if pressed else 70)
    line = (255, 255, 255, 230 if pressed else 170)
    icon = (40, 40, 40, 230) if pressed else (255, 255, 255, 235)

    if button.group == MENU:
        rect = pygame.Rect(2, 2, size - 4, size - 4)
        pygame.draw.rect(image, (0, 0, 0, 90), rect, border_radius=10)
        pygame.draw.rect(image, line, rect, 2, border_radius=10)
        for dy in (-9, 0, 9):  # "Menü"-Symbol: drei Striche
            pygame.draw.line(image, icon, (c - 12, c + dy), (c + 12, c + dy), 4)
        return image

    pygame.draw.circle(image, (0, 0, 0, 60), (c, c), r)
    pygame.draw.circle(image, fill, (c, c), r)
    pygame.draw.circle(image, line, (c, c), r, 3)
    s = r * 0.42
    if button.name == "left":
        pygame.draw.polygon(image, icon, [(c - s, c), (c + s * 0.7, c - s), (c + s * 0.7, c + s)])
    elif button.name == "right":
        pygame.draw.polygon(image, icon, [(c + s, c), (c - s * 0.7, c - s), (c - s * 0.7, c + s)])
    elif button.name == "jump":
        pygame.draw.polygon(image, icon, [(c, c - s * 1.1), (c - s, c), (c + s, c)])
        pygame.draw.rect(image, icon, (c - s * 0.35, c, s * 0.7, s * 0.9))
    elif button.name == "ram":
        for offset in (-s * 0.55, s * 0.45):  # Doppelpfeil ">>" = Rammen
            x = c + offset
            pygame.draw.polygon(image, icon, [(x + s * 0.5, c), (x - s * 0.4, c - s * 0.75),
                                              (x - s * 0.4, c + s * 0.75)])
    return image
