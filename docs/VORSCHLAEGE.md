# Vorschläge: Neuaufbau mit FreeCAD

Stand: 2026-12-09. Noch nichts davon umgesetzt; die Codebeispiele sind nicht in FreeCAD getestet.

## Ziel

Heute wird jede Platte flach als 2D-Kontur gezeichnet, die Finger werden Kante für Kante
ausgeschnitten (`_cut_finger`, `FIRST_PART`/`SECOND_PART`) und die Platte dann mit
`move_to_final_position()` in ihre Lage geklappt. Vieles davon kann FreeCAD selbst:

1. **Platten als Quader direkt an der Endposition** zeichnen (keine Drehung nötig).
2. **Finger automatisch** aus der Überlappung zweier Platten erzeugen.
3. **Lage nicht in die Form einrechnen**, sondern dem Objekt geben bzw. erst beim Export flach legen.
4. **Laserdateien ohne Fenster** mit `FreeCADCmd` exportieren (DXF/SVG). Damit entfällt die eigene
   `QApplication` samt `QT_PLUGIN_PATH`-Workaround.
5. Optional: **Parameter an einer Stelle** (`dataclass` oder FreeCAD-Spreadsheet + FeaturePython).

Grösster Gewinn: 1 + 3 + 4. Die Geometrie bleibt in Python, kein Wechsel zu PartDesign per Maus.

## Entscheidung: LCInterlocking oder selbst schreiben?

**Selbst schreiben**, LCInterlocking nur als Vorlage für den Algorithmus nutzen.

- Das Addon ist für die Bedienung per Maus gebaut (Eingabepanels); die internen Funktionen sind
  keine stabile Schnittstelle für Skripte.
- Unter FreeCAD 1.1 RC ist ein Absturz gemeldet, vermutlich wegen fehlender PySide6-Unterstützung
  (https://github.com/execuc/LCInterlocking/issues/75); keine Lösung gefunden. 26.3 nutzt ebenfalls PySide6.
- Wartung unklar; zusätzliche Abhängigkeit bei jeder Migration.
- Benötigt wird nur ein kleiner Teil (gerade Fingerverbindungen, evtl. Laserkorrektur):
  etwa 50–100 Zeilen eigener Code.
- Optional: Addon in 26.3 kurz ausprobieren und Ergebnis als Vergleich nutzen.

## 1. Ein Koordinatensystem für alles

- **x** = Breite (links → rechts)
- **y** = Tiefe (vorne → hinten)
- **z** = Höhe (unten → oben)
- Nullpunkt = vordere untere linke Ecke der Schublade

## 2. Platten als Quader an ihrer Endposition

`Part.makeBox(dx, dy, dz, Ecke)` erzeugt einen Quader ab `Ecke`.

```python
import FreeCAD as App
import Part

T = 3                        # Materialdicke
B, D, H = 408.3, 427, 85     # Breite, Tiefe, Höhe

bottom = Part.makeBox(B, D, T)                          # Boden, flach, z = 0..3
left   = Part.makeBox(T, D, H)                          # linke Wand, x = 0..3
right  = Part.makeBox(T, D, H, App.Vector(B - T, 0, 0))
front  = Part.makeBox(B, T, H)                          # vordere Wand, y = 0..3
back   = Part.makeBox(B, T, H, App.Vector(0, D - T, 0))
```

Alle Platten gehen bis an die Aussenkante und **überlappen sich an den Ecken**. Diese Überlappung
ist der Bereich, in dem die Finger entstehen. Trennwand und Verlängerungen sind weitere
`makeBox`-Aufrufe.

## 3. Finger aus der Überlappung erzeugen

```python
def finger_joint(a, b, finger_width=12):
    """Teilt die Überlappung von a und b abwechselnd auf die beiden Platten auf."""
    overlap = a.common(b)
    if overlap.Volume < 1e-6:
        return a, b                       # die Platten berühren sich nicht

    bb = overlap.BoundBox
    sizes = [bb.XLength, bb.YLength, bb.ZLength]
    axis = sizes.index(max(sizes))        # die Verbindung läuft entlang der längsten Seite
    n = int(sizes[axis] // finger_width)
    if n % 2 == 0:
        n -= 1                            # ungerade Anzahl → beide Enden gleich
    n = max(n, 3)
    step = sizes[axis] / n

    keep_a, keep_b = [], []
    for i in range(n):
        origin = [bb.XMin, bb.YMin, bb.ZMin]
        size = sizes[:]
        origin[axis] += i * step
        size[axis] = step
        segment = Part.makeBox(*size, App.Vector(*origin))
        (keep_a if i % 2 == 0 else keep_b).append(segment)

    a = a.cut(Part.makeCompound(keep_b))  # a behält die geraden Stücke
    b = b.cut(Part.makeCompound(keep_a))  # b behält die ungeraden Stücke
    return a, b
```

Verwendung:

```python
plates = {"bottom": bottom, "left": left, "right": right, "front": front, "back": back}
joints = [("bottom", "left"), ("bottom", "right"), ("bottom", "front"), ("bottom", "back"),
          ("left", "front"), ("left", "back"), ("right", "front"), ("right", "back")]

for name_a, name_b in joints:
    plates[name_a], plates[name_b] = finger_joint(plates[name_a], plates[name_b])
```

- Kanten ohne Finger (z. B. Oberkanten) entstehen automatisch, weil sich dort nichts überlappt.
- **Ecken mit drei Platten:** Der 3×3×3-mm-Würfel liegt in zwei Verbindungen. Weil die Schleife mit
  den bereits zugeschnittenen Platten weiterrechnet, gehört er am Ende genau einer Platte.
  Kontrolle:
  ```python
  for a, b in joints:
      assert plates[a].common(plates[b]).Volume < 1e-6, f"{a} und {b} überlappen noch"
  ```
- Abweichung zu heute: Finger werden gleichmässig verteilt (z. B. 11,8 mm statt 12 mm mit
  Reststücken). Bei Bedarf Schleife auf feste Breite + Reststücke umbauen.

## 4. Ausschnitte in senkrechten Platten (Griffmulde, Drücker)

Kontur flach in xy zeichnen (bestehender Code aus `FrontHandle` weiterverwendbar), extrudieren,
einmal aufstellen:

```python
profile = handle_profile()                   # Griffmulde als Fläche in der xy-Ebene
solid = profile.extrude(App.Vector(0, 0, T))

# 90° um die x-Achse: aus y wird z; die Extrusion zeigt danach in Richtung -y
placement = App.Placement(App.Vector(HANDLE_X, T, HANDLE_Z),
                          App.Rotation(App.Vector(1, 0, 0), 90))   # Winkel in Grad!
solid.Placement = placement
front = front.cut(solid)
```

Wissenswertes zu `Placement`:
- Ein `Placement` ist **erst Drehung um den Nullpunkt, dann Verschiebung**.
- `App.Rotation(achse, winkel)` erwartet **Grad**; mit `Radian=` Bogenmass.
- `p1.multiply(p2)` bedeutet: **zuerst `p2`, dann `p1`**.
- `shape.translate(v)` / `shape.rotate(zentrum, achse, grad)` verändern die Form selbst;
  vorher `shape.copy()`, wenn das Original noch gebraucht wird.

## 5. Für den Laser wieder flach legen

```python
def flatten(plate):
    face = max(plate.Faces, key=lambda f: f.Area).copy()
    normal = face.normalAt(0, 0)
    rotation = App.Rotation(normal, App.Vector(0, 0, 1))   # Normale → z-Achse
    face.Placement = App.Placement(App.Vector(), rotation).multiply(face.Placement)
    bb = face.BoundBox
    face.translate(App.Vector(-bb.XMin, -bb.YMin, -bb.ZMin))
    return face
```

- Danach `importDXF.export(...)` oder `importSVG.export(...)` pro Platte.
- Es gibt zwei gleich grosse Hauptflächen → Kontur evtl. gespiegelt. Bei der Front mit Griffmulde
  gezielt die Aussenseite wählen.
- Laserkorrektur: `makeOffset2D(LASER_DURCHMESSER / 2)`.

## 6. Anzeigen

```python
for name, shape in plates.items():
    Part.show(shape, name)       # oder: doc.addObject("Part::Feature", name).Shape = shape
```

## Gesamtbild

1. **Masse** als Parameter an einer Stelle
2. **Plattenliste** mit `makeBox` an der Endposition
3. **Ausschnitte** (Griff, Drücker) aus Profilen, die einmal aufgestellt werden
4. **Liste der Verbindungen** → `finger_joint`
5. **Anzeige** (3D, als Makro in FreeCAD) oder **Export** (flach, mit `FreeCADCmd`)

## Weitere Vereinfachungen

- Abgerundete Ecken statt `_round_vertex`: `Part.makePolygon(punkte)` → `Part.Face(...)` →
  `extrude(...)` → `solid.makeFillet(r, senkrechte_kanten)`, oder 2D:
  `wire.makeOffset2D(r).makeOffset2D(-r)`.

## Doku

- FreeCAD-Wiki **„Topological data scripting“**: Grundlagen zu `Part` (Formen, `makeBox`,
  `cut`/`fuse`/`common`, `extrude`).
- FreeCAD-Wiki **„Placement“**: Drehung und Verschiebung.
- In FreeCAD: `help(Part.makeBox)`, `dir(form)` in der Python-Konsole; in den Einstellungen
  (Python / Makro) die Anzeige der ausgeführten Befehle in der Python-Konsole aktivieren, dann
  erscheint zu jedem Mausklick der passende Python-Befehl.

## Prototyp

~~Prototyp mit Boden und vier Wänden als separate Datei, ohne bestehenden Code anzufassen.~~
**Umgesetzt** 2026-12-12 auf dem Branch `experiment/prototype`; der bestehende Code ist unverändert.

- `drawer/joints.py`: `finger_joint()` wie in Abschnitt 3, aber mit fester Fingerbreite (siehe
  unten), dazu `finger_layout()` und `join_all()` (alle Verbindungen der Reihe nach). Nach dem Schneiden `removeSplitter()`, damit keine
  überflüssigen Teilflächen bleiben.
- `drawer/flat.py`: `flatten()` wie in Abschnitt 5 und `export_flat()` (DXF über `importDXF`, SVG
  über `importSVG`). Beides funktioniert in 26.3 **ohne Fenster** (getestet; ebenso
  `TechDraw.projectToDXF/projectToSVG`).
- `scripts/prototype.py`: Masse aus `workpiece.py` (3 mm, Finger 12 mm), Platten als Tabelle
  `PLATES`, Verbindungen mit Fingerbreite in `JOINTS`. Speichert
  `output/prototype/prototype.FCStd` und pro Platte eine DXF- und SVG-Datei.
  Erste Version: vereinfachter Kasten (Boden und vier Wände, 408,3 × 427 × 85 mm); seit
  Schritt 1 des Neuaufbaus der echte Schubladenkörper (siehe unten).

**Ergebnis:**
- Alle fünf Platten sind gültige Einzelkörper, keine Überlappungen, kein Material verloren
  (Summe der Platten = Volumen des vollen Kastens), die flachen Konturen passen zu den Platten
  (Fläche × Dicke = Volumen). Gegenprobe: Fehlt eine Verbindung, meldet die Prüfung sie.
- Die Ecken mit drei Platten lösen sich wie vorhergesagt über die Reihenfolge in `JOINTS`.
- **Fingerbreite (geändert 2026-12-12):** Die erste Version teilte jede Kante gleichmässig in eine
  ungerade Zahl Stücke (Abschnitt 3). Das ergab bei kurzen Kanten grosse Sprünge (bis knapp
  5/3 × w, also 20 mm bei Kanten knapp unter 60 mm). Zudem wurde die Kante aus der verbleibenden
  Überlappung gemessen: An den senkrechten Ecken hatte der Boden schon 3 mm genommen, die Kante
  war nur noch 82 statt 85 mm, und die Finger wurden 16,40 statt 12 mm breit.
  **Entscheidung:** Innen Finger von genau w = 12 mm, der Rest geht zu gleichen Teilen an die
  beiden Endstücke, die zwischen 0,5 × w und 1,5 × w lang sind (6 bis 18 mm; `finger_layout()`).
  Eingeteilt wird immer die **volle Kante** der unbeschnittenen Platten; die Reihenfolge in
  `JOINTS` ändert die Fingerbreiten nicht mehr (Gegenprobe mit umgekehrter Reihenfolge: OK).
  Kanten unter 2 × w (24 mm) lösen einen Fehler aus; dort eine schmalere Breite wählen.
- Ergebnis: Seiten 427 mm = 33 × 12 + 2 × 15,50 mm, vorne/hinten 408,3 mm = 33 × 12 + 2 × 6,15 mm,
  senkrechte Ecken 85 mm = 5 × 12 + 2 × 12,50 mm. Das Skript misst die Finger nach dem Schneiden
  nach. An einer Ecke mit drei Platten ist das unterste Endstück der Wand um die Bodendicke kürzer
  (9,50 statt 12,50 mm), weil der Eckwürfel dem Boden gehört.
- Laufzeit etwa 4 s (Erzeugen, Prüfen, Speichern, Export).

**Schritt 1: echter Schubladenkörper (2026-12-12)**
- Grundplatte aus vier Quadern (Streifen unter der Front, linke Verlängerung, Mittelteil, rechte
  Verlängerung) und sieben Wände an ihren echten Positionen; 14 Verbindungen, davon mehrere
  **T-Verbindungen** (Wände mitten auf der Grundplatte, mittlere Rückwand an Trennwand und
  rechter Seitenwand). T-Verbindungen funktionieren ohne Sonderfall: Die Finger der Wand werden zu
  Zapfen, die der Platte zu Schlitzen.
- Die Lage aller acht Platten stimmt mit dem bestehenden Modell überein (Bounding Box gegen
  `tests/reference.json`, Abweichung 0,0000 mm). Die Bauteilnamen sind dieselben wie in `PARTS`.
- `JOINTS` hat eine Spalte für die Fingerbreite (vorerst überall 12 mm).
- **Fehler gefunden und behoben:** An einem T-Stoss liegt unten ein Würfel in drei Platten
  (Grundplatte, Seitenwand, Rückwand). `finger_joint` nahm ihn einer Platte weg, weil die andere
  ihn „behalten“ sollte, obwohl diese ihn schon an die dritte abgegeben hatte. Danach gehörte er
  niemandem: 2 × 27 mm³ fehlten (die Prüfung „kein Material verloren“ hat es gemeldet).
  Korrektur: Eine Platte verliert ein Stück nur dort, wo die andere das Material wirklich noch hat.
  Gegenprobe mit umgekehrter und drei zufälligen Reihenfolgen: immer gültig, nichts verloren.
- Die Reihenfolge entscheidet nur noch über das Aussehen: Bei einem T-Stoss zweier Wände steht die
  durchgehende Wand zuerst, sonst zerfällt ihr unterer Zapfen in Stücke von 8 und 1 mm.
- Laufzeit etwa 8 s.
- Umfang: `joints.py` 132 und `flat.py` 49 Zeilen (wiederverwendbar), `prototype.py` 261 Zeilen
  inkl. Prüfung, Vergleich und Ausgabe; keine Klasse pro Platte mehr.

**Schritt 2: Front (2026-12-12)**
- Fünf Platten (Vorderseite, Rückseite, zwei Stirnseiten, Deckel) als Quader; 15 neue Verbindungen:
  12 mm an den langen Kanten, 6 mm (`FINGER_BREITE_SCHMAL`) an den 98 mm hohen Kanten der
  Stirnseiten, 3 mm an deren 15-mm-Kanten (siehe unten), dazu Seitenwände und
  Trennwand, die bei y = 12 mit Zapfen in die Rückseite der Front greifen. Wer die Endfinger bekommt,
  folgt dem bestehenden Code (Vorder- und Rückseite überall, Stirnseiten an ihren 15-mm-Kanten,
  Deckel nie).
- Ausschnitte in der Tabelle `CUTOUTS`, einmal aufgestellt und aus der fertigen Platte geschnitten:
  Griffmulde (Kontur aus `HandleRecess`) durch Vorder- und Rückseite, Schlitz für den Drücker in der
  Vorderseite, Loch für den Stössel in der Rückseite. Letzteres ist im bestehenden Code
  auskommentiert (Fehler Nr. 5 in `docs/REVIEW.md`); hier ist es drin, der Drücker überschneidet
  die Rückseite nicht mehr.
- Der Drücker kommt vorerst unverändert aus `front.PushButton`. Seine Überschneidung mit der
  Vorderseite (0,206 mm³, Fehler Nr. 6) ist als erlaubte Ausnahme eingetragen.
- Alle Teile liegen wie im bestehenden Modell (Abweichung 0,0000 mm). Laufzeit etwa 18 s.
- **Entschieden:**
  - **Schraubenlöcher vorerst weggelassen.** Die Aussparung in der Rückseite hätte neben dem
    Stössel-Loch zwei Schraubenlöcher (Ø 4,5 mm, 22 mm auseinander). Das linke läge bei
    x 23,75–28,25 mm und schnitte 2,1 mm in den Zapfen der linken Seitenwand (x 22,85–25,85 mm).
    Vermutlich wurde die Aussparung im bestehenden Code deshalb auskommentiert. Spätere Lösung
    offen: Drücker nach rechts (`DRUECKER_X_POS` etwa 41 statt 37 mm) oder Löcher anders anordnen,
    je nach Beschlag.
    **Gelöst (2026-12-13):** Massgebend ist nicht das Loch, sondern der Verschluss (PushLock,
    `docs/Besteckschublade_PushLock.svg`): 31 mm breit, also 15,5 mm links der Mitte. Seine Mitte
    muss deshalb bei x ≥ 25,85 + 15,5 = 41,35 mm liegen (41 hätte nicht gereicht). Entschieden:
    `DRUECKER_X_POS` = 43 mm, 1,65 mm Abstand zur Wand. Schlitz, Löcher und freier Rand im Muster
    wandern mit; das Muster hat dadurch 868 statt 871 Löcher (11 283,2 mm²).
  - **Fingerbreite 3 mm an den vier 15-mm-Kanten** (Stirnseiten gegen Grundplatte und Deckel).
    An beiden Enden gehören je 3 mm der Vorder- und Rückseite. Mit 6 mm behielt die Stirnseite
    zwei Finger von 1,5 mm (wie im bestehenden Modell), Grundplatte bzw. Deckel einen von 6 mm.
    Zuerst so belassen, nach Ansicht des Ergebnisses geändert: Mit 3 mm ergibt sich
    3 + 3 × 3 + 3 mm; die Stirnseite behält einen Finger von 3 mm in der Mitte, Grundplatte bzw.
    Deckel zwei von 3 mm. Alle Finger an dieser Kante sind damit gleich breit.
    Verworfene Alternativen: ein einzelner Zapfen über die freien 9 mm oder kurze Kanten nur über
    ihre freie Länge einteilen.

**Schritt 3: Besteckeinsatz (2026-12-12)**
- Acht Platten: Grundplatte, linke und rechte Seitenwand, vordere und hintere Seitenwand,
  drei Unterteiler. Vorder- und Hinterwand haben oben links und rechts je eine Nase (4 × 6 mm),
  als zusätzliche Quader derselben Platte. 17 neue Verbindungen: an der Grundplatte (Länge 260 mm
  und Breite 245 mm) 12 mm, an den 45 mm hohen Kanten 6 mm. Der bestehende Code verwendet überall
  6 mm; mit 12 mm an der Grundplatte verschwinden die meisten Stufen (siehe Befund unten).
  Die Unterteiler stehen auf der Grundplatte und greifen durch die Seitenwände
  (T-Verbindungen, die durchgehende Platte zuerst).
- Neu im Schubladenkörper: die Aussparungen oben in Trennwand und rechter Seitenwand, in denen die
  Nasen hängen (5 × 6 mm, Wanddicke plus 1 mm Spiel auf beiden Seiten). Sie fehlten im Prototyp
  bisher.
- Alle 22 Teile liegen wie im bestehenden Modell (Abweichung 0,0000 mm). Fehler Nr. 7
  (Grundplatte × hintere Seitenwand) tritt nicht auf.
- Laufzeit etwa 35 s (vorher 18 s); mit 6 mm an der Grundplatte waren es etwa 60 s.
- **Befund: kurze Kanten unter 3 mm** (nachgemessen am fertigen Modell; entschieden 2026-12-13, siehe unten).
  Sie entstehen dort, wo sich Einteilungen verschiedener Verbindungen treffen:
  - ~~Unterteiler 2 und 3: Stufen von 0,5, 1,0 und 2,0 mm am unteren Zapfen in den Seitenwänden.~~
    Mit 6 mm fiel die Grenze zwischen zwei Fingern der Verbindung Grundplatte × Seitenwand mitten
    in den Unterteiler (bei y = 149 bzw. 221). **Behoben** durch 12 mm entlang der Länge: Alle drei
    Unterteiler liegen jetzt innerhalb eines Fingers. Das passt für diese Positionen, ist aber keine
    allgemeine Regel; verschiebt man die Unterteiler, kann die Stufe wieder auftreten.
  - ~~Unterteiler (alle): Stufe von 2,5 mm unten an beiden Enden~~ (Endstück der Grundplatte
    5,5 mm, davon 3 mm in der Seitenwand). **Behoben** durch 12 mm auch entlang der Breite:
    Endstück 8,5 mm, sichtbar bleiben 5,5 mm.
  - Vorder- und Hinterwand des Besteckeinsatzes: Stufe von 1,5 mm unter den Nasen (oberstes
    Endstück beginnt bei z = 77,5, die Nase bei z = 79).
  - Front-Stirnseiten: Stufe von 1,0 mm oben und unten (Endstück 4 mm, davon 3 mm in Grundplatte
    bzw. Deckel).
  - Schubladenkörper: Stufen von 1,2 und 1,8 mm am T-Stoss mittlere Rückseite × Linke Seitenwand
    der rechten Verlängerung.
  - **Entschieden 2026-12-13: Die verbleibenden Stufen bleiben, das Ergebnis ist gut genug.**
    Besprochene, nicht umgesetzte Lösung: die Einteilung nur über die relevante Länge statt über
    die ganze Kante berechnen.
    - Stufen am Ende einer Kante (Stirnseiten der Front, senkrechte Ecken des Körpers): relevante
      Länge = Überlappung ohne das, was auch in einer dritten Platte liegt; automatisch
      bestimmbar und unabhängig von der Reihenfolge. Beispiel Stirnseite: 92 statt 98 mm,
      7 + 13 × 6 + 7 mm, sichtbar 7 statt 1 mm.
    - Stufe unter den Nasen: relevante Länge von der Oberseite der Grundplatte bis unter die Nase
      (36 statt 45 mm, 3 + 5 × 6 + 3 mm); das Stück darüber ginge an die Platte mit der Nase.
      Nicht automatisch erkennbar, bräuchte eine Angabe pro Verbindung in `JOINTS`.
    - Stufe mitten in einer Kante (T-Stoss im Körper): Eine Fingergrenze fällt in eine
      querstehende Platte; die relevante Länge hilft hier nicht, nur eine andere Fingerbreite oder
      eine verschobene Einteilung.

**Muster auf der Vorderseite (2026-12-13)**
- Das Muster (`front.Pattern`, 15 × 3 Elemente, Linien 2,5 mm, Elemente alle 29,5 mm, Feld
  440 × 86 mm mittig auf der Vorderseite) ist im bestehenden Code auskommentiert, weil es zu lange
  dauert: allein das Zeichnen etwa 48 s (45 Elemente mit je rund 15 Booleschen Operationen, dann
  einzeln vereinigt).
- Im Prototyp mit der Option `--pattern` (Entscheid 2026-12-13: nur auf Wunsch, damit der normale
  Lauf schnell bleibt). Ausgeschnitten wird das Inverse, die Flächen zwischen den Linien.
- **Schneller Aufbau** (`pattern_holes`): die Löcher einer Zelle einmal berechnen (aus einem
  3 × 3-Feld mit dem bestehenden Code), über das Feld verschieben, auf das Feld zuschneiden. Etwa
  7 s statt 48 s; Loch für Loch dasselbe Ergebnis wie der bestehende Code (870 Löcher, gleiche
  Lage und Fläche).
- **Ausschneiden** aus der Vorderseite: etwa 35 s, als letzter Schritt nach den Verbindungen, weil
  jede weitere Operation an einer Platte mit über 800 Löchern spürbar länger dauert. Getestet und
  langsamer: Platte direkt aus Umriss und Lochkonturen aufbauen (etwa 50 s), Feld durch eine
  gelochte Platte ersetzen (etwa 136 s).
- Gesamtlaufzeit mit Muster etwa 90 s (ohne etwa 27 s). Die Prüfung der Überschneidungen
  überspringt jetzt Paare, deren Bounding Boxes sich nicht berühren.
- Dabei gefunden: Fehler Nr. 8 in `docs/REVIEW.md` (Umriss um den Drücker-Schlitz nicht
  zentriert); im Prototyp korrigiert. Damit 871 statt 870 Löcher mit 11 272,7 mm².
- Reste unter 0,5 mm² vom Zuschneiden fallen weg (ein Rest von 0,12 × 0,05 mm am Rand um die
  Griffmulde); das kleinste Loch des Musters selbst hat 1,08 mm².
- **Vereinfacht (2026-12-13):** neues Modul `drawer/front_pattern.py` mit der Klasse
  `FrontPattern` (Name vom Nutzer gewählt; das Modul liegt direkt in `drawer/`, nicht im
  Unterpaket `front/`, deshalb trägt der Name die Baugruppe). Ersetzt beim Umstellen
  `front/pattern.py`; bis dahin bleibt diese unverändert.
  - Gerundete Quadrate mit `makeOffset2D(radius)` statt von Hand aus 4 Linien und 4 Bögen;
    Rahmen als gerundetes Quadrat minus ein um eine Linienbreite kleineres; Eckstücke und Stege
    in Schleifen über die vier Richtungen (das Element ist viermal drehsymmetrisch); alle Teile
    in einer einzigen Vereinigung. Ein Element: rund 35 statt 170 Zeilen.
  - Erkenntnis beim Nachbauen: Die Eckstücke sind Viertel eines inneren Rahmens mit Mitte auf
    der Kreuzung; zusammen mit den Nachbarn steht an jeder Kreuzung ein ganzer innerer Rahmen.
    Das zentrale Quadrat und die Stege gibt es nur in der Mitte der Elemente, deshalb wechseln
    sich zwei verschieden grosse Quadrate auf der Ecke ab (bewusst so belassen).
  - Löcher eines Elements: 3 × 3 Elemente in einer einzigen Booleschen Operation von der Fläche
    abziehen statt nacheinander vereinigen. Ganzes Muster 2,1 statt 5,0 s.
  - Verglichen mit dem bisherigen Weg über `front.Pattern`: gleiche Masse, Loch für Loch dasselbe
    Ergebnis (871 Löcher, 11 272,7 mm²).
- **Grafische Dokumentation (2026-12-13):** [`docs/MUSTER.md`](MUSTER.md) zeigt in 12 Schritten,
  wie das Muster entsteht. Die SVG-Bilder in `docs/images/pattern/` erzeugt
  `scripts/pattern_steps.py` mit denselben Methoden wie der Prototyp (matplotlib aus dem Python von
  FreeCAD), mit Massen; nach jeder Änderung am Muster neu erzeugen. Die Bilder liegen im Repository,
  damit sie auf GitHub sichtbar sind; zwei Läufe ergeben byteweise dieselben Dateien. Dafür sind die
  Teile eines Elements in `element_parts()` und die Löcher des 3 × 3-Felds in `block_holes()`
  getrennt, und `pattern_keep_free()` im Prototyp liefert die freien Ränder.

**Noch nicht enthalten** (für den weiteren Neuaufbau):
- ~~`FINGER_UEBERSTAND` (Aussparungen 0,2 mm tiefer als die Materialdicke)~~ **Umgesetzt**
  2026-12-13, siehe „Fingerüberstand“. ~~Laserkorrektur~~ **Umgesetzt** 2026-12-13, siehe
  „Laserkorrektur“.
- ~~Front (Schritt 2).~~ **Umgesetzt**, siehe oben; Schraubenlöcher seit 2026-12-13 ebenfalls.
  Offen bleibt der Drücker als eigenes Teil nach dem neuen Verfahren.
- ~~Besteckeinsatz (Schritt 3).~~ **Umgesetzt**, siehe oben.
- Kontrolle der DXF-Dateien im Laser-Programm und Ansicht in FreeCAD (seit der Umstellung
  `output/export/kitchen_drawer.FCStd`).
- Besprochen 2026-12-12, vorerst nicht umgesetzt:
  - `finger_joint` setzt achsparallele Platten voraus (Bounding Box der Überlappung). Robuster
    wäre, jedes Stück zusätzlich mit der Überlappung zuzuschneiden (`piece.common(overlap)`): Dann
    geht auch bei schrägen Platten kein Material ausserhalb der Überlappung verloren. Echte schräge
    oder gekrümmte Verbindungen bräuchten ein Koordinatensystem entlang der Kante.
  - ~~Fingerbreite pro Verbindung: `JOINTS` um eine Spalte erweitern.~~ **Umgesetzt** in
    Schritt 1 (vorerst überall `FINGER_BREITE_BREIT`).
- Entscheid, ob der Prototyp nach `main` übernommen wird (Branch zusammenführen).
- ~~Wie der Neuaufbau mit `PARTS`/`check.py` zusammenspielt.~~ **Umgesetzt** (Schritt 4, siehe unten).

**Schritt 4: Umstellung (2026-12-13)**
- **`drawer/model.py`** ist jetzt das Modell: Masse, `PLATES`, `CUTOUTS`, `JOINTS`, Muster und
  `build_model()` aus dem Prototyp. `PARTS` und `build_part()` (eine Klasse pro Bauteil) sind
  ersetzt; `build_parts(groups, pattern)` liefert weiterhin `(Baugruppe, Bauteilname, Form)` für
  `main.py`.
- **Drei Baugruppen** wie im Prototyp und wie die Unterpakete des Namensschemas: `body`
  („Schubladenkörper“), `front` („Front“, mit Drücker) und `cutlery_tray` („Besteckeinsatz“).
  Bisher waren es zwei („Schublade“, „Besteckeinsatz“). `main.py` zeigt standardmässig Körper und
  Front; neu schneidet `PATTERN = True` das Muster aus.
- **`scripts/check.py`** erzeugt das Modell gemeinsam statt Teil für Teil (die Finger entstehen aus
  den Überlappungen, ein Teil allein lässt sich nicht mehr erzeugen). Neu aus dem Prototyp: flache
  Kontur pro Teil (in Prüfung 2) und Prüfung 5 (kein Material verloren, jede Verbindung hat Finger).
  Dauer etwa 17 s statt 55 s.
- **`scripts/export.py`** (bisher `scripts/prototype.py`): Fingertabelle, `output/export/
  kitchen_drawer.FCStd` und DXF/SVG pro Teil, mit `--pattern` auch das Muster. Prüfung und
  Lagevergleich sind in `check.py` aufgegangen.
- **Entfernt:** die Bauteil-Klassen in `drawer/body/`, `drawer/cutlery_tray/` und in `drawer/front/`
  (`OuterPanel`, `InnerPanel`, `LeftEnd`, `RightEnd`, `Cover`, `InnerPushButtonCutout`, `Pattern`)
  sowie `scripts/main_print.py` (zeigte nur `OuterPanel`). Geblieben sind `HandleRecess`,
  `PushButtonCutout` (Konturen) und `PushButton` (Drücker) und `workpiece.py` (Masse).
- **Bauteilnamen:** die kleingeschriebenen aus `PARTS` (z. B. „Schubladenkörper rechte Seitenwand“),
  siehe `REVIEW.md` Nr. 9.
- **Kontrolle:** Alle 22 Teile liegen genau wie im bisherigen Modell (Lage 0,0000 mm); Volumen und
  Flächenanzahl ändern sich durch die neuen Finger. Die Bilder in `docs/images/pattern/` bleiben
  byteweise gleich. `tests/allowed_overlaps.json` enthält nur noch Fehler Nr. 6; Nr. 5 und 7
  treten nicht mehr auf.

**Fingerüberstand (2026-12-13)**

- **Gemeint** (Skizze `docs/Besteckschublade_Fingerüberstand.svg`): Die Platten behalten ihr
  Nennmass, die Aussparungen sind von der Nennkante aus so tief wie das Material (3 mm). Nur die
  Finger sind um `FINGER_UEBERSTAND` (0,2 mm) länger; von der Fingerspitze aus ist eine Aussparung
  damit 3,2 mm tief. Zusammengebaut stehen die Finger 0,2 mm über die Aussenfläche der anderen
  Platte vor (abschleifen).
- **Wo:** an allen Verbindungen, ausser wo die Finger in einen Hohlraum oder ein Fach vorstehen
  würden. Entschieden: bündig bleiben Front Rückseite × linke Seitenwand, × rechte Seitenwand,
  × Trennwand, mittlere Rückseite × Trennwand und × linke Seitenwand der rechten Verlängerung.
  Auch an der sichtbaren Vorderseite der Front und unter der Grundplatte gilt der Überstand.
- **Umsetzung:** Spalte „Überstand“ in `JOINTS` (`OVER` oder `FLUSH`); `add_overhangs` in
  `drawer/joints.py` nach allen Verbindungen, weil erst dann feststeht, welcher Platte jeder Finger
  gehört. Jeder Finger wird quer durch die andere Platte hindurch verlängert, aber nur in die freie
  Luft (nicht in ein anderes Teil oder einen schon angesetzten Überstand). Ein erster Versuch
  direkt in `finger_joint` liess an den Ecken der Front Verlängerungen zurück, deren Finger eine
  spätere Verbindung einer anderen Platte gab (Stirnseiten in 5 Körper zerfallen).
- **Folgen:** Fast alle Teile werden an den Fingern 0,2 mm grösser; das Spiel des Besteckeinsatzes
  zur Trennwand und zur Front sinkt dort von 1 auf 0,8 mm. Die Erzeugung dauert etwa 20 bis 30
  statt 10 s.

**Laserkorrektur (2026-12-13)**

- **Gemeint** (Skizze `docs/Besteckschublade_Laserkorrektur.svg`): Der Laser schneidet einen Spalt
  (**Kerf**) so breit wie sein Strahl. Fährt er genau auf der Kontur, brennt die Hälfte davon ins
  Teil. Die **Kerf-Kompensation** versetzt die Fahrspur um die halbe Spaltbreite
  (`LASER_DURCHMESSER / 2` = 0,1 mm) auf die Abfallseite: die Aussenkontur nach aussen, Löcher nach
  innen. Aussenecken des Teils bleiben scharf (Bogen in der Spur).
- **Verworfen: Eckenkorrektur (Dogbone).** Die Skizze zeigt sie als zweite Korrektur: An
  Innenecken fährt die Spur diagonal hinein, bis der Strahlrand die Ecke berührt. Kurz umgesetzt
  (nur an Fingerverbindungen), dann wieder entfernt: Ein Dogbone ist beim CNC-Fräsen nötig, wo der
  Fräser einen grossen Radius in der Ecke stehen lässt, beim Lasern nicht.
- **Umsetzung:** nur beim Export (`laser_path` in `drawer/flat.py`, aufgerufen von
  `scripts/export.py`). Das 3D-Modell und `check.py` bleiben unverändert. Die DXF/SVG-Dateien
  enthalten jetzt die **Fahrspur des Lasers**, nicht mehr die Kontur des Teils: Das Laser-Programm
  darf nicht noch einmal kompensieren. Jeder Draht wird einzeln versetzt; die ganze Fläche auf
  einmal versetzt `makeOffset2D` bei der Rückseite der Front nicht.
- **Kontrolle:** Alle 992 Drähte der 22 Teile (mit Muster): Die Spur hält genau 0,1 mm Abstand
  zur Kontur, Aussenkonturen werden grösser, Löcher kleiner. Bei den runden Schraubenlöchern ist
  die Richtung von `makeOffset2D` umgekehrt; `laser_path` prüft deshalb an der Fläche, ob sie
  wirklich grösser bzw. kleiner wird.

---

# Plan: Projektorganisation

Stand: 2026-12-09. Noch nichts davon umgesetzt. Kommt **vor** dem Neuaufbau.

## Was aktuell fehlt

1. **Migration nicht in `main`**: `main` steht auf FreeCAD 0.21 / Python 3.8 (PySide2); die
   Migration liegt nur in `migration/freecad-26.3` (auch auf GitHub).
2. **Kein README**: Zweck, nötige FreeCAD-Version (26.3), Startanleitung (FreeCAD-`python.exe`,
   Makro oder `FreeCADCmd`), was wohin erzeugt wird.
3. **Keine Ordnerstruktur**: alle Dateien im Hauptordner (Bauteile, Einstiegsskripte,
   Experimente, fremdes Makro gemischt).
4. **`Clone_Convert.py` ist fremd**: Makro von „mario52“ (FreeCAD-Wiki), keine Lizenzangabe,
   wird nirgends importiert.
5. **Keine Prüfung**: Fehler fallen erst in der GUI auf. Ein Prüfskript für `FreeCADCmd` fehlt.
6. **Ablage und `.gitignore`**:
   - kein fester Ordner für DXF/SVG/FCStd (`output/` → `.gitignore`);
   - `.idea/` im Repository; auf dem Migrationsbranch auf „Python 3.13 (FreeCAD 26.3)“ eingestellt,
     die Black-Einstellung zeigt noch auf Python 3.8.
7. **Notizen nur lokal**: `REVIEW.md` / `VORSCHLAEGE.md` per `.gitignore` ausgeschlossen.
   Alternative: GitHub-Issues oder `docs/` im Repository.
8. **Ordner `../finger_connectors`**: früher Versuch mit Fingerverbindungen (eigenes `venv`,
   nicht in Git).

## Zielstruktur

```
KitchenDrawer/
├── README.md
├── drawer/            # Bauteile + workpiece.py (später: Platten, Verbindungen)
├── scripts/           # main.py, main_print.py (Einstieg: anzeigen, exportieren)
├── docs/              # Notizen, Entscheidungen (REVIEW.md, VORSCHLAEGE.md)
└── output/            # erzeugte DXF/SVG/FCStd → in .gitignore
```

Bestehende Dateien jetzt nur **verschieben, nicht umbenennen**; die Tippfehler
(`pushbuttom`, `patern`) erledigen sich beim Neuaufbau. *(Inzwischen durch die Umbenennung nach
dem Namensschema erledigt, siehe Schritt 5.)*

## Reihenfolge

1. ~~Im Migrationsbranch die zwei Fehler aus `REVIEW.md` beheben (geteiltes `shapes`,
   `_translate`), dann nach `main` zusammenführen.~~ **Erledigt** (PR #2 Migration, PR #3 Korrekturen).
2. ~~README schreiben.~~ **Erledigt** (`README.md`).
3. ~~Ordnerstruktur anlegen, Dateien verschieben, Imports und Startskripte anpassen.~~ **Erledigt:**
   `Clone_Convert.py` gelöscht, `docs/` angelegt, `.idea/` aus dem Repository entfernt; Bauteile in
   das Paket `drawer/` (relative Imports), Startskripte nach `scripts/` (nehmen den Projektordner
   selbst in `sys.path` auf), `notebook.py` gelöscht, `output/` in `.gitignore`.
   Geometrie aller 19 Teile mit `freecadcmd` gegen `main` verglichen: unverändert.
4. ~~Prüfskript (alle Teile erzeugen, gültige Körper, keine Überlappungen).~~ **Umgesetzt**
   (`scripts/check.py`, siehe `PRUEFUNG.md`). Die drei beim ersten Lauf gefundenen
   Überschneidungen sind Fehler, werden später korrigiert (`REVIEW.md` Nr. 5–7) und sind bis dahin
   als Ausnahmen eingetragen.
5. ~~Bauteil-Klassen nach dem Namensschema umbenennen (Unterpakete `body/`, `front/`,
   `cutlery_tray/`, englische Namen ohne Präfix; Schema und Zuordnung in `CLAUDE.md`).~~
   **Umgesetzt** (2026-12-11, direkt auf `main`); `scripts/check.py` besteht ohne
   Referenzänderung. *(Nachtrag 2026-12-13: trifft nicht zu, die Bauteilnamen wurden dabei
   kleingeschrieben, siehe `REVIEW.md` Nr. 9.)*
6. ~~Danach Neuaufbau beginnen (Prototyp, siehe oben).~~ **Umgesetzt** (Prototyp Schritte 1–3,
   Umstellung 2026-12-13, siehe oben).

## Offene Entscheidungen

- ~~`Clone_Convert.py`: nach `third_party/` verschieben oder entfernen?~~ **Entschieden:** gelöscht.
- ~~Notizen (`REVIEW.md`, `VORSCHLAEGE.md`)~~ **Entschieden:** liegen in `docs/` im Repository.
- ~~`../finger_connectors`~~ **Entschieden:** gelöscht (unfertiger Entwurf, `venv` für FreeCAD 0.20).
- ~~`.idea/`~~ **Entschieden:** in `.gitignore`, aus dem Repository entfernt (bleibt lokal erhalten).

## Entscheidung: Startweg

Stand: 2026-12-09.

**Bisher:** PyCharm mit dem `python.exe` von FreeCAD 26.3. Das Skript (`main.py`) startet selbst
eine `QApplication` und das FreeCAD-Hauptfenster. Nicht offiziell vorgesehen, daher anfällig
(`QT_PLUGIN_PATH`-Workaround, Qt-Probleme bei Migrationen); jeder Lauf öffnet ein neues Fenster.

**Geprüfte Alternativen:**
1. **Ohne Fenster rechnen, Ergebnis speichern:** PyCharm mit FreeCAD-`python.exe`, nur
   `import FreeCAD, Part`, keine GUI. Erzeugen, prüfen, DXF/SVG exportieren, `output/drawer.FCStd`
   speichern und in FreeCAD öffnen. Debugger bleibt, Qt-Workaround entfällt.
2. Als Makro im laufenden FreeCAD (offiziell, stabil, sofort sichtbar; kein PyCharm-Debugger,
   Module mit `importlib.reload` neu laden).
3. `freecadcmd` im Terminal (wie 1, ohne PyCharm; für Prüfskript und Export).
4. PyCharm-Debugger an laufendes FreeCAD anhängen (Remote-Debugging; zu aufwändig).

**Entscheidung: Wir stellen auf Variante 1 um.**
- Eine Funktion (`build_parts()`, siehe `PRUEFUNG.md`) liefert die Teile; das Startskript prüft, exportiert
  und speichert die `.FCStd`.
- `main.py` bleibt bis zur Umstellung unverändert (spätestens mit dem Neuaufbau). *(2026-12-13:
  `main.py` zeigt weiterhin ein Fenster; erzeugen, prüfen und exportieren geht ohne Fenster mit
  `check.py` und `export.py`.)*
- Optional später: kleines Anzeige-Makro (Variante 2) mit demselben Code zum schnellen Anschauen.
