"""
Kamera: folgt dem Spieler weich und bleibt innerhalb der Levelgrenzen.
Kann außerdem kurz wackeln (z. B. bei einem Beben in einem Story-Ereignis).
"""
import random

from settings import HEIGHT, WIDTH


class Camera:
    """Bestimmt, welcher Ausschnitt der Welt auf dem Bildschirm zu sehen ist."""

    def __init__(self, level_width, level_height):
        self.level_width = level_width
        self.level_height = level_height
        self.x = 0.0
        self.y = 0.0
        self.shake_time = 0.0      # wie lange noch gewackelt wird
        self.shake_strength = 0
        self.jitter = (0, 0)       # aktueller Wackel-Versatz (pro Bild neu)

    def shake(self, seconds, strength=3):
        """Lässt das Bild für einige Sekunden wackeln."""
        self.shake_time = max(self.shake_time, seconds)
        self.shake_strength = strength

    def update(self, dt):
        self.shake_time = max(0.0, self.shake_time - dt)
        if self.shake_time > 0:
            power = max(1, round(self.shake_strength * min(1.0, self.shake_time * 2)))
            self.jitter = (random.randint(-power, power), random.randint(-power, power))
        else:
            self.jitter = (0, 0)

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
        """Ganzzahliger Versatz (für scharfe Pixel), inklusive Wackeln."""
        return int(self.x) + self.jitter[0], int(self.y) + self.jitter[1]
