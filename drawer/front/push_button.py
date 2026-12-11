import math

import Draft

from ..workpiece import Workpiece
import FreeCAD as App
import FreeCADGui as Gui
import Part
import Sketcher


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

    def draw_outline_rect(self):
        rect1 = Part.makePlane(self.DRUECKER_BREITE, self.DRUECKER_LAENGE, self.START_VECTOR)
        v_rect2 = App.Vector(self.START_VECTOR.x - self.ANSCHLAG_BREITE,
                             self.START_VECTOR.y + self.DRUECKER_LAENGE,
                             self.START_VECTOR.z)
        rect2 = Part.makePlane(self.ANSCHLAG_BREITE, self.ANSCHLAG_LAENGE, v_rect2)
        v_rect3 = App.Vector(self.START_VECTOR.x + 0.5 * (self.DRUECKER_BREITE - self.STOESSEL_BREITE),
                             self.START_VECTOR.y + self.DRUECKER_LAENGE + self.ANSCHLAG_LAENGE,
                             self.START_VECTOR.z)
        rect3 = Part.makePlane(self.STOESSEL_BREITE, self.STOESSEL_LAENGE, v_rect3)

        outline = rect1.fuse(rect2).fuse(rect3)
        outline.makeFillet(1, outline.Edges)
        return outline

    def draw_outline(self):
        v01 = App.Vector(self.START_VECTOR.x - 0.5 * self.DRUECKER_BREITE, self.START_VECTOR.y, self.START_VECTOR.z)
        v02 = App.Vector(v01.x + self.DRUECKER_BREITE, v01.y, v01.z)
        v03 = App.Vector(v02.x, v02.y + self.DRUECKER_LAENGE, v02.z)
        v04 = App.Vector(v03.x + self.ANSCHLAG_BREITE, v03.y, v03.z)
        v05 = App.Vector(v04.x, v04.y + self.ANSCHLAG_LAENGE, v04.z)
        v06 = App.Vector(v01.x + 0.5 * (self.DRUECKER_BREITE + self.STOESSEL_BREITE), v05.y, v05.z)
        v07 = App.Vector(v06.x, v06.y + self.STOESSEL_LAENGE, v06.z)
        v08 = App.Vector(v07.x - self.STOESSEL_BREITE, v07.y, v07.z)
        v09 = App.Vector(v08.x, v08.y - self.STOESSEL_LAENGE, v08.z)
        v10 = App.Vector(v01.x - self.ANSCHLAG_BREITE, v09.y, v09.z)
        v11 = App.Vector(v10.x, v10.y - self.ANSCHLAG_LAENGE, v10.z)
        v12 = App.Vector(v11.x + self.ANSCHLAG_BREITE, v11.y, v11.z)
        v13 = App.Vector(v12.x, v12.y - self.DRUECKER_LAENGE, v12.z)

        l01 = Part.LineSegment(v01, v02)
        l02 = Part.LineSegment(v02, v03)
        shapes = self._round_vertex(l01, l02, 2.0)
        l01 = shapes.get("line_1")
        a01 = shapes.get("arc")
        l02 = shapes.get("line_2")

        l03 = Part.LineSegment(v03, v04)
        shapes = self._round_vertex(l02, l03, 0.4)
        l02 = shapes.get("line_1")
        a02 = shapes.get("arc")
        l03 = shapes.get("line_2")

        l04 = Part.LineSegment(v04, v05)
        shapes = self._round_vertex(l03, l04, 0.4)
        l03 = shapes.get("line_1")
        a03 = shapes.get("arc")
        l04 = shapes.get("line_2")

        l05 = Part.LineSegment(v05, v06)
        shapes = self._round_vertex(l04, l05, 0.4)
        l04 = shapes.get("line_1")
        a04 = shapes.get("arc")
        l05 = shapes.get("line_2")

        l06 = Part.LineSegment(v06, v07)
        shapes = self._round_vertex(l05, l06, 0.4)
        l05 = shapes.get("line_1")
        a05 = shapes.get("arc")
        l06 = shapes.get("line_2")

        l07 = Part.LineSegment(v07, v08)
        shapes = self._round_vertex(l06, l07, 0.4)
        l06 = shapes.get("line_1")
        a06 = shapes.get("arc")
        l07 = shapes.get("line_2")

        l08 = Part.LineSegment(v08, v09)
        shapes = self._round_vertex(l07, l08, 0.4)
        l07 = shapes.get("line_1")
        a07 = shapes.get("arc")
        l08 = shapes.get("line_2")

        l09 = Part.LineSegment(v09, v10)
        shapes = self._round_vertex(l08, l09, 0.4)
        l08 = shapes.get("line_1")
        a08 = shapes.get("arc")
        l09 = shapes.get("line_2")

        l10 = Part.LineSegment(v10, v11)
        shapes = self._round_vertex(l09, l10, 0.4)
        l09 = shapes.get("line_1")
        a09 = shapes.get("arc")
        l10 = shapes.get("line_2")

        l11 = Part.LineSegment(v11, v12)
        shapes = self._round_vertex(l10, l11, 0.4)
        l10 = shapes.get("line_1")
        a10 = shapes.get("arc")
        l11 = shapes.get("line_2")

        l12 = Part.LineSegment(v12, v13)
        shapes = self._round_vertex(l11, l12, 0.4)
        l11 = shapes.get("line_1")
        a11 = shapes.get("arc")
        l12 = shapes.get("line_2")

        shapes = self._round_vertex(l12, l01, 2.0)
        l12 = shapes.get("line_1")
        a12 = shapes.get("arc")
        l01 = shapes.get("line_2")

        edge01 = l01.toShape()
        edge02 = a01.toShape()
        edge03 = l02.toShape()
        edge04 = a02.toShape()
        edge05 = l03.toShape()
        edge06 = a03.toShape()
        edge07 = l04.toShape()
        edge08 = a04.toShape()
        edge09 = l05.toShape()
        edge10 = a05.toShape()
        edge11 = l06.toShape()
        edge12 = a06.toShape()
        edge13 = l07.toShape()
        edge14 = a07.toShape()
        edge15 = l08.toShape()
        edge16 = a08.toShape()
        edge17 = l09.toShape()
        edge18 = a09.toShape()
        edge19 = l10.toShape()
        edge20 = a10.toShape()
        edge21 = l11.toShape()
        edge22 = a11.toShape()
        edge23 = l12.toShape()
        edge24 = a12.toShape()

        wire01 = Part.Wire([edge01, edge02, edge03, edge04, edge05, edge06, edge07, edge08, edge09, edge10, edge11,
                            edge12, edge13, edge14, edge15, edge16, edge17, edge18, edge19, edge20, edge21, edge22,
                            edge23, edge24]
                           )

        shape = Part.Face(wire01)
        return shape

    def draw(self):
        pushbutton = self.draw_outline()
        self.shapes[self.name] = pushbutton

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
        new_place = App.Placement(App.Vector(self.START_VECTOR.x + self.DRUECKER_X_POS,
                                             self.START_VECTOR.y - self.FRONT_TIEFE + self.MATERIALDICKE,
                                             self.START_VECTOR.z + self.DRUECKER_Y_POS - 0.5 * self.MATERIALDICKE),
                                  rot)
        return new_place

    def get_dimension(self) -> dict:
        length = self.number_x * (self.Q1_AUSSEN - self.STRUKTUR_DICKE) - self.STRUKTUR_DICKE
        width = self.number_y * (self.Q1_AUSSEN - self.STRUKTUR_DICKE) - self.STRUKTUR_DICKE
        return {"length": length, "width": width}
