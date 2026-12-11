"""
Prozedurale Pixel-Art: Alle Grafiken des Spiels werden hier im Code erzeugt.

Es gibt keine Bilddateien und damit auch keine Lizenzprobleme. Stattdessen
werden Tiles, Hintergründe, Spielerfigur, Objekte und Icons mit einfachen
Zeichenbefehlen (Rechtecke, Pixel, Kreise) und Zufallszahlen gebaut.

Wichtiges Prinzip "Glow-Ebene":
Viele Grafiken bestehen aus zwei Bildern: dem normalen Bild (image) und einem
Leucht-Bild (glow). Das normale Bild wird später von der Dunkelheit
abgedunkelt, das Leucht-Bild wird danach gezeichnet und bleibt hell.
So glühen Lava-Kanten, LEDs und Flammen auch im Dunkeln.
"""
import math
import random

import pygame

from settings import HEIGHT, LADDER_TILES, PLATFORM_TILES, SOLID_TILES, TILE, WIDTH
from pixel_tools import (LED_GREEN, LED_RED, METAL, METAL_D, METAL_L, OLIVE, OLIVE_D, OLIVE_L,
                         OUT, PAPER, PAPER_D, RED, RED_L, WOOD, WOOD_D, WOOD_L, YELLOW, Sprite,
                         darken, fill_rect, from_strings, lerp_color, new_surface, put_pixel)
from assets_decor import DECOR_BUILDERS
from ui.pixel_font import render as render_text


# ---------------------------------------------------------------------------
# Farbpaletten pro Level-Thema ("palette" im look-Block der Leveldaten)
#
# ambient_tint: Farbe der Grundhelligkeit. Wie hell sie wirklich ist, bestimmt
#               der "darkness"-Wert aus den Leveldaten (0 = hell, 1 = schwarz).
# ---------------------------------------------------------------------------
_GREEN_SLIME = [(70, 150, 60), (100, 195, 80), (150, 240, 120)]

THEMES = {
    # Level 1: Wüstennacht – warm, natürlich
    "desert": {
        "rock": [(54, 36, 32), (66, 44, 38), (46, 30, 28), (74, 50, 42)],
        "speck": (140, 56, 36), "glow": (240, 122, 66), "edge": (198, 80, 48),
        "outline": (20, 13, 14),
        "metal": [(60, 58, 64), (72, 70, 76), (50, 48, 54)],
        "back_wall": (30, 24, 28),
        "moss": [(46, 72, 38), (34, 56, 32), (70, 100, 52)],
        "moss_chance": 0.10, "plant_chance": 0.07,
        "plant_colors": [(200, 120, 255), (130, 180, 255)],
        "slime": _GREEN_SLIME,
        "ambient_tint": (98, 92, 154),
    },
    # Level 2: Hangar – Metall, Beton, kaltes Licht
    "hangar": {
        "rock": [(40, 30, 34), (50, 36, 40), (34, 26, 30), (58, 42, 44)],
        "speck": (122, 36, 36), "glow": (232, 66, 50), "edge": (182, 50, 44),
        "outline": (14, 10, 12),
        "metal": [(46, 46, 56), (56, 56, 66), (38, 38, 48)],
        "back_wall": (22, 19, 26),
        "moss": [(40, 72, 40), (28, 54, 32), (62, 98, 56)],
        "moss_chance": 0.12, "plant_chance": 0.03,
        "plant_colors": [(170, 90, 255), (90, 150, 255)],
        "slime": _GREEN_SLIME,
        "ambient_tint": (108, 100, 140),
    },
    # Level 3: Labor – grünlicher Schimmer, erste Schleimspuren
    "lab": {
        "rock": [(34, 40, 38), (42, 50, 46), (28, 34, 32), (50, 58, 52)],
        "speck": (60, 120, 80), "glow": (110, 230, 120), "edge": (70, 160, 90),
        "outline": (10, 14, 12),
        "metal": [(44, 52, 50), (54, 64, 60), (36, 42, 40)],
        "back_wall": (16, 22, 20),
        "moss": [(40, 90, 50), (28, 64, 38), (70, 130, 70)],
        "moss_chance": 0.25, "plant_chance": 0.05,
        "plant_colors": [(120, 255, 150), (170, 100, 255)],
        "slime": [(70, 160, 70), (110, 210, 90), (170, 255, 130)],
        "ambient_tint": (80, 124, 104),
    },
    # Level 4: Containment – organisch, fremdartig, lila und grün
    "alien": {
        "rock": [(40, 24, 44), (50, 30, 56), (32, 18, 36), (60, 36, 66)],
        "speck": (150, 60, 170), "glow": (200, 90, 255), "edge": (140, 60, 190),
        "outline": (12, 6, 14),
        "metal": [(30, 40, 46), (38, 50, 58), (24, 32, 38)],
        "back_wall": (20, 11, 22),
        "organic": [(70, 30, 60), (88, 40, 74), (54, 22, 46), (100, 46, 80)],
        "vein": (240, 100, 210),
        "moss": [(60, 140, 80), (40, 100, 60), (110, 200, 110)],
        "moss_chance": 0.35, "plant_chance": 0.16,
        "plant_colors": [(170, 100, 255), (110, 255, 150), (255, 120, 220)],
        "slime": [(90, 190, 80), (140, 240, 110), (200, 255, 170)],
        "ambient_tint": (130, 84, 160),
    },
}


def ambient_color(theme_name, darkness):
    """Grundhelligkeit eines Levels aus Palette und darkness-Wert (0..1)."""
    tint = THEMES[theme_name]["ambient_tint"]
    return tuple(int(c * (1 - darkness)) for c in tint)


# ===========================================================================
# TILES
# ===========================================================================
def render_tiles(grid, theme_name, seed=1, slime=0.0, wet=False):
    """Zeichnet die komplette Tilemap eines Levels in zwei große Bilder.

    slime: 0..1 – wie viel Schleim an Kanten klebt und von Decken tropft
    wet:   True – nasser Glanz und Pfützen (bei Regen)

    Rückgabe: (tiles, glow, plant_lights, drip_points)
        tiles        – normales Bild aller Tiles inkl. Moos, Pflanzen, Schleim
        glow         – nur die leuchtenden Pixel (glühende Kanten, Blüten)
        plant_lights – Lichtquellen (x, y, radius, farbe) für leuchtende Pflanzen
        drip_points  – Stellen (x, y), an denen Schleim heruntertropft
    """
    theme = THEMES[theme_name]
    rows, cols = len(grid), len(grid[0])
    tiles = new_surface(cols * TILE, rows * TILE)
    glow = new_surface(cols * TILE, rows * TILE)
    rng = random.Random(seed)
    plant_lights = []
    drip_points = []

    def is_solid(tx, ty):
        if tx < 0 or tx >= cols or ty < 0 or ty >= rows:
            return True   # außerhalb der Karte gilt als Fels (keine Kanten am Rand)
        return grid[ty][tx] in SOLID_TILES

    def is_air(tx, ty):
        if tx < 0 or tx >= cols or ty < 0 or ty >= rows:
            return False
        return grid[ty][tx] not in SOLID_TILES and grid[ty][tx] not in PLATFORM_TILES

    depth = _depth_map(grid, rows, cols)

    # 1. Durchgang: Rückwände (auch hinter Holzplattformen in Innenräumen)
    for ty in range(rows):
        for tx in range(cols):
            char = grid[ty][tx]
            indoor_platform = char in PLATFORM_TILES + LADDER_TILES and any(
                0 <= tx + dx < cols and 0 <= ty + dy < rows and grid[ty + dy][tx + dx] == "w"
                for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)))
            if char == "w" or indoor_platform:
                _draw_back_wall(tiles, tx * TILE, ty * TILE, rng, theme)

    # 2. Durchgang: feste Tiles und Plattformen
    for ty in range(rows):
        for tx in range(cols):
            char = grid[ty][tx]
            x, y = tx * TILE, ty * TILE
            sides = {
                "top": not is_solid(tx, ty - 1),
                "bottom": not is_solid(tx, ty + 1),
                "left": not is_solid(tx - 1, ty),
                "right": not is_solid(tx + 1, ty),
            }
            if char == "#":
                _draw_rock_tile(tiles, glow, x, y, sides, rng, theme, depth[ty][tx])
            elif char == "B":
                _draw_metal_tile(tiles, glow, x, y, sides, rng, theme)
            elif char == "O":
                _draw_organic_tile(tiles, glow, x, y, sides, rng, theme, depth[ty][tx])
            elif char == "F":
                top_of_fence = ty == 0 or grid[ty - 1][tx] != "F"
                _draw_fence_tile(tiles, glow, x, y, top_of_fence)
            elif char == "-":
                _draw_platform(tiles, x, y, rng)
            elif char in LADDER_TILES:
                top_of_ladder = ty == 0 or grid[ty - 1][tx] not in LADDER_TILES
                if theme_name == "alien":
                    _draw_vine_ladder(tiles, glow, x, y, top_of_ladder, theme)
                else:
                    _draw_ladder(tiles, glow, x, y, top_of_ladder)

    # 3. Durchgang: Moos, Schleim und Nässe an Kanten, Pflanzen auf Kanten
    for ty in range(rows):
        for tx in range(cols):
            char = grid[ty][tx]
            x, y = tx * TILE, ty * TILE
            if char == "F":
                continue
            solid_or_plank = char in SOLID_TILES or char in PLATFORM_TILES
            if solid_or_plank and is_air(tx, ty + 1):
                bottom = y + (5 if char in PLATFORM_TILES else TILE)
                if rng.random() < theme["moss_chance"]:
                    _draw_moss(tiles, x, bottom, rng, theme)
                if rng.random() < slime * 0.8:
                    drip_points += _draw_slime_strands(tiles, glow, x, bottom, rng, theme, slime)
            if char in SOLID_TILES and is_air(tx, ty - 1):
                if rng.random() < slime:
                    _draw_slime_top(tiles, glow, x, y, rng, theme)
                if wet:
                    _draw_wet_top(tiles, glow, x, y, rng)
                if is_air(tx, ty - 2):
                    roll = rng.random()
                    if roll < theme["plant_chance"]:
                        light = _draw_glow_plant(tiles, glow, x + rng.randint(3, 12), y, rng,
                                                 theme)
                        plant_lights.append(light)
                    elif roll < theme["plant_chance"] + 0.18:
                        _draw_grass(tiles, x + rng.randint(1, 13), y, rng, theme)
    return tiles, glow, plant_lights, drip_points


def _draw_organic_tile(surf, glow, x, y, sides, rng, theme, depth=0):
    """Organische Wand (Level 4): fleischig, mit leuchtenden Adern."""
    shade = (1.0, 0.8, 0.62, 0.52, 0.46)[min(depth, 4)]
    for cy in range(0, TILE, 2):
        for cx in range(0, TILE, 2):
            surf.fill(darken(rng.choice(theme["organic"]), shade), (x + cx, y + cy, 2, 2))
    # Adern: kleine Zufallswege, nahe der Oberfläche leuchten sie
    for _ in range(rng.randint(1, 2)):
        px, py = x + rng.randint(1, 14), y + rng.randint(1, 14)
        for _ in range(rng.randint(4, 9)):
            if depth <= 1:
                surf.set_at((px, py), theme["vein"])
                if rng.random() < 0.5:
                    glow.set_at((px, py), darken(theme["vein"], 0.7))
            else:
                surf.set_at((px, py), darken(theme["vein"], 0.35))
            px = max(x, min(x + 15, px + rng.choice((-1, 0, 1))))
            py = max(y, min(y + 15, py + rng.choice((-1, 0, 1))))
    if sides["top"]:
        for i in range(TILE):
            surf.set_at((x + i, y), theme["organic"][3])
            if rng.random() < 0.3:
                surf.set_at((x + i, y), theme["vein"])
                glow.set_at((x + i, y), theme["vein"])
    if sides["bottom"]:
        surf.fill(theme["outline"], (x, y + TILE - 1, TILE, 1))
    if sides["left"]:
        surf.fill(theme["outline"], (x, y, 1, TILE))
    if sides["right"]:
        surf.fill(theme["outline"], (x + TILE - 1, y, 1, TILE))


def _draw_fence_tile(surf, glow, x, y, top_of_fence):
    """Feste Zaunsäule über dem Tor: Maschendraht im Stahlrahmen, oben Stacheldraht."""
    for py in range(TILE):
        for px in range(TILE):
            if (px + py) % 4 == 0 or (px - py) % 4 == 0:
                surf.set_at((x + px, y + py), (78, 78, 92))
    surf.fill(METAL_L, (x, y, 2, TILE))
    surf.fill(METAL_L, (x + TILE - 2, y, 2, TILE))
    surf.fill(METAL, (x, y + TILE - 2, TILE, 2))
    if top_of_fence:
        for i in range(TILE):   # Stacheldraht-Rolle
            surf.set_at((x + i, y + 2 + int(1.5 * math.sin(i * 1.2))), METAL_L)
            if i % 4 == 0:
                surf.set_at((x + i, y + 1), METAL_L)
        surf.fill(LED_RED, (x + 7, y + 5, 2, 2))
        glow.fill(LED_RED, (x + 7, y + 5, 2, 2))


def _draw_slime_top(surf, glow, x, y, rng, theme):
    """Schleimschicht oben auf einer Kante."""
    start = rng.randint(0, 6)
    length = rng.randint(6, TILE - start)
    for i in range(start, start + length):
        thick = rng.choice((1, 2, 2, 3))
        for d in range(thick):
            surf.set_at((x + i, y + d), theme["slime"][0 if d else 1])
        if rng.random() < 0.2:
            surf.set_at((x + i, y), theme["slime"][2])
            glow.set_at((x + i, y), darken(theme["slime"][2], 0.6))


def _draw_slime_strands(surf, glow, x, bottom, rng, theme, slime):
    """Schleimfäden unter einer Kante. Gibt Tropfpunkte für fallende Tropfen zurück."""
    height = surf.get_height()
    drips = []
    for _ in range(rng.randint(1, 3)):
        sx = x + rng.randint(1, 14)
        length = rng.randint(2, 8)
        for i in range(length):
            if bottom + i < height:
                surf.set_at((sx, bottom + i), theme["slime"][0 if i < length - 1 else 1])
        tip = bottom + length
        if tip < height:
            surf.set_at((sx, tip), theme["slime"][2])
            glow.set_at((sx, tip), darken(theme["slime"][2], 0.7))
            if rng.random() < 0.35 + slime * 0.4:
                drips.append((sx, tip + 1))
    return drips


def _draw_wet_top(surf, glow, x, y, rng):
    """Nasser Glanz und kleine Pfützen auf Oberflächen (Regen-Level)."""
    for i in range(TILE):
        if rng.random() < 0.22 and surf.get_at((x + i, y + 1)).a:
            surf.set_at((x + i, y + 1), (110, 126, 160))
    if rng.random() < 0.14:
        start, length = rng.randint(0, 6), rng.randint(5, 10)
        for i in range(start, min(TILE, start + length)):
            surf.set_at((x + i, y), (34, 42, 64))
            if rng.random() < 0.4:
                glow.set_at((x + i, y), (60, 76, 110))


def _depth_map(grid, rows, cols):
    """Wie weit ist jedes feste Tile von der nächsten Luft entfernt? (0 = Rand)

    Tiefes Gestein wird dunkler gezeichnet und glüht nicht – so wie im
    Referenzbild, wo nur die Kanten leuchten.
    """
    # Luft = -1, festes Tile = erst einmal 4 (Maximum)
    depth = [[-1 if grid[ty][tx] not in SOLID_TILES else 4 for tx in range(cols)]
             for ty in range(rows)]
    for _ in range(4):   # 4 Durchläufe reichen, tiefer als 4 wird nicht unterschieden
        for ty in range(rows):
            for tx in range(cols):
                if depth[ty][tx] < 0:
                    continue
                for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    nx, ny = tx + dx, ty + dy
                    if 0 <= nx < cols and 0 <= ny < rows:
                        depth[ty][tx] = min(depth[ty][tx], depth[ny][nx] + 1)
    return depth


def _draw_rock_tile(surf, glow, x, y, sides, rng, theme, depth=0):
    """Felsiges Lava-Gestein: dunkle 2x2-Pixelblöcke mit roten Sprenkeln.

    depth: Abstand zur Oberfläche. Tieferes Gestein ist dunkler und glüht nicht.
    """
    shade = (1.0, 0.78, 0.6, 0.5, 0.45)[min(depth, 4)]
    glow_chance = (0.03, 0.006, 0.0, 0.0, 0.0)[min(depth, 4)]
    speck_chance = 0.08 if depth <= 1 else 0.04
    for cy in range(0, TILE, 2):
        for cx in range(0, TILE, 2):
            roll = rng.random()
            if roll < glow_chance:
                color = theme["glow"]
                glow.fill(color, (x + cx, y + cy, 2, 2))
            elif roll < glow_chance + speck_chance:
                color = darken(theme["speck"], shade)
            else:
                color = darken(rng.choice(theme["rock"]), shade)
            surf.fill(color, (x + cx, y + cy, 2, 2))

    outline = theme["outline"]
    if sides["left"]:
        for i in range(TILE):
            surf.set_at((x, y + i), outline)
            if rng.random() < 0.12:
                surf.set_at((x + 1, y + i), theme["edge"])
    if sides["right"]:
        for i in range(TILE):
            surf.set_at((x + TILE - 1, y + i), outline)
            if rng.random() < 0.12:
                surf.set_at((x + TILE - 2, y + i), theme["edge"])
    if sides["bottom"]:
        for i in range(TILE):
            surf.set_at((x + i, y + TILE - 1), outline)
    if sides["top"]:
        # glühende Oberkante, unregelmäßig dick
        for i in range(TILE):
            depth = rng.choice((1, 2, 2, 3))
            for d in range(depth):
                hot = d == 0 and rng.random() < 0.65
                color = theme["glow"] if hot else theme["edge"]
                surf.set_at((x + i, y + d), color)
                if hot:
                    glow.set_at((x + i, y + d), color)
        # einzelne Pixel wegnehmen -> rauer Fels-Rand
        for i in range(TILE):
            if rng.random() < 0.14:
                surf.set_at((x + i, y), (0, 0, 0, 0))
                glow.set_at((x + i, y), (0, 0, 0, 0))
    # abgerundete Ecken
    clear = (0, 0, 0, 0)
    if sides["top"] and sides["left"]:
        for px, py in ((0, 0), (1, 0), (0, 1)):
            surf.set_at((x + px, y + py), clear)
            glow.set_at((x + px, y + py), clear)
    if sides["top"] and sides["right"]:
        for px, py in ((15, 0), (14, 0), (15, 1)):
            surf.set_at((x + px, y + py), clear)
            glow.set_at((x + px, y + py), clear)
    if sides["bottom"] and sides["left"]:
        surf.set_at((x, y + 15), clear)
    if sides["bottom"] and sides["right"]:
        surf.set_at((x + 15, y + 15), clear)


def _draw_metal_tile(surf, glow, x, y, sides, rng, theme):
    """Metall-/Betonplatte mit Nieten und rostroten Flecken."""
    base, light, dark = theme["metal"][0], theme["metal"][1], theme["metal"][2]
    surf.fill(base, (x, y, TILE, TILE))
    surf.fill(light, (x, y, TILE, 1))
    surf.fill(light, (x, y, 1, TILE))
    surf.fill(dark, (x, y + TILE - 1, TILE, 1))
    surf.fill(dark, (x + TILE - 1, y, 1, TILE))
    for px, py in ((2, 2), (13, 2), (2, 13), (13, 13)):
        surf.set_at((x + px, y + py), light)
    for _ in range(4):
        if rng.random() < 0.5:
            surf.fill(theme["speck"], (x + rng.randint(2, 12), y + rng.randint(2, 12), 2, 1))
    if sides["top"]:
        surf.fill(theme["edge"], (x, y, TILE, 1))
        for i in range(TILE):
            if rng.random() < 0.3:
                surf.set_at((x + i, y), theme["glow"])
                glow.set_at((x + i, y), theme["glow"])
    if sides["bottom"]:
        surf.fill(theme["outline"], (x, y + TILE - 1, TILE, 1))


def _draw_back_wall(surf, x, y, rng, theme):
    """Dunkle Rückwand (nicht fest) für Innenräume."""
    base = theme["back_wall"]
    surf.fill(base, (x, y, TILE, TILE))
    darker = tuple(max(0, c - 6) for c in base)
    surf.fill(darker, (x + TILE - 1, y, 1, TILE))
    surf.fill(darker, (x, y + TILE - 1, TILE, 1))
    for _ in range(3):
        surf.set_at((x + rng.randint(0, 15), y + rng.randint(0, 15)),
                    tuple(min(255, c + 6) for c in base))


def _draw_platform(surf, x, y, rng):
    """Holzbrett, auf das man von unten springen kann."""
    surf.fill(WOOD_L, (x, y, TILE, 1))
    surf.fill(WOOD, (x, y + 1, TILE, 3))
    surf.fill(WOOD_D, (x, y + 4, TILE, 1))
    surf.set_at((x + 2, y + 2), WOOD_D)
    surf.set_at((x + 13, y + 2), WOOD_D)
    if rng.random() < 0.5:
        surf.fill(WOOD_D, (x + rng.randint(4, 10), y + 2, 3, 1))


def _draw_ladder(surf, glow, x, y, top_of_ladder):
    """Metallleiter: zwei Holme und Sprossen. Oben ein gelb-schwarzer Warnstreifen,
    der leicht leuchtet, damit man Leitern auch im Dunkeln findet."""
    for rail_x in (x + 3, x + 11):
        surf.fill(METAL_D, (rail_x, y, 2, TILE))
        surf.fill(METAL_L, (rail_x, y, 1, TILE))
    for rung_y in range(y + 2, y + TILE, 4):
        surf.fill(METAL, (x + 5, rung_y, 6, 1))
        surf.fill(METAL_D, (x + 5, rung_y + 1, 6, 1))
    if top_of_ladder:
        for i in range(10):
            color = YELLOW if (i // 2) % 2 == 0 else OUT
            surf.set_at((x + 3 + i, y), color)
            if color == YELLOW:
                glow.set_at((x + 3 + i, y), (150, 120, 40))


def _draw_vine_ladder(surf, glow, x, y, top_of_ladder, theme):
    """Level 4: Statt einer Metallleiter wachsen hier zwei dicke Ranken mit Knoten."""
    dark, light = (100, 46, 86), (176, 96, 146)
    for row in range(TILE):
        wave = round(math.sin((y + row) * 0.35))
        for base in (x + 4, x + 11):
            surf.fill(dark, (base + wave, y + row, 2, 1))
            surf.set_at((base + wave, y + row), light)
    for knot_y in range(y + 3, y + TILE, 6):   # Querranken zum Festhalten
        surf.fill(dark, (x + 5, knot_y, 7, 2))
        surf.fill(light, (x + 6, knot_y, 5, 1))
        glow.set_at((x + 8, knot_y + 1), theme["glow"])
    if top_of_ladder:
        for gx in (x + 4, x + 12):
            surf.set_at((gx, y), theme["glow"])
            glow.set_at((gx, y), theme["glow"])


def _draw_moss(surf, x, bottom, rng, theme):
    """Hängendes Moos unter einer Kante."""
    height = surf.get_height()
    for _ in range(rng.randint(1, 4)):
        mx = x + rng.randint(1, 14)
        length = rng.randint(2, 9)
        for i in range(length):
            if bottom + i >= height:
                break
            color = theme["moss"][0] if i < length - 2 else theme["moss"][1]
            wobble = 1 if (i > 3 and rng.random() < 0.3) else 0
            surf.set_at((mx + wobble, bottom + i), color)
        if bottom + 1 < height:
            surf.set_at((mx + 1, bottom), theme["moss"][2])


def _draw_grass(surf, x, top, rng, theme):
    """Kleines Grasbüschel auf einer Kante."""
    for i in range(rng.randint(2, 4)):
        surf.set_at((x + i, top - 1), theme["moss"][0])
        if rng.random() < 0.5:
            surf.set_at((x + i, top - 2), theme["moss"][2])


def _draw_glow_plant(surf, glow, x, top, rng, theme):
    """Leuchtende Pflanze (lila oder blau). Gibt die Lichtquelle zurück."""
    stem = rng.randint(3, 6)
    for i in range(stem):
        surf.set_at((x, top - 1 - i), theme["moss"][0])
    surf.set_at((x - 1, top - 2), theme["moss"][2])
    surf.set_at((x + 1, top - 3), theme["moss"][2])
    flower = rng.choice(theme["plant_colors"])
    fy = top - 1 - stem
    for px, py in ((0, 0), (-1, 0), (1, 0), (0, -1)):
        surf.set_at((x + px, fy + py), flower)
        glow.set_at((x + px, fy + py), flower)
    glow.set_at((x, fy), (255, 240, 255))
    dim = tuple(int(c * 0.55) for c in flower)
    return (x, fy, 18, dim)


# ===========================================================================
# HINTERGRUND (Parallax-Ebenen)
# ===========================================================================
LAYER_W = 720  # Breite einer Hintergrund-Ebene (wird nahtlos wiederholt)


def make_background(theme_name):
    """Gibt eine Liste von (Bild, Parallax-Faktor) zurück.

    Faktor 0 = steht still, kleine Faktoren = weit weg (bewegt sich langsam).
    """
    if theme_name == "desert":
        return [(_desert_sky(), 0.0), (_mesas(), 0.08), (_desert_near(), 0.25),
                (_bottom_haze((90, 50, 90), 40), 0.0)]
    if theme_name == "lab":
        return [(_lab_wall(), 0.05), (_lab_pipes(), 0.15), (_lab_tanks(), 0.3),
                (_bottom_haze((50, 120, 80), 55), 0.0)]
    if theme_name == "alien":
        return [(_alien_cavern(), 0.05), (_alien_ribs(), 0.15), (_alien_tendrils(), 0.3),
                (_bottom_haze((120, 50, 140), 70), 0.0)]
    return [(_bunker_wall(), 0.05), (_girders(), 0.12), (_scaffolds(), 0.3),
            (_bottom_haze((50, 70, 140), 50), 0.0)]


def draw_background(surface, layers, cam_x):
    """Zeichnet die Hintergrund-Ebenen mit Parallax-Verschiebung."""
    for image, factor in layers:
        if factor == 0:
            surface.blit(image, (0, 0))
            continue
        width = image.get_width()
        offset = int(cam_x * factor) % width
        surface.blit(image, (-offset, 0))
        surface.blit(image, (width - offset, 0))


def _vertical_gradient(width, height, top, bottom):
    surface = pygame.Surface((width, height))
    for y in range(height):
        surface.fill(lerp_color(top, bottom, y / (height - 1)), (0, y, width, 1))
    return surface


def _desert_sky():
    """Nachthimmel mit Sternen und Mond (steht still)."""
    rng = random.Random(7)
    sky = _vertical_gradient(WIDTH, HEIGHT, (6, 8, 24), (52, 28, 56))
    for _ in range(150):
        x, y = rng.randint(0, WIDTH - 1), rng.randint(0, 170)
        b = rng.randint(70, 230)
        color = (b, b, min(255, b + 30))
        sky.set_at((x, y), color)
        if b > 210 and rng.random() < 0.4:  # große Sterne als kleines Kreuz
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                sky.set_at((x + dx, y + dy), (b // 2, b // 2, b // 2 + 20))
    # Mond mit Lichthof
    mx, my = 300, 40
    halo = new_surface(80, 80)
    for r in range(38, 13, -3):
        pygame.draw.circle(halo, (120, 110, 160, 7), (40, 40), r)
    sky.blit(halo, (mx - 40, my - 40))
    pygame.draw.circle(sky, (222, 212, 188), (mx, my), 13)
    pygame.draw.circle(sky, (190, 180, 160), (mx + 4, my + 2), 11)
    pygame.draw.circle(sky, (222, 212, 188), (mx - 1, my - 1), 10)
    for cx, cy, cr in ((mx - 4, my - 3, 2), (mx + 3, my + 4, 3), (mx - 2, my + 5, 1)):
        pygame.draw.circle(sky, (176, 166, 148), (cx, cy), cr)
    return sky


def _mesas():
    """Ferne Tafelberge als Silhouette (nahtlos wiederholbar)."""
    layer = new_surface(LAYER_W, HEIGHT)
    color, rim = (28, 18, 36), (44, 28, 50)
    for x in range(LAYER_W):
        t = 2 * math.pi * x / LAYER_W
        h = 160 - 14 * math.sin(t * 2 + 1.0) - 9 * math.sin(t * 5 + 2.0) - 5 * math.sin(t * 9)
        h = int(round(h / 6) * 6)   # Stufen -> flache Tafelberg-Kuppen
        layer.fill(color, (x, h, 1, HEIGHT - h))
        layer.set_at((x, h), rim)
    return layer


def _desert_near():
    """Nahe Felsen und Holz-Strommasten (nahtlos wiederholbar)."""
    rng = random.Random(11)
    layer = new_surface(LAYER_W, HEIGHT)
    rock, rim, speck = (20, 13, 20), (62, 30, 30), (80, 28, 26)
    for x in range(LAYER_W):
        t = 2 * math.pi * x / LAYER_W
        h = int(196 - 10 * math.sin(t * 3 + 0.5) - 6 * math.sin(t * 7 + 1.3))
        layer.fill(rock, (x, h, 1, HEIGHT - h))
        layer.set_at((x, h), rim)
        if rng.random() < 0.08:
            layer.set_at((x, rng.randint(h + 2, HEIGHT - 1)), speck)
    # Strommasten aus Holz mit durchhängenden Kabeln
    poles = [60 + i * 240 for i in range(3)]
    pole_color, pole_light = (46, 30, 24), (64, 42, 32)
    for px in poles:
        layer.fill(pole_color, (px, 112, 3, 100))
        layer.fill(pole_light, (px, 112, 1, 100))
        layer.fill(pole_color, (px - 7, 118, 17, 2))
        for ix in (px - 7, px + 9):
            layer.set_at((ix, 117), (110, 110, 120))
    for i in range(len(poles)):
        start, end = poles[i] + 9, poles[i] + 240 - 7
        for x in range(start, end):
            t = (x - start) / (end - start)
            y = int(118 + 14 * (1 - (2 * t - 1) ** 2))
            layer.set_at((x % LAYER_W, y), (34, 26, 30))
    return layer


def _bottom_haze(color, max_alpha):
    """Weicher Nebel am unteren Bildrand."""
    haze = new_surface(WIDTH, HEIGHT)
    start = 150
    for y in range(start, HEIGHT):
        alpha = int(max_alpha * (y - start) / (HEIGHT - start))
        haze.fill((*color, alpha), (0, y, WIDTH, 1))
    # leichter blauer Schimmer am rechten Rand (wie im Referenzbild)
    for x in range(WIDTH - 60, WIDTH):
        alpha = int(22 * (x - (WIDTH - 60)) / 60)
        haze.fill((*color, alpha), (x, 0, 1, HEIGHT))
    return haze


def _bunker_wall():
    """Ganz hinten: dunkle Bunkerwand mit Fugen."""
    rng = random.Random(3)
    layer = _vertical_gradient(LAYER_W, HEIGHT, (11, 9, 15), (20, 15, 22))
    for x in range(0, LAYER_W, 48):
        layer.fill((8, 7, 11), (x, 0, 1, HEIGHT))
    for y in (70, 150):
        layer.fill((8, 7, 11), (0, y, LAYER_W, 1))
    for _ in range(120):
        layer.set_at((rng.randint(0, LAYER_W - 1), rng.randint(0, HEIGHT - 1)), (26, 21, 28))
    return layer


def _girders():
    """Stahlträger im Hintergrund + blaue Nebelschwaden."""
    rng = random.Random(5)
    layer = new_surface(LAYER_W, HEIGHT)
    color, light = (25, 22, 30), (35, 31, 40)
    for y in (22, 146):
        layer.fill(color, (0, y, LAYER_W, 6))
        layer.fill(light, (0, y, LAYER_W, 1))
    for x in range(30, LAYER_W, 180):
        layer.fill(color, (x, 0, 8, HEIGHT))
        layer.fill(light, (x, 0, 1, HEIGHT))
        for y0 in (28, 152):
            pygame.draw.line(layer, color, (x + 8, y0), (x + 60, y0 + 50), 2)
    for _ in range(14):   # Nebelschwaden
        cx, cy, r = rng.randint(0, LAYER_W), rng.randint(40, 220), rng.randint(25, 55)
        for offset in (-LAYER_W, 0, LAYER_W):
            for rr in range(r, 0, -8):
                pygame.draw.circle(layer, (50, 70, 130, 6), (cx + offset, cy), rr)
    return layer


def _scaffolds():
    """Holzgerüste im Hintergrund (wie im Referenzbild)."""
    rng = random.Random(9)
    layer = new_surface(LAYER_W, HEIGHT)
    dark, light = (42, 26, 22), (58, 38, 30)
    bay = 144
    for i in range(LAYER_W // bay):
        x0 = i * bay + rng.randint(8, 40)
        top = rng.randint(10, 70)
        gap = rng.randint(26, 40)
        for px in (x0, x0 + gap):            # zwei senkrechte Pfosten
            layer.fill(dark, (px, top, 3, HEIGHT - top))
            layer.fill(light, (px, top, 1, HEIGHT - top))
        for k in range(rng.randint(1, 3)):   # Querbalken
            by = top + 20 + k * rng.randint(36, 56)
            if by < HEIGHT - 10:
                layer.fill(dark, (x0 - 8, by, gap + 19, 3))
                layer.fill(light, (x0 - 8, by, gap + 19, 1))
        if rng.random() < 0.7:               # schräge Strebe
            by = top + 30
            pygame.draw.line(layer, dark, (x0 + 2, by), (x0 + gap, by + gap), 2)
    return layer


def _soft_blobs(layer, rng, color, count, radius_range, y_range):
    """Weiche, halbtransparente Flecken (Nebel, Schimmer), nahtlos am Rand."""
    for _ in range(count):
        cx, cy = rng.randint(0, LAYER_W), rng.randint(*y_range)
        r = rng.randint(*radius_range)
        for offset in (-LAYER_W, 0, LAYER_W):
            for rr in range(r, 0, -6):
                pygame.draw.circle(layer, (*color, 7), (cx + offset, cy), rr)


def _lab_wall():
    """Labor ganz hinten: Fliesenwand, kaum beleuchtet."""
    layer = _vertical_gradient(LAYER_W, HEIGHT, (7, 12, 10), (13, 21, 17))
    for x in range(0, LAYER_W, 12):
        layer.fill((5, 9, 7), (x, 0, 1, HEIGHT))
    for y in range(0, HEIGHT, 12):
        layer.fill((5, 9, 7), (0, y, LAYER_W, 1))
    return layer


def _lab_pipes():
    """Rohrleitungen im Hintergrund mit grünem Schimmer."""
    rng = random.Random(31)
    layer = new_surface(LAYER_W, HEIGHT)
    color, light = (22, 30, 28), (34, 44, 40)
    for y in (30, 44, 170):
        layer.fill(color, (0, y, LAYER_W, 5))
        layer.fill(light, (0, y, LAYER_W, 1))
        for x in range(20, LAYER_W, 90):
            layer.fill(light, (x, y - 1, 4, 7))
    for x in range(50, LAYER_W, 120):
        layer.fill(color, (x, 0, 5, HEIGHT))
        layer.fill(light, (x, 0, 1, HEIGHT))
    _soft_blobs(layer, rng, (60, 160, 90), 12, (20, 45), (40, 220))
    return layer


def _lab_tanks():
    """Große Tanks mit trübem, leuchtendem Inhalt (Silhouetten)."""
    rng = random.Random(33)
    layer = new_surface(LAYER_W, HEIGHT)
    for i in range(LAYER_W // 180):
        x = i * 180 + rng.randint(10, 80)
        w, top = rng.randint(30, 46), rng.randint(70, 120)
        layer.fill((18, 26, 24), (x, top, w, HEIGHT - top))
        layer.fill((30, 64, 44), (x + 4, top + 10, w - 8, HEIGHT - top - 30))
        for _ in range(6):   # Blasen
            layer.set_at((x + rng.randint(6, w - 6), rng.randint(top + 14, HEIGHT - 24)),
                         (70, 140, 90))
        layer.fill((24, 32, 30), (x - 2, top, w + 4, 4))
    return layer


def _alien_cavern():
    """Containment ganz hinten: tiefe, organische Höhle."""
    rng = random.Random(41)
    layer = _vertical_gradient(LAYER_W, HEIGHT, (10, 4, 14), (20, 8, 24))
    for _ in range(300):
        layer.set_at((rng.randint(0, LAYER_W - 1), rng.randint(0, HEIGHT - 1)), (30, 12, 34))
    return layer


def _alien_ribs():
    """Gebogene "Rippen" wie im Inneren eines riesigen Lebewesens."""
    rng = random.Random(43)
    layer = new_surface(LAYER_W, HEIGHT)
    for i in range(LAYER_W // 120):
        x = i * 120 + rng.randint(0, 40)
        for t in range(0, 100):
            px = x + int(30 * math.sin(t / 100 * math.pi))
            layer.fill((34, 14, 38), (px, 20 + t * 2, 6, 3))
            layer.set_at((px, 20 + t * 2), (52, 22, 58))
    _soft_blobs(layer, rng, (140, 60, 190), 14, (20, 50), (30, 230))
    return layer


def _alien_tendrils():
    """Herabhängende Ranken mit leuchtenden Punkten."""
    rng = random.Random(47)
    layer = new_surface(LAYER_W, HEIGHT)
    for _ in range(18):
        x = rng.randint(0, LAYER_W - 4)
        length = rng.randint(40, 150)
        for y in range(length):
            px = x + int(3 * math.sin(y * 0.08 + x))
            layer.fill((40, 16, 44), (px % LAYER_W, y, 2, 1))
        layer.fill(rng.choice([(90, 200, 120), (170, 90, 230)]),
                   ((x + int(3 * math.sin(length * 0.08 + x))) % LAYER_W, length, 2, 2))
    return layer


# ===========================================================================
# SPIELER (Podcaster mit Kapuze, Kopfhörern und Taschenlampe)
# ===========================================================================
_PLAYER_PALETTE = {
    "k": (22, 16, 26), "h": (74, 60, 100), "H": (106, 88, 138), "s": (226, 178, 146),
    "S": (180, 128, 108), "e": (20, 14, 20), "p": (212, 64, 52), "j": (52, 70, 122),
    "J": (36, 50, 92), "b": (48, 34, 30), "f": (172, 172, 184), "y": (255, 236, 140),
}

_PLAYER_TOP = [
    "......kkkk......",
    ".....khhhhk.....",
    "....khhHHhhk....",
    "....khhhsssk....",
    "....kphssesk....",
    "....kphssssk....",
    "....khhSSsk.....",
    ".....khhhhk.....",
    "....khhhhhhk....",
    "...khHhhhhhhk...",
    "...khHhhhhhkfy..",
    "...khHhhhhhkk...",
    "...khhhhhhhk....",
]

_PLAYER_LEGS = {
    "idle": ["....kjjjjjjk....", "....kjjJJjjk....", "....kjjkkjjk....", "....kjjkkjjk....",
             "....kJJkkJJk....", "....kbbkkbbbk...", "....kkkkkkkkk..."],
    "run_a": ["....kjjjjjjk....", "...kjjjJjjjjk...", "..kjjkk..kjjk...", ".kjjk.....kjjk..",
              ".kJk.......kJk..", "kbbk.......kbbk.", "kkk........kkkk."],
    "run_b": ["....kjjjjjjk....", "....kjjJjjjk....", ".....kjjjjk.....", ".....kjjJjk.....",
              ".....kJJJJk.....", ".....kbbbbbk....", ".....kkkkkkk...."],
    "run_c": ["....kjjjjjjk....", "...kjjjJjjjk....", "...kjjk.kjjk....", "..kjjk...kjjk...",
              "..kJk.....kJk...", ".kbbk.....kbbk..", ".kkk......kkkk.."],
    "jump": ["....kjjjjjjk....", "...kjjjJjjjjk...", "...kjjk..kjjk...", "..kjjk...kjjk...",
             "..kbbk..kbbk....", "..kkk...kkk.....", "................"],
    "fall": ["....kjjjjjjk....", "....kjjJjjjk....", "....kjjk.kjjk...", "...kjjk...kjjk..",
             "...kJJk...kJJk..", "...kbbbk..kbbbk.", "...kkkkk..kkkkk."],
    # Klettern: abwechselnd ein Bein hochgezogen
    "climb_a": ["....kjjjjjjk....", "....kjjJjjjk....", "....kjjkkjjk....", "....kjjk.kbk....",
                "....kJJk.kkk....", "....kbbk........", "....kkkk........"],
    "climb_b": ["....kjjjjjjk....", "....kjjJjjjk....", "....kjjkkjjk....", "....kbk.kjjk....",
                "....kkk.kJJk....", "........kbbk....", "........kkkk...."],
}


def make_player_frames():
    """Erzeugt alle Animationsbilder des Spielers (16x20 Pixel, Blick nach rechts).

    Rückgabe: dict  Animationsname -> Liste von Surfaces
    """
    def frame(legs, bob=0):
        rows = _PLAYER_TOP + _PLAYER_LEGS[legs]
        if bob:   # Oberkörper 1 Pixel tiefer -> "Atmen"
            rows = ["." * 16] + _PLAYER_TOP + _PLAYER_LEGS[legs][1:]
        return from_strings(rows, _PLAYER_PALETTE)

    return {
        "idle": [frame("idle"), frame("idle", bob=1)],
        "run": [frame("run_a"), frame("run_b"), frame("run_c"), frame("run_b")],
        "jump": [frame("jump")],
        "fall": [frame("fall")],
        "climb": [frame("climb_a"), frame("climb_b")],
    }


# ===========================================================================
# WACHE (Soldat mit Mütze und Taschenlampe) und DROHNEN
# ===========================================================================
_GUARD_PALETTE = {
    "k": (16, 14, 18), "c": (34, 40, 52), "C": (62, 72, 92), "s": (206, 160, 128),
    "e": (20, 14, 20), "u": (66, 78, 52), "U": (92, 106, 70), "v": (48, 58, 38),
    "b": (36, 28, 24), "f": (172, 172, 184), "y": (255, 236, 140),
}

_GUARD_TOP = [
    "................",
    ".....kkkkk......",
    "....kcccCck.....",
    "....kccccckkk...",
    "....ksssssek....",
    "....kssssssk....",
    ".....kssssk.....",
    "....kuuuuuuk....",
    "...kuUuuuuuuk...",
    "...kuUuuuuukfy..",
    "...kuUuuuuukk...",
    "...kuuuuuuuk....",
    "....kbbbbbbk....",
]


def make_guard_frames():
    """Bilder der Wache (16x20, Blick nach rechts): "idle" und "walk".

    Die Beine werden von der Spielerfigur übernommen, nur in Uniform-Farben.
    """
    def legs(name):
        return [row.replace("j", "u").replace("J", "v") for row in _PLAYER_LEGS[name]]

    def frame(name):
        return from_strings(_GUARD_TOP + legs(name), _GUARD_PALETTE)

    return {"idle": [frame("idle")],
            "walk": [frame("run_a"), frame("run_b"), frame("run_c"), frame("run_b")]}


def _drone(alien=False):
    """Schwebende Überwachungsdrohne (bzw. in Ebene 4: ein schwebendes Alien-Auge)."""
    s = new_surface(18, 10)
    glow = new_surface(18, 10)
    if alien:
        pygame.draw.ellipse(s, OUT, (3, 0, 12, 10))
        pygame.draw.ellipse(s, (90, 40, 80), (4, 1, 10, 8))
        pygame.draw.ellipse(s, (220, 200, 160), (6, 2, 6, 6))
        fill_rect(s, (40, 10, 30), 8, 3, 2, 4)            # Pupille
        for tx in (2, 15):                               # Fühler
            fill_rect(s, (90, 40, 80), tx, 4, 1, 5)
        put_pixel(glow, (200, 90, 255), 8, 2)
        put_pixel(glow, (200, 90, 255), 9, 2)
    else:
        fill_rect(s, METAL_D, 0, 1, 18, 2)               # Rotorarme
        for rx in (0, 14):
            fill_rect(s, METAL_L, rx, 0, 4, 1)           # Rotoren
        fill_rect(s, OUT, 4, 2, 10, 7)
        fill_rect(s, METAL, 5, 3, 8, 5)
        fill_rect(s, METAL_L, 5, 3, 8, 1)
        fill_rect(s, OUT, 7, 8, 4, 2)                    # Kamera
        put_pixel(s, LED_RED, 8, 9)
        put_pixel(glow, LED_RED, 8, 9)
        put_pixel(glow, LED_RED, 9, 9)
        put_pixel(glow, (255, 120, 90), 12, 4)
    return Sprite(s, glow)


# ===========================================================================
# FLAMMEN (werden jedes Bild neu gezeichnet -> flackern)
# ===========================================================================
FLAME_PALETTES = {
    "fire": [(200, 60, 30), (250, 140, 40), (255, 220, 90), (255, 250, 210)],
    "purple": [(90, 40, 210), (150, 80, 255), (205, 150, 255), (245, 225, 255)],
}


def draw_flame(surface, cx, bottom, time, style="fire", size=1.0, seed=0.0):
    """Zeichnet eine flackernde Pixel-Flamme. (cx, bottom) = Fußpunkt der Flamme."""
    colors = FLAME_PALETTES[style]
    height = (6 + math.sin(time * 11 + seed) * 1.0 + math.sin(time * 17 + seed * 2) * 0.8) * size
    base_width = max(2, int(4 * size))
    for layer, color in enumerate(colors):
        layer_height = int(height * (1 - layer * 0.22))
        layer_width = max(1, base_width - layer * max(1, int(size)))
        for i in range(layer_height):
            frac = i / max(1, layer_height)
            width = max(1, round(layer_width * (1 - frac) ** 0.7))
            sway = round(math.sin(time * 7 + i * 0.6 + seed) * frac * 1.5)
            surface.fill(color, (cx - width // 2 + sway, bottom - i - 1, width, 1))


# ===========================================================================
# OBJEKT-SPRITES
# ===========================================================================
_sprite_cache = {}


def get_sprite(name, label="", width=1):
    """Gibt das Sprite mit diesem Namen zurück (wird nur einmal erzeugt).

    Varianten kann man direkt im Namen angeben: "bush:2" = Busch, Variante 2.
    """
    if ":" in name:
        name, label = name.split(":", 1)
    key = (name, label, width)
    if key not in _sprite_cache:
        if name in DECOR_BUILDERS:          # Dekoration aus assets_decor.py
            _sprite_cache[key] = DECOR_BUILDERS[name](label, width)
            return _sprite_cache[key]
        builder = _BUILDERS[name]
        if name in ("crate", "crate_open"):
            _sprite_cache[key] = builder(label)
        elif name == "fence":
            _sprite_cache[key] = builder(width)
        else:
            _sprite_cache[key] = builder()
    return _sprite_cache[key]


def _sign_warning():
    s = new_surface(16, 22)
    fill_rect(s, WOOD_D, 7, 9, 2, 13)
    fill_rect(s, OUT, 0, 0, 16, 11)
    fill_rect(s, PAPER, 1, 1, 14, 9)
    fill_rect(s, RED, 1, 1, 14, 3)
    fill_rect(s, OUT, 7, 4, 2, 3)
    fill_rect(s, OUT, 7, 8, 2, 1)
    fill_rect(s, PAPER_D, 2, 5, 4, 1)
    fill_rect(s, PAPER_D, 10, 5, 4, 1)
    fill_rect(s, PAPER_D, 2, 7, 3, 1)
    fill_rect(s, PAPER_D, 11, 7, 3, 1)
    return Sprite(s)


def _note_post():
    s = new_surface(6, 16)
    fill_rect(s, WOOD_D, 2, 3, 2, 13)
    fill_rect(s, PAPER, 0, 2, 6, 6)
    for y in (4, 6):
        fill_rect(s, PAPER_D, 1, y, 4, 1)
    put_pixel(s, RED_L, 2, 2)
    return Sprite(s)


def _stone_shape(s, x, colors):
    dark, mid, light = colors
    pygame.draw.ellipse(s, OUT, (x, 1, 14, 7))
    pygame.draw.ellipse(s, dark, (x + 1, 2, 12, 5))
    pygame.draw.ellipse(s, mid, (x + 2, 2, 9, 3))
    fill_rect(s, light, x + 4, 2, 3, 1)


def _stone():
    s = new_surface(14, 8)
    _stone_shape(s, 0, ((62, 56, 60), (92, 86, 88), (124, 116, 116)))
    return Sprite(s)


_RED_STONE = ((92, 34, 30), (132, 52, 42), (172, 76, 58))


def _stone_red():
    s = new_surface(14, 8)
    _stone_shape(s, 0, _RED_STONE)
    return Sprite(s)


def _stone_red_moved():
    s = new_surface(20, 8)
    pygame.draw.ellipse(s, (22, 14, 14), (0, 5, 11, 3))
    _stone_shape(s, 6, _RED_STONE)
    return Sprite(s)


def _boulder():
    """Großer Felsbrocken im Vordergrund – dahinter kann man sich verstecken."""
    w, h = 34, 24
    s, g = new_surface(w, h), new_surface(w, h)
    mask = new_surface(w, h)
    for ellipse in ((0, 8, 20, 16), (9, 2, 18, 22), (19, 9, 15, 15)):
        pygame.draw.ellipse(mask, (255, 255, 255, 255), ellipse)
    theme = THEMES["desert"]
    rng = random.Random(51)
    for y in range(0, h, 2):
        for x in range(0, w, 2):
            color = theme["speck"] if rng.random() < 0.08 else rng.choice(theme["rock"])
            for dx in (0, 1):
                for dy in (0, 1):
                    if mask.get_at((x + dx, y + dy)).a:
                        s.set_at((x + dx, y + dy), color)
    for x in range(w):
        for y in range(h):
            if mask.get_at((x, y)).a:
                if rng.random() < 0.6:
                    s.set_at((x, y), theme["glow"])
                    g.set_at((x, y), theme["glow"])
                else:
                    s.set_at((x, y), theme["edge"])
                if y + 1 < h:
                    s.set_at((x, y + 1), theme["edge"])
                break
    return Sprite(s, g)


def _tower():
    """Wachturm mit Suchscheinwerfer."""
    s, g = new_surface(16, 100), new_surface(16, 100)
    pygame.draw.line(s, METAL_D, (2, 99), (5, 8), 2)
    pygame.draw.line(s, METAL_D, (13, 99), (10, 8), 2)
    for y in range(14, 96, 12):
        pygame.draw.line(s, METAL_D, (4, y), (11, y + 10))
        pygame.draw.line(s, METAL_D, (11, y), (4, y + 10))
    fill_rect(s, METAL, 1, 6, 14, 3)
    fill_rect(s, METAL_L, 4, 0, 8, 6)
    fill_rect(s, (255, 240, 190), 5, 2, 6, 3)
    fill_rect(g, (255, 240, 190), 5, 2, 6, 3)
    return Sprite(s, g)


def _door_metal():
    s = new_surface(16, 32)
    fill_rect(s, OUT, 0, 0, 16, 32)
    fill_rect(s, METAL, 2, 1, 12, 31)
    fill_rect(s, METAL_L, 2, 1, 12, 1)
    fill_rect(s, (28, 36, 46), 5, 6, 6, 4)
    fill_rect(s, METAL_L, 11, 17, 2, 2)
    for x in range(2, 14, 2):
        fill_rect(s, YELLOW if x % 4 == 2 else OUT, x, 27, 2, 2)
    return Sprite(s)


def _door_metal_open():
    s = new_surface(16, 32)
    fill_rect(s, OUT, 0, 0, 16, 32)
    fill_rect(s, (12, 9, 14), 2, 1, 12, 31)
    fill_rect(s, METAL_D, 2, 1, 2, 31)
    return Sprite(s)


def _table_newspaper():
    s = new_surface(24, 12)
    fill_rect(s, WOOD_L, 0, 4, 24, 1)
    fill_rect(s, WOOD, 0, 5, 24, 1)
    fill_rect(s, WOOD_D, 1, 6, 2, 6)
    fill_rect(s, WOOD_D, 21, 6, 2, 6)
    fill_rect(s, PAPER, 5, 1, 12, 3)
    fill_rect(s, PAPER_D, 6, 2, 5, 1)
    put_pixel(s, RED_L, 14, 2)
    put_pixel(s, RED_L, 15, 1)
    fill_rect(s, (150, 50, 40), 19, 1, 3, 3)
    return Sprite(s)


def _note_wall():
    s = new_surface(10, 12)
    fill_rect(s, PAPER, 0, 1, 10, 11)
    for y in (4, 6, 8, 10):
        fill_rect(s, PAPER_D, 1, y, 7, 1)
    fill_rect(s, RED_L, 1, 6, 5, 1)
    fill_rect(s, RED, 4, 0, 2, 2)
    return Sprite(s)


def _key_board(with_key=True):
    s = new_surface(12, 12)
    fill_rect(s, WOOD_D, 0, 0, 12, 10)
    fill_rect(s, WOOD, 1, 1, 10, 8)
    for x in (3, 6, 9):
        put_pixel(s, METAL_L, x, 3)
    fill_rect(s, YELLOW, 3, 4, 1, 3)
    if with_key:
        fill_rect(s, METAL_L, 6, 4, 1, 5)
        put_pixel(s, METAL_L, 7, 7)
        fill_rect(s, (110, 200, 110), 5, 9, 3, 2)
        put_pixel(s, OUT, 6, 10)
    return Sprite(s)


def _jeep():
    s, g = new_surface(48, 26), new_surface(48, 26)
    fill_rect(s, (36, 34, 30), 0, 9, 3, 8)          # Ersatzrad hinten
    fill_rect(s, OLIVE, 2, 10, 44, 9)               # Karosserie
    fill_rect(s, OLIVE_L, 2, 10, 44, 1)
    fill_rect(s, OLIVE_D, 2, 18, 44, 1)
    fill_rect(s, OLIVE, 30, 8, 16, 3)               # Motorhaube
    fill_rect(s, OLIVE_L, 30, 8, 16, 1)
    pygame.draw.line(s, OLIVE_D, (27, 10), (31, 1), 2)   # Windschutzscheibe
    fill_rect(s, (40, 36, 30), 14, 5, 7, 5)         # Sitzlehne
    for dx, dy in ((0, 0), (-1, 0), (1, 0), (0, -1), (0, 1)):   # weißer Stern
        put_pixel(s, (210, 206, 190), 12 + dx, 14 + dy)
    fill_rect(s, YELLOW, 45, 11, 2, 2)
    fill_rect(g, YELLOW, 45, 11, 2, 2)
    for wx in (10, 38):
        pygame.draw.circle(s, OUT, (wx, 20), 6)
        pygame.draw.circle(s, (42, 40, 44), (wx, 20), 5)
        pygame.draw.circle(s, METAL_L, (wx, 20), 2)
    return Sprite(s, g)


def _fence(width_tiles):
    """Durchgehender Maschendrahtzaun (Hintergrund) mit Pfosten und Stacheldraht.

    Pfosten stehen alle 32 Pixel UND an beiden Enden, damit keine Lücke entsteht.
    """
    w, h = width_tiles * TILE, 80
    s = new_surface(w, h)
    for y in range(12, h):
        for x in range(w):
            if (x + y) % 4 == 0 or (x - y) % 4 == 0:
                s.set_at((x, y), (70, 70, 84, 170))
    fill_rect(s, METAL_D, 0, 12, w, 1)        # obere Spannstange
    posts = list(range(0, w - 2, 32)) + [w - 2]
    for x in posts:
        fill_rect(s, METAL, x, 3, 2, h - 3)
        fill_rect(s, METAL_L, x, 3, 1, h - 3)
    for x in range(0, w, 6):                  # Stacheldraht-Rolle oben
        pygame.draw.ellipse(s, METAL_L, (x, 0, 8, 10), 1)
    return Sprite(s)


def _gate():
    s = new_surface(16, 80)
    for y in range(6, 78):
        for x in range(2, 14):
            if (x + y) % 4 == 0 or (x - y) % 4 == 0:
                s.set_at((x, y), (86, 86, 100, 210))
    pygame.draw.rect(s, METAL_L, (0, 4, 16, 76), 2)
    fill_rect(s, METAL, 0, 40, 16, 2)
    fill_rect(s, RED, 3, 30, 10, 8)
    fill_rect(s, PAPER, 7, 31, 2, 4)
    fill_rect(s, PAPER, 7, 36, 2, 1)
    for x in range(16):
        s.set_at((x, 2 + (1 if x % 4 < 2 else -1)), METAL_L)
    return Sprite(s)


def _box_with_led(w, h, led_pos, led_color, body):
    s, g = new_surface(w, h), new_surface(w, h)
    fill_rect(s, OUT, 0, 0, w, h)
    fill_rect(s, body, 1, 1, w - 2, h - 2)
    put_pixel(s, led_color, *led_pos)
    put_pixel(g, led_color, *led_pos)
    return s, g


def _fusebox(on=False):
    s, g = _box_with_led(12, 16, (9, 2), LED_GREEN if on else LED_RED, METAL)
    fill_rect(s, METAL_L, 1, 1, 10, 1)
    fill_rect(s, METAL_D, 1, 8, 10, 1)
    for x, y in ((6, 3), (5, 4), (4, 5), (5, 5), (6, 5), (5, 6), (4, 7)):
        put_pixel(s, YELLOW, x, y)
    fill_rect(s, (30, 30, 36), 3, 10, 6, 4)
    if on:
        fill_rect(s, (190, 60, 40), 4, 11, 4, 2)
    return Sprite(s, g)


def _keypad(ok=False):
    s, g = _box_with_led(10, 14, (4, 12), LED_GREEN if ok else LED_RED, (30, 30, 36))
    screen = (40, 120, 70) if ok else (36, 60, 46)
    fill_rect(s, screen, 2, 2, 6, 2)
    fill_rect(g, screen, 2, 2, 6, 2)
    for j in range(3):
        for i in range(3):
            put_pixel(s, METAL_L, 2 + i * 2, 6 + j * 2)
    put_pixel(g, LED_GREEN if ok else LED_RED, 5, 12)
    put_pixel(s, LED_GREEN if ok else LED_RED, 5, 12)
    return Sprite(s, g)


def _hangar_door():
    s, g = new_surface(40, 48), new_surface(40, 48)
    fill_rect(s, OUT, 0, 0, 40, 48)
    fill_rect(s, METAL, 2, 2, 34, 46)
    for x in range(4, 36, 4):
        fill_rect(s, METAL_D, x, 2, 1, 46)
    text = render_text("18", (200, 190, 160), scale=2)
    s.blit(text, (19 - text.get_width() // 2, 8))
    for x in range(2, 36, 4):
        fill_rect(s, YELLOW, x, 40, 2, 4)
        fill_rect(s, OUT, x + 2, 40, 2, 4)
    fill_rect(s, (14, 10, 10), 36, 2, 3, 46)
    fill_rect(g, (170, 140, 70), 37, 3, 1, 45)
    return Sprite(s, g)


def _cactus():
    s = new_surface(10, 18)
    dark, mid, light = (34, 70, 40), (56, 104, 58), (90, 140, 80)
    fill_rect(s, mid, 4, 2, 3, 16)
    fill_rect(s, light, 4, 2, 1, 16)
    fill_rect(s, mid, 1, 6, 2, 6)
    fill_rect(s, mid, 1, 10, 3, 2)
    fill_rect(s, mid, 7, 4, 2, 6)
    fill_rect(s, mid, 6, 8, 3, 2)
    fill_rect(s, dark, 6, 2, 1, 16)
    put_pixel(s, (0, 0, 0, 0), 4, 2)
    for y in range(3, 17, 3):
        put_pixel(s, (180, 190, 140), 3, y)
    return Sprite(s)


def _poster():
    """Propaganda-Poster mit genau DREI Untertassen (wichtig für das Spind-Rätsel!)."""
    s, g = new_surface(18, 22), new_surface(18, 22)
    fill_rect(s, OUT, 0, 0, 18, 22)
    fill_rect(s, (24, 28, 62), 1, 1, 16, 20)
    fill_rect(s, RED, 1, 1, 16, 3)
    fill_rect(s, (58, 36, 32), 1, 17, 16, 4)
    for x, y in ((3, 9), (14, 6), (12, 15), (5, 14)):
        put_pixel(s, (200, 200, 230), x, y)
    for ux, uy in ((2, 6), (10, 5), (6, 11)):
        fill_rect(s, (160, 160, 176), ux, uy + 1, 6, 1)
        fill_rect(s, (120, 120, 136), ux + 1, uy + 2, 4, 1)
        fill_rect(s, (170, 220, 255), ux + 2, uy, 2, 1)
        put_pixel(g, (170, 220, 255), ux + 2, uy)
        put_pixel(g, (170, 220, 255), ux + 3, uy)
    return Sprite(s, g)


def _bulletin():
    s = new_surface(22, 16)
    fill_rect(s, WOOD_D, 0, 0, 22, 16)
    fill_rect(s, (150, 104, 62), 1, 1, 20, 14)
    fill_rect(s, PAPER, 2, 2, 7, 6)
    fill_rect(s, (232, 222, 140), 11, 3, 8, 5)
    fill_rect(s, PAPER, 4, 9, 6, 5)
    fill_rect(s, PAPER, 13, 10, 6, 4)
    for x, y, c in ((5, 2, RED), (15, 3, (80, 120, 220)), (7, 9, RED), (16, 10, YELLOW)):
        put_pixel(s, c, x, y)
    return Sprite(s)


def _locker(open_door=False):
    s = new_surface(14, 30)
    body, dark = (70, 90, 84), (44, 58, 54)
    fill_rect(s, OUT, 0, 0, 14, 30)
    fill_rect(s, body, 1, 1, 12, 28)
    if open_door:
        fill_rect(s, (18, 16, 20), 1, 1, 10, 28)
        fill_rect(s, dark, 1, 12, 10, 1)
        fill_rect(s, (96, 120, 112), 11, 1, 2, 28)
    else:
        for y in (4, 6, 8):
            fill_rect(s, dark, 3, y, 8, 1)
        fill_rect(s, METAL_L, 10, 14, 2, 4)
        fill_rect(s, PAPER, 4, 11, 6, 2)
        fill_rect(s, (96, 120, 112), 1, 1, 12, 1)
    return Sprite(s)


def _crate(label="", opened=False):
    s = new_surface(16, 16)
    fill_rect(s, WOOD_D, 0, 0, 16, 16)
    fill_rect(s, WOOD, 1, 1, 14, 14)
    fill_rect(s, WOOD_L, 1, 1, 14, 1)
    for y in (5, 10):
        fill_rect(s, WOOD_D, 1, y, 14, 1)
    for x, y in ((1, 1), (13, 1), (1, 13), (13, 13)):
        fill_rect(s, WOOD_D, x, y, 2, 2)
    if label:
        text = render_text(label, (50, 30, 20))
        tw = text.get_width()
        fill_rect(s, (156, 116, 74), 8 - tw // 2 - 1, 4, tw + 2, 9)
        s.blit(text, (8 - tw // 2, 5))
    if opened:
        fill_rect(s, (14, 10, 10), 1, 0, 14, 3)
        for x in (3, 6, 10, 12):
            put_pixel(s, (200, 180, 90), x, 1)
    return Sprite(s)


def _pushcrate():
    """Schwere Kiste zum Schieben: dunkles Holz, Metallecken, gelbe Warnstreifen."""
    s = new_surface(16, 16)
    glow = new_surface(16, 16)
    fill_rect(s, OUT, 0, 0, 16, 16)
    fill_rect(s, WOOD_D, 1, 1, 14, 14)
    fill_rect(s, WOOD, 2, 2, 12, 12)
    fill_rect(s, WOOD_L, 2, 2, 12, 1)
    for i in range(12):   # Diagonalstrebe
        put_pixel(s, WOOD_D, 2 + i, 13 - i)
    for x, y in ((1, 1), (12, 1), (1, 12), (12, 12)):
        fill_rect(s, METAL, x, y, 3, 3)
        put_pixel(s, METAL_L, x + 1, y + 1)
    for i in range(10):   # Warnstreifen oben
        color = YELLOW if (i // 2) % 2 == 0 else OUT
        put_pixel(s, color, 3 + i, 4)
        if color == YELLOW:
            put_pixel(glow, (110, 90, 30), 3 + i, 4)
    return Sprite(s, glow)


def _pushcrate_alien():
    """Level 4: ein schwerer, verhärteter Eiersack statt einer Holzkiste."""
    s = new_surface(16, 16)
    glow = new_surface(16, 16)
    pygame.draw.rect(s, OUT, (0, 0, 16, 16), border_radius=4)
    pygame.draw.rect(s, (88, 40, 70), (1, 1, 14, 14), border_radius=4)
    pygame.draw.rect(s, (122, 60, 96), (2, 2, 12, 5), border_radius=3)
    for vx, vy in ((4, 9), (8, 6), (11, 10), (6, 12)):   # leuchtende Adern
        put_pixel(s, (180, 110, 255), vx, vy)
        put_pixel(glow, (150, 90, 230), vx, vy)
    return Sprite(s, glow)


def _secret_file(opened=False):
    """Geheimakte: beiger Aktenordner mit rotem Stempel und goldenem Leuchtrand."""
    s = new_surface(14, 11)
    glow = new_surface(14, 11)
    fill_rect(s, OUT, 0, 1, 14, 10)
    fill_rect(s, (196, 160, 96), 1, 2, 12, 8)          # Ordner
    fill_rect(s, (170, 134, 76), 1, 1, 5, 2)           # Reiter
    if opened:
        fill_rect(s, PAPER, 2, 3, 10, 5)               # aufgeschlagen: Papier sichtbar
        for y in (4, 6):
            fill_rect(s, PAPER_D, 3, y, 8, 1)
    else:
        fill_rect(s, RED, 3, 5, 8, 3)                  # Stempel "GEHEIM"
        fill_rect(s, RED_L, 4, 6, 6, 1)
        for x in range(1, 13):                         # goldener Rand leuchtet
            put_pixel(glow, (200, 160, 60), x, 1 if x < 6 else 2)
        put_pixel(glow, (255, 90, 60), 7, 6)
    return Sprite(s, glow)


def _crate_open(label=""):
    return _crate(label, opened=True)


def _toolbox(opened=False):
    s = new_surface(14, 10)
    fill_rect(s, OUT, 0, 2, 14, 8)
    fill_rect(s, (182, 44, 38), 1, 3, 12, 6)
    fill_rect(s, (220, 80, 60), 1, 3, 12, 1)
    put_pixel(s, YELLOW, 7, 5)
    if opened:
        pygame.draw.line(s, (150, 36, 32), (1, 2), (8, 0))
        fill_rect(s, (14, 10, 10), 2, 3, 10, 2)
    else:
        fill_rect(s, METAL_D, 5, 0, 4, 2)
    return Sprite(s)


def _cable_reel(empty=False):
    s = new_surface(16, 16)
    pygame.draw.circle(s, WOOD_D, (8, 8), 8)
    pygame.draw.circle(s, WOOD, (8, 8), 7)
    pygame.draw.circle(s, (28, 26, 30), (8, 8), 3 if empty else 6)
    if not empty:
        for r in (3, 5):
            pygame.draw.circle(s, (48, 44, 50), (8, 8), r, 1)
    pygame.draw.circle(s, WOOD_L, (8, 8), 2)
    return Sprite(s)


def _ufo_tarp():
    """Abgedeckte fliegende Untertasse ("Wetterballon") mit lila Leuchten."""
    s, g = new_surface(96, 40), new_surface(96, 40)
    pygame.draw.ellipse(s, OUT, (2, 27, 92, 12))
    pygame.draw.ellipse(s, METAL, (3, 28, 90, 10))
    fill_rect(s, METAL_L, 10, 30, 76, 1)
    for x in range(10, 88, 8):
        fill_rect(s, (170, 100, 255), x, 33, 2, 2)
        fill_rect(g, (170, 100, 255), x, 33, 2, 2)
    tarp = [(6, 31), (14, 15), (30, 6), (66, 6), (82, 15), (90, 31)]
    pygame.draw.polygon(s, (66, 70, 62), tarp)
    pygame.draw.lines(s, (92, 96, 84), False, tarp[1:5])
    for x in range(20, 80, 11):
        pygame.draw.line(s, (48, 52, 46), (x, 10), (x - 4, 30))
    pygame.draw.line(s, (130, 110, 80), (18, 13), (16, 31))
    pygame.draw.line(s, (130, 110, 80), (78, 13), (80, 31))
    for x in range(8, 90, 3):
        if (x * 7) % 5 < 2:
            put_pixel(s, (150, 80, 255), x, 31)
            put_pixel(g, (150, 80, 255), x, 31)
    return Sprite(s, g)


def _whiteboard():
    s = new_surface(26, 18)
    fill_rect(s, METAL_L, 0, 0, 26, 16)
    fill_rect(s, (226, 230, 232), 1, 1, 24, 14)
    for y, w, c in ((3, 16, (60, 90, 200)), (6, 12, (60, 90, 200)), (9, 18, RED),
                    (12, 10, (60, 90, 200))):
        fill_rect(s, c, 3, y, w, 1)
    fill_rect(s, METAL, 2, 16, 22, 2)
    return Sprite(s)


def _radio_desk():
    s, g = new_surface(28, 22), new_surface(28, 22)
    fill_rect(s, WOOD_L, 0, 12, 28, 1)
    fill_rect(s, WOOD, 0, 13, 28, 1)
    fill_rect(s, WOOD_D, 1, 14, 2, 8)
    fill_rect(s, WOOD_D, 25, 14, 2, 8)
    fill_rect(s, WOOD_D, 16, 14, 8, 4)
    fill_rect(s, OUT, 4, 4, 16, 8)
    fill_rect(s, METAL_D, 5, 5, 14, 6)
    fill_rect(s, (60, 140, 220), 6, 6, 7, 3)
    fill_rect(g, (90, 170, 255), 6, 6, 7, 3)
    put_pixel(s, METAL_L, 15, 7)
    put_pixel(s, METAL_L, 17, 7)
    fill_rect(s, YELLOW, 6, 10, 4, 1)
    pygame.draw.line(s, METAL_L, (18, 0), (18, 4))
    fill_rect(s, (30, 28, 30), 22, 9, 2, 3)
    return Sprite(s, g)


def _elevator(on=False):
    s, g = new_surface(32, 48), new_surface(32, 48)
    fill_rect(s, OUT, 0, 0, 32, 48)
    fill_rect(s, METAL_D, 1, 1, 30, 47)
    fill_rect(s, METAL, 2, 6, 13, 42)
    fill_rect(s, METAL, 17, 6, 13, 42)
    fill_rect(s, METAL_L, 2, 6, 13, 1)
    fill_rect(s, METAL_L, 17, 6, 13, 1)
    for x in range(2, 30, 4):
        fill_rect(s, YELLOW, x, 2, 2, 3)
    lamp = LED_GREEN if on else LED_RED
    fill_rect(s, lamp, 14, 0, 4, 2)
    fill_rect(g, lamp, 14, 0, 4, 2)
    return Sprite(s, g)


def _elevator_panel(on=False):
    s, g = new_surface(10, 16), new_surface(10, 16)
    fill_rect(s, OUT, 0, 0, 10, 16)
    fill_rect(s, METAL, 1, 1, 8, 14)
    screen = (60, 200, 90) if on else (150, 40, 34)
    fill_rect(s, screen, 2, 2, 6, 3)
    fill_rect(g, screen, 2, 2, 6, 3)
    fill_rect(s, (16, 12, 14), 2, 7, 6, 7)
    if on:
        fill_rect(s, METAL_L, 2, 7, 6, 7)
        fill_rect(s, METAL_D, 3, 9, 4, 1)
    else:
        for x, c in ((3, RED), (5, (60, 100, 220)), (7, YELLOW)):
            pygame.draw.line(s, c, (x, 8), (x - 1, 13))
    return Sprite(s, g)


def _crowbar_rack(with_bar=True):
    s = new_surface(16, 14)
    fill_rect(s, (58, 50, 44), 0, 0, 16, 14)
    for y in range(2, 14, 3):
        for x in range(2, 16, 3):
            put_pixel(s, (40, 34, 30), x, y)
    if with_bar:
        pygame.draw.line(s, RED, (3, 11), (12, 2), 2)
        put_pixel(s, METAL_L, 13, 2)
        put_pixel(s, METAL_L, 13, 3)
        put_pixel(s, METAL_L, 2, 12)
    else:   # Kreide-Umriss: hier hing mal ein Brecheisen
        for i in range(10):
            put_pixel(s, (150, 146, 136), 3 + i, 12 - i)
    return Sprite(s)


def _sign_shaft():
    s = new_surface(24, 10)
    fill_rect(s, OUT, 0, 0, 24, 10)
    fill_rect(s, (220, 180, 40), 1, 1, 22, 8)
    for x in range(-8, 24, 4):
        for i in range(8):
            if 1 <= x + i < 7 or 17 <= x + i < 23:
                put_pixel(s, OUT, x + i, 1 + i)
    fill_rect(s, OUT, 11, 2, 2, 4)
    fill_rect(s, OUT, 11, 7, 2, 1)
    return Sprite(s)


def _checkpoint(on=False):
    s, g = new_surface(8, 16), new_surface(8, 16)
    fill_rect(s, METAL_D, 3, 4, 2, 11)
    fill_rect(s, METAL, 1, 14, 6, 2)
    fill_rect(s, METAL, 1, 0, 6, 4)
    color = LED_GREEN if on else (240, 170, 60)
    fill_rect(s, color, 2, 1, 4, 2)
    fill_rect(g, color, 2, 1, 4, 2)
    return Sprite(s, g)


def _torch_holder():
    s = new_surface(6, 8)
    fill_rect(s, WOOD_D, 2, 3, 2, 5)
    fill_rect(s, METAL_D, 1, 2, 4, 2)
    return Sprite(s)


def _barrel():
    s = new_surface(12, 14)
    fill_rect(s, (40, 24, 20), 0, 0, 12, 14)
    fill_rect(s, (110, 50, 34), 1, 1, 10, 13)
    fill_rect(s, (150, 70, 44), 3, 1, 2, 13)
    for y in (4, 9):
        fill_rect(s, (70, 32, 24), 1, y, 10, 1)
    fill_rect(s, (255, 150, 60), 1, 0, 10, 1)
    return Sprite(s, _glow_line(12, 14, 1, 0, 10, (255, 150, 60)))


def _glow_line(w, h, x, y, length, color):
    g = new_surface(w, h)
    fill_rect(g, color, x, y, length, 1)
    return g


def _lamp():
    s, g = new_surface(8, 10), new_surface(8, 10)
    fill_rect(s, OUT, 4, 0, 1, 4)
    fill_rect(s, METAL, 1, 4, 6, 3)
    fill_rect(s, METAL_L, 2, 4, 4, 1)
    fill_rect(s, (255, 232, 150), 3, 7, 2, 2)
    fill_rect(g, (255, 232, 150), 3, 7, 2, 2)
    return Sprite(s, g)


def _pedestal():
    """Metallsockel mit Gesicht (wie im Referenzbild), darauf brennt eine lila Flamme."""
    s, g = new_surface(14, 16), new_surface(14, 16)
    fill_rect(s, OUT, 1, 2, 12, 11)
    fill_rect(s, (44, 44, 56), 2, 3, 10, 9)
    fill_rect(s, (68, 68, 82), 2, 3, 10, 1)
    for x in (4, 9):
        put_pixel(s, (180, 120, 255), x, 6)
        put_pixel(g, (180, 120, 255), x, 6)
    for x in (5, 7, 9):
        put_pixel(s, OUT, x, 9)
    fill_rect(s, (90, 40, 42), 0, 12, 14, 4)
    fill_rect(s, (150, 60, 50), 0, 12, 14, 1)
    return Sprite(s, g)


def _laser_emitter():
    s, g = new_surface(8, 6), new_surface(8, 6)
    fill_rect(s, OUT, 0, 0, 8, 6)
    fill_rect(s, METAL_D, 1, 1, 6, 4)
    fill_rect(s, LED_RED, 3, 2, 2, 2)
    fill_rect(g, LED_RED, 3, 2, 2, 2)
    return Sprite(s, g)


_BUILDERS = {
    "sign_warning": _sign_warning,
    "note_post": _note_post,
    "stone": _stone,
    "stone_red": _stone_red,
    "stone_red_moved": _stone_red_moved,
    "boulder": _boulder,
    "tower": _tower,
    "door_metal": _door_metal,
    "door_metal_open": _door_metal_open,
    "table_newspaper": _table_newspaper,
    "note_wall": _note_wall,
    "key_board": _key_board,
    "key_board_empty": lambda: _key_board(with_key=False),
    "jeep": _jeep,
    "fence": _fence,
    "gate": _gate,
    "fusebox": _fusebox,
    "fusebox_on": lambda: _fusebox(on=True),
    "keypad": _keypad,
    "keypad_ok": lambda: _keypad(ok=True),
    "hangar_door": _hangar_door,
    "cactus": _cactus,
    "poster": _poster,
    "bulletin": _bulletin,
    "locker": _locker,
    "locker_open": lambda: _locker(open_door=True),
    "crate": _crate,
    "crate_open": _crate_open,
    "pushcrate": _pushcrate,
    "secret_file": _secret_file,
    "secret_file_open": lambda: _secret_file(opened=True),
    "pushcrate_alien": _pushcrate_alien,
    "drone": _drone,
    "drone_alien": lambda: _drone(alien=True),
    "toolbox": _toolbox,
    "toolbox_open": lambda: _toolbox(opened=True),
    "cable_reel": _cable_reel,
    "cable_reel_empty": lambda: _cable_reel(empty=True),
    "ufo_tarp": _ufo_tarp,
    "whiteboard": _whiteboard,
    "radio_desk": _radio_desk,
    "elevator": _elevator,
    "elevator_on": lambda: _elevator(on=True),
    "elevator_panel": _elevator_panel,
    "elevator_panel_on": lambda: _elevator_panel(on=True),
    "crowbar_rack": _crowbar_rack,
    "crowbar_rack_empty": lambda: _crowbar_rack(with_bar=False),
    "sign_shaft": _sign_shaft,
    "checkpoint": _checkpoint,
    "checkpoint_on": lambda: _checkpoint(on=True),
    "torch_holder": _torch_holder,
    "barrel": _barrel,
    "lamp": _lamp,
    "pedestal": _pedestal,
    "laser_emitter": _laser_emitter,
}


# ===========================================================================
# ITEM-ICONS (12x12 Pixel, wie die Tränke im Referenzbild)
# ===========================================================================
_icon_cache = {}


def make_item_icon(name, scale=1):
    """Gibt das Icon eines Items zurück (optional vergrößert)."""
    key = (name, scale)
    if key not in _icon_cache:
        icon = _ICON_BUILDERS[name]()
        if scale != 1:
            icon = pygame.transform.scale(icon, (12 * scale, 12 * scale))
        _icon_cache[key] = icon
    return _icon_cache[key]


def _icon_key(metal=YELLOW, charm=None):
    s = new_surface(12, 12)
    pygame.draw.circle(s, OUT, (3, 3), 3)
    pygame.draw.circle(s, metal, (3, 3), 2)
    put_pixel(s, OUT, 3, 3)
    pygame.draw.line(s, OUT, (5, 5), (10, 10), 3)
    pygame.draw.line(s, metal, (5, 5), (10, 10), 1)
    put_pixel(s, metal, 9, 7)
    put_pixel(s, metal, 7, 9)
    if charm:
        fill_rect(s, OUT, 0, 7, 4, 5)
        fill_rect(s, charm, 1, 8, 2, 3)
        put_pixel(s, OUT, 1, 9)
    return s


def _icon_fuse():
    s = new_surface(12, 12)
    fill_rect(s, OUT, 1, 3, 10, 6)
    fill_rect(s, METAL_L, 1, 4, 2, 4)
    fill_rect(s, METAL_L, 9, 4, 2, 4)
    fill_rect(s, (190, 200, 210), 3, 4, 6, 4)
    fill_rect(s, RED_L, 5, 4, 2, 4)
    return s


def _icon_gear():
    s = new_surface(12, 12)
    for angle in range(0, 360, 45):
        rad = math.radians(angle)
        x, y = 6 + math.cos(rad) * 5, 6 + math.sin(rad) * 5
        fill_rect(s, METAL, int(x) - 1, int(y) - 1, 2, 2)
    pygame.draw.circle(s, METAL, (6, 6), 4)
    pygame.draw.circle(s, METAL_L, (5, 5), 2)
    pygame.draw.circle(s, OUT, (6, 6), 1)
    return s


def _icon_cable(fixed=False):
    s = new_surface(12, 12)
    points = [(1, 10), (3, 6), (6, 5), (9, 6), (11, 2)]
    pygame.draw.lines(s, (30, 28, 32), False, points, 2)
    put_pixel(s, (220, 140, 60), 1, 10)
    put_pixel(s, (220, 140, 60), 11, 2)
    if fixed:
        fill_rect(s, (80, 80, 90), 5, 4, 3, 3)
    else:
        fill_rect(s, (230, 120, 40), 5, 4, 2, 2)
        put_pixel(s, (255, 220, 100), 6, 3)
    return s


def _icon_tape():
    s = new_surface(12, 12)
    pygame.draw.circle(s, (34, 32, 36), (6, 6), 5)
    pygame.draw.circle(s, (70, 68, 74), (5, 5), 5, 1)
    pygame.draw.circle(s, (0, 0, 0, 0), (6, 6), 2)
    return s


def _icon_board():
    s = new_surface(12, 12)
    fill_rect(s, OUT, 0, 1, 12, 10)
    fill_rect(s, (40, 110, 60), 1, 2, 10, 8)
    for y in (3, 6, 8):
        fill_rect(s, (210, 180, 80), 1, y, 4, 1)
    fill_rect(s, (20, 20, 24), 6, 3, 4, 4)
    put_pixel(s, (190, 120, 255), 8, 8)
    return s


def _icon_crowbar():
    s = new_surface(12, 12)
    pygame.draw.line(s, OUT, (2, 11), (10, 2), 3)
    pygame.draw.line(s, RED_L, (2, 11), (10, 2), 1)
    put_pixel(s, METAL_L, 11, 2)
    put_pixel(s, METAL_L, 11, 3)
    put_pixel(s, METAL_L, 1, 11)
    return s


def _icon_fuel_cell():
    s = new_surface(12, 12)
    fill_rect(s, OUT, 3, 0, 6, 12)
    fill_rect(s, METAL_L, 4, 1, 4, 2)
    fill_rect(s, (150, 110, 255), 4, 3, 4, 7)
    fill_rect(s, (220, 200, 255), 5, 4, 1, 5)
    fill_rect(s, METAL_L, 4, 10, 4, 1)
    return s


def _icon_laser_cutter():
    s = new_surface(12, 12)
    fill_rect(s, OUT, 1, 4, 9, 5)
    fill_rect(s, METAL, 2, 5, 7, 3)
    fill_rect(s, (60, 64, 80), 3, 8, 3, 3)
    fill_rect(s, LED_RED, 10, 6, 2, 1)
    put_pixel(s, YELLOW, 4, 5)
    return s


def _icon_crystal():
    s = new_surface(12, 12)
    pygame.draw.polygon(s, OUT, [(6, 0), (10, 5), (6, 11), (2, 5)])
    pygame.draw.polygon(s, (170, 100, 255), [(6, 1), (9, 5), (6, 10), (3, 5)])
    fill_rect(s, (240, 210, 255), 5, 3, 1, 4)
    return s


_ICON_BUILDERS = {
    "fuel_cell": _icon_fuel_cell,
    "laser_cutter": _icon_laser_cutter,
    "crystal": _icon_crystal,
    "key": _icon_key,
    "jeep_key": lambda: _icon_key(METAL_L, charm=(140, 210, 140)),
    "fuse": _icon_fuse,
    "gear": _icon_gear,
    "cable_broken": _icon_cable,
    "tape": _icon_tape,
    "cable_fixed": lambda: _icon_cable(fixed=True),
    "circuit_board": _icon_board,
    "crowbar": _icon_crowbar,
}
