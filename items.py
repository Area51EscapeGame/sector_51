"""
Gegenstände (Items) und Kombinations-Rezepte.

Jedes Item hat eine eindeutige ID (z. B. "fuse"). Im Inventar und im
Speicherstand werden nur diese IDs gespeichert. Name, Beschreibung und Icon
stehen hier zentral in ITEMS.
"""


class Item:
    """Beschreibt einen Gegenstand, den der Spieler einsammeln kann."""

    def __init__(self, item_id, name, description, icon):
        self.id = item_id
        self.name = name
        self.description = description
        self.icon = icon  # Name des Icons in assets_gen.make_item_icon()


# Alle Gegenstände des Spiels --------------------------------------------------
ITEMS = {
    # Level 1 – Außengelände
    "key_guardhouse": Item("key_guardhouse", "Wachhaus-Schlüssel",
                           "Ein kleiner Messingschlüssel. Am Anhänger steht 'WACHE 2'.", "key"),
    "jeep_key": Item("jeep_key", "Jeep-Schlüssel",
                     "Autoschlüssel mit einem kleinen grauen Alien als Anhänger. Sehr witzig.",
                     "jeep_key"),
    "fuse": Item("fuse", "Sicherung",
                 "Eine dicke 30-Ampere-Sicherung. Gehört bestimmt in etwas Großes.", "fuse"),
    # Level 2 – Hangar 18
    "gear": Item("gear", "Zahnrad",
                 "Ein schweres Zahnrad. Aufschrift: 'LIFT-GETRIEBE H18'.", "gear"),
    "cable_broken": Item("cable_broken", "Kaputtes Kabel",
                         "Ein Starkstromkabel. In der Mitte ist die Isolierung durchgeschmort.",
                         "cable_broken"),
    "tape": Item("tape", "Isolierband",
                 "Schwarzes Isolierband. Repariert angeblich alles. Fast alles.", "tape"),
    "cable_fixed": Item("cable_fixed", "Geflicktes Kabel",
                        "Mit Isolierband geflickt. Hält. Wahrscheinlich.", "cable_fixed"),
    "circuit_board": Item("circuit_board", "Steuerplatine",
                          "Platine mit Aufdruck 'LIFT-CTRL'. Das Metall ist seltsam leicht.",
                          "circuit_board"),
    "crowbar": Item("crowbar", "Brecheisen",
                    "Ein solides Brecheisen. Der Generalschlüssel jedes Abenteurers.", "crowbar"),
    # Level 3 – Labor
    "fuel_cell": Item("fuel_cell", "Brennstoffzelle E-115",
                      "Ein schwerer Zylinder, der leise summt. Aufschrift: 'ELEMENT 115 - NICHT "
                      "SCHÜTTELN'.", "fuel_cell"),
    # Level 4 – Containment
    "laser_cutter": Item("laser_cutter", "Laserschneider",
                         "Ein Forschungswerkzeug. Schneidet durch fast alles. Auch durch Kokons.",
                         "laser_cutter"),
    "crystal": Item("crystal", "Zugangskristall",
                    "Ein warmer, lila leuchtender Kristall von Z. Er pulsiert im Takt des "
                    "Summens.", "crystal"),
}

# Kombinationen: zwei Items ergeben ein neues -----------------------------------
# frozenset = Reihenfolge egal (Kabel + Band == Band + Kabel)
RECIPES = {
    frozenset(("cable_broken", "tape")): "cable_fixed",
}


def get_item(item_id):
    """Gibt das Item-Objekt zu einer ID zurück."""
    return ITEMS[item_id]


def find_recipe(item_a, item_b):
    """Gibt die ID des Ergebnisses zurück oder None, wenn nichts passiert."""
    return RECIPES.get(frozenset((item_a, item_b)))
