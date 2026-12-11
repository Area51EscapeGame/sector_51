"""
Flexibles Bedingungssystem.

In den Leveldaten (JSON) kann bei Türen, Kisten, Rätseln und Ausgängen eine
Bedingung "requires" stehen, zum Beispiel:

    "requires": {"items": ["crowbar"], "flags": ["l2_radio_heard"]}

Bedeutung: Der Spieler braucht das Brecheisen UND muss den Funkspruch gehört
haben. Flags sind einfache Merker wie "Tor ist offen" oder "Teil eingebaut".
So muss die Spiellogik keine Level-Details kennen.
"""


def check(requires, data):
    """Prüft, ob eine Bedingung erfüllt ist.

    requires: dict mit optionalen Schlüsseln
        "items"     -> diese Items müssen im Inventar sein
        "flags"     -> diese Flags müssen gesetzt sein
        "not_flags" -> diese Flags dürfen NICHT gesetzt sein
        "all_secrets": true -> alle Geheimakten müssen gefunden sein
    data: GameData (Spielfortschritt)
    """
    if not requires:
        return True
    if requires.get("all_secrets"):
        import dossiers   # erst hier importieren (dossiers liest die Leveldateien)
        if not dossiers.all_found(data):
            return False
    for item_id in requires.get("items", []):
        if not data.inventory.has(item_id):
            return False
    for flag in requires.get("flags", []):
        if not data.has_flag(flag):
            return False
    for flag in requires.get("not_flags", []):
        if data.has_flag(flag):
            return False
    return True


def count_flags(flags, data):
    """Zählt, wie viele der angegebenen Flags gesetzt sind (z. B. 2 von 3 Teilen)."""
    return sum(1 for flag in flags if data.has_flag(flag))
