"""
Funkgerät-Rätsel: Die richtige Frequenz einstellen.

Je näher man an der Zielfrequenz ist, desto klarer wird das Signal auf der
Anzeige. Bei der genauen Frequenz kann man mit E zuhören.
Frequenzen werden intern in Zehntel-MHz als ganze Zahl gespeichert
(z. B. 118,5 MHz -> 1185), damit es keine Rundungsfehler gibt.
"""
import math
import random

import pygame

import audio
from puzzles.base import Puzzle
from settings import (COLOR_ACCENT, COLOR_BLUE, COLOR_GOOD, COLOR_TEXT, COLOR_TEXT_DIM, HEIGHT,
                      KEYS_CONFIRM, WIDTH)
from ui.pixel_font import draw_text
from ui.widgets import draw_panel


def format_frequency(tenths):
    """1185 -> "118,5 MHz" (deutsches Komma)."""
    return f"{tenths // 10},{tenths % 10} MHz"


class RadioPuzzle(Puzzle):
    """Frequenz mit Pfeiltasten einstellen und das Signal finden."""

    MIN = 880    # 88,0 MHz
    MAX = 1360   # 136,0 MHz
    HEARING_RANGE = 30   # ab 3 MHz Abstand hört man etwas

    FINISH_DELAY = 0.6

    def __init__(self, config):
        super().__init__(config)
        self.target = round(float(config["target"]) * 10)
        self.frequency = round(float(config.get("start", 100.0)) * 10)
        self.sticker = config.get("sticker", "")
        self.message = ""
        self.message_timer = 0.0

    def signal_strength(self):
        """0.0 = nur Rauschen, 1.0 = perfekter Empfang."""
        distance = abs(self.frequency - self.target)
        return max(0.0, 1 - distance / self.HEARING_RANGE)

    def handle_event(self, event):
        if event.type != pygame.KEYDOWN or self.solved:
            return
        step = {pygame.K_LEFT: -5, pygame.K_a: -5, pygame.K_RIGHT: 5, pygame.K_d: 5,
                pygame.K_DOWN: -50, pygame.K_s: -50, pygame.K_UP: 50, pygame.K_w: 50}
        if event.key in step:
            self.frequency = max(self.MIN, min(self.MAX, self.frequency + step[event.key]))
            audio.play("menu_move", volume=0.6)
        elif event.key in KEYS_CONFIRM:
            if self.frequency == self.target:
                self.solve()
            else:
                self.message = "Nur Rauschen..."
                self.message_timer = 1.2
                audio.play("static")

    def update(self, dt):
        super().update(dt)
        self.message_timer -= dt

    def draw(self, surface, time):
        panel = pygame.Rect(WIDTH // 2 - 130, HEIGHT // 2 - 85, 260, 170)
        draw_panel(surface, panel, alpha=245)
        draw_text(surface, self.title, panel.centerx, panel.y + 7, COLOR_ACCENT, align="center")

        # Digitale Anzeige
        lcd = pygame.Rect(panel.x + 70, panel.y + 22, 120, 22)
        pygame.draw.rect(surface, (8, 18, 34), lcd)
        pygame.draw.rect(surface, (40, 70, 110), lcd, 1)
        draw_text(surface, format_frequency(self.frequency), lcd.centerx, lcd.y + 4, COLOR_BLUE,
                  scale=1, align="center", shadow=None)

        # Skala mit Zeiger
        scale_rect = pygame.Rect(panel.x + 20, panel.y + 52, panel.width - 40, 12)
        pygame.draw.rect(surface, (30, 26, 34), scale_rect)
        for mhz in range(self.MIN, self.MAX + 1, 50):
            x = scale_rect.x + (mhz - self.MIN) * scale_rect.width // (self.MAX - self.MIN)
            pygame.draw.line(surface, (90, 84, 96), (x, scale_rect.y), (x, scale_rect.y + 4))
        needle = scale_rect.x + (self.frequency - self.MIN) * scale_rect.width // (self.MAX - self.MIN)
        pygame.draw.line(surface, COLOR_ACCENT, (needle, scale_rect.y - 2),
                         (needle, scale_rect.bottom + 1), 2)

        # Signal-Anzeige (Welle + Rauschen)
        wave = pygame.Rect(panel.x + 20, panel.y + 72, panel.width - 40, 44)
        pygame.draw.rect(surface, (6, 12, 10), wave)
        pygame.draw.rect(surface, (30, 60, 46), wave, 1)
        strength = self.signal_strength()
        previous = None
        for i in range(wave.width - 4):
            x = wave.x + 2 + i
            clean = math.sin(i * 0.25 + time * 8) * 14 * strength
            noise = random.uniform(-1, 1) * 18 * (1 - strength)
            y = int(wave.centery + clean + noise)
            y = max(wave.y + 2, min(wave.bottom - 3, y))
            if previous:
                pygame.draw.line(surface, (110, 230, 150), previous, (x, y))
            previous = (x, y)

        # Statuszeile
        if self.solved or self.frequency == self.target:
            status, color = "KLARES SIGNAL!  [E] Zuhören", COLOR_GOOD
        elif self.message_timer > 0:
            status, color = self.message, COLOR_TEXT_DIM
        elif strength > 0.5:
            status, color = "Da ist etwas... ganz nah!", COLOR_TEXT
        elif strength > 0:
            status, color = "Ein schwaches Signal...", COLOR_TEXT_DIM
        else:
            status, color = "Rauschen", COLOR_TEXT_DIM
        draw_text(surface, status, panel.centerx, panel.y + 122, color, align="center")

        # Aufkleber auf dem Funkgerät
        if self.sticker:
            sticker = pygame.Rect(panel.x + 10, panel.y + 22, 54, 22)
            pygame.draw.rect(surface, (220, 200, 90), sticker)
            draw_text(surface, self.sticker.split("|")[0], sticker.centerx, sticker.y + 2,
                      (60, 40, 20), align="center", shadow=None)
            if "|" in self.sticker:
                draw_text(surface, self.sticker.split("|")[1], sticker.centerx, sticker.y + 11,
                          (60, 40, 20), align="center", shadow=None)

        draw_text(surface, "Links/Rechts: 0,5 MHz   Hoch/Runter: 5 MHz", panel.centerx,
                  panel.bottom - 28, COLOR_TEXT_DIM, align="center")
        draw_text(surface, "E: Zuhören   ESC: zurück", panel.centerx, panel.bottom - 15,
                  COLOR_TEXT_DIM, align="center")
