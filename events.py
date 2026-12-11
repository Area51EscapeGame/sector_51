"""
Story-Ereignisse: kleine Skripte, die einmal im Spiel ablaufen.

Ein Ereignis ("event") wird entweder ausgelöst, wenn der Spieler eine Zone
betritt, oder sobald ein bestimmtes Flag gesetzt ist ("after_flag"). Dann
arbeitet es seine Liste von Aktionen ("actions") der Reihe nach ab. Beispiel:

    {"type": "event", "id": "l1_call", "after_flag": "l1_gate_open",
     "actions": [
        {"do": "call", "caller": "Unbekannt"},
        {"do": "say", "lines": ["Z: Du bist also wirklich gekommen."]},
        {"do": "flag", "name": "l1_z_called"}
     ]}

    {"type": "event", "id": "l3_blackout", "x": 58, "y": 11, "w": 1, "h": 3,
     "requires": {"flags": ["l3_power"]}, "actions": [...]}

Mögliche Aktionen:
    say       – Dialog zeigen ("lines"); das Skript wartet, bis er gelesen ist
    announce  – Lautsprecher-Durchsage: Gong + Dialog
    call      – Handy klingelt ("caller" = angezeigter Name)
    blackout  – Licht für "time" Sekunden aus (nur die Taschenlampe bleibt)
    alarm     – rotes Alarmlicht + Sirene für "time" Sekunden
    shake     – Bildschirm wackelt ("time", "strength")
    shadow    – etwas huscht durchs Bild ("kind": "creature" oder "ufo")
    sound     – Geräusch abspielen ("name" aus audio.py)
    flag      – Flag setzen ("name")
    wait      – kurz warten ("time" in Sekunden)

Das Flag "<id>_done" wird erst am Ende gesetzt. Wer mitten im Ereignis
speichert und neu lädt, erlebt es also noch einmal ganz.
"""
import math
import random

import pygame

import audio
import conditions
from interactables import OBJECT_TYPES, GameObject
from settings import HEIGHT, WIDTH


class ScriptedEvent(GameObject):
    """Unsichtbares Objekt, das ein Story-Skript abspielt."""

    def __init__(self, data, level):
        data.setdefault("w", 1)
        data.setdefault("h", 3)
        super().__init__(data, level)
        self.actions = data.get("actions", [])
        self.running = False
        self.step = 0          # Index der nächsten Aktion
        self.wait = 0.0        # Restzeit einer "wait"-Aktion

    @property
    def done_flag(self):
        return self.id + "_done"

    def _should_start(self, play):
        if play.data.has_flag(self.done_flag) or play.dialog.active or play.leaving:
            return False
        if not conditions.check(self.data.get("requires"), play.data):
            return False
        if "after_flag" in self.data:
            return play.data.has_flag(self.data["after_flag"])
        return self.rect.colliderect(play.player.rect)

    def update(self, dt, play):
        if not self.running:
            if self._should_start(play):
                self.running, self.step, self.wait = True, 0, 0.0
            else:
                return
        # Aktionen abarbeiten, bis eine davon warten muss
        while self.running:
            if play.dialog.active or play.call_timer > 0:
                return                       # erst fertig lesen / klingeln lassen
            if self.wait > 0:
                self.wait -= dt
                return
            if self.step >= len(self.actions):
                self.running = False
                play.data.set_flag(self.done_flag)
                return
            action = self.actions[self.step]
            self.step += 1
            self.wait = self.run_action(action, play)

    @staticmethod
    def run_action(action, play):
        """Führt eine einzelne Aktion aus.

        Rückgabe: Wie viele Sekunden das Skript danach warten soll (meist 0).
        """
        kind = action["do"]
        if kind == "say":
            play.say(action["lines"])
        elif kind == "announce":
            audio.play("gong")
            play.say(action["lines"])
        elif kind == "call":
            play.start_call(action.get("caller", "Unbekannt"))
        elif kind == "blackout":
            play.blackout = action.get("time", 2.0)
            audio.play("power_down")
        elif kind == "alarm":
            play.alarm = action.get("time", 4.0)
            audio.play("caught")
        elif kind == "shake":
            play.camera.shake(action.get("time", 0.6), action.get("strength", 3))
            audio.play("rumble")
        elif kind == "shadow":
            play.effects.append(SHADOW_TYPES[action.get("kind", "creature")](play))
        elif kind == "sound":
            audio.play(action["name"])
        elif kind == "flag":
            play.data.set_flag(action["name"])
        elif kind == "wait":
            return action.get("time", 1.0)
        else:
            print("Unbekannte Ereignis-Aktion:", kind)
        return 0.0


# ===========================================================================
# Kurze Bildschirm-Effekte für "shadow"
# ===========================================================================
class CreatureShadow:
    """Eine dunkle Gestalt mit leuchtenden Augen huscht durchs Bild."""

    def __init__(self, play):
        self.direction = random.choice((-1, 1))
        self.x = WIDTH + 30 if self.direction < 0 else -30
        self.y = HEIGHT - 70
        self.time = 0.0
        audio.play("skitter")

    @property
    def finished(self):
        return self.x < -40 or self.x > WIDTH + 40

    def update(self, dt):
        self.time += dt
        self.x += self.direction * 260 * dt

    def draw(self, surface):
        x, y = int(self.x), int(self.y + math.sin(self.time * 40) * 2)
        body = (6, 4, 8)
        pygame.draw.ellipse(surface, body, (x - 14, y, 28, 14))
        pygame.draw.ellipse(surface, body, (x + self.direction * 10 - 6, y - 4, 12, 11))
        for i in range(4):   # Beine
            leg_x = x - 10 + i * 7
            pygame.draw.line(surface, body, (leg_x, y + 10),
                             (leg_x + int(math.sin(self.time * 50 + i) * 4), y + 20), 2)
        eye_x = x + self.direction * 12
        surface.fill((255, 60, 220), (eye_x - 2, y, 2, 2))
        surface.fill((255, 60, 220), (eye_x + 2, y, 2, 2))


class UfoShadow:
    """Eine Untertasse fliegt über den Himmel (nur draußen sinnvoll)."""

    def __init__(self, play):
        self.x = -30.0
        self.time = 0.0
        audio.play("ufo")

    @property
    def finished(self):
        return self.x > WIDTH + 40

    def update(self, dt):
        self.time += dt
        self.x += 130 * dt

    def draw(self, surface):
        x, y = int(self.x), int(34 + math.sin(self.time * 2.5) * 5)
        beam = pygame.Surface((22, 60), pygame.SRCALPHA)
        for i in range(60):
            beam.fill((160, 110, 255, max(0, 60 - i)), (11 - i // 6, i, 1 + i // 3, 1))
        surface.blit(beam, (x - 11, y + 4))
        pygame.draw.ellipse(surface, (110, 110, 126), (x - 13, y, 26, 7))
        pygame.draw.ellipse(surface, (170, 220, 255), (x - 6, y - 4, 12, 7))
        for i in (-9, -3, 3, 9):
            if int(self.time * 8 + i) % 2:
                surface.set_at((x + i, y + 4), (190, 120, 255))


SHADOW_TYPES = {"creature": CreatureShadow, "ufo": UfoShadow}

# In die Objekt-Fabrik von interactables.py eintragen
OBJECT_TYPES.update({"event": ScriptedEvent})
