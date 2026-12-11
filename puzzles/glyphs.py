"""
Glyphen-Rätsel: Eine Folge von Alien-Glyphen in der richtigen Reihenfolge eingeben
(finales Rätsel in Level 4).

Bedienung: Pfeiltasten wählen eine Glyphe, E fügt sie hinzu, Backspace löscht.
Sind alle Plätze gefüllt, wird geprüft.
"""
import pygame

import audio
from assets_decor import draw_glyph
from puzzles.base import Puzzle
from settings import (COLOR_ACCENT, COLOR_ALIEN, COLOR_BAD, COLOR_GOLD, COLOR_GOOD, COLOR_TEXT_DIM,
                      HEIGHT, KEYS_CONFIRM, WIDTH)
from ui.pixel_font import draw_text
from ui.widgets import draw_panel


class GlyphPuzzle(Puzzle):
    """12 Glyphen zur Auswahl, eine bestimmte Folge ist richtig."""

    COLUMNS = 6
    FINISH_DELAY = 1.6

    def __init__(self, config):
        super().__init__(config)
        self.glyphs = config["glyphs"]
        self.solution = config["solution"]
        self.entered = []
        self.cursor = 0
        self.wrong_timer = 0.0

    def handle_event(self, event):
        if event.type != pygame.KEYDOWN or self.solved or self.wrong_timer > 0:
            return
        moves = {pygame.K_LEFT: -1, pygame.K_a: -1, pygame.K_RIGHT: 1, pygame.K_d: 1,
                 pygame.K_UP: -self.COLUMNS, pygame.K_w: -self.COLUMNS,
                 pygame.K_DOWN: self.COLUMNS, pygame.K_s: self.COLUMNS}
        if event.key in moves:
            self.cursor = (self.cursor + moves[event.key]) % len(self.glyphs)
            audio.play("menu_move")
        elif event.key == pygame.K_BACKSPACE:
            self.entered = self.entered[:-1]
        elif event.key in KEYS_CONFIRM:
            self.entered.append(self.glyphs[self.cursor])
            audio.play("drip")
            if len(self.entered) == len(self.solution):
                if self.entered == self.solution:
                    self.solve()
                else:
                    self.wrong_timer = 1.0
                    self.fail()

    def update(self, dt):
        super().update(dt)
        if self.wrong_timer > 0:
            self.wrong_timer -= dt
            if self.wrong_timer <= 0:
                self.entered = []

    def draw(self, surface, time):
        panel = pygame.Rect(WIDTH // 2 - 125, HEIGHT // 2 - 90, 250, 180)
        draw_panel(surface, panel, alpha=245, border=(90, 50, 130))
        draw_text(surface, self.title, panel.centerx, panel.y + 7, COLOR_ALIEN, align="center")

        # Eingabe-Plätze
        slot_w = 26
        start = panel.centerx - len(self.solution) * (slot_w + 4) // 2
        for i in range(len(self.solution)):
            rect = pygame.Rect(start + i * (slot_w + 4), panel.y + 24, slot_w, slot_w)
            if self.solved:
                color = COLOR_GOOD
            elif self.wrong_timer > 0:
                color = COLOR_BAD
            else:
                color = (70, 50, 100)
            pygame.draw.rect(surface, (20, 12, 28), rect)
            pygame.draw.rect(surface, color, rect, 1)
            if i < len(self.entered):
                draw_glyph(surface, self.entered[i], rect.x + 5, rect.y + 5, 16,
                           color if self.solved or self.wrong_timer > 0 else COLOR_ALIEN)

        # Auswahl-Gitter
        cell = 32
        grid_x = panel.centerx - self.COLUMNS * cell // 2
        for i, name in enumerate(self.glyphs):
            rect = pygame.Rect(grid_x + (i % self.COLUMNS) * cell, panel.y + 64 +
                               (i // self.COLUMNS) * cell, cell - 4, cell - 4)
            selected = i == self.cursor
            pygame.draw.rect(surface, (44, 30, 60) if selected else (28, 18, 38), rect)
            pygame.draw.rect(surface, COLOR_GOLD if selected else (60, 40, 84), rect, 1)
            draw_glyph(surface, name, rect.x + 5, rect.y + 5, 18,
                       COLOR_GOLD if selected else (170, 120, 230))

        if self.solved:
            status, color = "DAS SUMMEN VERSTUMMT...", COLOR_GOOD
        elif self.wrong_timer > 0:
            status, color = "Die Konsole zischt abweisend.", COLOR_BAD
        else:
            status, color = f"{len(self.entered)}/{len(self.solution)} Zeichen", COLOR_TEXT_DIM
        draw_text(surface, status, panel.centerx, panel.bottom - 30, color, align="center")
        draw_text(surface, "Pfeile, E: wählen   Rück: löschen   ESC", panel.centerx,
                  panel.bottom - 15, COLOR_ACCENT, align="center")
