"""
Kleine Zeichenhelfer und Farben für die prozedurale Pixel-Art.

Wird von assets_gen.py (Tiles, Hintergrund, Spieler) und assets_decor.py
(Dekoration) gemeinsam benutzt.
"""
import pygame


class Sprite:
    """Ein Bild plus optionales Leucht-Bild.

    image: wird von der Dunkelheit abgedunkelt
    glow:  wird NACH der Dunkelheit gezeichnet und bleibt hell (LEDs, Flammen, ...)
    """

    def __init__(self, image, glow=None):
        self.image = image
        self.glow = glow


# Häufig benutzte Farben -----------------------------------------------------
OUT = (18, 12, 16)          # Umrisslinie
METAL_D = (40, 40, 48)
METAL = (66, 66, 76)
METAL_L = (104, 104, 116)
WOOD_D = (54, 34, 24)
WOOD = (88, 58, 38)
WOOD_L = (122, 82, 52)
PAPER = (214, 202, 172)
PAPER_D = (160, 148, 122)
RED = (176, 42, 38)
RED_L = (236, 92, 60)
YELLOW = (240, 200, 70)
LED_RED = (255, 70, 55)
LED_GREEN = (90, 240, 110)
OLIVE_D = (50, 58, 36)
OLIVE = (72, 82, 50)
OLIVE_L = (98, 110, 66)
SLIME = (110, 200, 80)
SLIME_D = (60, 120, 50)
ALIEN = (170, 100, 255)


def new_surface(width, height):
    """Leere, durchsichtige Fläche."""
    return pygame.Surface((width, height), pygame.SRCALPHA)


def fill_rect(surface, color, x, y, w, h):
    surface.fill(color, (x, y, w, h))


def put_pixel(surface, color, x, y):
    """Setzt einen Pixel, aber nur innerhalb der Fläche (kein Fehler am Rand)."""
    if 0 <= x < surface.get_width() and 0 <= y < surface.get_height():
        surface.set_at((x, y), color)


def lerp_color(a, b, t):
    """Mischt zwei Farben: t=0 -> a, t=1 -> b."""
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def darken(color, factor):
    return tuple(int(c * factor) for c in color[:3])


def from_strings(rows, palette):
    """Baut ein Bild aus Textzeilen. Jedes Zeichen steht für eine Farbe.

    '.' ist durchsichtig, alle anderen Zeichen werden in palette nachgeschlagen.
    """
    width = max(len(row) for row in rows)
    surface = new_surface(width, len(rows))
    for y, row in enumerate(rows):
        for x, char in enumerate(row):
            if char != "." and char in palette:
                surface.set_at((x, y), palette[char])
    return surface
