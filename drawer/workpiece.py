from abc import ABC, abstractmethod
import math

import FreeCAD as App
import Part


class Workpiece(ABC):
    name = None

    # Zeichnung (START_VECTOR ist unten eine Property: bei jedem Zugriff ein neuer Vektor)
    X_AXIS = App.Vector(1, 0, 0)  # x-Achse als Basis für die Winkelberechnung
    Z_AXIS = App.Vector(0, 0, 1)

    # Globale Parameter
    ROUNDING_DIFFERENCE = 0.001
    MATERIALDICKE = 3
    LASER_DURCHMESSER = 0.2

    # Finger
    FINGER_BREITE_SCHMAL = 6
    FINGER_BREITE_BREIT = 12
    FINGER_UEBERSTAND = 0.2  # Mass um das die Aussparungen für die Finger tiefer sind, als die Materialdicke

    # Front
    FRONT_BREITE = 454  # Breite der Front
    FRONT_TIEFE = 15  # Tiefe der Front
    FRONT_HOEHE = 98  # Höher der Front

    # Position Griffmulde (Zentrum linker Radius)
    GRIFF_X_POS = 73.4
    GRIFF_Y_POS = 63.7

    # Position Drücker (Zentrum linker Radius)
    DRUECKER_X_POS = 43   # Verschluss (PushLock) innen 31 mm breit: Mitte >= 25,85 + 15,5 = 41,35 mm
    DRUECKER_Y_POS = 61.4

    # Schubladenkörper
    SCHUBLADE_BREITE = 408.3  # Breite des Schubladenkörpers ohne die Front
    SCHUBLADE_TIEFE = 427  # Tiefe des Schubladenkörpers ohne die Front
    SCHUBLADE_HOEHE = 85  # Schubladenhöhe unter- bis oberkant

    # Schubladenkörper - Verlängerungen links und rechts
    VERLAENGERUNG_BREITE_LINKS = 158.3  # Breite der linken Verlängerung des Schubladenkörpers
    VERLAENGERUNG_BREITE_RECHTS = 74.3  # Breite der rechten Verlängerung des Schubladenkörpers
    VERLAENGERUNG_TIEFE = 162  # Tiefe der beiden Verlängerungen (Rückseite Schublade bis Rückseite Grundkörper)

    # Besteckeinsatz
    BESTECKEINSATZ_SPIEL = 1  # Spiel zu den Wänden
    # Breite des Besteckeinsatzes ohne die Überlappungen zum Einhängen
    BESTECKEINSATZ_BREITE = SCHUBLADE_BREITE - VERLAENGERUNG_BREITE_LINKS - MATERIALDICKE - 2 * BESTECKEINSATZ_SPIEL
    # Tiefe des Schubladenkörpers ohne die Front
    BESTECKEINSATZ_TIEFE = SCHUBLADE_TIEFE - VERLAENGERUNG_TIEFE - MATERIALDICKE - 2 * BESTECKEINSATZ_SPIEL
    BESTECKEINSATZ_HOEHE = 45  # Schubladenhöhe unter- bis oberkant
    # Höhe der Nase mit der Besteckeinsatz in der Schublade eingehängt wird
    BESTECKEINSATZ_EINRASTER = 2 * MATERIALDICKE
    # Positionen der Trennwände gemessen von der Aussenfläche bis zur Trennwand.
    # Ergibt bei 3 mm Material, Fachbreiten in mm von 55, 69.5, 69.5, 55
    BESTECKEINSATZ_POS_TRENNWAND = [58, 130.5, 203]
    # Aussparung für Einraster
    BESTECKEINSATZ_EINRASTER_AUSSPARUNG_BREITE = MATERIALDICKE + 2 * BESTECKEINSATZ_SPIEL

    @property
    def START_VECTOR(self) -> App.Vector:
        """Ausgangspunkt der Zeichnung (0, 0, 0). Bei jedem Zugriff ein neuer Vektor: Früher war es ein
        gemeinsames Klassenattribut, und eine Zuweisung wie v.x = … hätte alle Teile verschoben."""
        return App.Vector(0, 0, 0)

    def __init__(self, workpiece_name):
        self.name = workpiece_name
        # Eigenes Dictionary pro Werkstück (frueher Klassenattribut, das alle Werkstücke geteilt haben)
        self.shapes = {}

    def _round_vertex(self, line1: Part.LineSegment, line2: Part.LineSegment, radius=1.0) -> dict:
        """
        Erstellt eine Rundung zwischen zwei Linien, die einen gemeinsamen Start- oder Endpunkt haben.
        :param line1: Erste Linie
        :param line2: Zweite Linie
        :param radius: Radius der Rundung
        :return: Dictionary mit den Elementen 'line_1': Gekürzte erste Linie, 'line_2': Gekürzte zweite Linie, 'arc':
        Kreisbogen der Rundung
        """

        arc = None
        angle = None
        delta_length = None
        intersection = None

        def calc_angle(line1_point: App.Vector, line2_point: App.Vector) -> float:
            """Bestimmt den halben Winkel den die beiden Linien einschliessen
            :except intersection: Schnittpunkt der beiden Linien
            :param line1_point: Zweiter Punkt der ersten Linie
            :param line2_point: Zweiter Punkt der zweiten Linie
            """
            return 0.5 * ((intersection - line1_point).getAngle(intersection - line2_point))

        def calc_delta_length() -> float:
            """Bestimmt die Länge des Streckenabschnittes um den sich die beiden Linien durch die Rundung verkürzen"""
            d = radius / math.tan(angle)
            if d > line1.length():
                raise ValueError("Der Radius der Rundung ist zu gross für die Linie 1")
            if d > line2.length():
                raise ValueError("Der Radius der Rundung ist zu gross für die Linie 2")
            return d

        def get_arc(line1_point: App.Vector, line2_point: App.Vector) -> Part.Arc:
            """Bestimmt einen dritten Punkt auf dem Kreisbogen und zeichnet ihn zwischen den neuen Endpunkten der beiden
            Linien.
            Bestimmen des dritten Punktes auf dem Kreisbogen:
            Die Mitte der Sehne die zwischen den neu berechneten Start-/Endpunkt der beiden Linie entsteht, ergibt mit
            dem Schnittpunkt eine Linie, die zum Kreiszentrum führt.
            Der gesuchte 3. Punkt liegt im Abstand r * (1-sin(a)) / sin(a) auf dieser Linie
            :param line1_point: neu berechneter Start-/Endpunkt der ersten Linie
            :param line2_point: neu berechneter Start-/Endpunkt der zweiten Linie
            """
            # Die Strecke zwischen den neuen Linienendpunkten ist eine Kreissehne
            chord = Part.LineSegment(line1_point, line2_point)
            # Eine Mittellinie des gesuchten Kreises führt durch die Mitte der Sehne und den ursprünglichen
            # Linienschnittpunkt
            chord.StartPoint = chord.value(0.5 * chord.length())
            median_line = Part.LineSegment(intersection, chord.StartPoint)
            # Der Kreisbogen führt im Abstand r * (1-sin(a)) / sin(a) durch die Mittellinie
            arc_point_3 = median_line.value(radius / math.sin(angle) - radius)
            # Der Kreisbogen kann mit den drei Punkten gezeichnet werden
            return Part.Arc(line1_point, arc_point_3, line2_point)

        if line1.StartPoint.distanceToPoint(line2.StartPoint) < self.ROUNDING_DIFFERENCE:
            # Schnittpunkt der beiden Linien zwischenspeichern
            intersection = line1.StartPoint
            # Winkel bestimmen den die beiden Linien einschliessen
            angle = calc_angle(line1.EndPoint, line2.EndPoint)
            # Die neuen Start-/Endpunkte der Linien bestimmen
            delta_length = calc_delta_length()
            line1.StartPoint = line1.value(delta_length)
            line2.StartPoint = line2.value(delta_length)
            # Kreisbogen zeichnen
            arc = get_arc(line1.StartPoint, line2.StartPoint)

        elif line1.StartPoint.distanceToPoint(line2.EndPoint) < self.ROUNDING_DIFFERENCE:
            # Schnittpunkt der beiden Linien zwischenspeichern
            intersection = line1.StartPoint
            # Winkel bestimmen den die beiden Linien einschliessen
            angle = calc_angle(line1.EndPoint, line2.StartPoint)
            # Die neuen Start-/Endpunkte der Linien bestimmen
            delta_length = calc_delta_length()
            line1.StartPoint = line1.value(delta_length)
            line2.EndPoint = line2.value(line2.length() - delta_length)
            # Kreisbogen zeichnen
            arc = get_arc(line1.StartPoint, line2.EndPoint)

        elif line1.EndPoint.distanceToPoint(line2.StartPoint) < self.ROUNDING_DIFFERENCE:
            # Schnittpunkt der beiden Linien zwischenspeichern
            intersection = line1.EndPoint
            # Winkel bestimmen den die beiden Linien einschliessen
            angle = calc_angle(line1.StartPoint, line2.EndPoint)
            # Die neuen Start-/Endpunkte der Linien bestimmen
            delta_length = calc_delta_length()
            line1.EndPoint = line1.value(line1.length() - delta_length)
            line2.StartPoint = line2.value(delta_length)
            # Kreisbogen zeichnen
            arc = get_arc(line1.EndPoint, line2.StartPoint)

        elif line1.EndPoint.distanceToPoint(line2.EndPoint) < self.ROUNDING_DIFFERENCE:
            # Schnittpunkt der beiden Linien zwischenspeichern
            intersection = line1.EndPoint
            # Winkel bestimmen den die beiden Linien einschliessen
            angle = calc_angle(line1.StartPoint, line2.StartPoint)
            # Die neuen Start-/Endpunkte der Linien bestimmen
            delta_length = calc_delta_length()
            line1.EndPoint = line1.value(line1.length() - delta_length)
            line2.EndPoint = line2.value(line2.length() - delta_length)
            # Kreisbogen zeichnen
            arc = get_arc(line1.EndPoint, line2.EndPoint)
        else:
            raise ValueError("Kein gemeinsamer Start- bzw. Endpunkt der beiden Linien gefunden")

        return {"line_1": line1, "line_2": line2, "arc": arc}

    def extrude(self, shape: Part.Shape) -> Part.Shape:
        return shape.extrude(App.Vector(0, 0, self.MATERIALDICKE))

    @abstractmethod
    def draw(self):
        pass

    @abstractmethod
    def move_to_final_position(self) -> App.Placement:
        pass
