"""
Kleine Zeichenhelfer für Menüs und Fenster (Panels, Item-Slots, Steuerungshilfe).
"""
import pygame

from settings import (COLOR_ACCENT, COLOR_GOLD, COLOR_TEXT, COLOR_TEXT_DIM, COLOR_UI_BG,
                      COLOR_UI_BORDER)
from ui.pixel_font import LINE_HEIGHT, draw_text


def draw_panel(surface, rect, alpha=230, border=COLOR_UI_BORDER, background=COLOR_UI_BG):
    """Zeichnet ein halbtransparentes Fenster mit Pixel-Rahmen."""
    rect = pygame.Rect(rect)
    panel = pygame.Surface(rect.size, pygame.SRCALPHA)
    panel.fill((*background, alpha))
    surface.blit(panel, rect.topleft)
    pygame.draw.rect(surface, border, rect, 1)
    # kleine helle Ecken für den "glühenden" Look
    for corner in (rect.topleft, (rect.right - 1, rect.top),
                   (rect.left, rect.bottom - 1), (rect.right - 1, rect.bottom - 1)):
        surface.set_at(corner, COLOR_ACCENT)


def draw_slot(surface, x, y, size, icon=None, selected=False, marked=False):
    """Zeichnet ein Inventarfeld, optional mit Icon."""
    rect = pygame.Rect(x, y, size, size)
    pygame.draw.rect(surface, (24, 18, 24), rect)
    color = COLOR_GOLD if selected else (COLOR_ACCENT if marked else (70, 44, 44))
    pygame.draw.rect(surface, color, rect, 1)
    if icon is not None:
        surface.blit(icon, (x + (size - icon.get_width()) // 2, y + (size - icon.get_height()) // 2))


CONTROLS = [
    ("A / D  oder  Pfeile", "Laufen"),
    ("Leertaste", "Springen"),
    ("W / S  oder  Pfeile", "Leiter hoch / runter"),
    ("E", "Untersuchen / Benutzen"),
    ("I", "Inventar (Items kombinieren)"),
    ("J", "Journal + Geheimakten"),
    ("M", "Ton aus / an"),
    ("ESC", "Pause / Zurück"),
    ("F11", "Vollbild an/aus"),
]


def draw_controls(surface, rect):
    """Zeichnet die Steuerungsübersicht in ein Panel."""
    rect = pygame.Rect(rect)
    draw_panel(surface, rect)
    draw_text(surface, "STEUERUNG", rect.centerx, rect.y + 8, COLOR_ACCENT, align="center")
    y = rect.y + 26
    for key, action in CONTROLS:
        draw_text(surface, key, rect.x + 14, y, COLOR_GOLD)
        draw_text(surface, action, rect.x + 120, y, COLOR_TEXT)
        y += LINE_HEIGHT + 1
    draw_text(surface, "ESC / Enter: zurück", rect.centerx, rect.bottom - 16, COLOR_TEXT_DIM,
              align="center")
