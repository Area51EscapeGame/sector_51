"""
Die Spielfigur: ein Verschwörungs-Podcaster mit Kapuze und Taschenlampe.

Bewegung in zwei Schritten (das ist ein üblicher Trick bei Plattformern):
erst waagrecht bewegen und Kollisionen auflösen, dann senkrecht. So weiß man
immer genau, ob man gegen eine Wand oder auf den Boden gestoßen ist.

Dazu kommen zwei Sonderfälle:
- Klettern: An einer Leiter (Tile 'H') hält man mit W/S (oder Pfeil hoch/runter)
  fest. Dann gibt es keine Schwerkraft. Mit der Leertaste springt man ab.
- Schieben: Läuft man am Boden gegen eine Schiebekiste, rutscht sie mit
  (dafür geht man langsamer).
"""
import pygame

import assets_gen
from settings import (ACCELERATION, CLIMB_SPEED, COYOTE_TIME, FRICTION, GRAVITY, JUMP_BUFFER,
                      JUMP_CUT, JUMP_SPEED, MAX_FALL_SPEED, PUSH_SPEED, RUN_SPEED)


def approach(value, target, step):
    """Bewegt value um höchstens step in Richtung target."""
    if value < target:
        return min(value + step, target)
    return max(value - step, target)


class Player:
    """Spielfigur mit Laufen, Springen und Animation."""

    WIDTH = 8     # Kollisionsbox (schmaler als das Bild, fühlt sich fairer an)
    HEIGHT = 18
    SPRITE_W = 16
    SPRITE_H = 20

    def __init__(self, centerx, bottom):
        self.frames_right = assets_gen.make_player_frames()
        self.frames_left = {name: [pygame.transform.flip(f, True, False) for f in frames]
                            for name, frames in self.frames_right.items()}
        self.vx = 0.0
        self.vy = 0.0
        self.facing = 1           # 1 = rechts, -1 = links
        self.on_ground = False
        self.coyote_timer = 0.0
        self.jump_buffer = 0.0
        self.anim_time = 0.0
        self.animation = "idle"
        self.just_landed = False
        self.just_jumped = False
        self.climbing = False     # hängt gerade an einer Leiter
        self.push_timer = 0.0     # > 0: schiebt gerade eine Kiste (langsamer laufen)
        self.place(centerx, bottom)

    # ------------------------------------------------------------------
    @property
    def rect(self):
        return pygame.Rect(int(self.x), int(self.y), self.WIDTH, self.HEIGHT)

    def place(self, centerx, bottom):
        """Setzt die Figur an eine Position (z. B. beim Checkpoint)."""
        self.x = float(centerx - self.WIDTH // 2)
        self.y = float(bottom - self.HEIGHT)
        self.vx = self.vy = 0.0
        self.climbing = False

    def can_climb(self, level, direction):
        """Kann die Figur in diese Richtung (-1 hoch, 1 runter) klettern?"""
        if direction < 0:
            return level.ladder_at(self.rect) is not None
        return level.ladder_below(self.rect) is not None or (
            not self.on_ground and level.ladder_at(self.rect) is not None)

    def queue_jump(self):
        """Sprungtaste gedrückt -> Sprung für kurze Zeit vormerken."""
        self.jump_buffer = JUMP_BUFFER

    def release_jump(self):
        """Sprungtaste losgelassen -> Sprung abbremsen (variable Sprunghöhe)."""
        if self.vy < 0:
            self.vy *= JUMP_CUT

    # ------------------------------------------------------------------
    def update(self, dt, level, move_dir, climb_dir=0):
        """Bewegt die Figur.

        move_dir:  -1 (links), 0 (stehen) oder 1 (rechts)
        climb_dir: -1 (hoch), 0 oder 1 (runter) – nur an Leitern wichtig
        """
        if self.climbing or (climb_dir != 0 and self.can_climb(level, climb_dir)):
            self._climb(dt, level, move_dir, climb_dir)
            return

        # Waagrecht: beschleunigen oder abbremsen (beim Schieben langsamer)
        self.push_timer -= dt
        speed = PUSH_SPEED if self.push_timer > 0 else RUN_SPEED
        if move_dir != 0:
            self.facing = move_dir
            self.vx = approach(self.vx, move_dir * speed, ACCELERATION * dt)
        else:
            self.vx = approach(self.vx, 0, FRICTION * dt)

        # Senkrecht: Schwerkraft
        self.vy = min(self.vy + GRAVITY * dt, MAX_FALL_SPEED)

        # Timer für "Coyote Time" und Sprungpuffer
        self.coyote_timer = COYOTE_TIME if self.on_ground else self.coyote_timer - dt
        self.jump_buffer -= dt
        self.just_jumped = False
        if self.jump_buffer > 0 and self.coyote_timer > 0:
            self.vy = -JUMP_SPEED
            self.jump_buffer = 0
            self.coyote_timer = 0
            self.just_jumped = True

        was_on_ground = self.on_ground
        self._move_x(self.vx * dt, level)
        self._move_y(self.vy * dt, level)
        self.just_landed = self.on_ground and not was_on_ground
        self._update_animation(dt)

    def _climb(self, dt, level, move_dir, climb_dir):
        """Bewegung an der Leiter: hoch/runter, ohne Schwerkraft."""
        ladder_x = level.ladder_at(self.rect) or level.ladder_below(self.rect)
        if ladder_x is None:   # Leiter zu Ende -> loslassen
            self.climbing = False
            return
        if not self.climbing:  # gerade erst angefasst: an die Leiter heranrücken
            self.climbing = True
            self.x = float(ladder_x - self.WIDTH // 2)
            self.vx = 0.0
        self.just_jumped = self.just_landed = False
        if self.jump_buffer > 0:                      # Leertaste: abspringen
            self.climbing = False
            self.jump_buffer = 0
            self.vy = -JUMP_SPEED * 0.75
            self.vx = move_dir * RUN_SPEED
            self.just_jumped = True
            return
        if move_dir != 0:                             # zur Seite: loslassen
            self.facing = move_dir
            self.climbing = False
            self.vy = 0.0
            return
        self.vy = climb_dir * CLIMB_SPEED
        self.y += self.vy * dt
        rect = self.rect
        for block in level.get_solid_rects(rect):
            if rect.colliderect(block):
                if self.vy > 0:
                    rect.bottom = block.top
                else:
                    rect.top = block.bottom
                self.y = float(rect.y)
        self.on_ground = level.is_ground_below(self.rect)
        if climb_dir > 0 and self.on_ground and level.ladder_below(self.rect) is None:
            self.climbing = False                     # unten angekommen
        elif level.ladder_at(self.rect) is None:
            self.climbing = False                     # oben angekommen: auf das Leiter-Ende
            self.vy = 0.0
        self.jump_buffer -= dt
        self._update_animation(dt)

    def _move_x(self, dx, level):
        self.x += dx
        rect = self.rect
        # Schiebekisten: am Boden gegen eine Kiste laufen -> Kiste mitschieben
        if dx != 0 and self.on_ground:
            for crate in level.pushables:
                if rect.colliderect(crate.rect):
                    self.push_timer = 0.15
                    crate.try_push(dx, rect)
        for block in level.get_solid_rects(rect):
            if rect.colliderect(block):
                if dx > 0:
                    rect.right = block.left
                elif dx < 0:
                    rect.left = block.right
                self.x = float(rect.x)
                self.vx = 0

    def _move_y(self, dy, level):
        old_bottom = self.rect.bottom
        self.y += dy
        rect = self.rect
        for block in level.get_solid_rects(rect):
            if rect.colliderect(block):
                if dy > 0:
                    rect.bottom = block.top
                elif dy < 0:
                    rect.top = block.bottom
                self.y = float(rect.y)
                self.vy = 0
        # Holzplattformen: nur von oben fest (man kann von unten durchspringen)
        if dy > 0:
            for plat in level.get_platform_rects(rect):
                if old_bottom <= plat.top and rect.colliderect(plat):
                    rect.bottom = plat.top
                    self.y = float(rect.y)
                    self.vy = 0
        # Bodenprüfung: Steht direkt unter den Füßen etwas Festes?
        self.on_ground = level.is_ground_below(self.rect)
        if self.on_ground and self.vy > 0:
            self.vy = 0

    def _update_animation(self, dt):
        self.anim_time += dt if (not self.climbing or self.vy != 0) else 0
        if self.climbing:
            new = "climb"
        elif not self.on_ground:
            new = "jump" if self.vy < 0 else "fall"
        elif abs(self.vx) > 10:
            new = "run"
        else:
            new = "idle"
        if new != self.animation:
            self.animation = new
            self.anim_time = 0

    # ------------------------------------------------------------------
    def current_frame(self):
        frames = (self.frames_right if self.facing > 0 else self.frames_left)[self.animation]
        speed = {"run": 10, "climb": 7}.get(self.animation, 2)
        return frames[int(self.anim_time * speed) % len(frames)]

    def draw(self, surface, cam_x, cam_y):
        rect = self.rect
        x = rect.centerx - self.SPRITE_W // 2 - cam_x
        y = rect.bottom - self.SPRITE_H - cam_y
        surface.blit(self.current_frame(), (x, y))

    def get_lights(self):
        """Die Taschenlampe: kleines Licht um die Figur + Lichtkegel nach vorne."""
        rect = self.rect
        return [
            (rect.centerx, rect.centery - 2, 46, (120, 110, 100)),
            (rect.centerx + self.facing * 34, rect.centery, 40, (150, 140, 110)),
        ]
