"""
Intro: Die Vorgeschichte als Text mit Schreibmaschinen-Effekt.
"""
import random

import pygame

from settings import (COLOR_ACCENT, COLOR_TEXT, COLOR_TEXT_DIM, HEIGHT, KEYS_CONFIRM, KEYS_PAUSE,
                      WIDTH)
from states.base import State
from ui.pixel_font import LINE_HEIGHT, draw_text, wrap

PAGES = [
    "Nevada, irgendwo am Extraterrestrial Highway. 3:12 Uhr nachts.",
    "Seit Jahren erzähle ich in meinem Podcast \"Die Wahrheit ist da draußen\" "
    "von Area 51. Von Roswell. Von Männern in schwarzen Anzügen. Die Leute lachen darüber.",
    "Aber in letzter Zeit ist etwas seltsam. Alle Nachrichten klingen gleich. "
    "Alle Politiker lächeln gleich. Und nachts brummt es leise in jedem Handy.",
    "Dann kam die anonyme Mail: \"Sie sind längst hier. Sie haben die Erde schon vor "
    "Jahrzehnten übernommen - ganz leise. Das Signal kommt aus Sektor 51. Ganz unten.\"",
    "Heute Nacht hole ich mir den Beweis. Mikro an. Taschenlampe an. Los geht's.",
]


class IntroState(State):
    """Zeigt die Intro-Seiten nacheinander an."""

    CHARS_PER_SECOND = 45

    def __init__(self, game):
        super().__init__(game)
        self.page = 0
        self.chars = 0.0
        rng = random.Random(4)
        self.stars = [(rng.randint(0, WIDTH - 1), rng.randint(0, HEIGHT - 1), rng.randint(40, 160))
                      for _ in range(90)]

    def _start_game(self):
        from states.play import PlayState
        self.game.change_state(PlayState(self.game))

    def handle_event(self, event):
        if event.type != pygame.KEYDOWN:
            return
        if event.key in KEYS_PAUSE:
            self._start_game()
        elif event.key in KEYS_CONFIRM:
            if self.chars < len(PAGES[self.page]):
                self.chars = len(PAGES[self.page])
            else:
                self.page += 1
                self.chars = 0
                if self.page >= len(PAGES):
                    self._start_game()

    def update(self, dt):
        if self.page < len(PAGES):
            self.chars = min(len(PAGES[self.page]), self.chars + dt * self.CHARS_PER_SECOND)

    def draw(self, surface):
        surface.fill((4, 4, 10))
        for x, y, b in self.stars:
            surface.set_at((x, y), (b, b, b + 20))
        if self.page >= len(PAGES):
            return
        text = PAGES[self.page][:int(self.chars)]
        lines = wrap(text, WIDTH - 80)
        y = HEIGHT // 2 - len(wrap(PAGES[self.page], WIDTH - 80)) * LINE_HEIGHT // 2
        for line in lines:
            draw_text(surface, line, 40, y, COLOR_TEXT)
            y += LINE_HEIGHT
        draw_text(surface, f"{self.page + 1}/{len(PAGES)}", WIDTH - 10, 10, COLOR_ACCENT,
                  align="right")
        draw_text(surface, "E / Enter: weiter     ESC: überspringen", WIDTH // 2, HEIGHT - 18,
                  COLOR_TEXT_DIM, align="center")
