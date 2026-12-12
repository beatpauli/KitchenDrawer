"""Prototyp für den Neuaufbau: Schubladenkörper (Grundplatte und sieben Wände).

Experiment (Branch experiment/prototype), siehe docs/VORSCHLAEGE.md, Abschnitt „Prototyp“.
Platten als Quader an der Endposition, Finger aus den Überlappungen (drawer/joints.py), dann
prüfen, mit dem bestehenden Modell vergleichen, als FreeCAD-Datei speichern und flach als
DXF/SVG exportieren. Läuft ohne Fenster.

Aufruf:  "C:\\Program Files\\FreeCAD 26.3\\bin\\python.exe" scripts\\prototype.py
"""
import FreeCAD as App  # zuerst importieren, siehe CLAUDE.md

import json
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
REFERENCE_FILE = os.path.join(PROJECT_DIR, "tests", "reference.json")
BOUND_BOX_TOL = 1e-3  # zulässige Abweichung der Lage gegenüber dem bestehenden Modell (mm)

# Masse aus workpiece.py, damit der Prototyp mit dem bestehenden Modell vergleichbar ist.
# Koordinaten: x links → rechts, y vorne → hinten, z unten → oben; Nullpunkt = vordere untere
# linke Ecke der Front.
T = Workpiece.MATERIALDICKE
H = Workpiece.SCHUBLADE_HOEHE
WIDE = Workpiece.FINGER_BREITE_BREIT

X_FRONT = Workpiece.FRONT_BREITE                                     # 454: rechte Kante der Front
X_LEFT = (Workpiece.FRONT_BREITE - Workpiece.SCHUBLADE_BREITE) / 2   # 22,85: Körper links aussen
X_RIGHT = X_LEFT + Workpiece.SCHUBLADE_BREITE                        # 431,15: Körper rechts aussen
X_PARTITION = X_LEFT + Workpiece.VERLAENGERUNG_BREITE_LINKS          # 181,15: Trennwand aussen (rechts)
X_EXTENSION = X_RIGHT - Workpiece.VERLAENGERUNG_BREITE_RECHTS        # 356,85: rechte Verlängerung innen
Y_FRONT = Workpiece.FRONT_TIEFE                                      # 15: Körper beginnt hinter der Front
Y_BACK = Y_FRONT + Workpiece.SCHUBLADE_TIEFE                         # 442: Rückseite der Verlängerungen
Y_MIDDLE = Y_BACK - Workpiece.VERLAENGERUNG_TIEFE                    # 280: Rückseite des Mittelteils

# Platten als Quader an der Endposition, je von (x, y, z) bis (x, y, z). Eine Platte aus mehreren
# Quadern wird zu einem Körper vereinigt (Grundplatte: Streifen unter der Front, linke
# Verlängerung, Mittelteil, rechte Verlängerung). Die Wände beginnen bei y = 12, 3 mm vor dem
# Körper: Dort greifen sie später in die Rückseite der Front (noch nicht im Prototyp).
# Die Bauteilnamen entsprechen PARTS in drawer/model.py (Vergleich mit tests/reference.json).
PLATES = {
    # Schlüssel     Bauteilname                                                    Quader: von (x, y, z), bis (x, y, z)
    "base_plate":  ("Schubladenkörper Grundplatte",                               [((0,               0,            0), (X_FRONT,     Y_FRONT,  T)),
                                                                                   ((X_LEFT,          Y_FRONT,      0), (X_PARTITION, Y_BACK,   T)),
                                                                                   ((X_PARTITION,     Y_FRONT,      0), (X_EXTENSION, Y_MIDDLE, T)),
                                                                                   ((X_EXTENSION,     Y_FRONT,      0), (X_RIGHT,     Y_BACK,   T))]),
    "left_side":   ("Schubladenkörper Linke Seitenwand",                          [((X_LEFT,          Y_FRONT - T,  0), (X_LEFT + T,  Y_BACK,   H))]),
    "right_side":  ("Schubladenkörper Rechte Seitenwand",                         [((X_RIGHT - T,     Y_FRONT - T,  0), (X_RIGHT,     Y_BACK,   H))]),
    "partition":   ("Schubladenkörper Trennwand",                                 [((X_PARTITION - T, Y_FRONT - T,  0), (X_PARTITION, Y_BACK,   H))]),
    "extension":   ("Schubladenkörper Linke Seitenwand Der Rechten Verlängerung", [((X_EXTENSION,     Y_MIDDLE - T, 0), (X_EXTENSION + T, Y_BACK, H))]),
    "center_back": ("Schubladenkörper Mittlere Rückseite",                        [((X_PARTITION - T, Y_MIDDLE - T, 0), (X_RIGHT,     Y_MIDDLE, H))]),
    "left_back":   ("Schubladenkörper Linke Rückseite",                           [((X_LEFT,          Y_BACK - T,   0), (X_PARTITION, Y_BACK,   H))]),
    "right_back":  ("Schubladenkörper Rechte Rückseite",                          [((X_EXTENSION,     Y_BACK - T,   0), (X_RIGHT,     Y_BACK,   H))]),
}

# Verbindungen in der Reihenfolge, in der sie zugeschnitten werden. Die erste Platte hat an
# beiden Enden einen Finger. Wo eine Wand mitten auf einer Platte steht (T-Verbindung), werden
# die Finger der Wand zu Zapfen und die der Platte zu Schlitzen. Bei einem T-Stoss zweier Wände
# steht die durchgehende Wand an erster Stelle: Sie behält dann unten den Würfel, der auch in
# der Grundplatte liegt, statt dass ihr Zapfen dort in ein 1-mm-Stück zerfällt.
JOINTS = (
    # Platte a       Platte b       Fingerbreite
    ("base_plate",   "left_side",   WIDE),
    ("base_plate",   "right_side",  WIDE),
    ("base_plate",   "partition",   WIDE),
    ("base_plate",   "extension",   WIDE),
    ("base_plate",   "center_back", WIDE),
    ("base_plate",   "left_back",   WIDE),
    ("base_plate",   "right_back",  WIDE),
    ("left_back",    "left_side",   WIDE),
    ("left_back",    "partition",   WIDE),
    ("partition",    "center_back", WIDE),   # T-Stoss: durchgehende Wand zuerst
    ("center_back",  "extension",   WIDE),
    ("right_side",   "center_back", WIDE),   # T-Stoss: durchgehende Wand zuerst
    ("right_back",   "extension",   WIDE),
    ("right_back",   "right_side",  WIDE),
)


def make_box(low: tuple, high: tuple) -> Part.Shape:
    """Quader von Ecke low bis Ecke high (je x, y, z)."""
    size = [h - l for l, h in zip(low, high)]
    return Part.makeBox(size[0], size[1], size[2], App.Vector(*low))


def make_boxes() -> dict:
    """Erzeugt die Platten als volle Körper (noch ohne Finger)."""
    plates = {}
    for key, (_, boxes) in PLATES.items():
        shapes = [make_box(low, high) for low, high in boxes]
        shape = shapes[0] if len(shapes) == 1 else shapes[0].fuse(shapes[1:]).removeSplitter()
        plates[key] = Part.Solid(shape.Solids[0]) if len(shape.Solids) == 1 else shape
    return plates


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


def short_name(key: str) -> str:
    """Bauteilname ohne den Baugruppen-Vorsatz, für kürzere Ausgaben."""
    return PLATES[key][0].removeprefix("Schubladenkörper ")


def check(boxes: dict, plates: dict) -> list:
    """Prüft das Ergebnis. Gibt eine Liste von Fehlermeldungen zurück (leer = alles in Ordnung)."""
    errors = []

    # 1. Jede Platte ist ein gültiger, einzelner Körper
    for key, shape in plates.items():
        if not shape.isValid() or len(shape.Solids) != 1:
            errors.append(f"{short_name(key)}: kein gültiger Einzelkörper ({len(shape.Solids)} Körper)")

    # 2. Keine Platten überlappen sich mehr (auch keine, die in JOINTS fehlen)
    for a, b in combinations(plates, 2):
        volume = plates[a].common(plates[b]).Volume
        if volume > VOLUME_TOL:
            errors.append(f"{short_name(a)} × {short_name(b)} überlappen noch: {volume:.3f} mm³")

    # 3. Kein Material verloren oder doppelt: Summe der Platten = Volumen aller vollen Platten vereinigt
    shapes = list(boxes.values())
    expected = shapes[0].fuse(shapes[1:]).Volume
    total = sum(shape.Volume for shape in plates.values())
    if abs(total - expected) > 1e-3:
        errors.append(f"Volumen: Summe der Platten {total:.3f} mm³, alle Platten vereinigt {expected:.3f} mm³")

    # 4. Jede Verbindung hat Finger: Die vollen Platten überlappen sich
    for a, b, _ in JOINTS:
        if boxes[a].common(boxes[b]).Volume < VOLUME_TOL:
            errors.append(f"{short_name(a)} und {short_name(b)} berühren sich nicht")

    # 5. Die flache Kontur für den Laser entspricht der Platte: flach, Fläche × Dicke = Volumen
    for key, shape in plates.items():
        face = flatten(shape)
        if face.BoundBox.ZLength > 1e-6 or abs(face.Area * T - shape.Volume) > 1e-3:
            errors.append(f"{short_name(key)}: flache Kontur passt nicht zur Platte")
    return errors


def compare_with_reference(plates: dict) -> list:
    """Vergleicht die Lage (Bounding Box) jeder Platte mit dem bestehenden Modell
    (tests/reference.json). Gibt Fehlermeldungen zurück; Volumen und Flächen unterscheiden sich
    wegen der anderen Fingereinteilung und werden nur angezeigt."""
    with open(REFERENCE_FILE, encoding="utf-8") as f:
        reference = json.load(f)["parts"]
    errors = []
    print("\nVergleich mit dem bestehenden Modell (tests/reference.json)")
    for key, shape in plates.items():
        ref = reference[PLATES[key][0]]
        bb = shape.BoundBox
        box = [bb.XMin, bb.YMin, bb.ZMin, bb.XMax, bb.YMax, bb.ZMax]
        deviation = max(abs(a - b) for a, b in zip(box, ref["bound_box"]))
        status = "OK    " if deviation <= BOUND_BOX_TOL else "FEHLER"
        print(f"  {status}  {short_name(key):<42} Lage {deviation:.4f} mm, "
              f"Volumen {shape.Volume - ref['volume']:+9.1f} mm³ gegenüber bisher")
        if deviation > BOUND_BOX_TOL:
            errors.append(f"{short_name(key)}: Lage weicht {deviation:.3f} mm vom bestehenden Modell ab")
    return errors


def save(plates: dict) -> None:
    """Speichert die Platten in output/prototype/prototype.FCStd, in einem Ordner „Schubladenkörper“."""
    doc = App.newDocument("Prototype")
    doc.Label = "Prototyp Schubladenkörper"
    folder = doc.addObject("App::DocumentObjectGroup", "body")
    folder.Label = "Schubladenkörper"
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
    print(f"Prototyp Schubladenkörper: {len(PLATES)} Platten, {len(JOINTS)} Verbindungen, Material {T} mm")

    boxes = make_boxes()
    plates = join_all(boxes, JOINTS)

    print("\nVerbindungen (Einteilung der vollen Kante; nachgemessen: Finger, die jede Platte behält)")
    for a, b, finger_width in JOINTS:
        full_overlap = boxes[a].common(boxes[b])
        bb = full_overlap.BoundBox
        length = max(bb.XLength, bb.YLength, bb.ZLength)
        lengths = finger_layout(length, finger_width)
        print(f"  {short_name(a)} × {short_name(b)}: {length:.1f} mm = {len(lengths) - 2} × {finger_width} mm "
              f"+ 2 Endstücke à {lengths[0]:.2f} mm")
        for key in (a, b):
            print(f"      {short_name(key):<42} {describe_fingers(measure_fingers(plates[key], full_overlap))}")

    print("\nPlatten")
    for key, shape in plates.items():
        bb = shape.BoundBox
        print(f"  {short_name(key):<42} {bb.XLength:6.1f} × {bb.YLength:5.1f} × {bb.ZLength:4.1f} mm, "
              f"{shape.Volume:9.1f} mm³, {len(shape.Faces):3d} Flächen")

    errors = check(boxes, plates)
    errors += compare_with_reference(plates)
    print("\nPrüfung")
    for error in errors:
        print(f"  FEHLER  {error}")
    if not errors:
        print("  OK      gültige Körper, keine Überlappungen, kein Material verloren, Lage wie bisher")

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    save(plates)
    flat = {key: flatten(shape) for key, shape in plates.items()}
    files = export_flat(flat, OUTPUT_DIR, {key: key for key in plates})
    print(f"\nGespeichert: {os.path.relpath(FCSTD_FILE, PROJECT_DIR)}")
    print(f"Exportiert:  {len(files)} Dateien in {os.path.relpath(OUTPUT_DIR, PROJECT_DIR)}")
    for key, face in flat.items():
        bb = face.BoundBox
        print(f"  {key + '.dxf/.svg':<22} {bb.XLength:6.1f} × {bb.YLength:5.1f} mm, {len(face.Edges)} Kanten")

    print(f"\nDauer: {time.perf_counter() - start:.1f} s")
    return 1 if errors else 0


# freecadcmd führt das Skript nicht als "__main__" aus, sondern unter seinem Dateinamen
if __name__ in ("__main__", os.path.splitext(os.path.basename(__file__))[0]):
    sys.exit(main())
