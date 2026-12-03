"""
Kamera: folgt dem Spieler weich und bleibt innerhalb der Levelgrenzen.
"""
from settings import HEIGHT, WIDTH


class Camera:
    """Bestimmt, welcher Ausschnitt der Welt auf dem Bildschirm zu sehen ist."""

    def __init__(self, level_width, level_height):
        self.level_width = level_width
        self.level_height = level_height
        self.x = 0.0
        self.y = 0.0

    def follow(self, rect, facing, dt, snap=False):
        """Bewegt die Kamera Richtung Spieler (etwas Vorausschau in Blickrichtung)."""
        target_x = rect.centerx - WIDTH / 2 + facing * 24
        target_y = rect.centery - HEIGHT / 2 - 10
        if snap:
            self.x, self.y = target_x, target_y
        else:
            smooth = min(1.0, dt * 5)
            self.x += (target_x - self.x) * smooth
            self.y += (target_y - self.y) * smooth
        self.x = max(0.0, min(self.x, self.level_width - WIDTH))
        self.y = max(0.0, min(self.y, self.level_height - HEIGHT))

    @property
    def offset(self):
        """Ganzzahliger Versatz (für scharfe Pixel)."""
        return int(self.x), int(self.y)
