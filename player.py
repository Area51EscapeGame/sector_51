"""
Die Spielfigur: ein Verschwörungs-Podcaster mit Kapuze und Taschenlampe.

Bewegung in zwei Schritten (das ist ein üblicher Trick bei Plattformern):
erst waagrecht bewegen und Kollisionen auflösen, dann senkrecht. So weiß man
immer genau, ob man gegen eine Wand oder auf den Boden gestoßen ist.
"""
import pygame

import assets_gen
from settings import (ACCELERATION, COYOTE_TIME, FRICTION, GRAVITY, JUMP_BUFFER, JUMP_CUT,
                      JUMP_SPEED, MAX_FALL_SPEED, RUN_SPEED)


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

    def queue_jump(self):
        """Sprungtaste gedrückt -> Sprung für kurze Zeit vormerken."""
        self.jump_buffer = JUMP_BUFFER

    def release_jump(self):
        """Sprungtaste losgelassen -> Sprung abbremsen (variable Sprunghöhe)."""
        if self.vy < 0:
            self.vy *= JUMP_CUT

    # ------------------------------------------------------------------
    def update(self, dt, level, move_dir):
        """Bewegt die Figur. move_dir: -1 (links), 0 (stehen) oder 1 (rechts)."""
        # Waagrecht: beschleunigen oder abbremsen
        if move_dir != 0:
            self.facing = move_dir
            self.vx = approach(self.vx, move_dir * RUN_SPEED, ACCELERATION * dt)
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

    def _move_x(self, dx, level):
        self.x += dx
        rect = self.rect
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
        self.anim_time += dt
        if not self.on_ground:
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
        speed = 10 if self.animation == "run" else 2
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
