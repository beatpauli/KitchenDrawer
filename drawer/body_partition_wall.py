import math

from .workpiece import Workpiece
from .workpiece import PartIdentifier
import FreeCAD as App
import Part


class BodyPartitionWall(Workpiece):

    def __init__(self, workpiece_name):
        super().__init__(workpiece_name)

    def draw(self):
        v01 = self.START_VECTOR
        v02 = App.Vector(v01.x + (self.SCHUBLADE_TIEFE + self.MATERIALDICKE), v01.y, v01.z)
        v02a = App.Vector(v01.x + (self.MATERIALDICKE + self.SCHUBLADE_TIEFE - self.VERLAENGERUNG_TIEFE), v01.y, v01.z)
        v03 = App.Vector(v02.x, v02.y + self.SCHUBLADE_HOEHE, v02.z)
        v03a = App.Vector(v02a.x, v02.y + self.SCHUBLADE_HOEHE, v02.z)
        v04 = App.Vector(v03.x - (self.SCHUBLADE_TIEFE + self.MATERIALDICKE), v03.y, v03.z)
        v05 = self.START_VECTOR

        # Vordere Arretierung des Besteckträgers
        v06 = App.Vector(v01.x + self.MATERIALDICKE, v01.y + self.SCHUBLADE_HOEHE - self.BESTECKEINSATZ_EINRASTER,
                         v01.z)
        first_lock = Part.makePlane(self.BESTECKEINSATZ_EINRASTER_AUSSPARUNG_BREITE, self.BESTECKEINSATZ_EINRASTER, v06)

        # Hintere Arretierung des Besteckträgers
        v07 = App.Vector(v02a.x - self.MATERIALDICKE - self.BESTECKEINSATZ_EINRASTER_AUSSPARUNG_BREITE,
                         v02a.y + self.SCHUBLADE_HOEHE - self.BESTECKEINSATZ_EINRASTER, v02a.z)
        second_lock = Part.makePlane(self.BESTECKEINSATZ_EINRASTER_AUSSPARUNG_BREITE, self.BESTECKEINSATZ_EINRASTER, v07)

        l01 = Part.LineSegment(v01, v02)
        l02 = Part.LineSegment(v02, v03)
        l03 = Part.LineSegment(v03, v04)
        l04 = Part.LineSegment(v04, v05)

        # Aussparungen für die Finger der mittleren Rückseite
        hl02 = Part.LineSegment(v02a, v03a)

        edge01 = l01.toShape()
        edge02 = l02.toShape()
        edge03 = l03.toShape()
        edge04 = l04.toShape()

        wire01 = Part.Wire(
            [edge01, edge02, edge03, edge04])
        workpiece = Part.Face(wire01)

        self.shapes[self.name + " l01"] = self._cut_finger(l01, self.FINGER_BREITE_BREIT, PartIdentifier.SECOND_PART)
        self.shapes[self.name + " l02"] = self._cut_finger(l02, self.FINGER_BREITE_BREIT, PartIdentifier.SECOND_PART)
        # Keine Finger für die obere Kante l03
        self.shapes[self.name + " l04"] = self._cut_finger(l04, self.FINGER_BREITE_BREIT, PartIdentifier.FIRST_PART)
        # Aussparungen für die Finger der mittleren Rückseite
        self.shapes[self.name + " hl02"] = self._cut_finger(hl02, self.FINGER_BREITE_BREIT, PartIdentifier.SECOND_PART)

        for finger_cut in self.shapes.keys():
            workpiece = workpiece.cut(self.shapes.get(finger_cut))

        # Aussparungen für die Arretierung des Besteckträgers
        workpiece = workpiece.cut(first_lock)
        workpiece = workpiece.cut(second_lock)

        self.shapes[self.name] = workpiece

    def move_to_final_position(self) -> App.Placement:
        # Drehe 90° im UZ um die x-Achse
        angle = math.pi / 2  # 90°
        rot_x = App.Rotation(App.Vector(1, 0, 0), Radian=angle)

        # Drehe 90° im GUZ um die z-Achse
        rot_z = App.Rotation(App.Vector(0, 0, 1), Radian=angle)

        new_place = App.Placement(App.Vector(self.START_VECTOR.x +
                                             self.VERLAENGERUNG_BREITE_LINKS +
                                             0.5 * (self.FRONT_BREITE - self.SCHUBLADE_BREITE) -
                                             self.MATERIALDICKE,
                                             self.START_VECTOR.y + (self.FRONT_TIEFE - self.MATERIALDICKE),
                                             self.START_VECTOR.z),
                                  rot_z.multiply(rot_x))
        return new_place
