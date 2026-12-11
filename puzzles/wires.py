"""
Kabel-Rätsel: Farbige Kabel an die richtigen Klemmen anschließen (Generator, Level 3).

Bedienung:
    Hoch/Runter  – Kabel bzw. Klemme auswählen
    E / Enter    – Kabel nehmen, dann Klemme wählen -> verbunden
    Backspace    – alle Verbindungen lösen
Sind alle Kabel angeschlossen, wird geprüft. Falsch = Kurzschluss, alles löst sich.
"""
import pygame

import audio
from puzzles.base import Puzzle
from settings import (COLOR_ACCENT, COLOR_BAD, COLOR_GOLD, COLOR_GOOD, COLOR_TEXT, COLOR_TEXT_DIM,
                      HEIGHT, KEYS_CONFIRM, KEYS_DOWN, KEYS_UP, WIDTH)
from ui.pixel_font import draw_text
from ui.widgets import draw_panel

WIRE_COLORS = {"rot": (220, 60, 50), "blau": (70, 110, 230), "gelb": (240, 200, 60),
               "gruen": (70, 190, 90)}
WIRE_NAMES = {"rot": "Rot", "blau": "Blau", "gelb": "Gelb", "gruen": "Grün"}


def draw_symbol(surface, name, cx, cy, color):
    """Klemmen-Symbole: Kreis, Dreieck, Quadrat, Kreuz."""
    if name == "kreis":
        pygame.draw.circle(surface, color, (cx, cy), 6, 2)
    elif name == "dreieck":
        pygame.draw.polygon(surface, color, [(cx, cy - 6), (cx + 6, cy + 5), (cx - 6, cy + 5)], 2)
    elif name == "quadrat":
        pygame.draw.rect(surface, color, (cx - 5, cy - 5, 11, 11), 2)
    elif name == "kreuz":
        pygame.draw.line(surface, color, (cx - 5, cy - 5), (cx + 5, cy + 5), 2)
        pygame.draw.line(surface, color, (cx + 5, cy - 5), (cx - 5, cy + 5), 2)


class WirePuzzle(Puzzle):
    """Vier Kabel, vier Klemmen – welches Kabel gehört wohin?"""

    def __init__(self, config):
        super().__init__(config)
        self.wires = config["wires"]
        self.terminals = config["terminals"]
        self.solution = config["solution"]          # Kabel -> Klemme
        self.connections = {}                         # Kabel -> Klemme
        self.column = 0                                # 0 = Kabel, 1 = Klemmen
        self.cursor = [0, 0]
        self.holding = None                            # gerade genommenes Kabel
        self.short_timer = 0.0

    def handle_event(self, event):
        if event.type != pygame.KEYDOWN or self.solved or self.short_timer > 0:
            return
        if event.key in KEYS_UP:
            self.cursor[self.column] = (self.cursor[self.column] - 1) % 4
            audio.play("menu_move")
        elif event.key in KEYS_DOWN:
            self.cursor[self.column] = (self.cursor[self.column] + 1) % 4
            audio.play("menu_move")
        elif event.key == pygame.K_BACKSPACE:
            self.connections.clear()
            self.holding, self.column = None, 0
        elif event.key in KEYS_CONFIRM:
            self._press()

    def _press(self):
        if self.column == 0:   # Kabel nehmen
            self.holding = self.wires[self.cursor[0]]
            self.column = 1
            audio.play("interact")
            return
        terminal = self.terminals[self.cursor[1]]
        for wire, used in list(self.connections.items()):   # Klemme schon belegt? -> lösen
            if used == terminal:
                del self.connections[wire]
        self.connections[self.holding] = terminal
        self.holding, self.column = None, 0
        audio.play("install")
        if len(self.connections) == len(self.wires):
            if self.connections == self.solution:
                self.solve()
            else:
                self.short_timer = 1.2
                self.fail()
                audio.play("spark")

    def update(self, dt):
        super().update(dt)
        if self.short_timer > 0:
            self.short_timer -= dt
            if self.short_timer <= 0:
                self.connections.clear()

    def draw(self, surface, time):
        panel = pygame.Rect(WIDTH // 2 - 120, HEIGHT // 2 - 90, 240, 180)
        draw_panel(surface, panel, alpha=245)
        draw_text(surface, self.title, panel.centerx, panel.y + 7, COLOR_ACCENT, align="center")
        left_x, right_x = panel.x + 40, panel.right - 40
        rows = [panel.y + 38 + i * 28 for i in range(4)]

        for wire, terminal in self.connections.items():   # Verbindungen
            y1 = rows[self.wires.index(wire)]
            y2 = rows[self.terminals.index(terminal)]
            color = WIRE_COLORS[wire] if self.short_timer <= 0 or int(time * 20) % 2 else COLOR_BAD
            pygame.draw.line(surface, color, (left_x + 14, y1), (right_x - 14, y2), 2)
        for i, wire in enumerate(self.wires):
            selected = self.column == 0 and self.cursor[0] == i
            color = WIRE_COLORS[wire]
            pygame.draw.rect(surface, color, (left_x - 6, rows[i] - 3, 20, 6))
            if selected or self.holding == wire:
                pygame.draw.rect(surface, COLOR_GOLD, (left_x - 9, rows[i] - 6, 26, 12), 1)
            draw_text(surface, WIRE_NAMES[wire], left_x - 12, rows[i] - 4, COLOR_TEXT,
                      align="right")
        for i, terminal in enumerate(self.terminals):
            selected = self.column == 1 and self.cursor[1] == i
            pygame.draw.circle(surface, (50, 50, 60), (right_x, rows[i]), 10)
            draw_symbol(surface, terminal, right_x, rows[i], COLOR_GOLD if selected else COLOR_TEXT)
            if selected:
                pygame.draw.circle(surface, COLOR_GOLD, (right_x, rows[i]), 12, 1)

        if self.solved:
            status, color = "STROMKREIS GESCHLOSSEN", COLOR_GOOD
        elif self.short_timer > 0:
            status, color = "KURZSCHLUSS! Alles getrennt.", COLOR_BAD
        elif self.holding:
            status, color = f"{WIRE_NAMES[self.holding]}es Kabel an welche Klemme?", COLOR_TEXT
        else:
            status, color = "Wähle ein Kabel.", COLOR_TEXT_DIM
        draw_text(surface, status, panel.centerx, panel.bottom - 30, color, align="center")
        draw_text(surface, "Hoch/Runter, E: wählen   Rück: lösen   ESC", panel.centerx,
                  panel.bottom - 15, COLOR_TEXT_DIM, align="center")
