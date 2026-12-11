import math

from .front_handle import FrontHandle
from .front_patern import FrontPatern
from .front_pushbuttom_hole import FrontPushbuttonHole
from .workpiece import Workpiece
from .workpiece import PartIdentifier
import FreeCAD as App
import Part


class Front(Workpiece):

    def __init__(self, workpiece_name):
        super().__init__(workpiece_name)

    def draw(self):
        v01 = self.START_VECTOR
        v02 = App.Vector(v01.x + self.FRONT_BREITE, v01.y, v01.z)
        v03 = App.Vector(v02.x, v02.y + self.FRONT_HOEHE, v02.z)
        v04 = App.Vector(v03.x - self.FRONT_BREITE, v03.y, v03.z)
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
        self.shapes[self.name + " l01"] = self._cut_finger(l01, self.FINGER_BREITE_BREIT, PartIdentifier.SECOND_PART)
        self.shapes[self.name + " l02"] = self._cut_finger(l02, self.FINGER_BREITE_SCHMAL, PartIdentifier.SECOND_PART)
        self.shapes[self.name + " l03"] = self._cut_finger(l03, self.FINGER_BREITE_BREIT, PartIdentifier.SECOND_PART)
        self.shapes[self.name + " l04"] = self._cut_finger(l04, self.FINGER_BREITE_SCHMAL, PartIdentifier.SECOND_PART)

        for finger_cut in self.shapes.keys():
            workpiece = workpiece.cut(self.shapes.get(finger_cut))

        handle = FrontHandle("Griffmulde")
        handle.draw()

        handle_outline_shape = handle.shapes.get("outline")
        move_x = self.GRIFF_X_POS
        move_y = self.GRIFF_Y_POS
        handle_outline_shape.Placement = handle_outline_shape.Placement.multiply(handle.move(move_x, move_y, 0))

        handle_cutout_shape = handle.shapes.get("cutout")
        handle_cutout_shape.Placement = handle_cutout_shape.Placement.multiply(handle.move(move_x, move_y, 0))

        hole = FrontPushbuttonHole("Drückeraussparung")
        hole.draw()

        push_outline_shape = hole.shapes.get("outline")
        move_x = self.DRUECKER_X_POS
        move_y = self.DRUECKER_Y_POS
        push_outline_shape.Placement = push_outline_shape.Placement.multiply(hole.move(move_x, move_y, 0))

        push_cutout_shape = hole.shapes.get("cutout")
        push_cutout_shape.Placement = push_cutout_shape.Placement.multiply(hole.move(move_x, move_y, 0))

        # patern = FrontPatern("Muster", 15, 3)
        # dim = patern.get_dimension()
        # move_x = 0.5 * (self.FRONT_BREITE - dim["length"]) - patern.STRUKTUR_DICKE
        # move_y = 0.5 * (self.FRONT_HOEHE - dim["width"]) - patern.STRUKTUR_DICKE
        # patern.draw(move_x, move_y, {handle_outline_shape, push_outline_shape})
        # patern_shape = patern.shapes.get(patern.name)
        # workpiece = workpiece.cut(patern_shape)

        workpiece = workpiece.cut(handle_cutout_shape)
        workpiece = workpiece.cut(push_cutout_shape)

        self.shapes[self.name] = workpiece

    def move_to_final_position(self) -> App.Placement:
        # Drehe 90° um die x-Achse
        angle = math.pi / 2  # 90°
        rot = App.Rotation(App.Vector(1, 0, 0), Radian=angle)
        new_place = App.Placement(App.Vector(self.START_VECTOR.x,
                                             self.START_VECTOR.y + self.MATERIALDICKE,
                                             self.START_VECTOR.z),
                                  rot)
        return new_place
