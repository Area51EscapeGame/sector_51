"""
Zustände, die über dem Spiel liegen (Overlays):
    PauseState      – Pausenmenü (Weiter, Speichern, Lautstärke, Steuerung, Hauptmenü)
    InventoryState  – Inventar ansehen und Items kombinieren
    JournalState    – Notizbuch: gefundene Hinweise und Geheimakten (zwei Reiter)
    DocumentState   – Zettel, Zeitung oder Akte lesen
    PuzzleState     – Rätselansicht (Tastenfeld, Funkgerät, Kabel, Glyphen)
    ChoiceState     – Entscheidung zwischen mehreren Möglichkeiten (z. B. das Ende)
"""
import re

import pygame

import assets_gen
import audio
import conditions
import dossiers
from assets_decor import draw_glyph
from items import get_item
from savegame import format_time, save_game
from settings import (COLOR_ACCENT, COLOR_ALIEN, COLOR_GOLD, COLOR_GOOD, COLOR_TEXT,
                      COLOR_TEXT_DIM, HEIGHT, KEYS_CONFIRM, KEYS_DOWN, KEYS_INVENTORY,
                      KEYS_JOURNAL, KEYS_PAUSE, KEYS_UP, WIDTH)
from states.base import State, dim_screen
from ui.pixel_font import LETTER_SPACING, LINE_HEIGHT, draw_text, text_width, wrap
from ui.widgets import draw_controls, draw_panel, draw_slot


class PauseState(State):
    """Pausenmenü mit Lautstärkereglern (Links/Rechts)."""

    is_overlay = True
    OPTIONS = ["Weiter", "Speichern", "Musik", "Effekte", "Steuerung", "Hauptmenü"]
    VOLUME_KIND = {"Musik": "music", "Effekte": "sfx"}

    def __init__(self, game):
        super().__init__(game)
        self.index = 0
        self.show_controls = False
        self.message = ""

    def handle_event(self, event):
        if event.type != pygame.KEYDOWN:
            return
        if self.show_controls:
            if event.key in KEYS_CONFIRM or event.key in KEYS_PAUSE:
                self.show_controls = False
            return
        option = self.OPTIONS[self.index]
        if event.key in KEYS_PAUSE:
            self.game.pop_state()
        elif event.key in KEYS_UP:
            self.index = (self.index - 1) % len(self.OPTIONS)
            audio.play("menu_move")
        elif event.key in KEYS_DOWN:
            self.index = (self.index + 1) % len(self.OPTIONS)
            audio.play("menu_move")
        elif option in self.VOLUME_KIND and event.key in (pygame.K_LEFT, pygame.K_a,
                                                          pygame.K_RIGHT, pygame.K_d):
            step = 0.1 if event.key in (pygame.K_RIGHT, pygame.K_d) else -0.1
            self._change_volume(self.VOLUME_KIND[option], step)
        elif event.key in KEYS_CONFIRM:
            audio.play("menu_select")
            self.select(option)

    def _change_volume(self, kind, step):
        manager = audio.manager
        current = manager.music_volume if kind == "music" else manager.sfx_volume
        manager.set_volume(kind, round(current + step, 1))
        audio.play("menu_move")
        self.game.save_options()

    def select(self, option):
        if option == "Weiter":
            self.game.pop_state()
        elif option == "Speichern":
            ok = save_game(self.game.data)
            self.message = "Spiel gespeichert!" if ok else "Speichern fehlgeschlagen!"
        elif option == "Steuerung":
            self.show_controls = True
        elif option == "Hauptmenü":
            from states.menu import MenuState
            self.game.change_state(MenuState(self.game))

    def draw(self, surface):
        dim_screen(surface)
        if self.show_controls:
            draw_controls(surface, (40, 30, WIDTH - 80, 170))
            return
        panel = pygame.Rect(WIDTH // 2 - 80, 36, 160, 150)
        draw_panel(surface, panel)
        draw_text(surface, "PAUSE", panel.centerx, panel.y + 8, COLOR_ACCENT, align="center")
        y = panel.y + 28
        for i, option in enumerate(self.OPTIONS):
            selected = i == self.index
            color = COLOR_GOLD if selected else COLOR_TEXT
            if option in self.VOLUME_KIND:
                self._draw_volume(surface, option, panel, y, color, selected)
            else:
                text = f"> {option} <" if selected else option
                draw_text(surface, text, panel.centerx, y, color, align="center")
            y += 16
        if self.message:
            draw_text(surface, self.message, panel.centerx, panel.bottom - 14, COLOR_GOOD,
                      align="center")
        muted = "  (stumm - M drücken)" if audio.manager.muted else ""
        draw_text(surface, "Fortschritt wird an Checkpoints automatisch gespeichert." + muted,
                  WIDTH // 2, 196, COLOR_TEXT_DIM, align="center")
        data = self.game.data
        draw_text(surface, f"Spielzeit {format_time(data.play_time)}   Erwischt {data.caught}x   "
                  f"Geheimakten {dossiers.found_count(data)}/{dossiers.total()}",
                  WIDTH // 2, 210, COLOR_GOLD, align="center")

    def _draw_volume(self, surface, option, panel, y, color, selected):
        """Zeile wie "Musik  ■■■■■□□□□□" (Links/Rechts ändert den Wert)."""
        manager = audio.manager
        value = manager.music_volume if option == "Musik" else manager.sfx_volume
        draw_text(surface, ("> " if selected else "") + option, panel.x + 14, y, color)
        for i in range(10):
            filled = i < round(value * 10)
            rect = (panel.x + 82 + i * 6, y + 1, 4, 7)
            pygame.draw.rect(surface, color if filled else (60, 50, 56), rect)


class InventoryState(State):
    """Inventar: Items ansehen und zwei Items miteinander kombinieren."""

    is_overlay = True
    COLUMNS = 6
    SLOT = 28

    def __init__(self, game):
        super().__init__(game)
        self.index = 0
        self.marked = None    # ID des ersten Items beim Kombinieren
        self.message = ""

    @property
    def items(self):
        return self.game.data.inventory.items

    def handle_event(self, event):
        if event.type != pygame.KEYDOWN:
            return
        if event.key in KEYS_PAUSE or event.key in KEYS_INVENTORY:
            self.game.pop_state()
            return
        if event.key in KEYS_JOURNAL:      # direkt ins Journal wechseln
            self.game.pop_state()
            self.game.push_state(JournalState(self.game))
            return
        if not self.items:
            return
        moves = {pygame.K_LEFT: -1, pygame.K_a: -1, pygame.K_RIGHT: 1, pygame.K_d: 1,
                 pygame.K_UP: -self.COLUMNS, pygame.K_w: -self.COLUMNS,
                 pygame.K_DOWN: self.COLUMNS, pygame.K_s: self.COLUMNS}
        if event.key in moves:
            self.index = (self.index + moves[event.key]) % len(self.items)
            audio.play("menu_move")
        elif event.key in KEYS_CONFIRM:
            self.select()

    def select(self):
        """Erstes Item merken, beim zweiten Item kombinieren."""
        inventory = self.game.data.inventory
        item_id = self.items[self.index]
        if self.marked is None:
            self.marked = item_id
            self.message = f"Womit soll '{get_item(item_id).name}' kombiniert werden?"
            audio.play("interact")
        elif self.marked == item_id:
            self.marked = None
            self.message = ""
        else:
            result = inventory.combine(self.marked, item_id)
            if result:
                self.message = f"Kombiniert: {get_item(result).name}!"
                self.index = inventory.items.index(result)
                audio.play("solved")
            else:
                self.message = "Das lässt sich nicht kombinieren."
                audio.play("wrong")
            self.marked = None

    def draw(self, surface):
        dim_screen(surface, 170)
        panel = pygame.Rect(WIDTH // 2 - 110, 30, 220, 172)
        draw_panel(surface, panel)
        draw_text(surface, "INVENTAR", panel.centerx, panel.y + 7, COLOR_ACCENT, align="center")
        draw_text(surface, "[J] Journal", panel.right - 8, panel.y + 7, COLOR_ALIEN,
                  align="right")

        start_x = panel.centerx - self.COLUMNS * (self.SLOT + 4) // 2 + 2
        for i in range(12):
            x = start_x + (i % self.COLUMNS) * (self.SLOT + 4)
            y = panel.y + 22 + (i // self.COLUMNS) * (self.SLOT + 4)
            icon, selected, marked = None, False, False
            if i < len(self.items):
                item = get_item(self.items[i])
                icon = assets_gen.make_item_icon(item.icon, scale=2)
                selected = i == self.index
                marked = item.id == self.marked
            draw_slot(surface, x, y, self.SLOT, icon, selected, marked)

        text_y = panel.y + 92
        if self.items:
            item = get_item(self.items[min(self.index, len(self.items) - 1)])
            draw_text(surface, item.name, panel.x + 10, text_y, COLOR_GOLD)
            for line in wrap(item.description, panel.width - 20)[:3]:
                text_y += LINE_HEIGHT
                draw_text(surface, line, panel.x + 10, text_y, COLOR_TEXT)
        else:
            draw_text(surface, "Deine Taschen sind leer.", panel.x + 10, text_y, COLOR_TEXT_DIM)
        if self.message:
            for i, line in enumerate(wrap(self.message, panel.width - 20)[:2]):
                draw_text(surface, line, panel.x + 10, panel.bottom - 38 + i * LINE_HEIGHT,
                          COLOR_ACCENT)
        draw_text(surface, "E: kombinieren   I / ESC: schließen", panel.centerx,
                  panel.bottom - 13, COLOR_TEXT_DIM, align="center")


class JournalState(State):
    """Notizbuch mit zwei Reitern (Links/Rechts wechselt):

    Hinweise     – alle gefundenen Hinweise werden automatisch notiert, so muss
                   man sich Codes nicht merken. Hoch/Runter blättert.
    Geheimakten  – Liste aller Akten des Spiels. Gefundene kann man mit E noch
                   einmal lesen, fehlende erscheinen als "???".
    """

    is_overlay = True
    PAPER = (222, 214, 190)
    INK = (40, 36, 70)
    VISIBLE_LINES = 13
    TABS = ["Hinweise", "Geheimakten"]

    def __init__(self, game, tab=0):
        super().__init__(game)
        self.tab = tab
        self.lines = self._build_lines()
        self.scroll = max(0, len(self.lines) - self.VISIBLE_LINES)   # Neueste unten
        self.cursor = 0                                              # Auswahl bei Akten

    def _build_lines(self):
        """Alle Hinweise als Liste von (Text, ist_Überschrift)."""
        lines = []
        for entry in self.game.data.journal:
            lines.append((f"Ebene {entry.get('level', '?')}: {entry['title']}", True))
            for line in wrap(entry["text"], 250):
                lines.append((line, False))
            lines.append(("", False))
        return lines

    def _secrets(self):
        """Alle Akten mit der Info, ob sie gefunden wurden."""
        data = self.game.data
        return [(secret, data.has_flag(dossiers.flag_for(secret["id"])))
                for secret in dossiers.all_secrets()]

    def handle_event(self, event):
        if event.type != pygame.KEYDOWN:
            return
        if event.key in KEYS_PAUSE or event.key in KEYS_JOURNAL:
            self.game.pop_state()
        elif event.key in (pygame.K_LEFT, pygame.K_a, pygame.K_RIGHT, pygame.K_d):
            self.tab = 1 - self.tab
            audio.play("menu_move")
        elif self.tab == 0:
            self._handle_notes(event)
        else:
            self._handle_secrets(event)

    def _handle_notes(self, event):
        if event.key == pygame.K_e:
            self.game.pop_state()
        elif event.key in KEYS_UP:
            self.scroll = max(0, self.scroll - 1)
        elif event.key in KEYS_DOWN:
            self.scroll = min(max(0, len(self.lines) - self.VISIBLE_LINES), self.scroll + 1)

    def _handle_secrets(self, event):
        secrets = self._secrets()
        if event.key in KEYS_UP:
            self.cursor = (self.cursor - 1) % len(secrets)
            audio.play("menu_move")
        elif event.key in KEYS_DOWN:
            self.cursor = (self.cursor + 1) % len(secrets)
            audio.play("menu_move")
        elif event.key in KEYS_CONFIRM:
            secret, found = secrets[self.cursor]
            if found:
                audio.play("inventory")
                self.game.push_state(DocumentState(self.game, "GEHEIMAKTE: " + secret["title"],
                                                   secret["body"]))
            else:
                audio.play("wrong")

    def draw(self, surface):
        dim_screen(surface, 170)
        page = pygame.Rect(WIDTH // 2 - 140, 14, 280, HEIGHT - 28)
        pygame.draw.rect(surface, self.PAPER, page)
        pygame.draw.rect(surface, (120, 90, 70), page, 2)
        pygame.draw.line(surface, (200, 120, 120), (page.x + 18, page.y), (page.x + 18,
                                                                           page.bottom - 1))
        self._draw_tabs(surface, page)
        if self.tab == 0:
            self._draw_notes(surface, page)
            hint = "Hoch/Runter: blättern   Links/Rechts: Reiter"
        else:
            self._draw_secrets(surface, page)
            hint = "E: lesen   Links/Rechts: Reiter   J: zu"
        draw_text(surface, hint, page.centerx, page.bottom - 13, (110, 96, 80), shadow=None,
                  align="center")

    def _draw_tabs(self, surface, page):
        found = dossiers.found_count(self.game.data)
        labels = ["HINWEISE", f"GEHEIMAKTEN {found}/{dossiers.total()}"]
        x = page.x + 26
        for i, label in enumerate(labels):
            width = text_width(label) + 10
            active = i == self.tab
            tab = pygame.Rect(x, page.y + 4, width, 13)
            if active:
                pygame.draw.rect(surface, (200, 186, 150), tab)
            pygame.draw.rect(surface, (120, 90, 70), tab, 1)
            draw_text(surface, label, tab.x + 5, tab.y + 3, (140, 40, 30) if active else
                      (130, 116, 96), shadow=None)
            x += width + 4

    def _draw_notes(self, surface, page):
        y = page.y + 24
        for i in range(self.VISIBLE_LINES):
            pygame.draw.line(surface, (190, 196, 214), (page.x + 4, y + 10), (page.right - 5,
                                                                              y + 10))
            index = self.scroll + i
            if index < len(self.lines):
                text, heading = self.lines[index]
                draw_text(surface, text, page.x + 24, y + 1, (150, 40, 30) if heading else
                          self.INK, shadow=None)
            y += LINE_HEIGHT + 1
        if not self.lines:
            draw_text(surface, "Noch keine Hinweise gefunden.", page.centerx, page.y + 60,
                      self.INK, shadow=None, align="center")

    def _draw_secrets(self, surface, page):
        y = page.y + 26
        for i, (secret, found) in enumerate(self._secrets()):
            selected = i == self.cursor
            if selected:
                surface.fill((200, 186, 150), (page.x + 20, y - 2, page.width - 26, 12))
            title = secret["title"] if found else "???"
            color = (150, 40, 30) if found else (150, 140, 120)
            draw_text(surface, f"Ebene {secret['level']}:", page.x + 24, y, (110, 96, 80),
                      shadow=None)
            draw_text(surface, title, page.x + 74, y, color, shadow=None)
            if found:   # kleiner roter Stempel
                surface.fill((176, 42, 38), (page.right - 16, y + 1, 6, 6))
            y += 13


class DocumentState(State):
    """Zeigt ein Dokument auf "Papier" an.

    Text in geschweiften Klammern wird geschwärzt dargestellt:
        "Code: {GEHEIM}"  -> "Code: ██████"
    Alien-Glyphen kann man mit [g:name] einbauen:
        "6 = [g:spirale]" -> "6 = " + Bild der Spirale
    """

    is_overlay = True
    PAPER = (214, 202, 172)
    INK = (46, 34, 28)
    TOKEN = re.compile(r"(\{[^}]*\}|\[g:[a-z]+\])")
    VISIBLE_LINES = 15   # mehr passt nicht aufs Blatt -> dann mit Hoch/Runter scrollen

    def __init__(self, game, title, body, on_close=None):
        super().__init__(game)
        self.title = title
        self.body = body
        self.on_close = on_close
        self.lines = wrap(body, 256)
        self.scroll = 0

    @property
    def max_scroll(self):
        return max(0, len(self.lines) - self.VISIBLE_LINES)

    def handle_event(self, event):
        if event.type != pygame.KEYDOWN:
            return
        if event.key in KEYS_UP:
            self.scroll = max(0, self.scroll - 1)
        elif event.key in KEYS_DOWN:
            self.scroll = min(self.max_scroll, self.scroll + 1)
        elif event.key in KEYS_CONFIRM or event.key in KEYS_PAUSE:
            self.game.pop_state()
            if self.on_close:
                self.on_close()

    def _draw_line(self, surface, line, x, y):
        """Zeichnet eine Zeile: geschwärzte Stellen als Balken, Glyphen als Bild."""
        for part in self.TOKEN.split(line):
            if not part:
                continue
            if part.startswith("{") and part.endswith("}"):
                width = text_width(part[1:-1])
                surface.fill((16, 12, 12), (x, y - 1, width, 9))
            elif part.startswith("[g:"):
                draw_glyph(surface, part[3:-1], x, y - 1, 9, (90, 40, 130))
                width = 10
            else:
                width = draw_text(surface, part, x, y, self.INK, shadow=None)
                if part.endswith(" "):
                    width = text_width(part)
            x += width + LETTER_SPACING

    def draw(self, surface):
        dim_screen(surface, 170)
        paper = pygame.Rect(WIDTH // 2 - 140, 14, 280, HEIGHT - 28)
        pygame.draw.rect(surface, self.PAPER, paper)
        pygame.draw.rect(surface, (150, 136, 110), paper, 1)
        pygame.draw.polygon(surface, (180, 166, 138), [(paper.right - 12, paper.y),
                                                       (paper.right - 1, paper.y + 11),
                                                       (paper.right - 12, paper.y + 11)])
        draw_text(surface, self.title, paper.centerx, paper.y + 8, (140, 40, 30), shadow=None,
                  align="center")
        pygame.draw.line(surface, (160, 120, 100), (paper.x + 12, paper.y + 20),
                         (paper.right - 12, paper.y + 20))
        y = paper.y + 28
        for line in self.lines[self.scroll:self.scroll + self.VISIBLE_LINES]:
            self._draw_line(surface, line, paper.x + 12, y)
            y += LINE_HEIGHT
        hint = "E / ESC: weglegen"
        if self.max_scroll:   # Text ist länger als das Blatt
            hint = "Hoch/Runter: scrollen   " + hint
            if self.scroll > 0:
                draw_text(surface, "^", paper.right - 10, paper.y + 26, (140, 40, 30),
                          shadow=None)
            if self.scroll < self.max_scroll:
                draw_text(surface, "v", paper.right - 10, paper.bottom - 26, (140, 40, 30),
                          shadow=None)
        draw_text(surface, hint, paper.centerx, paper.bottom - 13, (120, 104, 84),
                  shadow=None, align="center")


class PuzzleState(State):
    """Rätselansicht: zeigt ein Puzzle-Objekt an und meldet, wenn es gelöst ist."""

    is_overlay = True

    def __init__(self, game, puzzle, on_solved):
        super().__init__(game)
        self.puzzle = puzzle
        self.on_solved = on_solved
        self.time = 0.0

    def enter(self):
        pygame.key.set_repeat(260, 60)   # Pfeiltasten gedrückt halten = schnell drehen

    def exit(self):
        pygame.key.set_repeat()

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key in KEYS_PAUSE and not self.puzzle.solved:
            self.game.pop_state()
            return
        self.puzzle.handle_event(event)

    def update(self, dt):
        self.time += dt
        self.puzzle.update(dt)
        if self.puzzle.finished:
            self.game.pop_state()
            self.on_solved()

    def draw(self, surface):
        dim_screen(surface, 170)
        self.puzzle.draw(surface, self.time)


class ChoiceState(State):
    """Eine Entscheidung: Liste von Möglichkeiten, eine davon wählen.

    choices: Liste von dicts mit
        "id"          – wird an on_choose übergeben
        "text"        – kurzer Name der Möglichkeit
        "description" – eine Zeile Erklärung
        "requires"    – optional: Bedingung (siehe conditions.py). Ist sie nicht
                        erfüllt, steht dort "???" und "locked_text".
    Mit ESC kann man die Entscheidung noch aufschieben.
    """

    is_overlay = True

    def __init__(self, game, title, choices, on_choose):
        super().__init__(game)
        self.title = title
        self.choices = choices
        self.on_choose = on_choose
        self.index = 0
        self.time = 0.0

    def available(self, choice):
        return conditions.check(choice.get("requires"), self.game.data)

    def handle_event(self, event):
        if event.type != pygame.KEYDOWN:
            return
        if event.key in KEYS_PAUSE:
            self.game.pop_state()
        elif event.key in KEYS_UP:
            self.index = (self.index - 1) % len(self.choices)
            audio.play("menu_move")
        elif event.key in KEYS_DOWN:
            self.index = (self.index + 1) % len(self.choices)
            audio.play("menu_move")
        elif event.key in KEYS_CONFIRM:
            choice = self.choices[self.index]
            if not self.available(choice):
                audio.play("wrong")
                return
            audio.play("menu_select")
            self.game.pop_state()
            self.on_choose(choice)

    def update(self, dt):
        self.time += dt

    def draw(self, surface):
        dim_screen(surface, 185)
        panel = pygame.Rect(24, 22, WIDTH - 48, HEIGHT - 44)
        draw_panel(surface, panel, alpha=240, border=(110, 60, 150))
        draw_text(surface, self.title, panel.centerx, panel.y + 9, COLOR_ALIEN, scale=1,
                  align="center")
        y = panel.y + 28
        for i, choice in enumerate(self.choices):
            selected = i == self.index
            open_ = self.available(choice)
            name = choice["text"] if open_ else "???"
            info = choice.get("description", "") if open_ else choice.get("locked_text", "")
            color = COLOR_GOLD if selected else (COLOR_TEXT if open_ else COLOR_TEXT_DIM)
            if selected:
                surface.fill((40, 24, 50), (panel.x + 6, y - 3, panel.width - 12, 35))
                draw_text(surface, ">", panel.x + 10, y, COLOR_GOLD)
            draw_text(surface, name, panel.x + 20, y, color)
            line_y = y + 12
            for line in wrap(info, panel.width - 40)[:2]:
                draw_text(surface, line, panel.x + 20, line_y, COLOR_TEXT_DIM)
                line_y += LINE_HEIGHT
            y += 37
        draw_text(surface, "Hoch/Runter: wählen   E: entscheiden   ESC: noch nicht",
                  panel.centerx, panel.bottom - 13, COLOR_TEXT_DIM, align="center")
