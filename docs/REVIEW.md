# Code-Review: Branch `migration/freecad-26.3`

Stand: 2026-12-09, Commit `8ad015f`. Nur durch Lesen geprüft, nicht in FreeCAD 26.3 ausgeführt.
Fehler 1 und 2 sind behoben (Commit `e9089d6`, PR #3); der Rest ist noch offen.
`Clone_Convert.py` wurde inzwischen gelöscht; die Punkte dazu sind damit erledigt.

## Fehler

### 1. ✅ Behoben: `shapes` wird von allen Werkstücken geteilt (`workpiece.py:16`, `:73`)
`shapes = dict()` ist ein Klassenattribut: Alle Objekte teilen dasselbe Dictionary, und jedes
`__init__` leert es mit `self.shapes.clear()` für alle.
- `Front.draw()` (`front.py:47`, `:58`) und `FrontRear.draw()` erzeugen `FrontHandle` und
  `FrontPushbuttonHole` und löschen dabei die Finger-Ausschnitte der Front.
- Funktioniert heute nur wegen der Reihenfolge (Ausschnitt-Schleife läuft vor den inneren
  Objekten, `main.py` liest direkt nach `draw()` aus). Bei anderer Reihenfolge schneidet ein Teil
  die Ausschnitte eines anderen mit aus.
- **Fix:** `self.shapes = {}` in `__init__`, Klassenattribut entfernen.
- **Behoben** in `e9089d6` (PR #3). Mit `freecadcmd` (FreeCAD 26.3) geprüft: Volumen und Lage aller
  14 Teile aus `main.py` unverändert. Der alte Code bricht mit „Null shape“ ab, wenn man erst alle
  Teile erzeugt und dann zeichnet; der neue nicht.

### 2. ✅ Behoben: `_translate` mit zu wenig Argumenten (`Clone_Convert.py:661`)
`_translate("MainWindow", "Help")` übergibt 2 statt 3 Argumente → `TypeError` in
`retranslateUi`, das Makro bricht beim Öffnen ab (unabhängig von der FreeCAD-Version).
- **Fix:** `None` als drittes Argument oder `disambig=None` als Standardwert.
- **Behoben** in `e9089d6` (PR #3): `None` als drittes Argument. Nicht in der FreeCAD-Oberfläche getestet.

### 3. `Pushbutton.get_dimension()` kann nicht funktionieren (`pushbuttom.py:183`)
Aus `FrontPatern` kopiert; verwendet `number_x`, `Q1_AUSSEN`, `STRUKTUR_DICKE`, die es in
`Pushbutton` nicht gibt → `AttributeError`.
- **Fix:** Methode löschen.

### 4. Ergebnis von `makeFillet` geht verloren (`pushbuttom.py:37`)
`outline.makeFillet(1, outline.Edges)` gibt eine neue Form zurück, die nicht gespeichert wird.
`draw_outline_rect` wird derzeit nicht aufgerufen.
- **Fix:** `outline = outline.makeFillet(...)` oder Methode entfernen.

## Hinweise zur Migration

- PySide-Wrapper, `exec()`, `fitAll()` und Signal-Umstellung per Lambda sind korrekt. In
  `Clone_Convert.py` sind keine Qt5-Aufrufe (`SIGNAL`, `exec_`, `QObject.connect`) mehr übrig.
- Versionsprüfung (`Clone_Convert.py:21`): Tupel-Vergleich richtig. `int()` würde bei
  Versionsangaben wie `"3dev"` scheitern (bei offiziellen Releases kein Problem).
- `QT_PLUGIN_PATH`-Workaround:
  - steht doppelt in `main.py` und `main_print.py` → in ein Modul auslagern (z. B. `freecad_env.py`);
  - wegen `setdefault` wirkungslos, wenn die Variable schon gesetzt ist; falls gewollt, im
    Kommentar festhalten.
- Kommentar in `notebook.py` (FreeCAD entfernt `math` aus dem Namensraum): ungewöhnlich,
  `workpiece.py` importiert `math` problemlos vor FreeCAD. Issue-Nummer ergänzen oder streichen.
  Nebenbei: `v1.normalize()` verändert `v1` selbst.
- `.idea/vcs.xml` neu im Commit; `.idea/` steht nicht in `.gitignore`.

## Wartbarkeit (optional)

- `main.py`: derselbe 8-Zeilen-Block 13× (plus 9 auskommentierte). Hilfsfunktion:
  ```python
  def add_part(doc, part):
      part.draw()
      shape = part.extrude(part.shapes[part.name])
      shape.Placement = shape.Placement.multiply(part.move_to_final_position())
      doc.addObject("Part::Feature", part.name).Shape = shape
  ```
  Teile als Liste; Besteckeinsatz per Flag statt auskommentiert.
- `Pushbutton.draw_outline`: 12× dasselbe `_round_vertex`-Muster → Schleife über Punkt- und
  Radius-Liste.
- `_round_vertex`: `assert` (mit `python -O` abgeschaltet) durch `ValueError` ersetzen;
  `delta_length` wird in `workpiece.py:224` doppelt berechnet.
- `START_VECTOR` ist ein veränderbarer `App.Vector` auf Klassenebene; `v01 = self.START_VECTOR`
  ist keine Kopie. Eine Zuweisung wie `v01.x = …` würde alle Teile verschieben.
- Aufräumen:
  - ungenutzte Imports (`FrontPatern`, `Cutlery*` in `main_print.py`; `Draft`, `Sketcher`, `Gui`
    in `pushbuttom.py` / `front_patern.py`);
  - toter Code nach `sys.exit(...)`;
  - falsche Kommentare ("Do nothing" in `move()`, "Drehe 180°" bei 45° in `front_patern.py:148`);
  - Tippfehler in Dateinamen (`pushbuttom`, `patern`).

## Empfehlung

~~Vor dem Merge **1** und **2** beheben (je eine Zeile)~~ – erledigt. Rest bei Gelegenheit.
