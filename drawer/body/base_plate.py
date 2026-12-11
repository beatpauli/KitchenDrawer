from ..workpiece import Workpiece
from ..workpiece import PartIdentifier
import FreeCAD as App
import Part


class BasePlate(Workpiece):

    def __init__(self, workpiece_name):
        super().__init__(workpiece_name)

    def draw(self):
        v01 = self.START_VECTOR
        v02 = App.Vector(v01.x + self.FRONT_BREITE, v01.y, v01.z)
        v03 = App.Vector(v02.x, v02.y + self.FRONT_TIEFE, v02.z)
        v04 = App.Vector(v03.x - (self.FRONT_BREITE - self.SCHUBLADE_BREITE) / 2, v03.y, v03.z)
        v04a = App.Vector(v04.x, v04.y - self.MATERIALDICKE, v04.z)
        v05 = App.Vector(v04.x, v04.y + self.SCHUBLADE_TIEFE, v04.z)
        v06 = App.Vector(v05.x - self.VERLAENGERUNG_BREITE_RECHTS, v05.y, v05.z)
        v07 = App.Vector(v06.x, v06.y - self.VERLAENGERUNG_TIEFE, v06.z)
        v07a = App.Vector(v07.x + self.VERLAENGERUNG_BREITE_RECHTS, v07.y, v07.z)
        v07b = App.Vector(v07.x, v07.y - self.MATERIALDICKE, v07.z)
        v08 = App.Vector(
            v07.x - (self.SCHUBLADE_BREITE - self.VERLAENGERUNG_BREITE_LINKS - self.VERLAENGERUNG_BREITE_RECHTS), v07.y,
            v07.z)
        v08a = App.Vector(v08.x - self.MATERIALDICKE, v08.y, v08.z)
        v09 = App.Vector(v08.x, v08.y + self.VERLAENGERUNG_TIEFE, v08.z)
        v08b = App.Vector(v09.x, v09.y - (self.SCHUBLADE_TIEFE + self.MATERIALDICKE), v09.z)
        v10 = App.Vector(v09.x - self.VERLAENGERUNG_BREITE_LINKS, v09.y, v09.z)
        v11 = App.Vector(v10.x, v10.y - self.SCHUBLADE_TIEFE, v10.z)
        v11a = App.Vector(v11.x, v11.y - self.MATERIALDICKE, v11.z)
        v12 = App.Vector(v11.x - (self.FRONT_BREITE - self.SCHUBLADE_BREITE) / 2, v11.y, v11.z)
        v13 = self.START_VECTOR

        l01 = Part.LineSegment(v01, v02)
        l02 = Part.LineSegment(v02, v03)
        l03 = Part.LineSegment(v03, v04)
        l04 = Part.LineSegment(v04, v05)
        l05 = Part.LineSegment(v05, v06)
        l06 = Part.LineSegment(v06, v07)
        l07 = Part.LineSegment(v07, v08)
        l08 = Part.LineSegment(v08, v09)
        l09 = Part.LineSegment(v09, v10)
        l10 = Part.LineSegment(v10, v11)
        l11 = Part.LineSegment(v11, v12)
        l12 = Part.LineSegment(v12, v13)

        # Rückseite der Front in der Grundplatte
        hl03 = Part.LineSegment(v03, v12)
        # Rechte Seitenwand die in die Rückseite der Front eindringt
        hl04 = Part.LineSegment(v04a, v05)
        # Linke Seitenwand der rechten Verlängerung (Linie hl06 ist um die Materialdicke länger als l06!)
        hl06 = Part.LineSegment(v06, v07b)
        # Rückseite Schubladenkörper in der Aussparung inkl. Abtrennung rechter Verlängerung
        hl07 = Part.LineSegment(v07a, v08a)
        # Abtrennung innen linke Verlängerung über die ganze Tiefe der Schublade
        hl08 = Part.LineSegment(v08b, v09)
        # Linke Seitenwand die in die Rückseite der Front eindringt
        hl10 = Part.LineSegment(v10, v11a)

        edge01 = l01.toShape()
        edge02 = l02.toShape()
        edge03 = l03.toShape()
        edge04 = l04.toShape()
        edge05 = l05.toShape()
        edge06 = l06.toShape()
        edge07 = l07.toShape()
        edge08 = l08.toShape()
        edge09 = l09.toShape()
        edge10 = l10.toShape()
        edge11 = l11.toShape()
        edge12 = l12.toShape()

        wire01 = Part.Wire(
            [edge01, edge02, edge03, edge04, edge05, edge06, edge07, edge08, edge09, edge10, edge11, edge12])
        workpiece = Part.Face(wire01)

        # Aussparungen erstellen
        self.shapes[self.name + " l01"] = self._cut_finger(l01, self.FINGER_BREITE_BREIT, PartIdentifier.FIRST_PART)
        self.shapes[self.name + " l02"] = self._cut_finger(l02, self.FINGER_BREITE_SCHMAL, PartIdentifier.FIRST_PART)
        self.shapes[self.name + " hl03"] = self._cut_finger(hl03, self.FINGER_BREITE_BREIT, PartIdentifier.FIRST_PART)
        self.shapes[self.name + " hl04"] = self._cut_finger(hl04, self.FINGER_BREITE_BREIT, PartIdentifier.FIRST_PART)
        self.shapes[self.name + " l05"] = self._cut_finger(l05, self.FINGER_BREITE_BREIT, PartIdentifier.SECOND_PART)
        # self.shapes[self.name + " l06"] = self._cut_finger(l06, self.FINGER_BREITE_BREIT, PartIdentifier.SECOND_PART)
        self.shapes[self.name + " hl06"] = self._cut_finger(hl06, self.FINGER_BREITE_BREIT, PartIdentifier.SECOND_PART)
        self.shapes[self.name + " hl07"] = self._cut_finger(hl07, self.FINGER_BREITE_BREIT, PartIdentifier.SECOND_PART)
        self.shapes[self.name + " hl08"] = self._cut_finger(hl08, self.FINGER_BREITE_BREIT, PartIdentifier.FIRST_PART)
        self.shapes[self.name + " l09"] = self._cut_finger(l09, self.FINGER_BREITE_BREIT, PartIdentifier.SECOND_PART)
        self.shapes[self.name + " hl10"] = self._cut_finger(hl10, self.FINGER_BREITE_BREIT, PartIdentifier.FIRST_PART)
        self.shapes[self.name + " l12"] = self._cut_finger(l12, self.FINGER_BREITE_SCHMAL, PartIdentifier.FIRST_PART)

        for finger_cut in self.shapes.keys():
            workpiece = workpiece.cut(self.shapes.get(finger_cut))

        self.shapes[self.name] = workpiece

    def move_to_final_position(self) -> App.Placement:
        # Do nothing, part is already at final position
        angle = 0
        rot = App.Rotation(App.Vector(0, 0, 1), Radian=angle)
        new_place = App.Placement(self.START_VECTOR, rot)
        return new_place
