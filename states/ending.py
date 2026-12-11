"""
Ende des Spiels. Welches Ende man sieht, hängt von der Entscheidung am Kern ab
(game.data.ending, siehe Ebene 4). Ablauf:

    1. Geschichte des gewählten Endes (Seite für Seite, Schreibmaschine)
    2. Statistik: Spielzeit, wie oft erwischt, Geheimakten, Bestzeit
    3. Abspann (läuft von unten nach oben)

Beim Betreten werden die Rekorde (records.json) aktualisiert.
"""
import random

import pygame

import audio
import dossiers
from savegame import format_time, save_records
from settings import (COLOR_ACCENT, COLOR_ALIEN, COLOR_GOLD, COLOR_GOOD, COLOR_TEXT,
                      COLOR_TEXT_DIM, HEIGHT, KEYS_CONFIRM, KEYS_PAUSE, WIDTH)
from states.base import State
from ui.pixel_font import LINE_HEIGHT, draw_text, wrap

# Teil 1: Die vier Enden ------------------------------------------------------
ENDINGS = {
    "shutdown": {
        "name": "Abgeschaltet",
        "title": "DAS SIGNAL IST STILL",
        "pages": [
            "Der Kern flackert ein letztes Mal. Dann wird es still. Zum ersten Mal seit 1947 "
            "summt nichts mehr.",
            "Z. kriecht aus dem Schatten und blinzelt mit riesigen Augen. \"Spürst du das? "
            "Überall auf der Welt wachen sie gerade auf.\"",
            "\"Nicht alle von uns wollten herrschen\", sagt Z. \"Manche wollten nur Gäste "
            "sein. Und manche wollten einfach mal einen Roswell-Burger probieren.\"",
            "An der Oberfläche schauen Milliarden Menschen gleichzeitig von ihren Handys auf. "
            "Ein Politiker hört mitten im Satz auf zu lächeln.",
            "Du schaltest dein Aufnahmegerät an. \"Hier ist 'Die Wahrheit ist da draußen', "
            "Folge 52. Ihr werdet mir das nicht glauben...\"",
        ],
    },
    "broadcast": {
        "name": "Live gesendet",
        "title": "FOLGE 52: LIVE AUS SEKTOR 51",
        "pages": [
            "Folge 52 geht live. Direkt vom Kern. Du redest dich in Rage: Roswell, Hollis, "
            "die Gäste, alles.",
            "Unter deiner Stimme liegt ein leises Summen. Nach ein paar Minuten hörst du es "
            "selbst kaum noch.",
            "Am nächsten Morgen hat dein Podcast 80 Millionen Hörer. Alle finden ihn großartig. "
            "Niemand stellt eine einzige Frage.",
            "Direktor Hollis schickt dir einen Präsentkorb. Mit Roswell-Burgern.",
            "Bei Folge 60 fällt es dir auf: Du widersprichst niemandem mehr. Nicht einmal dir "
            "selbst. ...Aber hey. Die Zahlen sind super.",
        ],
    },
    "leave": {
        "name": "Mit Z. gegangen",
        "title": "GÄSTE",
        "pages": [
            "Unter der Plane in Hangar 18 liegt kein Wetterballon. Es ist ein kleines, rundes "
            "Schiff, und es riecht nach Lavendel.",
            "\"Mein Volk ist nicht wie die anderen\", sagt Z. \"Wenn wir ihnen zeigen, was "
            "hier passiert, kommen sie. Mit Hilfe.\"",
            "Die Untertasse steigt lautlos über Nevada auf. Unten schwenkt ein "
            "Suchscheinwerfer ins Leere.",
            "Auf der Erde lächeln die Politiker weiter. Das Summen läuft. Noch.",
            "Dein Podcast bleibt bei Folge 51 stehen. In den Kommentaren fragt jemand: \"Wann "
            "kommt die nächste Folge?\" - Bald. Versprochen.",
        ],
    },
    "truth": {
        "name": "Die ganze Wahrheit",
        "title": "DIE GANZE WAHRHEIT",
        "pages": [
            "Der Kern wird still. Im selben Moment gehen zwölf Akten online: Roswell, die U-2, "
            "MJ-12, Lazar - jeweils mit Behauptung, Fakten und Quellen.",
            "Als die Menschen aufwachen, glauben sie nicht einfach die nächste Geschichte. "
            "Sie fragen: \"Woher weißt du das?\"",
            "Z. tritt vor die Kameras. Kein Angriff, keine Panik. Nur ein Gast, der fragt, ob "
            "er bleiben darf. Diesmal ganz offen.",
            "Direktor Hollis wird in einem Konferenzraum gesehen. Er blinzelt verwirrt, zum "
            "ersten Mal seit 1952.",
            "Folge 52 heißt \"Wie man eine Verschwörung prüft\". Sie wird die meistgehörte "
            "Folge aller Zeiten. Ganz ohne Summen.",
        ],
    },
}
DEFAULT_ENDING = "shutdown"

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
    """Zeigt das Ende: Geschichte, Statistik, Abspann."""

    def __init__(self, game):
        super().__init__(game)
        data = game.data
        self.ending_id = data.ending if data.ending in ENDINGS else DEFAULT_ENDING
        data.ending = self.ending_id
        self.ending = ENDINGS[self.ending_id]
        self.pages = self.ending["pages"]
        self.time = 0.0
        self.page = 0
        self.chars = 0.0
        self.credits_y = float(HEIGHT)
        rng = random.Random(52)
        self.stars = [(rng.randint(0, WIDTH - 1), rng.randint(0, HEIGHT - 1)) for _ in range(80)]

        # Statistik festhalten und Rekorde speichern
        self.secrets = dossiers.found_count(data)
        self.new_best = game.records.finish(data, self.secrets)
        save_records(game.records)

    def enter(self):
        audio.play_ambient(None)
        audio.play("shutdown" if self.ending_id in ("shutdown", "truth") else "static")
        audio.play_music("menu")

    # Abschnitte: 0 .. len(pages)-1 = Geschichte, len(pages) = Statistik, danach Abspann
    @property
    def in_stats(self):
        return self.page == len(self.pages)

    @property
    def in_credits(self):
        return self.page > len(self.pages)

    def handle_event(self, event):
        if event.type != pygame.KEYDOWN:
            return
        if self.in_credits:
            if event.key in KEYS_CONFIRM or event.key in KEYS_PAUSE:
                from states.menu import MenuState
                self.game.change_state(MenuState(self.game))
        elif self.in_stats:
            if event.key in KEYS_CONFIRM or event.key in KEYS_PAUSE:
                self.page += 1
        elif event.key in KEYS_PAUSE:
            self.page = len(self.pages)          # Geschichte überspringen -> Statistik
        elif event.key in KEYS_CONFIRM:
            if self.chars < len(self.pages[self.page]):
                self.chars = len(self.pages[self.page])
            else:
                self.page += 1
                self.chars = 0

    def update(self, dt):
        self.time += dt
        if self.in_credits:
            self.credits_y = max(30 - len(CREDITS) * (LINE_HEIGHT + 3) + HEIGHT // 2,
                                 self.credits_y - dt * 18)
        elif not self.in_stats:
            self.chars = min(len(self.pages[self.page]), self.chars + dt * 40)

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
        if self.in_stats:
            self._draw_stats(surface)
            return
        if self.page == 0:
            draw_text(surface, self.ending["title"], WIDTH // 2, 30, COLOR_ALIEN, align="center")
        text = self.pages[self.page][:int(self.chars)]
        full = wrap(self.pages[self.page], WIDTH - 80)
        y = HEIGHT // 2 - len(full) * LINE_HEIGHT // 2
        for line in wrap(text, WIDTH - 80):
            draw_text(surface, line, 40, y, COLOR_TEXT)
            y += LINE_HEIGHT
        draw_text(surface, f"{self.page + 1}/{len(self.pages)}", WIDTH - 10, 10, COLOR_ACCENT,
                  align="right")
        draw_text(surface, "E / Enter: weiter     ESC: überspringen", WIDTH // 2, HEIGHT - 18,
                  COLOR_TEXT_DIM, align="center")

    def _draw_stats(self, surface):
        """Statistik-Seite nach der Geschichte."""
        data, records = self.game.data, self.game.records
        draw_text(surface, "AKTE GESCHLOSSEN", WIDTH // 2, 24, COLOR_ACCENT, scale=2,
                  align="center")
        rows = [
            ("Ende", self.ending["name"]),
            ("Gesehene Enden", f"{len(records.endings_seen)} von {len(ENDINGS)}"),
            ("Spielzeit", format_time(data.play_time)),
            ("Erwischt", f"{data.caught}x"),
            ("Geheimakten", f"{self.secrets} von {dossiers.total()}"),
            ("Bestzeit", format_time(records.best_time) if records.best_time is not None
             else "-"),
        ]
        y = 66
        for label, value in rows:
            draw_text(surface, label, 70, y, COLOR_TEXT_DIM)
            draw_text(surface, value, 180, y, COLOR_TEXT)
            y += LINE_HEIGHT + 5
        if self.new_best:
            message, color = "NEUE BESTZEIT!", COLOR_GOOD
        elif data.practice:
            message, color = "Über die Level-Auswahl gestartet: keine Bestzeit", COLOR_TEXT_DIM
        elif self.secrets < dossiers.total():
            message = "Tipp: Mit allen Geheimakten gibt es ein weiteres Ende ..."
            color = COLOR_GOLD
        else:
            message, color = "", COLOR_TEXT
        if message and (not self.new_best or int(self.time * 3) % 2 == 0):   # Bestzeit blinkt
            draw_text(surface, message, WIDTH // 2, y + 8, color, align="center")
        draw_text(surface, "E / Enter: weiter zum Abspann", WIDTH // 2, HEIGHT - 18,
                  COLOR_TEXT_DIM, align="center")
