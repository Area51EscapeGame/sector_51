"""
Ende des Spiels: Das Signal ist abgeschaltet. Erst die Geschichte, dann der Abspann.
"""
import random

import pygame

import audio
from settings import (COLOR_ACCENT, COLOR_ALIEN, COLOR_GOLD, COLOR_TEXT, COLOR_TEXT_DIM, HEIGHT,
                      KEYS_CONFIRM, KEYS_PAUSE, WIDTH)
from states.base import State
from ui.pixel_font import LINE_HEIGHT, draw_text, wrap

# Teil 1: Geschichte (Seite für Seite)
STORY = [
    "Der Kern flackert ein letztes Mal. Dann wird es still. Zum ersten Mal seit 1947 summt "
    "nichts mehr.",
    "Z. kriecht aus dem Schatten und blinzelt mit riesigen Augen. \"Spürst du das? Überall auf "
    "der Welt wachen sie gerade auf.\"",
    "\"Nicht alle von uns wollten herrschen\", sagt Z. \"Manche wollten nur Gäste sein. "
    "Und manche wollten einfach mal einen Roswell-Burger probieren.\"",
    "An der Oberfläche schauen Milliarden Menschen gleichzeitig von ihren Handys auf. Ein "
    "Politiker hört mitten im Satz auf zu lächeln.",
    "Du schaltest dein Aufnahmegerät an. \"Hier ist 'Die Wahrheit ist da draußen', Folge 52. "
    "Ihr werdet mir das nicht glauben...\"",
]

# Teil 2: Abspann (läuft von unten nach oben)
CREDITS = [
    ("SECTOR 51", COLOR_ACCENT),
    ("", None),
    ("Ein Escape-Room-Abenteuer", COLOR_TEXT),
    ("Schulprojekt zum Thema Verschwörungstheorien", COLOR_TEXT_DIM),
    ("", None),
    ("PROGRAMMIERUNG", COLOR_GOLD),
    ("Python 3 + pygame", COLOR_TEXT),
    ("", None),
    ("GRAFIK, LICHT UND SOUND", COLOR_GOLD),
    ("Alles prozedural im Code erzeugt", COLOR_TEXT),
    ("keine fremden Bild- oder Audiodateien", COLOR_TEXT_DIM),
    ("", None),
    ("BESONDERER DANK", COLOR_GOLD),
    ("an Z. - und an Sgt. Miller,", COLOR_TEXT),
    ("der wirklich alles aufschreibt", COLOR_TEXT),
    ("", None),
    ("Alle Ereignisse und Personen sind frei erfunden.", COLOR_TEXT_DIM),
    ("Ein Wetterballon wurde nicht verletzt.", COLOR_TEXT_DIM),
    ("", None),
    ("", None),
    ("DANKE FÜRS SPIELEN!", COLOR_ALIEN),
]


class EndingState(State):
    """Zeigt das Ende: Geschichte mit Schreibmaschinen-Effekt, danach Abspann."""

    def __init__(self, game):
        super().__init__(game)
        self.time = 0.0
        self.page = 0
        self.chars = 0.0
        self.credits_y = float(HEIGHT)
        rng = random.Random(52)
        self.stars = [(rng.randint(0, WIDTH - 1), rng.randint(0, HEIGHT - 1)) for _ in range(80)]

    def enter(self):
        audio.play_ambient(None)
        audio.play("shutdown")
        audio.play_music("menu")

    @property
    def in_credits(self):
        return self.page >= len(STORY)

    def handle_event(self, event):
        if event.type != pygame.KEYDOWN:
            return
        if self.in_credits:
            if event.key in KEYS_CONFIRM or event.key in KEYS_PAUSE:
                from states.menu import MenuState
                self.game.change_state(MenuState(self.game))
        elif event.key in KEYS_PAUSE:
            self.page = len(STORY)
        elif event.key in KEYS_CONFIRM:
            if self.chars < len(STORY[self.page]):
                self.chars = len(STORY[self.page])
            else:
                self.page += 1
                self.chars = 0

    def update(self, dt):
        self.time += dt
        if self.in_credits:
            self.credits_y = max(30 - len(CREDITS) * (LINE_HEIGHT + 3) + HEIGHT // 2,
                                 self.credits_y - dt * 18)
        else:
            self.chars = min(len(STORY[self.page]), self.chars + dt * 40)

    def draw(self, surface):
        surface.fill((4, 3, 8))
        for i, (x, y) in enumerate(self.stars):   # Sterne funkeln
            b = 90 + int(60 * ((self.time * 2 + i) % 3) / 3)
            surface.set_at((x, y), (b, b, b + 30))
        if self.in_credits:
            y = int(self.credits_y)
            for text, color in CREDITS:
                if text and -12 < y < HEIGHT:
                    draw_text(surface, text, WIDTH // 2, y, color, align="center")
                y += LINE_HEIGHT + 3
            draw_text(surface, "Enter: zum Hauptmenü", WIDTH // 2, HEIGHT - 14, COLOR_TEXT_DIM,
                      align="center")
            return
        text = STORY[self.page][:int(self.chars)]
        full = wrap(STORY[self.page], WIDTH - 80)
        y = HEIGHT // 2 - len(full) * LINE_HEIGHT // 2
        for line in wrap(text, WIDTH - 80):
            draw_text(surface, line, 40, y, COLOR_TEXT)
            y += LINE_HEIGHT
        draw_text(surface, "E / Enter: weiter     ESC: zum Abspann", WIDTH // 2, HEIGHT - 18,
                  COLOR_TEXT_DIM, align="center")
