"""
Prozedurale Dekorations-Grafiken für alle vier Level.

Jede Funktion baut ein Sprite (Bild + optionales Leucht-Bild). Alle Funktionen
bekommen dieselben zwei Parameter:
    label – Variante (z. B. "2" für einen anderen Busch); daraus wird ein fester
            Zufalls-Startwert berechnet, damit es bei jedem Start gleich aussieht
    width – Breite in Tiles (für lange Dinge wie Rohre oder Kabel)

Außerdem stehen hier die Alien-Glyphen, die das finale Rätsel benutzt.
"""
import math
import random
import zlib

import pygame

from pixel_tools import (ALIEN, LED_GREEN, LED_RED, METAL, METAL_D, METAL_L, OLIVE, OUT, PAPER,
                         PAPER_D, RED, SLIME, SLIME_D, WOOD, WOOD_D, WOOD_L, YELLOW, Sprite,
                         darken, fill_rect, new_surface, put_pixel)
from settings import TILE
from ui.pixel_font import render as render_text


def _rng(name, label):
    """Fester Zufallsgenerator pro Sprite-Variante (gleiches Ergebnis bei jedem Start)."""
    return random.Random(zlib.crc32(f"{name}:{label}".encode()))


# ===========================================================================
# LEVEL 1 – Außengelände
# ===========================================================================
def bush(label, width):
    rng = _rng("bush", label)
    w, h = rng.randint(14, 22), rng.randint(9, 13)
    s = new_surface(w, h)
    colors = [(46, 60, 34), (58, 74, 40), (36, 48, 30), (72, 88, 50)]
    for _ in range(w * 3):
        x, y = rng.randint(1, w - 3), rng.randint(2, h - 2)
        if ((x - w / 2) / (w / 2)) ** 2 + ((y - h) / h) ** 2 < 1:
            fill_rect(s, rng.choice(colors), x, y, 2, 2)
    return Sprite(s)


def thornbush(label, width):
    rng = _rng("thorn", label)
    w, h = rng.randint(14, 20), rng.randint(10, 14)
    s = new_surface(w, h)
    for _ in range(rng.randint(5, 8)):   # trockene Äste vom Boden nach außen
        x0 = w // 2 + rng.randint(-2, 2)
        x1, y1 = rng.randint(0, w - 1), rng.randint(0, h // 2)
        pygame.draw.line(s, (96, 70, 46), (x0, h - 1), (x1, y1))
        put_pixel(s, (140, 110, 80), x1, y1)
    for _ in range(10):
        put_pixel(s, (170, 140, 100), rng.randint(0, w - 1), rng.randint(0, h - 2))
    return Sprite(s)


def stone_small(label, width):
    rng = _rng("pebble", label)
    w, h = rng.randint(6, 11), rng.randint(4, 6)
    s = new_surface(w, h)
    base = rng.choice([(70, 62, 62), (84, 66, 58), (60, 52, 56)])
    pygame.draw.ellipse(s, OUT, (0, 0, w, h))
    pygame.draw.ellipse(s, base, (1, 1, w - 2, h - 1))
    fill_rect(s, darken(base, 1.4), 2, 1, max(1, w // 3), 1)
    return Sprite(s)


def barrel_plain(label, width):
    rng = _rng("barrel", label)
    body = rng.choice([(70, 80, 50), (60, 70, 96), (120, 46, 38), (96, 88, 40)])
    s = new_surface(12, 15)
    fill_rect(s, OUT, 0, 0, 12, 15)
    fill_rect(s, body, 1, 1, 10, 14)
    fill_rect(s, darken(body, 1.35), 3, 1, 2, 14)
    for y in (4, 10):
        fill_rect(s, darken(body, 0.6), 1, y, 10, 1)
    if body[0] > 110:   # rotes Fass = Gefahrgut
        fill_rect(s, YELLOW, 5, 6, 3, 3)
    return Sprite(s)


def crate_small(label, width):
    rng = _rng("crate_s", label)
    military = rng.random() < 0.5
    color = OLIVE if military else WOOD
    s = new_surface(14, 12)
    fill_rect(s, darken(color, 0.6), 0, 0, 14, 12)
    fill_rect(s, color, 1, 1, 12, 10)
    fill_rect(s, darken(color, 1.3), 1, 1, 12, 1)
    if military:
        fill_rect(s, (200, 190, 150), 4, 5, 6, 2)
    else:
        pygame.draw.line(s, WOOD_D, (1, 1), (12, 10))
    return Sprite(s)


def sign_small(label, width):
    rng = _rng("sign", label)
    kind = rng.choice(["warn", "radiation", "stop"])
    s = new_surface(12, 20)
    fill_rect(s, WOOD_D, 5, 9, 2, 11)
    if kind == "warn":
        pygame.draw.polygon(s, OUT, [(6, 0), (12, 10), (0, 10)])
        pygame.draw.polygon(s, YELLOW, [(6, 2), (10, 9), (2, 9)])
        fill_rect(s, OUT, 6, 4, 1, 3)
        put_pixel(s, OUT, 6, 8)
    elif kind == "radiation":
        fill_rect(s, OUT, 0, 0, 12, 10)
        fill_rect(s, YELLOW, 1, 1, 10, 8)
        pygame.draw.circle(s, OUT, (6, 5), 3)
        put_pixel(s, YELLOW, 6, 5)
    else:
        pygame.draw.circle(s, OUT, (6, 5), 6)
        pygame.draw.circle(s, RED, (6, 5), 5)
        fill_rect(s, PAPER, 3, 5, 7, 1)
    return Sprite(s)


def barbed_coil(label, width):
    w = max(1, width) * TILE
    s = new_surface(w, 10)
    for x in range(0, w, 6):
        pygame.draw.ellipse(s, METAL_L, (x, 1, 8, 9), 1)
    for x in range(0, w, 3):
        put_pixel(s, (150, 150, 160), x, 0 if x % 2 else 9)
    return Sprite(s)


def floodlight(label, width):
    s, g = new_surface(14, 44), new_surface(14, 44)
    fill_rect(s, METAL_D, 6, 6, 2, 38)
    fill_rect(s, METAL, 2, 0, 10, 6)
    fill_rect(s, (255, 244, 200), 3, 3, 8, 2)
    fill_rect(g, (255, 244, 200), 3, 3, 8, 2)
    fill_rect(s, METAL, 3, 40, 8, 4)
    return Sprite(s, g)


def radio_mast(label, width):
    """Hoher Funkmast mit rotem Warnlicht (blinkt über die Licht-Daten)."""
    s, g = new_surface(24, 150), new_surface(24, 150)
    dark = (34, 32, 40)
    pygame.draw.line(s, dark, (2, 149), (10, 10), 2)
    pygame.draw.line(s, dark, (21, 149), (13, 10), 2)
    for y in range(18, 145, 14):
        k = (y - 10) / 140
        left, right = int(10 - 8 * k), int(13 + 8 * k)
        pygame.draw.line(s, dark, (left, y), (right, y + 12))
        pygame.draw.line(s, dark, (right, y), (left, y + 12))
    fill_rect(s, dark, 11, 0, 2, 12)
    for y in (20, 40):
        fill_rect(s, METAL, 5, y, 3, 6)
        fill_rect(s, METAL, 16, y + 6, 3, 6)
    fill_rect(s, LED_RED, 10, 0, 4, 3)
    fill_rect(g, LED_RED, 10, 0, 4, 3)
    return Sprite(s, g)


def trash_can(label, width):
    s = new_surface(12, 16)
    fill_rect(s, OUT, 1, 2, 10, 14)
    fill_rect(s, (80, 84, 88), 2, 3, 8, 13)
    for x in (3, 6, 9):
        fill_rect(s, (60, 62, 66), x, 4, 1, 11)
    fill_rect(s, (100, 104, 108), 0, 1, 12, 2)
    fill_rect(s, PAPER, 4, 0, 4, 1)
    return Sprite(s)


# ===========================================================================
# LEVEL 2 – Hangar
# ===========================================================================
def pipe_h(label, width):
    w = max(1, width) * TILE
    color = (70, 64, 60) if label != "blue" else (50, 64, 86)
    s = new_surface(w, 8)
    fill_rect(s, OUT, 0, 0, w, 8)
    fill_rect(s, color, 0, 1, w, 6)
    fill_rect(s, darken(color, 1.4), 0, 2, w, 1)
    for x in range(8, w, 32):
        fill_rect(s, darken(color, 0.7), x, 0, 3, 8)
    return Sprite(s)


def pipe_v(label, width):
    h = max(1, width) * TILE
    s = new_surface(8, h)
    fill_rect(s, OUT, 0, 0, 8, h)
    fill_rect(s, (70, 64, 60), 1, 0, 6, h)
    fill_rect(s, (98, 90, 84), 2, 0, 1, h)
    for y in range(6, h, 32):
        fill_rect(s, (50, 46, 44), 0, y, 8, 3)
    return Sprite(s)


def cable_bundle(label, width):
    """Durchhängende Kabelstränge unter der Decke."""
    w = max(1, width) * TILE
    s = new_surface(w, 16)
    for i, color in enumerate(((30, 28, 32), (120, 40, 36), (40, 60, 110))):
        sag = 8 + i * 2
        for x in range(w):
            t = x / max(1, w - 1)
            y = int(1 + i + sag * (1 - (2 * t - 1) ** 2))
            put_pixel(s, color, x, y)
    return Sprite(s)


def steel_beam(label, width):
    """Senkrechter Stahlträger (Doppel-T) als Hintergrund-Stütze."""
    h = max(1, width) * TILE
    s = new_surface(10, h)
    fill_rect(s, (36, 36, 44), 0, 0, 10, h)
    fill_rect(s, (50, 50, 60), 0, 0, 2, h)
    fill_rect(s, (50, 50, 60), 8, 0, 2, h)
    fill_rect(s, (28, 28, 34), 4, 0, 2, h)
    for y in range(4, h, 12):
        put_pixel(s, (80, 80, 92), 1, y)
        put_pixel(s, (80, 80, 92), 8, y)
    return Sprite(s)


def girder_h(label, width):
    """Fachwerk-Träger unter der Decke."""
    w = max(1, width) * TILE
    s = new_surface(w, 12)
    color = (44, 44, 54)
    fill_rect(s, color, 0, 0, w, 2)
    fill_rect(s, color, 0, 10, w, 2)
    for x in range(0, w, 12):
        pygame.draw.line(s, color, (x, 1), (x + 6, 10))
        pygame.draw.line(s, color, (x + 6, 10), (x + 12, 1))
    for x in range(0, w, 3):
        put_pixel(s, (66, 66, 78), x, 0)
    return Sprite(s)


def shelf_rack(label, width):
    rng = _rng("shelf", label)
    s = new_surface(30, 40)
    for x in (0, 28):
        fill_rect(s, METAL_D, x, 0, 2, 40)
    for y in (0, 13, 26, 38):
        fill_rect(s, METAL, 0, y, 30, 2)
    for y in (13, 26, 38):
        x = 3
        while x < 26:
            w, h = rng.randint(5, 9), rng.randint(4, 9)
            if x + w > 27:
                break
            color = rng.choice([WOOD, OLIVE, (90, 90, 100), (130, 120, 80)])
            fill_rect(s, color, x, y - h, w, h)
            fill_rect(s, darken(color, 0.7), x, y - h, w, 1)
            x += w + 1
    return Sprite(s)


def tool_rack(label, width):
    s = new_surface(22, 14)
    fill_rect(s, (58, 50, 44), 0, 0, 22, 14)
    for y in range(2, 14, 3):
        for x in range(2, 22, 3):
            put_pixel(s, (40, 34, 30), x, y)
    pygame.draw.line(s, METAL_L, (3, 2), (3, 11), 2)        # Schraubenschlüssel
    fill_rect(s, METAL_L, 2, 1, 4, 2)
    fill_rect(s, WOOD_L, 9, 4, 2, 8)                          # Hammer
    fill_rect(s, METAL, 7, 2, 6, 3)
    fill_rect(s, (180, 40, 36), 16, 3, 3, 6)                   # Zange
    fill_rect(s, METAL_L, 17, 9, 1, 3)
    return Sprite(s)


def monitor(label, width):
    rng = _rng("monitor", label)
    screen = rng.choice([(60, 200, 110), (80, 150, 255), (220, 170, 60)])
    s, g = new_surface(14, 13), new_surface(14, 13)
    fill_rect(s, OUT, 0, 0, 14, 11)
    fill_rect(s, (54, 54, 60), 1, 1, 12, 9)
    fill_rect(s, darken(screen, 0.5), 2, 2, 10, 6)
    fill_rect(g, darken(screen, 0.5), 2, 2, 10, 6)
    for y in (3, 5, 7):
        w = rng.randint(3, 8)
        fill_rect(s, screen, 3, y, w, 1)
        fill_rect(g, screen, 3, y, w, 1)
    fill_rect(s, METAL_D, 5, 11, 4, 2)
    return Sprite(s, g)


def warning_stripes(label, width):
    w = max(1, width) * TILE
    s = new_surface(w, 4)
    for x in range(w):
        color = YELLOW if (x // 4) % 2 == 0 else OUT
        fill_rect(s, color, x, 0, 1, 4)
    return Sprite(s)


def hangar_sign(label, width):
    text = render_text(label or "HANGAR 18", (210, 200, 170), scale=1)
    s = new_surface(text.get_width() + 10, 15)
    fill_rect(s, OUT, 0, 0, s.get_width(), 15)
    fill_rect(s, (60, 56, 50), 1, 1, s.get_width() - 2, 13)
    s.blit(text, (5, 3))
    return Sprite(s)


# ===========================================================================
# LEVEL 3 – Labor
# ===========================================================================
_LIQUIDS = {"green": (90, 230, 120), "blue": (90, 170, 255), "purple": (180, 100, 255)}


def lab_tank(label, width):
    """Glasbehälter mit leuchtender Flüssigkeit (und etwas darin...)."""
    liquid = _LIQUIDS.get(label, _LIQUIDS["green"])
    s, g = new_surface(16, 34), new_surface(16, 34)
    fill_rect(s, METAL_D, 0, 0, 16, 4)
    fill_rect(s, METAL_D, 0, 30, 16, 4)
    fill_rect(s, (30, 40, 44), 1, 4, 14, 26)
    fill_rect(s, darken(liquid, 0.45), 2, 9, 12, 21)
    fill_rect(g, darken(liquid, 0.45), 2, 9, 12, 21)
    fill_rect(g, darken(liquid, 0.8), 2, 9, 12, 1)
    pygame.draw.ellipse(s, darken(liquid, 0.25), (5, 14, 6, 10))   # Umriss eines Wesens
    pygame.draw.ellipse(s, darken(liquid, 0.25), (4, 11, 8, 6))
    for x, y in ((4, 25), (10, 20), (7, 13)):
        put_pixel(s, liquid, x, y)
        put_pixel(g, liquid, x, y)
    fill_rect(s, (150, 170, 180), 3, 5, 1, 24)
    return Sprite(s, g)


def broken_tube(label, width):
    s, g = new_surface(18, 22), new_surface(18, 22)
    fill_rect(s, METAL_D, 1, 18, 16, 4)
    pygame.draw.polygon(s, (40, 56, 60), [(3, 18), (4, 8), (7, 12), (9, 5), (12, 11),
                                         (14, 7), (15, 18)])
    for x in range(0, 18):
        if x % 3 != 1:
            put_pixel(s, SLIME, x, 21)
            put_pixel(g, darken(SLIME, 0.6), x, 21)
    for x, y in ((2, 16), (16, 14), (6, 19)):
        put_pixel(s, (170, 200, 210), x, y)
    return Sprite(s, g)


def lab_desk(label, width):
    s, g = new_surface(32, 20), new_surface(32, 20)
    fill_rect(s, (70, 76, 78), 0, 10, 32, 2)
    fill_rect(s, METAL_D, 1, 12, 2, 8)
    fill_rect(s, METAL_D, 29, 12, 2, 8)
    fill_rect(s, METAL_D, 18, 12, 10, 6)
    fill_rect(s, METAL, 3, 2, 3, 8)              # Mikroskop
    fill_rect(s, METAL, 2, 8, 6, 2)
    fill_rect(s, METAL_L, 5, 1, 3, 2)
    for x, color in ((12, (90, 230, 120)), (16, (180, 100, 255)), (21, (90, 170, 255))):
        fill_rect(s, (150, 170, 180), x, 4, 3, 6)   # Kolben
        fill_rect(s, color, x, 7, 3, 3)
        fill_rect(g, darken(color, 0.6), x, 7, 3, 3)
    fill_rect(s, PAPER, 25, 8, 5, 2)
    return Sprite(s, g)


def file_cabinet(label, width):
    s = new_surface(14, 26)
    fill_rect(s, OUT, 0, 0, 14, 26)
    fill_rect(s, (64, 70, 68), 1, 1, 12, 25)
    for y in (1, 9, 17):
        fill_rect(s, (84, 92, 88), 1, y, 12, 1)
        fill_rect(s, METAL_L, 5, y + 3, 4, 1)
        fill_rect(s, PAPER, 5, y + 5, 4, 1)
    if label == "open":
        fill_rect(s, (40, 44, 42), 1, 9, 12, 7)
        fill_rect(s, PAPER, 3, 10, 8, 3)
    return Sprite(s)


def warning_light(label, width):
    s, g = new_surface(8, 7), new_surface(8, 7)
    fill_rect(s, METAL_D, 0, 0, 8, 2)
    color = LED_RED if label != "yellow" else YELLOW
    fill_rect(s, color, 1, 2, 6, 5)
    fill_rect(g, color, 1, 2, 6, 5)
    return Sprite(s, g)


def generator(label, width):
    """Der große Notstrom-Generator (Level 3). label "on" = läuft."""
    on = label == "on"
    s, g = new_surface(52, 40), new_surface(52, 40)
    fill_rect(s, OUT, 0, 6, 52, 34)
    fill_rect(s, (58, 66, 60), 1, 7, 50, 32)
    fill_rect(s, (76, 86, 78), 1, 7, 50, 2)
    pygame.draw.circle(s, OUT, (14, 23), 11)               # Schwungrad
    pygame.draw.circle(s, METAL, (14, 23), 10)
    for angle in range(0, 360, 60):
        rad = math.radians(angle + (30 if on else 0))
        pygame.draw.line(s, METAL_D, (14, 23), (14 + 9 * math.cos(rad), 23 + 9 * math.sin(rad)))
    fill_rect(s, (24, 30, 26), 30, 11, 18, 10)               # Anzeige
    screen = (70, 230, 110) if on else (200, 50, 40)
    fill_rect(s, darken(screen, 0.6), 31, 12, 16, 8)
    fill_rect(g, darken(screen, 0.6), 31, 12, 16, 8)
    text = render_text("115", screen)
    s.blit(text, (32, 12))
    g.blit(text, (32, 12))
    fill_rect(s, (24, 30, 26), 30, 26, 18, 9)                # Brennstoffschacht
    fill_rect(s, (150, 110, 255) if on else (40, 36, 46), 34, 28, 10, 5)
    if on:
        fill_rect(g, (150, 110, 255), 34, 28, 10, 5)
    fill_rect(s, METAL_D, 20, 0, 6, 7)                       # Auspuff
    return Sprite(s, g)


def wiring_box(label, width):
    done = label == "done"
    s, g = new_surface(14, 18), new_surface(14, 18)
    fill_rect(s, OUT, 0, 0, 14, 18)
    fill_rect(s, METAL, 1, 1, 12, 16)
    fill_rect(s, (20, 16, 18), 2, 4, 10, 12)
    for i, color in enumerate((RED, (60, 100, 220), YELLOW, (60, 180, 80))):
        if done:
            fill_rect(s, color, 3 + i * 2, 5, 1, 10)
        else:
            pygame.draw.line(s, color, (3 + i * 2, 5), (2 + i * 3, 10 + i))
    led = LED_GREEN if done else LED_RED
    fill_rect(s, led, 10, 2, 2, 1)
    fill_rect(g, led, 10, 2, 2, 1)
    return Sprite(s, g)


def fuel_cabinet(label, width):
    opened = label == "open"
    s, g = new_surface(20, 32), new_surface(20, 32)
    fill_rect(s, OUT, 0, 0, 20, 32)
    fill_rect(s, (70, 72, 60), 1, 1, 18, 31)
    if opened:
        fill_rect(s, (16, 14, 18), 2, 2, 16, 28)
        fill_rect(s, (60, 60, 56), 2, 18, 16, 1)
    else:
        fill_rect(s, YELLOW, 5, 6, 10, 10)
        pygame.draw.circle(s, OUT, (10, 11), 4)
        put_pixel(s, YELLOW, 10, 11)
        for i in range(3):
            fill_rect(s, (50, 52, 44), 3, 20 + i * 3, 14, 1)
    fill_rect(s, LED_GREEN if opened else LED_RED, 16, 3, 2, 2)
    fill_rect(g, LED_GREEN if opened else LED_RED, 16, 3, 2, 2)
    return Sprite(s, g)


def calendar(label, width):
    s = new_surface(16, 18)
    fill_rect(s, PAPER, 0, 2, 16, 16)
    fill_rect(s, RED, 0, 2, 16, 3)
    fill_rect(s, METAL_D, 7, 0, 2, 3)
    for row in range(4):
        for col in range(5):
            put_pixel(s, PAPER_D, 2 + col * 3, 7 + row * 3)
    for (col, row, color) in ((0, 0, RED), (1, 1, (40, 80, 220)), (4, 2, (40, 160, 60))):
        pygame.draw.circle(s, color, (2 + col * 3, 7 + row * 3), 2, 1)
    return Sprite(s)


def security_cam(label, width):
    s, g = new_surface(14, 9), new_surface(14, 9)
    fill_rect(s, METAL_D, 5, 0, 3, 3)
    fill_rect(s, METAL, 1, 3, 12, 5)
    fill_rect(s, OUT, 0, 4, 2, 3)
    fill_rect(s, LED_RED, 11, 4, 2, 2)
    fill_rect(g, LED_RED, 11, 4, 2, 2)
    return Sprite(s, g)


def vent_boards(label, width):
    """Zugenagelter Durchgang. label "open" = Bretter abgerissen."""
    s = new_surface(16, 32)
    fill_rect(s, OUT, 0, 0, 16, 32)
    fill_rect(s, (10, 12, 12), 2, 1, 12, 31)
    if label != "open":
        for y in (4, 12, 20, 27):
            pygame.draw.line(s, WOOD, (0, y), (15, y + 3), 3)
            put_pixel(s, METAL_L, 2, y + 1)
            put_pixel(s, METAL_L, 13, y + 3)
    else:
        pygame.draw.line(s, WOOD_D, (1, 30), (8, 26), 2)
    return Sprite(s)


def stair_door(label, width):
    """Schwere Tür zum Treppenhaus. label "on" = Strom da."""
    on = label == "on"
    s, g = new_surface(22, 34), new_surface(22, 34)
    fill_rect(s, OUT, 0, 0, 22, 34)
    fill_rect(s, (60, 66, 64), 1, 4, 20, 30)
    fill_rect(s, (44, 48, 46), 10, 4, 2, 30)
    for y in range(8, 32, 6):
        put_pixel(s, METAL_L, 3, y)
        put_pixel(s, METAL_L, 18, y)
    text = render_text("B4", (200, 200, 180))
    s.blit(text, (11 - text.get_width() // 2, 12))
    lamp = LED_GREEN if on else LED_RED
    fill_rect(s, lamp, 8, 1, 6, 2)
    fill_rect(g, lamp, 8, 1, 6, 2)
    return Sprite(s, g)


def cover_crates(label, width):
    """Gestapelte Metallkisten: Deckung vor Kamera, Wachen und Drohnen (Vordergrund)."""
    s = new_surface(32, 26)
    for x, y, w, h in ((0, 10, 18, 16), (16, 12, 16, 14), (4, 0, 14, 11)):
        fill_rect(s, OUT, x, y, w, h)
        fill_rect(s, (62, 70, 72), x + 1, y + 1, w - 2, h - 2)
        fill_rect(s, (84, 94, 96), x + 1, y + 1, w - 2, 1)
        fill_rect(s, YELLOW, x + 3, y + h // 2, w - 6, 1)
    return Sprite(s)


def slime_puddle(label, width):
    rng = _rng("puddle", label)
    w = rng.randint(10, 22)
    s, g = new_surface(w, 3), new_surface(w, 3)
    for x in range(w):
        h = 1 if x in (0, w - 1) else rng.choice((1, 2, 2))
        fill_rect(s, SLIME_D, x, 3 - h, 1, h)
        if rng.random() < 0.4:
            put_pixel(s, SLIME, x, 3 - h)
            put_pixel(g, darken(SLIME, 0.55), x, 3 - h)
    return Sprite(s, g)


# ===========================================================================
# LEVEL 4 – Containment
# ===========================================================================
_FLESH = [(70, 30, 60), (88, 40, 74), (54, 22, 46)]
_VEIN = (240, 100, 210)


def cocoon(label, width):
    """Hängender Kokon. label "open" = aufgeschnitten, Z schaut heraus."""
    s, g = new_surface(20, 30), new_surface(20, 30)
    rng = _rng("cocoon", label)
    fill_rect(s, (50, 22, 46), 9, 0, 2, 4)
    pygame.draw.ellipse(s, OUT, (1, 3, 18, 27))
    pygame.draw.ellipse(s, _FLESH[1], (2, 4, 16, 25))
    for _ in range(6):
        x, y = rng.randint(4, 15), rng.randint(7, 26)
        put_pixel(s, _VEIN, x, y)
        put_pixel(g, darken(_VEIN, 0.6), x, y)
    if label == "open":
        pygame.draw.ellipse(s, (16, 6, 16), (5, 9, 10, 16))
        pygame.draw.ellipse(s, (150, 156, 164), (6, 11, 8, 9))     # Kopf von Z
        fill_rect(s, OUT, 7, 14, 2, 3)                              # große Augen
        fill_rect(s, OUT, 11, 14, 2, 3)
        put_pixel(g, (180, 220, 255), 7, 14)
        put_pixel(g, (180, 220, 255), 11, 14)
    else:
        pygame.draw.ellipse(s, darken(_FLESH[1], 1.3), (6, 8, 4, 10))
    return Sprite(s, g)


def cover_growth(label, width):
    """Fleischige Wucherung: Deckung vor dem fremden Wächter in Ebene 4 (Vordergrund).

    Gleich groß wie cover_crates, damit man genauso gut dahinter verschwinden kann.
    """
    s, g = new_surface(32, 26), new_surface(32, 26)
    rng = _rng("growth", label)
    # drei überlappende Klumpen (links, rechts, oben in der Mitte)
    for x, y, w, h in ((0, 9, 18, 17), (14, 11, 18, 15), (6, 0, 18, 18)):
        pygame.draw.ellipse(s, OUT, (x, y, w, h))
        pygame.draw.ellipse(s, _FLESH[rng.randint(0, 2)], (x + 1, y + 1, w - 2, h - 2))
        pygame.draw.ellipse(s, darken(_FLESH[1], 1.3), (x + 4, y + 3, w // 3, h // 4))
    fill_rect(s, OUT, 0, 25, 32, 1)   # flacher Fuß, damit sie fest am Boden sitzt
    # leuchtende Adern (damit man die Deckung auch im Dunkeln erkennt)
    for _ in range(9):
        x, y = rng.randint(5, 26), rng.randint(6, 22)
        for dx, dy in ((0, 0), (1, 1), (2, 1)):
            put_pixel(s, _VEIN, x + dx, y + dy)
            put_pixel(g, darken(_VEIN, 0.7), x + dx, y + dy)
    return Sprite(s, g)


def tentacle(label, width):
    rng = _rng("tentacle", label)
    h = rng.randint(24, 40)
    s = new_surface(14, h)
    phase = rng.random() * 6
    for y in range(h):
        k = y / h
        x = int(7 + 4 * math.sin(k * 5 + phase) * (1 - k))
        w = max(1, int(5 * k) + 1)
        fill_rect(s, _FLESH[0], x - w // 2, y, w, 1)
        if y % 5 == 0 and w > 2:
            put_pixel(s, (160, 110, 150), x, y)    # Saugnäpfe
    return Sprite(s)


def vine_hang(label, width):
    rng = _rng("vine", label)
    h = rng.randint(18, 44)
    s, g = new_surface(6, h + 4), new_surface(6, h + 4)
    for y in range(h):
        x = 2 + int(1.5 * math.sin(y * 0.3 + rng.random()))
        put_pixel(s, (40, 90, 54), x, y)
    color = rng.choice([(110, 255, 150), (180, 110, 255)])
    fill_rect(s, color, 1, h, 3, 3)
    fill_rect(g, color, 1, h, 3, 3)
    return Sprite(s, g)


def mushroom(label, width):
    rng = _rng("mushroom", label)
    color = rng.choice([(170, 100, 255), (110, 255, 150), (255, 120, 210)])
    s, g = new_surface(14, 12), new_surface(14, 12)
    for _ in range(rng.randint(2, 4)):
        x, h = rng.randint(2, 11), rng.randint(3, 8)
        fill_rect(s, (180, 170, 190), x, 12 - h, 1, h)
        w = rng.randint(3, 5)
        fill_rect(s, color, x - w // 2, 12 - h - 2, w, 2)
        fill_rect(g, darken(color, 0.8), x - w // 2, 12 - h - 2, w, 2)
    return Sprite(s, g)


def spore_pod(label, width):
    s, g = new_surface(12, 16), new_surface(12, 16)
    fill_rect(s, (40, 90, 54), 5, 9, 2, 7)
    pygame.draw.ellipse(s, OUT, (1, 0, 10, 11))
    pygame.draw.ellipse(s, (60, 40, 80), (2, 1, 8, 9))
    pygame.draw.ellipse(s, ALIEN, (4, 3, 4, 5))
    pygame.draw.ellipse(g, ALIEN, (4, 3, 4, 5))
    return Sprite(s, g)


def alien_machine(label, width):
    rng = _rng("machine", label)
    s, g = new_surface(26, 32), new_surface(26, 32)
    pygame.draw.polygon(s, OUT, [(2, 32), (4, 6), (13, 0), (22, 6), (24, 32)])
    pygame.draw.polygon(s, (36, 44, 52), [(3, 31), (5, 7), (13, 1), (21, 7), (23, 31)])
    for _ in range(4):
        x, y = rng.randint(7, 17), rng.randint(8, 26)
        color = rng.choice([(110, 255, 150), (170, 100, 255)])
        fill_rect(s, color, x, y, 3, 2)
        fill_rect(g, color, x, y, 3, 2)
    pygame.draw.line(s, (60, 26, 56), (0, 20), (5, 14), 2)     # Ranke umwickelt die Maschine
    pygame.draw.line(s, (60, 26, 56), (26, 24), (20, 16), 2)
    return Sprite(s, g)


def eggs(label, width):
    rng = _rng("eggs", label)
    s, g = new_surface(22, 12), new_surface(22, 12)
    for i in range(5):
        x, h = 1 + i * 4 + rng.randint(-1, 1), rng.randint(7, 11)
        pygame.draw.ellipse(s, OUT, (x, 12 - h, 6, h))
        pygame.draw.ellipse(s, (110, 70, 100), (x + 1, 13 - h, 4, h - 1))
        put_pixel(g, (200, 140, 255), x + 2, 12 - h // 2)
    return Sprite(s, g)


def backpack(label, width):
    s = new_surface(12, 12)
    fill_rect(s, OUT, 1, 1, 10, 11)
    fill_rect(s, (60, 80, 120), 2, 2, 8, 9)
    fill_rect(s, (80, 100, 140), 2, 2, 8, 2)
    fill_rect(s, (40, 50, 80), 4, 6, 4, 3)
    if label == "open":
        fill_rect(s, (20, 20, 26), 3, 2, 6, 3)
    return Sprite(s)


def printout_frame(label, width):
    """Gerahmter Ausdruck des Wow!-Signals."""
    s = new_surface(22, 16)
    fill_rect(s, WOOD_D, 0, 0, 22, 16)
    fill_rect(s, PAPER, 2, 2, 18, 12)
    for y in range(4, 13, 2):
        fill_rect(s, PAPER_D, 3, y, 16, 1)
    pygame.draw.ellipse(s, RED, (6, 6, 10, 5), 1)
    return Sprite(s)


def glyph_wall(label, width):
    """Steintafel mit der Glyphen-Legende (Glyphe -> Name)."""
    s, g = new_surface(44, 30), new_surface(44, 30)
    fill_rect(s, OUT, 0, 0, 44, 30)
    fill_rect(s, (44, 34, 52), 1, 1, 42, 28)
    for i, name in enumerate(GLYPH_NAMES[:12]):
        x, y = 3 + (i % 6) * 7, 4 + (i // 6) * 13
        draw_glyph(s, name, x, y, 6, (160, 110, 220))
        draw_glyph(g, name, x, y, 6, (120, 70, 180))
    return Sprite(s, g)


def glyph_console(label, width):
    done = label == "done"
    s, g = new_surface(26, 30), new_surface(26, 30)
    pygame.draw.polygon(s, OUT, [(4, 30), (6, 12), (20, 12), (22, 30)])
    pygame.draw.polygon(s, (40, 46, 58), [(5, 29), (7, 13), (19, 13), (21, 29)])
    fill_rect(s, OUT, 0, 4, 26, 10)
    color = (110, 255, 150) if done else (170, 100, 255)
    fill_rect(s, darken(color, 0.4), 1, 5, 24, 8)
    fill_rect(g, darken(color, 0.4), 1, 5, 24, 8)
    for i, name in enumerate(("spirale", "auge", "welle")):
        draw_glyph(s, name, 3 + i * 8, 6, 5, color)
        draw_glyph(g, name, 3 + i * 8, 6, 5, color)
    return Sprite(s, g)


def core(label, width):
    """Der Signal-Kern: Quelle des Summens. label "off" = abgeschaltet."""
    off = label == "off"
    s, g = new_surface(44, 70), new_surface(44, 70)
    fill_rect(s, OUT, 4, 60, 36, 10)
    fill_rect(s, (40, 30, 50), 5, 61, 34, 9)
    crystal = [(22, 0), (34, 20), (30, 60), (14, 60), (10, 20)]
    color = (80, 80, 96) if off else (190, 110, 255)
    pygame.draw.polygon(s, OUT, crystal)
    pygame.draw.polygon(s, darken(color, 0.55), [(22, 2), (32, 20), (29, 58), (15, 58),
                                                 (12, 20)])
    pygame.draw.line(s, color, (22, 4), (20, 56))
    if not off:
        pygame.draw.polygon(g, darken(color, 0.55), [(22, 2), (32, 20), (29, 58), (15, 58),
                                                     (12, 20)])
        pygame.draw.line(g, (255, 220, 255), (22, 4), (20, 56))
    for x in (2, 38):   # Ranken, die den Kern halten
        pygame.draw.line(s, (60, 26, 56), (x + 2, 62), (22 + (x - 20) // 3, 30), 3)
    return Sprite(s, g)


# ===========================================================================
# ALIEN-GLYPHEN (finales Rätsel)
# ===========================================================================
GLYPH_NAMES = ["spirale", "auge", "dreizack", "welle", "haken", "stern",
               "mond", "kreuz", "raute", "dreieck", "ring", "blitz"]


def draw_glyph(surface, name, x, y, size, color):
    """Zeichnet eine Alien-Glyphe in ein Quadrat (x, y, size, size)."""
    s = size
    cx, cy = x + s // 2, y + s // 2
    r = max(2, s // 2 - 1)
    lw = 1 if s < 12 else 2
    if name == "spirale":   # zwei volle Windungen von innen nach außen
        points = [(cx + math.cos(t * 0.42) * r * t / 30, cy + math.sin(t * 0.42) * r * t / 30)
                  for t in range(0, 31)]
        pygame.draw.lines(surface, color, False, points, lw)
    elif name == "auge":
        pygame.draw.ellipse(surface, color, (x, cy - r // 2, s, r + 1), lw)
        pygame.draw.circle(surface, color, (cx, cy), max(1, r // 3))
    elif name == "dreizack":
        pygame.draw.line(surface, color, (cx, y), (cx, y + s - 1), lw)
        pygame.draw.line(surface, color, (x, y + s // 3), (x + s - 1, y + s // 3), lw)
        pygame.draw.line(surface, color, (x, y), (x, y + s // 3), lw)
        pygame.draw.line(surface, color, (x + s - 1, y), (x + s - 1, y + s // 3), lw)
    elif name == "welle":
        points = [(x + i, cy + math.sin(i / s * 2 * math.pi * 1.5) * r * 0.8) for i in range(s)]
        pygame.draw.lines(surface, color, False, points, lw)
    elif name == "haken":   # wie ein großes "J"
        right = x + s - 2
        pygame.draw.lines(surface, color, False,
                          [(right, y), (right, y + s - 4), (right - 2, y + s - 1),
                           (x + 3, y + s - 1), (x + 1, y + s - 4)], lw)
    elif name == "stern":
        for angle in range(0, 180, 45):
            rad = math.radians(angle)
            dx, dy = math.cos(rad) * r, math.sin(rad) * r
            pygame.draw.line(surface, color, (cx - dx, cy - dy), (cx + dx, cy + dy), lw)
    elif name == "mond":    # Sichel: äußerer und innerer Halbkreis
        angles = [math.pi * 0.5 + math.pi * i / 10 for i in range(11)]
        outer = [(cx + r * math.cos(a), cy + r * math.sin(a)) for a in angles]
        inner = [(cx + 0.35 * r * math.cos(a), cy + r * math.sin(a)) for a in reversed(angles)]
        pygame.draw.polygon(surface, color, outer + inner, lw)
    elif name == "kreuz":
        pygame.draw.line(surface, color, (x, y), (x + s - 1, y + s - 1), lw)
        pygame.draw.line(surface, color, (x + s - 1, y), (x, y + s - 1), lw)
    elif name == "raute":
        pygame.draw.polygon(surface, color, [(cx, y), (x + s - 1, cy), (cx, y + s - 1), (x, cy)],
                            lw)
    elif name == "dreieck":
        pygame.draw.polygon(surface, color, [(cx, y), (x + s - 1, y + s - 1), (x, y + s - 1)], lw)
    elif name == "ring":
        pygame.draw.circle(surface, color, (cx, cy), r, lw)
        pygame.draw.circle(surface, color, (cx, cy), max(1, r // 3), lw)
    elif name == "blitz":
        pygame.draw.lines(surface, color, False, [(cx + r // 2, y), (x + 1, cy), (x + s - 2, cy),
                                                  (cx - r // 2, y + s - 1)], lw)


# Name in den Leveldaten -> Bau-Funktion
DECOR_BUILDERS = {
    "bush": bush, "thornbush": thornbush, "stone_small": stone_small,
    "barrel_plain": barrel_plain, "crate_small": crate_small, "sign_small": sign_small,
    "barbed_coil": barbed_coil, "floodlight": floodlight, "radio_mast": radio_mast,
    "trash_can": trash_can,
    "pipe_h": pipe_h, "pipe_v": pipe_v, "cable_bundle": cable_bundle, "steel_beam": steel_beam,
    "girder_h": girder_h, "shelf_rack": shelf_rack, "tool_rack": tool_rack, "monitor": monitor,
    "warning_stripes": warning_stripes, "hangar_sign": hangar_sign,
    "lab_tank": lab_tank, "broken_tube": broken_tube, "lab_desk": lab_desk,
    "file_cabinet": file_cabinet, "warning_light": warning_light, "generator": generator,
    "wiring_box": wiring_box, "fuel_cabinet": fuel_cabinet, "calendar": calendar,
    "security_cam": security_cam, "vent_boards": vent_boards, "stair_door": stair_door,
    "slime_puddle": slime_puddle, "cover_crates": cover_crates, "cover_growth": cover_growth,
    "cocoon": cocoon, "tentacle": tentacle, "vine_hang": vine_hang, "mushroom": mushroom,
    "spore_pod": spore_pod, "alien_machine": alien_machine, "eggs": eggs, "backpack": backpack,
    "printout_frame": printout_frame, "glyph_wall": glyph_wall, "glyph_console": glyph_console,
    "core": core,
}
