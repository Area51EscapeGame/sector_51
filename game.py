"""
Die Klasse Game: Fenster, Hauptschleife und Verwaltung der Spielzustände.

Spielzustände (States) liegen auf einem Stapel (Stack):
    [Spiel]                 -> man spielt
    [Spiel, Pause]          -> Pause liegt "über" dem Spiel
    [Spiel, Rätsel]         -> Rätselansicht über dem Spiel
Nur der oberste Zustand bekommt Eingaben und wird aktualisiert. Gezeichnet
werden alle Zustände ab dem obersten, der nicht durchsichtig ("Overlay") ist.
"""
import asyncio

import pygame

import audio
from savegame import GameData, load_options, load_records, save_options
from settings import FPS, HEIGHT, IS_WEB, KEYS_MUTE, MAX_SCALE, TITLE, WIDTH


class Game:
    """Hauptobjekt des Spiels. Es gibt genau eine Instanz davon."""

    def __init__(self):
        # Mixer-Einstellungen müssen VOR pygame.init() festgelegt werden
        pygame.mixer.pre_init(audio.SAMPLE_RATE, -16, 2, 512)
        pygame.init()
        pygame.display.set_caption(TITLE)
        self.scale = self._best_scale()
        self.fullscreen = False
        self.window = pygame.display.set_mode((WIDTH * self.scale, HEIGHT * self.scale))
        # Auf diese kleine Fläche (360x240) wird alles gezeichnet. Erst am Ende
        # wird sie ganzzahlig hochskaliert -> scharfe Pixel.
        self.canvas = pygame.Surface((WIDTH, HEIGHT))
        self.clock = pygame.time.Clock()
        self.running = True
        self.time = 0.0
        self.data = GameData()   # aktueller Spielfortschritt
        self.records = load_records()   # Bestzeit, Enden usw. (über alle Spielstände)
        self.states = []
        audio.start(load_options())   # alle Sounds einmal vorberechnen

        from states.menu import MenuState  # später importieren -> keine Import-Schleife
        self.push_state(MenuState(self))

    # ------------------------------------------------------------------
    # Fenster
    # ------------------------------------------------------------------
    @staticmethod
    def _best_scale():
        """Größter ganzzahliger Faktor, bei dem das Fenster noch auf den Bildschirm passt."""
        if IS_WEB:
            # Im Browser skaliert pygbag die Canvas selbst auf die Fenstergröße.
            return 3
        info = pygame.display.Info()
        scale = min(info.current_w // WIDTH, (info.current_h - 80) // HEIGHT)
        return max(1, min(MAX_SCALE, scale))

    def toggle_fullscreen(self):
        """Wechselt zwischen Fenster und Vollbild (Taste F11)."""
        if IS_WEB:
            return   # im Browser übernimmt F11 der Browser selbst
        self.fullscreen = not self.fullscreen
        if self.fullscreen:
            self.window = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        else:
            self.window = pygame.display.set_mode((WIDTH * self.scale, HEIGHT * self.scale))

    # ------------------------------------------------------------------
    # Zustands-Stapel
    # ------------------------------------------------------------------
    @property
    def top_state(self):
        return self.states[-1] if self.states else None

    def push_state(self, state):
        """Legt einen neuen Zustand oben auf den Stapel."""
        self.states.append(state)
        state.enter()

    def pop_state(self):
        """Entfernt den obersten Zustand (z. B. Pause schließen)."""
        if self.states:
            self.states.pop().exit()
        if self.states:
            self.states[-1].resume()

    def change_state(self, state):
        """Ersetzt alle Zustände durch einen neuen (z. B. Menü -> Spiel)."""
        while self.states:
            self.states.pop().exit()
        self.push_state(state)

    def quit(self):
        self.running = False

    @staticmethod
    def save_options():
        """Speichert Lautstärke und Stummschaltung in options.json."""
        save_options(audio.manager.options())

    # ------------------------------------------------------------------
    # Hauptschleife
    # ------------------------------------------------------------------
    async def run(self):
        """Die Spielschleife: Eingaben -> Aktualisieren -> Zeichnen."""
        while self.running:
            # dt = vergangene Zeit seit dem letzten Bild in Sekunden.
            # Nach oben begrenzt, damit bei Rucklern niemand durch Wände fällt.
            dt = min(self.clock.tick(FPS) / 1000.0, 1 / 30)
            self.time += dt

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                elif event.type == pygame.KEYDOWN and event.key == pygame.K_F11:
                    self.toggle_fullscreen()
                elif event.type == pygame.KEYDOWN and event.key in KEYS_MUTE:
                    audio.toggle_mute()   # M = Ton aus/an (überall im Spiel)
                    self.save_options()
                elif self.top_state:
                    self.top_state.handle_event(event)

            if self.top_state:
                self.top_state.update(dt)
            self.draw()
            await asyncio.sleep(0)   # Browser kurz arbeiten lassen (am PC ohne Wirkung)
        pygame.quit()

    def draw(self):
        """Zeichnet die sichtbaren Zustände und skaliert das Bild aufs Fenster."""
        if not self.states:
            return
        start = len(self.states) - 1
        while start > 0 and self.states[start].is_overlay:
            start -= 1
        for state in self.states[start:]:
            state.draw(self.canvas)

        win_w, win_h = self.window.get_size()
        scale = max(1, min(win_w // WIDTH, win_h // HEIGHT))
        scaled = pygame.transform.scale(self.canvas, (WIDTH * scale, HEIGHT * scale))
        self.window.fill((0, 0, 0))
        self.window.blit(scaled, ((win_w - WIDTH * scale) // 2, (win_h - HEIGHT * scale) // 2))
        pygame.display.flip()
