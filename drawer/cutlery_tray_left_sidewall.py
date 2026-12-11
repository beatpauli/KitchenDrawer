import math

from .workpiece import Workpiece
from .workpiece import PartIdentifier
import FreeCAD as App
import Part


class CutleryTrayLeftSidewall(Workpiece):

    def __init__(self, workpiece_name):
        super().__init__(workpiece_name)

    def draw(self):
        v01 = self.START_VECTOR
        v02 = App.Vector(v01.x + self.BESTECKEINSATZ_TIEFE, v01.y, v01.z)
        v03 = App.Vector(v02.x, v02.y + self.BESTECKEINSATZ_HOEHE, v02.z)
        v04 = App.Vector(v03.x - self.BESTECKEINSATZ_TIEFE, v03.y, v03.z)
        v05 = self.START_VECTOR

        # Positionen für die Aufnahme der Unterteiler
        v02a = App.Vector(v01.x + self.BESTECKEINSATZ_POS_TRENNWAND[0] + self.MATERIALDICKE, v01.y, v01.z)
        v03a = App.Vector(v02a.x, v02a.y + self.BESTECKEINSATZ_HOEHE, v02a.z)

        v02b = App.Vector(v01.x + self.BESTECKEINSATZ_POS_TRENNWAND[1] + self.MATERIALDICKE, v01.y, v01.z)
        v03b = App.Vector(v02b.x, v02b.y + self.BESTECKEINSATZ_HOEHE, v02b.z)

        v02c = App.Vector(v01.x + self.BESTECKEINSATZ_POS_TRENNWAND[2] + self.MATERIALDICKE, v01.y, v01.z)
        v03c = App.Vector(v02c.x, v02c.y + self.BESTECKEINSATZ_HOEHE, v02c.z)

        l01 = Part.LineSegment(v01, v02)
        l02 = Part.LineSegment(v02, v03)
        l03 = Part.LineSegment(v03, v04)
        l04 = Part.LineSegment(v04, v05)

        # Linien für die Aufnahme der Unterteiler
        l02a = Part.LineSegment(v02a, v03a)
        l02b = Part.LineSegment(v02b, v03b)
        l02c = Part.LineSegment(v02c, v03c)

        edge01 = l01.toShape()
        edge02 = l02.toShape()
        edge03 = l03.toShape()
        edge04 = l04.toShape()

        wire01 = Part.Wire(
            [edge01, edge02, edge03, edge04])
        workpiece = Part.Face(wire01)

        self.shapes[self.name + " l01"] = self._cut_finger(l01, self.FINGER_BREITE_SCHMAL, PartIdentifier.SECOND_PART)
        self.shapes[self.name + " l02"] = self._cut_finger(l02, self.FINGER_BREITE_SCHMAL, PartIdentifier.SECOND_PART)
        # Keine Finger für die obere Kante l03
        self.shapes[self.name + " l04"] = self._cut_finger(l04, self.FINGER_BREITE_SCHMAL, PartIdentifier.FIRST_PART)
        # Aussparungen für die Aufnahme der Unterteiler
        self.shapes[self.name + " l02a"] = self._cut_finger(l02a, self.FINGER_BREITE_SCHMAL, PartIdentifier.SECOND_PART)
        self.shapes[self.name + " l02b"] = self._cut_finger(l02b, self.FINGER_BREITE_SCHMAL, PartIdentifier.SECOND_PART)
        self.shapes[self.name + " l02c"] = self._cut_finger(l02c, self.FINGER_BREITE_SCHMAL, PartIdentifier.SECOND_PART)

        for finger_cut in self.shapes.keys():
            workpiece = workpiece.cut(self.shapes.get(finger_cut))

        self.shapes[self.name] = workpiece

    def move_to_final_position(self) -> App.Placement:
        # Drehe 90° im GUZ um die x-Achse
        angle = math.pi / 2  # 90°
        rot_x = App.Rotation(App.Vector(1, 0, 0), Radian=angle)

        # Drehe 90° im GUZ um die z-Achse
        rot_z = App.Rotation(App.Vector(0, 0, 1), Radian=angle)

        new_place = App.Placement(
            App.Vector(self.START_VECTOR.x + self.VERLAENGERUNG_BREITE_LINKS + 0.5 * (
                        self.FRONT_BREITE - self.SCHUBLADE_BREITE) + self.BESTECKEINSATZ_SPIEL,
                       self.START_VECTOR.y + self.FRONT_TIEFE + self.BESTECKEINSATZ_SPIEL,
                       self.START_VECTOR.z + (self.SCHUBLADE_HOEHE - self.BESTECKEINSATZ_HOEHE)),
            rot_z.multiply(rot_x))

        # new_place = App.Placement(
        #     App.Vector(self.START_VECTOR.x + self.VERLAENGERUNG_BREITE_LINKS + 0.5 * (self.FRONT_BREITE - self.SCHUBLADE_BREITE) - self.MATERIALDICKE,
        #                self.START_VECTOR.y + (self.FRONT_TIEFE - self.MATERIALDICKE),
        #                self.START_VECTOR.z),
        #     rot_z.multiply(rot_x))
        return new_place
