import math

from .workpiece import Workpiece
from .workpiece import PartIdentifier
import FreeCAD as App
import Part


class FrontLeftFace(Workpiece):

    def __init__(self, workpiece_name):
        super().__init__(workpiece_name)

    def draw(self):
        v01 = self.START_VECTOR
        v02 = App.Vector(v01.x + self.FRONT_HOEHE, v01.y, v01.z)
        v03 = App.Vector(v02.x, v02.y + self.FRONT_TIEFE, v02.z)
        v04 = App.Vector(v03.x - self.FRONT_HOEHE, v03.y, v03.z)
        v05 = self.START_VECTOR

        l01 = Part.LineSegment(v01, v02)
        l02 = Part.LineSegment(v02, v03)
        l03 = Part.LineSegment(v03, v04)
        l04 = Part.LineSegment(v04, v05)

        edge01 = l01.toShape()
        edge02 = l02.toShape()
        edge03 = l03.toShape()
        edge04 = l04.toShape()

        wire01 = Part.Wire(
            [edge01, edge02, edge03, edge04])
        workpiece = Part.Face(wire01)

        # Aussparungen erstellen
        self.shapes[self.name + " l01"] = self._cut_finger(l01, self.FINGER_BREITE_SCHMAL, PartIdentifier.FIRST_PART)
        self.shapes[self.name + " l02"] = self._cut_finger(l02, self.FINGER_BREITE_SCHMAL, PartIdentifier.SECOND_PART)
        self.shapes[self.name + " l03"] = self._cut_finger(l03, self.FINGER_BREITE_SCHMAL, PartIdentifier.FIRST_PART)
        self.shapes[self.name + " l04"] = self._cut_finger(l04, self.FINGER_BREITE_SCHMAL, PartIdentifier.SECOND_PART)

        for finger_cut in self.shapes.keys():
            workpiece = workpiece.cut(self.shapes.get(finger_cut))

        self.shapes[self.name] = workpiece

    def move_to_final_position(self) -> App.Placement:
        # Drehe 90° um die y-Achse
        angle = -math.pi / 2  # -90°
        rot = App.Rotation(App.Vector(0, 1, 0), Radian=angle)
        new_place = App.Placement(App.Vector(self.START_VECTOR.x + self.MATERIALDICKE,
                                             self.START_VECTOR.y,
                                             self.START_VECTOR.z),
                                  rot)
        return new_place
