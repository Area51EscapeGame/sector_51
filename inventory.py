"""
Das Inventar des Spielers.
"""
from items import find_recipe, get_item


class Inventory:
    """Speichert die IDs der Gegenstände, die der Spieler bei sich trägt."""

    MAX_ITEMS = 12

    def __init__(self, items=None):
        self.items = list(items) if items else []

    def add(self, item_id):
        """Fügt ein Item hinzu. Gibt False zurück, wenn das Inventar voll ist."""
        if len(self.items) >= self.MAX_ITEMS:
            return False
        self.items.append(item_id)
        return True

    def remove(self, item_id):
        if item_id in self.items:
            self.items.remove(item_id)

    def has(self, item_id):
        return item_id in self.items

    def combine(self, item_a, item_b):
        """Versucht, zwei Items zu kombinieren.

        Bei Erfolg werden beide entfernt, das Ergebnis wird hinzugefügt und
        dessen ID zurückgegeben. Sonst wird None zurückgegeben.
        """
        if item_a == item_b or not (self.has(item_a) and self.has(item_b)):
            return None
        result = find_recipe(item_a, item_b)
        if result is None:
            return None
        self.remove(item_a)
        self.remove(item_b)
        self.add(result)
        return result

    def get_items(self):
        """Liste der Item-Objekte (für die Anzeige)."""
        return [get_item(item_id) for item_id in self.items]

    def __len__(self):
        return len(self.items)
