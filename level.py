"""
Level: lädt die Leveldaten aus einer JSON-Datei und stellt Kollision,
Objekte, Lichter und Ziele bereit.

Aufbau einer Leveldatei (levels/levelX.json):
    id, title, subtitle   – Name und Untertitel (für die Titelkarte)
    look                  – Aussehen und Stimmung (siehe unten)
    intro                 – Texte beim ersten Betreten
    objectives            – Liste von Zielen; das erste nicht erledigte wird angezeigt
    start                 – {"items": [...], "flags": [...]}: was man beim Direkteinstieg
                            über "Level wählen" aus früheren Ebenen mitbekommt
    map                   – Tilemap als Liste von Textzeilen
    objects               – Liste aller Objekte (siehe interactables.py)
    decor_random          – Deko, die zufällig (aber mit festem Seed) verteilt wird

Der "look"-Block steuert die Atmosphäre, ohne dass Code geändert werden muss:
    "palette":   Farbpalette aus assets_gen.THEMES ("desert", "hangar", "lab", "alien")
    "darkness":  0 = hell ... 1 = stockdunkel
    "pulse":     0..1 – Grundlicht pulsiert wie ein Herzschlag (Level 4)
    "slime":     0..1 – Schleim an Kanten und Tropfen von der Decke
    "rain":      true/false – Regen mit Spritzern und Blitzen
    "particles": Liste wie [{"type": "dust", "rate": 3}] – schwebende Teilchen
    "sound":     Name der Ambient-Schleife in audio.py
"""
import json
import math
import os
import random

import pygame

import assets_gen
import conditions
import enemies  # noqa: F401  (trägt "guard" und "drone" in OBJECT_TYPES ein)
import events  # noqa: F401   (trägt "event" in OBJECT_TYPES ein)
from interactables import Checkpoint, Cover, Decoration, PushCrate, create_object
from settings import (INTERACT_DISTANCE, LADDER_TILES, LEVEL_DIR, PLATFORM_TILES, SOLID_TILES,
                      TILE)


class Level:
    """Ein spielbares Level."""

    def __init__(self, filename, data):
        with open(os.path.join(LEVEL_DIR, filename), "r", encoding="utf-8") as file:
            info = json.load(file)
        self.data = data   # Spielfortschritt (Flags, Inventar)
        self.id = info["id"]
        self.title = info.get("title", "")
        self.subtitle = info.get("subtitle", "")
        self.intro = info.get("intro", [])
        self.objectives = info.get("objectives", [])

        # Aussehen und Stimmung aus dem look-Block (mit Standardwerten)
        look = info.get("look", {})
        self.theme = look.get("palette", info.get("theme", "desert"))
        self.darkness = look.get("darkness", 0.4)
        self.ambient = assets_gen.ambient_color(self.theme, self.darkness)
        self.pulse = look.get("pulse", 0.0)
        self.slime = look.get("slime", 0.0)
        self.rain = look.get("rain", False)
        self.particles = look.get("particles", [])
        self.sound = look.get("sound")

        self.grid, self.spawn = self._parse_map(info["map"])
        self.rows = len(self.grid)
        self.cols = len(self.grid[0])
        self.pixel_width = self.cols * TILE
        self.pixel_height = self.rows * TILE

        self.tiles, self.tile_glow, self.plant_lights, self.drip_points = \
            assets_gen.render_tiles(self.grid, self.theme, seed=info.get("seed", 1),
                                    slime=self.slime, wet=self.rain)
        self.background = assets_gen.make_background(self.theme)
        self.objects = [create_object(obj, self) for obj in info.get("objects", [])]
        # Zufalls-Deko kommt an den Anfang der Liste -> wird hinter allem gezeichnet
        self.objects = self._random_decor(info.get("decor_random", []),
                                          info.get("seed", 1)) + self.objects
        # Schiebekisten (brauchen eine eigene Liste für die Spieler-Physik)
        self.pushables = [obj for obj in self.objects if isinstance(obj, PushCrate)]

    @staticmethod
    def _parse_map(rows):
        """Macht alle Zeilen gleich lang und sucht den Startpunkt 'P'."""
        width = max(len(row) for row in rows)
        grid, spawn = [], (TILE, TILE)
        for ty, row in enumerate(rows):
            row = row.ljust(width, ".")
            if "P" in row:
                tx = row.index("P")
                spawn = (tx * TILE + TILE // 2, (ty + 1) * TILE)
                row = row.replace("P", ".")
            grid.append(row)
        return grid, spawn

    # ------------------------------------------------------------------
    # Zufällige Dekoration (fester Seed -> sieht bei jedem Start gleich aus)
    # ------------------------------------------------------------------
    def _random_decor(self, specs, seed):
        """Verteilt Deko-Objekte auf Böden oder unter Decken.

        Beispiel-Eintrag in den Leveldaten:
            {"kinds": ["bush", "stone_small"], "count": 12, "x": [5, 60],
             "variants": 4, "where": "floor"}
        """
        rng = random.Random(seed * 7919)
        # Nicht auf wichtige Objekte stellen (alles, was keine reine Deko ist)
        used = [obj.rect.inflate(6, 0) for obj in self.objects
                if not isinstance(obj, Decoration)]
        placed = []
        for spec in specs:
            x_min, x_max = spec.get("x", [0, self.cols - 1])
            where = spec.get("where", "floor")
            for _ in range(spec.get("count", 5)):
                for _attempt in range(25):
                    tx = rng.randint(x_min, x_max)
                    rows = self._surface_rows(tx, where)
                    if not rows:
                        continue
                    ty = rng.choice(rows)
                    kind = rng.choice(spec["kinds"])
                    data = {"type": "decor", "x": tx, "dx": rng.randint(-5, 5),
                            "sprite": f"{kind}:{rng.randint(1, spec.get('variants', 3))}"}
                    if where == "ceiling":
                        data.update({"y": ty + 1, "anchor": "top"})
                    else:
                        data["y"] = ty - 1
                    obj = Decoration(data, self)
                    if obj.rect.collidelist(used) == -1:
                        placed.append(obj)
                        used.append(obj.rect)
                        break
        return placed

    def _surface_rows(self, tx, where):
        """Zeilen in Spalte tx, auf denen etwas stehen (oder hängen) kann."""
        rows = []
        for ty in range(1, self.rows):
            here, above = self.tile_at(tx, ty), self.tile_at(tx, ty - 1)
            if where == "floor" and here in SOLID_TILES and above not in SOLID_TILES \
                    and self.tile_at(tx, ty - 2) not in SOLID_TILES:
                rows.append(ty)
            elif where == "ceiling" and above in SOLID_TILES and here not in SOLID_TILES:
                rows.append(ty - 1)
        return rows

    # ------------------------------------------------------------------
    # Kollision
    # ------------------------------------------------------------------
    def tile_at(self, tx, ty):
        if tx < 0 or tx >= self.cols or ty < 0:
            return "#"   # links, rechts und oben ist die Welt zu
        if ty >= self.rows:
            return "."   # unten ist offen (Abgründe)
        return self.grid[ty][tx]

    def _tiles_near(self, rect):
        """Alle Tile-Koordinaten, die das Rechteck berühren könnten."""
        for ty in range(rect.top // TILE - 1, rect.bottom // TILE + 2):
            for tx in range(rect.left // TILE - 1, rect.right // TILE + 2):
                yield tx, ty

    def get_solid_rects(self, rect, ignore=None):
        """Feste Rechtecke (Tiles, geschlossene Türen, Kisten) in der Nähe.

        ignore: ein Objekt, das nicht mitzählt (eine Kiste prüft sich nicht selbst).
        """
        solids = [pygame.Rect(tx * TILE, ty * TILE, TILE, TILE)
                  for tx, ty in self._tiles_near(rect) if self.tile_at(tx, ty) in SOLID_TILES]
        solids += [obj.rect for obj in self.objects
                   if obj is not ignore and obj.is_solid(self.data)]
        return solids

    def get_platform_rects(self, rect):
        """Holzplattformen und Leiter-Enden (nur von oben fest) in der Nähe."""
        return [pygame.Rect(tx * TILE, ty * TILE, TILE, 4)
                for tx, ty in self._tiles_near(rect) if self._is_platform(tx, ty)]

    def _is_platform(self, tx, ty):
        tile = self.tile_at(tx, ty)
        if tile in PLATFORM_TILES:
            return True
        # Das oberste Stück einer Leiter trägt wie ein Brett: Man kann oben stehen.
        return tile in LADDER_TILES and self.tile_at(tx, ty - 1) not in LADDER_TILES

    # ------------------------------------------------------------------
    # Leitern
    # ------------------------------------------------------------------
    def ladder_at(self, rect):
        """Mitte (x) der Leiter, an der das Rechteck gerade steht, sonst None."""
        tx = rect.centerx // TILE
        for ty in range(rect.top // TILE, (rect.bottom - 1) // TILE + 1):
            if self.tile_at(tx, ty) in LADDER_TILES:
                return tx * TILE + TILE // 2
        return None

    def ladder_below(self, rect):
        """Mitte (x) einer Leiter direkt unter den Füßen (zum Hinunterklettern)."""
        tx = rect.centerx // TILE
        if self.tile_at(tx, rect.bottom // TILE) in LADDER_TILES:
            return tx * TILE + TILE // 2
        return None

    def on_respawn(self):
        """Nach einem Respawn: Kisten und Wachen zurück an ihren Start."""
        for obj in self.objects:
            obj.on_respawn()

    def is_ground_below(self, rect):
        """True, wenn direkt unter dem Rechteck fester Boden oder eine Plattform ist."""
        probe = pygame.Rect(rect.x, rect.bottom, rect.width, 1)
        if any(probe.colliderect(block) for block in self.get_solid_rects(rect)):
            return True
        return any(plat.top == rect.bottom and probe.colliderect(plat)
                   for plat in self.get_platform_rects(rect))

    def ground_type(self, rect):
        """Untergrund unter den Füßen (für Schrittgeräusche)."""
        tile = self.tile_at(rect.centerx // TILE, rect.bottom // TILE)
        return {"B": "metal", "F": "metal", "H": "metal", "-": "wood",
                "O": "squish"}.get(tile, "sand")

    def line_of_sight(self, x1, y1, x2, y2):
        """True, wenn zwischen den beiden Punkten keine feste Wand ist.

        Einfaches Verfahren: Auf der Strecke alle 4 Pixel nachsehen, ob dort ein
        festes Tile liegt. Für Lichtkegel von Wachen und Drohnen reicht das.
        """
        steps = max(1, int(max(abs(x2 - x1), abs(y2 - y1)) // 4))
        for i in range(1, steps):
            x = x1 + (x2 - x1) * i / steps
            y = y1 + (y2 - y1) * i / steps
            if self.tile_at(int(x) // TILE, int(y) // TILE) in SOLID_TILES:
                return False
        return True

    def is_hidden(self, rect):
        """Steht der Spieler komplett hinter einer Deckung?"""
        return any(isinstance(obj, Cover) and obj.hides(rect) for obj in self.objects)

    # ------------------------------------------------------------------
    # Objekte
    # ------------------------------------------------------------------
    def update(self, dt, play):
        for obj in self.objects:
            obj.update(dt, play)

    def find_interactable(self, player_rect, play):
        """Das nächste benutzbare Objekt in Reichweite (oder None)."""
        # waagrecht INTERACT_DISTANCE, senkrecht etwas mehr (Dinge an der Wand)
        reach = player_rect.inflate(INTERACT_DISTANCE * 2, 20)
        best, best_distance = None, None
        for obj in self.objects:
            if obj.is_interactable(play) and reach.colliderect(obj.rect):
                distance = abs(obj.rect.centerx - player_rect.centerx)
                if best is None or distance < best_distance:
                    best, best_distance = obj, distance
        return best

    def checkpoint_position(self, checkpoint_id):
        for obj in self.objects:
            if isinstance(obj, Checkpoint) and obj.id == checkpoint_id:
                return obj.rect.centerx, obj.rect.bottom
        return self.spawn

    def get_lights(self, play):
        lights = list(self.plant_lights)
        for obj in self.objects:
            lights += obj.get_lights(play)
        return lights

    def ambient_at(self, time, boost=0):
        """Grundhelligkeit zu einem Zeitpunkt (mit Pulsieren und z. B. Blitz-Aufhellung)."""
        factor = 1.0
        if self.pulse:   # Herzschlag: zwei kurze Pulse pro Sekunde-Paar
            beat = max(0.0, math.sin(time * math.pi)) ** 8
            factor += self.pulse * beat
        return tuple(min(255, int(c * factor) + boost) for c in self.ambient)

    def current_objective(self):
        """Text des ersten noch nicht erledigten Ziels, z. B. "Öffne das Tor (1/3)"."""
        for objective in self.objectives:
            done = objective.get("done")
            if done and self.data.has_flag(done):
                continue
            text = objective["text"]
            progress = objective.get("progress")
            if progress:
                text += f" ({conditions.count_flags(progress, self.data)}/{len(progress)})"
            return text
        return None


def read_level_info(filename):
    """Liest nur Titel, Untertitel und Startausrüstung eines Levels (für die Level-Auswahl)."""
    with open(os.path.join(LEVEL_DIR, filename), "r", encoding="utf-8") as file:
        info = json.load(file)
    return {"title": info.get("title", ""), "subtitle": info.get("subtitle", ""),
            "start": info.get("start", {})}
