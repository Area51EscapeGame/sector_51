"""
Hauptmenü: Neues Spiel, Fortsetzen, Level wählen, Steuerung, Beenden.

"Level wählen" erscheint, sobald man mindestens Ebene 2 erreicht hat. Dann kann
man jede bereits erreichte Ebene direkt starten (zum Üben oder um ein anderes
Ende anzuschauen). Solche Durchgänge zählen nicht für die Bestzeit. Achtung:
Der Spielstand wird dabei neu begonnen, gefundene Geheimakten gehen also verloren.
"""
import math

import pygame

import assets_gen
import audio
import dossiers
from level import read_level_info
from savegame import format_time, load_game, save_exists
from settings import (COLOR_ACCENT, COLOR_ALIEN, COLOR_GOLD, COLOR_TEXT, COLOR_TEXT_DIM, HEIGHT,
                      IS_WEB, KEYS_CONFIRM, KEYS_DOWN, KEYS_PAUSE, KEYS_UP, LEVEL_FILES, WIDTH)
from states.base import State
from ui.pixel_font import draw_text
from ui.widgets import draw_controls, draw_panel


class MenuState(State):
    """Das Hauptmenü mit animiertem Wüstenhimmel und fliegender Untertasse."""

    def __init__(self, game):
        super().__init__(game)
        self.background = assets_gen.make_background("desert")
        self.options = ["Neues Spiel"]
        if save_exists():
            self.options.append("Fortsetzen")
        if game.records.levels_reached > 1:
            self.options.append("Level wählen")
        self.options.append("Steuerung")
        if not IS_WEB:   # im Browser schließt man einfach den Tab
            self.options.append("Beenden")
        self.index = 1 if "Fortsetzen" in self.options else 0
        self.show_controls = False
        self.level_select = None   # None oder Index der gewählten Ebene im Untermenü
        self.levels = [read_level_info(name) for name in LEVEL_FILES]
        self.time = 0.0
        self.message = ""

    def enter(self):
        audio.play_ambient(None)
        audio.play_music("menu")

    def handle_event(self, event):
        if event.type != pygame.KEYDOWN:
            return
        if self.show_controls:
            if event.key in KEYS_CONFIRM or event.key in KEYS_PAUSE:
                self.show_controls = False
            return
        if self.level_select is not None:
            self._handle_level_select(event)
            return
        if event.key in KEYS_UP:
            self.index = (self.index - 1) % len(self.options)
            audio.play("menu_move")
        elif event.key in KEYS_DOWN:
            self.index = (self.index + 1) % len(self.options)
            audio.play("menu_move")
        elif event.key in KEYS_CONFIRM:
            audio.play("menu_select")
            self.select(self.options[self.index])
        elif event.key in KEYS_PAUSE and not IS_WEB:
            self.game.quit()

    def select(self, option):
        """Führt den gewählten Menüpunkt aus."""
        from states.ending import EndingState
        from states.intro import IntroState
        from states.play import PlayState

        if option == "Neues Spiel":
            self.game.data.reset()
            self.game.change_state(IntroState(self.game))
        elif option == "Fortsetzen":
            data = load_game()
            if data is None:
                self.message = "Spielstand ist beschädigt."
                return
            self.game.data = data
            if data.level_index >= len(LEVEL_FILES):
                self.game.change_state(EndingState(self.game))
            else:
                self.game.change_state(PlayState(self.game))
        elif option == "Level wählen":
            self.level_select = 0
        elif option == "Steuerung":
            self.show_controls = True
        elif option == "Beenden":
            self.game.quit()

    # ------------------------------------------------------------------
    # Level-Auswahl
    # ------------------------------------------------------------------
    def _handle_level_select(self, event):
        if event.key in KEYS_PAUSE:
            self.level_select = None
        elif event.key in KEYS_UP:
            self.level_select = (self.level_select - 1) % len(self.levels)
            audio.play("menu_move")
        elif event.key in KEYS_DOWN:
            self.level_select = (self.level_select + 1) % len(self.levels)
            audio.play("menu_move")
        elif event.key in KEYS_CONFIRM:
            if self.level_select >= self.game.records.levels_reached:
                audio.play("wrong")
                return
            audio.play("menu_select")
            self.start_level(self.level_select)

    def start_level(self, index):
        """Startet eine Ebene direkt, mit der Ausrüstung aus dem "start"-Block."""
        from states.play import PlayState
        data = self.game.data
        data.reset()
        data.level_index = index
        data.practice = True
        start = self.levels[index]["start"]
        for item_id in start.get("items", []):
            data.inventory.add(item_id)
        for flag in start.get("flags", []):
            data.set_flag(flag)
        self.game.change_state(PlayState(self.game))

    def _draw_level_select(self, surface):
        panel = pygame.Rect(30, 96, WIDTH - 60, 126)
        draw_panel(surface, panel)
        draw_text(surface, "LEVEL WÄHLEN", panel.centerx, panel.y + 7, COLOR_ACCENT,
                  align="center")
        y = panel.y + 24
        for i, info in enumerate(self.levels):
            reached = i < self.game.records.levels_reached
            selected = i == self.level_select
            color = COLOR_GOLD if selected else (COLOR_TEXT if reached else COLOR_TEXT_DIM)
            name = f"{info['title']}: {info['subtitle']}" if reached else f"{info['title']}: ???"
            draw_text(surface, ("> " if selected else "  ") + name, panel.x + 10, y, color)
            y += 16
        draw_text(surface, "Achtung: überschreibt den Spielstand. Keine Bestzeit.",
                  panel.centerx, panel.bottom - 28, COLOR_TEXT_DIM, align="center")
        draw_text(surface, "E: starten   ESC: zurück", panel.centerx, panel.bottom - 15,
                  COLOR_TEXT_DIM, align="center")

    def update(self, dt):
        self.time += dt

    def draw(self, surface):
        assets_gen.draw_background(surface, self.background, self.time * 25)
        self._draw_saucer(surface)

        # Titel mit rotem Glühen
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            draw_text(surface, "SECTOR 51", WIDTH // 2 + dx * 2, 40 + dy * 2, (90, 20, 16),
                      scale=4, shadow=None, align="center")
        draw_text(surface, "SECTOR 51", WIDTH // 2, 40, COLOR_ACCENT, scale=4, align="center",
                  shadow=(30, 6, 6))
        draw_text(surface, "Die Wahrheit liegt unter der Erde.", WIDTH // 2, 82, COLOR_TEXT_DIM,
                  align="center")

        if self.show_controls:
            draw_controls(surface, (40, 78, WIDTH - 80, 158))
            return
        if self.level_select is not None:
            self._draw_level_select(surface)
            return

        y = 116
        for i, option in enumerate(self.options):
            selected = i == self.index
            color = COLOR_GOLD if selected else COLOR_TEXT
            text = f"> {option} <" if selected else option
            draw_text(surface, text, WIDTH // 2, y, color, align="center")
            y += 16
        if self.message:
            draw_text(surface, self.message, WIDTH // 2, y + 4, COLOR_ACCENT, align="center")
        self._draw_records(surface)
        draw_text(surface, "Schulprojekt - alle Ereignisse sind frei erfunden.", WIDTH // 2,
                  HEIGHT - 14, (110, 100, 110), align="center")

    def _draw_records(self, surface):
        """Rekorde unten im Menü, sobald man das Spiel einmal beendet hat."""
        from states.ending import ENDINGS
        records = self.game.records
        if not records.endings_seen:
            return
        parts = [f"Enden: {len(records.endings_seen)}/{len(ENDINGS)}"]
        if records.best_time is not None:
            parts.append("Bestzeit: " + format_time(records.best_time))
        parts.append(f"Akten: {records.max_secrets}/{dossiers.total()}")
        draw_text(surface, "   ".join(parts), WIDTH // 2, HEIGHT - 28, COLOR_GOLD,
                  align="center")

    def _draw_saucer(self, surface):
        """Kleine Untertasse, die ab und zu über den Himmel fliegt."""
        x = int((self.time * 40) % 700) - 80
        y = int(26 + math.sin(self.time * 1.7) * 4)
        if -20 < x < WIDTH + 20:
            beam = pygame.Surface((14, 40), pygame.SRCALPHA)
            for i in range(40):
                beam.fill((160, 110, 255, max(0, 50 - i)), (7 - i // 6, i, 1 + i // 3, 1))
            surface.blit(beam, (x - 7, y + 3))
            pygame.draw.ellipse(surface, (120, 120, 136), (x - 9, y, 18, 5))
            pygame.draw.ellipse(surface, (170, 220, 255), (x - 4, y - 3, 8, 5))
            for i in (-6, 0, 6):
                surface.set_at((x + i, y + 3), COLOR_ALIEN)
