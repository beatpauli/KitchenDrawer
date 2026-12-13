# Prüfskript: Funktionsweise und Umsetzung

Stand: 2026-12-11. **Umgesetzt** (`scripts/check.py`, `drawer/model.py`). Der erste Lauf fand drei
Überschneidungen; alle sind Fehler, die später korrigiert werden (siehe Abschnitt 5). Entspricht
Schritt 4 des Plans in
[`VORSCHLAEGE.md`](VORSCHLAEGE.md).

**2026-12-13: auf den Neuaufbau umgestellt.** Die Abschnitte 1–5 beschreiben die erste Umsetzung mit
einer Klasse pro Bauteil (`PARTS`). Was sich mit der Umstellung geändert hat, steht in
[Abschnitt 7](#7-umstellung-auf-den-neuaufbau-2026-12-13).

## Zweck

Ein Skript erzeugt das ganze Modell **ohne FreeCAD-Fenster** und prüft automatisch, ob es stimmt.
Es ersetzt das Durchschauen in der GUI nach einer FreeCAD-Migration, einem Umbau oder einer
Massänderung, und es ist die wichtigste Kontrolle für den geplanten Neuaufbau der
Fingerverbindungen.

Ergebnis: eine Zeile pro Teil (OK / Fehler), eine Zusammenfassung und ein Exit-Code
(`0` = alles in Ordnung, `1` = mindestens ein Fehler).

## Überblick

```
drawer/model.py              Welche Teile gehören zum Modell (eine Liste, von main.py und Prüfung genutzt)
scripts/check.py             Erzeugt alle Teile, führt die vier Prüfungen aus, meldet das Ergebnis
tests/reference.json         Referenzwerte pro Teil (vom Skript geschrieben, nicht von Hand)
tests/allowed_overlaps.json  Erlaubte Überschneidungen mit Begründung (von Hand gepflegt)
```

## 1. Gemeinsame Teileliste: `drawer/model.py`

Früher stand in `scripts/main.py` für jedes Teil ein eigener 8-Zeilen-Block. Hätte das Prüfskript
diese Blöcke kopiert, könnten Prüfung und Modell auseinanderlaufen. Deshalb steht die Liste an
einer Stelle:

```python
@dataclass(frozen=True)
class PartSpec:
    group: str          # Baugruppe, z. B. DRAWER oder CUTLERY_TRAY
    cls: type           # Python-Klasse, die das Teil zeichnet und positioniert (Unterklasse von Workpiece)
    index: int | None   # nur bei mehrfach vorhandenen Teilen: welches (Unterteiler: 0, 1, 2), sonst None
    part_name: str      # Bauteilname in FreeCAD, zugleich Schlüssel in tests/reference.json

PARTS = (
    #     Baugruppe        Python-Klasse                Index Bauteilname
    PartSpec(DRAWER,       body.BasePlate,              None, "Schubladenkörper Grundplatte"),
    PartSpec(DRAWER,       front.OuterPanel,            None, "Front Vorderseite"),
    ...
    PartSpec(CUTLERY_TRAY, cutlery_tray.Divider,        0,    "Besteckträger Unterteiler 1"),
    ...
)

def build_parts(groups=(DRAWER,)):
    """Erzeugt alle Teile der angegebenen Gruppen. Gibt eine Liste von (group, part_name, shape) zurück."""
```

Die Liste ist wie eine Tabelle ausgerichtet: gleiche Informationen stehen untereinander. Begriffe:
Eine **Baugruppe** (z. B. Besteckeinsatz) besteht aus **Bauteilen** (z. B. Unterteiler 1).

Beispiel `PartSpec(CUTLERY_TRAY, cutlery_tray.Divider, 0, "Besteckträger Unterteiler 1")`:
`build_part()` ruft `cutlery_tray.Divider("Besteckträger Unterteiler 1", 0)` auf; die `0` ist der
Index in `BESTECKEINSATZ_POS_TRENNWAND` (Position des Unterteilers). Teile mit `index` = `None`
werden nur mit dem Bauteilnamen erzeugt. `cls` steht für „class“ (`class` selbst ist in Python als Name
nicht erlaubt).

`build_part` macht pro Teil genau das, was früher in `main.py` stand: `draw()`, `extrude()`,
`move_to_final_position()` auf die `Placement` anwenden. Die Bauteilnamen entsprechen den bisherigen
Namen in `main.py`.

Zwei Gruppen:

- **`drawer`**: die 14 Teile, die `main.py` heute anzeigt (Grundplatte, Front mit
  Vorder-/Rückseite, Stirnseiten und Deckel, Seiten-, Trenn- und Rückwände, Verlängerung, Drücker).
- **`cutlery_tray`**: die 8 Teile, die in `main.py` auskommentiert sind (Grundplatte, vier
  Seitenwände, drei Unterteiler).

Die Prüfung nimmt **beide Gruppen**, damit auch der Besteckeinsatz lauffähig bleibt.
`main.py` zeigt weiterhin nur die Gruppe `drawer` an.

## 2. Die vier Prüfungen

Alle Masse in mm bzw. mm³. Die Toleranzen stehen als Konstanten oben im Skript.

### Prüfung 1: Erzeugung

Jedes Teil wird einzeln in `try/except` erzeugt. Bricht ein Teil ab (z. B. „Null shape“ oder
„Finger size too big for this edge“), wird die Fehlermeldung samt Stelle im Code festgehalten und
**mit den übrigen Teilen weitergemacht**. Ein defektes Teil verdeckt so keine anderen Fehler.
Teile, die nicht erzeugt werden konnten, fallen aus den folgenden Prüfungen heraus.

### Prüfung 2: Gültiger Körper

Pro Teil:

| Bedingung | Warum |
| --- | --- |
| `not shape.isNull()` und `shape.isValid()` | Grundlegend kaputte Geometrie |
| `len(shape.Solids) == 1` | Die Platte ist ein zusammenhängendes Stück. Zerfällt sie durch einen Ausschnitt in Teile, schlägt das an. |
| `shape.Volume > 0` | Leerer Körper |
| Kleinste Abmessung der Bounding Box = `MATERIALDICKE` (± 0,001) | Die Platte ist 3 mm dick und richtig ausgerichtet. Ein vertauschtes Vorzeichen in `move_to_final_position()` würde sie nicht dicker machen, ein falscher Extrusionsweg schon. |

### Prüfung 3: Keine Überschneidungen

Im zusammengesetzten Modell dürfen sich Teile **berühren, aber nicht ineinander ragen**. Bei
korrekten Fingerverbindungen greift jeder Finger genau in seine Aussparung; das gemeinsame Volumen
zweier Platten ist dann null.

Ablauf für jedes Paar von Teilen (bei 22 Teilen 231 Paare):

1. **Schneller Vorfilter:** Überschneiden sich die Bounding Boxes nicht (mit 0,001 mm Spielraum),
   ist das Paar sicher in Ordnung. Das sortiert die meisten Paare ohne Rechenaufwand aus.
2. **Genaue Prüfung:** `a.common(b).Volume`. Liegt es über **0,001 mm³**, gilt das Paar als
   Überschneidung. Die Toleranz fängt Rechenungenauigkeiten an Flächen ab, die sich nur berühren.
3. **Meldung:** Name beider Teile, überlappendes Volumen und die Bounding Box des überlappenden
   Bereichs. Damit findet man die Stelle im Modell sofort.

**Ausnahmen** (`tests/allowed_overlaps.json`): Manche Überschneidungen können gewollt oder bekannt sein,
z. B. der Drücker, der in der Front sitzt, oder die Rückseite der Front, deren Drücker-Aussparung
derzeit auskommentiert ist. Jede Ausnahme ist ein Teilepaar **mit Begründung**:

```json
[
  {"parts": ["Drücker", "Front Rückseite"],
   "reason": "Aussparung in front/inner_panel.py auskommentiert, siehe REVIEW.md"}
]
```

Eine Ausnahme wird als „erlaubt“ gemeldet, nicht verschwiegen. Überschneidet sich ein
eingetragenes Paar **nicht mehr**, kommt ein Hinweis, dass die Ausnahme veraltet ist und
entfernt werden kann.

### Prüfung 4: Vergleich mit der Referenz

Pro Teil werden gespeichert und verglichen:

- Volumen
- Bounding Box (6 Werte: XMin, YMin, ZMin, XMax, YMax, ZMax)
- Anzahl Flächen (fängt z. B. einen zusätzlichen oder fehlenden Finger ab, auch wenn das Volumen
  zufällig gleich bliebe)

Toleranzen: Volumen relativ 1e-6 (mindestens 0,001 mm³), Koordinaten 0,001 mm, Flächenanzahl exakt.
Ausserdem wird gemeldet, wenn ein Teil **neu** ist oder in der Referenz **fehlt**.

Bei einer Abweichung zeigt die Meldung alten und neuen Wert, z. B.
`Volumen 120117.213 -> 119890.400 (-226.813)`.

**Absichtliche Änderungen** (z. B. ein Mass in `workpiece.py` angepasst) bestätigt man mit
`--write-reference`: Das Skript führt alle Prüfungen aus und schreibt die Referenz nur neu,
wenn die Prüfungen 1 und 2 bestanden sind. Die Änderung an `tests/reference.json` ist danach im
Git-Diff sichtbar (ein Teil pro Zeile) und wird mit committet. So ist nachvollziehbar, wann sich
welches Teil geändert hat.

Abweichung vom ersten Entwurf: Überschneidungen (Prüfung 3) verhindern das Schreiben nicht. Sie
hängen nicht von der Referenz ab und werden trotzdem als Fehler gemeldet. Sonst liesse sich die
erste Referenz erst schreiben, wenn alle Überschneidungen geklärt sind.

## 3. Ausgabe

Erfundenes Beispiel, um das Format zu zeigen (die Fehler darin sind nicht echt):

```
Prüfung KitchenDrawer – 22 Teile

Erzeugung / Körper / Referenz
  OK      Schubladenkörper Grundplatte
  OK      Front Vorderseite
  FEHLER  Front Rückseite
          - Volumen 119086.713 -> 118900.000 (-186.713)
  ...

Überschneidungen (231 Paare, 52 genau geprüft)
  ERLAUBT Front Rückseite x Drücker   27.000 mm³  (Aussparung auskommentiert ...)
  FEHLER  Front Vorderseite x Front Stirnseite links   1.800 mm³  bei x 0.0–3.0, y 0.0–3.0, z 12.0–24.0

Ergebnis: 2 Fehler, 1 erlaubte Ausnahme(n), 0 Hinweis(e)
Dauer: 55.0 s (Erzeugung 20.0 s, Überschneidungen 35.0 s)
```

## 4. Ausführen

| Weg | Befehl |
| --- | --- |
| PyCharm | `scripts/check.py` mit dem Interpreter „Python 3.13 (FreeCAD 26.3)“ ausführen |
| Terminal | `"C:\Program Files\FreeCAD 26.3\bin\python.exe" scripts\check.py` |
| Referenz neu schreiben | dasselbe mit `--write-reference` |
| `freecadcmd` | `freecadcmd scripts\check.py` (nur Prüfmodus, siehe unten) |

- Kein Fenster, keine `QApplication`, kein `QT_PLUGIN_PATH`-Workaround: Das Skript importiert nur
  `FreeCAD` und `Part`. Damit ist es zugleich der erste Teil des entschiedenen Startwegs
  (Variante 1, siehe `VORSCHLAEGE.md`).
- **Massgeblich ist der Weg über `python.exe`.** Unter `freecadcmd` (getestet mit 26.3):
  - Das Skript läuft nicht als `"__main__"`, sondern unter seinem Dateinamen (`"check"`);
    `check.py` berücksichtigt das.
  - Der Exit-Code kommt korrekt an.
  - Die Ausgabe erschien im Test nicht, wenn sie umgeleitet wurde.
  - Zusätzliche Argumente deutet `freecadcmd` als Dateien; `--write-reference` daher nur über `python.exe`.
- **FreeCAD zuerst importieren:** FreeCAD 26.3 entfernt beim Import Module wie `time` wieder aus dem
  Namensraum des Hauptskripts, wenn sie vorher importiert wurden (beim ersten Lauf von `check.py`
  aufgetreten). Deshalb steht `import FreeCAD` in `check.py` ganz oben.
- Wie die Startskripte nimmt `check.py` den Projektordner selbst in `sys.path` auf; das
  Arbeitsverzeichnis spielt keine Rolle.
- Laufzeit: etwa 55 s, davon rund 20 s für das Erzeugen der Teile (bestehender Code) und rund 35 s
  für die genaue Überschneidungsprüfung (52 Paare).

## 5. Umsetzung Schritt für Schritt

Auf dem Branch `feature/check-script`.

1. ~~**`drawer/model.py`** mit Teileliste und `build_parts()` anlegen.~~ **Erledigt.** 22 Teile in
   zwei Gruppen (`drawer`, `cutlery_tray`).
2. ~~**`scripts/check.py`** mit den vier Prüfungen.~~ **Erledigt.**
3. ~~**Erste Referenz schreiben** und gegen den bisherigen Code absichern.~~ **Erledigt.** Ein
   separates Skript hat alle 22 Teile wie das bisherige `main.py` direkt aus dem Code auf `main`
   gebaut (ohne `model.py`): Volumen, Bounding Box und Flächenanzahl stimmen bei allen Teilen mit
   `tests/reference.json` überein.
4. ~~**Ersten Lauf auswerten.**~~ **Erledigt**, siehe unten: drei Fehler, als Ausnahmen eingetragen.
5. ~~**`scripts/main.py` auf `build_parts()` umstellen.**~~ **Erledigt.** Ohne Fenster geprüft: Die neue
   Schleife legt dieselben 14 FreeCAD-Objekte an (Name, Beschriftung, Volumen, Flächen) wie das
   bisherige `main.py`; `check.py` besteht den Referenzvergleich. Die auskommentierten Blöcke und
   alten Kommentarreste sind entfernt; der Besteckeinsatz wird über `GROUPS` in `main.py` zugeschaltet.
6. ~~README ergänzen, `VORSCHLAEGE.md` Schritt 4 markieren.~~ **Erledigt.**

### Erster Lauf (2026-12-11): drei Überschneidungen

| Teile | Volumen | Bereich | Einschätzung | Entscheidung |
| --- | --- | --- | --- | --- |
| Front Rückseite × Drücker | 27,000 mm³ | x 35,5–38,5, y 12–15, z 59,9–62,9 | Der Stössel (3×3 mm) geht durch die Rückseite der Front; die Aussparung `front.InnerPushButtonCutout` ist in `front/inner_panel.py` auskommentiert. | Fehler, `REVIEW.md` Nr. 5 |
| Front Vorderseite × Drücker | 0,206 mm³ | x 31,6–42,4, y 2,6–3,0, z 59,9–62,9 | Sehr dünner Streifen an der Innenseite der Front: Die Aussparung in der Front ist an dieser Stelle minimal kleiner als der Drücker (vermutlich unterschiedliche Rundungen). | Fehler, `REVIEW.md` Nr. 6 |
| Besteckträger Grundplatte × Besteckträger Hintere Seitenwand | 1075,500 mm³ | x 190,6–424,2, y 273–276, z 40–43 | Etwa die Hälfte der Verbindung (233,6 × 3 × 3 mm = 2102 mm³) überlappt: Finger und Aussparungen der beiden Teile passen an dieser Kante nicht zueinander. Der Besteckeinsatz wird in `main.py` derzeit nicht angezeigt. | Fehler, `REVIEW.md` Nr. 7 |

**Entscheidung (2026-12-11):** Alle drei sind Fehler, werden aber nicht sofort korrigiert. Bis
dahin stehen sie mit Verweis auf `REVIEW.md` in `tests/allowed_overlaps.json`; `check.py` zeigt
sie als „ERLAUBT“ an und besteht (Exit-Code 0). Neue Überschneidungen werden damit weiterhin als
Fehler gemeldet. Nach einer Korrektur den Eintrag entfernen; sonst meldet `check.py` ihn als veraltet.

## 6. Was die Prüfung nicht abdeckt

- **Lücken:** Prüfung 3 findet Teile, die ineinander ragen, aber nicht Finger, die ihre Aussparung
  nicht ganz ausfüllen. Ein solcher Fehler zeigt sich nur, wenn er die Referenzwerte verändert.
  Eine Lückenprüfung (Berührfläche je Verbindung) wäre eine mögliche Erweiterung.
- **Lasertauglichkeit:** Spiel der Finger und Laserdurchmesser werden nicht geprüft. Die flachen
  Konturen für den Export prüft seit der Umstellung Prüfung 2 (Abschnitt 7).
- **Aussehen:** Ob das Modell so aussieht wie gewünscht, sagt nur der Blick in FreeCAD. Die
  Prüfung stellt sicher, dass es sich nicht **unbemerkt** verändert.
- **Anderes FreeCAD:** Nach einer FreeCAD-Migration können sich Werte minimal verschieben. Liegen
  sie ausserhalb der Toleranz, zeigt die Prüfung das an; dann entscheidet man, ob die Referenz neu
  geschrieben wird.

## 7. Umstellung auf den Neuaufbau (2026-12-13)

Das Modell entsteht nicht mehr Teil für Teil aus Klassen, sondern aus Tabellen in `drawer/model.py`
(`PLATES`, `CUTOUTS`, `JOINTS`): Platten als Quader, die Finger aus den Überlappungen. Für die
Prüfung heisst das:

- **Prüfung 1** erzeugt das ganze Modell auf einmal (`build_model()`). Ein Teil allein lässt sich
  nicht mehr erzeugen, weil seine Finger von den Nachbarn abhängen. Bricht die Erzeugung ab, meldet
  `check.py` den Fehler mit Stelle im Code und bricht ab.
- **Prüfung 2** prüft zusätzlich die flache Kontur für den Laser: Das Teil flach gelegt
  (`drawer/flat.py`) ergibt eine ebene Fläche, und Fläche × Materialdicke = Volumen.
- **Prüfung 3 und 4** wie bisher. In `tests/allowed_overlaps.json` steht nur noch Fehler Nr. 6
  (Front Vorderseite × Drücker); Nr. 5 und 7 treten im neuen Modell nicht auf. Seit der Korrektur
  von Nr. 6 (2026-12-13) ist die Liste leer.
- **Prüfung 5 (neu, aus dem Prototyp): Verbindungen.**
  - Kein Material verloren oder doppelt: Die Summe der fertigen Teile entspricht dem Volumen aller
    Teile vor dem Verbinden, vereinigt (erlaubte Überschneidungen zählen in der Summe doppelt und
    werden abgezogen).
  - Jede Verbindung in `JOINTS` hat Finger: Die Teile vor dem Verbinden überlappen sich. Eine
    Verbindung zwischen Platten, die sich nicht berühren, wäre ein Tippfehler in `JOINTS`.
- **Referenz:** neu geschrieben, weil sich mit den neuen Fingern Volumen und Flächenanzahl ändern.
  Vorher kontrolliert: Die Lage (Bounding Box) aller 22 Teile stimmt mit der alten Referenz
  überein (Abweichung 0,0000 mm). Die Bauteilnamen sind die kleingeschriebenen aus `PARTS`
  (siehe `REVIEW.md` Nr. 9).
- **Das Muster** prüft `check.py` nicht (es würde die Prüfung um etwa 65 s verlängern). Beim
  Schneiden kontrolliert `build_model(pattern=True)` selbst, dass genau die Fläche der Löcher
  entfernt wird; sonst bricht es ab (z. B. wenn Löcher in einen anderen Ausschnitt schneiden).
- **Dauer:** etwa 17 s (Erzeugung 11 s, Überschneidungen 5 s) statt 55 s.
