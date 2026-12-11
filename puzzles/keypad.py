"""
Tastenfeld-Rätsel: Einen Zahlencode eingeben (Tor, Spind, Tür, ...).

Bedienung: Ziffern direkt über die Tastatur ODER mit den Pfeiltasten eine
Taste auswählen und mit E/Enter drücken. Backspace löscht.
"""
import pygame

import audio
from puzzles.base import Puzzle
from settings import (COLOR_ACCENT, COLOR_BAD, COLOR_GOOD, COLOR_TEXT, COLOR_TEXT_DIM, HEIGHT,
                      KEYS_CONFIRM, WIDTH)
from ui.pixel_font import draw_text
from ui.widgets import draw_panel


class KeypadPuzzle(Puzzle):
    """Zahlenschloss mit 3x4 Tasten."""

    BUTTONS = ["1", "2", "3", "4", "5", "6", "7", "8", "9", "C", "0", "OK"]
    COLUMNS = 3

    def __init__(self, config):
        super().__init__(config)
        self.code = str(config["code"])
        self.label = config.get("label", "")
        self.entered = ""
        self.cursor = 0
        self.wrong_timer = 0.0

    # Eingabe ---------------------------------------------------------------
    def handle_event(self, event):
        if event.type != pygame.KEYDOWN or self.solved:
            return
        if event.unicode and event.unicode.isdigit():
            audio.play("menu_move")
            self.press(event.unicode)
        elif event.key == pygame.K_BACKSPACE:
            self.entered = self.entered[:-1]
        elif event.key in (pygame.K_LEFT, pygame.K_a):
            self.cursor = (self.cursor - 1) % len(self.BUTTONS)
        elif event.key in (pygame.K_RIGHT, pygame.K_d):
            self.cursor = (self.cursor + 1) % len(self.BUTTONS)
        elif event.key in (pygame.K_UP, pygame.K_w):
            self.cursor = (self.cursor - self.COLUMNS) % len(self.BUTTONS)
        elif event.key in (pygame.K_DOWN, pygame.K_s):
            self.cursor = (self.cursor + self.COLUMNS) % len(self.BUTTONS)
        elif event.key in KEYS_CONFIRM:
            audio.play("menu_move")
            self.press(self.BUTTONS[self.cursor])

    def press(self, button):
        """Verarbeitet einen Tastendruck auf dem Tastenfeld."""
        if self.wrong_timer > 0:
            return
        if button == "C":
            self.entered = ""
        elif button == "OK":
            self.check()
        elif len(self.entered) < len(self.code):
            self.entered += button
            if len(self.entered) == len(self.code):
                self.check()   # automatisch prüfen, wenn alle Ziffern da sind

    def check(self):
        if self.entered == self.code:
            self.solve()
        else:
            self.wrong_timer = 0.9
            self.fail()

    def update(self, dt):
        super().update(dt)
        if self.wrong_timer > 0:
            self.wrong_timer -= dt
            if self.wrong_timer <= 0:
                self.entered = ""

    # Zeichnen -------------------------------------------------------------
    def draw(self, surface, time):
        panel = pygame.Rect(WIDTH // 2 - 70, HEIGHT // 2 - 92, 140, 184)
        draw_panel(surface, panel, alpha=245)
        draw_text(surface, self.title, panel.centerx, panel.y + 7, COLOR_ACCENT, align="center")
        if self.label:
            draw_text(surface, self.label, panel.centerx, panel.y + 19, COLOR_TEXT_DIM,
                      align="center")

        # Display
        display = pygame.Rect(panel.x + 16, panel.y + 32, panel.width - 32, 20)
        if self.solved:
            color, text = COLOR_GOOD, "ZUGANG OK"
        elif self.wrong_timer > 0:
            color, text = COLOR_BAD, "FALSCH"
        else:
            color = (120, 220, 140)
            text = self.entered + ("_" if int(time * 2) % 2 == 0 else " ")
            text = text.ljust(len(self.code) + 1, "-")[:len(self.code)]
        pygame.draw.rect(surface, (10, 24, 14), display)
        pygame.draw.rect(surface, (40, 70, 50), display, 1)
        draw_text(surface, text, display.centerx, display.y + 5, color, align="center",
                  shadow=None)

        # Tasten
        for index, button in enumerate(self.BUTTONS):
            col, row = index % self.COLUMNS, index // self.COLUMNS
            rect = pygame.Rect(panel.x + 22 + col * 33, panel.y + 60 + row * 26, 30, 22)
            selected = index == self.cursor
            pygame.draw.rect(surface, (70, 66, 78) if selected else (40, 38, 46), rect)
            pygame.draw.rect(surface, COLOR_ACCENT if selected else (20, 16, 22), rect, 1)
            draw_text(surface, button, rect.centerx, rect.y + 7, COLOR_TEXT, align="center")

        draw_text(surface, "ESC: zurück", panel.centerx, panel.bottom - 14,
                  COLOR_TEXT_DIM, align="center")
