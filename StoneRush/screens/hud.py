"""
Anzeige im Spiel (HUD) im Pixel-Look: Herzen, Level, Ausdauer-Leiste und Boss-Leiste.

Animationen:
- Herz verloren: das Herz blinkt, wackelt und zerplatzt in Funken
- Ausdauer voll: ein Glanz läuft über die Leiste, sie leuchtet auf, Funken und "MAX!"
- Ausdauer leer: die Leiste wackelt, der Rand blinkt rot, bis sie wieder etwas voller ist, "EMPTY!"
- Boss verliert Leben: das Stück blitzt weiß und zerspringt in Splitter, die Leiste wackelt,
  dahinter schrumpft eine helle "Schadensspur" langsam nach. Beim Erscheinen füllt sich die Leiste.
- Unschlagbar (Power-up INVINCIBLE, entities/power_up.py): Herzen und Ausdauer-Leiste sind pink,
  ein Herz, das zurückkommt, ploppt mit pinken Funken auf.
"""
import math
import random
import pygame
from screens import pixel_font
from screens.ui import Sparks, draw_icon, draw_text, add_halo, U, OUTLINE, lighten, shade, mix
import config

# Ausdauer-Leiste
# satte Feuer-Farben wie Lord Slimers Flammen: Gelb oben, Orange darunter
ENERGY_ROWS = ((255, 194, 14), (255, 160, 0), (255, 126, 0), (255, 126, 0), (230, 108, 0))
ENERGY_GLOW = (255, 110, 0)
TRACK = (46, 46, 46)  # wie die dunklen Hintergrund-Steine
TRACK_DARK = (34, 34, 34)
SEGMENT = 6  # UI-Pixel pro Stück (das letzte ist der dunkle Spalt)

HEART_EMPTY = {"r": (70, 70, 70), "h": (115, 115, 115), "d": (46, 46, 46)}  # leeres Herz: Stein-Grau

# Unschlagbar: alles pink
PINK = (255, 110, 220)
HEART_PINK = {"r": PINK, "h": (255, 205, 248), "d": (196, 60, 170)}
ENERGY_ROWS_PINK = ((255, 214, 250), (255, 170, 240), (255, 120, 225), (255, 120, 225), (220, 80, 190))
ENERGY_GLOW_PINK = (255, 80, 210)
BOLT_PINK = {"y": (255, 170, 240), "b": (255, 225, 252)}


class _FloatText:
    """Kurzer Text, der aufsteigt und verblasst (z.B. "MAX!")"""

    def __init__(self, text, pos, color, glow, life=0.9):
        self.text, self.pos, self.color, self.glow = text, pos, color, glow
        self.time, self.life = 0.0, life


class Hud:
    """Zeichnet die Anzeige und merkt sich, was sich geändert hat (für die Animationen)"""

    HEARTS_POS = (12, 12)
    LEVEL_POS = (14, 44)
    BOLT_CENTER = (24, 79)
    ENERGY_RECT = pygame.Rect(42, 69, 168, 21)  # 56 x 7 UI-Pixel
    BOSS_WIDTH = 318  # 106 UI-Pixel
    BOSS_Y = 36

    def __init__(self):
        self.time = 0.0
        self.sparks = Sparks()
        self.floats = []
        self.lives = None
        self.heart_anim = {}  # Nummer des Herzens -> Sekunden seit dem Verlust
        self.heart_pop = {}  # Nummer des Herzens -> Sekunden, seit es zurückgekommen ist
        self.pink = False  # unschlagbar (Power-up): Herzen und Leiste pink
        self.energy = None  # 0..1
        self.full_time = None  # Sekunden seit "voll"
        self.empty_time = None  # Sekunden seit "leer"
        self.low_warning = False  # nach "leer": Rand blinkt rot, bis die Leiste wieder zu 30 % voll ist
        self.boss = None
        self.boss_health = 0
        self.trail = 0.0  # helle Schadensspur (in Treffern)
        self.trail_delay = 0.0
        self.boss_shake = 0.0
        self.boss_flash = 0.0
        self.boss_intro = 0.0  # 0..1: die Leiste füllt sich beim Erscheinen
        self.segment_flash = {}  # Stück -> Sekunden seit dem Treffer

    # ------------------------------------------------------------------ Update

    def update(self, delta, player, boss):
        self.time += delta
        self.sparks.update(delta)
        for f in self.floats:
            f.time += delta
        self.floats = [f for f in self.floats if f.time < f.life]
        pink = bool(getattr(player, "is_invincible", lambda: False)())
        if pink and not self.pink:  # gerade unschlagbar geworden: alles blitzt pink auf
            for i in range(config.PLAYER_MAX_LIVES):
                self.sparks.burst(self._heart_rect(i), [PINK, (255, 255, 255)], count=8, speed=(60, 180), up=60)
            self.sparks.burst(self.ENERGY_RECT, [PINK, ENERGY_ROWS_PINK[0], (255, 255, 255)], count=22,
                              speed=(80, 240), up=60)
        self.pink = pink
        self._update_hearts(delta, player.get_lives())
        self._update_energy(delta, player.get_dash_energy() / max(1e-6, player.get_max_dash_energy()))
        self._update_boss(delta, boss)

    def _update_hearts(self, delta, lives):
        if self.lives is not None and lives < self.lives:
            for i in range(max(0, lives), self.lives):
                self.heart_anim[i] = 0.0
                rect = self._heart_rect(i)
                self.sparks.burst(rect, [(255, 0, 85), (196, 0, 65), (255, 255, 255)], count=22,
                                  speed=(80, 240), up=80)
        if self.lives is not None and lives > self.lives:  # Herz zurück (unschlagbar)
            for i in range(self.lives, lives):
                self.heart_pop[i] = 0.0
                self.heart_anim.pop(i, None)
                self.sparks.burst(self._heart_rect(i), [PINK, (255, 205, 248), (255, 255, 255)], count=18,
                                  speed=(60, 200), up=70)
        self.lives = lives
        for i in list(self.heart_anim):
            self.heart_anim[i] += delta
            if self.heart_anim[i] > 0.8:
                del self.heart_anim[i]
        for i in list(self.heart_pop):
            self.heart_pop[i] += delta
            if self.heart_pop[i] > 0.4:
                del self.heart_pop[i]

    def _update_energy(self, delta, energy):
        energy = max(0.0, min(1.0, energy))
        bar = self.ENERGY_RECT
        if self.energy is not None:
            if self.energy < 1.0 <= energy:
                # voll: Glanz, Leuchten, Funken und "MAX!"
                self.full_time = 0.0
                rows, glow = (ENERGY_ROWS_PINK, ENERGY_GLOW_PINK) if self.pink else (ENERGY_ROWS, ENERGY_GLOW)
                self.sparks.burst(bar, [rows[1], rows[0], (255, 255, 255)], count=26,
                                  speed=(80, 260), up=60)
                self.floats = []  # (nicht über "EMPTY!" schreiben)
                self.floats.append(_FloatText("MAX!", (bar.right + 26, bar.centery), rows[0] if self.pink
                                              else (255, 194, 14), glow))
            if self.energy > 0.0 >= energy:
                # leer: wackeln, rot blinken, "EMPTY!"
                self.empty_time = 0.0
                self.low_warning = True
                self.sparks.burst(pygame.Rect(bar.x, bar.y, 30, bar.height), [(255, 0, 13), (115, 115, 115)],
                                  count=14, speed=(40, 160), gravity=250, up=40)
                self.floats = []
                self.floats.append(_FloatText("EMPTY!", (bar.right + 36, bar.centery), (255, 0, 13),
                                              (255, 0, 13)))
        if energy >= 0.3:
            self.low_warning = False
        self.energy = energy
        if self.full_time is not None:
            self.full_time += delta
            if self.full_time > 1.0:
                self.full_time = None
        if self.empty_time is not None:
            self.empty_time += delta
            if self.empty_time > 1.0:
                self.empty_time = None

    def _update_boss(self, delta, boss):
        if boss is not self.boss:  # neues Level (oder neu gestartet)
            self.boss = boss
            self.boss_health = boss.health if boss is not None else 0
            self.trail = float(self.boss_health)
            self.boss_intro = 0.0
            self.segment_flash.clear()
        if boss is None or not boss.active:
            return
        self.boss_intro = min(1.0, self.boss_intro + delta / 0.9)
        health = max(0, boss.health)
        if health < self.boss_health:
            for i in range(health, self.boss_health):
                self.segment_flash[i] = 0.0
                rect = self._segment_rect(i, boss.max_health)
                color, shine = boss.BAR_COLORS
                self.sparks.burst(rect, [color, shine, (255, 255, 255)], count=20, speed=(90, 300),
                                  up=160, gravity=650, size=(3, 7))
            self.boss_shake = 0.45
            self.boss_flash = 1.0
            self.trail_delay = 0.5
        self.boss_health = health
        if self.trail_delay > 0:
            self.trail_delay -= delta
        else:
            self.trail = max(float(health), self.trail - delta * 3.0)
        self.boss_shake = max(0.0, self.boss_shake - delta)
        self.boss_flash = max(0.0, self.boss_flash - delta * 5)
        for i in list(self.segment_flash):
            self.segment_flash[i] += delta
            if self.segment_flash[i] > 0.35:
                del self.segment_flash[i]

    # ------------------------------------------------------------------ Zeichnen

    def render(self, surface, level_number):
        """level_number: Nummer des Levels - oder ein Text (Name eines Custom Levels)"""
        self._render_hearts(surface)
        label = level_number if isinstance(level_number, str) else f"LEVEL {level_number}"
        draw_text(surface, label, self.LEVEL_POS, 2, (255, 255, 255), anchor="topleft")
        self._render_energy(surface)
        self._render_boss(surface)
        self.sparks.render(surface)
        for f in self.floats:
            k = f.time / f.life
            alpha = int(255 * min(1.0, (1 - k) * 2.5))
            y = f.pos[1] - k * 26
            draw_text(surface, f.text, (f.pos[0], y), 2, f.color, f.glow, (1 - k), alpha=alpha)

    def _heart_rect(self, index):
        x, y = self.HEARTS_POS
        return pygame.Rect(x + index * 30, y, 27, 24)

    def _render_hearts(self, surface):
        lives = self.lives if self.lives is not None else config.PLAYER_MAX_LIVES
        count = max(config.PLAYER_MAX_LIVES, lives)
        beat = max(0.0, math.sin(self.time * 4.5)) ** 10  # Herzschlag
        for i in range(count):
            rect = self._heart_rect(i)
            anim = self.heart_anim.get(i)
            if anim is not None:
                fade = 1 - anim / 0.8
                rect = rect.move(int(math.sin(anim * 60) * 4 * fade), 0)
                full = int(anim * 14) % 2 == 0  # blinkt zwischen voll und leer
            else:
                full = i < lives
            if full:
                pop = self.heart_pop.get(i)
                scale = 4 if pop is not None and pop < 0.2 else 3  # zurückgekommen: ploppt kurz auf
                if self.pink:
                    add_halo(surface, rect.inflate(-8, -8), PINK, 0.45 + 0.35 * beat, spread=12)
                    draw_icon(surface, "heart", rect.center, scale, HEART_PINK)
                else:
                    add_halo(surface, rect.inflate(-8, -8), (255, 0, 85), 0.3 + 0.35 * beat, spread=10)
                    draw_icon(surface, "heart", rect.center, scale)
            else:
                draw_icon(surface, "heart", rect.center, 3, HEART_EMPTY)

    def _render_energy(self, surface):
        bar = self.ENERGY_RECT
        energy = self.energy if self.energy is not None else 1.0
        rows, glow_color = (ENERGY_ROWS_PINK, ENERGY_GLOW_PINK) if self.pink else (ENERGY_ROWS, ENERGY_GLOW)
        shake_x = 0
        if self.empty_time is not None:
            shake_x = int(math.sin(self.empty_time * 55) * 5 * max(0.0, 1 - self.empty_time / 0.6))
        pop = 0
        if self.full_time is not None and self.full_time < 0.3:
            pop = -int(math.sin(self.full_time / 0.3 * math.pi) * 4)
        rect = bar.move(shake_x, pop)

        # Blitz-Symbol davor (leuchtet, wenn die Leiste voll ist)
        bolt = (self.BOLT_CENTER[0] + shake_x, self.BOLT_CENTER[1] + pop)
        if energy >= 1.0:
            add_halo(surface, pygame.Rect(bolt[0] - 8, bolt[1] - 12, 16, 24), glow_color,
                     0.45 + 0.2 * math.sin(self.time * 5), spread=10)
        bolt_colors = BOLT_PINK if self.pink else None
        draw_icon(surface, "bolt", bolt, 3, bolt_colors if energy > 0 else {"y": (115, 115, 115), "b": (180, 180, 180)})

        aw, ah = rect.width // U, rect.height // U
        inner_w = aw - 2
        filled = int(round(energy * inner_w))
        small = pygame.Surface((aw, ah), pygame.SRCALPHA)
        warning = self.low_warning and int(self.time * 7) % 2 == 0
        border = (255, 0, 13) if warning else OUTLINE
        small.fill(border, (1, 0, aw - 2, ah))
        small.fill(border, (0, 1, aw, ah - 2))
        small.fill(TRACK, (1, 1, inner_w, ah - 2))
        small.fill(TRACK_DARK, (1, ah - 2, inner_w, 1))
        for row in range(ah - 2):
            small.fill(rows[min(row, len(rows) - 1)], (1, 1 + row, filled, 1))
        for col in range(SEGMENT - 1, inner_w, SEGMENT):  # dunkle Spalten zwischen den Stücken
            if col < filled:
                small.fill(shade(rows[3], 0.55), (1 + col, 1, 1, ah - 2))
        # Glanz, der über die volle Leiste läuft (nach dem Vollwerden und dann ab und zu)
        if energy >= 1.0:
            cycle = self.full_time / 0.5 if self.full_time is not None and self.full_time < 0.5 \
                else ((self.time % 3.0) - 2.4) / 0.6
            if 0 <= cycle <= 1:
                x = 1 + int(cycle * (inner_w + 6)) - 3
                for dx in range(3):
                    if 1 <= x + dx <= inner_w:
                        small.fill((255, 240, 252) if self.pink else (255, 236, 90), (x + dx, 1, 1, ah - 2))
        if warning and energy <= 0:
            small.fill((120, 0, 10), (1, 1, inner_w, ah - 2))
        image = pygame.transform.scale(small, (aw * U, ah * U))

        if filled > 0:
            strength = 0.35 + 0.15 * math.sin(self.time * 4) if energy >= 1.0 else 0.25
            if self.full_time is not None:
                strength += max(0.0, 1.0 - self.full_time) * 0.9
            add_halo(surface, pygame.Rect(rect.x + U, rect.y + U, filled * U, rect.height - 2 * U),
                     glow_color, strength, spread=12)
        surface.blit(image, rect.topleft)

    def _boss_rect(self):
        return pygame.Rect((config.WINDOW_WIDTH - self.BOSS_WIDTH) // 2, self.BOSS_Y, self.BOSS_WIDTH, 21)

    def _segment_bounds(self, index, max_health):
        """Spalten (in UI-Pixeln innerhalb der Leiste) eines Stücks"""
        inner = self.BOSS_WIDTH // U - 2
        return 1 + inner * index // max_health, 1 + inner * (index + 1) // max_health

    def _segment_rect(self, index, max_health):
        left, right = self._segment_bounds(index, max_health)
        bar = self._boss_rect()
        return pygame.Rect(bar.x + left * U, bar.y + U, (right - left) * U, bar.height - 2 * U)

    def _render_boss(self, surface):
        boss = self.boss
        if boss is None or not boss.active or boss.finished:
            return
        color, shine = boss.BAR_COLORS
        rect = self._boss_rect()
        if self.boss_shake > 0:
            amp = int(7 * self.boss_shake / 0.45)
            rect = rect.move(random.randint(-amp, amp), random.randint(-amp // 2, amp // 2))
        low = boss.health <= max(1, boss.max_health * 3 // 10)

        # Name mit Leuchten in der Farbe des Bosses
        pulse = 0.55 + 0.25 * math.sin(self.time * (8 if low else 3))
        draw_text(surface, boss.NAME, (rect.centerx, rect.y - 6), 3, color, color, pulse * 0.8,
                  anchor="midbottom")

        max_health = max(1, boss.max_health)
        aw, ah = rect.width // U, rect.height // U
        small = pygame.Surface((aw, ah), pygame.SRCALPHA)
        border = (255, 255, 255) if self.boss_flash > 0.5 else (
            (255, 0, 13) if low and int(self.time * 6) % 2 == 0 else OUTLINE)
        small.fill(border, (1, 0, aw - 2, ah))
        small.fill(border, (0, 1, aw, ah - 2))
        small.fill(TRACK, (1, 1, aw - 2, ah - 2))
        rows = (lighten(color, 0.25), color, color, color, shade(color, 0.82))
        trail_color = (255, 255, 255)  # weiße Schadensspur (schrumpft nach)
        shown = boss.health * self.boss_intro  # beim Erscheinen füllt sich die Leiste
        for i in range(max_health):
            left, right = self._segment_bounds(i, max_health)
            width = right - left - 1  # 1 Pixel Spalt
            flash = self.segment_flash.get(i)
            if flash is not None:
                small.fill((255, 255, 255) if flash < 0.12 else shade(color, 0.6), (left, 1, width, ah - 2))
            elif i < shown:
                part = min(1.0, shown - i)
                w = max(1, int(width * part))
                for row in range(ah - 2):
                    small.fill(rows[min(row, len(rows) - 1)], (left, 1 + row, w, 1))
            elif i < self.trail:
                small.fill(trail_color, (left, 1, width, ah - 2))
        image = pygame.transform.scale(small, (aw * U, ah * U))
        filled_w = int((rect.width - 2 * U) * boss.health * self.boss_intro / max_health)
        if filled_w > 0:
            strength = (0.5 + 0.4 * math.sin(self.time * 8)) if low else 0.35
            add_halo(surface, pygame.Rect(rect.x + U, rect.y + U, filled_w, rect.height - 2 * U), color,
                     strength + self.boss_flash * 0.6, spread=12)
        surface.blit(image, rect.topleft)
        if self.boss_intro < 1.0:  # Funken an der Spitze der sich füllenden Leiste
            head_x = rect.x + U + filled_w
            if random.random() < 0.6:
                self.sparks.burst((head_x, rect.centery), [shine, (255, 255, 255)], count=2, speed=(40, 140),
                                  life=(0.2, 0.4), edges=False)
