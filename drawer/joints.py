"""Fingerverbindungen aus der Überlappung zweier Platten (Neuaufbau, Prototyp).

Die Platten werden als Quader an ihrer Endposition gezeichnet und überlappen sich an den Kanten.
finger_joint() teilt diese Überlappung in Stücke und gibt sie abwechselnd der einen oder der
anderen Platte. Siehe docs/VORSCHLAEGE.md, Abschnitt 3.
"""
import FreeCAD as App
import Part

VOLUME_TOL = 1e-6  # kleinere Überlappungen gelten als Berührung, nicht als Verbindung


def finger_count(length: float, finger_width: float) -> int:
    """Anzahl Finger entlang einer Kante: ungerade (beide Enden gleich), mindestens 3."""
    count = int(length // finger_width)
    if count % 2 == 0:
        count -= 1
    return max(count, 3)


def finger_joint(a: Part.Shape, b: Part.Shape, finger_width: float) -> tuple:
    """Verbindet die Platten a und b mit Fingern. Gibt (a, b) zugeschnitten zurück.

    Die Verbindung läuft entlang der längsten Seite der Überlappung. a behält die Stücke
    0, 2, 4, …, b die Stücke 1, 3, 5, …; a hat damit an beiden Enden einen Finger.
    Berühren sich a und b nicht, kommen sie unverändert zurück.

    Voraussetzung: Die Platten sind Quader parallel zu den Achsen (siehe docs/VORSCHLAEGE.md).
    """
    # 1. Überlappung bestimmen: common() liefert den Körper, der zu a UND b gehört. Bei zwei
    #    Platten, die sich an einer Kante treffen, ist das ein Stab mit dem Querschnitt
    #    Materialdicke × Materialdicke (z. B. 3 × 3 × 427 mm). Genau dieser Stab wird später auf
    #    die beiden Platten aufgeteilt.
    overlap = a.common(b)

    # 2. Keine echte Überlappung → nichts zu verbinden. Das betrifft Platten, die sich gar nicht
    #    berühren (Volumen 0), aber auch solche, die sich nur an einer Fläche oder Kante berühren:
    #    common() liefert dann eine Form ohne Volumen. Die Toleranz statt "== 0" fängt
    #    Rundungsfehler der Geometrie-Berechnung ab (z. B. 1e-12 mm³).
    if overlap.Volume < VOLUME_TOL:
        return a, b

    # 3. Lage und Grösse des Stabs: Die Bounding Box ist der kleinste Quader parallel zu den
    #    Achsen, der die Überlappung umschliesst. Bei achsparallelen Platten ist sie genau der
    #    Stab. XMin/YMin/ZMin = Ecke, XLength/YLength/ZLength = Grösse in x, y, z.
    bb = overlap.BoundBox
    sizes = [bb.XLength, bb.YLength, bb.ZLength]

    # 4. Richtung der Verbindung: Der Stab ist in zwei Richtungen so dick wie das Material,
    #    in der dritten so lang wie die gemeinsame Kante. Die längste Seite ist also die Kante,
    #    entlang der die Finger aufgereiht werden (0 = x, 1 = y, 2 = z).
    axis = sizes.index(max(sizes))

    # 5. Kante in gleich lange Stücke teilen: Anzahl ungerade, damit a an beiden Enden einen
    #    Finger hat (symmetrisch). Die Stücklänge ergibt sich aus Kantenlänge / Anzahl und
    #    weicht deshalb leicht von finger_width ab (z. B. 12,20 statt 12 mm).
    count = finger_count(sizes[axis], finger_width)
    step = sizes[axis] / count

    # 6. Den Stab in Stücke schneiden und abwechselnd verteilen: Jedes Stück ist ein Quader mit
    #    dem Querschnitt des Stabs und der Länge step, verschoben um i * step entlang der Kante.
    #    Gerade Stücke (0, 2, 4, …) bleiben Finger von a, ungerade (1, 3, 5, …) Finger von b.
    pieces_a, pieces_b = [], []
    for i in range(count):
        origin = [bb.XMin, bb.YMin, bb.ZMin]   # Ecke des Stabs …
        size = sizes[:]                        # … und seine Grösse (Kopie, wird verändert)
        origin[axis] += i * step               # Stück i beginnt i Schritte weiter
        size[axis] = step                      # und ist entlang der Kante nur step lang
        piece = Part.makeBox(size[0], size[1], size[2], App.Vector(*origin))
        (pieces_a if i % 2 == 0 else pieces_b).append(piece)

    # 7. Ausschneiden: Jede Platte verliert die Stücke, die die andere behält. Danach gehört jedes
    #    Stück des Stabs genau einer Platte, die Platten greifen ineinander und überlappen nicht
    #    mehr. Alle Stücke auf einmal (als Compound) schneiden ist schneller als einzeln.
    #    removeSplitter() fasst Teilflächen zusammen, die beim Schneiden in derselben Ebene
    #    entstehen (sonst bestünde z. B. die Oberseite des Bodens aus vielen Einzelflächen).
    a = a.cut(Part.makeCompound(pieces_b)).removeSplitter()
    b = b.cut(Part.makeCompound(pieces_a)).removeSplitter()
    return a, b


def join_all(plates: dict, joints: list, finger_width: float) -> dict:
    """Wendet finger_joint() auf alle Verbindungen (Paare von Plattennamen) der Reihe nach an.

    Die Reihenfolge zählt: Eine Ecke, an der drei Platten zusammenkommen, gehört nach der ersten
    Verbindung nur noch einer der beiden Platten; spätere Verbindungen rechnen mit den bereits
    zugeschnittenen Platten weiter.
    """
    plates = dict(plates)
    for name_a, name_b in joints:
        plates[name_a], plates[name_b] = finger_joint(plates[name_a], plates[name_b], finger_width)
    return plates
