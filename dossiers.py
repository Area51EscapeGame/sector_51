"""
Geheimakten: versteckte Dokumente mit echten Fakten zur Verschwörungstheorie.

Die Akten stehen als Objekte vom Typ "secret" in den Leveldaten, z. B.:

    {"type": "secret", "id": "roswell", "x": 28, "y": 11,
     "title": "Roswell, Juli 1947",
     "body": "BEHAUPTUNG: ...\\n\\nFAKT: ..."}

Gefunden heißt: Das Flag "secret_<id>" ist gesetzt. Dieses Modul sammelt alle
Akten aus allen Leveldateien, damit Journal, HUD und Abspann wissen, wie viele
es insgesamt gibt (auch die, die man noch nicht gefunden hat).
"""
import json
import os

from settings import LEVEL_DIR, LEVEL_FILES

_all = None   # wird beim ersten Aufruf gefüllt (Leveldateien nur einmal lesen)


def flag_for(secret_id):
    """Flag, das gesetzt wird, wenn man diese Akte gefunden hat."""
    return "secret_" + secret_id


def all_secrets():
    """Alle Akten des Spiels als Liste von dicts: id, level, title, body."""
    global _all
    if _all is None:
        _all = []
        for number, filename in enumerate(LEVEL_FILES, start=1):
            with open(os.path.join(LEVEL_DIR, filename), "r", encoding="utf-8") as file:
                info = json.load(file)
            for obj in info.get("objects", []):
                if obj.get("type") == "secret":
                    _all.append({"id": obj["id"], "level": number, "title": obj["title"],
                                 "body": obj["body"]})
    return _all


def total():
    return len(all_secrets())


def found_count(data):
    """Wie viele Akten hat der Spieler in diesem Durchgang gefunden?"""
    return sum(1 for secret in all_secrets() if data.has_flag(flag_for(secret["id"])))


def all_found(data):
    return found_count(data) == total()
