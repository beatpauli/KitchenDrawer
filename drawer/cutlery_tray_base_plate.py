import math

from .workpiece import Workpiece
from .workpiece import PartIdentifier
import FreeCAD as App
import Part


class CutleryTrayBasePlate(Workpiece):

    def __init__(self, workpiece_name):
        super().__init__(workpiece_name)

    def draw(self):
        v01 = self.START_VECTOR
        v02 = App.Vector(v01.x + self.BESTECKEINSATZ_BREITE, v01.y, v01.z)
        v03 = App.Vector(v02.x, v02.y + self.BESTECKEINSATZ_TIEFE, v02.z)
        v04 = App.Vector(v03.x - self.BESTECKEINSATZ_BREITE, v03.y, v03.z)

        # Imaginäre Punkte an den Seiten für die Finger der Trennwände
        v90 = App.Vector(v01.x, v01.y + self.BESTECKEINSATZ_POS_TRENNWAND[0], v01.z)  # Trennwand 1, links
        v91 = App.Vector(v02.x, v01.y + self.BESTECKEINSATZ_POS_TRENNWAND[0], v01.z)  # Trennwand 1, rechts
        v92 = App.Vector(v01.x, v01.y + self.BESTECKEINSATZ_POS_TRENNWAND[1], v01.z)  # Trennwand 2, links
        v93 = App.Vector(v02.x, v01.y + self.BESTECKEINSATZ_POS_TRENNWAND[1], v01.z)  # Trennwand 2, rechts
        v94 = App.Vector(v01.x, v01.y + self.BESTECKEINSATZ_POS_TRENNWAND[2], v01.z)  # Trennwand 3, links
        v95 = App.Vector(v02.x, v01.y + self.BESTECKEINSATZ_POS_TRENNWAND[2], v01.z)  # Trennwand 3, rechts

        l01 = Part.LineSegment(v01, v02)
        l02 = Part.LineSegment(v02, v03)
        l03 = Part.LineSegment(v03, v04)
        l04 = Part.LineSegment(v04, v01)
        l90 = Part.LineSegment(v90, v91)
        l91 = Part.LineSegment(v92, v93)
        l92 = Part.LineSegment(v94, v95)

        edge01 = l01.toShape()
        edge02 = l02.toShape()
        edge03 = l03.toShape()
        edge04 = l04.toShape()

        wire01 = Part.Wire(
            [edge01, edge02, edge03, edge04])
        workpiece = Part.Face(wire01)

        self.shapes[self.name + " l01"] = self._cut_finger(l01, self.FINGER_BREITE_SCHMAL, PartIdentifier.FIRST_PART)
        self.shapes[self.name + " l02"] = self._cut_finger(l02, self.FINGER_BREITE_SCHMAL, PartIdentifier.SECOND_PART)
        self.shapes[self.name + " l03"] = self._cut_finger(l03, self.FINGER_BREITE_SCHMAL, PartIdentifier.FIRST_PART)
        self.shapes[self.name + " l04"] = self._cut_finger(l04, self.FINGER_BREITE_SCHMAL, PartIdentifier.SECOND_PART)
        self.shapes[self.name + " l90"] = self._cut_finger(l90, self.FINGER_BREITE_SCHMAL, PartIdentifier.FIRST_PART)
        self.shapes[self.name + " l91"] = self._cut_finger(l91, self.FINGER_BREITE_SCHMAL, PartIdentifier.FIRST_PART)
        self.shapes[self.name + " l92"] = self._cut_finger(l92, self.FINGER_BREITE_SCHMAL, PartIdentifier.FIRST_PART)

        for finger_cut in self.shapes.keys():
            workpiece = workpiece.cut(self.shapes.get(finger_cut))

        self.shapes[self.name] = workpiece

    def move_to_final_position(self) -> App.Placement:
        # keine Drehung
        angle = 0  # 0°
        rot_x = App.Rotation(App.Vector(1, 0, 0), Radian=angle)

        new_place = App.Placement(App.Vector(
            self.START_VECTOR.x + self.VERLAENGERUNG_BREITE_LINKS + 0.5 * (self.FRONT_BREITE - self.SCHUBLADE_BREITE)
            + self.BESTECKEINSATZ_SPIEL,
            self.START_VECTOR.y + self.FRONT_TIEFE + self.BESTECKEINSATZ_SPIEL,
            self.START_VECTOR.z + (self.SCHUBLADE_HOEHE - self.BESTECKEINSATZ_HOEHE)
        ),
            rot_x)
        return new_place
