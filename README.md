# KitchenDrawer

Python-Skripte für FreeCAD, die eine Küchenschublade aus 3-mm-Platten für den Lasercutter
modellieren. Die Platten werden über Fingerverbindungen zusammengesteckt.

Modelliert werden:

- **Schubladenkörper:** Grundplatte, Seitenwände, Trennwand, Rückwände und die Verlängerungen
  links und rechts
- **Front:** Vorder- und Rückseite, Stirnseiten, Deckel, Griffmulde, Aussparung für den Drücker und
  auf Wunsch ein Muster in der Vorderseite
- **Drücker**
- **Besteckeinsatz:** Grundplatte, Seitenwände, Unterteiler

Jede Platte ist ein Quader an ihrer Endposition. Wo sich zwei Platten überlappen, entstehen daraus
die Fingerverbindungen.

## Voraussetzungen

- **FreeCAD 26.3** (Python 3.13, PySide6), unter Windows z. B. in `C:\Program Files\FreeCAD 26.3`
- Keine weiteren Python-Pakete. Ausgeführt wird mit dem Python, das FreeCAD mitbringt.

## Starten

1. In PyCharm als Interpreter das `python.exe` von FreeCAD einrichten:
   `C:\Program Files\FreeCAD 26.3\bin\python.exe` (im Projekt als „Python 3.13 (FreeCAD 26.3)“ eingetragen).
2. Ausführen:
   - `scripts/main.py`: erzeugt alle Teile an ihrer Endposition und zeigt das Modell in einem
     FreeCAD-Fenster.
   - `scripts/export.py`: erzeugt das Modell ohne Fenster und exportiert die Laserdateien (siehe
     [Laserdateien](#laserdateien)).
   - `scripts/check.py`: prüft das Modell ohne Fenster (siehe [Prüfen](#prüfen)).

`main.py` startet selbst eine `QApplication` und das FreeCAD-Hauptfenster. Weil das `python.exe`
von FreeCAD 26.3 die Qt-Plugins sonst nicht findet, setzen sie vorher `QT_PLUGIN_PATH`.
Den Projektordner nehmen sie selbst in den Suchpfad auf; das Arbeitsverzeichnis spielt also keine Rolle.

Welche Baugruppen `main.py` anzeigt, steht in `GROUPS` oben in `scripts/main.py`. Standard sind
Schubladenkörper und Front; für den Besteckeinsatz `GROUPS = (BODY, FRONT, CUTLERY_TRAY)` setzen.
Mit `PATTERN = True` wird zusätzlich das Muster aus der Vorderseite geschnitten (etwa 65 s länger).

Im Baum von FreeCAD heisst das Dokument „Küchenschublade“; jede Baugruppe ist ein Ordner
(„Schubladenkörper“, „Front“, „Besteckeinsatz“) mit ihren Bauteilen. Die Namen der Baugruppen stehen in
`GROUP_NAMES` in `drawer/model.py`.

## Prüfen

`scripts/check.py` erzeugt alle 22 Teile ohne FreeCAD-Fenster und prüft sie (Details in
[`docs/PRUEFUNG.md`](docs/PRUEFUNG.md)):

1. Das Modell lässt sich erzeugen.
2. Jedes Teil ist ein gültiger, zusammenhängender Körper mit Materialdicke, und seine flache Kontur
   für den Laser passt zum Teil.
3. Die Teile überschneiden sich nicht (ausser erlaubten Ausnahmen in `tests/allowed_overlaps.json`).
4. Volumen, Abmessungen und Flächenanzahl stimmen mit `tests/reference.json` überein.
5. Beim Verbinden geht kein Material verloren, und jede Verbindung hat Finger.

Ausführen in PyCharm mit dem FreeCAD-Interpreter oder im Terminal:

```
"C:\Program Files\FreeCAD 26.3\bin\python.exe" scripts\check.py
```

Exit-Code 0 = alles in Ordnung, 1 = Fehler. Dauer etwa 30 s.

**Nach einer absichtlichen Änderung** am Modell (z. B. ein Mass) die Referenz neu schreiben und die
geänderte `tests/reference.json` mit committen:

```
"C:\Program Files\FreeCAD 26.3\bin\python.exe" scripts\check.py --write-reference
```

## Aufbau

| Ordner / Datei | Inhalt |
| --- | --- |
| `drawer/` | Python-Paket mit dem Modell |
| `drawer/model.py` | Das Modell: Masse, Platten (`PLATES`), Ausschnitte (`CUTOUTS`), Verbindungen (`JOINTS`) und `build_model()`; von allen Skripten genutzt |
| `drawer/joints.py` | Fingerverbindungen aus der Überlappung zweier Platten (`finger_joint`) |
| `drawer/flat.py` | Teile flach legen und als DXF/SVG exportieren |
| `drawer/front_pattern.py` | Muster der Front (`FrontPattern`), siehe [`docs/MUSTER.md`](docs/MUSTER.md) |
| `drawer/front/` | Teile aus dem bisherigen Code, die nicht aus Quadern bestehen: Konturen der Griffmulde (`HandleRecess`) und der Drücker-Aussparung (`PushButtonCutout`), Drücker (`PushButton`) |
| `drawer/workpiece.py` | Alle Masse als Konstanten; Basisklasse `Workpiece` der Klassen in `drawer/front/` |
| `scripts/` | Startskripte `main.py` (Anzeige), `check.py` (Prüfung), `export.py` (Laserdateien) und `pattern_steps.py` (Bilder für `docs/MUSTER.md`) |
| `tests/` | Referenzwerte und erlaubte Überschneidungen für `check.py` |
| `docs/` | Notizen: Code-Review, Vorschläge und Entscheidungen |
| `output/` | Erzeugte Dateien (DXF/SVG/FCStd), nicht im Repository |

**Masse ändern:** Alle Hauptmasse (Materialdicke, Fingerbreiten, Front, Schubladenkörper,
Besteckeinsatz) stehen als Konstanten in `drawer/workpiece.py`. Welche Fingerbreite eine Verbindung
hat, steht in `JOINTS` in `drawer/model.py`. Danach `check.py` laufen lassen und die Referenz neu
schreiben (siehe oben).

## Laserdateien

`scripts/export.py` erzeugt das Modell ohne FreeCAD-Fenster, zeigt für jede Verbindung die
Einteilung der Finger und schreibt nach `output/export/`:

- `kitchen_drawer.FCStd`: alle Teile an ihrer Endposition, zum Anschauen in FreeCAD
- pro Teil eine DXF- und eine SVG-Datei mit der flachen Kontur für den Laser

```
"C:\Program Files\FreeCAD 26.3\bin\python.exe" scripts\export.py
```

Dauer etwa 40 s. Mit `--pattern` wird zusätzlich das Muster aus der Vorderseite der Front
geschnitten (etwa 65 s). Wie das Muster entsteht, zeigt [`docs/MUSTER.md`](docs/MUSTER.md) Schritt
für Schritt in Bildern.

Die Finger stehen 0,2 mm über die andere Platte vor (`FINGER_UEBERSTAND`, Skizze
`docs/Besteckschublade_Fingerüberstand.svg`). Die DXF/SVG-Dateien enthalten die **Fahrspur des
Lasers** mit Kerf-Kompensation: um den halben Strahldurchmesser (0,1 mm) auf die Abfallseite
versetzt (Skizze `docs/Besteckschublade_Laserkorrektur.svg`). Das Laser-Programm darf deshalb nicht
noch einmal kompensieren.

Details, weitere Pläne (Ordnerstruktur, Prüfskript, Neuaufbau mit automatischen
Fingerverbindungen) und Begründungen: [`docs/VORSCHLAEGE.md`](docs/VORSCHLAEGE.md).
Offene Befunde aus dem Code-Review: [`docs/REVIEW.md`](docs/REVIEW.md).
