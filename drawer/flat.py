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


def export_flat(faces: dict, out_dir: str, names: dict) -> list:
    """Exportiert jede flache Platte als eigene DXF- und SVG-Datei.

    faces: Plattenname → flache Fläche. names: Plattenname → Dateiname ohne Endung.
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
