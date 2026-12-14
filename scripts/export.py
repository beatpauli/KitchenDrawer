"""Erzeugt das Modell und exportiert die Teile für den Laser.

Baut das Modell aus drawer/model.py, zeigt die Einteilung der Finger jeder Verbindung, speichert alle
Teile als FreeCAD-Datei und exportiert jedes Teil flach als DXF und SVG. Läuft ohne Fenster.
Geprüft wird das Modell mit scripts/check.py.

Aufruf:  "C:\\Program Files\\FreeCAD 26.3\\bin\\python.exe" scripts\\export.py [--pattern]
  --pattern  Muster aus der Vorderseite der Front schneiden (dauert etwa 65 s länger)
"""
import FreeCAD as App  # zuerst importieren, siehe CLAUDE.md

import os
import sys
import time

PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_DIR)

from drawer.flat import export_flat, flatten, laser_path  # noqa: E402
from drawer.joints import finger_layout  # noqa: E402
from drawer.model import (CUTOUTS, GROUP_NAMES, GROUP_OF, JOINTS, NAMES, OTHER_PARTS, PATTERN_COLUMNS,  # noqa: E402
                          PATTERN_ROWS, PLATES, T, build_model)
from drawer.workpiece import Workpiece  # noqa: E402

OUTPUT_DIR = os.path.join(PROJECT_DIR, "output", "export")
FCSTD_FILE = os.path.join(OUTPUT_DIR, "kitchen_drawer.FCStd")
PATTERN_OPTION = "--pattern"


def measure_fingers(plate, full_overlap) -> list:
    """Misst die Finger, die eine Platte in einer Verbindung behalten hat: Länge jedes Fingers
    entlang der Kante, von einem Ende zum anderen."""
    bb = full_overlap.BoundBox
    sizes = [bb.XLength, bb.YLength, bb.ZLength]
    axis = sizes.index(max(sizes))
    fingers = plate.common(full_overlap).Solids
    fingers.sort(key=lambda solid: solid.BoundBox.getPoint(0)[axis])
    return [[s.BoundBox.XLength, s.BoundBox.YLength, s.BoundBox.ZLength][axis] for s in fingers]


def describe_fingers(lengths: list) -> str:
    """Fasst Fingerlängen kurz zusammen, z. B. "5 Finger: 9.50, 12.00 × 3, 12.50"."""
    groups = []
    for length in lengths:
        value = f"{length:.2f}"
        if groups and groups[-1][0] == value:
            groups[-1][1] += 1
        else:
            groups.append([value, 1])
    text = ", ".join(value if count == 1 else f"{value} × {count}" for value, count in groups)
    return f"{len(lengths)} Finger: {text} mm"


def short_name(key: str) -> str:
    """Bauteilname ohne den Vorsatz „Schubladenkörper“, für kürzere Ausgaben."""
    return NAMES[key].removeprefix("Schubladenkörper ")


def save(parts: dict) -> None:
    """Speichert die Teile als FreeCAD-Datei, ein Ordner pro Baugruppe."""
    doc = App.newDocument("KitchenDrawer")
    doc.Label = "Küchenschublade"
    folders = {}
    for key, shape in parts.items():
        group = GROUP_OF[key]
        if group not in folders:
            folders[group] = doc.addObject("App::DocumentObjectGroup", group)
            folders[group].Label = GROUP_NAMES[group]
        obj = doc.addObject("Part::Feature", key)
        obj.Label = NAMES[key]
        obj.Shape = shape
        folders[group].addObject(obj)
    doc.recompute()
    doc.saveAs(FCSTD_FILE)
    App.closeDocument(doc.Name)


def main(argv: list) -> int:
    with_pattern = PATTERN_OPTION in argv
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except AttributeError:
        pass
    start = time.perf_counter()
    print(f"Export Küchenschublade: {len(PLATES)} Platten, {len(OTHER_PARTS)} weitere Teile, "
          f"{len(CUTOUTS)} Ausschnitte, {len(JOINTS)} Verbindungen, Material {T} mm"
          + (", mit Muster" if with_pattern else ""))

    model = build_model(pattern=with_pattern)
    blanks, parts = model.blanks, model.parts

    print("\nVerbindungen (Einteilung der vollen Kante; nachgemessen: Finger, die jede Platte behält)")
    for a, b, finger_width, overhang in JOINTS:
        full_overlap = blanks[a].common(blanks[b])
        bb = full_overlap.BoundBox
        length = max(bb.XLength, bb.YLength, bb.ZLength)
        lengths = finger_layout(length, finger_width)
        print(f"  {short_name(a)} × {short_name(b)}: {length:.1f} mm = {len(lengths) - 2} × {finger_width} mm "
              f"+ 2 Endstücke à {lengths[0]:.2f} mm" + (f", Überstand {overhang} mm" if overhang else ", bündig"))
        for key in (a, b):
            print(f"      {short_name(key):<42} {describe_fingers(measure_fingers(parts[key], full_overlap))}")

    if with_pattern:
        print(f"\nMuster: {PATTERN_COLUMNS} × {PATTERN_ROWS} Elemente, {model.pattern_holes} Löcher, "
              f"{model.pattern_volume / T:.1f} mm² aus der Vorderseite geschnitten")

    print("\nTeile")
    for key, shape in parts.items():
        bb = shape.BoundBox
        print(f"  {short_name(key):<42} {bb.XLength:6.1f} × {bb.YLength:5.1f} × {bb.ZLength:4.1f} mm, "
              f"{shape.Volume:9.1f} mm³, {len(shape.Faces):3d} Flächen")

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    save(parts)
    kerf = Workpiece.LASER_DURCHMESSER / 2
    paths = {key: laser_path(flatten(shape), kerf) for key, shape in parts.items()}
    files = export_flat(paths, OUTPUT_DIR, {key: key for key in parts})
    print(f"\nGespeichert: {os.path.relpath(FCSTD_FILE, PROJECT_DIR)}")
    print(f"Exportiert:  {len(files)} Dateien in {os.path.relpath(OUTPUT_DIR, PROJECT_DIR)} "
          f"(Fahrspur des Lasers, Kerf-Kompensation {kerf} mm)")
    for key, path in paths.items():
        bb = path.BoundBox
        print(f"  {key + '.dxf/.svg':<22} {bb.XLength:6.1f} × {bb.YLength:5.1f} mm, {len(path.Edges)} Kanten")

    print(f"\nDauer: {time.perf_counter() - start:.1f} s")
    return 0


# freecadcmd führt das Skript nicht als "__main__" aus, sondern unter seinem Dateinamen
if __name__ in ("__main__", os.path.splitext(os.path.basename(__file__))[0]):
    sys.exit(main(sys.argv[1:]))
