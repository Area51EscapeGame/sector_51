"""
Hauptmenü: Neues Spiel, Fortsetzen, Steuerung, Beenden.
"""
import math

import pygame

import assets_gen
import audio
from savegame import load_game, save_exists
from settings import (COLOR_ACCENT, COLOR_ALIEN, COLOR_GOLD, COLOR_TEXT, COLOR_TEXT_DIM, HEIGHT,
                      IS_WEB, KEYS_CONFIRM, KEYS_DOWN, KEYS_PAUSE, KEYS_UP, LEVEL_FILES, WIDTH)
from states.base import State
from ui.pixel_font import draw_text
from ui.widgets import draw_controls


class MenuState(State):
    """Das Hauptmenü mit animiertem Wüstenhimmel und fliegender Untertasse."""

    def __init__(self, game):
        super().__init__(game)
        self.background = assets_gen.make_background("desert")
        self.options = ["Neues Spiel"]
        if save_exists():
            self.options.append("Fortsetzen")
        self.options.append("Steuerung")
        if not IS_WEB:   # im Browser schließt man einfach den Tab
            self.options.append("Beenden")
        self.index = 1 if "Fortsetzen" in self.options else 0
        self.show_controls = False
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
        elif option == "Steuerung":
            self.show_controls = True
        elif option == "Beenden":
            self.game.quit()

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

        y = 116
        for i, option in enumerate(self.options):
            selected = i == self.index
            color = COLOR_GOLD if selected else COLOR_TEXT
            text = f"> {option} <" if selected else option
            draw_text(surface, text, WIDTH // 2, y, color, align="center")
            y += 16
        if self.message:
            draw_text(surface, self.message, WIDTH // 2, y + 4, COLOR_ACCENT, align="center")
        draw_text(surface, "Schulprojekt - alle Ereignisse sind frei erfunden.", WIDTH // 2,
                  HEIGHT - 14, (110, 100, 110), align="center")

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
