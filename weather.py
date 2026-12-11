"""
Wetter und Umgebungseffekte: Regen, Blitze, Schleimtropfen, Staub und Sporen.

Was davon in einem Level vorkommt, steht im "look"-Block der Leveldaten:
    "rain": true                                -> Regen + gelegentliche Blitze
    "slime": 0.6                                -> Schleim tropft von Kanten
    "particles": [{"type": "spores", "rate": 6}] -> schwebende Teilchen
"""
import math
import random

import audio
from settings import HEIGHT, PLATFORM_TILES, SOLID_TILES, TILE, WIDTH


class Rain:
    """Regen in drei Schichten.

    Die beiden hinteren Schichten sind nur Optik (sie werden hinter der Welt
    gezeichnet und verschwinden deshalb hinter Wänden und Dächern). Die vordere
    Schicht fliegt durch die echte Welt: Trifft ein Tropfen ein festes Tile
    oder eine Plattform, spritzt er auf. So regnet es nicht durch Dächer.
    """

    # (Anzahl, Fallgeschwindigkeit, Länge, Farbe, Parallax)
    BACK_LAYERS = [(60, 250, 3, (64, 72, 104), 0.3), (55, 320, 5, (92, 104, 140), 0.6)]
    FRONT = (90, 420, 7, (150, 165, 200))
    WIND = -0.22               # Tropfen fliegen schräg nach links
    LIGHTNING_MIN, LIGHTNING_MAX = 9.0, 20.0

    def __init__(self, level):
        self.level = level
        self.back = []          # Bildschirm-Koordinaten [x, y, Schicht]
        for index, (count, *_rest) in enumerate(self.BACK_LAYERS):
            for _ in range(count):
                self.back.append([random.uniform(0, WIDTH), random.uniform(0, HEIGHT), index])
        self.front = []         # Welt-Koordinaten [x, y]
        self.last_cam = None
        self.flash = 0.0        # Helligkeit des Blitzes (0..1)
        self.next_lightning = random.uniform(4, 10)
        self.thunder_timer = -1.0

    def _spawn_front(self, cam_x, cam_y, anywhere=False):
        x = cam_x + random.uniform(-20, WIDTH + 80)
        y = cam_y + (random.uniform(-20, HEIGHT) if anywhere else random.uniform(-60, -5))
        return [x, y]

    def update(self, dt, cam_x, cam_y, particles):
        # Hintere Schichten: bei Kamerabewegung etwas mitschieben (Tiefenwirkung)
        if self.last_cam is not None:
            dx, dy = cam_x - self.last_cam[0], cam_y - self.last_cam[1]
        else:
            dx = dy = 0
        self.last_cam = (cam_x, cam_y)
        for drop in self.back:
            _count, speed, _length, _color, parallax = self.BACK_LAYERS[drop[2]]
            drop[0] += speed * self.WIND * dt - dx * parallax
            drop[1] += speed * dt - dy * parallax
            if drop[1] > HEIGHT:
                drop[0], drop[1] = random.uniform(0, WIDTH + 40), random.uniform(-20, 0)
            drop[0] %= WIDTH + 40

        # Vordere Schicht: kollidiert mit der Welt
        count, speed, _length, color = self.FRONT
        while len(self.front) < count:
            self.front.append(self._spawn_front(cam_x, cam_y, anywhere=not self.front))
        for drop in self.front:
            drop[0] += speed * self.WIND * dt
            drop[1] += speed * dt
            if drop[1] < 0:
                continue   # noch über der Karte (dort gilt alles als Fels) -> weiterfallen
            tx, ty = int(drop[0] // TILE), int(drop[1] // TILE)
            tile = self.level.tile_at(tx, ty)
            hit_platform = tile in PLATFORM_TILES and drop[1] - ty * TILE < 5
            if tile in SOLID_TILES or hit_platform:
                surface_y = ty * TILE
                particles.emit(drop[0], surface_y, color, count=2, vx=(-30, 30), vy=(-45, -15),
                               life=(0.12, 0.25), gravity=380, glow=False)
                drop[:] = self._spawn_front(cam_x, cam_y)
            elif drop[1] > cam_y + HEIGHT + 10 or drop[0] < cam_x - 40:
                drop[:] = self._spawn_front(cam_x, cam_y)

        self._update_lightning(dt)

    def _update_lightning(self, dt):
        self.flash = max(0.0, self.flash - dt * 3.5)
        self.next_lightning -= dt
        if self.next_lightning <= 0:
            self.flash = 1.0
            self.next_lightning = random.uniform(self.LIGHTNING_MIN, self.LIGHTNING_MAX)
            self.thunder_timer = random.uniform(0.3, 1.2)   # Donner kommt etwas später
        if self.thunder_timer > 0:
            self.thunder_timer -= dt
            if self.thunder_timer <= 0:
                audio.play("thunder")

    def ambient_boost(self):
        """Wie stark der Blitz die Grundhelligkeit gerade anhebt (0..~90)."""
        flicker = 1.0 if self.flash < 0.6 else (0.6 + 0.4 * math.sin(self.flash * 40))
        return int(90 * self.flash * flicker)

    def draw_back(self, surface):
        for x, y, layer in self.back:
            _count, _speed, length, color, _parallax = self.BACK_LAYERS[layer]
            self._line(surface, x, y, length, color)

    def draw_front(self, surface, cam_x, cam_y):
        _count, _speed, length, color = self.FRONT
        for x, y in self.front:
            self._line(surface, x - cam_x, y - cam_y, length, color)

    def _line(self, surface, x, y, length, color):
        for i in range(length):   # schräger Strich aus Pixeln
            px, py = int(x - i * self.WIND), int(y - i)
            if 0 <= px < WIDTH and 0 <= py < HEIGHT:
                surface.set_at((px, py), color)


class Drips:
    """Schleimtropfen, die von Kanten fallen und am Boden zerplatzen."""

    GRAVITY = 520.0

    def __init__(self, points, level, rate=1.0):
        self.sources = []
        for x, y in points:
            floor = self._find_floor(level, x, y)
            if floor is not None:
                self.sources.append([x, y, floor, random.uniform(0.5, 4.0)])
        self.rate = max(0.1, rate)
        self.drops = []        # [x, y, Geschwindigkeit, Boden]
        self.color = (150, 240, 120)

    @staticmethod
    def _find_floor(level, x, y):
        """Sucht unter einem Tropfpunkt den nächsten Boden."""
        tx = int(x // TILE)
        for ty in range(int(y // TILE), level.rows + 1):
            tile = level.tile_at(tx, ty)
            if tile in SOLID_TILES or tile in PLATFORM_TILES:
                return ty * TILE
        return None

    def update(self, dt, cam_x, particles):
        for source in self.sources:
            source[3] -= dt * self.rate
            if source[3] <= 0:
                source[3] = random.uniform(1.5, 5.0)
                self.drops.append([source[0], source[1], 0.0, source[2]])
        for drop in self.drops:
            drop[2] += self.GRAVITY * dt
            drop[1] += drop[2] * dt
            if drop[1] >= drop[3]:
                particles.emit(drop[0], drop[3], self.color, count=3, vx=(-25, 25),
                               vy=(-40, -10), life=(0.15, 0.35), gravity=300)
                if cam_x - 20 < drop[0] < cam_x + WIDTH + 20 and random.random() < 0.35:
                    audio.play("drip", volume=0.5)
        self.drops = [d for d in self.drops if d[1] < d[3]]

    def draw(self, surface, cam_x, cam_y):
        for x, y, _speed, _floor in self.drops:
            surface.fill(self.color, (int(x - cam_x), int(y - cam_y), 1, 2))


class AmbientParticles:
    """Schwebende Teilchen im Bild: Staub, Sporen oder Funken."""

    def __init__(self, kind, rate):
        self.kind = kind
        self.rate = rate       # Teilchen pro Sekunde
        self.carry = 0.0

    def update(self, dt, cam_x, cam_y, particles):
        self.carry += self.rate * dt
        while self.carry >= 1:
            self.carry -= 1
            x = cam_x + random.uniform(0, WIDTH)
            y = cam_y + random.uniform(0, HEIGHT)
            if self.kind == "dust":
                particles.emit(x, y, (130, 118, 104), vx=(-5, 5), vy=(-3, 3), life=(2.5, 5.0),
                               glow=False)
            elif self.kind == "spores":
                color = random.choice([(170, 100, 255), (110, 255, 150), (255, 130, 220)])
                particles.emit(x, y, color, vx=(-6, 6), vy=(-14, -4), life=(2.5, 5.5))
            elif self.kind == "sparks":
                particles.sparks(x, cam_y + random.uniform(10, 50), count=6)
                if random.random() < 0.5:
                    audio.play("spark", volume=0.4)
