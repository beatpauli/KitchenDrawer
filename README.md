# KitchenDrawer

Python-Skripte für FreeCAD, die eine Küchenschublade aus 3-mm-Platten für den Lasercutter
modellieren. Die Platten werden über Fingerverbindungen zusammengesteckt.

Modelliert werden:

- **Schubladenkörper:** Grundplatte, Seitenwände, Trennwand, Rückwände und die Verlängerungen
  links und rechts
- **Front:** Vorder- und Rückseite, Stirnseiten, Deckel, Griffmulde und Aussparung für den Drücker
- **Drücker**
- **Besteckeinsatz:** Grundplatte, Seitenwände, Unterteiler (derzeit in `main.py` auskommentiert)

## Voraussetzungen

- **FreeCAD 26.3** (Python 3.13, PySide6), unter Windows z. B. in `C:\Program Files\FreeCAD 26.3`
- Keine weiteren Python-Pakete. Ausgeführt wird mit dem Python, das FreeCAD mitbringt.

## Starten

> **Hinweis:** Der hier beschriebene Weg ist der bisherige. Er wird auf einen Ablauf ohne
> FreeCAD-Fenster umgestellt (siehe [Geplante Änderung](#geplante-änderung)).

1. In PyCharm als Interpreter das `python.exe` von FreeCAD einrichten:
   `C:\Program Files\FreeCAD 26.3\bin\python.exe` (im Projekt als „Python 3.13 (FreeCAD 26.3)“ eingetragen).
2. Ausführen:
   - `scripts/main.py`: erzeugt alle Teile an ihrer Endposition und zeigt das Modell in einem
     FreeCAD-Fenster.
   - `scripts/main_print.py`: erzeugt nur die Front, flach liegend (ohne Positionierung).

Die Skripte starten selbst eine `QApplication` und das FreeCAD-Hauptfenster. Weil das `python.exe`
von FreeCAD 26.3 die Qt-Plugins sonst nicht findet, setzen sie vorher `QT_PLUGIN_PATH`.
Den Projektordner nehmen sie selbst in den Suchpfad auf; das Arbeitsverzeichnis spielt also keine Rolle.

Welche Baugruppen `main.py` anzeigt, steht in `GROUPS` oben in `scripts/main.py`. Standard ist die
Schublade; für den Besteckeinsatz `GROUPS = (DRAWER, CUTLERY_TRAY)` setzen.

Im Baum von FreeCAD heisst das Dokument „Küchenschublade“; jede Baugruppe ist ein Ordner
(„Schublade“, „Besteckeinsatz“) mit ihren Bauteilen. Die Namen der Baugruppen stehen in
`GROUP_NAMES` in `drawer/model.py`.

## Prüfen

`scripts/check.py` erzeugt alle 22 Teile ohne FreeCAD-Fenster und prüft sie (Details in
[`docs/PRUEFUNG.md`](docs/PRUEFUNG.md)):

1. Jedes Teil lässt sich erzeugen.
2. Jedes Teil ist ein gültiger, zusammenhängender Körper mit Materialdicke.
3. Die Teile überschneiden sich nicht (ausser erlaubten Ausnahmen in `tests/allowed_overlaps.json`).
4. Volumen, Abmessungen und Flächenanzahl stimmen mit `tests/reference.json` überein.

Ausführen in PyCharm mit dem FreeCAD-Interpreter oder im Terminal:

```
"C:\Program Files\FreeCAD 26.3\bin\python.exe" scripts\check.py
```

Exit-Code 0 = alles in Ordnung, 1 = Fehler. Dauer etwa eine Minute.

**Nach einer absichtlichen Änderung** am Modell (z. B. ein Mass) die Referenz neu schreiben und die
geänderte `tests/reference.json` mit committen:

```
"C:\Program Files\FreeCAD 26.3\bin\python.exe" scripts\check.py --write-reference
```

## Aufbau

| Ordner / Datei | Inhalt |
| --- | --- |
| `drawer/` | Python-Paket mit allen Bauteilen |
| `drawer/model.py` | Teileliste (`PARTS`) und `build_parts()`: welche Teile zum Modell gehören; von `main.py` und `check.py` genutzt |
| `drawer/workpiece.py` | Basisklasse `Workpiece`: alle Masse und Parameter, Fingerausschnitte (`_cut_finger`), Rundungen (`_round_vertex`), Extrusion |
| `drawer/body/` | Teile des Schubladenkörpers (Grundplatte `BasePlate`, Seiten-, Trenn- und Rückwände) |
| `drawer/front/` | Teile der Front, Griffmulde (`HandleRecess`), Drücker (`PushButton`) und seine Aussparungen, Muster (`Pattern`, derzeit nicht verwendet) |
| `drawer/cutlery_tray/` | Teile des Besteckeinsatzes |
| `drawer/joints.py`, `drawer/flat.py`, `drawer/front_pattern.py` | Neuaufbau (Prototyp): Fingerverbindungen aus Überlappungen, flach legen und DXF/SVG-Export, Muster der Front |
| `scripts/` | Startskripte `main.py`, `main_print.py`, Prüfskript `check.py` (siehe oben), `prototype.py` (siehe unten) und `pattern_steps.py` (Bilder für `docs/MUSTER.md`) |
| `tests/` | Referenzwerte und erlaubte Überschneidungen für `check.py` |
| `docs/` | Notizen: Code-Review, Vorschläge und Entscheidungen |
| `output/` | Erzeugte Dateien (DXF/SVG/FCStd), nicht im Repository |

Jedes Teil wird flach in der xy-Ebene gezeichnet (`draw()`), um die Materialdicke extrudiert
(`extrude()`) und mit `move_to_final_position()` an seine Lage im Modell gebracht.

**Masse ändern:** Alle Hauptmasse (Materialdicke, Fingerbreiten, Front, Schubladenkörper,
Besteckeinsatz) stehen als Konstanten in `drawer/workpiece.py`.

## Geplante Änderung

Der Start wird auf einen Ablauf **ohne FreeCAD-Fenster** umgestellt:

- Weiterhin PyCharm mit dem `python.exe` von FreeCAD, aber ohne `QApplication` und GUI.
- Das Startskript erzeugt die Teile, prüft sie, exportiert die Laserdateien (DXF/SVG) und speichert
  das Modell als `output/schublade.FCStd`, das man in FreeCAD öffnet.
- Damit entfallen der `QT_PLUGIN_PATH`-Workaround und die Abhängigkeit von der Qt-Version.

**Prototyp** (Branch `experiment/prototype`): `scripts/prototype.py` baut den Schubladenkörper
(Grundplatte und sieben Wände) und die Front (fünf Platten mit Griffmulde und Drücker-Aussparungen,
dazu der Drücker) und den Besteckeinsatz (acht Platten) nach dem neuen Verfahren. Es prüft das
Ergebnis, vergleicht die Lage der Teile mit dem bestehenden Modell und schreibt
`output/prototype/prototype.FCStd` sowie eine DXF- und SVG-Datei pro Teil. Ohne Fenster, etwa 35 s:

```
"C:\Program Files\FreeCAD 26.3\bin\python.exe" scripts\prototype.py
```

Mit `--pattern` wird zusätzlich das Muster aus der Vorderseite der Front geschnitten (etwa 90 s).
Wie das Muster entsteht, zeigt [`docs/MUSTER.md`](docs/MUSTER.md) Schritt für Schritt in Bildern.

Details, weitere Pläne (Ordnerstruktur, Prüfskript, Neuaufbau mit automatischen
Fingerverbindungen) und Begründungen: [`docs/VORSCHLAEGE.md`](docs/VORSCHLAEGE.md).
Offene Befunde aus dem Code-Review: [`docs/REVIEW.md`](docs/REVIEW.md).
