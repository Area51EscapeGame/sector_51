"""
Spielfortschritt (GameData), Speichern/Laden als JSON und Einstellungen.

Gespeichert wird nur das Nötigste:
- in welchem Level man ist,
- welche Flags gesetzt sind (z. B. "Tür offen", "Kiste geleert"),
- was im Inventar ist,
- der letzte Checkpoint,
- die Journal-Einträge (gefundene Hinweise),
- Statistik: Spielzeit, wie oft man erwischt wurde, gewähltes Ende.
Aus den Flags baut sich das Level beim Laden selbst wieder richtig auf.

Speicherstand-Versionen:
    1 – Prototyp (2 Level, ohne Journal)
    2 – 4 Level, mit Journal
    3 – mit Statistik (Spielzeit, Erwischt) und Level-Auswahl ("practice")
Alte Stände werden beim Laden automatisch umgewandelt (Migration). Unbekannte
oder kaputte Einträge werden aussortiert, damit das Spiel nie abstürzt.

Zusätzlich gibt es die Rekorde (records.json). Sie gehören zu keinem
bestimmten Spielstand und bleiben auch bei "Neues Spiel" erhalten: Bestzeit,
gesehene Enden, meiste Geheimakten und die höchste erreichte Ebene.

Wo gespeichert wird:
    am PC        -> JSON-Dateien neben dem Code (savegame.json, options.json,
                    records.json)
    im Browser   -> localStorage des Browsers (bleibt nach dem Schließen erhalten)
"""
import json
import os

from inventory import Inventory
from items import ITEMS
from settings import IS_WEB, LEVEL_FILES, OPTIONS_FILE, RECORDS_FILE, SAVE_FILE

WEB_KEY_PREFIX = "sector51/"   # Schlüssel im localStorage, z. B. "sector51/savegame.json"

SAVE_VERSION = 3


class GameData:
    """Alles, was zum aktuellen Spielfortschritt gehört."""

    def __init__(self):
        self.reset()

    def reset(self):
        """Setzt den Fortschritt für ein neues Spiel zurück."""
        self.level_index = 0
        self.flags = set()
        self.inventory = Inventory()
        self.checkpoint = None   # ID des letzten Checkpoints im aktuellen Level
        self.journal = []        # Liste von {"id", "title", "text", "level"}
        # Statistik
        self.play_time = 0.0     # gespielte Sekunden (Pausen zählen nicht)
        self.caught = 0          # wie oft man erwischt wurde / abgestürzt ist
        self.ending = None       # ID des gewählten Endes (siehe states/ending.py)
        self.practice = False    # True = über "Level wählen" gestartet (keine Bestzeit)

    # Flags ------------------------------------------------------------------
    def has_flag(self, flag):
        return flag in self.flags

    def set_flag(self, flag):
        self.flags.add(flag)

    # Journal ----------------------------------------------------------------
    def add_journal(self, entry_id, title, text):
        """Neuer Hinweis im Journal. Gibt False zurück, wenn er schon drinsteht."""
        if any(entry["id"] == entry_id for entry in self.journal):
            return False
        self.journal.append({"id": entry_id, "title": title, "text": text,
                             "level": self.level_index + 1})
        return True

    # Umwandlung für JSON ----------------------------------------------------
    def to_dict(self):
        return {
            "version": SAVE_VERSION,
            "level_index": self.level_index,
            "flags": sorted(self.flags),
            "inventory": list(self.inventory.items),
            "checkpoint": self.checkpoint,
            "journal": self.journal,
            "play_time": round(self.play_time, 2),
            "caught": self.caught,
            "ending": self.ending,
            "practice": self.practice,
        }

    @classmethod
    def from_dict(cls, values):
        """Baut GameData aus einem (evtl. alten) Speicherstand."""
        values = migrate(values)
        data = cls()
        data.level_index = max(0, min(int(values.get("level_index", 0)), len(LEVEL_FILES)))
        data.flags = {f for f in values.get("flags", []) if isinstance(f, str)}
        data.inventory = Inventory([i for i in values.get("inventory", []) if i in ITEMS])
        checkpoint = values.get("checkpoint")
        data.checkpoint = checkpoint if isinstance(checkpoint, str) else None
        data.journal = [e for e in values.get("journal", [])
                        if isinstance(e, dict) and {"id", "title", "text"} <= e.keys()]
        data.play_time = _number(values.get("play_time"), 0.0)
        data.caught = int(_number(values.get("caught"), 0))
        ending = values.get("ending")
        data.ending = ending if isinstance(ending, str) else None
        data.practice = bool(values.get("practice", False))
        return data


def _number(value, default):
    """Gibt value als Zahl >= 0 zurück, sonst den Standardwert."""
    if isinstance(value, (int, float)) and not isinstance(value, bool) and value >= 0:
        return value
    return default


def migrate(values):
    """Wandelt alte Speicherstände in das aktuelle Format um."""
    version = values.get("version", 1)
    if not isinstance(version, int):
        version = 1
    values = dict(values, version=version)
    if version < 2:
        # Version 1 hatte noch kein Journal. Die Level 1 und 2 wurden umgebaut,
        # deshalb startet man sicherheitshalber am Levelanfang (Checkpoint weg).
        values = dict(values)
        values["journal"] = []
        values["checkpoint"] = None
        values["version"] = 2
    if values["version"] < 3:
        # Version 2 hatte noch keine Statistik: Zeit und Zähler starten bei 0.
        values = dict(values)
        values.update({"play_time": 0.0, "caught": 0, "ending": None, "practice": False,
                       "version": 3})
    return values


# ---------------------------------------------------------------------------
# Speicherort: Datei (PC) oder localStorage (Browser)
# ---------------------------------------------------------------------------
def _local_storage():
    """Der localStorage des Browsers (nur unter pygbag vorhanden)."""
    import platform   # unter pygbag: Zugriff auf JavaScript (window, document, ...)
    return platform.window.localStorage


def _web_key(path):
    return WEB_KEY_PREFIX + os.path.basename(path)


def _read_text(path):
    """Liest gespeicherten Text. Gibt None zurück, wenn es nichts gibt."""
    if IS_WEB:
        try:
            text = _local_storage().getItem(_web_key(path))
        except Exception as error:   # JavaScript-Fehler, z. B. Speicher blockiert
            raise OSError(str(error)) from error
        return None if text is None else str(text)
    if not os.path.exists(path):
        return None
    with open(path, "r", encoding="utf-8") as file:
        return file.read()


def _write_text(path, text):
    if IS_WEB:
        try:
            _local_storage().setItem(_web_key(path), text)
        except Exception as error:   # z. B. privates Fenster oder Speicher voll
            raise OSError(str(error)) from error
        return
    with open(path, "w", encoding="utf-8") as file:
        file.write(text)


# ---------------------------------------------------------------------------
# Spielstand
# ---------------------------------------------------------------------------
def save_game(data, path=SAVE_FILE):
    """Schreibt den Spielstand als JSON. Gibt True bei Erfolg zurück."""
    try:
        _write_text(path, json.dumps(data.to_dict(), indent=2, ensure_ascii=False))
        return True
    except OSError as error:
        print("Speichern fehlgeschlagen:", error)
        return False


def load_game(path=SAVE_FILE):
    """Lädt einen Spielstand. Gibt None zurück, wenn es keinen (gültigen) gibt."""
    try:
        text = _read_text(path)
        if text is None:
            return None
        values = json.loads(text)
        if not isinstance(values, dict):
            return None
        return GameData.from_dict(values)
    except (OSError, ValueError, TypeError) as error:
        print("Spielstand konnte nicht geladen werden:", error)
        return None


def save_exists(path=SAVE_FILE):
    try:
        return _read_text(path) is not None
    except OSError:
        return False


# ---------------------------------------------------------------------------
# Einstellungen (Lautstärke) – getrennt vom Spielstand
# ---------------------------------------------------------------------------
def load_options(path=OPTIONS_FILE):
    try:
        text = _read_text(path)
        values = json.loads(text) if text is not None else {}
        return values if isinstance(values, dict) else {}
    except (OSError, ValueError):
        return {}


def save_options(options, path=OPTIONS_FILE):
    try:
        _write_text(path, json.dumps(options, indent=2))
    except OSError as error:
        print("Einstellungen konnten nicht gespeichert werden:", error)


# ---------------------------------------------------------------------------
# Rekorde (bleiben über alle Spielstände hinweg erhalten)
# ---------------------------------------------------------------------------
class Records:
    """Bestzeit, gesehene Enden, meiste Geheimakten, höchste erreichte Ebene."""

    def __init__(self):
        self.best_time = None      # Sekunden (nur Durchgänge ohne Level-Auswahl)
        self.endings_seen = []     # IDs der Enden, die man schon gesehen hat
        self.max_secrets = 0       # meiste gefundene Geheimakten in einem Durchgang
        self.levels_reached = 1    # höchste erreichte Ebene (1 = nur die erste)

    def reach_level(self, number):
        """Merkt sich eine erreichte Ebene. Gibt True zurück, wenn das neu ist."""
        if number > self.levels_reached:
            self.levels_reached = min(number, len(LEVEL_FILES))
            return True
        return False

    def finish(self, data, secrets_found):
        """Trägt einen beendeten Durchgang ein. Gibt True bei neuer Bestzeit zurück."""
        if data.ending and data.ending not in self.endings_seen:
            self.endings_seen.append(data.ending)
        self.max_secrets = max(self.max_secrets, secrets_found)
        self.levels_reached = len(LEVEL_FILES)
        if data.practice:
            return False
        if self.best_time is None or data.play_time < self.best_time:
            self.best_time = data.play_time
            return True
        return False

    def to_dict(self):
        best = round(self.best_time, 2) if self.best_time is not None else None
        return {"best_time": best, "endings_seen": self.endings_seen,
                "max_secrets": self.max_secrets, "levels_reached": self.levels_reached}

    @classmethod
    def from_dict(cls, values):
        records = cls()
        best = values.get("best_time")
        records.best_time = _number(best, None) if best is not None else None
        records.endings_seen = [e for e in values.get("endings_seen", []) if isinstance(e, str)]
        records.max_secrets = int(_number(values.get("max_secrets"), 0))
        records.levels_reached = max(1, min(int(_number(values.get("levels_reached"), 1)),
                                            len(LEVEL_FILES)))
        return records


def load_records(path=RECORDS_FILE):
    """Lädt die Rekorde. Gibt leere Rekorde zurück, wenn es noch keine gibt."""
    try:
        text = _read_text(path)
        values = json.loads(text) if text is not None else {}
        return Records.from_dict(values if isinstance(values, dict) else {})
    except (OSError, ValueError, TypeError) as error:
        print("Rekorde konnten nicht geladen werden:", error)
        return Records()


def save_records(records, path=RECORDS_FILE):
    try:
        _write_text(path, json.dumps(records.to_dict(), indent=2))
    except OSError as error:
        print("Rekorde konnten nicht gespeichert werden:", error)


def format_time(seconds):
    """Sekunden -> "12:34" (bzw. "1:02:03" ab einer Stunde)."""
    seconds = int(seconds)
    hours, rest = divmod(seconds, 3600)
    minutes, secs = divmod(rest, 60)
    if hours:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    return f"{minutes}:{secs:02d}"
