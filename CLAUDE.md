# Regeln für dieses Projekt (KitchenDrawer)

Ergänzt die persönlichen Regeln in `~/.claude/CLAUDE.md` (die gelten weiterhin, insbesondere:
nie ohne ausdrückliche Zusage committen oder pushen, keine Co-Authored-By-Zeile, kein Worktree).

## Sprache

- **Code auf Englisch:** Namen von Funktionen, Variablen, Klassen, Konstanten, Dateien, Ordnern,
  Kommandozeilen-Optionen und JSON-Schlüsseln. Auch in Code-Beispielen in der Doku.
- **Deutsch:** Kommentare, Docstrings, Doku (`README.md`, `docs/`), Commit-Messages und Texte,
  die der Nutzer sieht (Ausgaben von Skripten, Bauteilnamen in FreeCAD wie „Front Vorderseite“).
- **Begriffe:** Eine **Baugruppe** (z. B. Besteckeinsatz, `group`) besteht aus **Bauteilen**
  (z. B. Unterteiler 1, `part`). Im Code englisch, in Texten deutsch.
- **Datenlisten im Code wie eine Tabelle ausrichten** (z. B. `PLATES` in `drawer/model.py`): ein
  Eintrag pro Zeile, gleiche Informationen untereinander, Kopfzeile als Kommentar.
- Bestehende deutsche Bezeichner (z. B. `MATERIALDICKE`, `FRONT_BREITE` in `drawer/workpiece.py`)
  nicht nebenbei umbenennen. Sie werden beim Neuaufbau ersetzt oder in einem eigenen, abgesprochenen
  Schritt umbenannt.

## Namensschema für Bauteil-Klassen

Entschieden und umgesetzt 2026-12-11. Neue Klassen folgen diesem Schema. Seit der Umstellung auf
den Neuaufbau (2026-12-13) sind die Platten Einträge in Tabellen (`PLATES` in `drawer/model.py`)
statt Klassen; geblieben sind `front.HandleRecess`, `front.PushButtonCutout` und `front.PushButton`.

- **Kein Präfix pro Baugruppe im Klassennamen** (nicht `CutleryTrayBasePlate`). Stattdessen ein
  Unterpaket pro Baugruppe in `drawer/`; der Ordner liefert den Zusammenhang:
  `drawer/body/` (Schubladenkörper), `drawer/front/` (Front inkl. Drücker),
  `drawer/cutlery_tray/` (Besteckeinsatz). Damals in `PARTS`: `body.BasePlate`,
  `cutlery_tray.Divider`. Seit der Umstellung gibt es nur noch `drawer/front/`.
- Gleiche Klassennamen in verschiedenen Unterpaketen sind erlaubt (`body.BasePlate`, `cutlery_tray.BasePlate`).
- Durchgängige Begriffe: `Wall` für Wände, `Back` für hinten (nicht `Rear`), `Panel` für die
  Front-Platten, `Cutout`/`Recess` für Ausschnitte, `SideWall` statt `Sidewall`.
- Dateiname = Klassenname in snake_case (`LeftSideWall` → `left_side_wall.py`).
- Die Bauteilnamen in FreeCAD (deutsch, heute in `PLATES` und `OTHER_PARTS`) ändern sich dabei nicht.

Zuordnung bisher → neu (für alte Commits und `docs/REVIEW.md`):

| Bisher                           | Neu                                  | Bauteil                                   |
| -------------------------------- | ------------------------------------ | ----------------------------------------- |
| `DrawerBody`                     | `body.BasePlate`                     | Schubladenkörper Grundplatte              |
| `BodyLeftSidewall`               | `body.LeftSideWall`                  | Linke Seitenwand                          |
| `BodyRightSidewall`              | `body.RightSideWall`                 | Rechte Seitenwand                         |
| `BodyPartitionWall`              | `body.PartitionWall`                 | Trennwand                                 |
| `BodyLeftSidewallRightExtension` | `body.RightExtensionLeftWall`        | Linke Seitenwand der rechten Verlängerung |
| `BodyCenterRear`                 | `body.CenterBackWall`                | Mittlere Rückseite                        |
| `BodyLeftRear`                   | `body.LeftBackWall`                  | Linke Rückseite                           |
| `BodyRightRear`                  | `body.RightBackWall`                 | Rechte Rückseite                          |
| `Front`                          | `front.OuterPanel`                   | Front Vorderseite                         |
| `FrontRear`                      | `front.InnerPanel`                   | Front Rückseite                           |
| `FrontLeftFace`                  | `front.LeftEnd`                      | Front Stirnseite links                    |
| `FrontRightFace`                 | `front.RightEnd`                     | Front Stirnseite rechts                   |
| `FrontCover`                     | `front.Cover`                        | Front Deckel                              |
| `FrontHandle`                    | `front.HandleRecess`                 | Griffmulde (Ausschnitt)                   |
| `FrontPushbuttonHole`            | `front.PushButtonCutout`             | Drücker-Aussparung vorne                  |
| `FrontRearPushbuttonHole`        | `front.InnerPushButtonCutout`        | Drücker-Aussparung hinten                 |
| `FrontPatern`                    | `front.Pattern`                      | Muster (nicht verwendet)                  |
| `Pushbutton`                     | `front.PushButton`                   | Drücker                                   |
| `CutleryTrayBasePlate`           | `cutlery_tray.BasePlate`             | Besteckträger Grundplatte                 |
| `CutleryTrayLeftSidewall`        | `cutlery_tray.LeftWall`              | Linke Seitenwand                          |
| `CutleryTrayRightSidewall`       | `cutlery_tray.RightWall`             | Rechte Seitenwand                         |
| `CutleryTrayFrontSidewall`       | `cutlery_tray.FrontWall`             | Vordere Seitenwand                        |
| `CutleryTrayBackSidewall`        | `cutlery_tray.BackWall`              | Hintere Seitenwand                        |
| `CutleryTrayDivider`             | `cutlery_tray.Divider`               | Unterteiler                               |

Die Geometrie blieb beim Umbenennen gleich. Die Bauteilnamen wurden dabei aber teilweise
kleingeschrieben, ohne die Referenz nachzuführen (`docs/REVIEW.md` Nr. 9, erledigt).

## Git

- **Normalfall direkt auf `main`** committen, auch bei grösseren Änderungen. Vor jedem Commit,
  der Geometrie oder Bauteile betrifft, `scripts/check.py` laufen lassen.
- **Nach grösseren, abgeschlossenen Änderungen ein Tag setzen**, wenn `check.py` besteht:
  annotiert, fortlaufend nummeriert, Beschreibung deutsch (`git tag -a v0.4 -m "…"`).
  `v1.0` erst, wenn die Schublade gebaut ist. Bisher: `v0.1` FreeCAD 0.21, `v0.2` Migration auf
  26.3, `v0.3` Prüfskript, `v0.4` Klassen umbenannt, `v0.5` Neuaufbau (`git tag -n1` zeigt alle).
- **Branch nur für Experimente**, bei denen offen ist, ob sie funktionieren (z. B. Prototyp für den
  Neuaufbau). Zusammenführen lokal (`git merge`), kein Pull Request, ausser er wird ausdrücklich
  gewünscht. Auf Wunsch vorher ein Review mit `/code-review`.
- Vor jedem Commit die Commit-Message vorschlagen und die Zusage abwarten. Tags vorschlagen und
  Commits wie Tags nur nach Zusage pushen (Tags einzeln: `git push origin v0.4`).

## FreeCAD und Ausführung

- FreeCAD 26.3 (Python 3.13, PySide6) unter `C:\Program Files\FreeCAD 26.3`.
- Ein System-Python ist nicht installiert. Python-Code läuft mit
  `C:\Program Files\FreeCAD 26.3\bin\python.exe` oder `freecadcmd.exe` (gleicher Ordner).
- Geometrie-Änderungen mit `scripts/check.py` prüfen (siehe `docs/PRUEFUNG.md`), über
  `python.exe`, nicht `freecadcmd` (dort erscheint die Ausgabe nicht zuverlässig). Die Referenz
  (`tests/reference.json`) nur nach Zusage neu schreiben (`--write-reference`).
- In Hauptskripten `import FreeCAD` vor allen anderen Imports: FreeCAD 26.3 entfernt beim Import
  vorher importierte Module (z. B. `time`) aus dem Namensraum des Hauptskripts.
- Teile, die zum Modell gehören, stehen nur in `drawer/model.py` (`PLATES`, `OTHER_PARTS`, `JOINTS`).
- Bauteilnamen mit echten Umlauten schreiben (ä, ö, ü), nicht ae/oe/ue: In FreeCAD 26.3 getestet
  (Name, Beschriftung, Speichern/Öffnen). Beim Anlegen von Objekten zusätzlich `Label` setzen,
  sonst zeigt FreeCAD Leerzeichen als `_`.
- Neuer Code verwendet keine Qt/GUI, ausser er dient ausdrücklich der Anzeige
  (entschiedener Startweg: Variante 1 in `docs/VORSCHLAEGE.md`).

## Projektstruktur und Doku

- `drawer/`: das Modell (Paket, relative Imports): `model.py` (Tabellen), `joints.py`, `flat.py`,
  `front_pattern.py`, `workpiece.py` (Masse); Klassen, die nicht aus Quadern bestehen, im Unterpaket
  ihrer Baugruppe (bisher nur `front/`). `scripts/`: Startskripte (nehmen den
  Projektordner selbst in `sys.path` auf). `docs/`: Notizen. `output/`: erzeugte Dateien, nicht im
  Repository.
- Entscheidungen und Pläne in `docs/VORSCHLAEGE.md` festhalten, Review-Befunde in `docs/REVIEW.md`,
  das Prüfkonzept in `docs/PRUEFUNG.md`. Erledigte Punkte dort als erledigt markieren statt löschen.
- Bei Änderungen an Struktur oder Startweg das `README.md` nachführen.
