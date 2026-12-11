# Sector 51

Ein 2D-Escape-Room-Spiel in Pixel-Art, geschrieben in Python mit pygame.
Schulprojekt zum Unterrichtsthema **Verschwörungstheorien**. Gewählte Theorie:
**Area 51** und die Behauptung, dass dort Aliens und außerirdische Technologie
versteckt werden.

> Das Spiel ist **frei erfunden**. Es benutzt die Verschwörungstheorie als
> Spielwelt, nicht als Tatsachenbehauptung. Der Ton ist bewusst augenzwinkernd.

## Story (kurz)

Du bist ein Verschwörungs-Podcaster („Die Wahrheit ist da draußen“). Eine anonyme
Mail von „Z.“ behauptet: Die Aliens haben die Erde schon vor Jahrzehnten **still
und heimlich übernommen**. Ihr Kontrollsignal, ein leises Summen, kommt aus
„Sektor 51“, ganz unten unter der Area 51. Du schleichst dich nachts auf das
Gelände, arbeitest dich durch vier Ebenen in die Tiefe und schaltest das Signal ab.
Unterwegs meldet sich Z. per Handy, Direktor Hollis spricht über die Lautsprecher, und
am Ende musst du dich entscheiden: Es gibt **vier Enden**.

Ausführlich: siehe `docs/Sector51_Spielanleitung.pdf`.

## Im Browser spielen (ohne Installation)

**https://Area51EscapeGame.github.io/sector-51/**

Link öffnen, warten bis das Spiel geladen ist (beim ersten Mal einige Sekunden),
einmal ins Bild klicken, fertig. Läuft in aktuellen Versionen von Chrome, Edge,
Firefox und Safari. Eine **Tastatur** wird benötigt.
Der Spielstand wird im Browser gespeichert (bleibt nach dem Schließen erhalten,
gilt aber nur für diesen Browser auf diesem Gerät).

## Installation und Start am PC

Voraussetzung: **Python 3.11 oder neuer**.

```bash
pip install -r requirements.txt
python main.py
```

Benötigt werden `pygame` (Grafik, Eingabe, Ton) und `numpy` (Klangerzeugung).

## Steuerung

| Taste                  | Aktion                                         |
|------------------------|------------------------------------------------|
| A / D oder Pfeiltasten | Laufen                                         |
| Leertaste (auch W / ↑) | Springen (kurz drücken = kleiner Sprung)       |
| W / S oder ↑ / ↓       | An einer Leiter klettern (Leertaste springt ab) |
| E                      | Untersuchen / Benutzen / Dialog weiter         |
| I                      | Inventar (dort mit E zwei Items kombinieren)   |
| J                      | Journal: Hinweise und Geheimakten (← / → Reiter) |
| M                      | Ton aus / an                                   |
| ESC                    | Pause (Speichern, Lautstärke, Steuerung)       |
| F11                    | Vollbild an/aus (im Browser: Vollbild der Seite) |

## Die vier Ebenen

Von Ebene zu Ebene wird es dunkler, kälter, schleimiger und fremdartiger.

| Ebene | Ort | Hindernis | Rätsel (Hinweise liegen immer woanders) |
|---|---|---|---|
| 1 | Außengelände, Regennacht | Tor zu, ohne Strom | Schlüssel beim **dritten** Kaktus (Zettel am Start), Scheinwerfer umgehen, Jeep-Sicherung, Torcode = Datum einer Zeitung aus der Mülltonne + Regel aus der Dienstanweisung |
| 2 | Hangar 18 | Aufzug kaputt (3 Teile) | Spindcode (Poster oben im Regal + Schwarzes Brett), Kabel + Isolierband kombinieren, Funkfrequenz (Whiteboard + Zettel im Spind + Hangar-Nummer), Lagertür per Funk, Kiste 7 |
| 3 | Labor-Ebene | Stromausfall | Brennstoffschrank (Kalender im Büro + MJ-12-Akte im Archiv), Kabelrätsel (Farb-Norm im Büro + Handbuch im Archiv), Archiv nur mit dem Brecheisen aus Ebene 2 |
| 4 | Sektor 51 / Containment | Das Signal | Z. aus dem Kokon befreien, Glyphen-Code = Wow!-Signal 6EQUJ5 (Ausdruck am Start + Glyphentafel in der Brutkammer) |

Dazu kommen auf jeder Ebene **Leitern** (in Ebene 4 Ranken) und **Schiebekisten**,
mit denen man Dächer, Laufstege und hohe Blöcke erreicht.

Gefahren (Suchscheinwerfer, Kamera, Laser, Gruben, **Wachen** und **Drohnen** auf
Patrouille) setzen dich nur zum letzten Checkpoint zurück. Es gibt **kein Game Over**.

## Wiederspielwert

- **12 Geheimakten** (3 pro Ebene, meist oben auf Dächern und Laufstegen). Jede
  trennt „Behauptung“ und „Fakt“ zu einer echten Verschwörungstheorie.
- **Vier Enden:** Am Signal-Kern entscheidet man sich. Das vierte Ende gibt es nur
  mit allen 12 Akten im selben Spielstand.
- **Statistik und Bestzeit:** Nach dem Ende kommen Spielzeit, wie oft man erwischt
  wurde und die gefundenen Akten. Rekorde stehen im Hauptmenü.
- **Level wählen:** Erreichte Ebenen lassen sich direkt starten (neuer
  Spielstand, zählt nicht für die Bestzeit).

## Projektstruktur

```
main.py              Startpunkt (DPI-Einstellung für scharfe Pixel unter Windows)
game.py              Hauptschleife, Fenster, Stapel der Spielzustände, Taste M
settings.py          Konstanten: Auflösung, Physik, Tasten, Farben, Level-Liste
savegame.py          Spielfortschritt (GameData), Speichern/Laden, Migration, Optionen
items.py             alle Gegenstände + Kombinations-Rezepte
inventory.py         Inventar-Klasse
conditions.py        Bedingungssystem ("requires" in den Leveldaten)
dossiers.py          Geheimakten: zählen, prüfen, ob alle gefunden sind
player.py            Spielfigur: Laufen, Springen, Kollision, Animation
level.py             lädt ein Level aus JSON (inkl. look-Block und Zufalls-Deko)
interactables.py     alle Objekte im Level (Klassenhierarchie, siehe unten)
enemies.py           Wachen und Drohnen (Patrouille, Lichtkegel, Entdecken)
events.py            Story-Ereignisse (Anrufe, Durchsagen, Blackout, Alarm, Beben)
camera.py            Kamera folgt dem Spieler
lighting.py          dynamisches Licht, Dunkelheit, Vignette
particles.py         Partikel-System (Glut, Funken, Staub)
weather.py           Regen + Blitze, Schleimtropfen, Staub, Sporen
audio.py             AudioManager: alle Sounds werden mit numpy erzeugt
pixel_tools.py       gemeinsame Zeichenhelfer und Farben
assets_gen.py        Tiles, Hintergründe, Spielerfigur, Kernobjekte, Icons
assets_decor.py      Dekoration aller Level + Alien-Glyphen
levels/              level1.json ... level4.json
puzzles/             Puzzle-Basisklasse + Tastenfeld, Funk, Kabel, Glyphen
states/              Menü, Intro, Spiel, Overlays (Pause, Inventar, Journal, ...), Ende
ui/                  Pixel-Schrift, Dialogbox, HUD, Zeichenhelfer
docs/                Spielanleitung (PDF) + Skripte für Screenshots und PDF
reference/           Stil-Referenzbild
```

### Wichtige Konzepte

**Spielzustände (State-Stapel).** `game.py` verwaltet einen Stapel:
`[PlayState, PauseState]` heißt: Pause liegt über dem Spiel. Nur der oberste
Zustand bekommt Eingaben. Durchsichtige Zustände (`is_overlay = True`) lassen den
darunterliegenden sichtbar.

**Leveldaten statt hartcodierter Logik.** Ein Level ist eine JSON-Datei mit:
- `map`: Textzeilen (`#` Fels, `B` Metall, `O` organisch, `F` Zaunsäule,
  `-` Holzplattform, `H` Leiter, `w` Rückwand, `P` Start)
- `objects`: Objekte mit `type`, Position (`x`, `y` in Tiles) und Texten
- `objectives`: Ziele, die nacheinander im HUD angezeigt werden
- `start`: Ausrüstung beim Direkteinstieg über „Level wählen“,
  z. B. `{"items": ["crowbar"], "flags": []}`
- `decor_random`: Deko, die zufällig, aber mit **festem Seed** verteilt wird
  (sieht bei jedem Start gleich aus)
- `look`: Atmosphäre des Levels, ganz ohne Code-Änderung:

```json
"look": {"palette": "lab", "darkness": 0.72, "slime": 0.3,
         "particles": [{"type": "dust", "rate": 3}], "sound": "lab"}
```

| Feld | Bedeutung |
|---|---|
| `palette` | Farbpalette (`desert`, `hangar`, `lab`, `alien`) |
| `darkness` | 0 = hell … 1 = stockdunkel |
| `pulse` | Grundlicht pulsiert wie ein Herzschlag |
| `slime` | Schleim an Kanten + tropfende Decken |
| `rain` | Regen mit Spritzern und Blitzen |
| `particles` | Staub, Funken oder Sporen |
| `sound` | Ambient-Schleife aus `audio.py` |

**Flags und Bedingungen.** Fortschritt wird als *Flags* gespeichert
(z. B. `l1_gate_open`). Objekte können Bedingungen haben:

```json
"requires": {"items": ["crowbar"], "flags": ["l2_radio_heard"]}
```

`conditions.check()` prüft das. So entscheidet z. B. der Levelausgang, ob es
weitergeht. Mit `"power_flag": "l3_power"` leuchtet eine Lampe erst, wenn der
Generator läuft.

**Journal.** Objekte mit einem `"journal"`-Eintrag schreiben ihren Hinweis beim
Lesen automatisch ins Notizbuch (Taste J). Man muss sich nichts merken.

**Klassenhierarchie der Objekte** (`interactables.py`):

```
GameObject
 ├─ Decoration, Cover, Checkpoint, Trigger, Searchlight, Laser, PushCrate
 ├─ Guard ─ Drone                (enemies.py)
 ├─ ScriptedEvent                (events.py)
 └─ InteractableObject           (alles, was man mit E benutzt)
     ├─ Note, Torch, Container, Door, Receptacle, PuzzleTrigger, SecretFile, Exit
```

Neue Objekttypen in den Leveldaten (Beispiele aus den Leveln):

```json
{"type": "pushcrate", "x": 72, "y": 11}
{"type": "guard", "id": "l2_guard", "x": 30, "y": 11, "patrol": [23, 40],
 "look_back": true, "boost_flag": "l2_alarm"}
{"type": "drone", "id": "l4_watcher", "x": 22, "y": 11, "patrol": [21, 36],
 "fly": 4, "style": "alien", "speed": 30}
{"type": "secret", "id": "roswell", "x": 28, "y": 11, "title": "Roswell, Juli 1947",
 "body": "BEHAUPTUNG:\n...\n\nFAKT:\n..."}
```

- **Wachen** laufen zwischen `patrol` hin und her (in Tiles), bleiben an den Enden
  stehen und schauen sich um (`look_back`). Ist `boost_flag` gesetzt, laufen sie
  schneller. **Drohnen** fliegen in Zeile `fly` und leuchten nach unten. Wer im
  Lichtkegel steht und nicht hinter einer Deckung, wird erwischt.
- Unter einer Drohne kann man **nicht einfach durchlaufen**: Der Lichtfleck ist so
  breit, dass sie einen vorher bemerkt. Jede Drohnen-Strecke braucht deshalb
  **Deckungen** (`cover`) auf dem Boden, hinter denen man abwartet, bis sie über
  einen hinweggeflogen ist. Der Checkpoint davor muss außerhalb ihrer Strecke liegen.
- **Geheimakten** setzen beim Lesen das Flag `secret_<id>`. `dossiers.py` findet
  alle Akten automatisch in den Level-Dateien. Eine neue Akte ist also nur ein neuer
  Eintrag in einer JSON-Datei.

**Story-Ereignisse** (`events.py`) starten beim Betreten einer Zone (`x`, `y`, `w`,
`h`) oder sobald ein Flag gesetzt ist (`after_flag`). Ihre `actions` laufen
nacheinander ab (`say`, `call`, `announce`, `blackout`, `alarm`, `shake`, `shadow`,
`sound`, `flag`, `wait`):

```json
{"type": "event", "id": "l2_ev_alarm", "after_flag": "l2_radio_heard", "actions": [
  {"do": "alarm", "time": 4.0},
  {"do": "announce", "lines": ["Hollis: Unerlaubter Funkverkehr auf der Lagerfrequenz!"]},
  {"do": "flag", "name": "l2_alarm"}]}
```

**Enden.** Hat ein `exit`-Objekt eine Liste `choices`, öffnet es statt des
Levelwechsels eine Auswahl (`ChoiceState`). Jede Wahl hat `id`, `text`,
`description`, optional `requires` (z. B. `{"all_secrets": true}`) und `exit_text`.
Die `id` wird als `ending` gespeichert, `states/ending.py` zeigt das passende Ende
(`ENDINGS`), danach die Statistik.

**Rätsel** (`puzzles/`): Alle erben von `Puzzle` (`handle_event`, `update`,
`draw`, `solve()`, `fail()`). Neue Rätselart = neue Unterklasse + Eintrag in
`PUZZLE_TYPES`.

**Licht** (`lighting.py`): Lichtkarte mit Grundhelligkeit füllen, Lichtquellen
als weiche Kreise *addieren*, dann die Welt mit der Lichtkarte *multiplizieren*.
Leuchtende Pixel (Kanten, Flammen, LEDs, Schleim) werden danach gezeichnet und
bleiben hell.

**Regen** (`weather.py`): Drei Schichten. Die hinteren zwei werden hinter der
Welt gezeichnet und verschwinden deshalb hinter Wänden. Die vordere Schicht
prüft die Tilemap: Trifft ein Tropfen ein festes Tile, spritzt er auf. Deshalb
regnet es nicht durch Dächer.

**Sound** (`audio.py`): Alle Klänge werden beim Start in ca. 0,2 Sekunden aus
Sinuswellen, gefiltertem Rauschen (FFT) und Hüllkurven berechnet, es gibt keine
Audiodateien. Ambient-Schleifen sind nahtlos, weil FFT-gefiltertes Rauschen
periodisch ist. Fehlt das Audiogerät, läuft das Spiel stumm weiter.

## Browser-Version (pygbag)

Die Browser-Version entsteht mit [pygbag](https://pypi.org/project/pygbag/): Es
packt den unveränderten Python-Code und lädt im Browser ein Python 3.12 als
WebAssembly samt pygame-ce und numpy. Damit das klappt, gibt es nur wenige
Besonderheiten im Code:

- Die Hauptschleife (`Game.run` in `game.py`) ist `async` und gibt mit
  `await asyncio.sleep(0)` nach jedem Bild kurz an den Browser ab.
- `settings.IS_WEB` ist im Browser `True`. Dann speichert `savegame.py` in den
  `localStorage` des Browsers statt in Dateien, und „Beenden“ fehlt im Menü.
- Die benötigten Pakete stehen im `# /// script`-Block oben in `main.py`.
- Code muss mit **Python 3.12** laufen (keine neueren Sprachfeatures nutzen).

**Veröffentlichen:** Bei jedem Push auf `main` baut GitHub Actions
(`.github/workflows/pages.yml`) die Seite und stellt sie auf GitHub Pages.
Einmalig muss unter *Settings → Pages → Source* „GitHub Actions“ gewählt sein.

**Lokal testen:**

```bash
pip install pygbag
pygbag .          # dann http://localhost:8000 öffnen
```

## Neues Level hinzufügen

1. `levels/level5.json` anlegen (Aufbau wie die vorhandenen).
2. In `settings.py` bei `LEVEL_FILES` eintragen.
3. Im `start`-Block eintragen, was man aus früheren Ebenen braucht (für „Level wählen“).
4. Fertig. Der Levelwechsel passiert automatisch über das `exit`-Objekt.

## Speicherstand und Einstellungen

- `savegame.json`: Fortschritt (Level, Flags, Inventar, Checkpoint, Journal).
  Automatisch an Checkpoints und beim Levelwechsel, manuell im Pausenmenü.
  Enthält außerdem Spielzeit, Anzahl „Erwischt“ und das gewählte Ende.
- `options.json`: Lautstärke Musik/Ambient und Effekte, Stummschaltung.
- `records.json`: Rekorde, die einen neuen Spielstand überleben (Bestzeit,
  gesehene Enden, meiste Akten, höchste erreichte Ebene).

Im Browser landen alle drei im `localStorage`.

**Format-Version 3.** Alte Speicherstände werden beim Laden automatisch
umgewandelt: Version 1 (Prototyp) bekommt ein Journal, der Checkpoint wird
zurückgesetzt, unbekannte Items werden aussortiert. Version 2 bekommt die neuen
Felder (Spielzeit, Erwischt, Ende). Kaputte Dateien führen nicht zum Absturz. Zum
Zurücksetzen einfach `savegame.json` (und für die Rekorde `records.json`) löschen.

## Spielanleitung neu erzeugen

Die PDF-Anleitung entsteht per Skript, Bilder und Texte lassen sich also jederzeit
aktualisieren. Dafür wird zusätzlich `reportlab` gebraucht (nur dafür, nicht fürs
Spiel):

```bash
pip install reportlab
python docs/screenshots.py      # Bilder aus dem Spiel nach docs/img/
python docs/make_manual.py      # docs/Sector51_Spielanleitung.pdf
```

Die Screenshots entstehen unsichtbar (ohne Fenster und Ton). Der eigene Spielstand
wird dabei nicht angefasst.
