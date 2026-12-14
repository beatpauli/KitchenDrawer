"""Platten für den Laser flach legen und als DXF/SVG exportieren (Neuaufbau, Prototyp).

Siehe docs/VORSCHLAEGE.md, Abschnitt 5. Läuft ohne Fenster (Startweg Variante 1).
"""
import os

import FreeCAD as App
import Part


def flatten(plate: Part.Shape) -> Part.Face:
    """Gibt die grösste Fläche der Platte flach in der xy-Ebene zurück, Ecke unten links im Nullpunkt.

    Eine Platte hat zwei gleich grosse Hauptflächen; welche genommen wird, ist nicht festgelegt.
    Die Kontur kann deshalb gespiegelt sein (für Platten ohne Gravur unerheblich).
    """
    face = max(plate.Faces, key=lambda f: f.Area).copy()
    normal = face.normalAt(0, 0)
    rotation = App.Rotation(normal, App.Vector(0, 0, 1))  # Normale der Fläche → z-Achse
    face.Placement = App.Placement(App.Vector(), rotation).multiply(face.Placement)
    bb = face.BoundBox
    face.translate(App.Vector(-bb.XMin, -bb.YMin, -bb.ZMin))
    return face


def laser_path(face: Part.Face, kerf: float) -> Part.Shape:
    """Fahrspur des Lasers für eine flache Platte: Kerf-Kompensation (Skizze
    docs/Besteckschublade_Laserkorrektur.svg).

    Der Laser schneidet einen Spalt (Kerf) so breit wie sein Strahl. Fährt er genau auf der Kontur,
    brennt die Hälfte davon ins Teil. Die Spur wird deshalb um die halbe Spaltbreite (kerf) auf die
    Abfallseite versetzt: die Aussenkontur nach aussen, Löcher nach innen. Der Rand des Strahls
    liegt dann genau auf der Kontur; an Aussenecken fährt der Laser einen Bogen, die Ecke bleibt
    scharf. Eine Eckenkorrektur (Dogbone) braucht es beim Lasern nicht, nur beim CNC-Fräsen.

    Jeder Draht wird einzeln versetzt (Löcher als eigene Fläche um -kerf). Die ganze Fläche auf
    einmal versetzt makeOffset2D nicht immer (bei der Rückseite der Front liefert es kein
    Ergebnis). join=0: Bögen an Aussenecken. Gibt die Spur als Compound geschlossener Drähte zurück.
    """
    outer = face.OuterWire
    wires = []
    for wire in face.Wires:
        single = Part.Face(wire)
        grow = wire.isSame(outer)                          # Aussenkontur grösser, Löcher kleiner
        result = single.makeOffset2D(kerf if grow else -kerf, join=0)
        # Bei manchen Drähten (z. B. den runden Schraubenlöchern) ist die Richtung umgekehrt;
        # massgebend ist deshalb, ob die Fläche wirklich grösser bzw. kleiner wird.
        if (abs(result.Area) > abs(single.Area)) != grow:
            result = single.makeOffset2D(-kerf if grow else kerf, join=0)
        wires.append(result.OuterWire)
    return Part.makeCompound(wires)


def export_flat(faces: dict, out_dir: str, names: dict) -> list:
    """Exportiert jede flache Platte als eigene DXF- und SVG-Datei.

    faces: Plattenname → flache Fläche oder Fahrspur des Lasers (laser_path).
    names: Plattenname → Dateiname ohne Endung.
    Gibt die Pfade der geschriebenen Dateien zurück.
    """
    import importDXF  # erst hier: braucht ein laufendes FreeCAD
    import importSVG

    os.makedirs(out_dir, exist_ok=True)
    doc = App.newDocument("FlatExport")
    written = []
    try:
        for key, face in faces.items():
            obj = doc.addObject("Part::Feature", names[key])
            obj.Shape = face
            doc.recompute()
            for module, ext in ((importDXF, "dxf"), (importSVG, "svg")):
                path = os.path.join(out_dir, f"{names[key]}.{ext}")
                module.export([obj], path)
                written.append(path)
    finally:
        App.closeDocument(doc.Name)
    return written
