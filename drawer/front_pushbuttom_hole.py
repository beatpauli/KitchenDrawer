import math

import Draft

from .pushbuttom import Pushbutton
from .workpiece import Workpiece
import FreeCAD as App
import FreeCADGui as Gui
import Part
import Sketcher


class FrontPushbuttonHole(Workpiece):
    AUSSPARUNG_BREITE = Pushbutton.DRUECKER_BREITE
    VERSTAERKUNG_BREITE = 3

    def __init__(self, workpiece_name):
        super().__init__(workpiece_name)

    def draw_outline(self, length, height):
        v01 = App.Vector(self.START_VECTOR.x,
                         self.START_VECTOR.y - 0.5 * height,
                         self.START_VECTOR.z)
        v02 = App.Vector(self.START_VECTOR.x + length - height,
                         self.START_VECTOR.y - 0.5 * height,
                         self.START_VECTOR.z)
        v03 = App.Vector(self.START_VECTOR.x + length - height,
                         self.START_VECTOR.y + 0.5 * height,
                         self.START_VECTOR.z)
        v04 = App.Vector(self.START_VECTOR.x,
                         self.START_VECTOR.y + 0.5 * height,
                         self.START_VECTOR.z)

        # Mittelpunkte der Kreisbogen
        c01 = App.Vector(v01.x, self.START_VECTOR.y, self.START_VECTOR.z)
        c02 = App.Vector(v02.x, self.START_VECTOR.y, self.START_VECTOR.z)

        l01 = Part.LineSegment(v01, v02)
        # Part.ArcOfCircle(Part.Circle(center, axis, radius), start_angle, end_angle)
        a02 = Part.ArcOfCircle(Part.Circle(c01, self.Z_AXIS, 0.5 * height), 0.5 * math.pi, -0.5 * math.pi)
        l03 = Part.LineSegment(v03, v04)
        a04 = Part.ArcOfCircle(Part.Circle(c02, self.Z_AXIS, 0.5 * height), -0.5 * math.pi, 0.5 * math.pi)

        edge01 = l01.toShape()
        edge02 = a02.toShape()
        edge03 = l03.toShape()
        edge04 = a04.toShape()

        wire01 = Part.Wire([edge01, edge02, edge03, edge04])
        shape = Part.Face(wire01)
        return shape

    def draw_cutout(self, length, height):
        v01 = App.Vector(self.START_VECTOR.x - 0.5 * length,
                         self.START_VECTOR.y - 0.5 * height,
                         self.START_VECTOR.z)
        v02 = App.Vector(self.START_VECTOR.x + 0.5 * length,
                         self.START_VECTOR.y - 0.5 * height,
                         self.START_VECTOR.z)
        v03 = App.Vector(self.START_VECTOR.x + 0.5 * length,
                         self.START_VECTOR.y + 0.5 * height,
                         self.START_VECTOR.z)
        v04 = App.Vector(self.START_VECTOR.x - 0.5 * length,
                         self.START_VECTOR.y + 0.5 * height,
                         self.START_VECTOR.z)

        l01 = Part.LineSegment(v01, v02)
        l02 = Part.LineSegment(v02, v03)
        l03 = Part.LineSegment(v03, v04)
        l04 = Part.LineSegment(v04, v01)

        edge01 = l01.toShape()
        edge02 = l02.toShape()
        edge03 = l03.toShape()
        edge04 = l04.toShape()

        wire01 = Part.Wire([edge01, edge02, edge03, edge04])
        shape = Part.Face(wire01)
        return shape

    def draw(self):
        outline = self.draw_outline(self.AUSSPARUNG_BREITE + self.MATERIALDICKE + 2 * self.VERSTAERKUNG_BREITE,
                                    self.MATERIALDICKE + 2 * self.VERSTAERKUNG_BREITE
                                    )
        self.shapes["outline"] = outline

        cutout = self.draw_cutout(self.AUSSPARUNG_BREITE, self.MATERIALDICKE)
        self.shapes["cutout"] = cutout

        pushbutton_hole = outline.cut(cutout)

        self.shapes[self.name] = pushbutton_hole

    def move(self, x, y, r) -> App.Placement:
        # Do nothing, part is already at final position
        rot = App.Rotation(App.Vector(0, 0, 1), Radian=r)
        new_place = App.Placement(App.Vector(self.START_VECTOR.x + x,
                                             self.START_VECTOR.y + y,
                                             self.START_VECTOR.z), rot)
        return new_place

    def move_to_final_position(self) -> App.Placement:
        # Do nothing, part is already at final position
        angle = 0
        rot = App.Rotation(App.Vector(0, 0, 1), Radian=angle)
        new_place = App.Placement(self.START_VECTOR, rot)
        return new_place

    def get_dimension(self) -> dict:
        length = self.number_x * (self.Q1_AUSSEN - self.STRUKTUR_DICKE) - self.STRUKTUR_DICKE
        width = self.number_y * (self.Q1_AUSSEN - self.STRUKTUR_DICKE) - self.STRUKTUR_DICKE
        return {"length": length, "width": width}
