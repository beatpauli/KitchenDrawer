# Prüfskript: Funktionsweise und Umsetzung

Stand: 2026-12-11. **Entwurf**, noch nicht umgesetzt. Entspricht Schritt 4 des Plans in
[`VORSCHLAEGE.md`](VORSCHLAEGE.md).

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

Heute steht in `scripts/main.py` für jedes Teil ein eigener 8-Zeilen-Block. Würde das Prüfskript
diese Blöcke kopieren, könnten Prüfung und Modell auseinanderlaufen. Deshalb kommt die Liste an
eine Stelle:

```python
PARTS = [
    # (Gruppe,       Klasse,             Name (Anzeige in FreeCAD),       weitere Argumente)
    ("drawer",       DrawerBody,         "Schubladenkoerper Grundplatte", ()),
    ("drawer",       Front,              "Front Vorderseite",             ()),
    ...
    ("cutlery_tray", CutleryTrayDivider, "Bestecktraeger Unterteiler 1",  (0,)),
    ...
]

def build_parts(groups=("drawer",)):
    """Erzeugt die Teile an ihrer Endposition. Gibt eine Liste von (group, name, shape) zurück."""
```

`build_parts` macht pro Teil genau das, was heute in `main.py` steht: `draw()`, `extrude()`,
`move_to_final_position()` auf die `Placement` anwenden. Die Namen entsprechen den heutigen
Objektnamen in `main.py`.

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
  {"parts": ["Druecker", "Front Rueckseite"],
   "reason": "Aussparung in front_rear.py auskommentiert, siehe REVIEW.md"}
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
`Front Vorderseite: Volumen 120117.213 → 119890.400 (−226.813)`.

**Absichtliche Änderungen** (z. B. ein Mass in `workpiece.py` angepasst) bestätigt man mit
`--write-reference`: Das Skript führt alle Prüfungen aus und schreibt die Referenz nur neu,
wenn die Prüfungen 1–3 bestanden sind. Die Änderung an `tests/reference.json` ist danach im
Git-Diff sichtbar und wird mit committet. So ist nachvollziehbar, wann sich welches Teil geändert hat.

## 3. Ausgabe

Erfundenes Beispiel, um das Format zu zeigen (die Fehler darin sind nicht echt):

```
Prüfung KitchenDrawer – 22 Teile

Erzeugung / Körper / Referenz
  OK      Schubladenkoerper Grundplatte
  OK      Front Vorderseite
  FEHLER  Front Rueckseite        Volumen 119086.713 → 118900.000 (−186.713)
  ...

Überschneidungen (231 Paare, 37 genau geprüft)
  ERLAUBT Druecker × Front Rueckseite   12.400 mm³  (Aussparung auskommentiert ...)
  FEHLER  Front Vorderseite × Front Stirnseite links   1.800 mm³  bei x 0.0–3.0, y 0.0–3.0, z 12.0–24.0

Ergebnis: 2 Fehler, 1 erlaubte Ausnahme
```

## 4. Ausführen

| Weg | Befehl |
| --- | --- |
| PyCharm | `scripts/check.py` mit dem Interpreter „Python 3.13 (FreeCAD 26.3)“ ausführen |
| Terminal | `"C:\Program Files\FreeCAD 26.3\bin\python.exe" scripts\check.py` |
| Referenz neu schreiben | dasselbe mit `--write-reference` |
| `freecadcmd` | `freecadcmd scripts\check.py` (nur Prüfmodus) |

- Kein Fenster, keine `QApplication`, kein `QT_PLUGIN_PATH`-Workaround: Das Skript importiert nur
  `FreeCAD` und `Part`. Damit ist es zugleich der erste Teil des entschiedenen Startwegs
  (Variante 1, siehe `VORSCHLAEGE.md`).
- `freecadcmd` deutet zusätzliche Argumente als Dateien, die es öffnen soll. Deshalb läuft
  `--write-reference` nur über `python.exe`. Ob `freecadcmd` den Exit-Code zuverlässig
  weitergibt, wird bei der Umsetzung geprüft; massgeblich ist der Weg über `python.exe`.
- Wie die Startskripte nimmt `check.py` den Projektordner selbst in `sys.path` auf; das
  Arbeitsverzeichnis spielt keine Rolle.
- Erwartete Laufzeit: wenige Sekunden bis etwa eine halbe Minute (die Booleschen Operationen der
  Überschneidungsprüfung sind der grösste Teil).

## 5. Umsetzung Schritt für Schritt

Auf einem eigenen Branch.

1. **`drawer/model.py`** mit Teileliste und `build_parts()` anlegen. Inhalt 1:1 aus `main.py`,
   inklusive der auskommentierten Besteckeinsatz-Teile.
2. **`scripts/check.py`** mit den vier Prüfungen.
3. **Erste Referenz schreiben** und gegen den bisherigen Code absichern: Volumen und Bounding Boxes
   müssen mit den Werten übereinstimmen, die beim Umbau der Ordnerstruktur aus dem alten Code
   ermittelt wurden. So ist sicher, dass `model.py` das Modell exakt wie `main.py` aufbaut.
4. **Ersten Lauf auswerten**: Besonders Prüfung 3 wird am heutigen Modell zum ersten Mal
   ausgeführt. Jede gefundene Überschneidung wird einzeln angeschaut und mit dir entschieden:
   Fehler (später korrigieren, bis dahin als Ausnahme mit Verweis auf `REVIEW.md`) oder gewollt
   (Ausnahme mit Begründung).
5. **`scripts/main.py` auf `build_parts()` umstellen**: Die 14 Blöcke werden zu einer Schleife.
   Danach muss `check.py` unverändert bestehen. Das belegt, dass `main.py` dasselbe Modell zeigt.
6. README ergänzen (Abschnitt „Prüfen“), `VORSCHLAEGE.md` Schritt 4 als erledigt markieren.

## 6. Was die Prüfung nicht abdeckt

- **Lücken:** Prüfung 3 findet Teile, die ineinander ragen, aber nicht Finger, die ihre Aussparung
  nicht ganz ausfüllen. Ein solcher Fehler zeigt sich nur, wenn er die Referenzwerte verändert.
  Eine Lückenprüfung (Berührfläche je Verbindung) wäre eine mögliche Erweiterung.
- **Lasertauglichkeit:** Spiel der Finger, Laserdurchmesser und die flachen Konturen für den
  Export werden nicht geprüft. Das kommt erst mit dem Export (Variante 1) dazu.
- **Aussehen:** Ob das Modell so aussieht wie gewünscht, sagt nur der Blick in FreeCAD. Die
  Prüfung stellt sicher, dass es sich nicht **unbemerkt** verändert.
- **Anderes FreeCAD:** Nach einer FreeCAD-Migration können sich Werte minimal verschieben. Liegen
  sie ausserhalb der Toleranz, zeigt die Prüfung das an; dann entscheidet man, ob die Referenz neu
  geschrieben wird.
