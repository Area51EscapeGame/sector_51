"""
Erzeugt die Screenshots für die Spielanleitung und das README (docs/img/*.png).

Start (im Projektordner):   python docs/screenshots.py

Das Spiel läuft dabei unsichtbar, ohne Fenster und ohne Ton. Jede Szene wird
direkt hergestellt (Level laden, Flags setzen, Spieler hinstellen) und dann
ein Bild gespeichert. Spielstand, Einstellungen und Rekorde werden in einen
temporären Ordner umgeleitet, damit dein echter Spielstand nicht überschrieben
wird.
"""
import os
import sys
import tempfile

os.environ["SDL_VIDEODRIVER"] = "dummy"   # kein Fenster
os.environ["SDL_AUDIODRIVER"] = "dummy"   # kein Ton
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import settings  # noqa: E402

# Speicherorte umleiten, BEVOR savegame.py importiert wird (Standardwerte!)
_TEMP = tempfile.mkdtemp(prefix="sector51_")
settings.SAVE_FILE = os.path.join(_TEMP, "savegame.json")
settings.OPTIONS_FILE = os.path.join(_TEMP, "options.json")
settings.RECORDS_FILE = os.path.join(_TEMP, "records.json")

import pygame  # noqa: E402

import dossiers  # noqa: E402
from assets_gen import make_player_frames  # noqa: E402
from events import ScriptedEvent  # noqa: E402
from game import Game  # noqa: E402
from interactables import Trigger  # noqa: E402
from settings import COLOR_ACCENT, HEIGHT, TILE, WIDTH  # noqa: E402
from states.ending import EndingState  # noqa: E402
from states.overlays import DocumentState, InventoryState, JournalState  # noqa: E402
from states.play import PlayState  # noqa: E402
from ui.pixel_font import draw_text  # noqa: E402

OUT = os.path.join(ROOT, "docs", "img")
SCALE = 3            # 360x240 -> 1080x720
DT = 1 / 60


class Studio:
    """Stellt Szenen her und fotografiert sie."""

    def __init__(self):
        self.game = Game()
        os.makedirs(OUT, exist_ok=True)

    # ------------------------------------------------------------------
    def scene(self, level, col, flags=(), items=(), facing=1, settle=40, row=12):
        """Lädt eine Ebene und stellt den Spieler in Spalte col.

        Alle Story-Texte (Trigger, Ereignisse, Intro) gelten als schon gesehen,
        damit keine Dialoge ins Bild platzen. Wachen, Scheinwerfer und Laser
        können den Spieler nicht erwischen.
        """
        game = self.game
        game.data.reset()
        game.data.level_index = level - 1
        for flag in flags:
            game.data.set_flag(flag)
        for item in items:
            game.data.inventory.add(item)
        game.data.set_flag(f"l{level}_intro")
        play = PlayState(game)
        for obj in play.level.objects:
            if isinstance(obj, Trigger):
                game.data.set_flag(obj.id + "_seen")
            elif isinstance(obj, ScriptedEvent):
                game.data.set_flag(obj.done_flag)
        game.change_state(play)
        play.respawn = lambda reason: None     # Fotoshooting: niemand wird erwischt
        play.player.place(col * TILE + TILE // 2, row * TILE)
        play.player.facing = facing
        play.fade = 0
        play.title_timer = 0
        play.intro_timer = 0
        play.safe_timer = 10_000
        self.settle(play, settle)
        return play

    @staticmethod
    def settle(play, frames, keep_dialog=False):
        """Ein paar Bilder weiterlaufen lassen (Regen, Partikel, Kamera).

        Taucht dabei ein Dialog auf (z. B. ein Funkspruch), wird er geschlossen,
        außer die Szene soll gerade einen Dialog zeigen (keep_dialog=True).
        """
        for _ in range(frames):
            play.update(DT)
            if play.dialog.active and not keep_dialog:
                play.dialog.pages.clear()
        play.camera.follow(play.player.rect, play.player.facing, 0, snap=True)

    def shot(self, name):
        """Zeichnet alle Zustände und speichert das Bild vergrößert."""
        self.game.draw()
        image = pygame.transform.scale(self.game.canvas, (WIDTH * SCALE, HEIGHT * SCALE))
        pygame.image.save(image, os.path.join(OUT, name + ".png"))
        print("  gespeichert:", name)

    @staticmethod
    def find(play, ident):
        return [o for o in play.level.objects if getattr(o, "id", "") == ident][0]


def journal_entries(game, levels):
    """Echte Journal-Einträge aus den Leveldaten übernehmen (für die Journal-Bilder)."""
    import json
    for number in levels:
        path = os.path.join(settings.LEVEL_DIR, settings.LEVEL_FILES[number - 1])
        with open(path, encoding="utf-8") as file:
            info = json.load(file)
        game.data.level_index = number - 1
        for obj in info["objects"]:
            if "journal" in obj:
                game.data.add_journal(obj["id"], obj["journal"]["title"], obj["journal"]["text"])


def secret_flags(count):
    return [dossiers.flag_for(s["id"]) for s in dossiers.all_secrets()[:count]]


def main():
    studio = Studio()
    game = studio.game
    print("Screenshots nach", OUT)

    # --- Titelbild, Logo, Spielfigur ---------------------------------
    studio.scene(1, 26, settle=90)
    studio.shot("cover")

    logo = pygame.Surface((300, 40), pygame.SRCALPHA)
    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        draw_text(logo, "SECTOR 51", 150 + dx * 2, 4 + dy * 2, (90, 20, 16), scale=4, shadow=None,
                  align="center")
    draw_text(logo, "SECTOR 51", 150, 4, COLOR_ACCENT, scale=4, align="center",
              shadow=(30, 6, 6))
    pygame.image.save(pygame.transform.scale(logo, (1200, 160)), os.path.join(OUT, "logo.png"))
    player = make_player_frames()["idle"][0]
    pygame.image.save(pygame.transform.scale(player, (160, 200)),
                      os.path.join(OUT, "player.png"))

    # --- Bildschirm / HUD ----------------------------------------------
    play = studio.scene(1, 73, flags=["l1_door_open", "l1_keyhook_done", "l1_jeep_done",
                                      *secret_flags(2)], items=["fuse"], settle=60)
    journal_entries(game, [1])
    guard = studio.find(play, "l1_guard")
    guard.x, guard.facing = 64 * TILE, -1
    studio.settle(play, 2)
    studio.shot("hud")

    # --- Inventar und Journal -----------------------------------------
    play = studio.scene(2, 12, items=["gear", "cable_broken", "tape", "crowbar"])
    game.push_state(InventoryState(game))
    studio.shot("inventory")
    game.pop_state()
    journal_entries(game, [1, 2])
    game.push_state(JournalState(game))
    studio.shot("journal")
    game.pop_state()
    for flag in secret_flags(5):
        game.data.set_flag(flag)
    journal = JournalState(game, tab=1)
    journal.cursor = 4
    game.push_state(journal)
    studio.shot("journal_secrets")
    game.pop_state()

    # --- Rätsel --------------------------------------------------------
    play = studio.scene(3, 51, flags=["l3_power"])
    play.open_puzzle(studio.find(play, "l3_wiring").data["puzzle"], lambda: None)
    for _ in range(20):
        game.top_state.update(DT)
    studio.shot("puzzle_wires")
    game.pop_state()
    play = studio.scene(4, 78, items=["crystal"])
    play.open_puzzle(studio.find(play, "l4_console").data["puzzle"], lambda: None)
    for _ in range(20):
        game.top_state.update(DT)
    studio.shot("puzzle_glyphs")
    game.pop_state()

    # --- Neue Bewegung -------------------------------------------------
    play = studio.scene(1, 56, flags=["l1_door_open"], settle=30)
    play.player.place(56 * TILE + TILE // 2, 10 * TILE)
    play.player.climbing = True
    play.player.animation = "climb"
    play.player.update = lambda *args, **kwargs: None    # festhalten
    studio.settle(play, 20)
    studio.shot("ladder")

    play = studio.scene(3, 7, settle=20)
    crate = play.level.pushables[0]
    crate.rect.x = 4 * TILE
    crate.x = float(crate.rect.x)
    play.player.place(4 * TILE + 8, 11 * TILE)
    play.player.facing = -1
    studio.settle(play, 30)
    studio.shot("crate")

    # --- Gegner --------------------------------------------------------
    play = studio.scene(1, 62, flags=["l1_door_open"], settle=10)
    guard = studio.find(play, "l1_guard")
    guard.x, guard.facing, guard.walk_dir = 66 * TILE, -1, -1
    guard.update = lambda *args, **kwargs: None
    studio.settle(play, 30)
    studio.shot("guard")

    play = studio.scene(3, 61, flags=["l3_power"], settle=30)
    drone = studio.find(play, "l3_drone")
    drone.x = 62 * TILE        # schwebt genau über der Deckung, hinter der du wartest
    studio.settle(play, 5)
    studio.shot("drone")

    # --- Story ---------------------------------------------------------
    play = studio.scene(1, 80, flags=["l1_gate_open", "l1_gate_power"], settle=30)
    play.say(["Z: Du hast es durchs Tor geschafft. Nicht schlecht für einen Podcaster."])
    play.call_timer = 1.2
    play.caller = "Unbekannt"
    play.dialog.chars = 999
    studio.shot("call")

    play = studio.scene(2, 44, flags=["l2_radio_heard"], settle=30)
    play.alarm = 3.0
    play.say(["Hollis: Unerlaubter Funkverkehr auf der Lagerfrequenz!"])
    play.dialog.chars = 999
    play.time = 0.2
    studio.shot("alarm")

    # --- Geheimakten, Ende ---------------------------------------------
    play = studio.scene(1, 28, settle=60)
    studio.shot("secret_ingame")
    roswell = dossiers.all_secrets()[0]
    game.push_state(DocumentState(game, "GEHEIMAKTE: " + roswell["title"], roswell["body"]))
    studio.shot("secret_doc")
    game.pop_state()

    play = studio.scene(4, 82, flags=["l4_signal_off", "l4_cocoon_done"], settle=40)
    studio.find(play, "l4_core").interact(play)
    studio.shot("choice")
    game.pop_state()

    game.data.ending = "shutdown"
    game.data.play_time = 23 * 60 + 41
    game.data.caught = 6
    for flag in secret_flags(9):
        game.data.set_flag(flag)
    ending = EndingState(game)
    game.change_state(ending)
    ending.page = len(ending.pages)
    ending.time = 0.1
    studio.shot("stats")

    # --- Die Ebenen ----------------------------------------------------
    studio.scene(1, 66, flags=["l1_door_open"], settle=90)
    studio.shot("level1")
    play = studio.scene(2, 31, settle=60)
    studio.shot("level2")
    studio.scene(3, 46, flags=["l3_power"], settle=60)
    studio.shot("level3")
    studio.scene(4, 36, settle=90)
    studio.shot("level4")
    print("Fertig.")


if __name__ == "__main__":
    main()
