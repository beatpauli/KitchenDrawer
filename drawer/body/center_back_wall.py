import math

from ..workpiece import Workpiece
from ..workpiece import PartIdentifier
import FreeCAD as App
import Part


class CenterBackWall(Workpiece):

    def __init__(self, workpiece_name):
        super().__init__(workpiece_name)

    def draw(self):
        breite = self.SCHUBLADE_BREITE - self.VERLAENGERUNG_BREITE_LINKS + self.MATERIALDICKE
        v01 = self.START_VECTOR
        v02 = App.Vector(v01.x + breite, v01.y, v01.z)
        v03 = App.Vector(v02.x, v02.y + self.SCHUBLADE_HOEHE, v02.z)
        v04 = App.Vector(v03.x - breite, v03.y, v03.z)
        v05 = self.START_VECTOR

        # Aufnahmen für die linke Seitenwand der rechten Verlängerung
        v06a = App.Vector(v01.x + breite - self.VERLAENGERUNG_BREITE_RECHTS + self.MATERIALDICKE, v01.y, v01.z)
        v06b = App.Vector(v06a.x, v06a.y + self.SCHUBLADE_HOEHE, v06a.z)

        l01 = Part.LineSegment(v01, v02)
        l02 = Part.LineSegment(v02, v03)
        l03 = Part.LineSegment(v03, v04)
        l04 = Part.LineSegment(v04, v05)
        l06 = Part.LineSegment(v06a, v06b)

        edge01 = l01.toShape()
        edge02 = l02.toShape()
        edge03 = l03.toShape()
        edge04 = l04.toShape()

        wire01 = Part.Wire(
            [edge01, edge02, edge03, edge04])
        workpiece = Part.Face(wire01)

        # Aussparungen erstellen
        self.shapes[self.name + " l01"] = self._cut_finger(l01, self.FINGER_BREITE_BREIT, PartIdentifier.SECOND_PART)
        self.shapes[self.name + " l02"] = self._cut_finger(l02, self.FINGER_BREITE_BREIT, PartIdentifier.FIRST_PART)
        # Keine Finger für die obere Kante l03
        self.shapes[self.name + " l04"] = self._cut_finger(l04, self.FINGER_BREITE_BREIT, PartIdentifier.SECOND_PART)

        # Aufnahmen für die linke Seitenwand der rechten Verlängerung
        self.shapes[self.name + " l06"] = self._cut_finger(l06, self.FINGER_BREITE_BREIT, PartIdentifier.SECOND_PART)

        for finger_cut in self.shapes.keys():
            workpiece = workpiece.cut(self.shapes.get(finger_cut))

        self.shapes[self.name] = workpiece

    def move_to_final_position(self) -> App.Placement:
        # Drehe 90° im UZ um die x-Achse
        angle = math.pi / 2
        rot = App.Rotation(App.Vector(1, 0, 0), Radian=angle)
        new_place = App.Placement(App.Vector(
            self.START_VECTOR.x + 0.5 * (self.FRONT_BREITE - self.SCHUBLADE_BREITE) + self.VERLAENGERUNG_BREITE_LINKS -
            self.MATERIALDICKE,
            self.START_VECTOR.y + self.FRONT_TIEFE + self.SCHUBLADE_TIEFE - self.VERLAENGERUNG_TIEFE,
            self.START_VECTOR.z
        ),
            rot)
        return new_place
