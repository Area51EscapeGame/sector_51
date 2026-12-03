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

Ausführlich: siehe `docs/Sector51_Spielanleitung.pdf`.

## Im Browser spielen (ohne Installation)

**[https://area51escapegame.github.io/](https://area51escapegame.github.io/sector_51/)**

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
| E                      | Untersuchen / Benutzen / Dialog weiter         |
| I                      | Inventar (dort mit E zwei Items kombinieren)   |
| J                      | Journal: alle gefundenen Hinweise              |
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

Gefahren (Suchscheinwerfer, Kamera, Laser, Gruben) setzen dich nur zum letzten
Checkpoint zurück. Es gibt **kein Game Over**.

## Projektstruktur

```
main.py              Startpunkt (DPI-Einstellung für scharfe Pixel unter Windows)
game.py              Hauptschleife, Fenster, Stapel der Spielzustände, Taste M
settings.py          Konstanten: Auflösung, Physik, Tasten, Farben, Level-Liste
savegame.py          Spielfortschritt (GameData), Speichern/Laden, Migration, Optionen
items.py             alle Gegenstände + Kombinations-Rezepte
inventory.py         Inventar-Klasse
conditions.py        Bedingungssystem ("requires" in den Leveldaten)
player.py            Spielfigur: Laufen, Springen, Kollision, Animation
level.py             lädt ein Level aus JSON (inkl. look-Block und Zufalls-Deko)
interactables.py     alle Objekte im Level (Klassenhierarchie, siehe unten)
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
docs/                Spielanleitung mit Hintergrundgeschichte (PDF)
reference/           Stil-Referenzbild
```

### Wichtige Konzepte

**Spielzustände (State-Stapel).** `game.py` verwaltet einen Stapel:
`[PlayState, PauseState]` heißt: Pause liegt über dem Spiel. Nur der oberste
Zustand bekommt Eingaben. Durchsichtige Zustände (`is_overlay = True`) lassen den
darunterliegenden sichtbar.

**Leveldaten statt hartcodierter Logik.** Ein Level ist eine JSON-Datei mit:
- `map`: Textzeilen (`#` Fels, `B` Metall, `O` organisch, `F` Zaunsäule,
  `-` Holzplattform, `w` Rückwand, `P` Start)
- `objects`: Objekte mit `type`, Position (`x`, `y` in Tiles) und Texten
- `objectives`: Ziele, die nacheinander im HUD angezeigt werden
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
 ├─ Decoration, Cover, Checkpoint, Trigger, Searchlight, Laser
 └─ InteractableObject           (alles, was man mit E benutzt)
     ├─ Note, Torch, Container, Door, Receptacle, PuzzleTrigger, Exit
```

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
3. Fertig. Der Levelwechsel passiert automatisch über das `exit`-Objekt.

## Speicherstand und Einstellungen

- `savegame.json`: Fortschritt (Level, Flags, Inventar, Checkpoint, Journal).
  Automatisch an Checkpoints und beim Levelwechsel, manuell im Pausenmenü.
- `options.json`: Lautstärke Musik/Ambient und Effekte, Stummschaltung.

**Format-Version 2.** Alte Speicherstände (Version 1 aus dem Prototyp) werden
beim Laden automatisch umgewandelt: Das Journal wird ergänzt, der Checkpoint
zurückgesetzt, unbekannte Items werden aussortiert. Kaputte Dateien führen nicht
zum Absturz. Zum Zurücksetzen einfach `savegame.json` löschen.
