# Muster der Front: Schritt für Schritt

Wie das Muster auf der Vorderseite der Front entsteht. Der Code steht in
[`drawer/front_pattern.py`](../drawer/front_pattern.py) (`FrontPattern`); wo das Muster auf der
Front liegt, legt `pattern_holes()` in [`drawer/model.py`](../drawer/model.py) fest.

Die Bilder erzeugt [`scripts/pattern_steps.py`](../scripts/pattern_steps.py) mit denselben Methoden.
Nach jeder Änderung am Muster neu erzeugen:

```
"C:\Program Files\FreeCAD 26.3\bin\python.exe" scripts\pattern_steps.py
```

Farben: **blau** kommt im Schritt dazu, **grau** ist schon da, **rot** sind Masse (mm).

## Ein Element

Ein Element ist ein Ornament aus Linien von 2,5 mm Breite in einem Quadrat von 32 mm. Es entsteht aus
fünf Teilen, die am Schluss vereinigt werden (`element_parts()`, `element()`).

### 1. Äusserer Rahmen

![Äusserer Rahmen](images/pattern/01_outer_frame.svg)

Ein Rahmen ist ein Quadrat mit gerundeten Ecken minus ein um eine Linienbreite kleineres
(`frame()`). Die gerundeten Quadrate entstehen mit einem Trick (`rounded_square()`): Ein Hilfsquadrat,
um den Radius kleiner, wird mit `makeOffset2D` um den Radius nach aussen versetzt; dabei werden die
Ecken zu Kreisbögen. Aussen 32 mm mit Radius 5,5 mm, innen 27 mm mit Radius 3 mm; beide Bögen haben
denselben Mittelpunkt.

### 2. Innerer Rahmen

![Innerer Rahmen](images/pattern/02_inner_frame.svg)

Gleich gebaut, 24 mm gross mit Radius 4,5 mm (innen 2 mm), in der Mitte des Elements.

### 3. Viertel innerer Rahmen an den vier Ecken

![Viertel innerer Rahmen](images/pattern/03_corner_quarters.svg)

An jeder Ecke ein innerer Rahmen (gestrichelt), dessen Mitte auf der Mittellinie des äusseren
Rahmens liegt, 1,25 mm vom Rand. Davon bleibt nur das Viertel innerhalb des Elements.

### 4. Zentrales Quadrat

![Zentrales Quadrat](images/pattern/04_diamond.svg)

Ein Rahmen von 7 mm um ein Loch von 2 × 2 mm, um 45° gedreht: Er steht auf der Ecke.

### 5. Vier Stege

![Vier Stege](images/pattern/05_bars.svg)

Von den Spitzen des Lochs bis an die Innenkante des äusseren Rahmens. Gezeichnet wird ein Steg nach
rechts; die anderen drei entstehen durch Drehen um die Mitte.

### 6. Das fertige Element

![Fertiges Element](images/pattern/06_element.svg)

Alle Teile in einer einzigen Booleschen Operation vereinigt.

## Vom Element zu den Löchern

Aus der Front geschnitten werden nicht die Linien, sondern die Flächen dazwischen: die Löcher.

### 7. Drei mal drei Elemente

![Drei mal drei Elemente](images/pattern/07_block.svg)

Nebeneinanderliegende Elemente überlappen um eine Linienbreite: Sie teilen sich ihre Randlinie, ein
Element beginnt alle 32 − 2,5 = 29,5 mm. An den Kreuzungen ergänzen sich die Viertel aus Schritt 3
zu ganzen inneren Rahmen. Wo die abgerundeten Ecken von vier Elementen zusammenstossen, bleibt eine
kleine Lücke.

### 8. Das Inverse: die Löcher

![Löcher des 3 × 3-Felds](images/pattern/08_block_holes.svg)

Die Fläche innerhalb der Randlinie (rot) minus die Linien aller neun Elemente, in einer einzigen
Booleschen Operation (`block_holes()`). Die Löcher sind schwarz.

### 9. Die Löcher eines Elements

![Löcher eines Elements](images/pattern/09_element_holes.svg)

Das Muster wiederholt sich alle 29,5 mm, also auch seine Löcher. Es genügt deshalb, die Löcher eines
Elements einmal zu bestimmen und sie dann nur noch zu verschieben (`element_holes()`). Das mittlere
Element ist auf allen Seiten von Nachbarn umgeben; seine Löcher sehen deshalb aus wie mitten im
grossen Feld.

Zum Element gehören die Löcher, deren Schwerpunkt (rote Punkte) in seinem Rasterfeld (gestrichelt)
liegt. Von den vier Lücken an seinen Ecken ist das nur die unten links; die anderen drei gehören den
Nachbarn. So gehört jedes Loch genau einem Element: Beim Verschieben entsteht keines doppelt und
keines fehlt.

## Das ganze Muster

### 10. Verschoben

![Löcher auf alle Elemente verschoben](images/pattern/10_field.svg)

Die Löcher aus Schritt 9 auf alle 15 × 3 Elemente verschoben (`holes()`). Das ganze Muster ist aussen
an der Randlinie 15 × 29,5 + 2,5 = 445 mm breit und 91 mm hoch.

### 11. Zugeschnitten

![Zugeschnitten](images/pattern/11_clipped.svg)

Löcher gibt es nur innerhalb der Randlinie (440 × 86 mm) und nicht im Rand um Griffmulde und Drücker
(gestrichelt). Wo ein solcher Rand ein Loch anschneidet, bleibt der Teil ausserhalb stehen; Reste unter
0,5 mm² fallen weg. Den Rand um den Drücker verschiebt das Modell um 5 mm nach links, weil er im
bestehenden Code nicht zentriert ist (Fehler Nr. 8 in [`REVIEW.md`](REVIEW.md)).

### 12. Auf der Vorderseite der Front

![Auf der Vorderseite](images/pattern/12_front.svg)

Das Muster liegt mittig auf der Vorderseite (454 × 98 mm), mit Griffmulde und Schlitz für den Drücker.
Ausgeschnitten wird es erst nach den Fingerverbindungen, als letzter Schritt (Option `--pattern` von
`scripts/export.py`, `PATTERN` in `scripts/main.py`).
