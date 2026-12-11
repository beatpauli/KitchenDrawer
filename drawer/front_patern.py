import math

import Draft

from .workpiece import Workpiece
import FreeCAD as App
import FreeCADGui as Gui
import Part
import Sketcher


class FrontPatern(Workpiece):
    # Muster auf der Front
    STRUKTUR_DICKE = 2.5
    # Q1: Quadrat aussen
    Q1_AUSSEN = 32
    Q1_AUSSEN_R_INNEN = 3
    Q1_AUSSEN_R_AUSSEN = Q1_AUSSEN_R_INNEN + STRUKTUR_DICKE

    Q1_INNEN = 24
    Q1_INNEN_R_INNEN = 2
    Q1_INNEN_R_AUSSEN = Q1_INNEN_R_INNEN + STRUKTUR_DICKE

    # Inneres, um 45° gedrehtes Quadrat
    Q3_INNEN = 2
    Q3_AUSSEN = Q3_INNEN + 2 * STRUKTUR_DICKE

    # Vom inneren Quadrat, vier in alle Richtungen zeigende Rechtecke
    RECT_LAENGE = 0.5 * (Q1_AUSSEN - Q3_INNEN * math.sqrt(2) - 2 * STRUKTUR_DICKE)
    RECT_VERSATZ_LAENGS = 0.5 * (Q1_AUSSEN + Q3_INNEN * math.sqrt(2))
    RECT_VERSATZ_BREITE = 0.5 * (Q1_AUSSEN - STRUKTUR_DICKE)

    def __init__(self, workpiece_name, number_x, number_y):
        super().__init__(workpiece_name)
        self.number_x = number_x
        self.number_y = number_y

    def draw_square(self, start, length, radius):
        v01 = App.Vector(start.x + radius,
                         start.y,
                         start.z)
        v02 = App.Vector(start.x + length - radius,
                         start.y,
                         start.z)
        v03 = App.Vector(start.x + length,
                         start.y + radius,
                         start.z)
        v04 = App.Vector(start.x + length,
                         start.y + length - radius,
                         start.z)
        v05 = App.Vector(start.x + length - radius,
                         start.y + length,
                         start.z)
        v06 = App.Vector(start.x + radius,
                         start.y + length,
                         start.z)
        v07 = App.Vector(start.x,
                         start.y + length - radius,
                         start.z)
        v08 = App.Vector(start.x,
                         start.y + radius,
                         start.z)

        # Mittelpunkte der Kreisbogen
        c01 = App.Vector(v01.x, v08.y, start.z)
        c02 = App.Vector(v02.x, v03.y, start.z)
        c03 = App.Vector(v05.x, v04.y, start.z)
        c04 = App.Vector(v06.x, v07.y, start.z)

        l01 = Part.LineSegment(v01, v02)
        # Part.ArcOfCircle(Part.Circle(center, axis, radius), start_angle, end_angle)
        a02 = Part.ArcOfCircle(Part.Circle(c02, App.Vector(0, 0, 1), radius),
                               1.5 * math.pi, 0)
        l03 = Part.LineSegment(v03, v04)
        a04 = Part.ArcOfCircle(Part.Circle(c03, App.Vector(0, 0, 1), radius),
                               0, 0.5 * math.pi)
        l05 = Part.LineSegment(v05, v06)
        a06 = Part.ArcOfCircle(Part.Circle(c04, App.Vector(0, 0, 1), radius),
                               0.5 * math.pi, math.pi)
        l07 = Part.LineSegment(v07, v08)
        a08 = Part.ArcOfCircle(Part.Circle(c01, App.Vector(0, 0, 1), radius),
                               math.pi, 1.5 * math.pi)

        edge01 = l01.toShape()
        edge02 = a02.toShape()
        edge03 = l03.toShape()
        edge04 = a04.toShape()
        edge05 = l05.toShape()
        edge06 = a06.toShape()
        edge07 = l07.toShape()
        edge08 = a08.toShape()

        wire01 = Part.Wire([edge01, edge02, edge03, edge04, edge05, edge06, edge07, edge08])
        shape = Part.Face(wire01)
        return shape

    def draw_patern_element(self):
        # Äusseres Quadrat
        q1 = self.draw_square(self.START_VECTOR, self.Q1_AUSSEN, self.Q1_AUSSEN_R_AUSSEN)
        q2 = self.draw_square(self.START_VECTOR, self.Q1_AUSSEN - (2 * self.STRUKTUR_DICKE), self.Q1_AUSSEN_R_INNEN)
        q2.Placement = q2.Placement.multiply(self.move(self.STRUKTUR_DICKE, self.STRUKTUR_DICKE, 0))
        q1 = q1.cut(q2)

        # Inners Quadrat
        q3 = self.draw_square(self.START_VECTOR, self.Q1_INNEN, self.Q1_INNEN_R_AUSSEN)
        q4 = self.draw_square(self.START_VECTOR, self.Q1_INNEN - (2 * self.STRUKTUR_DICKE), self.Q1_INNEN_R_INNEN)
        q4.Placement = q4.Placement.multiply(self.move(self.STRUKTUR_DICKE, self.STRUKTUR_DICKE, 0))
        q3 = q3.cut(q4)
        offset = 0.5 * (self.Q1_AUSSEN - self.Q1_INNEN)
        q3.Placement = q3.Placement.multiply(self.move(offset, offset, 0))

        q1 = q1.fuse(q3)

        # Ecken in den vier Quadranten
        q3 = self.draw_square(self.START_VECTOR, self.Q1_INNEN, self.Q1_INNEN_R_AUSSEN)
        q4 = self.draw_square(self.START_VECTOR, self.Q1_INNEN - (2 * self.STRUKTUR_DICKE), self.Q1_INNEN_R_INNEN)
        q4.Placement = q4.Placement.multiply(self.move(self.STRUKTUR_DICKE, self.STRUKTUR_DICKE, 0))
        q3 = q3.cut(q4)

        rect = Part.makePlane(0.5 * self.Q1_INNEN, 0.5 * self.Q1_INNEN, self.START_VECTOR)
        arc1 = rect.common(q3)
        offset_far = self.Q1_AUSSEN - 0.5 * (self.Q1_INNEN + self.STRUKTUR_DICKE)
        arc1.Placement = arc1.Placement.multiply(self.move(offset_far, offset_far, 0))
        q1 = q1.fuse(arc1)

        arc2 = rect.common(q3)
        offset_near = 0.5 * (self.Q1_INNEN + self.STRUKTUR_DICKE)
        arc2.Placement = arc2.Placement.multiply(self.move(offset_near, offset_far, math.pi / 2))
        q1 = q1.fuse(arc2)

        arc3 = rect.common(q3)
        offset_near = 0.5 * (self.Q1_INNEN + self.STRUKTUR_DICKE)
        arc3.Placement = arc3.Placement.multiply(self.move(offset_near, offset_near, math.pi))
        q1 = q1.fuse(arc3)

        arc4 = rect.common(q3)
        offset_near = 0.5 * (self.Q1_INNEN + self.STRUKTUR_DICKE)
        arc4.Placement = arc4.Placement.multiply(self.move(offset_far, offset_near, -math.pi / 2))
        q1 = q1.fuse(arc4)

        # Zentrales, um 45° gedrehtes Quadrat
        q4 = Part.makePlane(self.Q3_AUSSEN, self.Q3_AUSSEN, self.START_VECTOR)
        q5_start_vec = App.Vector(self.START_VECTOR.x + self.STRUKTUR_DICKE,
                                  self.START_VECTOR.y + self.STRUKTUR_DICKE,
                                  self.START_VECTOR.y)
        q5 = Part.makePlane(self.Q3_INNEN, self.Q3_INNEN, q5_start_vec)
        q4 = q4.cut(q5)
        # Drehe 180° im GUZ um die z-Achse
        rot_z = App.Rotation(App.Vector(0, 0, 1), Radian=math.pi / 4)
        new_place = App.Placement(App.Vector(self.START_VECTOR.x + 0.5 * self.Q1_AUSSEN,
                                             self.START_VECTOR.y + 0.5 * self.Q1_AUSSEN - self.Q3_AUSSEN / math.sqrt(2),
                                             self.START_VECTOR.z),
                                  rot_z)
        q4.Placement = q4.Placement.multiply(new_place)

        q1 = q1.fuse(q4)

        # Verbindungslinien in allen vier Richtungen zum zentralen, um 45° gedrehten Quadrat
        rect1_start = App.Vector(self.START_VECTOR.x + self.RECT_VERSATZ_LAENGS,
                                 self.START_VECTOR.y + self.RECT_VERSATZ_BREITE,
                                 self.START_VECTOR.z)
        rect1 = Part.makePlane(self.RECT_LAENGE, self.STRUKTUR_DICKE, rect1_start)
        q1 = q1.fuse(rect1)

        rect2_start = App.Vector(self.START_VECTOR.x + self.RECT_VERSATZ_BREITE,
                                 self.START_VECTOR.y + self.RECT_VERSATZ_LAENGS,
                                 self.START_VECTOR.z)
        rect2 = Part.makePlane(self.STRUKTUR_DICKE, self.RECT_LAENGE, rect2_start)
        q1 = q1.fuse(rect2)

        rect3_start = App.Vector(self.START_VECTOR.x + self.STRUKTUR_DICKE,
                                 self.START_VECTOR.y + self.RECT_VERSATZ_BREITE,
                                 self.START_VECTOR.z)
        rect3 = Part.makePlane(self.RECT_LAENGE, self.STRUKTUR_DICKE, rect3_start)
        q1 = q1.fuse(rect3)

        rect4_start = App.Vector(self.START_VECTOR.x + self.RECT_VERSATZ_BREITE,
                                 self.START_VECTOR.y + self.STRUKTUR_DICKE,
                                 self.START_VECTOR.z)
        rect4 = Part.makePlane(self.STRUKTUR_DICKE, self.RECT_LAENGE, rect4_start)
        q1 = q1.fuse(rect4)

        return q1

    def draw(self, move_x, move_y, keep_free_areas):
        pattern = None
        offset = self.Q1_AUSSEN - self.STRUKTUR_DICKE
        for y_element in range(0, self.number_y):
            for x_element in range(0, self.number_x):
                element = self.draw_patern_element()
                element.Placement = element.Placement.multiply(self.move(x_element * offset, y_element * offset, 0))
                if pattern is None:
                    pattern = element
                else:
                    pattern = pattern.fuse(element)
        # Das Muster an seine endgültige Position verschieben
        pattern.Placement = pattern.Placement.multiply(self.move(move_x, move_y, 0))

        # Inverses Muster erstellen
        back_plane_start = App.Vector(self.START_VECTOR.x + self.STRUKTUR_DICKE,
                                      self.START_VECTOR.y + self.STRUKTUR_DICKE,
                                      self.START_VECTOR.z)
        back_plane = Part.makePlane(self.get_dimension()["length"], self.get_dimension()["width"], back_plane_start)
        # Die Grundfläche an die gleiche Position verschieben wie das Muster damit sie übereinander liegen
        back_plane.Placement = back_plane.Placement.multiply(self.move(move_x, move_y, 0))
        # Flächen, die das Muster unterbrechen, werden aus der Grundfläche ausgeschnitten.
        for free_area in keep_free_areas:
            back_plane = back_plane.cut(free_area)
        # Das Muster selbst wird aus der Grundfläche ausgeschnitten, um es invers darzustellen
        pattern = back_plane.cut(pattern)
        self.shapes[self.name] = pattern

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
