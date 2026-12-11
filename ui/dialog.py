"""
Dialogbox mit Schreibmaschinen-Effekt.

Texte können einen Sprecher haben: "Du: Hallo" zeigt "Du" als Namen an.
Erlaubte Sprecher stehen in SPEAKERS, damit normale Sätze mit Doppelpunkt
nicht falsch erkannt werden. Jeder Sprecher hat eine eigene Farbe, und bei
Funk, Handy und Lautsprecher zeigt ein kleines Symbol, woher die Stimme kommt.
"""
import pygame

from settings import (COLOR_ACCENT, COLOR_ALIEN, COLOR_BLUE, COLOR_GOLD, COLOR_GOOD,
                      COLOR_TEXT, COLOR_TEXT_DIM, HEIGHT, KEYS_CONFIRM, WIDTH)
from ui.pixel_font import LINE_HEIGHT, draw_text, text_width, wrap
from ui.widgets import draw_panel

SPEAKERS = ("Du", "Funk", "Lautsprecher", "Computer", "Stimme", "Notiz", "Z", "Hollis",
            "Handy", "Wache")
# Farbe des Namens; Sprecher, die hier fehlen, sind rot
SPEAKER_COLORS = {"Du": COLOR_GOLD, "Z": COLOR_ALIEN, "Funk": COLOR_BLUE, "Handy": COLOR_BLUE,
                  "Computer": COLOR_GOOD, "Stimme": COLOR_ALIEN}
# Kleines Symbol vor dem Namen: Woher kommt die Stimme?
SPEAKER_ICONS = {"Funk": "radio", "Handy": "phone", "Lautsprecher": "speaker",
                 "Hollis": "speaker"}
CHARS_PER_SECOND = 70
MAX_LINES = 4


def split_speaker(line):
    """Trennt "Du: Text" in ("Du", "Text"). Ohne Sprecher: (None, line)."""
    for speaker in SPEAKERS:
        prefix = speaker + ": "
        if line.startswith(prefix):
            return speaker, line[len(prefix):]
    return None, line


class DialogBox:
    """Zeigt nacheinander Textseiten unten im Bild an."""

    RECT = pygame.Rect(8, HEIGHT - 62, WIDTH - 16, 56)

    def __init__(self):
        self.pages = []          # Liste von (Sprecher, [Zeilen])
        self.chars = 0.0         # wie viele Buchstaben schon sichtbar sind
        self.callbacks = []      # Funktionen, die nach dem Schließen laufen

    @property
    def active(self):
        return bool(self.pages)

    def show(self, lines, on_close=None):
        """Fügt Texte hinzu. on_close wird aufgerufen, wenn alles gelesen wurde."""
        for line in lines:
            speaker, text = split_speaker(line)
            wrapped = wrap(text, self.RECT.width - 16)
            for start in range(0, len(wrapped), MAX_LINES):
                self.pages.append((speaker, wrapped[start:start + MAX_LINES]))
        if on_close:
            self.callbacks.append(on_close)
        if not self.pages:          # leere Liste -> Callback sofort ausführen
            self._close()

    def _page_length(self):
        return sum(len(line) for line in self.pages[0][1])

    def _close(self):
        callbacks, self.callbacks = self.callbacks, []
        for callback in callbacks:
            callback()

    def handle_event(self, event):
        """E / Leertaste / Enter: Text sofort ganz zeigen oder nächste Seite."""
        if event.type != pygame.KEYDOWN or event.key not in KEYS_CONFIRM or not self.pages:
            return
        if self.chars < self._page_length():
            self.chars = self._page_length()
        else:
            self.pages.pop(0)
            self.chars = 0
            if not self.pages:
                self._close()

    def update(self, dt):
        if self.pages:
            self.chars = min(self._page_length(), self.chars + dt * CHARS_PER_SECOND)

    def draw(self, surface, time):
        if not self.pages:
            return
        speaker, lines = self.pages[0]
        rect = self.RECT
        draw_panel(surface, rect, alpha=235)
        if speaker:
            name_color = SPEAKER_COLORS.get(speaker, COLOR_ACCENT)
            icon = SPEAKER_ICONS.get(speaker)
            icon_width = 9 if icon else 0
            tab = pygame.Rect(rect.x + 6, rect.y - 6, text_width(speaker) + 10 + icon_width, 12)
            draw_panel(surface, tab, alpha=255)
            if icon:
                draw_icon(surface, icon, tab.x + 4, tab.y + 2, name_color)
            draw_text(surface, speaker, tab.x + 5 + icon_width, tab.y + 2, name_color)

        remaining = int(self.chars)
        y = rect.y + 8
        for line in lines:
            visible = line[:max(0, remaining)]
            remaining -= len(line)
            draw_text(surface, visible, rect.x + 8, y, COLOR_TEXT)
            y += LINE_HEIGHT
        # kleines blinkendes Dreieck = "weiter mit E"
        if self.chars >= self._page_length() and int(time * 3) % 2 == 0:
            x, y = rect.right - 10, rect.bottom - 8
            pygame.draw.polygon(surface, COLOR_TEXT_DIM, [(x, y), (x + 5, y), (x + 2, y + 3)])


def draw_icon(surface, icon, x, y, color):
    """Winziges Symbol (7x8 Pixel) für die Herkunft einer Stimme."""
    if icon == "phone":
        pygame.draw.rect(surface, color, (x + 1, y, 5, 8), 1)
        surface.fill(color, (x + 3, y + 6, 1, 1))
    elif icon == "radio":
        surface.fill(color, (x + 3, y, 1, 4))           # Antenne
        pygame.draw.rect(surface, color, (x, y + 3, 7, 5), 1)
        surface.fill(color, (x + 2, y + 5, 1, 1))
    elif icon == "speaker":
        surface.fill(color, (x, y + 2, 2, 4))
        pygame.draw.polygon(surface, color, [(x + 2, y + 2), (x + 5, y), (x + 5, y + 7),
                                             (x + 2, y + 5)])
