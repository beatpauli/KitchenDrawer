import math

from .front_handle import FrontHandle
from .front_pushbuttom_hole import FrontPushbuttonHole
from .front_rear_pushbuttom_hole import FrontRearPushbuttonHole
from .workpiece import Workpiece
from .workpiece import PartIdentifier
import FreeCAD as App
import Part


class FrontRear(Workpiece):

    def __init__(self, workpiece_name):
        super().__init__(workpiece_name)

    def draw(self):
        v01 = self.START_VECTOR
        v02 = App.Vector(v01.x + self.FRONT_BREITE, v01.y, v01.z)
        v03 = App.Vector(v02.x, v02.y + self.FRONT_HOEHE, v02.z)
        v04 = App.Vector(v03.x - self.FRONT_BREITE, v03.y, v03.z)
        v05 = self.START_VECTOR

        # Aufnahmen für die linke Seitenwand
        v06a = App.Vector(v01.x + 0.5 * (self.FRONT_BREITE - self.SCHUBLADE_BREITE) + self.MATERIALDICKE, v01.y, v01.z)
        v06b = App.Vector(v06a.x, v06a.y + self.SCHUBLADE_HOEHE, v06a.z)

        # Aufnahmen für die mittlere Seitenwand
        v07a = App.Vector(v01.x + 0.5 * (self.FRONT_BREITE - self.SCHUBLADE_BREITE) + self.VERLAENGERUNG_BREITE_LINKS,
                          v01.y, v01.z)
        v07b = App.Vector(v07a.x, v07a.y + self.SCHUBLADE_HOEHE, v07a.z)

        # Aufnahmen für die rechte Seitenwand
        v08a = App.Vector(v01.x + 0.5 * (self.FRONT_BREITE + self.SCHUBLADE_BREITE), v01.y, v01.z)
        v08b = App.Vector(v08a.x, v08a.y + self.SCHUBLADE_HOEHE, v08a.z)

        l01 = Part.LineSegment(v01, v02)
        l02 = Part.LineSegment(v02, v03)
        l03 = Part.LineSegment(v03, v04)
        l04 = Part.LineSegment(v04, v05)
        l06 = Part.LineSegment(v06a, v06b)
        l07 = Part.LineSegment(v07a, v07b)
        l08 = Part.LineSegment(v08a, v08b)

        edge01 = l01.toShape()
        edge02 = l02.toShape()
        edge03 = l03.toShape()
        edge04 = l04.toShape()

        wire01 = Part.Wire(
            [edge01, edge02, edge03, edge04])
        workpiece = Part.Face(wire01)

        # Aussparungen erstellen
        self.shapes[self.name + " l01"] = self._cut_finger(l01, self.FINGER_BREITE_BREIT, PartIdentifier.SECOND_PART)
        self.shapes[self.name + " l02"] = self._cut_finger(l02, self.FINGER_BREITE_SCHMAL, PartIdentifier.SECOND_PART)
        self.shapes[self.name + " l03"] = self._cut_finger(l03, self.FINGER_BREITE_BREIT, PartIdentifier.SECOND_PART)
        self.shapes[self.name + " l04"] = self._cut_finger(l04, self.FINGER_BREITE_SCHMAL, PartIdentifier.SECOND_PART)
        self.shapes[self.name + " l06"] = self._cut_finger(l06, self.FINGER_BREITE_BREIT, PartIdentifier.FIRST_PART)
        self.shapes[self.name + " l07"] = self._cut_finger(l07, self.FINGER_BREITE_BREIT, PartIdentifier.FIRST_PART)
        self.shapes[self.name + " l08"] = self._cut_finger(l08, self.FINGER_BREITE_BREIT, PartIdentifier.FIRST_PART)

        for finger_cut in self.shapes.keys():
            workpiece = workpiece.cut(self.shapes.get(finger_cut))

        handle = FrontHandle("Griffmulde")
        handle.draw()

        cutout_shape = handle.shapes.get("cutout")
        move_x = self.GRIFF_X_POS
        move_y = self.GRIFF_Y_POS
        cutout_shape.Placement = cutout_shape.Placement.multiply(handle.move(move_x, move_y, 0))
        workpiece = workpiece.cut(cutout_shape)

        # hole = FrontRearPushbuttonHole("Drückeraussparung_Rueckseite")
        # hole.draw()

        # push_cutout_shape = hole.shapes.get("Drückeraussparung_Rueckseite")
        # move_x = self.DRUECKER_X_POS
        # move_y = self.DRUECKER_Y_POS
        # push_cutout_shape.Placement = push_cutout_shape.Placement.multiply(hole.move(move_x, move_y, 0))
        # workpiece = workpiece.cut(push_cutout_shape)


        self.shapes[self.name] = workpiece

    def move_to_final_position(self) -> App.Placement:
        # Drehe 90° um die x-Achse
        angle = math.pi / 2  # -90°
        rot = App.Rotation(App.Vector(1, 0, 0), Radian=angle)
        new_place = App.Placement(App.Vector(self.START_VECTOR.x,
                                             self.START_VECTOR.y + self.FRONT_TIEFE,
                                             self.START_VECTOR.z),
                                  rot)
        return new_place
