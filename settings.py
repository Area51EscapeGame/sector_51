"""
Zentrale Einstellungen für "Sector 51".

Alle wichtigen Zahlen (Auflösung, Physik, Tasten, Farben) stehen hier an einer
Stelle. Wer z. B. die Sprunghöhe ändern möchte, muss nur hier etwas anpassen.
"""
import os
import sys

import pygame

# ---------------------------------------------------------------------------
# Fenster und Darstellung
# ---------------------------------------------------------------------------
TITLE = "Sector 51"
# True, wenn das Spiel im Browser läuft (pygbag / WebAssembly)
IS_WEB = sys.platform == "emscripten"
WIDTH = 360          # interne Auflösung (Breite in Pixeln)
HEIGHT = 240         # interne Auflösung (Höhe in Pixeln)
MAX_SCALE = 4        # maximaler ganzzahliger Vergrößerungsfaktor des Fensters
FPS = 60
TILE = 16            # Kantenlänge eines Tiles in Pixeln

# Zeichen in den Level-Karten (levels/*.json)
#   '#' = Fels   'B' = Metall/Beton   'O' = organische Wand   'F' = feste Zaunsäule
#   '-' = Holzplattform (von unten durchspringbar)
#   'H' = Leiter (mit W/S bzw. Pfeil hoch/runter klettern, oben kann man stehen)
#   'w' = Rückwand (nur Deko)   '.' = Luft   'P' = Startpunkt des Spielers
SOLID_TILES = "#BOF"
PLATFORM_TILES = "-"
LADDER_TILES = "H"

# ---------------------------------------------------------------------------
# Pfade
# ---------------------------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LEVEL_DIR = os.path.join(BASE_DIR, "levels")
SAVE_FILE = os.path.join(BASE_DIR, "savegame.json")
OPTIONS_FILE = os.path.join(BASE_DIR, "options.json")   # Lautstärke usw.
RECORDS_FILE = os.path.join(BASE_DIR, "records.json")   # Bestzeit, Enden, ...

# Reihenfolge der Level. Neue Level werden einfach hier ergänzt.
LEVEL_FILES = ["level1.json", "level2.json", "level3.json", "level4.json"]

# ---------------------------------------------------------------------------
# Spieler-Physik (Einheiten: Pixel und Sekunden)
# ---------------------------------------------------------------------------
GRAVITY = 900.0          # Erdanziehung (px/s²)
MAX_FALL_SPEED = 420.0   # maximale Fallgeschwindigkeit
RUN_SPEED = 95.0         # Laufgeschwindigkeit
ACCELERATION = 900.0     # wie schnell der Spieler auf Laufgeschwindigkeit kommt
FRICTION = 1200.0        # wie schnell er wieder abbremst
JUMP_SPEED = 300.0       # Absprunggeschwindigkeit -> ca. 50 px Sprunghöhe
JUMP_CUT = 0.45          # Taste früh loslassen = kleinerer Sprung
COYOTE_TIME = 0.10       # kurz nach dem Verlassen einer Kante darf man noch springen
JUMP_BUFFER = 0.12       # Sprungtaste kurz vor der Landung wird "gemerkt"
INTERACT_DISTANCE = 14   # Reichweite für Interaktionen (E)
CLIMB_SPEED = 70.0       # Klettergeschwindigkeit an Leitern
PUSH_SPEED = 38.0        # Laufgeschwindigkeit beim Schieben einer Kiste

# ---------------------------------------------------------------------------
# Tastenbelegung
# ---------------------------------------------------------------------------
KEYS_LEFT = (pygame.K_a, pygame.K_LEFT)
KEYS_RIGHT = (pygame.K_d, pygame.K_RIGHT)
KEYS_UP = (pygame.K_w, pygame.K_UP)
KEYS_DOWN = (pygame.K_s, pygame.K_DOWN)
KEYS_JUMP = (pygame.K_SPACE, pygame.K_w, pygame.K_UP)
KEYS_INTERACT = (pygame.K_e,)
KEYS_INVENTORY = (pygame.K_i,)
KEYS_JOURNAL = (pygame.K_j,)
KEYS_MUTE = (pygame.K_m,)
KEYS_PAUSE = (pygame.K_ESCAPE,)
KEYS_CONFIRM = (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_e, pygame.K_SPACE)

# ---------------------------------------------------------------------------
# Farben für die Benutzeroberfläche
# ---------------------------------------------------------------------------
COLOR_TEXT = (232, 222, 205)
COLOR_TEXT_DIM = (150, 138, 132)
COLOR_ACCENT = (236, 92, 60)      # glühendes Rot (wie die Lava-Kanten)
COLOR_GOLD = (250, 200, 90)       # Fackelgelb
COLOR_ALIEN = (165, 100, 255)     # Alien-Lila
COLOR_BLUE = (100, 170, 255)      # Technik-Blau
COLOR_GOOD = (110, 230, 120)
COLOR_BAD = (240, 70, 60)
COLOR_UI_BG = (14, 10, 16)
COLOR_UI_BORDER = (96, 40, 38)
COLOR_SHADOW = (0, 0, 0)
