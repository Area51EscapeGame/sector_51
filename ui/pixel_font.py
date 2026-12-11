"""
Eigene Pixel-Schrift (Bitmap-Font).

Normale Schriftarten sehen bei 360x240 Pixeln verwaschen aus. Deshalb ist
jedes Zeichen hier als kleines Pixelbild definiert:  '#' = Pixel, '.' = leer.
Die Zeilen eines Zeichens sind durch '/' getrennt.

Aufbau eines Zeichens (9 Pixel hoch):
    Zeile 0-6  : Großbuchstaben, Ziffern (7 Pixel hoch)
    Zeile 2-6  : Kleinbuchstaben (x-Höhe 5 Pixel)
    Zeile 7-8  : Unterlängen (g, j, p, q, y, Komma)
"""
import pygame

GLYPH_HEIGHT = 9
LINE_HEIGHT = 11
LETTER_SPACING = 1
SPACE_WIDTH = 3

_GLYPH_DATA = {
    # Großbuchstaben
    "A": ".###./#...#/#...#/#####/#...#/#...#/#...#",
    "B": "####./#...#/#...#/####./#...#/#...#/####.",
    "C": ".###./#...#/#..../#..../#..../#...#/.###.",
    "D": "####./#...#/#...#/#...#/#...#/#...#/####.",
    "E": "#####/#..../#..../####./#..../#..../#####",
    "F": "#####/#..../#..../####./#..../#..../#....",
    "G": ".###./#...#/#..../#.###/#...#/#...#/.####",
    "H": "#...#/#...#/#...#/#####/#...#/#...#/#...#",
    "I": "###/.#./.#./.#./.#./.#./###",
    "J": "..###/...#./...#./...#./#..#./#..#./.##..",
    "K": "#...#/#..#./#.#../##.../#.#../#..#./#...#",
    "L": "#..../#..../#..../#..../#..../#..../#####",
    "M": "#...#/##.##/#.#.#/#.#.#/#...#/#...#/#...#",
    "N": "#...#/##..#/#.#.#/#..##/#...#/#...#/#...#",
    "O": ".###./#...#/#...#/#...#/#...#/#...#/.###.",
    "P": "####./#...#/#...#/####./#..../#..../#....",
    "Q": ".###./#...#/#...#/#...#/#.#.#/#..#./.##.#",
    "R": "####./#...#/#...#/####./#.#../#..#./#...#",
    "S": ".####/#..../#..../.###./....#/....#/####.",
    "T": "#####/..#../..#../..#../..#../..#../..#..",
    "U": "#...#/#...#/#...#/#...#/#...#/#...#/.###.",
    "V": "#...#/#...#/#...#/#...#/#...#/.#.#./..#..",
    "W": "#...#/#...#/#...#/#.#.#/#.#.#/##.##/#...#",
    "X": "#...#/#...#/.#.#./..#../.#.#./#...#/#...#",
    "Y": "#...#/#...#/.#.#./..#../..#../..#../..#..",
    "Z": "#####/....#/...#./..#../.#.../#..../#####",
    "Ä": ".#.#./...../.###./#...#/#####/#...#/#...#",
    "Ö": ".#.#./...../.###./#...#/#...#/#...#/.###.",
    "Ü": ".#.#./...../#...#/#...#/#...#/#...#/.###.",
    # Kleinbuchstaben
    "a": "...../...../.###./....#/.####/#...#/.####",
    "b": "#..../#..../####./#...#/#...#/#...#/####.",
    "c": "...../...../.###./#..../#..../#...#/.###.",
    "d": "....#/....#/.####/#...#/#...#/#...#/.####",
    "e": "...../...../.###./#...#/#####/#..../.###.",
    "f": "..##/.#../####/.#../.#../.#../.#..",
    "g": "...../...../.####/#...#/#...#/#...#/.####/....#/.###.",
    "h": "#..../#..../####./#...#/#...#/#...#/#...#",
    "i": ".#./.../##./.#./.#./.#./###",
    "j": "..#/.../.##/..#/..#/..#/..#/#.#/.#.",
    "k": "#.../#.../#..#/#.#./##../#.#./#..#",
    "l": "##./.#./.#./.#./.#./.#./###",
    "m": "...../...../##.#./#.#.#/#.#.#/#.#.#/#...#",
    "n": "...../...../####./#...#/#...#/#...#/#...#",
    "o": "...../...../.###./#...#/#...#/#...#/.###.",
    "p": "...../...../####./#...#/#...#/#...#/####./#..../#....",
    "q": "...../...../.####/#...#/#...#/#...#/.####/....#/....#",
    "r": "...../...../#.##./##..#/#..../#..../#....",
    "s": "...../...../.####/#..../.###./....#/####.",
    "t": ".#../.#../###./.#../.#../.#.#/..#.",
    "u": "...../...../#...#/#...#/#...#/#..##/.##.#",
    "v": "...../...../#...#/#...#/#...#/.#.#./..#..",
    "w": "...../...../#...#/#...#/#.#.#/#.#.#/.#.#.",
    "x": "...../...../#...#/.#.#./..#../.#.#./#...#",
    "y": "...../...../#...#/#...#/#...#/#...#/.####/....#/.###.",
    "z": "...../...../#####/...#./..#../.#.../#####",
    "ä": ".#.#./...../.###./....#/.####/#...#/.####",
    "ö": ".#.#./...../.###./#...#/#...#/#...#/.###.",
    "ü": ".#.#./...../#...#/#...#/#...#/#..##/.##.#",
    "ß": ".##../#..#./#..#./#.##./#...#/#...#/#.##.",
    # Ziffern
    "0": ".###./#...#/#..##/#.#.#/##..#/#...#/.###.",
    "1": "..#../.##../..#../..#../..#../..#../.###.",
    "2": ".###./#...#/....#/...#./..#../.#.../#####",
    "3": "####./....#/....#/.###./....#/....#/####.",
    "4": "...#./..##./.#.#./#..#./#####/...#./...#.",
    "5": "#####/#..../####./....#/....#/#...#/.###.",
    "6": ".###./#..../#..../####./#...#/#...#/.###.",
    "7": "#####/....#/...#./..#../.#.../.#.../.#...",
    "8": ".###./#...#/#...#/.###./#...#/#...#/.###.",
    "9": ".###./#...#/#...#/.####/....#/....#/.###.",
    # Satzzeichen
    ".": "./././././././#",
    ",": "../../../../../../.#/.#/#.",
    ":": "./././#/./././#",
    ";": "../../.#/../../../.#/.#/#.",
    "!": "#/#/#/#/#/./#",
    "?": ".###./#...#/....#/...#./..#../...../..#..",
    "-": "..../..../..../####/..../..../....",
    "+": "...../..#../..#../#####/..#../..#../.....",
    "=": "..../..../####/..../####/..../....",
    "(": ".#/#./#./#./#./#./.#",
    ")": "#./.#/.#/.#/.#/.#/#.",
    "[": "##/#./#./#./#./#./##",
    "]": "##/.#/.#/.#/.#/.#/##",
    "/": "....#/...#./...#./..#../.#.../.#.../#....",
    "'": "#/#/./././././",
    '"': "#.#/#.#/.../.../.../.../...",
    "%": "##..#/##.#./...#./..#../.#.../.#.##/#..##",
    "&": ".##../#..#./#.#../.#.../#.#.#/#..#./.##.#",
    "_": "...../...../...../...../...../...../#####",
    "*": "...../#.#.#/.###./#####/.###./#.#.#/.....",
    "#": ".#.#./#####/.#.#./.#.#./.#.#./#####/.#.#.",
    "<": "...#/..#./.#../#.../.#../..#./...#",
    ">": "#.../.#../..#./...#/..#./.#../#...",
    "|": "#/#/#/#/#/#/#",
    "°": ".#./#.#/.#./.../.../.../...",
}

# Zeichen, die wir auf vorhandene Zeichen abbilden
_REPLACEMENTS = {
    "–": "-", "—": "-", "„": '"', "“": '"', "”": '"', "‚": "'", "‘": "'", "’": "'",
    "…": "...", "×": "x",
}

_glyphs = {}        # Zeichen -> weiße Pixel-Surface
_text_cache = {}    # (Text, Farbe) -> fertig gerenderte Surface


def _build_glyphs():
    """Wandelt die Textdefinitionen einmalig in kleine Surfaces um."""
    for char, spec in _GLYPH_DATA.items():
        rows = spec.split("/")
        width = max(len(row) for row in rows)
        surface = pygame.Surface((width, GLYPH_HEIGHT), pygame.SRCALPHA)
        for y, row in enumerate(rows):
            for x, pixel in enumerate(row):
                if pixel == "#":
                    surface.set_at((x, y), (255, 255, 255, 255))
        _glyphs[char] = surface


def _normalize(text):
    for old, new in _REPLACEMENTS.items():
        text = text.replace(old, new)
    return text


def _glyph(char):
    if not _glyphs:
        _build_glyphs()
    return _glyphs.get(char) or _glyphs["?"]


def text_width(text):
    """Breite eines Textes in Pixeln (ohne Skalierung)."""
    text = _normalize(text)
    width = 0
    for char in text:
        width += (SPACE_WIDTH if char == " " else _glyph(char).get_width()) + LETTER_SPACING
    return max(0, width - LETTER_SPACING)


def render(text, color, scale=1):
    """Erzeugt eine Surface mit dem Text in der gewünschten Farbe."""
    key = (text, tuple(color), scale)
    if key in _text_cache:
        return _text_cache[key]
    if len(_text_cache) > 600:      # Cache nicht endlos wachsen lassen
        _text_cache.clear()

    norm = _normalize(text)
    surface = pygame.Surface((max(1, text_width(norm)), GLYPH_HEIGHT), pygame.SRCALPHA)
    x = 0
    for char in norm:
        if char == " ":
            x += SPACE_WIDTH + LETTER_SPACING
            continue
        glyph = _glyph(char)
        surface.blit(glyph, (x, 0))
        x += glyph.get_width() + LETTER_SPACING
    # weiße Pixel einfärben
    surface.fill((*color[:3], 255), special_flags=pygame.BLEND_RGBA_MULT)
    if scale != 1:
        surface = pygame.transform.scale(
            surface, (surface.get_width() * scale, surface.get_height() * scale))
    _text_cache[key] = surface
    return surface


def draw_text(surface, text, x, y, color, scale=1, shadow=(0, 0, 0), align="left"):
    """Zeichnet Text auf eine Surface. align: "left", "center" oder "right".

    Gibt die Breite des Textes zurück.
    """
    image = render(text, color, scale)
    if align == "center":
        x -= image.get_width() // 2
    elif align == "right":
        x -= image.get_width()
    if shadow is not None:
        surface.blit(render(text, shadow, scale), (x + scale, y + scale))
    surface.blit(image, (x, y))
    return image.get_width()


def wrap(text, max_width):
    """Bricht einen Text in Zeilen um, die höchstens max_width Pixel breit sind.

    Zeilenumbrüche ("\\n") im Text werden beibehalten.
    """
    lines = []
    for paragraph in text.split("\n"):
        words = paragraph.split(" ")
        line = ""
        for word in words:
            candidate = word if not line else line + " " + word
            if text_width(candidate) <= max_width or not line:
                line = candidate
            else:
                lines.append(line)
                line = word
        lines.append(line)
    return lines
