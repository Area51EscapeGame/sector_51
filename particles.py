"""
Pixel-Partikel: Glut, Funken, Staub und Alien-Schimmer.
"""
import random


class Particle:
    """Ein einzelnes Teilchen, das sich bewegt und langsam verschwindet."""

    __slots__ = ("x", "y", "vx", "vy", "life", "max_life", "color", "size", "gravity", "glow")

    def __init__(self, x, y, vx, vy, life, color, size, gravity, glow):
        self.x, self.y = x, y
        self.vx, self.vy = vx, vy
        self.life = self.max_life = life
        self.color = color
        self.size = size
        self.gravity = gravity
        self.glow = glow   # True = leuchtet (wird nach dem Licht gezeichnet)


class ParticleSystem:
    """Verwaltet alle Partikel eines Levels."""

    MAX_PARTICLES = 600

    def __init__(self):
        self.particles = []

    def emit(self, x, y, color, count=1, vx=(-10, 10), vy=(-30, -10), life=(0.5, 1.0),
             gravity=0.0, size=1, glow=True):
        """Erzeugt neue Partikel. vx, vy und life sind Bereiche (min, max)."""
        for _ in range(count):
            if len(self.particles) >= self.MAX_PARTICLES:
                return
            self.particles.append(Particle(
                x, y, random.uniform(*vx), random.uniform(*vy), random.uniform(*life),
                color, size, gravity, glow))

    # Fertige "Rezepte" für typische Effekte ----------------------------------
    def embers(self, x, y, color=(255, 150, 60)):
        """Glut, die von einer Flamme aufsteigt."""
        self.emit(x, y, color, vx=(-6, 6), vy=(-35, -15), life=(0.5, 1.2))

    def sparks(self, x, y, count=14, color=(255, 220, 120)):
        """Funken, z. B. wenn etwas eingebaut wird."""
        self.emit(x, y, color, count, vx=(-60, 60), vy=(-80, -10), life=(0.3, 0.7),
                  gravity=250)

    def dust(self, x, y, count=5):
        """Staubwolke beim Landen (leuchtet nicht)."""
        self.emit(x, y, (120, 96, 84), count, vx=(-25, 25), vy=(-12, -2), life=(0.2, 0.5),
                  glow=False)

    def update(self, dt):
        for p in self.particles:
            p.vy += p.gravity * dt
            p.x += p.vx * dt
            p.y += p.vy * dt
            p.life -= dt
        self.particles = [p for p in self.particles if p.life > 0]

    def draw(self, surface, cam_x, cam_y, glow):
        """Zeichnet nur die Partikel mit passender glow-Eigenschaft."""
        for p in self.particles:
            if p.glow != glow:
                continue
            fade = p.life / p.max_life
            color = tuple(int(c * (0.35 + 0.65 * fade)) for c in p.color)
            surface.fill(color, (int(p.x - cam_x), int(p.y - cam_y), p.size, p.size))
