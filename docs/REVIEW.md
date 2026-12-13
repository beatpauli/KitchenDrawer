# Code-Review: Branch `migration/freecad-26.3`

Stand: 2026-12-09, Commit `8ad015f`. Nur durch Lesen geprüft, nicht in FreeCAD 26.3 ausgeführt.
**Stand 2026-12-13:** Alle neun Fehler sind erledigt. Bei den Hinweisen und der Wartbarkeit ist
jeder Punkt markiert: ✅ erledigt, ➖ entfallen (Datei oder Code gibt es nicht mehr) oder offen.
`Clone_Convert.py` wurde inzwischen gelöscht; die Punkte dazu sind damit entfallen.
Fehler 1–4 und die übrigen Abschnitte verwenden die damaligen Klassen- und Dateinamen; seit der
Umbenennung (2026-12-11) gelten die neuen Namen, Zuordnung in `CLAUDE.md`. Seit der Umstellung auf
den Neuaufbau (2026-12-13) gibt es die meisten dieser Klassen nicht mehr; geblieben sind
`front.HandleRecess`, `front.PushButtonCutout` und `front.PushButton`.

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

### 3. ✅ Erledigt: `Pushbutton.get_dimension()` kann nicht funktionieren (`pushbuttom.py:183`)
Aus `FrontPatern` kopiert; verwendet `number_x`, `Q1_AUSSEN`, `STRUKTUR_DICKE`, die es in
`Pushbutton` nicht gibt → `AttributeError`.
- **Fix:** Methode löschen.
- **Erledigt** (2026-12-13): Dieselbe kaputte Kopie steckte auch in `PushButtonCutout` und
  `HandleRecess`. Alle drei entfernt (`drawer/front/`); keine wurde aufgerufen.

### 4. ✅ Erledigt: Ergebnis von `makeFillet` geht verloren (`pushbuttom.py:37`)
`outline.makeFillet(1, outline.Edges)` gibt eine neue Form zurück, die nicht gespeichert wird.
`draw_outline_rect` wird derzeit nicht aufgerufen.
- **Fix:** `outline = outline.makeFillet(...)` oder Methode entfernen.
- **Erledigt** (2026-12-13): `draw_outline_rect` entfernt; der Drücker wird mit `draw_outline`
  gezeichnet.

### Von `scripts/check.py` gefundene Überschneidungen (2026-12-11)

Beim ersten Lauf der Prüfung gefunden (Details in `docs/PRUEFUNG.md`). Alle drei sind **Fehler**,
werden aber **noch nicht korrigiert**. Bis dahin stehen sie in `tests/allowed_overlaps.json`, damit
die Prüfung neue Fehler zuverlässig meldet; `check.py` zeigt sie weiterhin als „ERLAUBT“ an. Nach
der Korrektur den Eintrag dort entfernen (sonst meldet `check.py` ihn als veraltet).

### 5. ✅ Durch den Neuaufbau erledigt: Drücker geht durch die Rückseite der Front (`front/inner_panel.py`)
Front Rückseite × Drücker: 27,000 mm³ bei x 35,5–38,5, y 12–15, z 59,9–62,9. Der Stössel (3×3 mm)
ragt durch die Rückseite; die Aussparung `front.InnerPushButtonCutout` ist in `front/inner_panel.py`
auskommentiert.
- **Fix:** Aussparung in der Rückseite der Front wieder aktivieren bzw. korrigieren.
- **Vermutete Ursache** (gefunden im Prototyp, 2026-12-12): Das linke Schraubenloch der Aussparung
  (Ø 4,5 mm bei x 23,75–28,25) schneidet in den Zapfen der linken Seitenwand (x 22,85–25,85). Der
  Prototyp lässt die Schraubenlöcher deshalb vorerst weg (siehe `docs/VORSCHLAEGE.md`, Prototyp
  Schritt 2).
- **Erledigt** mit der Umstellung (2026-12-13): Das Modell schneidet das Loch für den Stössel aus
  der Rückseite (`push_button_inner_cutout` in `drawer/model.py`); der Eintrag in
  `tests/allowed_overlaps.json` ist entfernt. **Offen** bleiben die Schraubenlöcher.
- **Schraubenlöcher erledigt** (2026-12-13): Der Verschluss (PushLock,
  `docs/Besteckschublade_PushLock.svg`) ist 31 mm breit und wird innen auf die Rückseite
  geschraubt (M4). Er reicht 15,5 mm links über die Mitte; bei x = 37 ragte er 4,35 mm in die linke
  Seitenwand. Der Drücker sitzt jetzt bei x = 43 mm (`DRUECKER_X_POS`, 1,65 mm Abstand zur Wand),
  die Löcher schneidet `push_button_screw_holes` in `drawer/model.py`.

### 6. ✅ Erledigt: Aussparung in der Front minimal zu klein für den Drücker (`front/push_button_cutout.py`, `front/push_button.py`)
Front Vorderseite × Drücker: 0,206 mm³ bei x 31,6–42,4, y 2,6–3,0, z 59,9–62,9. Sehr dünner
Streifen an der Innenseite der Front; vermutlich passen die Rundungen von Aussparung und Drücker
nicht genau zueinander.
- **Fix:** Kontur der Aussparung und des Drückers vergleichen und angleichen.
- **Ursache** (2026-12-13): Zwei Dinge zusammen. Der Schlitz in der Vorderseite war genau so gross
  wie der Drücker (10 × 3 mm, ohne Spiel), ebenso das Loch für den Stössel (3 × 3 mm). Und der
  Drücker hatte auch in den beiden Innenecken zwischen Körper und Anschlag Rundungen von 0,4 mm;
  dieses Material ragte an der Innenseite der Vorderseite in den Schlitz. Spiel allein hätte nicht
  gereicht: Erst ab 0,4 mm pro Seite wäre die Überschneidung verschwunden.
- **Erledigt** (2026-12-13): Schlitz und Stössel-Loch in Breite und Höhe 0,1 mm grösser als der
  Drücker (`PUSH_BUTTON_PLAY` in `drawer/model.py`, Entscheid: 0,1 statt 0,2 mm), die beiden
  Innenecken des Drückers ohne Rundung (`front/push_button.py`), damit der Anschlag satt anliegt.
  Der Eintrag in `tests/allowed_overlaps.json` ist entfernt.

### 7. ✅ Durch den Neuaufbau erledigt: Fingerverbindung Besteckeinsatz Grundplatte/Hintere Seitenwand passt nicht (`cutlery_tray/base_plate.py`, `cutlery_tray/back_wall.py`)
Besteckträger Grundplatte × Besteckträger Hintere Seitenwand: 1075,500 mm³ bei x 190,6–424,2,
y 273–276, z 40–43. Etwa die Hälfte der Verbindung (233,6 × 3 × 3 mm = 2102 mm³) überlappt:
Finger und Aussparungen der beiden Teile liegen an dieser Kante an denselben Stellen.
- **Fix:** `PartIdentifier` bzw. Fingerausschnitte an dieser Kante der beiden Teile prüfen.
- Im Prototyp (2026-12-12) tritt der Fehler nicht auf: Dort entstehen beide Seiten einer Verbindung
  aus denselben Stücken.
- **Erledigt** mit der Umstellung (2026-12-13): Die Klassen gibt es nicht mehr; der Eintrag in
  `tests/allowed_overlaps.json` ist entfernt.

### 8. ✅ Erledigt: Umriss um den Drücker-Schlitz nicht zentriert (`front/push_button_cutout.py`)
Gefunden 2026-12-13 beim Einbau des Musters in den Prototyp. `PushButtonCutout.draw_outline`
zeichnet den Umriss (Langloch 19 × 9 mm), um den das Muster einen Rand frei lässt, ab dem
Mittelpunkt des Schlitzes nach rechts: Er reicht von x −4,5 bis +14,5 mm statt von −9,5 bis
+9,5 mm. Der Schlitz (−5 bis +5 mm) ragt links aus dem Umriss; Löcher des Musters schneiden in den
Schlitz. Im bestehenden Modell wirkungslos, weil das Muster dort auskommentiert ist.
- **Fix:** Umriss um die Hälfte seines geraden Stücks (5 mm) nach links verschieben. Im Prototyp
  so umgesetzt, seit der Umstellung in `pattern_keep_free` in `drawer/model.py`. Die Klasse
  `PushButtonCutout` selbst ist unverändert.
- **Erledigt** (2026-12-13) an der Ursache: `draw_outline` zeichnet das Langloch zentriert um
  `START_VECTOR`; die Verschiebung in `pattern_keep_free` ist entfernt. Das Muster bleibt Loch für
  Loch gleich (868 Löcher, 11 283,2 mm²), die Bilder in `MUSTER.md` byteweise. Dabei entfernt:
  `draw_cutout`, seit der Umstellung unbenutzt (den Schlitz erzeugt `push_button_slot`).

### 9. ✅ Erledigt: `check.py` besteht auf `main` (`v0.4`) nicht: Bauteilnamen geändert, Referenz nicht
Gefunden 2026-12-13 bei der Umstellung. Beim Umbenennen der Klassen (Commit `b3e3162`, Tag `v0.4`)
wurden in `PARTS` auch Bauteilnamen kleingeschrieben („Schubladenkörper Rechte Seitenwand“ →
„Schubladenkörper rechte Seitenwand“, ebenso bei weiteren Wänden des Körpers und des
Besteckeinsatzes). `tests/reference.json` und `tests/allowed_overlaps.json` enthalten noch die alte
Schreibweise. `check.py` meldet deshalb auf `main` zehn „neue Teile“, neun fehlende und eine
Überschneidung, die nicht mehr als erlaubt erkannt wird. Die Geometrie ist unverändert. Die Angabe
„`check.py` besteht ohne Referenzänderung“ im Commit und in `VORSCHLAEGE.md` trifft damit nicht zu.
- **Erledigt** mit der Umstellung: Das neue Modell übernimmt die kleingeschriebenen Namen; die
  Referenz wird neu geschrieben. Auf `main` selbst bleibt der Fehler, bis der Branch
  `experiment/prototype` zusammengeführt ist.
- **Auch auf `main` erledigt** seit dem Zusammenführen (Tag `v0.5`): `check.py` besteht.

## Hinweise zur Migration

- ➖ PySide-Wrapper, `exec()`, `fitAll()` und Signal-Umstellung per Lambda sind korrekt. In
  `Clone_Convert.py` sind keine Qt5-Aufrufe (`SIGNAL`, `exec_`, `QObject.connect`) mehr übrig.
  *Entfallen: `Clone_Convert.py` gelöscht.*
- ➖ Versionsprüfung (`Clone_Convert.py:21`): Tupel-Vergleich richtig. `int()` würde bei
  Versionsangaben wie `"3dev"` scheitern (bei offiziellen Releases kein Problem).
  *Entfallen: `Clone_Convert.py` gelöscht.*
- `QT_PLUGIN_PATH`-Workaround:
  - ➖ steht doppelt in `main.py` und `main_print.py` → in ein Modul auslagern (z. B.
    `freecad_env.py`). *Entfallen: `main_print.py` gelöscht, er steht nur noch in `main.py`.*
  - ✅ wegen `setdefault` wirkungslos, wenn die Variable schon gesetzt ist; falls gewollt,
    im Kommentar festhalten (`scripts/main.py`). *Erledigt 2026-12-13: Kommentar ergänzt, gewollt.*
- ✅ Kommentar in `notebook.py` (FreeCAD entfernt `math` aus dem Namensraum): ungewöhnlich,
  `workpiece.py` importiert `math` problemlos vor FreeCAD. Issue-Nummer ergänzen oder streichen.
  Nebenbei: `v1.normalize()` verändert `v1` selbst.
  **Korrektur (2026-12-11):** Der Kommentar war richtig. Beim ersten Lauf von `scripts/check.py`
  fehlte das vorher importierte Modul `time` nach `import FreeCAD` (gilt für das Hauptskript, nicht
  für importierte Module wie `workpiece.py`). `notebook.py` ist inzwischen gelöscht; die Regel steht
  in `CLAUDE.md` und `docs/PRUEFUNG.md`.
- ✅ `.idea/vcs.xml` neu im Commit; `.idea/` steht nicht in `.gitignore`.
  *Erledigt: `.idea/` steht in `.gitignore` und ist nicht mehr im Repository.*

## Wartbarkeit (optional)

Seit der Umstellung auf den Neuaufbau (2026-12-13) betreffen die offenen Punkte nur noch die drei
Klassen in `drawer/front/` und `_round_vertex` in `drawer/workpiece.py`, das sie verwenden.

- ➖ `main.py`: derselbe 8-Zeilen-Block 13× (plus 9 auskommentierte). Hilfsfunktion `add_part`,
  Teile als Liste, Besteckeinsatz per Flag statt auskommentiert.
  *Entfallen: `main.py` ruft `build_parts()` auf; Teile stehen als Tabellen in `drawer/model.py`,
  der Besteckeinsatz wird über `GROUPS` gewählt.*
- ✅ `PushButton.draw_outline`: 12× dasselbe `_round_vertex`-Muster (seit Fehler Nr. 6
  10×, zwei Ecken ohne Rundung) → Schleife über Punkt- und Radius-Liste.
  *Erledigt 2026-12-13: Eckpunkte mit Radius als Tabelle, Rundungen in einer Schleife; Umriss
  nachweislich gleich (Fläche, Eckpunkte, Kanten).*
- ✅ `_round_vertex`: `assert` (mit `python -O` abgeschaltet) durch `ValueError` ersetzen;
  `delta_length` doppelt berechnet. *Erledigt 2026-12-13: `ValueError`; im vierten Zweig stand die
  Berechnung tatsächlich doppelt (meine Notiz vom selben Tag „trifft nicht zu“ war falsch), entfernt.*
- ✅ `START_VECTOR` ist ein veränderbarer `App.Vector` auf Klassenebene; `v01 = self.START_VECTOR`
  ist keine Kopie. Eine Zuweisung wie `v01.x = …` würde alle Teile verschieben.
  *Erledigt 2026-12-13: Property, die bei jedem Zugriff einen neuen Vektor liefert.*
- Aufräumen:
  - ungenutzte Imports: ➖ `FrontPatern`, `Cutlery*` in `main_print.py` (gelöscht);
    ✅ `Draft`, `Sketcher`, `FreeCADGui as Gui` (und `math` in `push_button.py`) in
    `front/push_button.py`, `front/push_button_cutout.py` und `front/handle_recess.py` entfernt;
  - ✅ toter Code nach `sys.exit(...)`: keiner mehr vorhanden;
  - falsche Kommentare: ✅ „Do nothing“ in `move()` und `move_to_final_position()` der drei
    Klassen in `drawer/front/` durch zutreffende Kommentare ersetzt; ➖ „Drehe 180°“ bei 45° in `front_patern.py:148` (gelöscht);
  - ✅ Tippfehler in Dateinamen (`pushbuttom`, `patern`): mit der Umbenennung behoben.
  - ✅ toter Code in `drawer/workpiece.py` (gefunden 2026-12-13): `_cut_finger` und `PartIdentifier`,
    das alte Verfahren für die Finger, seit dem Neuaufbau unbenutzt; entfernt.

## Empfehlung

~~Vor dem Merge **1** und **2** beheben (je eine Zeile)~~ – erledigt. Alle Fehler sind behoben
(2026-12-13), ebenso die Punkte zur Wartbarkeit.
