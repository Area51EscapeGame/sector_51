"""
Dynamisches Licht mit Dunkelheit und Vignette.

So funktioniert es (vereinfacht):
1. Eine "Lichtkarte" wird mit der Grundhelligkeit (ambient, sehr dunkel) gefüllt.
2. Für jede Lichtquelle wird ein weicher, runder Farbverlauf auf die Lichtkarte
   ADDIERT (heller).
3. Die Spielwelt wird mit der Lichtkarte MULTIPLIZIERT: Wo die Karte dunkel
   ist, wird die Welt dunkel, wo sie hell ist, bleibt die Welt sichtbar.
4. Zum Schluss dunkelt eine Vignette die Bildränder ab.
"""
import pygame

from settings import HEIGHT, WIDTH


class LightingSystem:
    """Berechnet die Beleuchtung für ein Bild."""

    def __init__(self):
        self.light_map = pygame.Surface((WIDTH, HEIGHT))
        self.vignette = self._make_vignette()
        self._cache = {}  # (Radius, Farbe) -> fertiges Licht-Bild

    def _light_texture(self, radius, color, strength=1.0):
        """Runder Farbverlauf: in der Mitte hell, nach außen schwarz."""
        radius = max(4, int(radius) // 2 * 2)   # runden -> weniger verschiedene Bilder
        key = (radius, tuple(color), strength)
        if key not in self._cache:
            texture = pygame.Surface((radius * 2, radius * 2))
            texture.fill((0, 0, 0))
            for r in range(radius, 0, -1):
                brightness = (1 - r / radius) ** 1.4 * strength
                shade = tuple(min(255, int(c * brightness)) for c in color)
                pygame.draw.circle(texture, shade, (radius, radius), r)
            self._cache[key] = texture
        return self._cache[key]

    @staticmethod
    def _make_vignette():
        """Bild, das zur Mitte hin weiß und zu den Ecken hin dunkler ist."""
        small = pygame.Surface((90, 60))
        for y in range(60):
            for x in range(90):
                dx, dy = (x - 45) / 45, (y - 30) / 30
                dist = min(1.0, (dx * dx + dy * dy) ** 0.5 / 1.25)
                value = int(255 - 150 * dist ** 2.2)
                small.set_at((x, y), (value, value, value))
        return pygame.transform.smoothscale(small, (WIDTH, HEIGHT))

    def apply(self, world, ambient, lights, cam_x, cam_y):
        """Dunkelt die Welt-Fläche ab und hellt sie an den Lichtquellen auf.

        lights: Liste von (x, y, radius, farbe) in Weltkoordinaten
        """
        self.light_map.fill(ambient)
        for x, y, radius, color in lights:
            sx, sy = int(x - cam_x), int(y - cam_y)
            if sx + radius < 0 or sx - radius > WIDTH or sy + radius < 0 or sy - radius > HEIGHT:
                continue  # Licht ist nicht im Bild
            texture = self._light_texture(radius, color)
            half = texture.get_width() // 2
            self.light_map.blit(texture, (sx - half, sy - half), special_flags=pygame.BLEND_RGB_ADD)
        world.blit(self.light_map, (0, 0), special_flags=pygame.BLEND_RGB_MULT)

    def add_haze(self, surface, lights, cam_x, cam_y, strength=0.16):
        """Leichter Lichtschein, der auch den Hintergrund etwas aufhellt."""
        for x, y, radius, color in lights:
            sx, sy = int(x - cam_x), int(y - cam_y)
            if sx + radius < 0 or sx - radius > WIDTH or sy + radius < 0 or sy - radius > HEIGHT:
                continue
            texture = self._light_texture(radius, color, strength)
            half = texture.get_width() // 2
            surface.blit(texture, (sx - half, sy - half), special_flags=pygame.BLEND_RGB_ADD)

    def apply_vignette(self, surface):
        surface.blit(self.vignette, (0, 0), special_flags=pygame.BLEND_RGB_MULT)
