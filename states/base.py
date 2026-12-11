"""
Basisklasse für alle Spielzustände.
"""
import pygame

from settings import HEIGHT, WIDTH


class State:
    """Ein Zustand des Spiels (Menü, Spiel, Pause, ...).

    is_overlay = True bedeutet: Der Zustand ist durchsichtig und der Zustand
    darunter wird weiterhin gezeichnet (z. B. Pause über dem Spiel).
    """

    is_overlay = False

    def __init__(self, game):
        self.game = game

    def enter(self):
        """Wird aufgerufen, wenn der Zustand auf den Stapel kommt."""

    def exit(self):
        """Wird aufgerufen, wenn der Zustand vom Stapel genommen wird."""

    def resume(self):
        """Wird aufgerufen, wenn der Zustand darüber geschlossen wurde."""

    def handle_event(self, event):
        """Verarbeitet ein einzelnes pygame-Event (Taste gedrückt usw.)."""

    def update(self, dt):
        """Spiellogik, dt = vergangene Zeit in Sekunden."""

    def draw(self, surface):
        """Zeichnet den Zustand auf die (kleine) Spielfläche."""


def dim_screen(surface, alpha=150):
    """Dunkelt das Bild ab (Hintergrund für Overlays)."""
    shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    shade.fill((0, 0, 0, alpha))
    surface.blit(shade, (0, 0))
