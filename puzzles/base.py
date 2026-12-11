"""
Basisklasse für alle Rätsel.

Ein Rätsel wird in einer eigenen Ansicht (PuzzleState) angezeigt. Es bekommt
Eingaben, wird aktualisiert und gezeichnet. Ist es gelöst, wartet es noch
kurz (damit man die Erfolgsmeldung sieht) und meldet dann "finished".
"""
import audio


class Puzzle:
    """Gemeinsame Grundlage aller Rätsel."""

    FINISH_DELAY = 1.0   # Sekunden zwischen "gelöst" und Schließen der Ansicht

    def __init__(self, config):
        self.config = config
        self.title = config.get("title", "RÄTSEL")
        self.solved = False
        self._finish_timer = 0.0

    @property
    def finished(self):
        return self.solved and self._finish_timer >= self.FINISH_DELAY

    def solve(self):
        """Rätsel gelöst (mit Erfolgston)."""
        self.solved = True
        audio.play("solved")

    def fail(self):
        """Falsche Eingabe (mit Fehlerton). Unterklassen setzen ihre Anzeige zurück."""
        audio.play("wrong")

    def handle_event(self, event):
        """Wird von Unterklassen überschrieben."""

    def update(self, dt):
        if self.solved:
            self._finish_timer += dt

    def draw(self, surface, time):
        """Wird von Unterklassen überschrieben."""
