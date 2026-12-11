"""
PlayState: Der eigentliche Spielzustand.

Hier kommt alles zusammen: Level, Spieler, Kamera, Licht, Wetter, Partikel,
Sound, HUD und Dialoge. Objekte im Level rufen Methoden dieser Klasse auf,
z. B. play.say(...), play.give_item(...) oder play.finish_level(...).
"""
import math
import random

import pygame

import assets_gen
import audio
import dossiers
from camera import Camera
from items import get_item
from level import Level
from lighting import LightingSystem
from particles import ParticleSystem
from player import Player
from puzzles import create_puzzle
from savegame import save_game, save_records
from settings import (COLOR_ACCENT, COLOR_ALIEN, COLOR_GOLD, COLOR_GOOD, COLOR_TEXT, HEIGHT,
                      KEYS_DOWN, KEYS_INTERACT, KEYS_INVENTORY, KEYS_JOURNAL, KEYS_JUMP,
                      KEYS_LEFT, KEYS_PAUSE, KEYS_RIGHT, KEYS_UP, LEVEL_FILES, WIDTH)
from states.base import State
from states.overlays import (ChoiceState, DocumentState, InventoryState, JournalState,
                             PauseState, PuzzleState)
from ui.dialog import DialogBox
from ui.hud import HUD
from ui.pixel_font import draw_text
from ui.widgets import draw_panel
from weather import AmbientParticles, Drips, Rain

RESPAWN_TEXTS = {
    "searchlight": "Lautsprecher: HALT! WER DA?! - Du rennst zurück in die Dunkelheit "
                   "und versteckst dich. Das war knapp.",
    "laser": "Autsch! Der Strahl brennt ein Loch in deinen Hoodie. Du ziehst dich zurück.",
    "fall": "Du stürzt in die Tiefe... und kletterst mühsam wieder heraus. "
            "Zurück zum letzten Checkpoint.",
    "guard": "Wache: HEY! STEHEN BLEIBEN! - Du rennst, so schnell du kannst, zurück und "
             "versteckst dich. Puh.",
    "drone": "Die Drohne piept schrill und leuchtet dich an. Du flüchtest zurück in die "
             "Schatten.",
}
RESPAWN_SOUNDS = {"searchlight": "caught", "laser": "zap", "fall": "fall", "guard": "caught",
                  "drone": "caught"}
STEP_INTERVAL = 0.28   # Sekunden zwischen zwei Schrittgeräuschen


class PlayState(State):
    """Spielt das aktuelle Level (game.data.level_index)."""

    INTRO_DELAY = 1.3   # Sekunden, bevor der Level-Intro-Text erscheint
    SAFE_TIME = 2.0     # nach einem Respawn so lange nicht sofort wieder entdeckt werden

    def __init__(self, game):
        super().__init__(game)
        self.data = game.data
        self.level = Level(LEVEL_FILES[self.data.level_index], self.data)
        self.player = Player(*self._start_position())
        self.camera = Camera(self.level.pixel_width, self.level.pixel_height)
        self.camera.follow(self.player.rect, 1, 0, snap=True)
        self.particles = ParticleSystem()
        self.lighting = LightingSystem()
        self.dialog = DialogBox()
        self.hud = HUD()
        self.world = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)

        # Wetter und Umgebungseffekte laut look-Block der Leveldaten
        self.rain = Rain(self.level) if self.level.rain else None
        self.drips = Drips(self.level.drip_points, self.level, rate=0.4 + self.level.slime) \
            if self.level.drip_points else None
        self.ambient_fx = [AmbientParticles(p["type"], p.get("rate", 3))
                           for p in self.level.particles]

        self.focus = None          # Objekt, das gerade mit E benutzt werden kann
        self.time = 0.0
        self.fade = 1.0            # 1 = schwarz, 0 = voll sichtbar
        self.leaving = False       # True = Level wird gerade verlassen
        self.title_timer = 3.0     # Anzeige des Levelnamens
        self.flash = 0.0           # rotes Aufblitzen bei Gefahr
        self.intro_timer = self.INTRO_DELAY
        self.step_timer = 0.0
        self.safe_timer = 0.0      # > 0: Wachen/Drohnen entdecken einen gerade nicht

        # Für Story-Ereignisse (siehe events.py)
        self.call_timer = 0.0      # > 0: Handy klingelt gerade
        self.caller = ""
        self.blackout = 0.0        # > 0: Licht ist aus
        self.alarm = 0.0           # > 0: rotes Alarmlicht
        self.effects = []          # kurze Effekte (Gestalt huscht vorbei, Untertasse ...)

        # Rekorde: diese Ebene gilt jetzt als erreicht (für die Level-Auswahl)
        if game.records.reach_level(self.data.level_index + 1):
            save_records(game.records)

    def enter(self):
        audio.play_music(None)
        audio.play_ambient(self.level.sound)

    def _start_position(self):
        if self.data.checkpoint:
            return self.level.checkpoint_position(self.data.checkpoint)
        return self.level.spawn

    # ==================================================================
    # Methoden, die von Objekten im Level benutzt werden
    # ==================================================================
    def say(self, lines, on_close=None):
        """Zeigt Texte in der Dialogbox an."""
        self.dialog.show(list(lines), on_close)

    def give_item(self, item_id):
        if self.data.inventory.add(item_id):
            self.hud.toast("Erhalten: " + get_item(item_id).name, COLOR_GOLD)
            audio.play("pickup")
        else:
            self.hud.toast("Inventar voll!", COLOR_ACCENT)

    def add_journal(self, entry_id, title, text):
        """Neuer Hinweis im Journal (wird automatisch mitgeschrieben)."""
        if self.data.add_journal(entry_id, title, text):
            self.hud.toast("Journal: neuer Eintrag [J]", COLOR_ALIEN)
            audio.play("journal")

    def found_secret(self, title):
        """Eine Geheimakte wurde zum ersten Mal gelesen."""
        count = dossiers.found_count(self.data)
        self.hud.toast(f"Geheimakte {count}/{dossiers.total()}: {title}", COLOR_GOLD)
        audio.play("secret")
        self.particles.sparks(self.player.rect.centerx, self.player.rect.top, 10)

    def show_document(self, title, body, after_lines=None):
        on_close = (lambda: self.say(after_lines)) if after_lines else None
        self.game.push_state(DocumentState(self.game, title, body, on_close))

    def start_call(self, caller):
        """Das Handy klingelt (für Story-Ereignisse)."""
        self.call_timer = 1.6
        self.caller = caller
        audio.play("ring")

    def open_puzzle(self, config, on_solved):
        self.game.push_state(PuzzleState(self.game, create_puzzle(config), on_solved))

    def open_choice(self, title, choices, on_choose):
        self.game.push_state(ChoiceState(self.game, title, choices, on_choose))

    def activate_checkpoint(self, checkpoint):
        self.data.checkpoint = checkpoint.id
        if save_game(self.data):
            self.hud.toast("Checkpoint - Spiel gespeichert", COLOR_GOOD)
            audio.play("menu_select", volume=0.6)

    def respawn(self, reason):
        """Gefahr! Zurück zum letzten Checkpoint (kein Game Over)."""
        self.data.caught += 1
        self.player.place(*self._start_position())
        self.level.on_respawn()
        self.safe_timer = self.SAFE_TIME
        self.camera.follow(self.player.rect, self.player.facing, 0, snap=True)
        self.flash = 1.0
        audio.play(RESPAWN_SOUNDS.get(reason, "wrong"))
        self.say([RESPAWN_TEXTS.get(reason, "Zurück zum Checkpoint.")])

    def finish_level(self, exit_text):
        """Ausgang benutzt: Text zeigen, dann ausblenden und nächstes Level laden."""
        self.say(exit_text, on_close=self._start_leaving)

    def _start_leaving(self):
        self.leaving = True
        audio.play("level_change")

    def _go_to_next_level(self):
        from states.ending import EndingState
        self.data.level_index += 1
        self.data.checkpoint = None
        save_game(self.data)
        if self.data.level_index < len(LEVEL_FILES):
            self.game.change_state(PlayState(self.game))
        else:
            self.game.change_state(EndingState(self.game))

    # ==================================================================
    # Eingabe
    # ==================================================================
    def handle_event(self, event):
        if self.leaving:
            return
        if self.dialog.active:
            self.dialog.handle_event(event)
            return
        if event.type == pygame.KEYDOWN:
            if event.key in KEYS_PAUSE:
                self.game.push_state(PauseState(self.game))
            elif event.key in KEYS_INVENTORY:
                audio.play("inventory")
                self.game.push_state(InventoryState(self.game))
            elif event.key in KEYS_JOURNAL:
                audio.play("inventory")
                self.game.push_state(JournalState(self.game))
            elif event.key in KEYS_INTERACT and self.focus is not None:
                audio.play("interact")
                self.focus.interact(self)
            elif event.key in KEYS_JUMP:
                # W / Pfeil hoch an einer Leiter = klettern, nicht springen
                at_ladder = self.player.climbing or self.player.can_climb(self.level, -1)
                if not (event.key in KEYS_UP and at_ladder):
                    self.player.queue_jump()
        elif event.type == pygame.KEYUP and event.key in KEYS_JUMP:
            self.player.release_jump()

    # ==================================================================
    # Aktualisieren
    # ==================================================================
    def update(self, dt):
        self.time += dt
        if not self.leaving:
            self.data.play_time += dt   # läuft nur, solange kein Overlay (Pause...) offen ist
        self.title_timer -= dt
        self.flash = max(0.0, self.flash - dt * 1.5)
        if not self.dialog.active:
            self.safe_timer = max(0.0, self.safe_timer - dt)
        if self.intro_timer > 0:
            self.intro_timer -= dt
            intro_flag = self.level.id + "_intro"
            if self.intro_timer <= 0 and not self.data.has_flag(intro_flag):
                self.data.set_flag(intro_flag)
                self.say(self.level.intro)

        self.dialog.update(dt)
        self.hud.update(dt)
        self.particles.update(dt)
        self._update_event_effects(dt)

        move = climb = 0
        if not self.dialog.active and not self.leaving:
            keys = pygame.key.get_pressed()
            if any(keys[k] for k in KEYS_LEFT):
                move -= 1
            if any(keys[k] for k in KEYS_RIGHT):
                move += 1
            if any(keys[k] for k in KEYS_UP):
                climb -= 1
            if any(keys[k] for k in KEYS_DOWN):
                climb += 1
        self.player.update(dt, self.level, move, climb)
        self._player_sounds(dt)

        self.level.update(dt, self)
        if self.player.rect.top > self.level.pixel_height + 16:
            self.respawn("fall")

        cam_x, cam_y = self.camera.offset
        if self.rain:
            self.rain.update(dt, cam_x, cam_y, self.particles)
        if self.drips:
            self.drips.update(dt, cam_x, self.particles)
        for effect in self.ambient_fx:
            effect.update(dt, cam_x, cam_y, self.particles)

        self.focus = None if self.dialog.active else self.level.find_interactable(
            self.player.rect, self)
        self.camera.follow(self.player.rect, self.player.facing, dt)

        if self.leaving:
            self.fade += dt * 1.2
            if self.fade >= 1:
                self._go_to_next_level()
        else:
            self.fade = max(0.0, self.fade - dt * 1.5)

    def _update_event_effects(self, dt):
        """Timer und Effekte der Story-Ereignisse."""
        self.call_timer = max(0.0, self.call_timer - dt)
        self.blackout = max(0.0, self.blackout - dt)
        self.alarm = max(0.0, self.alarm - dt)
        self.camera.update(dt)
        for effect in self.effects:
            effect.update(dt)
        self.effects = [e for e in self.effects if not e.finished]

    def _player_sounds(self, dt):
        """Schritte (je nach Untergrund), Springen und Landen."""
        player = self.player
        if player.just_jumped:
            audio.play("jump")
        if player.just_landed:
            self.particles.dust(player.rect.centerx, player.rect.bottom)
            audio.play("land", volume=0.7)
        if player.climbing and player.vy != 0:   # Leitersprossen
            self.step_timer -= dt
            if self.step_timer <= 0:
                self.step_timer = STEP_INTERVAL
                audio.play("climb", volume=0.7)
        elif player.on_ground and abs(player.vx) > 10:
            self.step_timer -= dt
            if self.step_timer <= 0:
                self.step_timer = STEP_INTERVAL
                audio.play("step_" + self.level.ground_type(player.rect), volume=0.8)
        else:
            self.step_timer = 0.05

    # ==================================================================
    # Zeichnen
    # ==================================================================
    def draw(self, surface):
        cam_x, cam_y = self.camera.offset
        view = pygame.Rect(cam_x, cam_y, WIDTH, HEIGHT)

        # 1. Hintergrund (Parallax) und hinterer Regen
        assets_gen.draw_background(surface, self.level.background, cam_x)
        if self.rain:
            self.rain.draw_back(surface)

        # 2. Welt auf eigene Fläche zeichnen (wird gleich beleuchtet)
        world = self.world
        world.fill((0, 0, 0, 0))
        world.blit(self.level.tiles, (0, 0), view)
        for obj in self.level.objects:
            if not obj.foreground:
                obj.draw(world, cam_x, cam_y, self)
        self.player.draw(world, cam_x, cam_y)
        for obj in self.level.objects:
            if obj.foreground:
                obj.draw(world, cam_x, cam_y, self)
        self.particles.draw(world, cam_x, cam_y, glow=False)
        if self.rain:
            self.rain.draw_front(world, cam_x, cam_y)

        # 3. Licht: Welt abdunkeln, Lichtquellen aufhellen
        boost = self.rain.ambient_boost() if self.rain else 0
        ambient = self.level.ambient_at(self.time, boost)
        lights = self.level.get_lights(self) + self.player.get_lights()
        if self.blackout > 0:
            # Stromausfall: alles dunkel, nur die Taschenlampe (flackert kurz vor Ende)
            ambient = (6, 6, 10)
            lights = self.player.get_lights()
            if self.blackout < 0.6 and random.random() < 0.5:
                lights = self.level.get_lights(self) + lights
        self.lighting.apply(world, ambient, lights, cam_x, cam_y)
        surface.blit(world, (0, 0))
        self.lighting.add_haze(surface, lights, cam_x, cam_y)

        # 4. Leuchtende Dinge (bleiben hell): Kanten, Flammen, LEDs, Glut, Tropfen
        surface.blit(self.level.tile_glow, (0, 0), view)
        for obj in self.level.objects:
            obj.draw_glow(surface, cam_x, cam_y, self)
        self.particles.draw(surface, cam_x, cam_y, glow=True)
        if self.drips:
            self.drips.draw(surface, cam_x, cam_y)
        for effect in self.effects:
            effect.draw(surface)
        self.lighting.apply_vignette(surface)
        self._draw_flash(surface)
        self._draw_alarm(surface)

        # 5. Benutzeroberfläche
        self.hud.draw(surface, self, show_items=not self.dialog.active)
        self.dialog.draw(surface, self.time)
        self._draw_call(surface)
        self._draw_title_card(surface)
        self._draw_fade(surface)

    def _draw_title_card(self, surface):
        if self.title_timer <= 0:
            return
        alpha = int(255 * min(1.0, self.title_timer))
        card = pygame.Surface((WIDTH, 40), pygame.SRCALPHA)
        draw_text(card, self.level.title, WIDTH // 2, 2, COLOR_ACCENT, scale=2, align="center")
        draw_text(card, self.level.subtitle, WIDTH // 2, 24, COLOR_TEXT, align="center")
        card.set_alpha(alpha)
        surface.blit(card, (0, 60))

    def _draw_flash(self, surface):
        """Rotes Aufblitzen, wenn man von einer Gefahr erwischt wurde."""
        if self.flash > 0:
            flash = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            flash.fill((255, 60, 40, int(110 * self.flash)))
            surface.blit(flash, (0, 0))

    def _draw_alarm(self, surface):
        """Rotes, pulsierendes Alarmlicht."""
        if self.alarm > 0:
            pulse = (math.sin(self.time * 8) + 1) / 2
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((255, 30, 20, int(20 + 50 * pulse * min(1.0, self.alarm))))
            surface.blit(overlay, (0, 0))

    def _draw_call(self, surface):
        """Anzeige "Eingehender Anruf" mit wackelndem Handy."""
        if self.call_timer <= 0:
            return
        panel = pygame.Rect(WIDTH - 132, 26, 124, 30)
        draw_panel(surface, panel, alpha=235)
        wobble = int(math.sin(self.time * 40) * 1.5)
        phone = pygame.Rect(panel.x + 8 + wobble, panel.y + 6, 10, 18)
        pygame.draw.rect(surface, (30, 30, 36), phone, border_radius=2)
        pygame.draw.rect(surface, (120, 200, 255), phone.inflate(-4, -6))
        draw_text(surface, "EINGEHENDER ANRUF", panel.x + 24, panel.y + 5, COLOR_GOLD)
        draw_text(surface, self.caller, panel.x + 24, panel.y + 17, COLOR_TEXT)

    def _draw_fade(self, surface):
        """Schwarzes Ein- und Ausblenden beim Levelwechsel."""
        if self.fade > 0:
            fade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            fade.fill((0, 0, 0, int(255 * min(1.0, self.fade))))
            surface.blit(fade, (0, 0))
