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

## Aufbau

| Ordner / Datei | Inhalt |
| --- | --- |
| `drawer/` | Python-Paket mit allen Bauteilen |
| `drawer/workpiece.py` | Basisklasse `Workpiece`: alle Masse und Parameter, Fingerausschnitte (`_cut_finger`), Rundungen (`_round_vertex`), Extrusion |
| `drawer/body_*.py` | Teile des Schubladenkörpers |
| `drawer/drawer_body.py` | Grundplatte des Schubladenkörpers |
| `drawer/front*.py` | Teile der Front, Griffmulde (`front_handle.py`), Drücker-Aussparungen, Muster (`front_patern.py`, derzeit nicht verwendet) |
| `drawer/pushbuttom.py` | Drücker |
| `drawer/cutlery_tray_*.py` | Teile des Besteckeinsatzes |
| `scripts/` | Startskripte `main.py`, `main_print.py` (siehe oben) |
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

Details, weitere Pläne (Ordnerstruktur, Prüfskript, Neuaufbau mit automatischen
Fingerverbindungen) und Begründungen: [`docs/VORSCHLAEGE.md`](docs/VORSCHLAEGE.md).
Offene Befunde aus dem Code-Review: [`docs/REVIEW.md`](docs/REVIEW.md).
