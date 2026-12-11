"""
Erzeugt die Spielanleitung docs/Sector51_Spielanleitung.pdf.

Start (im Projektordner):

    pip install reportlab          (nur für dieses Skript nötig, nicht fürs Spiel)
    python docs/screenshots.py     (Bilder nach docs/img/ erzeugen)
    python docs/make_manual.py

Aufbau: Titelseite, dann die "Akten" 01 bis 08. Die Texte stehen unten in
build_story() und lassen sich dort direkt ändern. Als Schriften werden Segoe UI,
Georgia und Consolas benutzt (Windows). Fehlen sie, nimmt das Skript Noto- oder
DejaVu-Schriften und zur Not die eingebauten PDF-Schriften.
"""
import os

from reportlab.lib.colors import Color
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.pdfmetrics import registerFontFamily, stringWidth
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, CondPageBreak, Flowable, Frame, Image,
                                KeepTogether, NextPageTemplate, PageBreak, PageTemplate,
                                Paragraph, Spacer, Table, TableStyle)

DOCS = os.path.dirname(os.path.abspath(__file__))
IMG = os.path.join(DOCS, "img")
OUTPUT = os.path.join(DOCS, "Sector51_Spielanleitung.pdf")

PAGE_W, PAGE_H = A4
MARGIN_X = 50
TEXT_W = PAGE_W - 2 * MARGIN_X


def rgb(r, g, b):
    return Color(r / 255, g / 255, b / 255)


# Farben (wie im Spiel: dunkles Lila, Signalrot, Papier)
PAPER = rgb(245, 240, 230)
INK = rgb(30, 24, 30)
DIM = rgb(110, 100, 105)
DARK = rgb(17, 12, 18)
RED = rgb(194, 65, 45)
LINE = rgb(215, 205, 195)
HINT_BG = rgb(243, 220, 212)
ALIEN = rgb(110, 70, 190)
ALIEN_BG = rgb(230, 222, 250)
NOTE_BG = rgb(232, 224, 210)
WHITE = rgb(255, 255, 255)


# ----------------------------------------------------------------------
# Schriften suchen
# ----------------------------------------------------------------------
FONT_DIRS = ["C:/Windows/Fonts", os.path.expanduser("~/AppData/Local/Microsoft/Windows/Fonts"),
             "/usr/share/fonts", "/usr/local/share/fonts", os.path.expanduser("~/.local/share/fonts"),
             os.path.expanduser("~/.fonts"), "/Library/Fonts", "/System/Library/Fonts"]

# Je Schriftart mehrere Kandidaten: (normal, fett, kursiv). Der erste vollständige gewinnt.
FONT_CANDIDATES = {
    "Sans": [("segoeui.ttf", "segoeuib.ttf", "segoeuii.ttf"),
             ("NotoSans-Regular.ttf", "NotoSans-Bold.ttf", "NotoSans-Italic.ttf"),
             ("DejaVuSans.ttf", "DejaVuSans-Bold.ttf", "DejaVuSans-Oblique.ttf")],
    "Serif": [("georgia.ttf", "georgiab.ttf", "georgiai.ttf"),
              ("NotoSerif-Regular.ttf", "NotoSerif-Bold.ttf", "NotoSerif-Italic.ttf"),
              ("Caladea-Regular.ttf", "Caladea-Bold.ttf", "Caladea-Italic.ttf"),
              ("DejaVuSerif.ttf", "DejaVuSerif-Bold.ttf", "DejaVuSerif-Italic.ttf")],
    "Mono": [("consola.ttf", "consolab.ttf", "consolai.ttf"),
             ("NotoSansMono-Regular.ttf", "NotoSansMono-Bold.ttf", "NotoSansMono-Regular.ttf"),
             ("DejaVuSansMono.ttf", "DejaVuSansMono-Bold.ttf", "DejaVuSansMono-Oblique.ttf")],
}
BUILTIN = {"Sans": ("Helvetica", "Helvetica-Bold", "Helvetica-Oblique"),
           "Serif": ("Times-Roman", "Times-Bold", "Times-Italic"),
           "Mono": ("Courier", "Courier-Bold", "Courier-Oblique")}
FONTS = {}   # z. B. FONTS["Sans"] = ("S51Sans", "S51Sans-Bold", "S51Sans-Italic")


def _font_index():
    """Alle Schriftdateien der üblichen Ordner: Dateiname (klein) -> Pfad."""
    index = {}
    for folder in FONT_DIRS:
        for root, _dirs, files in os.walk(folder):
            for name in files:
                index.setdefault(name.lower(), os.path.join(root, name))
    return index


def register_fonts():
    index = _font_index()
    for family, candidates in FONT_CANDIDATES.items():
        FONTS[family] = BUILTIN[family]
        for files in candidates:
            paths = [index.get(name.lower()) for name in files]
            if not all(paths):
                continue
            names = (f"S51{family}", f"S51{family}-Bold", f"S51{family}-Italic")
            for name, path in zip(names, paths):
                pdfmetrics.registerFont(TTFont(name, path))
            registerFontFamily(names[0], normal=names[0], bold=names[1], italic=names[2],
                               boldItalic=names[1])
            FONTS[family] = names
            print(f"  Schrift {family}: {files[0]}")
            break
        else:
            print(f"  Schrift {family}: eingebaute PDF-Schrift {FONTS[family][0]}")
    _find_arrow_font()


ARROW = "&gt;"   # wird in register_fonts() durch einen echten Pfeil ersetzt, wenn möglich


def _find_arrow_font():
    """Nicht jede Schrift hat das Zeichen "→". Sucht eine registrierte, die es hat."""
    global ARROW
    for family in ("Sans", "Mono", "Serif"):
        name = FONTS[family][0]
        face = getattr(pdfmetrics.getFont(name), "face", None)
        if face is not None and ord("→") in face.charToGlyph:
            ARROW = f"<font name='{name}'>→</font>"
            return


def markup(text):
    """Ersetzt "→" durch die passende Schrift (siehe _find_arrow_font)."""
    return text.replace("→", ARROW)


def sans(bold=False):
    return FONTS["Sans"][1 if bold else 0]


def serif(bold=False, italic=False):
    return FONTS["Serif"][2 if italic else (1 if bold else 0)]


def mono(bold=False):
    return FONTS["Mono"][1 if bold else 0]


# ----------------------------------------------------------------------
# Absatz-Stile
# ----------------------------------------------------------------------
def make_styles():
    base = ParagraphStyle("body", fontName=sans(), fontSize=9.2, leading=13.4, textColor=INK,
                          spaceAfter=5)
    return {
        "body": base,
        "lead": ParagraphStyle("lead", base, fontSize=10.5, leading=15.5, spaceAfter=8),
        "small": ParagraphStyle("small", base, fontSize=7.8, leading=10.8, textColor=DIM),
        "caption": ParagraphStyle("caption", base, fontSize=7.2, leading=9.6, textColor=DIM,
                                  spaceAfter=0),
        "cell": ParagraphStyle("cell", base, fontSize=8.4, leading=11.6, spaceAfter=0),
        "box": ParagraphStyle("box", base, fontSize=8.4, leading=11.6, spaceAfter=3.5),
        "cell_b": ParagraphStyle("cell_b", base, fontName=sans(True), fontSize=8.4,
                                 leading=11.6, spaceAfter=0),
        "h2": ParagraphStyle("h2", base, fontName=sans(True), fontSize=11.5, leading=15,
                             spaceBefore=9, spaceAfter=3, keepWithNext=1),
        "box_title": ParagraphStyle("box_title", base, fontName=mono(True), fontSize=7.5,
                                    leading=10, spaceAfter=2, textColor=RED),
        "quote": ParagraphStyle("quote", base, fontName=serif(), fontSize=10.5, leading=15,
                                spaceAfter=0),
        "mail": ParagraphStyle("mail", base, fontName=mono(), fontSize=8, leading=11.5,
                               spaceAfter=0),
        "code": ParagraphStyle("code", base, fontName=mono(), fontSize=8.5, leading=12,
                               textColor=rgb(235, 230, 220), spaceAfter=0),
        "toc_num": ParagraphStyle("toc_num", base, fontName=mono(True), fontSize=8.5,
                                  textColor=RED, spaceAfter=0),
        "label": ParagraphStyle("label", base, fontName=mono(True), fontSize=7.5, leading=10,
                                textColor=WHITE, spaceAfter=0),
        "num": ParagraphStyle("num", base, fontName=sans(True), fontSize=11, leading=13,
                              textColor=WHITE, alignment=1, spaceAfter=0),
    }


# ----------------------------------------------------------------------
# Eigene Bausteine (Flowables)
# ----------------------------------------------------------------------
class Heading(Flowable):
    """Akten-Überschrift: kleine rote Kennung ("AKTE 01"), großer Titel, rote Linie.
    Optional ein schräger Stempel rechts daneben."""

    def __init__(self, kicker, title, stamp=None):
        super().__init__()
        self.kicker, self.title, self.stamp = kicker, title, stamp
        self.keepWithNext = True

    def wrap(self, avail_w, avail_h):
        self.width = avail_w
        return avail_w, 50

    def draw(self):
        c = self.canv
        c.setFillColor(RED)
        c.setFont(mono(True), 7.5)
        c.drawString(0, 40, self.kicker.upper())
        c.setFillColor(INK)
        c.setFont(sans(True), 20)
        c.drawString(0, 16, self.title)
        c.setStrokeColor(LINE)
        c.setLineWidth(0.6)
        c.line(0, 6, self.width, 6)
        c.setStrokeColor(RED)
        c.setLineWidth(2.2)
        c.line(0, 6, 60, 6)
        if self.stamp:
            c.saveState()
            c.translate(self.width - 70, 28)
            c.rotate(9)
            c.setStrokeColor(RED)
            c.setFillColor(RED)
            c.setLineWidth(1.6)
            text_w = stringWidth(self.stamp, mono(True), 11)
            c.roundRect(-text_w / 2 - 8, -9, text_w + 16, 22, 3)
            c.setFont(mono(True), 11)
            c.drawCentredString(0, -2, self.stamp)
            c.restoreState()


class Keys(Flowable):
    """Eine oder mehrere Tasten als dunkle Tastenkappen."""

    def __init__(self, labels):
        super().__init__()
        self.labels = labels

    def wrap(self, avail_w, avail_h):
        return avail_w, 15

    def draw(self):
        c = self.canv
        x = 0
        for label in self.labels:
            width = stringWidth(label, mono(True), 7) + 10
            c.setFillColor(DARK)
            c.roundRect(x, 0, width, 14, 2.5, stroke=0, fill=1)
            c.setFillColor(WHITE)
            c.setFont(mono(True), 7)
            c.drawCentredString(x + width / 2, 4.3, label)
            x += width + 4


class Square(Flowable):
    """Kleines rotes Quadrat als Aufzählungszeichen."""

    def __init__(self, color=RED):
        super().__init__()
        self.color = color

    def wrap(self, avail_w, avail_h):
        return 8, 10

    def draw(self):
        self.canv.setFillColor(self.color)
        self.canv.rect(0, 2.6, 5, 5, stroke=0, fill=1)


# ----------------------------------------------------------------------
# Hilfsfunktionen für wiederkehrende Elemente
# ----------------------------------------------------------------------
class Builder:
    """Sammelt die Elemente der Anleitung (story) und bietet Kurzbefehle."""

    def __init__(self):
        self.st = make_styles()
        self.story = []

    def add(self, *items):
        self.story.extend(items)

    def p(self, text, style="body"):
        self.add(Paragraph(markup(text), self.st[style]))

    def h2(self, text):
        self.p(text, "h2")

    def akte(self, number, title, stamp=None, new_page=False, need=230):
        """Neue Akte. new_page=True: immer auf neuer Seite, sonst nur, wenn weniger als
        need Punkte Platz übrig sind."""
        if new_page:
            self.add(PageBreak())
        else:
            self.add(CondPageBreak(need))
        self.add(Spacer(1, 4), Heading(f"Akte {number:02d}", title, stamp), Spacer(1, 8))

    def image(self, name, width):
        path = os.path.join(IMG, name + ".png")
        img_w, img_h = ImageReader(path).getSize()
        return Image(path, width, width * img_h / img_w)

    def figure(self, name, width, caption=None):
        """Bild mit dünnem Rahmen und optionaler Bildunterschrift."""
        cells = [[self.image(name, width)]]
        if caption:
            cells.append([Paragraph(caption, self.st["caption"])])
        table = Table(cells, colWidths=[width])
        table.setStyle(TableStyle([
            ("BOX", (0, 0), (0, 0), 0.8, DARK),
            ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0),
            ("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, 0), 0),
            ("TOPPADDING", (0, 1), (-1, -1), 3),
        ]))
        return table

    def two_figures(self, left, right):
        """Zwei Bilder nebeneinander: left/right = (bildname, unterschrift)."""
        width = (TEXT_W - 14) / 2
        table = Table([[self.figure(left[0], width, left[1]),
                        self.figure(right[0], width, right[1])]],
                      colWidths=[width + 14, width])
        table.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ]))
        self.add(table)

    def box(self, content, background, bar, title=None, title_color=RED):
        """Farbiger Kasten mit Balken links (Hinweis, Tipp, Spoiler, Zitat ...)."""
        flowables = []
        if title:
            style = ParagraphStyle("t", self.st["box_title"], textColor=title_color)
            flowables.append(Paragraph(title, style))
        for item in content:
            flowables.append(Paragraph(markup(item), self.st["box"])
                             if isinstance(item, str) else item)
        table = Table([[flowables]], colWidths=[TEXT_W])
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), background),
            ("LINEBEFORE", (0, 0), (0, -1), 3, bar),
            ("LEFTPADDING", (0, 0), (-1, -1), 11), ("RIGHTPADDING", (0, 0), (-1, -1), 11),
            ("TOPPADDING", (0, 0), (-1, -1), 8), ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
        ]))
        self.add(Spacer(1, 4), table, Spacer(1, 8))

    def rows(self, rows, col_widths, first_bold=True, valign="TOP", extra=()):
        """Tabelle ohne Rahmen, nur feine Linien zwischen den Zeilen."""
        cells = []
        for row in rows:
            line = []
            for i, cell in enumerate(row):
                if isinstance(cell, str):
                    style = "cell_b" if (i == 0 and first_bold) else "cell"
                    cell = Paragraph(markup(cell), self.st[style])
                line.append(cell)
            cells.append(line)
        table = Table(cells, colWidths=col_widths)
        table.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), valign),
            ("LINEBELOW", (0, 0), (-1, -1), 0.5, LINE),
            ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            *extra,
        ]))
        return table

    def bullets(self, items, color=RED):
        cells = [[Square(color), Paragraph(text, self.st["cell"])] for text in items]
        table = Table(cells, colWidths=[12, TEXT_W - 12])
        table.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0),
            ("TOPPADDING", (0, 0), (-1, -1), 1.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 1.5),
        ]))
        self.add(table, Spacer(1, 6))

    def level_card(self, number, title, subtitle, image, text):
        """Eine Ebene: rote Marke, Titel, Bild links, Text rechts."""
        header = Table([[Paragraph(f"EBENE {number}", self.st["label"]),
                         Paragraph(f"<b>{title}</b>  <font color='#6e6469'>{subtitle}</font>",
                                   self.st["cell"])]],
                       colWidths=[52, TEXT_W - 52])
        header.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (0, 0), RED),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (0, 0), 7), ("LEFTPADDING", (1, 0), (1, 0), 9),
            ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        width = 172
        body = Table([[self.figure(image, width), Paragraph(text, self.st["cell"])]],
                     colWidths=[width + 14, TEXT_W - width - 14])
        body.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
        ]))
        self.add(KeepTogether([header, body, Spacer(1, 12)]))


# ----------------------------------------------------------------------
# Seiten: Kopf- und Fußzeile, Titelseite
# ----------------------------------------------------------------------
def draw_page(c, doc):
    """Hintergrund, Kopfleiste ("VERTRAULICH") und Fußzeile jeder Inhaltsseite."""
    c.saveState()
    c.setFillColor(PAPER)
    c.rect(0, 0, PAGE_W, PAGE_H, stroke=0, fill=1)
    c.setFillColor(DARK)
    c.rect(0, PAGE_H - 26, PAGE_W, 26, stroke=0, fill=1)
    c.setFillColor(RED)
    c.rect(0, PAGE_H - 26, 12, 26, stroke=0, fill=1)
    c.setFont(mono(True), 7)
    c.setFillColor(rgb(225, 215, 205))
    c.drawString(MARGIN_X, PAGE_H - 16, "SECTOR 51   //   SPIELANLEITUNG")
    c.setFillColor(RED)
    c.drawRightString(PAGE_W - MARGIN_X, PAGE_H - 16, "VERTRAULICH")
    c.setFont(sans(), 6.8)
    c.setFillColor(DIM)
    c.drawString(MARGIN_X, 28, "Alle Ereignisse und Personen im Spiel sind frei erfunden.")
    c.drawRightString(PAGE_W - MARGIN_X, 28, f"Seite {doc.page}")
    c.restoreState()


def draw_cover(c, doc):
    """Titelseite: dunkel, Logo, Untertitel, großes Bild aus dem Spiel."""
    c.saveState()
    c.setFillColor(DARK)
    c.rect(0, 0, PAGE_W, PAGE_H, stroke=0, fill=1)
    logo = ImageReader(os.path.join(IMG, "logo.png"))
    logo_w = 400
    logo_h = logo_w * logo.getSize()[1] / logo.getSize()[0]
    c.drawImage(logo, (PAGE_W - logo_w) / 2, PAGE_H - 150, logo_w, logo_h, mask="auto")
    c.setFillColor(rgb(235, 228, 218))
    c.setFont(mono(True), 9)
    c.drawCentredString(PAGE_W / 2, PAGE_H - 200, "SPIELANLEITUNG  &  HINTERGRUNDGESCHICHTE")
    c.setFillColor(rgb(170, 160, 165))
    c.setFont(serif(italic=True), 12)
    c.drawCentredString(PAGE_W / 2, PAGE_H - 221, "Die Wahrheit liegt unter der Erde.")

    shot = ImageReader(os.path.join(IMG, "cover.png"))
    shot_w = PAGE_W - 2 * 40
    shot_h = shot_w * shot.getSize()[1] / shot.getSize()[0]
    shot_y = PAGE_H - 262 - shot_h
    c.drawImage(shot, 40, shot_y, shot_w, shot_h)
    c.setStrokeColor(rgb(60, 45, 60))
    c.setLineWidth(1)
    c.rect(40, shot_y, shot_w, shot_h)

    c.setFillColor(RED)
    c.setFont(mono(True), 8)
    c.drawCentredString(PAGE_W / 2, shot_y - 34,
                        "NEU:  GEHEIMAKTEN  ·  VIER ENDEN  ·  WACHEN  ·  LEITERN  ·  REKORDE")
    c.setFillColor(rgb(120, 110, 115))
    c.setFont(sans(), 7.5)
    c.drawCentredString(PAGE_W / 2, 60, "Ein 2D-Escape-Room-Spiel in Pixel-Art  ·  "
                                        "Schulprojekt zum Thema Verschwörungstheorien")
    c.setFillColor(RED)
    c.rect(0, 0, PAGE_W, 6, stroke=0, fill=1)
    c.restoreState()


# ----------------------------------------------------------------------
# Inhalt
# ----------------------------------------------------------------------
TOC = [
    ("01", "Die Geschichte", "Was 1947 wirklich geschah - und warum es niemand merkt"),
    ("02", "Wer du bist", "Ein Podcaster mit Taschenlampe und zu viel Mut"),
    ("03", "Steuerung &amp; Start", "Tasten, Installation und erster Start"),
    ("04", "So funktioniert das Spiel", "Bildschirm, Rätsel, Klettern, Wachen, Ereignisse"),
    ("05", "Geheimakten, Enden &amp; Rekorde", "Zwölf Akten, vier Enden, eine Bestzeit"),
    ("06", "Die Ebenen", "Vier Ebenen bis nach Sektor 51"),
    ("07", "Tipps &amp; Lösungen", "Hilfe für Festgefahrene (mit Spoiler-Warnung)"),
    ("08", "Was ist dran?", "Die echten Fakten hinter der Verschwörungstheorie"),
]


def build_story(b):
    st = b.st
    # Die Titelseite zeichnet draw_cover() komplett, hier nur Platzhalter + Seitenwechsel
    b.add(Spacer(1, 1), NextPageTemplate("page"), PageBreak())

    # --- Willkommen ----------------------------------------------------
    b.add(Spacer(1, 4), Heading("Willkommen", "Bevor du den Zaun überwindest"), Spacer(1, 8))
    b.p("In <b>Sector 51</b> schleichst du dich nachts in die berühmteste Militärbasis der Welt: "
        "die Area 51 in der Wüste von Nevada. Etage für Etage arbeitest du dich tiefer in die "
        "Anlage vor. Auf jeder Ebene blockiert etwas den Weg nach unten: ein verschlossenes Tor, "
        "ein kaputter Aufzug, ein Stromausfall. Um weiterzukommen, untersuchst du deine Umgebung, "
        "sammelst Gegenstände, kombinierst sie und knackst Rätsel. Dabei weichst du Wachen aus, "
        "kletterst über Dächer und findest heraus, wer hier wirklich das Sagen hat.", "lead")
    b.p("Diese Anleitung erzählt dir die Hintergrundgeschichte, erklärt die Steuerung und alle "
        "Spielelemente und gibt dir Tipps, falls du feststeckst. Am Ende erfährst du, was an den "
        "Gerüchten über die Area 51 wirklich dran ist.")
    b.h2("Inhalt")
    b.add(b.rows([(Paragraph(n, st["toc_num"]), f"<b>{t}</b>", Paragraph(d, st["small"]))
                  for n, t, d in TOC],
                 [34, 170, TEXT_W - 204], first_bold=False, valign="MIDDLE"))
    b.box(["<b>Wichtig:</b> Sector 51 ist ein Spiel. Die Geschichte nutzt eine bekannte "
           "Verschwörungstheorie als Spielwelt, sie ist <b>keine Tatsachenbehauptung</b>. Der Ton "
           "ist bewusst augenzwinkernd. Was historisch belegt ist, steht in Akte 08 und in den "
           "zwölf Geheimakten im Spiel."], HINT_BG, RED, "HINWEIS")
    b.p("<b>Sector 51</b> ist ein Schulprojekt (Fachinformatik, 3. Lehrjahr) zum "
        "Unterrichtsthema Verschwörungstheorien. Programmiert in Python mit pygame und numpy. "
        "Alle Grafiken, die Pixel-Schrift, Licht, Effekte und sämtliche Geräusche erzeugt das "
        "Programm selbst. Es gibt keine fremden Bild- oder Audiodateien.", "small")

    # --- Akte 01: Geschichte -------------------------------------------
    b.akte(1, "Die Geschichte", stamp="STRENG GEHEIM", new_page=True)
    b.h2("Was die Welt glaubt")
    b.p("Juli 1947, Roswell, New Mexico. Ein Rancher findet seltsame Trümmer auf seinem Land. "
        "Der nahe Militärflugplatz verkündet stolz, man habe eine „fliegende Scheibe“ geborgen. "
        "Einen Tag später kommt die Korrektur: Es war nur ein Wetterballon. Die Welt zuckt mit "
        "den Schultern und vergisst die Sache.")
    b.h2("Was wirklich geschah")
    b.p("Es war kein Absturz. <b>Es war eine Landung.</b> Die Besucher kamen nicht, um zu "
        "kämpfen. Sie boten einen Handel an: ihre Technologie gegen einen Ort zum Bleiben. Eine "
        "kleine, geheime Gruppe mit dem Decknamen <b>MAJESTIC 12</b> schlug ein. Die „Gäste“, wie "
        "sie in den Akten heißen, zogen tief unter die Wüste Nevadas. Dort entstand eine Anlage, "
        "die es offiziell nie gab: die Area 51. Ihre tiefste Ebene trägt den Namen "
        "<b>Sektor 51</b>.")
    b.p("Was als Handel begann, wurde eine Übernahme. Es gab keinen Krieg und keine Raumschiffe "
        "über New York. Es gab nur <b>ein Signal</b>: ein leises Summen aus Sektor 51, erst über "
        "Radiomasten, dann über Satelliten, heute über jedes Handy. Es macht die Menschen ruhig, "
        "zufrieden und ein bisschen unkritisch. Alle Nachrichten klingen gleich. Alle Politiker "
        "lächeln gleich.")
    b.box([Paragraph("Seit Jahrzehnten wird die Erde regiert, nur nicht von Menschen. Die Aliens "
                     "haben die Erde längst erobert. Ganz still. Und niemand hat es gemerkt. "
                     "Fast niemand.", st["quote"])], ALIEN_BG, ALIEN)
    b.h2("Die Mail")
    b.p("Eines Nachts landet eine Mail ohne Absender im Postfach deines Podcasts:")
    mail = ("<font color='#8a8088'>Von: ????@????.???<br/>An: die-wahrheit-ist-da-draussen"
            "</font><br/><br/>Sie sind längst hier. Sie haben die Erde schon vor Jahrzehnten<br/>"
            "übernommen - ganz leise.<br/><br/>Das Signal kommt aus Sektor 51. Ganz unten.<br/>"
            "Schalte es ab, und alle wachen auf.<br/><br/>Du bist der Einzige, der zuhört."
            "<br/><br/>- Z.")
    table = Table([[Paragraph(mail, st["mail"])]], colWidths=[TEXT_W - 60])
    table.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), WHITE),
                               ("BOX", (0, 0), (-1, -1), 0.6, LINE),
                               ("LEFTPADDING", (0, 0), (-1, -1), 14),
                               ("TOPPADDING", (0, 0), (-1, -1), 12),
                               ("BOTTOMPADDING", (0, 0), (-1, -1), 12)]))
    table.hAlign = "CENTER"
    b.add(Spacer(1, 3), table, Spacer(1, 10))
    b.p("Wer ist „Z.“? Das wirst du unterwegs herausfinden. Fest steht dein Auftrag: <b>In die "
        "Anlage eindringen, Ebene für Ebene nach unten vorstoßen, Beweise sammeln und in "
        "Sektor 51 das Signal abschalten.</b> Heute Nacht.")

    # --- Akte 02: Wer du bist ------------------------------------------
    b.akte(2, "Wer du bist", new_page=True)
    intro = [Paragraph(text, st["body"]) for text in (
        "Du bist der Kopf hinter <b>„Die Wahrheit ist da draußen“</b>, einem kleinen Podcast über "
        "Verschwörungen, UFOs und Männer in schwarzen Anzügen. 51 Folgen, ein paar hundert treue "
        "Hörer, davon vermutlich einige Bots.",
        "Deine Ausrüstung: ein Kapuzenpullover, Kopfhörer, ein Aufnahmegerät, ein Handy und eine "
        "Taschenlampe. Das reicht, findest du. Zum Glück leuchtet die Taschenlampe immer in die "
        "Richtung, in die du schaust, denn in der Anlage ist es <b>sehr</b> dunkel.",
        "Du bist kein Soldat und kein Held. Du kannst nicht kämpfen, aber du kannst genau "
        "hinsehen, kombinieren, klettern und dich im richtigen Moment verstecken. Deine trockenen "
        "Kommentare gibt es gratis dazu.")]
    player = Table([[b.image("player", 64), intro]], colWidths=[92, TEXT_W - 92])
    player.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"),
                                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                                ("TOPPADDING", (0, 0), (0, 0), 4)]))
    b.add(player)
    b.h2("Wem du begegnest")
    b.add(b.rows([
        ("Z.", "Hat dir die Mail geschickt und meldet sich unterwegs per Handy. Z. hilft dir, "
               "verrät aber nie alles auf einmal. Warum eigentlich?"),
        ("Direktor Hollis", "Leitet die Basis und spricht über die Lautsprecher zu seinen Leuten. "
                            "Er klingt freundlich. Sehr freundlich. Immer."),
        ("Wachen &amp; Drohnen", "Drehen mit Taschenlampen und Scheinwerfern ihre Runden. "
                                 "Kämpfen kannst du nicht, also gilt: nicht gesehen werden."),
    ], [110, TEXT_W - 110]))

    # --- Akte 03: Steuerung --------------------------------------------
    b.akte(3, "Steuerung & Start")
    keys = [
        (["A", "D"], "Laufen nach links / rechts (die Pfeiltasten gehen auch)"),
        (["Leertaste"], "Springen. Kurz tippen ergibt einen kleinen Sprung, gedrückt halten einen "
                        "hohen. W und Pfeil nach oben springen ebenfalls, außer an einer Leiter."),
        (["W", "S"], "<b>Neu:</b> An einer Leiter hoch- und runterklettern (auch mit den "
                     "Pfeiltasten). Leertaste springt ab, A/D lässt los."),
        (["E"], "Untersuchen, Benutzen, Aufheben, Dialog weiterblättern"),
        (["I"], "Inventar öffnen und schließen, dort Gegenstände kombinieren"),
        (["J"], "Journal: alle Hinweise und deine Geheimakten (Links/Rechts wechselt den Reiter)"),
        (["M"], "Ton aus und wieder an (überall im Spiel)"),
        (["ESC"], "Pause-Menü (Weiter, Speichern, Lautstärke, Steuerung, Hauptmenü) / zurück"),
        (["F11"], "Vollbild ein und aus"),
    ]
    b.add(b.rows([(Keys(k), text) for k, text in keys], [110, TEXT_W - 110], valign="MIDDLE"))
    b.h2("In Rätseln und Menüs")
    b.p("Mit den Pfeiltasten (oder W/A/S/D) wählst du aus, mit <b>E</b> oder <b>Enter</b> "
        "bestätigst du. Bei Zahlenschlössern kannst du die Ziffern auch direkt eintippen. Mit "
        "<b>ESC</b> verlässt du ein Rätsel jederzeit und kannst später weitermachen.")
    b.h2("Spiel starten")
    b.p("<b>Im Browser</b> (ohne Installation): <font name='%s'>razip5.github.io/sector-51</font> "
        "öffnen, kurz warten, einmal ins Bild klicken. Der Spielstand bleibt im Browser "
        "gespeichert." % mono())
    b.p("<b>Am PC</b> brauchst du Python 3.11 oder neuer (dazu werden pygame und numpy "
        "installiert). Öffne im Projektordner ein Terminal und gib ein:")
    code = Table([[Paragraph("pip install -r requirements.txt<br/>python main.py", st["code"])]],
                 colWidths=[TEXT_W])
    code.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), DARK),
                              ("LEFTPADDING", (0, 0), (-1, -1), 12),
                              ("TOPPADDING", (0, 0), (-1, -1), 9),
                              ("BOTTOMPADDING", (0, 0), (-1, -1), 10)]))
    b.add(code, Spacer(1, 8))
    b.p("Im Hauptmenü wählst du <b>Neues Spiel</b>. Nach dem Intro beginnt Ebene 1. Hast du "
        "schon einmal gespielt, erscheint zusätzlich <b>Fortsetzen</b>, und sobald du Ebene 2 "
        "erreicht hast, auch <b>Level wählen</b> (siehe Akte 05).")

    # --- Akte 04: So funktioniert das Spiel ----------------------------
    b.akte(4, "So funktioniert das Spiel", need=330)
    hud = b.figure("hud", 330)
    hud.hAlign = "CENTER"
    b.add(hud, Spacer(1, 10))
    legend = [
        ("Ziel", "Oben links steht immer, was als Nächstes zu tun ist. Bei Aufgaben mit mehreren "
                 "Teilen siehst du den Fortschritt, z. B. (2/3)."),
        ("Interaktion", "Stehst du nah genug an etwas Benutzbarem, erscheint [E] und der Name. "
                        "Drück E zum Untersuchen."),
        ("Gegenstände", "Unten rechts siehst du, was du bei dir trägst. Mit I öffnest du das "
                        "Inventar."),
        ("Journal", "Unten links zeigt das Notizbuch, wie viele Hinweise du schon gesammelt hast. "
                    "Mit J schlägst du es auf."),
        ("Geheimakten", "<b>Neu:</b> Darüber zählt der Ordner, wie viele der 12 Geheimakten du "
                        "gefunden hast."),
    ]
    b.add(b.rows([(Paragraph(str(i + 1), st["num"]), f"<b>{name}</b>", text)
                  for i, (name, text) in enumerate(legend)],
                 [24, 78, TEXT_W - 102], first_bold=False, valign="MIDDLE",
                 extra=[("BACKGROUND", (0, 0), (0, -1), RED),
                        ("LINEBELOW", (0, 0), (0, -1), 1.5, PAPER)]))
    b.h2("Untersuchen und Lesen")
    b.p("Fast alles lässt sich untersuchen: Schilder, Zettel, Zeitungen, Steine, Kisten. Viele "
        "Hinweise stehen in <b>Dokumenten</b>, die sich wie ein Blatt Papier öffnen. "
        "<b>Lies alles genau.</b> Codes, Zahlen und Merkregeln verstecken sich oft in Nebensätzen. "
        "Schwarze Balken in Akten sind geschwärzte Stellen. Lange Dokumente blätterst du mit "
        "Hoch/Runter weiter.")
    b.h2("Inventar, Kombinieren und Journal")
    b.two_figures(("inventory", "Inventar (I): Wähle ein Item mit E, dann ein zweites. Passen sie "
                                "zusammen, entsteht etwas Neues."),
                  ("journal", "Journal (J): Jeder gefundene Hinweis wird automatisch notiert. "
                              "Links/Rechts wechselt zu den Geheimakten."))
    b.p("Manche Gegenstände nützen erst, wenn du sie <b>kombinierst</b>. Öffne dazu mit I das "
        "Inventar, markiere den ersten Gegenstand mit E und wähle dann den zweiten. Benutzt wird "
        "ein Gegenstand automatisch, wenn du das passende Objekt untersuchst. Mit dem Schlüssel in "
        "der Tasche öffnet E an der Tür also einfach die Tür.")
    b.p("Hinweise schreibst du dir nicht selbst auf: Jedes wichtige Dokument landet automatisch "
        "im <b>Journal</b>. So kannst du auch nach langem Erkunden noch nachlesen, welche Zahl auf "
        "welchem Zettel stand.")
    b.h2("Rätsel")
    b.two_figures(("puzzle_wires", "Kabel verbinden (Ebene 3): Kabel wählen, dann die passende "
                                   "Klemme. Falsch = Kurzschluss."),
                  ("puzzle_glyphs", "Glyphen-Konsole (Ebene 4): Die richtige Folge fremder "
                                    "Zeichen eingeben."))
    b.p("Rätsel öffnen sich in einer eigenen Ansicht: Zahlenschlösser, ein Funkgerät, "
        "Kabelverbindungen und Alien-Glyphen. <b>Jedes Rätsel ist fair:</b> Alle Informationen "
        "findest du auf derselben Ebene, aber <b>nie direkt neben dem Rätsel</b>. Oft musst du "
        "zwei Hinweise aus verschiedenen Räumen verknüpfen, zum Beispiel ein Datum aus einer "
        "Zeitung mit einer Regel aus einer Dienstanweisung. Raten ist nie nötig.")

    b.h2("Klettern und Schieben")
    b.two_figures(("ladder", "Leitern (in Sektor 51: Ranken) führen auf Dächer, Laufstege und "
                             "Vorsprünge."),
                  ("crate", "Schwere Kisten schiebst du, indem du dagegen läufst. Dann kannst "
                            "du draufspringen."))
    b.p("Stell dich vor eine Leiter und drück <b>W</b> oder Pfeil hoch. Mit W/S kletterst du, "
        "mit der <b>Leertaste</b> springst du ab, mit A/D lässt du los. Oben auf einer Leiter "
        "kannst du stehen. Manche Wände sind zu hoch zum Springen: Dann steht meistens irgendwo "
        "eine <b>Schiebekiste</b>, die du als Treppe benutzen kannst. Fällt eine Kiste in eine "
        "Grube oder wirst du erwischt, steht sie wieder an ihrem alten Platz.")

    b.h2("Gefahren und Checkpoints")
    b.p("Die Anlage wird bewacht: <b>Suchscheinwerfer</b> und Kameras schwenken über das "
        "Gelände, <b>Laserschranken</b> schalten sich im Takt ein und aus, und in Schächten "
        "gähnen Abgründe. Dazu kommen <b>Wachen</b>, die mit der Taschenlampe ihre Runden drehen, "
        "und <b>Drohnen</b>, die von oben den Boden absuchen.")
    b.two_figures(("guard", "Eine Wache auf ihrer Runde. Hinter den Kisten bist du sicher."),
                  ("drone", "Drohnen leuchten nach unten. Warte hinter einer Deckung, bis sie "
                            "über dich hinweg ist, dann lauf weiter."))
    b.p("Gerätst du in einen Lichtkegel, erscheint ein <b>„!“</b> über der Wache, und einen "
        "Wimpernschlag später bist du erwischt. Wachen bleiben am Ende ihrer Runde stehen und "
        "schauen sich um, manche drehen sich sogar noch einmal um. Nach einem Alarm laufen sie "
        "schneller.")
    b.p("Wirst du erwischt, verlierst du nichts. Du landest nur wieder am letzten "
        "<b>Checkpoint</b>, einer kleinen Funkbake, die grün leuchtet, sobald du sie berührst. "
        "Gegenstände und gelöste Rätsel bleiben erhalten, und zwei Sekunden lang entdeckt dich "
        "niemand. <b>Es gibt kein Game Over.</b> Wie oft du erwischt wurdest, zählt das Spiel "
        "trotzdem mit.")
    b.box(["<b>Verstecken:</b> Stell dich ganz hinter einen großen Felsen oder einen "
           "Kistenstapel. Solange du komplett dahinter stehst, sieht dich kein Licht.",
           "<b>Wachen:</b> Warte, bis eine Wache dir den Rücken zudreht, und lauf hinter ihr "
           "vorbei. Am Ende ihrer Runde dreht sie um.",
           "<b>Laser:</b> Kurz bevor sich ein Laser einschaltet, blinkt er gestrichelt. Beobachte "
           "den Takt, bevor du losläufst."], HINT_BG, RED, "TIPP")

    b.h2("Story-Ereignisse")
    b.two_figures(("call", "Dein Handy klingelt: Z. meldet sich mit Neuigkeiten."),
                  ("alarm", "Alarm! Rotes Licht, Durchsagen, und die Wachen werden schneller."))
    b.p("Die Basis lebt. Unterwegs klingelt dein Handy, <b>Direktor Hollis</b> spricht über die "
        "Lautsprecher, das Licht fällt aus, der Boden bebt oder etwas huscht durch die "
        "Dunkelheit. Solche Ereignisse laufen von selbst ab. Du musst nichts tun, außer gut "
        "zuzuhören. Manchmal erfährst du dabei Dinge, die in keinem Dokument stehen.")
    b.h2("Ton")
    b.p("Jede Ebene hat ihre eigene Geräuschkulisse, vom Wind und Regen in der Wüste über "
        "brummende Maschinen bis zum pulsierenden Herzschlag ganz unten. Mit <b>M</b> schaltest "
        "du den Ton aus und wieder an. Im Pause-Menü stellst du <b>Musik/Ambient</b> und "
        "<b>Effekte</b> getrennt mit Links/Rechts ein. Die Einstellung wird gespeichert.")
    b.h2("Speichern")
    b.p("Das Spiel speichert <b>automatisch</b> an jedem Checkpoint und beim Wechsel in die "
        "nächste Ebene. Im Pause-Menü (ESC) kannst du auch selbst speichern. Dort siehst du "
        "außerdem deine Spielzeit, wie oft du erwischt wurdest und wie viele Akten du hast. "
        "Über <b>Fortsetzen</b> im Hauptmenü geht es dort weiter, wo du aufgehört hast.")

    # --- Akte 05: Geheimakten, Enden, Rekorde --------------------------
    b.akte(5, "Geheimakten, Enden & Rekorde", need=300)
    b.p("Der Weg nach unten ist nur die halbe Geschichte. Wer genauer hinsieht, findet "
        "Beweise, erlebt ein anderes Ende und kann sich mit sich selbst messen.", "lead")
    b.h2("Die zwölf Geheimakten")
    b.two_figures(("secret_ingame", "Leuchtender Ordner: eine Geheimakte. E drücken zum Lesen."),
                  ("secret_doc", "Jede Akte trennt sauber: BEHAUPTUNG und FAKT."))
    b.p("In der Anlage liegen <b>12 Geheimakten</b>, drei auf jeder Ebene. Für den Weg nach "
        "unten brauchst du sie nicht, aber sie lohnen sich. Akten sind leuchtende Ordner, oft "
        "oben auf Dächern und Laufstegen, manchmal aber auch mitten im Lichtkegel eines "
        "Scheinwerfers.")
    b.p("Jede Akte nimmt sich eine <b>echte Verschwörungstheorie</b> vor: Roswell, Hangar 18, "
        "Majestic 12, Bob Lazar, das Wow!-Signal, die Mondlandung und mehr. Zuerst steht da, "
        "was behauptet wird, dann, was <b>tatsächlich belegt</b> ist. Gefundene Akten liegen im "
        "Journal unter dem Reiter <b>Geheimakten</b> (Links/Rechts wechselt den Reiter, E "
        "öffnet eine Akte noch einmal). Fehlende stehen dort als „???“ mit der Ebene, auf der sie "
        "liegen.")
    b.h2("Vier Enden")
    b.two_figures(("choice", "Am Signal-Kern triffst du deine Entscheidung."),
                  ("stats", "Danach: Spielzeit, Erwischt, Akten und Bestzeit."))
    b.p("Ganz unten in Sektor 51 kommt der Moment der Wahrheit: Am Signal-Kern musst du dich "
        "<b>entscheiden</b>, und deine Wahl bestimmt, wie die Geschichte endet. Drei Enden "
        "stehen dir immer offen. <b>Das vierte erscheint nur, wenn du alle 12 Geheimakten "
        "gefunden hast</b>, und zwar im selben Spielstand. Wer noch nicht sicher ist, kann die "
        "Entscheidung mit ESC aufschieben und sich vorher noch einmal umsehen.")
    b.h2("Statistik und Bestzeit")
    b.p("Nach dem Ende wird die Akte geschlossen: Du siehst deine <b>Spielzeit</b> (Pausen "
        "zählen nicht mit), wie oft du <b>erwischt</b> wurdest, wie viele <b>Akten</b> du hast "
        "und wie viele der <b>vier Enden</b> du schon kennst. Die beste Zeit wird gespeichert und "
        "steht zusammen mit deinen Enden und den meisten gefundenen Akten im Hauptmenü.")
    b.h2("Level wählen")
    b.p("Sobald du Ebene 2 erreicht hast, erscheint im Hauptmenü <b>Level wählen</b>. Damit "
        "startest du jede bereits erreichte Ebene direkt, mit allem, was du aus den Ebenen davor "
        "brauchst. So kannst du eine Ebene üben oder schnell ein anderes Ende ansehen. Noch nicht "
        "erreichte Ebenen stehen als „???“ in der Liste.")
    b.box(["Level wählen beginnt einen <b>neuen Spielstand</b>: Dein bisheriger Fortschritt und "
           "deine gefundenen Akten im Spielstand sind dann weg (deine Rekorde bleiben). Solche "
           "Durchgänge zählen außerdem nicht für die Bestzeit."], HINT_BG, RED, "ACHTUNG")

    # --- Akte 06: Die Ebenen -------------------------------------------
    b.akte(6, "Die Ebenen", new_page=True)
    b.p("Je tiefer du kommst, desto künstlicher, kälter und fremdartiger wird die Anlage. Oben "
        "ist noch Wüstennacht, unten herrscht etwas, das nicht von dieser Welt ist.", "lead")
    b.level_card(1, "Außengelände", "Groom Lake, Nevada - Regennacht", "level1",
                 "Regen, Wind und ein Wachturm mit Suchscheinwerfer. Schleich von Deckung zu "
                 "Deckung, finde den Schlüssel fürs Wachhäuschen und bring den Torantrieb zum "
                 "Laufen. Den Torcode kennt nur, wer zwei Papiere zusammenbringt. Vor dem Zaun "
                 "dreht eine Wache ihre Runde, und Leitern führen aufs Dach und auf den Turm. "
                 "<b>Hindernis:</b> Tor verschlossen und ohne Strom.")
    b.level_card(2, "Hangar 18", "Oberirdische Basis", "level2",
                 "Stahlträger, kaltes Licht und ein „Wetterballon“ unter einer Plane, der lila "
                 "leuchtet. Der Lastenaufzug braucht <b>drei Ersatzteile</b>. Dafür knackst du "
                 "einen Spind, kletterst auf die Regale, flickst ein Kabel und funkst das Lager "
                 "an. Eine Wache bewacht die Halle, und über allem verläuft ein Laufsteg. "
                 "<b>Hindernis:</b> Aufzug defekt (0/3 Teile).")
    b.level_card(3, "Labor-Ebene", "Untergeschoss - Stromausfall", "level3",
                 "Nur Notlichter blinken rot, von der Decke tropft grüner Schleim, und eine "
                 "Kamera hat noch Strom. Der Notstrom-Generator muss verkabelt und mit einer "
                 "besonderen Brennstoffzelle gefüttert werden. Eine Drohne kontrolliert die "
                 "Gänge, und das Licht hält nicht, was es verspricht. "
                 "<b>Hindernis:</b> kein Strom für die Treppentür.")
    b.level_card(4, "Sektor 51", "Containment - ganz unten", "level4",
                 "Die Wände atmen. Sporen schweben, Kokons hängen in der Dunkelheit, das Licht "
                 "pulsiert wie ein Herzschlag. Ein fremder Wächter schwebt durch die Gänge. Hier "
                 "entsteht das Summen. Und hier wartet Z. "
                 "<b>Hindernis:</b> der Signal-Kern selbst.")

    # --- Akte 07: Tipps & Lösungen -------------------------------------
    b.akte(7, "Tipps & Lösungen", new_page=True)
    b.h2("Allgemeine Tipps")
    b.bullets([
        "Untersuche <b>alles</b>, auch Dinge, die nach Deko aussehen.",
        "Das Ziel oben links sagt dir immer, woran du gerade arbeitest.",
        "Kommt dir ein Gegenstand nutzlos vor, versuch ihn im Inventar zu <b>kombinieren</b>.",
        "Steckst du bei einem Rätsel fest, lies die Dokumente der Ebene noch einmal. Die Lösung "
        "steht immer irgendwo.",
        "Gefahren haben einen <b>Rhythmus</b>. Erst beobachten, dann laufen. Das gilt auch für "
        "Wachen und Drohnen.",
        "Kurz drücken = kleiner Sprung, lange drücken = hoher Sprung.",
        "Ein leuchtender Ordner, an den du nicht herankommst? Such in der Nähe eine "
        "<b>Leiter</b> oder eine <b>Kiste</b>.",
    ])
    b.h2("Hinweise pro Ebene (ohne Lösung)")
    for text in (
        "<b>Ebene 1:</b> Lies den Zettel am Pfosten und zähle unterwegs mit. Die Dienstanweisung "
        "verweist auf eine Zeitung, aber die liegt nicht im Wachhäuschen. Wo wirft man Zeitungen "
        "hin?",
        "<b>Ebene 2:</b> Das Schwarze Brett erklärt, wie Spindcodes gebildet werden, aber das "
        "Poster dazu hängt ganz woanders. Für das Funkgerät brauchst du drei Dinge: die Formel, "
        "die alte Frequenz und die Hangar-Nummer.",
        "<b>Ebene 3:</b> Das Büro am Anfang und das Archiv am Ende gehören zusammen. Ins Archiv "
        "kommst du nur mit Werkzeug aus Ebene 2. Farben und Symbole stehen auf verschiedenen "
        "Zetteln.",
        "<b>Ebene 4:</b> Z. braucht etwas Scharfes. Der Abschaltcode ist ein berühmtes Signal "
        "aus dem Jahr 1977, und die Glyphentafel übersetzt jedes Zeichen.",
        "<b>Geheimakten:</b> Schau nach oben. Viele liegen auf Dächern, Laufstegen und "
        "Vorsprüngen. Ein paar liegen frech mitten im Licht eines Scheinwerfers oder im Revier "
        "eines Wächters.",
    ):
        b.p(text)
    solution = [
        ("Ebene 1", "Schlüssel unter dem Stein beim <b>3. Kaktus</b> → Wachhaus → Jeep-Schlüssel "
                    "→ Hintertür → <b>Sicherung</b> aus dem Jeep → Sicherungskasten. Torcode = "
                    "Datum der Zeitung aus der Mülltonne (8. Juli) als TTMM: <b>0807</b>."),
        ("Ebene 2", "Spind Miller: <b>318</b> (3 Untertassen auf dem Poster + Hangar 18) → "
                    "Zahnrad und alte Frequenz 100,5. Funk: 100,5 + 18 = <b>118,5 MHz</b> → "
                    "Lagertür auf. Kabel + Isolierband kombinieren. Brecheisen im Lager → "
                    "<b>Kiste 7</b>."),
        ("Ebene 3", "Archiv mit dem Brecheisen öffnen. Schrank: Kalender (1. rot, 7. blau, "
                    "15. grün) in der Reihenfolge rot-grün-blau = <b>1157</b>. Kabel: Rot→Kreis, "
                    "Grün→Dreieck, Blau→Quadrat, Gelb→Kreuz. Dann Brennstoffzelle einsetzen."),
        ("Ebene 4", "Laserschneider aus dem Rucksack → Kokon aufschneiden → Kristall von Z. "
                    "Konsole: 6EQUJ5 = <b>Spirale, Auge, Dreizack, Welle, Haken, Stern</b>. "
                    "Dann am Kern entscheiden."),
    ]
    b.box(["Nur lesen, wenn du wirklich nicht weiterkommst!",
           b.rows(solution, [62, TEXT_W - 84])], ALIEN_BG, ALIEN, "SPOILER - KOMPLETTLÖSUNG",
          ALIEN)
    secrets = [
        ("Ebene 1", "Am Boden zwischen zwei Felsen, mitten im Bereich des Suchscheinwerfers · "
                    "auf dem Dach des Wachhäuschens (Leiter rechts am Haus) · oben auf dem "
                    "Wachturm (Leiter am Turm)."),
        ("Ebene 2", "Auf dem Laufsteg über dem Funkgerät (Leiter rechts daneben) · auf der "
                    "kleinen Plattform über dem Schacht mit den Lasern · auf dem hohen Block an "
                    "der Werkzeugwand im Lager (Kiste davorschieben)."),
        ("Ebene 3", "Auf dem Block ganz links neben dem Start (Kiste aus dem Büro "
                    "hinschieben) · am Boden unter der Kamera, zwischen zwei Deckungen · auf der "
                    "Galerie am Ende der Ebene (Leiter)."),
        ("Ebene 4", "Auf dem Vorsprung ganz links (an der Ranke hochklettern) · am Boden im "
                    "Revier des fremden Wächters · auf dem hohen Block hinter dem Kern (Kiste "
                    "davorschieben)."),
    ]
    b.box(["Alle 12 Akten im selben Spielstand schalten am Kern ein viertes Ende frei.",
           b.rows(secrets, [62, TEXT_W - 84])], ALIEN_BG, ALIEN,
          "SPOILER - FUNDORTE DER GEHEIMAKTEN", ALIEN)

    # --- Akte 08: Was ist dran? ----------------------------------------
    b.akte(8, "Was ist dran?", need=300)
    b.p("Sector 51 bedient sich bei echten Orten, Ereignissen und Gerüchten. Hier trennen wir "
        "<b>Spielwelt</b> und <b>Wirklichkeit</b>. Noch mehr davon steht in den zwölf "
        "Geheimakten im Spiel.", "lead")
    facts = [
        ("Area 51", "Gibt es wirklich. Die Air-Force-Basis am Groom Lake in Nevada testet seit "
                    "1955 geheime Flugzeuge, z. B. das Spionageflugzeug U-2. Erst 2013 bestätigte "
                    "die CIA in freigegebenen Dokumenten offiziell, dass es die Basis gibt. Viele "
                    "„UFO-Sichtungen“ der 1950er waren wahrscheinlich die extrem hoch fliegende "
                    "U-2."),
        ("Roswell 1947", "Wirklich passiert: Ein Rancher fand Trümmer, das Militär meldete am "
                         "8. Juli 1947 eine „fliegende Scheibe“ und sprach einen Tag später von "
                         "einem Wetterballon. 1994 erklärte die US Air Force: Es waren Reste von "
                         "<b>Project Mogul</b>, Ballons mit Mikrofonen, die sowjetische Atomtests "
                         "belauschen sollten. Gelogen wurde also tatsächlich, aber nicht über "
                         "Aliens."),
        ("Hangar 18", "Eine Legende: Dort soll das Roswell-Wrack gelagert worden sein, "
                      "allerdings auf der Wright-Patterson Air Force Base in Ohio, nicht in der "
                      "Area 51. Im Spiel haben wir den Hangar umgezogen."),
        ("Majestic 12", "1984 tauchten Papiere über eine geheime Expertengruppe „MJ-12“ auf, "
                        "die sich um Alien-Funde kümmern sollte. FBI und Air Force stuften die "
                        "Dokumente als Fälschung ein."),
        ("Project Blue Book", "Echt: Von 1952 bis 1969 untersuchte die US Air Force 12.618 "
                              "UFO-Meldungen. Die meisten ließen sich erklären (Flugzeuge, "
                              "Wetter, Himmelskörper). Für außerirdische Besucher fand man keinen "
                              "Beleg."),
        ("Bob Lazar &amp; „S-4“", "1989 behauptete Bob Lazar im Fernsehen, er habe in einer "
                                  "Anlage namens S-4 nahe der Area 51 an Alien-Raumschiffen "
                                  "gearbeitet, angetrieben von „Element 115“. Seine angegebenen "
                                  "Studienabschlüsse ließen sich nie belegen. Element 115 "
                                  "(Moscovium) wurde 2003 tatsächlich erzeugt, zerfällt aber in "
                                  "Sekundenbruchteilen und taugt nicht als Treibstoff."),
        ("Das Wow!-Signal", "Am 15. August 1977 fing das Radioteleskop „Big Ear“ in Ohio ein "
                            "starkes Signal auf. Der Astronom Jerry Ehman schrieb „Wow!“ neben "
                            "die Zeichenfolge 6EQUJ5. Das Signal wurde nie wieder empfangen. "
                            "Woher es kam, ist bis heute ungeklärt, ein Beweis für Aliens ist es "
                            "aber nicht."),
    ]
    b.add(b.rows(facts, [100, TEXT_W - 100]))
    # Schluss (Frage + Denkanstoß) bleibt zusammen auf einer Seite
    start = len(b.story)
    b.h2("Warum glauben so viele daran?")
    b.p("Wo ein Staat Dinge geheim hält, entstehen Lücken, und Lücken füllen Menschen gern mit "
        "Geschichten. Bei der Area 51 kommt dazu: Das Militär <b>hat</b> tatsächlich vertuscht "
        "(Project Mogul, Spionageflugzeuge). Das macht weitere Vertuschungen glaubwürdig.")
    b.box(["Typisch für Verschwörungstheorien sind drei Annahmen: <b>Nichts geschieht "
           "zufällig.</b> <b>Nichts ist, wie es scheint.</b> <b>Alles hängt zusammen.</b>",
           "Dazu kommt: Sie lassen sich kaum widerlegen. Fehlende Beweise gelten als Beweis für "
           "eine besonders gute Vertuschung. Genau das macht sie zu einer perfekten Spielwelt und "
           "zu einer schlechten Erklärung der Wirklichkeit.",
           "Im Spiel gibt es dafür sogar ein eigenes Ende: Wer alle Akten liest, lernt die "
           "wichtigste Frage überhaupt. <b>„Woher weißt du das?“</b>"],
          NOTE_BG, DARK, "DENKANSTOSS", INK)
    b.story[start:] = [KeepTogether(b.story[start:])]


def main():
    print("Erzeuge", OUTPUT)
    register_fonts()
    doc = BaseDocTemplate(OUTPUT, pagesize=A4, title="Sector 51 - Spielanleitung",
                          author="Sector 51", subject="Spielanleitung und Hintergrundgeschichte")
    content = Frame(MARGIN_X, 50, TEXT_W, PAGE_H - 50 - 46, id="content",
                    leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
    cover = Frame(0, 0, PAGE_W, PAGE_H, id="cover")
    doc.addPageTemplates([PageTemplate("cover", [cover], onPage=draw_cover),
                          PageTemplate("page", [content], onPage=draw_page)])
    builder = Builder()
    build_story(builder)
    doc.build(builder.story)
    print("Fertig.")


if __name__ == "__main__":
    main()
