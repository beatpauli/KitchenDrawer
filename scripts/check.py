"""Prüft das Modell ohne FreeCAD-Fenster.

Prüfungen (Details in docs/PRUEFUNG.md):
  1. Erzeugung: das Modell lässt sich erzeugen (drawer/model.py)
  2. Gültiger Körper: gültig, ein Stück, Volumen > 0, Dicke = Materialdicke, flache Kontur für den
     Laser passt zum Teil
  3. Keine Überschneidungen zwischen den Teilen (ausser erlaubten, tests/allowed_overlaps.json)
  4. Vergleich mit der Referenz (tests/reference.json)
  5. Verbindungen: kein Material verloren oder doppelt, jede Verbindung berührt sich

Aufruf:
  python.exe scripts/check.py                    prüfen
  python.exe scripts/check.py --write-reference  prüfen und Referenz neu schreiben
Exit-Code: 0 = alles in Ordnung, 1 = mindestens ein Fehler.
"""
# FreeCAD zuerst importieren: FreeCAD 26.3 entfernt beim Import Module wie 'time' wieder aus dem
# Namensraum des Hauptskripts, wenn sie vorher importiert wurden.
import FreeCAD as App

import json
import os
import sys
import time
import traceback
from itertools import combinations

# Projektordner in den Suchpfad, damit das Paket 'drawer' gefunden wird, egal von wo das Skript startet
PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_DIR)

from drawer.flat import flatten  # noqa: E402
from drawer.model import JOINTS, NAMES, T, build_model  # noqa: E402

REFERENCE_FILE = os.path.join(PROJECT_DIR, "tests", "reference.json")
ALLOWED_OVERLAPS_FILE = os.path.join(PROJECT_DIR, "tests", "allowed_overlaps.json")

# Toleranzen (mm bzw. mm³)
COORD_TOL = 1e-3            # Koordinaten der Bounding Box, Materialdicke
VOLUME_REL_TOL = 1e-6       # Volumen relativ ...
VOLUME_ABS_TOL = 1e-3       # ... aber mindestens absolut
OVERLAP_VOLUME_TOL = 1e-3   # ab diesem gemeinsamen Volumen gilt ein Paar als Überschneidung
BOUND_BOX_TOUCH_TOL = 1e-6  # Vorfilter: Bounding Boxes, die sich höchstens so weit überlappen, berühren sich nur

WRITE_REFERENCE_OPTION = "--write-reference"


def bound_box_values(shape):
    bb = shape.BoundBox
    return [bb.XMin, bb.YMin, bb.ZMin, bb.XMax, bb.YMax, bb.ZMax]


def format_range(values):
    x0, y0, z0, x1, y1, z1 = values
    return "x %.1f–%.1f, y %.1f–%.1f, z %.1f–%.1f" % (x0, x1, y0, y1, z0, z1)


def load_json(path, default):
    if not os.path.exists(path):
        return default
    with open(path, encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------------------------------------------
# Prüfung 1: Erzeugung
# ---------------------------------------------------------------------------------------------------
def build():
    """Erzeugt das Modell. Gibt (model, Fehlermeldung) zurück; bei einem Fehler ist model None.
    Die Teile entstehen gemeinsam (Finger aus den Überlappungen), deshalb verhindert ein Fehler
    alle Teile."""
    try:
        return build_model(), None
    except Exception as exc:
        frame = traceback.extract_tb(exc.__traceback__)[-1]
        location = "%s:%d" % (os.path.relpath(frame.filename, PROJECT_DIR), frame.lineno)
        return None, "Erzeugung fehlgeschlagen: %s: %s (%s)" % (type(exc).__name__, exc, location)


# ---------------------------------------------------------------------------------------------------
# Prüfung 2: Gültiger Körper
# ---------------------------------------------------------------------------------------------------
def check_solid(shape):
    """Gibt eine Liste von Fehlermeldungen zurück (leer = in Ordnung)."""
    if shape.isNull():
        return ["leere Form"]
    problems = []
    if not shape.isValid():
        problems.append("ungültige Geometrie (isValid)")
    if len(shape.Solids) != 1:
        problems.append("%d Körper statt 1 (Teil zerfallen oder nicht geschlossen)" % len(shape.Solids))
    if shape.Volume <= 0:
        problems.append("Volumen %.3f mm³" % shape.Volume)
    bb = shape.BoundBox
    thickness = min(bb.XLength, bb.YLength, bb.ZLength)
    if abs(thickness - T) > COORD_TOL:
        problems.append("Dicke %.3f mm statt %s mm" % (thickness, T))
    elif not problems:
        face = flatten(shape)
        if face.BoundBox.ZLength > COORD_TOL or abs(face.Area * T - shape.Volume) > VOLUME_ABS_TOL:
            problems.append("flache Kontur für den Laser passt nicht zum Teil (Fläche × Dicke ≠ Volumen)")
    return problems


# ---------------------------------------------------------------------------------------------------
# Prüfung 3: Überschneidungen
# ---------------------------------------------------------------------------------------------------
def bound_boxes_overlap(a, b):
    """Vorfilter: True, wenn sich die Bounding Boxes in allen drei Achsen echt überlappen."""
    ba, bb = a.BoundBox, b.BoundBox
    return (min(ba.XMax, bb.XMax) - max(ba.XMin, bb.XMin) > BOUND_BOX_TOUCH_TOL
            and min(ba.YMax, bb.YMax) - max(ba.YMin, bb.YMin) > BOUND_BOX_TOUCH_TOL
            and min(ba.ZMax, bb.ZMax) - max(ba.ZMin, bb.ZMin) > BOUND_BOX_TOUCH_TOL)


def find_overlaps(shapes):
    """Gibt (Anzahl Paare, Anzahl genau geprüft, [(name_a, name_b, volume, range)]) zurück."""
    pairs = list(combinations(shapes.keys(), 2))
    checked, overlaps = 0, []
    for name_a, name_b in pairs:
        a, b = shapes[name_a], shapes[name_b]
        if not bound_boxes_overlap(a, b):
            continue
        checked += 1
        common = a.common(b)
        if common.Volume > OVERLAP_VOLUME_TOL:
            overlaps.append((name_a, name_b, common.Volume, bound_box_values(common)))
    return len(pairs), checked, overlaps


def allowed_overlap_reason(allowed, name_a, name_b):
    for entry in allowed:
        if set(entry["parts"]) == {name_a, name_b}:
            return entry.get("reason", "")
    return None


# ---------------------------------------------------------------------------------------------------
# Prüfung 4: Referenz
# ---------------------------------------------------------------------------------------------------
def clean(value):
    return round(value, 6) + 0.0  # + 0.0 macht aus -0.0 eine 0.0


def measure(shape):
    return {
        "volume": clean(shape.Volume),
        "bound_box": [clean(v) for v in bound_box_values(shape)],
        "faces": len(shape.Faces),
    }


def compare_with_reference(name, current, reference):
    """Gibt eine Liste von Abweichungen zurück (leer = in Ordnung)."""
    differences = []
    old_volume, new_volume = reference["volume"], current["volume"]
    if abs(new_volume - old_volume) > max(VOLUME_ABS_TOL, VOLUME_REL_TOL * abs(old_volume)):
        differences.append("Volumen %.3f -> %.3f (%+.3f)" % (old_volume, new_volume, new_volume - old_volume))
    labels = ("XMin", "YMin", "ZMin", "XMax", "YMax", "ZMax")
    for label, old, new in zip(labels, reference["bound_box"], current["bound_box"]):
        if abs(new - old) > COORD_TOL:
            differences.append("%s %.3f -> %.3f" % (label, old, new))
    if current["faces"] != reference["faces"]:
        differences.append("Flächen %d -> %d" % (reference["faces"], current["faces"]))
    return differences


def write_reference(measurements):
    os.makedirs(os.path.dirname(REFERENCE_FILE), exist_ok=True)
    # Ein Teil pro Zeile, damit Änderungen im Git-Diff gut lesbar sind
    items = ["    %s: %s" % (json.dumps(name, ensure_ascii=False), json.dumps(values))
             for name, values in measurements.items()]
    text = ('{\n  "freecad_version": %s,\n  "parts": {\n%s\n  }\n}\n'
            % (json.dumps(".".join(App.Version()[:3])), ",\n".join(items)))
    with open(REFERENCE_FILE, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


# ---------------------------------------------------------------------------------------------------
# Prüfung 5: Verbindungen
# ---------------------------------------------------------------------------------------------------
def check_joints(model, allowed_volume):
    """Gibt eine Liste von Fehlermeldungen zurück (leer = in Ordnung).

    - Kein Material verloren oder doppelt: Die Summe der fertigen Teile entspricht dem Volumen aller
      Teile vor dem Verbinden, vereinigt (abzüglich Muster; erlaubte Überschneidungen zählen in der
      Summe doppelt und werden abgezogen; der Überstand der Finger kommt dazu).
    - Jede Verbindung in JOINTS hat Finger: Die Teile vor dem Verbinden überlappen sich.
    """
    errors = []
    blanks = list(model.blanks.values())
    expected = blanks[0].fuse(blanks[1:]).Volume - model.pattern_volume + model.overhang_volume
    total = sum(shape.Volume for shape in model.parts.values()) - allowed_volume
    if abs(total - expected) > VOLUME_ABS_TOL:
        errors.append("Volumen: Summe der Teile %.3f mm³, alle Teile vereinigt %.3f mm³" % (total, expected))
    for a, b, *_ in JOINTS:
        if model.blanks[a].common(model.blanks[b]).Volume < OVERLAP_VOLUME_TOL:
            errors.append("%s und %s berühren sich nicht (Verbindung ohne Finger)" % (NAMES[a], NAMES[b]))
    return errors


# ---------------------------------------------------------------------------------------------------
# Ablauf
# ---------------------------------------------------------------------------------------------------
def main(argv):
    if "-h" in argv or "--help" in argv:
        print(__doc__)
        return 0
    write_ref = WRITE_REFERENCE_OPTION in argv
    try:
        sys.stdout.reconfigure(encoding="utf-8")  # Umlaute auch bei umgeleiteter Ausgabe (Windows)
    except (AttributeError, ValueError):
        pass  # z. B. unter freecadcmd, dessen Ausgabeobjekt das nicht kann

    start = time.time()
    part_names = list(NAMES.values())
    print("Prüfung KitchenDrawer – %d Teile (FreeCAD %s)\n" % (len(part_names), ".".join(App.Version()[:3])))

    # Prüfungen 1 und 2
    model, build_error = build()
    if model is None:
        print("FEHLER  %s" % build_error)
        return 1
    shapes = {NAMES[key]: shape for key, shape in model.parts.items()}
    errors = {}
    for name, shape in shapes.items():
        problems = check_solid(shape)
        if problems:
            errors.setdefault(name, []).extend(problems)
    build_ok = not errors

    # Prüfung 4 (vor der Ausgabe, damit pro Teil eine Zeile entsteht)
    measurements = {name: measure(shape) for name, shape in shapes.items()}
    reference = load_json(REFERENCE_FILE, None)
    reference_parts = reference["parts"] if reference else {}
    if reference and not write_ref:
        for name, current in measurements.items():
            if name in reference_parts:
                for difference in compare_with_reference(name, current, reference_parts[name]):
                    errors.setdefault(name, []).append(difference)
            else:
                errors.setdefault(name, []).append("neues Teil, nicht in der Referenz")

    print("Erzeugung / Körper / Referenz")
    for name in part_names:
        if name in errors:
            print("  FEHLER  %s" % name)
            for message in errors[name]:
                print("          - %s" % message)
        else:
            print("  OK      %s" % name)
    general_errors = []
    if reference is None and not write_ref:
        general_errors.append("Keine Referenz vorhanden (%s). Mit %s anlegen."
                              % (os.path.relpath(REFERENCE_FILE, PROJECT_DIR), WRITE_REFERENCE_OPTION))
    elif not write_ref:
        for name in reference_parts:
            if name not in part_names:
                general_errors.append("Teil '%s' ist in der Referenz, aber nicht mehr im Modell" % name)

    build_seconds = time.time() - start

    # Prüfung 3
    allowed = load_json(ALLOWED_OVERLAPS_FILE, [])
    overlap_start = time.time()
    pair_count, checked, overlaps = find_overlaps(shapes)
    overlap_seconds = time.time() - overlap_start
    print("\nÜberschneidungen (%d Paare, %d genau geprüft)" % (pair_count, checked))
    overlap_errors, allowed_hits, found_pairs = 0, 0, set()
    for name_a, name_b, volume, area in overlaps:
        found_pairs.add(frozenset((name_a, name_b)))
        reason = allowed_overlap_reason(allowed, name_a, name_b)
        if reason is None:
            overlap_errors += 1
            print("  FEHLER  %s x %s   %.3f mm³  bei %s" % (name_a, name_b, volume, format_range(area)))
        else:
            allowed_hits += 1
            print("  ERLAUBT %s x %s   %.3f mm³  (%s)" % (name_a, name_b, volume, reason))
    stale = [entry for entry in allowed if frozenset(entry["parts"]) not in found_pairs]
    for entry in stale:
        print("  HINWEIS Ausnahme %s x %s ist veraltet (keine Überschneidung mehr), kann entfernt werden"
              % tuple(entry["parts"]))
    if not overlaps and not stale:
        print("  keine")

    # Prüfung 5
    allowed_volume = sum(volume for name_a, name_b, volume, _ in overlaps
                         if allowed_overlap_reason(allowed, name_a, name_b) is not None)
    joint_errors = check_joints(model, allowed_volume)
    print("\nVerbindungen (%d)" % len(JOINTS))
    for message in joint_errors:
        print("  FEHLER  %s" % message)
    if not joint_errors:
        print("  OK      kein Material verloren oder doppelt, alle Verbindungen berühren sich")

    for message in general_errors:
        print("\nFEHLER  %s" % message)

    error_count = len(errors) + overlap_errors + len(joint_errors) + len(general_errors)
    print("\nErgebnis: %d Fehler, %d erlaubte Ausnahme(n), %d Hinweis(e)"
          % (error_count, allowed_hits, len(stale)))
    print("Dauer: %.1f s (Erzeugung %.1f s, Überschneidungen %.1f s)"
          % (time.time() - start, build_seconds, overlap_seconds))

    if write_ref:
        if build_ok:
            write_reference(measurements)
            print("Referenz geschrieben: %s" % os.path.relpath(REFERENCE_FILE, PROJECT_DIR))
        else:
            print("Referenz NICHT geschrieben: Prüfung 1 oder 2 fehlgeschlagen.")
            return 1

    return 1 if error_count else 0


# freecadcmd führt das Skript nicht als "__main__" aus, sondern unter seinem Dateinamen ("check")
if __name__ in ("__main__", os.path.splitext(os.path.basename(__file__))[0]):
    sys.exit(main(sys.argv[1:]))
