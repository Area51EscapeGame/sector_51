"""
Rätsel-Paket. create_puzzle() baut aus den Leveldaten das passende Rätsel.

Neue Rätselarten: Klasse von Puzzle ableiten und hier in PUZZLE_TYPES eintragen.
"""
from puzzles.glyphs import GlyphPuzzle
from puzzles.keypad import KeypadPuzzle
from puzzles.radio import RadioPuzzle
from puzzles.wires import WirePuzzle

PUZZLE_TYPES = {
    "keypad": KeypadPuzzle,
    "radio": RadioPuzzle,
    "wires": WirePuzzle,
    "glyphs": GlyphPuzzle,
}


def create_puzzle(config):
    """config z. B. {"type": "keypad", "code": "1947", "title": "TOR 3"}"""
    return PUZZLE_TYPES[config["type"]](config)
