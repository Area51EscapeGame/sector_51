# Pakete für die Browser-Version (pygbag liest diesen Block):
# /// script
# dependencies = [
#     "pygame-ce",
#     "numpy",
# ]
# ///
"""
Startpunkt von "Sector 51".

Starten mit:  python main.py
Im Browser läuft dieselbe Datei über pygbag (siehe README).

Die Hauptschleife ist "async": Im Browser muss das Spiel nach jedem Bild kurz
die Kontrolle an den Browser zurückgeben (await asyncio.sleep(0)), sonst
friert die Seite ein. Am PC ändert das nichts.
"""
import asyncio
import sys


def enable_sharp_pixels_on_windows():
    """Verhindert unscharfe Pixel unter Windows.

    Bei Windows-Skalierung (z. B. 150 %) würde Windows das Fenster sonst selbst
    vergrößern und dabei weichzeichnen. Mit "DPI-Awareness" bleibt der
    Pixel-Look scharf.
    """
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except (AttributeError, OSError):
            pass  # ältere Windows-Versionen: einfach ignorieren


async def main():
    """Erstellt das Spiel-Objekt und startet die Hauptschleife."""
    enable_sharp_pixels_on_windows()
    from game import Game  # erst hier importieren (nach der DPI-Einstellung)
    await Game().run()


if __name__ == "__main__":
    asyncio.run(main())
