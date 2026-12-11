"""
Alle Objekte in einem Level, die keine Tiles sind.

Klassenhierarchie:

    GameObject                – alles mit Position und Bild (auch reine Deko)
     ├─ Decoration            – nur Deko (Zaun, Busch, Rohr, Kokon, ...)
     ├─ Cover                 – Deckung vor Scheinwerfern, Wachen, Drohnen (Vordergrund)
     ├─ Checkpoint            – Wiedereinstiegspunkt
     ├─ Trigger               – unsichtbare Zone, die einmal Text auslöst
     ├─ Searchlight           – Gefahr: Suchscheinwerfer / Überwachungskamera
     ├─ Laser                 – Gefahr: Laserschranke / Energiebarriere
     ├─ PushCrate             – Kiste, die man schieben und als Treppe benutzen kann
     └─ InteractableObject    – alles, was man mit E benutzen kann
         ├─ Note              – Text oder Dokument lesen
         ├─ Torch             – Fackel/Lampe (optional untersuchbar)
         ├─ Container         – gibt Items (Kiste, Spind, Stein, ...)
         ├─ Door              – Tür/Tor, blockiert bis sie offen ist
         ├─ Receptacle        – nimmt Items auf (Sicherungskasten, Generator)
         ├─ PuzzleTrigger     – öffnet ein Rätsel (Tastenfeld, Funkgerät, ...)
         ├─ SecretFile        – versteckte Geheimakte (Sammelobjekt, siehe dossiers.py)
         └─ Exit              – Levelausgang

Die Objekte werden aus den Leveldaten (JSON) erzeugt. Ihr Zustand
(z. B. "Kiste schon geöffnet") steht als Flag im Spielfortschritt.

Gemeinsame optionale Felder in den Leveldaten:
    "light":      {"radius", "color", "dx", "dy", "flicker", "blink"}
    "power_flag": Objekt leuchtet nur, wenn dieses Flag gesetzt ist (Stromausfall!)
    "pulse":      true -> Leucht-Bild pulsiert langsam
    "journal":    {"title", "text"} -> Eintrag ins Journal, wenn man es benutzt
"""
import math
import random

import pygame

import assets_gen
import audio
import conditions
import dossiers
from items import get_item
from settings import GRAVITY, MAX_FALL_SPEED, TILE


class GameObject:
    """Basisklasse: Position, Bild, Licht. Kann nicht benutzt werden."""

    foreground = False   # True = wird vor dem Spieler gezeichnet

    def __init__(self, data, level):
        self.data = data
        self.level = level
        self.id = data.get("id", "")
        self.name = data.get("name", "")
        self.time = random.uniform(0, 10)   # damit nicht alles im Gleichtakt flackert
        self.flicker_off = 0.0               # > 0: Lampe ist gerade kurz aus
        self.sprite = self._load_sprite(data.get("sprite"))
        self.sprite_done = self._load_sprite(data.get("sprite_done"))

        if self.sprite:
            width, height = self.sprite.image.get_size()
        else:
            width = int(data.get("w", 1) * TILE)
            height = int(data.get("h", 1) * TILE)
        x = data.get("x", 0) * TILE + data.get("dx", 0)
        if data.get("anchor") == "top":       # hängt von der Decke
            top = data.get("y", 0) * TILE + data.get("dy", 0)
        else:                                 # steht auf dem Boden der Tile-Zeile
            top = (data.get("y", 0) + 1) * TILE + data.get("dy", 0) - height
        self.rect = pygame.Rect(round(x), round(top), width, height)
        self.foreground = data.get("foreground", self.foreground)

    def _load_sprite(self, name):
        if not name:
            return None
        return assets_gen.get_sprite(name, self.data.get("label", ""), self.data.get("width", 1))

    # Zustand -----------------------------------------------------------
    def is_done(self, game_data):
        """Für Objekte mit erledigtem Zustand (z. B. Kiste leer)."""
        return False

    def is_solid(self, game_data):
        return False

    def is_interactable(self, play):
        return False

    def on_respawn(self):
        """Wird nach einem Respawn aufgerufen (z. B. Kiste oder Wache zurück an den Start)."""

    def powered(self, play):
        """Hat das Objekt Strom? (Ohne "power_flag" immer ja.)"""
        flag = self.data.get("power_flag")
        return flag is None or play.data.has_flag(flag)

    def _light_is_on(self, play):
        light = self.data.get("light", {})
        if not self.powered(play) or self.flicker_off > 0:
            return False
        if play.blackout > 0.6:   # Stromausfall durch ein Story-Ereignis
            return False
        if light.get("blink") and int(self.time * 1.3) % 2:
            return False
        return True

    # Ablauf ------------------------------------------------------------
    def update(self, dt, play):
        self.time += dt
        self.flicker_off = max(0.0, self.flicker_off - dt)
        flickers = self.data.get("flicker") or self.data.get("light", {}).get("flicker")
        if flickers == "broken" and random.random() < dt * 0.8:
            self.flicker_off = random.uniform(0.04, 0.3)   # kaputte Lampe: geht kurz aus

    def current_sprite(self, play):
        if self.sprite_done and self.is_done(play.data):
            return self.sprite_done
        return self.sprite

    def draw(self, surface, cam_x, cam_y, play):
        sprite = self.current_sprite(play)
        if sprite:
            surface.blit(sprite.image, (self.rect.x - cam_x, self.rect.y - cam_y))

    def draw_glow(self, surface, cam_x, cam_y, play):
        """Leuchtende Teile (nach der Dunkelheit gezeichnet)."""
        sprite = self.current_sprite(play)
        if not sprite or not sprite.glow or not self._light_is_on(play):
            return
        if self.data.get("pulse"):
            sprite.glow.set_alpha(int(150 + 105 * math.sin(self.time * 2.2)))
        surface.blit(sprite.glow, (self.rect.x - cam_x, self.rect.y - cam_y))
        if self.data.get("pulse"):
            sprite.glow.set_alpha(255)

    def get_lights(self, play):
        """Lichtquellen dieses Objekts als Liste von (x, y, radius, farbe)."""
        key = "light_done" if ("light_done" in self.data and self.is_done(play.data)) else "light"
        light = self.data.get(key)
        if not light or not self._light_is_on(play):
            return []
        radius = light.get("radius", 40)
        if light.get("flicker"):
            radius += math.sin(self.time * 13) * 2 + random.uniform(-1, 1)
        if self.data.get("pulse"):
            radius *= 0.85 + 0.15 * math.sin(self.time * 2.2)
        return [(self.rect.centerx + light.get("dx", 0), self.rect.centery + light.get("dy", 0),
                 radius, tuple(light.get("color", (255, 200, 120))))]


class Decoration(GameObject):
    """Reine Dekoration ohne Funktion."""


class Cover(GameObject):
    """Felsbrocken, Kistenstapel oder Wucherung im Vordergrund.

    Wer ganz dahinter steht, ist versteckt: vor Scheinwerfern, Wachen und Drohnen.
    """

    foreground = True

    def hides(self, rect):
        zone = self.rect.inflate(-6, 0)
        return zone.left <= rect.left and rect.right <= zone.right and zone.colliderect(rect)


class Checkpoint(GameObject):
    """Beim Berühren wird hier der Wiedereinstiegspunkt gesetzt."""

    def is_done(self, game_data):
        return game_data.checkpoint == self.id

    def update(self, dt, play):
        super().update(dt, play)
        if not self.is_done(play.data) and self.rect.colliderect(play.player.rect):
            play.activate_checkpoint(self)

    def get_lights(self, play):
        color = (60, 200, 90) if self.is_done(play.data) else (200, 140, 50)
        return [(self.rect.centerx, self.rect.y + 2, 22, color)]


class Trigger(GameObject):
    """Unsichtbare Zone: Beim ersten Betreten erscheint ein Text."""

    def update(self, dt, play):
        super().update(dt, play)
        flag = self.id + "_seen"
        if (not play.data.has_flag(flag) and not play.dialog.active
                and self.rect.colliderect(play.player.rect)):
            play.data.set_flag(flag)
            play.say(self.data.get("text", []))
            add_journal(self, play)


class Searchlight(GameObject):
    """Gefahr: Ein Lichtkegel schwenkt hin und her (Wachturm oder Deckenkamera).

    Steht der Spieler im Lichtkegel und nicht hinter einer Deckung, wird er
    nach kurzer Zeit entdeckt und muss zum letzten Checkpoint zurück.
    Optional: "ground" = Tile-Zeile, auf die der Kegel trifft (für Deckenkameras).
    """

    HALF_WIDTH = 16       # halbe Breite des Lichtflecks am Boden
    DETECT_TIME = 0.12    # so lange darf man im Licht stehen (kleine Gnadenfrist)

    def __init__(self, data, level):
        data.setdefault("sprite", "tower")
        super().__init__(data, level)
        self.x_min = data["sweep"][0] * TILE
        self.x_max = data["sweep"][1] * TILE
        self.period = data.get("period", 5.0)
        if "ground" in data:   # Kamera an der Decke
            self.lamp = (self.rect.centerx, self.rect.bottom - 2)
            self.ground_y = (data["ground"] + 1) * TILE
        else:                  # Wachturm
            self.lamp = (self.rect.centerx, self.rect.y + 3)
            self.ground_y = self.rect.bottom
        self.color = tuple(data.get("beam_color", (255, 240, 190)))
        self.alert = 0.0
        self.spot_x = self.x_min

    def update(self, dt, play):
        super().update(dt, play)
        phase = (math.sin(self.time * 2 * math.pi / self.period) + 1) / 2
        self.spot_x = self.x_min + phase * (self.x_max - self.x_min)

        player = play.player.rect
        # Licht trifft den Spieler, wenn sich Lichtfleck und Spieler überlappen
        reach = self.HALF_WIDTH + player.width // 2
        in_light = (abs(player.centerx - self.spot_x) < reach
                    and self.lamp[1] < player.bottom <= self.ground_y + 2)
        if in_light and not play.level.is_hidden(player) and not play.dialog.active:
            self.alert += dt
            if self.alert >= self.DETECT_TIME:
                self.alert = 0
                play.respawn("searchlight")
        else:
            self.alert = max(0.0, self.alert - dt)

    def draw_glow(self, surface, cam_x, cam_y, play):
        super().draw_glow(surface, cam_x, cam_y, play)
        cone = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        lamp = (self.lamp[0] - cam_x, self.lamp[1] - cam_y)
        left = (self.spot_x - self.HALF_WIDTH - cam_x, self.ground_y - cam_y)
        right = (self.spot_x + self.HALF_WIDTH - cam_x, self.ground_y - cam_y)
        color = (255, 120, 90, 46) if self.alert > 0 else (*self.color, 30)
        pygame.draw.polygon(cone, color, [lamp, left, right])
        pygame.draw.ellipse(cone, (*self.color, 50),
                            (left[0], left[1] - 3, self.HALF_WIDTH * 2, 6))
        surface.blit(cone, (0, 0))

    def get_lights(self, play):
        return [(self.spot_x, self.ground_y - 8, 42, tuple(int(c * 0.82) for c in self.color)),
                (self.lamp[0], self.lamp[1], 20, (200, 190, 150))]


class Laser(GameObject):
    """Gefahr: Laserschranke, die sich im Takt ein- und ausschaltet.

    Optional "color": z. B. [190, 90, 255] für lila Energiebarrieren in Level 4.
    """

    WARNING_TIME = 0.4

    def __init__(self, data, level):
        super().__init__(data, level)
        center = data["x"] * TILE + TILE // 2
        top = data["y_top"] * TILE
        bottom = (data["y_bottom"] + 1) * TILE
        self.rect = pygame.Rect(center - 2, top, 4, bottom - top)
        self.emitter = assets_gen.get_sprite("laser_emitter")
        self.on_time = data.get("on", 1.5)
        self.off_time = data.get("off", 1.5)
        self.time = data.get("offset", 0.0)
        self.color = tuple(data.get("color", (255, 40, 40)))
        self.active = False
        self.warning = False

    def update(self, dt, play):
        self.time += dt
        cycle = self.on_time + self.off_time
        phase = self.time % cycle
        was_active = self.active
        self.active = phase < self.on_time
        self.warning = not self.active and phase > cycle - self.WARNING_TIME
        if self.active and not was_active and abs(play.player.rect.centerx -
                                                  self.rect.centerx) < 120:
            audio.play("zap", volume=0.35)
        if self.active and self.rect.colliderect(play.player.rect) and not play.dialog.active:
            play.respawn("laser")

    def _emitter_positions(self, cam_x, cam_y):
        x = self.rect.centerx - 4 - cam_x
        return (x, self.rect.top - cam_y), (x, self.rect.bottom - 6 - cam_y)

    def draw(self, surface, cam_x, cam_y, play):
        for pos in self._emitter_positions(cam_x, cam_y):
            surface.blit(self.emitter.image, pos)

    def draw_glow(self, surface, cam_x, cam_y, play):
        for pos in self._emitter_positions(cam_x, cam_y):
            surface.blit(self.emitter.glow, pos)
        x = self.rect.centerx - cam_x
        top, bottom = self.rect.top + 6 - cam_y, self.rect.bottom - 6 - cam_y
        if self.active:
            beam = pygame.Surface((5, bottom - top), pygame.SRCALPHA)
            beam.fill((*self.color, 90))
            surface.blit(beam, (x - 2, top))
            core = (255, 255, 255) if int(self.time * 30) % 2 else (255, 220, 220)
            surface.fill(core, (x, top, 1, bottom - top))
        elif self.warning and int(self.time * 12) % 2 == 0:
            for y in range(top, bottom, 4):
                surface.fill(tuple(int(c * 0.8) for c in self.color), (x, y, 1, 2))

    def get_lights(self, play):
        if not self.active:
            return []
        step = max(1, self.rect.height // 3)
        color = tuple(int(c * 0.8) for c in self.color)
        return [(self.rect.centerx, y, 26, color)
                for y in range(self.rect.top + step // 2, self.rect.bottom, step)]


class PushCrate(GameObject):
    """Schwere Kiste: Läuft man am Boden dagegen, schiebt man sie mit.

    Sie ist fest (man kann darauf stehen) und fällt mit Schwerkraft von Kanten.
    Nach einem Respawn steht sie wieder am Start, damit man sich nie
    "festschieben" kann. Beispiel in den Leveldaten:
        {"type": "pushcrate", "x": 30, "y": 11}
    """

    def __init__(self, data, level):
        data.setdefault("sprite", "pushcrate")
        super().__init__(data, level)
        self.start = self.rect.topleft
        self.reset()

    def on_respawn(self):
        self.reset()

    def reset(self):
        self.x, self.y = float(self.start[0]), float(self.start[1])
        self.vy = 0.0
        self.rect.topleft = self.start
        self.scrape_timer = 0.0

    def is_solid(self, game_data):
        return True

    def _blocked(self, rect):
        """True, wenn das Rechteck in eine Wand oder ein anderes festes Objekt ragt."""
        return rect.collidelist(self.level.get_solid_rects(rect, ignore=self)) != -1

    def on_ground(self):
        probe = self.rect.move(0, 1)
        if self._blocked(probe):
            return True
        return any(plat.top == self.rect.bottom and probe.colliderect(plat)
                   for plat in self.level.get_platform_rects(self.rect))

    def try_push(self, dx, player_rect):
        """Der Spieler läuft in die Kiste: Kiste genau um die Überlappung weiterschieben.

        Gibt True zurück, wenn sich die Kiste bewegt hat.
        """
        if not self.on_ground() or player_rect.bottom <= self.rect.top + 2:
            return False   # Kiste in der Luft oder der Spieler steht oben drauf
        if dx > 0:
            shift = player_rect.right - self.rect.left
        else:
            shift = player_rect.left - self.rect.right
        moved = self.rect.move(shift, 0)
        if shift == 0 or self._blocked(moved):
            return False
        self.rect = moved
        self.x = float(moved.x)
        if self.scrape_timer <= 0:
            audio.play("push", volume=0.6)
            self.scrape_timer = 0.3
        return True

    def update(self, dt, play):
        super().update(dt, play)
        self.scrape_timer -= dt
        # Schwerkraft: fallen, bis die Kiste auf etwas Festem landet
        if self.on_ground():
            self.vy = 0.0
            return
        self.vy = min(self.vy + GRAVITY * dt, MAX_FALL_SPEED)
        old_bottom = self.rect.bottom
        self.y += self.vy * dt
        self.rect.y = round(self.y)
        for block in self.level.get_solid_rects(self.rect, ignore=self):
            if self.rect.colliderect(block):
                self.rect.bottom = block.top
                self._land()
        for plat in self.level.get_platform_rects(self.rect):
            if old_bottom <= plat.top and self.rect.colliderect(plat):
                self.rect.bottom = plat.top
                self._land()
        if self.rect.top > self.level.pixel_height:   # in einen Abgrund gefallen
            self.reset()

    def _land(self):
        self.y = float(self.rect.y)
        if self.vy > 150:
            audio.play("land")
        self.vy = 0.0


# ===========================================================================
# Benutzbare Objekte (Taste E)
# ===========================================================================
def add_journal(obj, play):
    """Schreibt den "journal"-Eintrag eines Objekts ins Journal (nur einmal)."""
    entry = obj.data.get("journal")
    if entry:
        play.add_journal(obj.id or entry["title"], entry["title"], entry["text"])


class InteractableObject(GameObject):
    """Basisklasse für alles, was der Spieler mit E benutzen kann."""

    def is_interactable(self, play):
        return True

    def prompt(self, play):
        """Text über dem Objekt, z. B. "[E] Warnschild"."""
        return self.name

    def interact(self, play):
        play.say(self.data.get("text", ["..."]))
        add_journal(self, play)


class Note(InteractableObject):
    """Schild, Zettel, Akte: zeigt einen Text oder ein Dokument an."""

    def interact(self, play):
        document = self.data.get("document")
        after = self.data.get("text", [])
        if document:
            audio.play("inventory")   # Papiergeräusch
            play.show_document(document["title"], document["body"], after)
        else:
            play.say(after)
        if self.data.get("sets_flag"):
            play.data.set_flag(self.data["sets_flag"])
        add_journal(self, play)


class Torch(InteractableObject):
    """Fackel, Feuerfass, Lampe oder Alien-Sockel mit Flamme und Licht.

    Nur untersuchbar, wenn in den Daten ein "text" steht.
    Lampen können zusätzlich haben:
        "cord": 40       – hängt an einem 40 px langen Kabel
        "cone": true     – sichtbarer Lichtkegel nach unten
        "flicker": "broken" – flackert ab und zu aus
    """

    STYLES = {
        # Stil: (Sprite, Flammenart, Flammengröße, Lichtradius, Lichtfarbe, Flammen-Versatz,
        #        Licht-Versatz nach unten)
        "torch": ("torch_holder", "fire", 1.0, 58, (255, 160, 80), (3, 2), 0),
        "barrel": ("barrel", "fire", 2.2, 80, (255, 150, 70), (6, 1), 0),
        "lamp": ("lamp", None, 0, 74, (240, 210, 150), (4, 8), 26),
        "cold_lamp": ("lamp", None, 0, 74, (170, 200, 235), (4, 8), 26),
        "pedestal": ("pedestal", "purple", 1.8, 64, (150, 80, 255), (7, 2), 0),
    }

    def __init__(self, data, level):
        self.style = data.get("style", "torch")
        (sprite, self.flame, self.flame_size, self.radius, self.color, self.flame_pos,
         self.light_drop) = self.STYLES[self.style]
        if "color" in data:
            self.color = tuple(data["color"])
        data.setdefault("sprite", sprite)
        # "cord": Lampe hängt an einem langen Kabel (in Pixeln) tiefer von der Decke
        self.cord = data.get("cord", 0)
        data["dy"] = data.get("dy", 0) + self.cord
        super().__init__(data, level)

    def is_interactable(self, play):
        return "text" in self.data

    def draw(self, surface, cam_x, cam_y, play):
        if self.cord:
            x = self.rect.x + 4 - cam_x
            surface.fill((18, 12, 16), (x, self.rect.top - self.cord - cam_y, 1, self.cord))
        super().draw(surface, cam_x, cam_y, play)

    def update(self, dt, play):
        super().update(dt, play)
        if self.flame and random.random() < dt * (12 if self.style == "barrel" else 5):
            x = self.rect.x + self.flame_pos[0]
            y = self.rect.y + self.flame_pos[1] - 4
            if self.flame == "purple":
                play.particles.embers(x, y, (170, 110, 255))
            else:
                play.particles.embers(x, y)

    def draw_glow(self, surface, cam_x, cam_y, play):
        if not self._light_is_on(play):
            return
        super().draw_glow(surface, cam_x, cam_y, play)
        x = self.rect.x + self.flame_pos[0] - cam_x
        y = self.rect.y + self.flame_pos[1] - cam_y
        if self.flame:
            assets_gen.draw_flame(surface, x, y, self.time, self.flame, self.flame_size,
                                  seed=self.rect.x)
        if self.data.get("cone"):   # Lichtkegel einer Deckenlampe
            cone = self._cone_texture(self.color)
            surface.blit(cone, (x - cone.get_width() // 2, y + 1))

    _cones = {}   # Farbe -> fertiges Kegel-Bild (wird nur einmal berechnet)

    @classmethod
    def _cone_texture(cls, color):
        """Lichtkegel, der nach unten breiter und durchsichtiger wird."""
        if color not in cls._cones:
            width, height = 96, 120
            cone = pygame.Surface((width, height), pygame.SRCALPHA)
            for row in range(height):
                t = row / height
                half = int(4 + t * 44)
                alpha = int(30 * (1 - t) ** 1.4)
                cone.fill((*color, alpha), (width // 2 - half, row, half * 2, 1))
                inner = half // 2   # hellerer Kern in der Mitte
                cone.fill((*color, alpha + int(14 * (1 - t))), (width // 2 - inner, row,
                                                                inner * 2, 1))
            cls._cones[color] = cone
        return cls._cones[color]

    def get_lights(self, play):
        if not self._light_is_on(play):
            return []
        flicker = math.sin(self.time * 12) * 2.5 + random.uniform(-1.5, 1.5) if self.flame else 0
        x = self.rect.x + self.flame_pos[0]
        y = self.rect.y + self.flame_pos[1] - 3
        lights = [(x, y + self.light_drop, self.radius + flicker, self.color)]
        if self.light_drop:   # Lampen: kleiner heller Punkt direkt an der Birne
            lights.append((x, y + 2, 14, self.color))
        return lights


class Container(InteractableObject):
    """Gibt beim ersten Benutzen Items heraus (Kiste, Spind, Stein, Handschuhfach).

    Optional mit Bedingung "requires" (z. B. braucht ein Brecheisen).
    """

    @property
    def done_flag(self):
        return self.id + "_done"

    def is_done(self, game_data):
        return game_data.has_flag(self.done_flag)

    def interact(self, play):
        data = play.data
        if self.is_done(data):
            play.say(self.data.get("empty_text", ["Hier ist nichts mehr."]))
            return
        if not conditions.check(self.data.get("requires"), data):
            play.say(self.data.get("locked_text", ["Das geht so nicht."]))
            return
        for item_id in self.data.get("consume", []):
            data.inventory.remove(item_id)
        data.set_flag(self.done_flag)
        audio.play(self.data.get("open_sound", "interact"))
        play.say(self.data.get("open_text", []))
        for item_id in self.data.get("items", []):
            play.give_item(item_id)
        if self.data.get("items"):
            play.particles.sparks(self.rect.centerx, self.rect.top, 8)
        add_journal(self, play)


class Door(InteractableObject):
    """Tür oder Tor. Blockiert den Weg, solange sie geschlossen ist.

    Öffnen entweder mit E (wenn "requires" erfüllt ist) oder automatisch,
    sobald das "open_flag" gesetzt wird (z. B. durch ein Rätsel).
    """

    def __init__(self, data, level):
        super().__init__(data, level)
        self.open_flag = data.get("open_flag", self.id + "_open")
        self.slide = 1.0 if level.data.has_flag(self.open_flag) else 0.0
        self.sound_played = self.slide >= 1

    def is_done(self, game_data):
        return game_data.has_flag(self.open_flag)

    def is_solid(self, game_data):
        return not self.is_done(game_data)

    def is_interactable(self, play):
        return self.data.get("interactive", True) and not self.is_done(play.data)

    def interact(self, play):
        if conditions.check(self.data.get("requires"), play.data):
            for item_id in self.data.get("consume", []):
                play.data.inventory.remove(item_id)
            play.data.set_flag(self.open_flag)
            play.say(self.data.get("open_text", ["Die Tür geht auf."]))
        else:
            play.say(self.data.get("locked_text", ["Verschlossen."]))

    def update(self, dt, play):
        super().update(dt, play)
        if self.is_done(play.data) and not self.sound_played:
            self.sound_played = True
            audio.play(self.data.get("open_sound", "door"))
        if self.is_done(play.data) and self.slide < 1:
            self.slide = min(1.0, self.slide + dt * 0.8)
            if random.random() < 0.5:
                play.particles.sparks(self.rect.centerx, self.rect.bottom - 2, 1)

    def draw(self, surface, cam_x, cam_y, play):
        if self.data.get("slide"):
            # Tor fährt nach oben: nur den unteren Teil des Bildes zeichnen
            hidden = int(self.rect.height * self.slide)
            if hidden < self.rect.height:
                area = pygame.Rect(0, hidden, self.rect.width, self.rect.height - hidden)
                surface.blit(self.sprite.image, (self.rect.x - cam_x, self.rect.y - cam_y), area)
        else:
            super().draw(surface, cam_x, cam_y, play)


class Receptacle(InteractableObject):
    """Nimmt bestimmte Items auf (z. B. Sicherungskasten, Aufzugssteuerung, Generator).

    Sind alle Items eingebaut, wird "done_flag" gesetzt. Optional "requires":
    Vorher muss etwas anderes erledigt sein (z. B. Kabel angeschlossen).
    """

    def __init__(self, data, level):
        super().__init__(data, level)
        self.accepts = data.get("accepts", [])
        self.done_flag = data.get("done_flag", self.id + "_done")

    def installed_flag(self, item_id):
        return f"{self.id}_{item_id}"

    def is_done(self, game_data):
        return game_data.has_flag(self.done_flag)

    def interact(self, play):
        data = play.data
        if self.is_done(data):
            play.say(self.data.get("done_again_text", ["Hier ist alles eingebaut."]))
            return
        if not conditions.check(self.data.get("requires"), data):
            play.say(self.data.get("locked_text", ["Das geht noch nicht."]))
            return
        lines = []
        install_texts = self.data.get("install_text", {})
        for item_id in self.accepts:
            if not data.has_flag(self.installed_flag(item_id)) and data.inventory.has(item_id):
                data.inventory.remove(item_id)
                data.set_flag(self.installed_flag(item_id))
                lines.append(install_texts.get(item_id, f"Du baust {get_item(item_id).name} ein."))
                play.particles.sparks(self.rect.centerx, self.rect.centery)
                audio.play("install")

        missing = [i for i in self.accepts if not data.has_flag(self.installed_flag(i))]
        if not missing:
            data.set_flag(self.done_flag)
            lines += self.data.get("done_text", [])
            audio.play(self.data.get("done_sound", "solved"))
        elif not lines:
            lines += self.data.get("missing_text", ["Hier fehlt noch etwas."])
        if missing and self.data.get("show_missing"):
            names = ", ".join(get_item(i).name for i in missing)
            lines.append(f"Es fehlt noch: {names}.")
        play.say(lines)


class PuzzleTrigger(InteractableObject):
    """Öffnet eine Rätselansicht (z. B. Tastenfeld oder Funkgerät)."""

    def __init__(self, data, level):
        super().__init__(data, level)
        self.solved_flag = data.get("solved_flag", self.id + "_solved")

    def is_done(self, game_data):
        return game_data.has_flag(self.solved_flag)

    def interact(self, play):
        if self.is_done(play.data):
            play.say(self.data.get("solved_again_text", ["Das ist erledigt."]))
        elif not conditions.check(self.data.get("requires"), play.data):
            play.say(self.data.get("locked_text", ["Das funktioniert gerade nicht."]))
        else:
            play.open_puzzle(self.data["puzzle"], lambda: self._on_solved(play))

    def _on_solved(self, play):
        play.data.set_flag(self.solved_flag)
        for item_id in self.data.get("consume", []):
            play.data.inventory.remove(item_id)
        play.say(self.data.get("solved_text", ["Gelöst!"]))
        for item_id in self.data.get("reward_items", []):
            play.give_item(item_id)
        play.particles.sparks(self.rect.centerx, self.rect.centery)
        if self.data.get("solved_sound"):
            audio.play(self.data["solved_sound"])
        add_journal(self, play)


class SecretFile(InteractableObject):
    """Geheimakte: Beim ersten Lesen zählt sie als gefunden (Flag "secret_<id>").

    Inhalt: "title" und "body" (Behauptung und Fakten). Man kann sie später
    jederzeit im Journal unter "Geheimakten" noch einmal lesen.
    """

    def __init__(self, data, level):
        data.setdefault("sprite", "secret_file")
        data.setdefault("sprite_done", "secret_file_open")
        data.setdefault("name", "Geheimakte")
        data.setdefault("pulse", True)
        super().__init__(data, level)

    def is_done(self, game_data):
        return game_data.has_flag(dossiers.flag_for(self.id))

    def interact(self, play):
        audio.play("inventory")
        play.show_document("GEHEIMAKTE: " + self.data["title"], self.data["body"])
        if not self.is_done(play.data):
            play.data.set_flag(dossiers.flag_for(self.id))
            play.found_secret(self.data["title"])

    def draw_glow(self, surface, cam_x, cam_y, play):
        if not self.is_done(play.data):   # nur ungelesene Akten leuchten
            super().draw_glow(surface, cam_x, cam_y, play)

    def get_lights(self, play):
        if self.is_done(play.data):
            return []
        radius = 20 + 4 * math.sin(self.time * 2.2)
        return [(self.rect.centerx, self.rect.centery, radius, (230, 190, 90))]


class Exit(InteractableObject):
    """Levelausgang. Funktioniert erst, wenn "requires" erfüllt ist.

    Mit "choices" muss man sich vorher entscheiden (z. B. wie das Spiel endet).
    Jede Möglichkeit hat dann ihren eigenen "exit_text"; ihre "id" wird als
    gewähltes Ende gespeichert (siehe states/ending.py).
    """

    def is_done(self, game_data):
        return conditions.check(self.data.get("requires"), game_data)

    def interact(self, play):
        if not self.is_done(play.data):
            play.say(self.data.get("locked_text", ["Hier geht es noch nicht weiter."]))
        elif self.data.get("choices"):
            play.open_choice(self.data.get("choice_title", "Entscheide dich"),
                             self.data["choices"], lambda choice: self._chosen(play, choice))
        else:
            audio.play(self.data.get("exit_sound", "door"))
            play.finish_level(self.data.get("exit_text", []))

    def _chosen(self, play, choice):
        play.data.ending = choice["id"]
        audio.play(choice.get("sound", self.data.get("exit_sound", "door")))
        play.finish_level(choice.get("exit_text", []))


# ---------------------------------------------------------------------------
# Fabrik: aus dem "type" in den Leveldaten das passende Objekt bauen
#
# Weitere Typen tragen sich aus anderen Dateien selbst ein, z. B. enemies.py
# (Wachen und Drohnen) mit OBJECT_TYPES.update(...).
# ---------------------------------------------------------------------------
OBJECT_TYPES = {
    "decor": Decoration,
    "cover": Cover,
    "checkpoint": Checkpoint,
    "trigger": Trigger,
    "searchlight": Searchlight,
    "laser": Laser,
    "pushcrate": PushCrate,
    "note": Note,
    "torch": Torch,
    "container": Container,
    "door": Door,
    "receptacle": Receptacle,
    "puzzle": PuzzleTrigger,
    "secret": SecretFile,
    "exit": Exit,
}


def create_object(data, level):
    """Erzeugt ein Objekt aus einem Eintrag der Leveldaten."""
    object_class = OBJECT_TYPES[data["type"]]
    return object_class(dict(data), level)
