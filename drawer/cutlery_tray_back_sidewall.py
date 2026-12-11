import math

from .workpiece import Workpiece
from .workpiece import PartIdentifier
import FreeCAD as App
import Part


class CutleryTrayBackSidewall(Workpiece):

    def __init__(self, workpiece_name):
        super().__init__(workpiece_name)

    def draw(self):
        v00 = self.START_VECTOR
        v01 = App.Vector(v00.x + (self.MATERIALDICKE + self.BESTECKEINSATZ_SPIEL), v00.y, v00.z)
        v02 = App.Vector(v01.x + self.BESTECKEINSATZ_BREITE, v01.y, v01.z)
        v03 = App.Vector(v02.x, v02.y + (self.BESTECKEINSATZ_HOEHE - self.BESTECKEINSATZ_EINRASTER), v02.z)
        v04 = App.Vector(v03.x + (self.MATERIALDICKE + self.BESTECKEINSATZ_SPIEL), v03.y, v03.z)
        v05 = App.Vector(v04.x, v04.y + self.BESTECKEINSATZ_EINRASTER, v04.z)
        v06 = App.Vector(v05.x - (self.BESTECKEINSATZ_BREITE + 2 * (self.MATERIALDICKE + self.BESTECKEINSATZ_SPIEL)),
                         v05.y, v05.z)
        v07 = App.Vector(v06.x, v06.y - self.BESTECKEINSATZ_EINRASTER, v06.z)
        v08 = App.Vector(v07.x + (self.MATERIALDICKE + self.BESTECKEINSATZ_SPIEL), v07.y, v07.z)
        v09 = v01

        v90 = App.Vector(v01.x, v05.y, v05.z)  # Imaginärer Punkt auf der linken Seite für die Finger
        v91 = App.Vector(v02.x, v05.y, v05.z)  # Imaginärer Punkt auf der rechten Seite für die Finger

        l01 = Part.LineSegment(v01, v02)  # Untere Kante, Finger
        l90 = Part.LineSegment(v90, v01)  # Imaginäre Linie links über die ganze Höhe, Finger
        l02 = Part.LineSegment(v02, v03)  # Seite, keine Finger
        l03 = Part.LineSegment(v03, v04)  # Einraster Breite, keine Finger
        l91 = Part.LineSegment(v02, v91)  # Imaginäre Linie rechts über die ganze Höhe, Finger
        l04 = Part.LineSegment(v04, v05)  # Einraster Höhe, keine Finger
        l05 = Part.LineSegment(v05, v06)  # Obere Kante, keine Finger
        l06 = Part.LineSegment(v06, v07)  # Einraster Höhe, keine Finger
        l07 = Part.LineSegment(v07, v08)  # Einraster Breite, keine Finger
        l08 = Part.LineSegment(v08, v09)  # Seite, keine Finger

        edge01 = l01.toShape()
        edge02 = l02.toShape()
        edge03 = l03.toShape()
        edge04 = l04.toShape()
        edge05 = l05.toShape()
        edge06 = l06.toShape()
        edge07 = l07.toShape()
        edge08 = l08.toShape()

        wire01 = Part.Wire(
            [edge01, edge02, edge03, edge04, edge05, edge06, edge07, edge08])
        workpiece = Part.Face(wire01)

        self.shapes[self.name + " l01"] = self._cut_finger(l01, self.FINGER_BREITE_SCHMAL, PartIdentifier.SECOND_PART)
        self.shapes[self.name + " l90"] = self._cut_finger(l90, self.FINGER_BREITE_SCHMAL, PartIdentifier.SECOND_PART)
        self.shapes[self.name + " l91"] = self._cut_finger(l91, self.FINGER_BREITE_SCHMAL, PartIdentifier.FIRST_PART)

        for finger_cut in self.shapes.keys():
            workpiece = workpiece.cut(self.shapes.get(finger_cut))

        # workpiece.extrude()
        self.shapes[self.name] = workpiece

    def move_to_final_position(self) -> App.Placement:
        # Drehe 90° im UZ um die x-Achse
        angle = math.pi / 2  # 90°
        rot_x = App.Rotation(App.Vector(1, 0, 0), Radian=angle)

        new_place = App.Placement(App.Vector(
            self.START_VECTOR.x + self.VERLAENGERUNG_BREITE_LINKS + 0.5 * (self.FRONT_BREITE - self.SCHUBLADE_BREITE)
            - self.MATERIALDICKE,
            self.START_VECTOR.y + self.FRONT_TIEFE + self.SCHUBLADE_TIEFE - self.VERLAENGERUNG_TIEFE -
            self.MATERIALDICKE - self.BESTECKEINSATZ_SPIEL,
            self.START_VECTOR.z + (self.SCHUBLADE_HOEHE - self.BESTECKEINSATZ_HOEHE)
        ),
            rot_x)
        return new_place
