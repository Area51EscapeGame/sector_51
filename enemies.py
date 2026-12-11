"""
Bewegliche Gegner: Wachen und Drohnen.

Beide laufen (bzw. fliegen) zwischen zwei Punkten hin und her ("patrol") und
leuchten mit einer Lampe. Steht der Spieler im Lichtkegel, nicht hinter einer
Deckung und ohne Wand dazwischen, wird er nach einer kurzen Gnadenfrist
entdeckt und muss zurück zum letzten Checkpoint. Ein Game Over gibt es nicht.

Wichtig für Drohnen: Unter einer Drohne kann man nicht einfach durchrennen.
Der Lichtfleck ist (mit der Spielerbreite) 36 px breit, der Spieler läuft 95 px/s
und braucht also mindestens 0,28 s, die Drohne entdeckt ihn aber schon nach 0,25 s.
Darum braucht jede Drohnen-Strecke Deckungen ("cover") am Boden, hinter denen man
wartet, bis die Drohne über einen hinweggeflogen ist.

Klassenhierarchie (Ergänzung zu interactables.py):

    GameObject
     └─ Guard     – Wache zu Fuß, Taschenlampe zeigt in Blickrichtung
         └─ Drone – schwebt, Lichtkegel zeigt nach unten

Beispiele für die Leveldaten:

    {"type": "guard", "id": "l1_guard", "x": 61, "y": 11, "patrol": [61, 73],
     "look_back": true}
    {"type": "drone", "id": "l3_drone", "x": 61, "y": 11, "patrol": [61, 70],
     "fly": 4, "style": "alien"}

Optionale Felder:
    "speed":      Geschwindigkeit in Pixel pro Sekunde
    "wait":       so lange bleibt der Gegner an den Enden stehen (Sekunden)
    "look_back":  dreht sich in der Mitte der Strecke einmal kurz um (nur Wache)
    "boost_flag": ist dieses Flag gesetzt, wird der Gegner schneller (z. B. nach
                  einer Alarm-Durchsage)
    "facing":     Startblickrichtung (1 = rechts, -1 = links)
    "fly":        Flughöhe der Drohne als Tile-Zeile
"""
import math

import pygame

import assets_gen
import audio
from interactables import OBJECT_TYPES, GameObject
from settings import COLOR_ACCENT, COLOR_GOLD, TILE
from ui.pixel_font import draw_text


class Guard(GameObject):
    """Wache mit Taschenlampe, die zwischen zwei Punkten patrouilliert."""

    SPEED = 28.0          # langsamer als der Spieler (95)
    WAIT = 1.6            # Pause an den Enden der Strecke
    LOOK_TIME = 0.9       # so lange schaut sie sich in der Mitte um
    RANGE = 76            # Reichweite der Taschenlampe (Pixel)
    DETECT_TIME = 0.35    # Gnadenfrist im Lichtkegel
    BOOST = 1.5           # Faktor, wenn "boost_flag" gesetzt ist
    CONE_COLOR = (255, 236, 170)

    _frames = None        # Animationsbilder (werden nur einmal erzeugt)

    def __init__(self, data, level):
        super().__init__(data, level)
        self.x_min = data["patrol"][0] * TILE + TILE // 2
        self.x_max = data["patrol"][1] * TILE + TILE // 2
        self.speed = data.get("speed", self.SPEED)
        self.wait = data.get("wait", self.WAIT)
        self.look_back = data.get("look_back", False)
        self.ground_y = (data.get("y", 11) + 1) * TILE
        self.reset()

    def reset(self):
        """Zurück an den Startpunkt (beim Laden und nach einem Respawn)."""
        self.x = float(self.data.get("x", 0) * TILE + TILE // 2)
        self.walk_dir = self.data.get("facing", 1)
        self.facing = self.walk_dir
        self.state = "walk"       # "walk", "wait" (am Ende) oder "look" (Umschauen)
        self.timer = 0.0
        self.looked = False       # schon einmal in dieser Runde umgeschaut?
        self.alert = 0.0          # wie lange der Spieler schon im Licht steht
        self.anim = 0.0
        self._update_rect()

    def on_respawn(self):
        self.reset()

    def _update_rect(self):
        self.rect = pygame.Rect(round(self.x) - 5, self.ground_y - 20, 10, 20)

    # ------------------------------------------------------------------
    # Bewegung
    # ------------------------------------------------------------------
    def update(self, dt, play):
        super().update(dt, play)
        if self.alert <= 0:          # wer gerade etwas bemerkt, bleibt stehen
            self._patrol(dt, play)
        self._update_rect()
        self._detect(dt, play)

    def _patrol(self, dt, play):
        speed = self.speed
        boost = self.data.get("boost_flag")
        if boost and play.data.has_flag(boost):
            speed *= self.BOOST
        if self.state == "walk":
            self.anim += dt
            old_x = self.x
            self.x += self.walk_dir * speed * dt
            self.facing = self.walk_dir
            middle = (self.x_min + self.x_max) / 2
            crossed_middle = (old_x - middle) * (self.x - middle) <= 0 and old_x != middle
            if self.look_back and not self.looked and crossed_middle:
                self.state, self.timer, self.looked = "look", self.LOOK_TIME, True
                self.facing = -self.walk_dir          # über die Schulter schauen
            elif self.x <= self.x_min or self.x >= self.x_max:
                self.x = max(self.x_min, min(self.x, self.x_max))
                self.state, self.timer = "wait", self.wait
        elif self.state == "look":
            self.timer -= dt
            if self.timer <= 0:
                self.state = "walk"
        else:  # "wait": erst weiter geradeaus schauen, dann umdrehen
            self.timer -= dt
            if self.timer < self.wait * 0.45:
                self.facing = -self.walk_dir
            if self.timer <= 0:
                self.walk_dir = -self.walk_dir
                self.state, self.looked = "walk", False

    # ------------------------------------------------------------------
    # Entdecken
    # ------------------------------------------------------------------
    @property
    def eye(self):
        """Position der Lampe (Hand der Wache)."""
        return self.x + self.facing * 6, self.rect.top + 9

    def sees(self, rect, level):
        """Ist dieses Rechteck im Lichtkegel?"""
        eye_x, eye_y = self.eye
        dx = (rect.centerx - eye_x) * self.facing
        if not 0 < dx < self.RANGE:
            return False
        spread = 6 + dx * 0.32 + rect.height / 2 - 2
        if abs(rect.centery - eye_y) > spread:
            return False
        return level.line_of_sight(eye_x, eye_y, rect.centerx, rect.centery)

    def _detect(self, dt, play):
        player = play.player.rect
        seen = (play.safe_timer <= 0 and not play.dialog.active
                and not play.level.is_hidden(player) and self.sees(player, play.level))
        if seen:
            if self.alert == 0:
                audio.play("alert")
            self.alert += dt
            if self.alert >= self.DETECT_TIME:
                self.alert = 0.0
                play.respawn(self.data["type"])
        else:
            self.alert = max(0.0, self.alert - dt)

    # ------------------------------------------------------------------
    # Zeichnen
    # ------------------------------------------------------------------
    @classmethod
    def frames(cls):
        if cls._frames is None:
            right = assets_gen.make_guard_frames()
            left = {k: [pygame.transform.flip(f, True, False) for f in v]
                    for k, v in right.items()}
            cls._frames = {1: right, -1: left}
        return cls._frames

    def draw(self, surface, cam_x, cam_y, play):
        frames = self.frames()[self.facing]
        if self.state == "walk" and self.alert <= 0:
            image = frames["walk"][int(self.anim * 7) % len(frames["walk"])]
        else:
            image = frames["idle"][0]
        surface.blit(image, (round(self.x) - 8 - cam_x, self.ground_y - 20 - cam_y))

    def _cone_points(self, cam_x, cam_y):
        eye_x, eye_y = self.eye
        far_x = eye_x + self.facing * self.RANGE
        spread = 6 + self.RANGE * 0.32
        return [(eye_x - cam_x, eye_y - cam_y), (far_x - cam_x, eye_y - spread - cam_y),
                (far_x - cam_x, eye_y + spread - cam_y)]

    def _cone_color(self):
        return self.CONE_COLOR

    def draw_glow(self, surface, cam_x, cam_y, play):
        cone = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        color = (255, 90, 70, 60) if self.alert > 0 else (*self._cone_color(), 26)
        pygame.draw.polygon(cone, color, self._cone_points(cam_x, cam_y))
        surface.blit(cone, (0, 0))
        self._draw_mark(surface, cam_x, cam_y, play)

    def _draw_mark(self, surface, cam_x, cam_y, play):
        """Über dem Kopf: "!" bei Gefahr, "?" beim Umschauen."""
        x, y = round(self.x) - cam_x, self.rect.top - 11 - cam_y
        if self.alert > 0:
            draw_text(surface, "!", x, y + round(math.sin(play.time * 30)), COLOR_ACCENT,
                      align="center")
        elif self.state == "look":
            draw_text(surface, "?", x, y, COLOR_GOLD, align="center")

    def get_lights(self, play):
        eye_x, eye_y = self.eye
        color = (255, 110, 90) if self.alert > 0 else (210, 200, 160)
        return [(eye_x + self.facing * self.RANGE * 0.55, eye_y + 4, 34, color),
                (self.x, self.rect.centery, 14, (120, 110, 90))]


class Drone(Guard):
    """Schwebende Drohne. Ihr Lichtkegel zeigt senkrecht nach unten."""

    SPEED = 34.0
    WAIT = 1.0
    HALF_WIDTH = 14       # halbe Breite des Lichtflecks am Boden
    DETECT_TIME = 0.25

    def __init__(self, data, level):
        # vor super().__init__ setzen, weil dort schon _update_rect() aufgerufen wird
        self.alien = data.get("style") == "alien"
        self.fly_y = data.get("fly", 4) * TILE + 4
        data.setdefault("sprite", "drone_alien" if self.alien else "drone")
        super().__init__(data, level)
        self.look_back = False

    def _update_rect(self):
        bob = math.sin(self.time * 3) * 2   # leichtes Auf und Ab beim Schweben
        self.rect = pygame.Rect(round(self.x) - 9, round(self.fly_y + bob), 18, 10)

    def sees(self, rect, level):
        reach = self.HALF_WIDTH + rect.width // 2
        if abs(rect.centerx - self.x) >= reach:
            return False
        if not self.rect.bottom < rect.bottom <= self.ground_y + 2:
            return False
        return level.line_of_sight(self.x, self.rect.bottom, rect.centerx, rect.top)

    def _cone_color(self):
        return (200, 110, 255) if self.alien else (255, 150, 130)

    def draw(self, surface, cam_x, cam_y, play):
        surface.blit(self.sprite.image, (self.rect.x - cam_x, self.rect.y - cam_y))

    def _cone_points(self, cam_x, cam_y):
        top = (self.x - cam_x, self.rect.bottom - cam_y)
        return [top, (self.x - self.HALF_WIDTH - cam_x, self.ground_y - cam_y),
                (self.x + self.HALF_WIDTH - cam_x, self.ground_y - cam_y)]

    def draw_glow(self, surface, cam_x, cam_y, play):
        super().draw_glow(surface, cam_x, cam_y, play)
        surface.blit(self.sprite.glow, (self.rect.x - cam_x, self.rect.y - cam_y))
        spot = pygame.Surface((self.HALF_WIDTH * 2, 6), pygame.SRCALPHA)
        pygame.draw.ellipse(spot, (*self._cone_color(), 50), spot.get_rect())
        surface.blit(spot, (self.x - self.HALF_WIDTH - cam_x, self.ground_y - 3 - cam_y))

    def get_lights(self, play):
        color = (255, 110, 90) if self.alert > 0 else tuple(int(c * 0.8)
                                                             for c in self._cone_color())
        return [(self.x, self.ground_y - 8, 36, color),
                (self.x, self.rect.centery, 16, color)]


# In die Objekt-Fabrik von interactables.py eintragen
OBJECT_TYPES.update({"guard": Guard, "drone": Drone})
