from ..workpiece import Workpiece
import FreeCAD as App
import Part


class PushButton(Workpiece):
    DRUECKER_BREITE = 10
    DRUECKER_LAENGE = 15
    ANSCHLAG_BREITE = 2
    ANSCHLAG_LAENGE = 4
    STOESSEL_BREITE = 3
    STOESSEL_LAENGE = 13
    DURCHMESSER_SCHRAUBENLOCH = 4.5
    ABSTAND_SCHRAUBENLÖCHER = 22

    def __init__(self, workpiece_name):
        super().__init__(workpiece_name)

    def draw_outline(self):
        """Umriss des Drückers: Körper, links und rechts der Anschlag, oben der Stössel.

        Die Eckpunkte laufen im Gegenuhrzeigersinn, beginnend unten links am Körper. Jede Ecke hat
        einen Radius; None = spitz. Die beiden Innenecken zwischen Körper und Anschlag sind spitz,
        damit der Anschlag satt an der Vorderseite anliegt (docs/REVIEW.md Nr. 6).
        """
        x0, y0, z = self.START_VECTOR.x - 0.5 * self.DRUECKER_BREITE, self.START_VECTOR.y, self.START_VECTOR.z
        x_stop = 0.5 * (self.DRUECKER_BREITE + self.STOESSEL_BREITE)   # rechte Kante des Stössels ab x0
        y_body = y0 + self.DRUECKER_LAENGE                              # Oberkante Körper = Unterkante Anschlag
        y_stop = y_body + self.ANSCHLAG_LAENGE                          # Oberkante Anschlag
        y_top = y_stop + self.STOESSEL_LAENGE                           # Oberkante Stössel
        corners = (
            # Punkt x                                              y        Radius
            (x0,                                                   y0,      2.0),    # Körper unten links
            (x0 + self.DRUECKER_BREITE,                            y0,      2.0),    # Körper unten rechts
            (x0 + self.DRUECKER_BREITE,                            y_body,  None),   # Innenecke Körper/Anschlag
            (x0 + self.DRUECKER_BREITE + self.ANSCHLAG_BREITE,     y_body,  0.4),    # Anschlag rechts unten
            (x0 + self.DRUECKER_BREITE + self.ANSCHLAG_BREITE,     y_stop,  0.4),    # Anschlag rechts oben
            (x0 + x_stop,                                          y_stop,  0.4),    # Innenecke Anschlag/Stössel
            (x0 + x_stop,                                          y_top,   0.4),    # Stössel oben rechts
            (x0 + x_stop - self.STOESSEL_BREITE,                   y_top,   0.4),    # Stössel oben links
            (x0 + x_stop - self.STOESSEL_BREITE,                   y_stop,  0.4),    # Innenecke Stössel/Anschlag
            (x0 - self.ANSCHLAG_BREITE,                            y_stop,  0.4),    # Anschlag links oben
            (x0 - self.ANSCHLAG_BREITE,                            y_body,  0.4),    # Anschlag links unten
            (x0,                                                   y_body,  None),   # Innenecke Anschlag/Körper
        )
        points = [App.Vector(x, y, z) for x, y, _ in corners]
        n = len(points)
        lines = [Part.LineSegment(points[i], points[(i + 1) % n]) for i in range(n)]

        # Ecke i liegt zwischen Linie i − 1 und Linie i. Gerundet wird in derselben Reihenfolge wie
        # früher (Ecke 1 bis n − 1, zuletzt Ecke 0); _round_vertex kürzt die beiden Linien.
        arcs = [None] * n                                               # arcs[i]: Rundung am Ende von Linie i
        for i in list(range(1, n)) + [0]:
            radius = corners[i][2]
            if radius is None:
                continue
            shapes = self._round_vertex(lines[i - 1], lines[i], radius)
            lines[i - 1], arcs[i - 1], lines[i] = shapes["line_1"], shapes["arc"], shapes["line_2"]

        edges = []
        for line, arc in zip(lines, arcs):
            edges.append(line.toShape())
            if arc is not None:
                edges.append(arc.toShape())
        return Part.Face(Part.Wire(edges))

    def draw(self):
        pushbutton = self.draw_outline()
        self.shapes[self.name] = pushbutton

    def move(self, x, y, r) -> App.Placement:
        # Platzierung: um (x, y) verschoben und um r (Bogenmass) um die z-Achse gedreht
        rot = App.Rotation(App.Vector(0, 0, 1), Radian=r)
        new_place = App.Placement(App.Vector(self.START_VECTOR.x + x,
                                             self.START_VECTOR.y + y,
                                             self.START_VECTOR.z), rot)
        return new_place

    def move_to_final_position(self) -> App.Placement:
        # Endlage in der Front: Stössel zeigt nach hinten (+y), Mitte bei DRUECKER_X_POS / DRUECKER_Y_POS
        rot = App.Rotation(App.Vector(0, 0, 1), 0)
        new_place = App.Placement(App.Vector(self.START_VECTOR.x + self.DRUECKER_X_POS,
                                             self.START_VECTOR.y - self.FRONT_TIEFE + self.MATERIALDICKE,
                                             self.START_VECTOR.z + self.DRUECKER_Y_POS - 0.5 * self.MATERIALDICKE),
                                  rot)
        return new_place
