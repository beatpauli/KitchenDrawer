"""Prototyp für den Neuaufbau: Schubladenkörper als Kasten aus Boden und vier Wänden.

Experiment (Branch experiment/prototype), siehe docs/VORSCHLAEGE.md, Abschnitt „Prototyp“.
Platten als Quader an der Endposition, Finger aus den Überlappungen (drawer/joints.py), dann
prüfen, als FreeCAD-Datei speichern und flach als DXF/SVG exportieren. Läuft ohne Fenster.

Aufruf:  "C:\\Program Files\\FreeCAD 26.3\\bin\\python.exe" scripts\\prototype.py
"""
import FreeCAD as App  # zuerst importieren, siehe CLAUDE.md

import os
import sys
import time
from itertools import combinations

import Part

PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_DIR)

from drawer.flat import export_flat, flatten  # noqa: E402
from drawer.joints import VOLUME_TOL, finger_layout, join_all  # noqa: E402
from drawer.workpiece import Workpiece  # noqa: E402

OUTPUT_DIR = os.path.join(PROJECT_DIR, "output", "prototype")
FCSTD_FILE = os.path.join(OUTPUT_DIR, "prototype.FCStd")

# Masse aus workpiece.py, damit der Prototyp mit dem bestehenden Modell vergleichbar ist
T = Workpiece.MATERIALDICKE
W = Workpiece.SCHUBLADE_BREITE   # x: links → rechts
D = Workpiece.SCHUBLADE_TIEFE    # y: vorne → hinten
H = Workpiece.SCHUBLADE_HOEHE    # z: unten → oben
FINGER_WIDTH = Workpiece.FINGER_BREITE_BREIT

# Platten als Quader an der Endposition; Nullpunkt = vordere untere linke Ecke.
# Alle Platten gehen bis an die Aussenkante und überlappen sich an den Kanten.
PLATES = {
    # Schlüssel  Bauteilname          Grösse x, y, z   Ecke x, y, z
    "bottom": ("Boden",              (W, D, T),       (0,     0,     0)),
    "left":   ("Linke Seitenwand",   (T, D, H),       (0,     0,     0)),
    "right":  ("Rechte Seitenwand",  (T, D, H),       (W - T, 0,     0)),
    "front":  ("Vordere Wand",       (W, T, H),       (0,     0,     0)),
    "back":   ("Hintere Wand",       (W, T, H),       (0,     D - T, 0)),
}

# Verbindungen in der Reihenfolge, in der sie zugeschnitten werden. Die erste Platte eines Paars
# hat an beiden Enden einen Finger.
JOINTS = (
    ("bottom", "left"),
    ("bottom", "right"),
    ("bottom", "front"),
    ("bottom", "back"),
    ("front",  "left"),
    ("front",  "right"),
    ("back",   "left"),
    ("back",   "right"),
)


def make_boxes() -> dict:
    """Erzeugt die Platten als volle Quader (noch ohne Finger)."""
    return {key: Part.makeBox(*size, App.Vector(*corner)) for key, (_, size, corner) in PLATES.items()}


def measure_fingers(plate: Part.Shape, full_overlap: Part.Shape) -> list:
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


def check(boxes: dict, plates: dict) -> list:
    """Prüft das Ergebnis. Gibt eine Liste von Fehlermeldungen zurück (leer = alles in Ordnung)."""
    errors = []

    # 1. Jede Platte ist ein gültiger, einzelner Körper
    for key, shape in plates.items():
        if not shape.isValid() or len(shape.Solids) != 1:
            errors.append(f"{PLATES[key][0]}: kein gültiger Einzelkörper ({len(shape.Solids)} Körper)")

    # 2. Keine Platten überlappen sich mehr
    for a, b in combinations(plates, 2):
        volume = plates[a].common(plates[b]).Volume
        if volume > VOLUME_TOL:
            errors.append(f"{PLATES[a][0]} × {PLATES[b][0]} überlappen noch: {volume:.3f} mm³")

    # 3. Kein Material verloren oder doppelt: Summe der Platten = Volumen des vollen Kastens
    expected = boxes["bottom"].fuse([boxes[k] for k in boxes if k != "bottom"]).Volume
    total = sum(shape.Volume for shape in plates.values())
    if abs(total - expected) > 1e-3:
        errors.append(f"Volumen: Summe der Platten {total:.3f} mm³, voller Kasten {expected:.3f} mm³")

    # 4. Jede Verbindung hat Finger: Die Platten berühren sich auf einer gemeinsamen Fläche
    for a, b in JOINTS:
        if boxes[a].common(boxes[b]).Volume < VOLUME_TOL:
            errors.append(f"{PLATES[a][0]} und {PLATES[b][0]} berühren sich nicht")

    # 5. Die flache Kontur für den Laser entspricht der Platte: flach, Fläche × Dicke = Volumen
    for key, shape in plates.items():
        face = flatten(shape)
        if face.BoundBox.ZLength > 1e-6 or abs(face.Area * T - shape.Volume) > 1e-3:
            errors.append(f"{PLATES[key][0]}: flache Kontur passt nicht zur Platte")
    return errors


def save(plates: dict) -> None:
    """Speichert die Platten in output/prototype/prototype.FCStd, in einem Ordner „Prototyp“."""
    doc = App.newDocument("Prototype")
    doc.Label = "Prototyp Schubladenkörper"
    folder = doc.addObject("App::DocumentObjectGroup", "Prototype")
    folder.Label = "Prototyp"
    for key, shape in plates.items():
        obj = doc.addObject("Part::Feature", key)
        obj.Label = PLATES[key][0]
        obj.Shape = shape
        folder.addObject(obj)
    doc.recompute()
    doc.saveAs(FCSTD_FILE)
    App.closeDocument(doc.Name)


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except AttributeError:
        pass
    start = time.perf_counter()
    print(f"Prototyp Schubladenkörper {W} × {D} × {H} mm, Material {T} mm, Finger {FINGER_WIDTH} mm")

    boxes = make_boxes()
    plates = join_all(boxes, JOINTS, FINGER_WIDTH)

    print("\nVerbindungen (Einteilung der vollen Kante; nachgemessen: Finger, die jede Platte behält)")
    for a, b in JOINTS:
        full_overlap = boxes[a].common(boxes[b])
        bb = full_overlap.BoundBox
        length = max(bb.XLength, bb.YLength, bb.ZLength)
        lengths = finger_layout(length, FINGER_WIDTH)
        print(f"  {PLATES[a][0]} × {PLATES[b][0]}: {length:.1f} mm = {len(lengths) - 2} × {FINGER_WIDTH} mm "
              f"+ 2 Endstücke à {lengths[0]:.2f} mm")
        for key in (a, b):
            print(f"      {PLATES[key][0]:<20} {describe_fingers(measure_fingers(plates[key], full_overlap))}")

    print("\nPlatten")
    for key, shape in plates.items():
        bb = shape.BoundBox
        print(f"  {PLATES[key][0]:<20} {bb.XLength:7.1f} × {bb.YLength:5.1f} × {bb.ZLength:5.1f} mm, "
              f"{shape.Volume:10.1f} mm³, {len(shape.Faces):3d} Flächen")

    errors = check(boxes, plates)
    print("\nPrüfung")
    for error in errors:
        print(f"  FEHLER  {error}")
    if not errors:
        print("  OK      gültige Körper, keine Überlappungen, kein Material verloren")

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    save(plates)
    flat = {key: flatten(shape) for key, shape in plates.items()}
    files = export_flat(flat, OUTPUT_DIR, {key: key for key in plates})
    print(f"\nGespeichert: {os.path.relpath(FCSTD_FILE, PROJECT_DIR)}")
    print(f"Exportiert:  {len(files)} Dateien in {os.path.relpath(OUTPUT_DIR, PROJECT_DIR)}")
    for key, face in flat.items():
        bb = face.BoundBox
        print(f"  {key}.dxf/.svg  {bb.XLength:.1f} × {bb.YLength:.1f} mm, {len(face.Edges)} Kanten")

    print(f"\nDauer: {time.perf_counter() - start:.1f} s")
    return 1 if errors else 0


# freecadcmd führt das Skript nicht als "__main__" aus, sondern unter seinem Dateinamen
if __name__ in ("__main__", os.path.splitext(os.path.basename(__file__))[0]):
    sys.exit(main())
