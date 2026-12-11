# Regeln für dieses Projekt (KitchenDrawer)

Ergänzt die persönlichen Regeln in `~/.claude/CLAUDE.md` (die gelten weiterhin, insbesondere:
nie ohne ausdrückliche Zusage committen oder pushen, keine Co-Authored-By-Zeile, kein Worktree).

## Sprache

- **Code auf Englisch:** Namen von Funktionen, Variablen, Klassen, Konstanten, Dateien, Ordnern,
  Kommandozeilen-Optionen und JSON-Schlüsseln. Auch in Code-Beispielen in der Doku.
- **Deutsch:** Kommentare, Docstrings, Doku (`README.md`, `docs/`), Commit-Messages und Texte,
  die der Nutzer sieht (Ausgaben von Skripten, Objektnamen in FreeCAD wie „Front Vorderseite“).
- Bestehende deutsche Bezeichner (z. B. `MATERIALDICKE`, `FRONT_BREITE` in `drawer/workpiece.py`)
  nicht nebenbei umbenennen. Sie werden beim Neuaufbau ersetzt oder in einem eigenen, abgesprochenen
  Schritt umbenannt.

## Git

- **Kleine Änderungen** (z. B. Doku) direkt auf `main` committen.
- **Grössere Änderungen** (Code umbauen, Dateien verschieben, neue Funktionen) auf einem eigenen
  Branch; zusammengeführt wird per Pull Request auf GitHub.
- Vor jedem Commit die Commit-Message vorschlagen und die Zusage abwarten.

## FreeCAD und Ausführung

- FreeCAD 26.3 (Python 3.13, PySide6) unter `C:\Program Files\FreeCAD 26.3`.
- Ein System-Python ist nicht installiert. Python-Code läuft mit
  `C:\Program Files\FreeCAD 26.3\bin\python.exe` oder `freecadcmd.exe` (gleicher Ordner).
- Geometrie-Änderungen ohne Fenster mit `freecadcmd` prüfen: Teile erzeugen und Volumen und
  Bounding Box mit dem Stand vor der Änderung vergleichen. Sobald `scripts/check.py` existiert
  (siehe `docs/PRUEFUNG.md`), stattdessen dieses verwenden.
- Neuer Code verwendet keine Qt/GUI, ausser er dient ausdrücklich der Anzeige
  (entschiedener Startweg: Variante 1 in `docs/VORSCHLAEGE.md`).

## Projektstruktur und Doku

- `drawer/`: Bauteile (Paket, relative Imports). `scripts/`: Startskripte (nehmen den
  Projektordner selbst in `sys.path` auf). `docs/`: Notizen. `output/`: erzeugte Dateien, nicht im
  Repository.
- Entscheidungen und Pläne in `docs/VORSCHLAEGE.md` festhalten, Review-Befunde in `docs/REVIEW.md`,
  das Prüfkonzept in `docs/PRUEFUNG.md`. Erledigte Punkte dort als erledigt markieren statt löschen.
- Bei Änderungen an Struktur oder Startweg das `README.md` nachführen.
