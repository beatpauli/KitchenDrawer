"""Muster auf der Vorderseite der Front (Neuaufbau, hat front/pattern.py ersetzt).

Das Muster besteht aus gleichen Elementen in einem Raster. Ein Element ist ein Ornament aus Linien
gleicher Breite (2,5 mm) in einem Quadrat von 32 mm:

    - ein äusserer Rahmen (32 mm, aussen mit 5,5 mm gerundet)
    - ein innerer Rahmen (24 mm, aussen mit 4,5 mm gerundet), in der Mitte
    - an den vier Ecken je ein Viertel eines inneren Rahmens, dessen Mitte auf der Mittellinie des
      äusseren Rahmens liegt. Zusammen mit den drei Nachbarn entsteht so an jeder Kreuzung ein
      vollständiger innerer Rahmen.
    - in der Mitte ein auf der Ecke stehendes Quadrat: ein Rahmen um ein Loch von 2 × 2 mm
    - vier Stege von den Spitzen dieses Lochs bis an den äusseren Rahmen

Nebeneinanderliegende Elemente teilen sich ihre Randlinie: Ein Element beginnt alle
32 − 2,5 = 29,5 mm. Aus der Front geschnitten wird das Inverse, die Flächen zwischen den Linien.

Alles wird flach in der xy-Ebene gezeichnet; der Aufrufer stellt die Löcher in die Ebene der Platte.
Masse wie in der früheren Klasse front.Pattern (mit der Umstellung entfernt); die Löcher waren
Loch für Loch dieselben (verglichen 2026-12-13).
"""
import math

import FreeCAD as App
import Part


class FrontPattern:
    """Muster aus columns × rows Elementen."""

    LINE = 2.5                      # Linienbreite
    SIZE = 32                       # Element: äusserer Rahmen, Aussenmass
    OUTER_RADIUS = 5.5              # Rundung des äusseren Rahmens, aussen
    INNER_SIZE = 24                 # innerer Rahmen, Aussenmass
    INNER_RADIUS = 4.5              # Rundung des inneren Rahmens, aussen
    DIAMOND_HOLE = 2                # Loch im zentralen Quadrat (Kantenlänge, vor dem Drehen um 45°)
    PITCH = SIZE - LINE             # Raster: ein Element alle 29,5 mm
    MIN_HOLE_AREA = 0.5             # mm²: kleinere Reste vom Zuschneiden weglassen (kleinstes Loch
                                    # des Musters: 1,08 mm²)

    def __init__(self, columns: int, rows: int):
        self.columns = columns
        self.rows = rows

    # ---- Abmessungen ---------------------------------------------------------------------------
    def outer_size(self) -> tuple:
        """Breite und Höhe des ganzen Musters, aussen über die Randlinie gemessen."""
        return self.columns * self.PITCH + self.LINE, self.rows * self.PITCH + self.LINE

    def inner_size(self) -> tuple:
        """Breite und Höhe innerhalb der äusseren Randlinie: Nur hier entstehen Löcher."""
        return self.columns * self.PITCH - self.LINE, self.rows * self.PITCH - self.LINE

    # ---- Ein Element ---------------------------------------------------------------------------
    @staticmethod
    def rounded_square(cx: float, cy: float, size: float, radius: float) -> Part.Face:
        """Quadrat mit Mittelpunkt (cx, cy) und gerundeten Ecken. Ein um 2 × radius kleineres
        Quadrat wird um radius nach aussen versetzt (makeOffset2D); dabei werden die Ecken zu
        Kreisbögen mit diesem Radius."""
        core = size - 2 * radius
        square = Part.makePlane(core, core, App.Vector(cx - core / 2, cy - core / 2, 0))
        return square.makeOffset2D(radius)

    @classmethod
    def frame(cls, cx: float, cy: float, size: float, radius: float) -> Part.Shape:
        """Gerundeter Rahmen aus einer Linie: aussen size und radius, innen um eine Linienbreite
        kleiner (Mass und Radius)."""
        outside = cls.rounded_square(cx, cy, size, radius)
        inside = cls.rounded_square(cx, cy, size - 2 * cls.LINE, radius - cls.LINE)
        return outside.cut(inside)

    @classmethod
    def element(cls) -> Part.Shape:
        """Linien eines Elements; linke untere Ecke bei (0, 0)."""
        lines = [shape for _, shapes in cls.element_parts() for shape in shapes]
        return lines[0].fuse(lines[1:]).removeSplitter()

    @classmethod
    def element_parts(cls) -> list:
        """Die Teile eines Elements in der Reihenfolge, in der sie gezeichnet werden, als Liste von
        (Name, [Flächen]); linke untere Ecke bei (0, 0). Getrennt von element(), damit
        scripts/pattern_steps.py die Schritte einzeln zeigen kann."""
        c = cls.SIZE / 2                                    # Mitte des Elements
        parts = [("outer_frame", [cls.frame(c, c, cls.SIZE, cls.OUTER_RADIUS)]),
                 ("inner_frame", [cls.frame(c, c, cls.INNER_SIZE, cls.INNER_RADIUS)])]

        # Viertel innerer Rahmen an den Ecken: Mitte auf der Mittellinie des äusseren Rahmens,
        # auf das Element zugeschnitten
        square = Part.makePlane(cls.SIZE, cls.SIZE)
        parts.append(("corner_quarters", [cls.frame(x, y, cls.INNER_SIZE, cls.INNER_RADIUS).common(square)
                                          for x in (cls.LINE / 2, cls.SIZE - cls.LINE / 2)
                                          for y in (cls.LINE / 2, cls.SIZE - cls.LINE / 2)]))

        # Zentrales Quadrat: Rahmen um das Loch, um 45° gedreht (steht auf der Ecke)
        hole = cls.DIAMOND_HOLE
        outside = hole + 2 * cls.LINE
        diamond = Part.makePlane(outside, outside, App.Vector(c - outside / 2, c - outside / 2, 0)).cut(
            Part.makePlane(hole, hole, App.Vector(c - hole / 2, c - hole / 2, 0)))
        diamond.rotate(App.Vector(c, c, 0), App.Vector(0, 0, 1), 45)
        parts.append(("diamond", [diamond]))

        # Vier Stege: von der Spitze des Lochs (halbe Diagonale) bis an die Innenkante des
        # äusseren Rahmens; einer nach rechts, die anderen durch Drehen um die Mitte
        tip = hole / math.sqrt(2)
        length = c - cls.LINE - tip
        bars = []
        for angle in (0, 90, 180, 270):
            bar = Part.makePlane(length, cls.LINE, App.Vector(c + tip, c - cls.LINE / 2, 0))
            bar.rotate(App.Vector(c, c, 0), App.Vector(0, 0, 1), angle)
            bars.append(bar)
        parts.append(("bars", bars))
        return parts

    # ---- Löcher ----------------------------------------------------------------------------------
    @classmethod
    def element_holes(cls) -> list:
        """Löcher, die zu einem Element gehören; linke untere Ecke des Elements bei (0, 0).

        Ein Element allein reicht nicht: Die Lücken an den Ecken entstehen erst zusammen mit den
        Nachbarn. Deshalb ein Feld von 3 × 3 Elementen: die Fläche innerhalb der Randlinie, minus
        die Linien aller neun Elemente (eine einzige Boolesche Operation). Vom mittleren Element
        nehmen wir die Löcher, deren Schwerpunkt in seinem Rasterfeld liegt (29,5 bis 59 mm).
        Darin liegen alle Löcher im Inneren und von den vier Lücken an den Ecken nur die unten
        links; die anderen drei gehören den Nachbarn. So wird jedes Loch genau einem Element
        zugeteilt: Beim Verschieben entsteht keines doppelt und keines fehlt.
        """
        p = cls.PITCH
        middle = [face for face in cls.block_holes().Faces
                  if p <= face.CenterOfMass.x < 2 * p and p <= face.CenterOfMass.y < 2 * p]
        return [face.translated(App.Vector(-p, -p, 0)) for face in middle]

    @classmethod
    def block_holes(cls) -> Part.Shape:
        """Alle Löcher eines Felds von 3 × 3 Elementen (siehe element_holes); linke untere Ecke
        aussen an der Randlinie bei (0, 0)."""
        p, line = cls.PITCH, cls.LINE
        element = cls.element()
        nine = [element.translated(App.Vector(i * p, j * p, 0)) for i in range(3) for j in range(3)]
        inside = Part.makePlane(3 * p - line, 3 * p - line, App.Vector(line, line, 0))
        return inside.cut(nine)

    def holes(self, x: float, y: float, keep_free: tuple = ()) -> Part.Shape:
        """Alle Löcher des Musters, die linke untere Ecke (aussen an der Randlinie) bei (x, y).

        Die Löcher eines Elements werden auf jedes Element verschoben und auf die Fläche
        innerhalb der Randlinie zugeschnitten, ohne die Flächen in keep_free (z. B. ein Rand um
        einen anderen Ausschnitt). Wo eine solche Fläche ein Loch anschneidet, bleibt der Teil
        ausserhalb stehen; Reste unter MIN_HOLE_AREA fallen weg (der Laser kann sie nicht
        sinnvoll schneiden).
        """
        cell = self.element_holes()
        copies = [face.translated(App.Vector(x + column * self.PITCH, y + row * self.PITCH, 0))
                  for row in range(self.rows)
                  for column in range(self.columns)
                  for face in cell]
        width, height = self.inner_size()
        region = Part.makePlane(width, height, App.Vector(x + self.LINE, y + self.LINE, 0))
        if keep_free:
            region = region.cut(list(keep_free))
        holes = Part.makeCompound(copies).common(region)
        return Part.makeCompound([face for face in holes.Faces if face.Area >= self.MIN_HOLE_AREA])
