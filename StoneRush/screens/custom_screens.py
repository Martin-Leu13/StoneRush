"""
CUSTOM LEVELS - Level, die Spieler selbst bauen (wie in Geometry Dash). Gibt es ab dem geschafften
Level 10 (Titelbildschirm). Daten: community.py, Bausteine: screens/custom_ui.py.

CustomHubScreen   LEVELS: NEWEST, MOST PLAYED, MOST LIKED - CREATORS: MOST FOLLOWED, NEW CREATORS
                  (mit "JOINED 5 MINUTES AGO") - SEARCH: Level oder Creator suchen -
                  CREATE: NEW LEVEL und die eigenen Entwürfe (Editor: screens/level_maker.py)
LevelPageScreen   ein Level: Bild, Schwierigkeit, Länge, Welt, Likes, wie oft gespielt - PLAY, LIKE,
                  der Creator; eigene Level kann man löschen
CreatorScreen     ein Spieler: sein Stein mit Skin und Dash-Spur, seine Zahlen, seit wann er dabei ist,
                  FOLLOW - darunter seine Level, was er liked, wer ihm folgt und wem er folgt. Schaut Martin
                  (der Besitzer, gifts.py) zu: wem er folgt, der hat seinen Skin VEXTAIL.
                  Als ACCOUNT (Titelbildschirm, statt SKINS): man selbst, mit SKINS und PLAYER.

Alle Listen zeigen alles (die neuesten Level zuerst) - sind es mehr, als hinpassen, scrollt man runter.
Jeder Bildschirm kennt den, von dem man kam (back) - BACK führt genau dorthin zurück (an dieselbe
Stelle der Liste und zum selben Reiter).
"""
import math
import pygame
from screens.base_screen import BaseScreen
from screens.ui import (Button, Delayed, Sparks, draw_text, draw_icon, draw_new_dot, draw_popped_text, panel,
                        add_halo, fit_scale, U, COLOR_HIGHLIGHT, GLOW_GOLD)
from screens.custom_ui import (Backdrop, Keyboard, ListView, Tabs, StonePreview, PlayHost, level_picture,
                               draw_picture, draw_face, GRAY, DIM, ERROR_COLOR, GOOD_COLOR, CARD_THEME,
                               BOX_THEME, DANGER_THEME)
from screens.level_maker import LevelMakerScreen
from screens.game_screen import GameScreen
from community import Request
from screens.pixel_font import text_width as pixel_width
from world.biome import BIOMES
import community
import gifts
import skins
import config

CENTER_X = config.WINDOW_WIDTH // 2
CONFIRM_THEME = ((60, 60, 66), (52, 52, 58), (255, 126, 0), None)


def _title(surface, text, time, y=40):
    draw_text(surface, text, (CENTER_X, y), fit_scale(text, 520, 5), (255, 255, 255), GLOW_GOLD,
              0.55 + 0.2 * math.sin(time * 2.5))


class _Confirm:
    """Rückfrage mit YES / NO (z.B. Löschen)"""

    def __init__(self, question, lines, on_yes):
        self.question, self.lines, self.on_yes = question, lines, on_yes
        self.focus = 1  # erst einmal NO
        self.buttons = [Button("YES", (CENTER_X - 100, 372), size=(168, 54), scale=4),
                        Button("NO", (CENTER_X + 100, 372), size=(168, 54), scale=4)]

    def handle_event(self, event):
        """Gibt True zurück, sobald geantwortet ist"""
        if event.type == pygame.MOUSEMOTION:
            for i, button in enumerate(self.buttons):
                if button.contains(event.pos):
                    self.focus = i
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for i, button in enumerate(self.buttons):
                if button.contains(event.pos):
                    return self._answer(i == 0)
        elif event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_a, pygame.K_d, pygame.K_TAB):
                self.focus = 1 - self.focus
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                return self._answer(self.focus == 0)
            elif event.key == pygame.K_ESCAPE:
                return self._answer(False)
        return False

    def _answer(self, yes):
        if yes:
            self.on_yes()
        return True

    def update(self, delta):
        for i, button in enumerate(self.buttons):
            button.focused = i == self.focus
            button.update(delta)

    def render(self, surface):
        shade = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        shade.fill((0, 0, 0, 160))
        surface.blit(shade, (0, 0))
        box = pygame.Rect(0, 0, 600, 240)
        box.center = (CENTER_X, 300)
        add_halo(surface, box, GLOW_GOLD, 0.35, spread=16)
        surface.blit(panel(box.width, box.height, CONFIRM_THEME, depth=2), box.topleft)
        draw_text(surface, self.question, (CENTER_X, box.y + 52), fit_scale(self.question, box.width - 40, 4),
                  (255, 255, 255))
        for i, line in enumerate(self.lines):
            draw_text(surface, line, (CENTER_X, box.y + 100 + 22 * i), 2, GRAY)
        for button in self.buttons:
            button.render(surface)


class _CustomScreen(BaseScreen):
    """Gemeinsam: Hintergrund, BACK oben links, Funken, verzögerte Knöpfe, Rückfrage"""

    def __init__(self, game, back=None):
        super().__init__(game)
        self.back = back
        self.time = 0.0
        self.sparks = Sparks()
        self.delayed = Delayed()
        self.backdrop = None
        self.confirm = None
        self.mouse = (0, 0)
        self.back_button = Button("BACK", (64, 40), size=(108, 48), scale=3)

    @property
    def me(self):
        return self.game.profiles.current

    @property
    def community(self):
        return self.game.community

    def show(self):
        if self.backdrop is None:
            self.backdrop = Backdrop()

    def go_back(self):
        if self.back is not None:
            self.game.open_screen(self.back)
        else:
            self.game.show_title()

    def press(self, button, action):
        if self.delayed.busy:
            return
        button.press(self.sparks)
        self.delayed.start(action)

    def handle_event(self, event):
        if self.delayed.busy:
            return
        if self.confirm is not None:
            if self.confirm.handle_event(event):
                self.confirm = None
            return
        if event.type == pygame.MOUSEMOTION:
            self.mouse = event.pos
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and self.back_button.contains(event.pos):
            self.press(self.back_button, self.go_back)
            return
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.press(self.back_button, self.go_back)
            return
        self.handle(event)

    def handle(self, event):
        pass

    def update(self, delta):
        self.time += delta
        self.backdrop.update(delta)
        self.back_button.focused = self.back_button.contains(self.mouse)
        self.back_button.update(delta)
        if self.confirm is not None:
            self.confirm.update(delta)
        self.sparks.update(delta)
        self.delayed.update(delta)

    def render(self, surface):
        self.backdrop.render(surface)
        self.draw(surface)
        self.back_button.render(surface)
        self.sparks.render(surface)
        if self.confirm is not None:
            self.confirm.render(surface)

    def draw(self, surface):
        pass

    # (für alle Listen)
    def open_level(self, level):
        self.game.open_screen(LevelPageScreen(self.game, level["id"], back=self))

    def open_creator(self, creator):
        name = creator["name"] if isinstance(creator, dict) else creator
        self.game.open_screen(CreatorScreen(self.game, name, back=self, own=name == self.me))

    def is_done(self, level_id):
        return self.game.profiles.custom_done(level_id)


# =================================================================== Übersicht


class CustomHubScreen(_CustomScreen):
    """CUSTOM LEVELS: LEVELS (NEWEST / MOST PLAYED / MOST LIKED), CREATORS (MOST FOLLOWED / NEW CREATORS),
    SEARCH, CREATE"""

    TABS = ["LEVELS", "CREATORS", "SEARCH", "CREATE"]
    LEVELS, CREATORS, SEARCH, CREATE = range(4)
    DRAFTS_PER_PAGE = community.PAGE_SIZE
    LIST_RECT = (40, 186, 720, 396)  # die Listen unter den Reitern (zu viele Karten: runterscrollen)

    def __init__(self, game, tab=0):
        super().__init__(game, back=None)
        self.tabs = Tabs(self.TABS, center_y=100, width=176, height=42, gap=8)
        self.tabs.selected = self.TABS.index(tab) if isinstance(tab, str) else tab
        self.account_button = Button("ACCOUNT", (712, 40), size=(156, 48), scale=3)
        self.query = ""
        self.search_tabs = Tabs(["LEVELS", "CREATORS"], center_y=151, width=116, height=42, gap=6, center_x=642)
        self.search_box = pygame.Rect(40, 128, 470, 46)
        self.keyboard = None
        self.new_button = Button("NEW LEVEL", (CENTER_X, 162), size=(330, 57), scale=4)
        no_levels = "NO LEVELS YET - BE THE FIRST! (CREATE)"

        def levels(name):  # Liste von Leveln (name: Funktion des Speichers, z.B. "most_played")
            return ListView(self.LIST_RECT, "level", lambda page: getattr(self.community, name)(page),
                            self.open_level, no_levels, card_height=80, gap=6, is_done=self.is_done)

        def creators(name):
            return ListView(self.LIST_RECT, "creator", lambda page: getattr(self.community, name)(page),
                            self.open_creator, "NO CREATORS YET", card_height=80, gap=6)
        self.level_tabs = Tabs(["NEWEST", "MOST PLAYED", "MOST LIKED"], center_y=151, width=210, height=40, gap=8)
        self.newest, self.most_played, self.most_liked = levels("newest"), levels("most_played"), levels("most_liked")
        self.level_lists = [self.newest, self.most_played, self.most_liked]
        self.creator_tabs = Tabs(["MOST FOLLOWED", "NEW CREATORS"], center_y=151, width=260, height=40, gap=8)
        self.most_followed, self.new_creators = creators("most_followed"), creators("new_creators")
        self.creator_lists = [self.most_followed, self.new_creators]
        self.found = ListView(self.LIST_RECT, "level", self._search, self._open_found,
                              "TYPE A LEVEL NAME OR A CREATOR", card_height=80, gap=6, is_done=self.is_done)
        self.drafts = ListView((40, 204, 720, 352), "draft", self._load_drafts, self._open_draft,
                               "NO LEVELS YET - TAP NEW LEVEL", card_height=88, gap=8, on_delete=self._ask_delete_draft)

    def show(self):
        super().show()
        self._reload()

    def _list(self):
        tab = self.tabs.selected
        if tab == self.LEVELS:
            return self.level_lists[self.level_tabs.selected]
        if tab == self.CREATORS:
            return self.creator_lists[self.creator_tabs.selected]
        return self.found if tab == self.SEARCH else self.drafts

    def _sub_tabs(self):
        """Die kleinen Reiter unter dem gewählten großen (CREATE hat keine)"""
        return {self.LEVELS: self.level_tabs, self.CREATORS: self.creator_tabs,
                self.SEARCH: self.search_tabs}.get(self.tabs.selected)

    def _choose_sub_tab(self, sub, choice):
        sub.selected = choice
        if sub is self.search_tabs:
            self.found.kind = "level" if choice == 0 else "creator"
            self.found.reload(0)
        else:
            self._list().reload(0)

    def _reload(self):
        self._list().reload()

    # Listen
    def _search(self, page):
        if not self.query:
            return Request().finish(result=([], False))
        if self.search_tabs.selected == 0:
            return self.community.search_levels(self.query, page)
        return self.community.search_creators(self.query, page)

    def _open_found(self, item):
        if self.search_tabs.selected == 0:
            self.open_level(item)
        else:
            self.open_creator(item)

    def _load_drafts(self, page):
        drafts = self.game.profiles.drafts()
        size = self.DRAFTS_PER_PAGE
        return Request().finish(result=(drafts[page * size:(page + 1) * size], len(drafts) > (page + 1) * size))

    def _open_draft(self, draft):
        self.game.open_screen(LevelMakerScreen(self.game, draft, back=self))

    def _ask_delete_draft(self, draft):
        name = draft.get("name") or "THIS LEVEL"

        def delete():
            self.game.profiles.delete_draft(draft["id"])
            self.drafts.reload()
        self.confirm = _Confirm(f"DELETE {name}?", ["IT IS NOT PUBLISHED YET -", "IT WILL BE GONE FOREVER"], delete)

    # Eingabe
    def handle_event(self, event):
        if self.keyboard is not None:
            result = self.keyboard.handle_event(event)
            if result == "ok":
                self.query = community.clean_level_name(self.keyboard.text)
                self.keyboard = None
                self.found.empty_text = "NOTHING FOUND" if self.query else "TYPE A LEVEL NAME OR A CREATOR"
                self.found.reload(0)
            elif result == "cancel":
                self.keyboard = None
            return
        super().handle_event(event)

    def handle(self, event):
        tab = self.tabs.handle_event(event)
        if tab is not None and tab != self.tabs.selected:
            self.tabs.selected = tab
            self._reload()
            return
        sub = self._sub_tabs()
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.account_button.contains(event.pos):
                self.press(self.account_button, self.game.show_account)
                return
            if self.tabs.selected == self.SEARCH and self.search_box.collidepoint(event.pos):
                self._open_keyboard()
                return
            if sub is not None:
                choice = sub.handle_event(event)
                if choice is not None:
                    if choice != sub.selected:
                        self._choose_sub_tab(sub, choice)
                    return
            if self.tabs.selected == self.CREATE and self.new_button.contains(event.pos):
                self.press(self.new_button, lambda: self.game.open_screen(LevelMakerScreen(self.game, back=self)))
                return
        elif event.type == pygame.MOUSEMOTION and sub is not None:
            sub.handle_event(event)
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_TAB:
                self.tabs.selected = (self.tabs.selected + 1) % len(self.TABS)
                self._reload()
                return
            if event.key in (pygame.K_LEFT, pygame.K_RIGHT) and sub in (self.level_tabs, self.creator_tabs):
                step = 1 if event.key == pygame.K_RIGHT else -1  # Pfeiltasten: die kleinen Reiter
                self._choose_sub_tab(sub, (sub.selected + step) % len(sub.labels))
                return
            char = getattr(event, "unicode", "") or ""
            if self.tabs.selected == self.SEARCH and (event.key in (pygame.K_RETURN, pygame.K_KP_ENTER)
                                                      or char.isalnum()):
                self._open_keyboard(char.upper() if char.isalnum() else None)  # gleich lostippen
                return
        self._list().handle_event(event)

    def _open_keyboard(self, first=None):
        allowed = community.LEVEL_NAME_CHARS

        def only_allowed(text):
            return "".join(c for c in text.upper() if c in allowed)
        what = "LEVEL NAME" if self.search_tabs.selected == 0 else "CREATOR NAME"
        self.keyboard = Keyboard(f"SEARCH {what}", text=(self.query if first is None else first),
                                 max_length=community.LEVEL_NAME_LENGTH, char_filter=only_allowed,
                                 ok_label="SEARCH", hint="PART OF THE NAME IS ENOUGH", shade_alpha=225)

    def update(self, delta):
        super().update(delta)
        for button in (self.account_button, self.new_button):
            button.focused = button.contains(self.mouse) and self.keyboard is None
            button.update(delta)
        self._list().update(delta)
        if self.keyboard is not None:
            self.keyboard.update(delta)

    def draw(self, surface):
        _title(surface, "CUSTOM LEVELS", self.time)
        self.account_button.render(surface)
        self.tabs.render(surface)
        tab = self.tabs.selected
        if tab in (self.LEVELS, self.CREATORS):
            self._sub_tabs().render(surface)
        elif tab == self.SEARCH:
            hover = self.search_box.collidepoint(self.mouse)
            if hover:
                add_halo(surface, self.search_box, GLOW_GOLD, 0.35, spread=10)
            surface.blit(panel(self.search_box.width, self.search_box.height, BOX_THEME, depth=1),
                         self.search_box.topleft)
            draw_icon(surface, "search", (self.search_box.x + 24, self.search_box.centery), 3)
            text = self.query or "TAP TO SEARCH"
            draw_text(surface, text, (self.search_box.x + 46, self.search_box.centery - 1),
                      fit_scale(text, self.search_box.width - 60, 3), (255, 255, 255) if self.query else DIM,
                      anchor="midleft")
            self.search_tabs.render(surface)
        elif tab == self.CREATE:
            self.new_button.render(surface)
            draw_icon(surface, "plus", (self.new_button.rect.x + 34,
                                        self.new_button.rect.centery + (6 if self.new_button.pressed else 0) - 1), 4)
            worlds = community.unlocked_worlds(self.game.progress)
            if len(worlds) < len(BIOMES):
                nxt = len(worlds) + 1
                hint = f"BEAT WORLD {nxt} TO UNLOCK ITS LOOK, ENEMIES AND BOSS"
            else:
                hint = "EVERYTHING UNLOCKED - BUILD SOMETHING CRAZY!"
            draw_text(surface, hint, (CENTER_X, 578), 2, COLOR_HIGHLIGHT)
        self._list().render(surface)
        if self.keyboard is not None:
            self.keyboard.render(surface)


# ===================================================================== Ein Level


class LevelPageScreen(_CustomScreen):
    """Ein Level: Bild (schwenkt langsam durchs Level), Steckbrief, PLAY, LIKE"""

    PICTURE = pygame.Rect(40, 118, 720, 200)

    def __init__(self, game, level_id, back=None, published=False):
        super().__init__(game, back)
        self.level_id = level_id
        self.level = None
        self.error = None
        self.request = None
        self.liked = False
        self.like_request = None
        self.celebrate = 0.0 if published else None
        self.creator_button = None
        self.play_button = Button("PLAY", (CENTER_X, 478), size=(246, 69), scale=5)
        self.like_button = Button("LIKE", (156, 478), size=(204, 60), scale=4)
        self.delete_button = Button("DELETE", (644, 478), size=(204, 60), scale=4)

    def show(self):
        super().show()
        self.request = self.community.level(self.level_id)
        self.like_request = self.community.likes(self.me, self.level_id)

    @property
    def own(self):
        return self.level is not None and self.level["creator"] == self.me

    def _loaded(self):
        if self.request is not None and self.request.done:
            if self.request.error:
                self.error = self.request.error
            else:
                self.level = self.request.result
                text = f"BY {self.level['creator']}"
                scale = 3
                width = len(text) * 6 * scale + 40
                self.creator_button = Button(text, (CENTER_X, 90), size=(width, 42), scale=scale)
                if self.celebrate is not None and self.celebrate < 0.1:
                    self.sparks.burst(self.PICTURE, [GLOW_GOLD, COLOR_HIGHLIGHT, (255, 255, 255), GOOD_COLOR],
                                      count=60, speed=(120, 360))
            self.request = None
        if self.like_request is not None and self.like_request.done:
            if self.like_request.error is None:
                result = self.like_request.result
                if isinstance(result, bool):
                    self.liked = result
                elif self.level is not None:  # Antwort aufs Liken: neue Zahl der Likes
                    self.level["likes"] = result
            self.like_request = None

    def handle(self, event):
        if self.level is None:
            return
        if event.type == pygame.MOUSEMOTION:
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            pos = event.pos
            if self.play_button.contains(pos):
                self.press(self.play_button, self._play)
            elif self.like_button.contains(pos):
                self._toggle_like()
            elif self.own and self.delete_button.contains(pos):
                self.delete_button.press(self.sparks)
                self._ask_delete()
            elif self.creator_button is not None and self.creator_button.contains(pos):
                self.press(self.creator_button, lambda: self.open_creator(self.level["creator"]))
        elif event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                self.press(self.play_button, self._play)
            elif event.key == pygame.K_l:
                self._toggle_like()

    def _toggle_like(self):
        if self.like_request is not None:
            return
        self.liked = not self.liked
        self.like_button.press(self.sparks)
        if self.liked:
            self.sparks.burst(self.like_button.rect, [(255, 0, 85), (255, 120, 160), (255, 255, 255)], count=30)
        self.like_request = self.community.like(self.me, self.level_id, self.liked)

    def _ask_delete(self):
        def delete():
            request = self.community.delete_level(self.me, self.level_id)
            if request.done and request.error is None:
                self.go_back()
            else:
                self.error = request.error
        self.confirm = _Confirm(f"DELETE {self.level['name']}?",
                                ["EVERYONE LOSES IT - ALSO ITS LIKES.", "IT IS GONE FOREVER."], delete)

    def _play(self):
        level = self.level
        title = level["name"]

        def ended(won):
            if won:
                self.game.profiles.mark_custom_done(level["id"])
                self.celebrate = None
            self.game.open_screen(self)
        host = PlayHost(self.game, ended)
        screen = GameScreen(host, 1, layout=community.layout_from(level), title=title)
        host.screen = screen
        self.community.played(level["id"])
        self.game.change_screen(screen)

    def update(self, delta):
        super().update(delta)
        self._loaded()
        for button in (self.play_button, self.like_button, self.delete_button, self.creator_button):
            if button is not None:
                button.focused = button.contains(self.mouse) and self.confirm is None
                button.update(delta)
        if self.celebrate is not None:
            self.celebrate += delta
            if self.celebrate > 3.5:
                self.celebrate = None

    def draw(self, surface):
        if self.level is None:
            text = self.error or "LOADING" + "." * (1 + int(self.time * 3) % 3)
            draw_text(surface, text, (CENTER_X, 300), 3, ERROR_COLOR if self.error else GRAY)
            return
        level = self.level
        draw_text(surface, level["name"], (CENTER_X, 46), fit_scale(level["name"], 520, 5), COLOR_HIGHLIGHT,
                  GLOW_GOLD, 0.5 + 0.2 * math.sin(self.time * 2.5))
        self.creator_button.render(surface)

        # Bild: schwenkt langsam von links nach rechts und zurück
        picture = level_picture(level["layout"], 10, key=level["id"])
        rect = self.PICTURE
        add_halo(surface, rect, GLOW_GOLD, 0.3, spread=14)
        span = max(0, picture.get_width() - rect.width)
        t = (math.sin(self.time * 0.25 - math.pi / 2) + 1) / 2
        draw_picture(surface, picture, rect, t * span)
        if self.is_done(level["id"]):
            badge = pygame.Rect(rect.right - 168, rect.y + 8, 160, 34)
            surface.blit(panel(badge.width, badge.height, "done", depth=1), badge.topleft)
            draw_icon(surface, "check", (badge.x + 20, badge.centery), 2)
            draw_text(surface, "COMPLETED", (badge.x + 88, badge.centery - 1), 2, (255, 255, 255))

        # Steckbrief: 5 Kacheln
        diff = level.get("difficulty", "EASY")
        biome = BIOMES[community.biome_index_of(level.get("biome"))]
        tiles = [("DIFFICULTY", diff, community.difficulty_color(diff)),
                 ("LENGTH", community.length_name(level["width"]), (255, 255, 255)),
                 ("WORLD", biome["name"], (255, 255, 255)),
                 ("LIKES", str(level.get("likes", 0)), (255, 255, 255)),
                 ("PLAYS", str(level.get("plays", 0)), (255, 255, 255))]
        for i, (label, value, color) in enumerate(tiles):
            tile = pygame.Rect(40 + i * 146, 334, 136, 86)
            surface.blit(panel(tile.width, tile.height, CARD_THEME, depth=2), tile.topleft)
            draw_text(surface, label, (tile.centerx, tile.y + 16), 2, DIM)
            if label == "DIFFICULTY":
                draw_face(surface, diff, (tile.centerx, tile.y + 44), 3)
                draw_text(surface, value, (tile.centerx, tile.bottom - 14), 2, color)
            elif label == "LENGTH":
                draw_text(surface, value, (tile.centerx, tile.y + 44), 3, color)
                draw_text(surface, f"{level['width']} BLOCKS", (tile.centerx, tile.bottom - 14), 2, GRAY)
            elif label == "WORLD":
                draw_text(surface, value, (tile.centerx, tile.y + 50), fit_scale(value, tile.width - 12, 3), color)
            else:
                name = "heart" if label == "LIKES" else "play"
                colors = None if label == "LIKES" else {"w": (120, 200, 255)}
                draw_icon(surface, name, (tile.centerx - 30, tile.y + 52), 4, colors=colors)
                draw_text(surface, value, (tile.centerx + 14, tile.y + 52), fit_scale(value, 70, 4), color)

        self.play_button.render(surface)
        self.like_button.text = "LIKED" if self.liked else "LIKE"
        self.like_button.render(surface)
        heart_y = self.like_button.rect.centery + (6 if self.like_button.pressed else 0) - 1
        draw_icon(surface, "heart", (self.like_button.rect.x + 30, heart_y), 3,
                  colors=None if self.liked else {"r": (90, 90, 96), "h": (160, 160, 170), "d": (60, 60, 66)})
        if self.own:
            surface.blit(panel(self.delete_button.rect.width, self.delete_button.rect.height, DANGER_THEME,
                               self.delete_button.pressed), self.delete_button.rect.topleft)
            body = self.delete_button.rect.move(0, 6 if self.delete_button.pressed else 0)
            draw_text(surface, "DELETE", (body.centerx, body.centery - 1), 4, (255, 255, 255))
        draw_text(surface, "PLAYING DOES NOT CHANGE YOUR NORMAL PROGRESS", (CENTER_X, 578), 2, DIM)
        if self.celebrate is not None:
            draw_popped_text(surface, "PUBLISHED!", (CENTER_X, self.PICTURE.centery), 7, COLOR_HIGHLIGHT, GLOW_GOLD,
                             self.celebrate)


# ======================================================================= Creator


class CreatorScreen(_CustomScreen):
    """Ein Spieler (own=True: ACCOUNT - man selbst)"""

    PER_PAGE = community.PAGE_SIZE

    def __init__(self, game, name, back=None, own=False):
        super().__init__(game, back)
        self.name = name
        self.own = own
        self.info = None
        self.error = None
        self.request = None
        self.following = False
        self.follow_request = None
        self.preview = StonePreview((40, 84, 240, 132))
        self.preview_look = None
        labels = (["MY LEVELS", "LIKED", "FOLLOWING", "FOLLOWERS"] if own
                  else ["LEVELS", "LIKED", "FOLLOWERS", "FOLLOWING"])
        self.tabs = Tabs(labels, center_y=268, width=176, height=40, gap=6)
        loaders = {"LEVELS": self._levels, "MY LEVELS": self._levels, "LIKED": self._liked,
                   "FOLLOWERS": self._followers, "FOLLOWING": self._following}
        self.lists = []
        for label in labels:
            kind = "creator" if label.startswith("FOLLOW") else "level"
            empty = {"LEVELS": "NO LEVELS YET", "MY LEVELS": "NO LEVELS YET - CUSTOM LEVELS > CREATE",
                     "LIKED": "NO LIKED LEVELS YET", "FOLLOWERS": "NO FOLLOWERS YET",
                     "FOLLOWING": "NOT FOLLOWING ANYONE YET"}[label]
            on_click = self.open_creator if kind == "creator" else self.open_level
            self.lists.append(ListView((40, 296, 720, 288), kind, loaders[label], on_click, empty, card_height=80,
                                       gap=6, is_done=self.is_done))
        if own:
            self.skins_button = Button("SKINS", (396, 222), size=(186, 48), scale=4)
            self.player_button = Button("PLAYER", (594, 222), size=(186, 48), scale=4)
            self.action_buttons = [self.skins_button, self.player_button]
        else:
            self.follow_button = Button("FOLLOW", (420, 222), size=(240, 48), scale=4)
            self.action_buttons = [self.follow_button]

    @property
    def unlocked(self):
        return not self.own or community.custom_unlocked(self.game.progress)

    def _levels(self, page):
        return self.community.levels_by(self.name, page, self.PER_PAGE)

    def _liked(self, page):
        return self.community.liked_by(self.name, page, self.PER_PAGE)

    def _followers(self, page):
        return self.community.followers(self.name, page, self.PER_PAGE)

    def _following(self, page):
        return self.community.following(self.name, page, self.PER_PAGE)

    def show(self):
        super().show()
        if self.own:
            self.game.register_player()  # (Skin und Dash-Spur vielleicht gerade geändert)
        self.request = self.community.creator(self.name)
        if not self.own:
            self.follow_request = self.community.follows(self.me, self.name)
        if self.unlocked:
            self.lists[self.tabs.selected].reload()

    def handle(self, event):
        if self.unlocked:
            tab = self.tabs.handle_event(event)
            if tab is not None and tab != self.tabs.selected:
                self.tabs.selected = tab
                self.lists[tab].reload()
                return
            if event.type == pygame.KEYDOWN and event.key == pygame.K_TAB:
                self.tabs.selected = (self.tabs.selected + 1) % len(self.lists)
                self.lists[self.tabs.selected].reload()
                return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.own:
                if self.skins_button.contains(event.pos):
                    self.press(self.skins_button, lambda: self.game.show_skins(back=self))
                    return
                if self.player_button.contains(event.pos):
                    self.press(self.player_button, self.game.show_profiles)
                    return
            elif self.follow_button.contains(event.pos) and self.info is not None:
                self._toggle_follow()
                return
        if self.unlocked:
            self.lists[self.tabs.selected].handle_event(event)

    def _gives_skin(self):
        """Martin schaut sich einen anderen an: Folgen gibt ihm VEXTAIL"""
        return not self.own and gifts.is_owner(self.game.progress)

    def _toggle_follow(self):
        if self.follow_request is not None:
            return
        self.following = not self.following
        self.follow_button.press(self.sparks)
        if self.following:
            colors = ([*skins.GIFT_COLORS, (255, 255, 255)] if self._gives_skin() else
                      [GLOW_GOLD, COLOR_HIGHLIGHT, (255, 255, 255)])
            self.sparks.burst(self.follow_button.rect, colors, count=30)
        self.info["followers"] = max(0, self.info["followers"] + (1 if self.following else -1))
        self.follow_request = self.community.follow(self.me, self.name, self.following)

    def update(self, delta):
        super().update(delta)
        if self.request is not None and self.request.done:
            if self.request.error:
                self.error = self.request.error
            else:
                self.info = self.request.result
                look = (self.info.get("skin"), self.info.get("trail"))
                if look != self.preview_look:
                    self.preview.set_look(*look)
                    self.preview_look = look
            self.request = None
        if self.follow_request is not None and self.follow_request.done:
            if self.follow_request.error is None:
                self.following = bool(self.follow_request.result)
            self.follow_request = None
        self.preview.update(delta)
        for button in self.action_buttons:
            button.focused = button.contains(self.mouse) and self.confirm is None
            button.update(delta)
        if not self.own:
            text = "FOLLOWING" if self.following else "FOLLOW"
            self.follow_button.text = text
            self.follow_button.scale = fit_scale(text, self.follow_button.rect.width - (64 if self.following else 24), 4)
        if self.unlocked:
            self.lists[self.tabs.selected].update(delta)

    def draw(self, surface):
        _title(surface, "ACCOUNT" if self.own else "CREATOR", self.time)
        if self.info is None:
            text = self.error or "LOADING" + "." * (1 + int(self.time * 3) % 3)
            draw_text(surface, text, (CENTER_X, 300), 3, ERROR_COLOR if self.error else GRAY)
            return
        self.preview.render(surface)
        skin = skins.find(skins.SKINS, self.info.get("skin"))["name"]
        trail = skins.find(skins.TRAILS, self.info.get("trail"))["name"]
        draw_text(surface, f"{skin} + {trail}", (self.preview.rect.centerx, 236), 2, GRAY)

        # seit wann er dabei ist (rechts neben dem Namen): "JOINED" / "3 DAYS AGO"
        joined = community.time_ago(self.info.get("joined"))
        name_width = 460
        if joined:
            draw_text(surface, "JOINED", (760, 86), 2, DIM, anchor="midright")
            draw_text(surface, joined, (760, 106), 2, (255, 255, 255), anchor="midright")
            name_width = 760 - 300 - 16 - max(pixel_width(joined, 2), pixel_width("JOINED", 2))
        draw_text(surface, self.name, (300, 96), fit_scale(self.name, name_width, 5), COLOR_HIGHLIGHT,
                  anchor="midleft")
        stats = [("LEVELS", self.info.get("levels", 0)), ("LIKES", self.info.get("likes", 0)),
                 ("FOLLOWERS", self.info.get("followers", 0)), ("FOLLOWING", self.info.get("following", 0))]
        for i, (label, value) in enumerate(stats):
            tile = pygame.Rect(300 + i * 118, 124, 112, 60)
            surface.blit(panel(tile.width, tile.height, CARD_THEME, depth=1), tile.topleft)
            draw_text(surface, str(value), (tile.centerx, tile.y + 22), fit_scale(str(value), 90, 4), (255, 255, 255))
            draw_text(surface, label, (tile.centerx, tile.bottom - 13), fit_scale(label, 108, 2), DIM)
        for button in self.action_buttons:
            button.render(surface)
        if self.own and skins.new_keys(self.game.progress):  # NEU im Skin-Menü: roter Punkt an SKINS
            button = self.skins_button
            draw_new_dot(surface, (button.rect.right - 4, button.rect.top + 4 + (6 if button.pressed else 0)),
                         self.time)
        if not self.own and self.following:
            body_y = self.follow_button.rect.centery + (6 if self.follow_button.pressed else 0) - 1
            draw_icon(surface, "check", (self.follow_button.rect.x + 26, body_y), 2)
        if self._gives_skin():
            # neben FOLLOW: hat er VEXTAIL schon - oder bekommt er ihn mit FOLLOW?
            lines = (("HAS YOUR", "VEXTAIL SKIN") if self.following else ("FOLLOW = GIVES", "YOUR VEXTAIL SKIN"))
            color = skins.GIFT_COLORS[0] if self.following else DIM
            x = self.follow_button.rect.right + 16
            for i, line in enumerate(lines):
                draw_text(surface, line, (x, self.follow_button.rect.centery - 10 + 20 * i),
                          fit_scale(line, 760 - x, 2), color, anchor="midleft")

        if self.unlocked:
            self.tabs.render(surface)
            self.lists[self.tabs.selected].render(surface)
        else:
            box = pygame.Rect(40, 300, 720, 200)
            surface.blit(panel(box.width, box.height, CARD_THEME, depth=2), box.topleft)
            draw_icon(surface, "lock", (CENTER_X, box.y + 56), 5)
            draw_text(surface, "CUSTOM LEVELS", (CENTER_X, box.y + 112), 4, COLOR_HIGHLIGHT)
            draw_text(surface, f"BEAT LEVEL {community.UNLOCK_LEVEL} TO BUILD, PLAY AND LIKE LEVELS OF OTHERS",
                      (CENTER_X, box.y + 156), 2, (255, 255, 255))
