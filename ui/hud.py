"""
HUD (Head-Up-Display): Ziel oben links, Item-Leiste unten rechts,
Interaktionshinweis über Objekten und kurze Meldungen ("Toasts").
"""
import math

import pygame

import assets_gen
import dossiers
from settings import COLOR_GOLD, COLOR_TEXT, COLOR_TEXT_DIM, HEIGHT, WIDTH
from ui.pixel_font import draw_text, text_width
from ui.widgets import draw_panel


class HUD:
    """Zeichnet alle Anzeigen über dem Spielbild."""

    TOAST_TIME = 2.5

    def __init__(self):
        self.toasts = []   # Liste von [Text, Farbe, Restzeit]

    def toast(self, text, color=COLOR_TEXT):
        """Kurze Meldung oben in der Mitte, z. B. "Erhalten: Sicherung"."""
        self.toasts.append([text, color, self.TOAST_TIME])

    def update(self, dt):
        for toast in self.toasts:
            toast[2] -= dt
        self.toasts = [t for t in self.toasts if t[2] > 0]

    def draw(self, surface, play, show_items=True):
        self._draw_objective(surface, play.level.current_objective())
        if show_items:
            self._draw_items(surface, play.data.inventory)
            self._draw_journal_icon(surface, play.data.journal)
            self._draw_secret_counter(surface, play.data)
        if play.focus is not None and not play.dialog.active:
            self._draw_prompt(surface, play)
        self._draw_toasts(surface)

    @staticmethod
    def _draw_objective(surface, objective):
        if not objective:
            return
        text = "Ziel: " + objective
        draw_panel(surface, (4, 4, text_width(text) + 10, 14), alpha=170)
        draw_text(surface, text, 9, 7, COLOR_TEXT_DIM)

    @staticmethod
    def _draw_items(surface, inventory):
        """Item-Icons unten rechts (wie die Tränke im Referenzbild)."""
        items = inventory.get_items()[-8:]
        x = WIDTH - 6 - len(items) * 15
        for item in items:
            pygame.draw.rect(surface, (20, 14, 20), (x - 1, HEIGHT - 19, 14, 14))
            surface.blit(assets_gen.make_item_icon(item.icon), (x, HEIGHT - 18))
            x += 15
        if items:
            draw_text(surface, "[I]", WIDTH - 6, HEIGHT - 30, COLOR_TEXT_DIM, align="right")

    @staticmethod
    def _draw_journal_icon(surface, journal):
        """Kleines Notizbuch unten links, sobald es Hinweise gibt."""
        if not journal:
            return
        x, y = 6, HEIGHT - 18
        pygame.draw.rect(surface, (20, 14, 20), (x - 1, y - 1, 14, 14))
        pygame.draw.rect(surface, (120, 60, 50), (x + 1, y, 10, 12))
        pygame.draw.rect(surface, (222, 214, 190), (x + 3, y + 1, 7, 10))
        for line in (3, 5, 7):
            pygame.draw.line(surface, (110, 110, 150), (x + 4, y + line), (x + 8, y + line))
        draw_text(surface, f"[J] {len(journal)}", x + 16, y + 2, COLOR_TEXT_DIM)

    @staticmethod
    def _draw_secret_counter(surface, data):
        """Kleiner Aktenordner mit "gefunden/gesamt", sobald man eine Akte hat."""
        found = dossiers.found_count(data)
        if not found:
            return
        x, y = 6, HEIGHT - 34
        pygame.draw.rect(surface, (20, 14, 20), (x - 1, y - 1, 14, 12))
        pygame.draw.rect(surface, (196, 160, 96), (x, y + 1, 12, 9))
        pygame.draw.rect(surface, (170, 134, 76), (x, y, 5, 2))
        pygame.draw.rect(surface, (176, 42, 38), (x + 3, y + 4, 6, 3))
        draw_text(surface, f"{found}/{dossiers.total()}", x + 16, y + 1, COLOR_GOLD)

    @staticmethod
    def _draw_prompt(surface, play):
        obj = play.focus
        cam_x, cam_y = play.camera.offset
        text = "[E] " + obj.prompt(play)
        width = text_width(text) + 8
        bob = int(math.sin(play.time * 4) * 1.5)
        x = max(2, min(WIDTH - width - 2, obj.rect.centerx - cam_x - width // 2))
        y = max(2, obj.rect.top - cam_y - 16 + bob)
        draw_panel(surface, (x, y, width, 13), alpha=210)
        draw_text(surface, text, x + 4, y + 2, COLOR_GOLD)

    def _draw_toasts(self, surface):
        y = 22
        for text, color, remaining in self.toasts:
            if remaining < 0.4 and int(remaining * 20) % 2:
                continue   # kurz vor dem Verschwinden blinken
            width = text_width(text) + 12
            draw_panel(surface, (WIDTH // 2 - width // 2, y, width, 14), alpha=220)
            draw_text(surface, text, WIDTH // 2, y + 3, color, align="center")
            y += 16
