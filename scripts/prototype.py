"""Prototyp für den Neuaufbau: Schubladenkörper, Front und Besteckeinsatz.

Experiment (Branch experiment/prototype), siehe docs/VORSCHLAEGE.md, Abschnitt „Prototyp“.
Platten als Quader an der Endposition, Ausschnitte (Griffmulde, Drücker) abziehen, Finger aus den
Überlappungen (drawer/joints.py), auf Wunsch das Muster aus der Vorderseite schneiden, dann
prüfen, mit dem bestehenden Modell vergleichen, als FreeCAD-Datei speichern und flach als DXF/SVG
exportieren. Läuft ohne Fenster.

Aufruf:  "C:\\Program Files\\FreeCAD 26.3\\bin\\python.exe" scripts\\prototype.py [--pattern]
  --pattern  Muster aus der Vorderseite der Front schneiden (dauert etwa 65 s länger)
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
from drawer.front import HandleRecess, Pattern, PushButton, PushButtonCutout  # noqa: E402
from drawer.joints import VOLUME_TOL, finger_layout, join_all  # noqa: E402
from drawer.model import PARTS, build_part  # noqa: E402
from drawer.workpiece import Workpiece  # noqa: E402

OUTPUT_DIR = os.path.join(PROJECT_DIR, "output", "prototype")
FCSTD_FILE = os.path.join(OUTPUT_DIR, "prototype.FCStd")
REFERENCE_FILE = os.path.join(PROJECT_DIR, "tests", "reference.json")
PATTERN_OPTION = "--pattern"
BOUND_BOX_TOL = 1e-3  # zulässige Abweichung der Lage gegenüber dem bestehenden Modell (mm)

# Masse aus workpiece.py, damit der Prototyp mit dem bestehenden Modell vergleichbar ist.
# Koordinaten: x links → rechts, y vorne → hinten, z unten → oben; Nullpunkt = vordere untere
# linke Ecke der Front.
T = Workpiece.MATERIALDICKE
H = Workpiece.SCHUBLADE_HOEHE
WIDE = Workpiece.FINGER_BREITE_BREIT       # 12 mm: lange Kanten
NARROW = Workpiece.FINGER_BREITE_SCHMAL    # 6 mm: senkrechte Kanten der Stirnseiten (98 mm)
SHORT = 3                                 # 3 mm: 15-mm-Kanten der Stirnseiten (Grundplatte, Deckel)

X_FRONT = Workpiece.FRONT_BREITE                                     # 454: rechte Kante der Front
Z_FRONT = Workpiece.FRONT_HOEHE                                      # 98: Oberkante der Front
X_LEFT = (Workpiece.FRONT_BREITE - Workpiece.SCHUBLADE_BREITE) / 2   # 22,85: Körper links aussen
X_RIGHT = X_LEFT + Workpiece.SCHUBLADE_BREITE                        # 431,15: Körper rechts aussen
X_PARTITION = X_LEFT + Workpiece.VERLAENGERUNG_BREITE_LINKS          # 181,15: Trennwand aussen (rechts)
X_EXTENSION = X_RIGHT - Workpiece.VERLAENGERUNG_BREITE_RECHTS        # 356,85: rechte Verlängerung innen
Y_FRONT = Workpiece.FRONT_TIEFE                                      # 15: Körper beginnt hinter der Front
Y_BACK = Y_FRONT + Workpiece.SCHUBLADE_TIEFE                         # 442: Rückseite der Verlängerungen
Y_MIDDLE = Y_BACK - Workpiece.VERLAENGERUNG_TIEFE                    # 280: Rückseite des Mittelteils

# Besteckeinsatz: liegt mit 1 mm Spiel zwischen Trennwand, rechter Seitenwand, Front und mittlerer
# Rückseite; Vorder- und Hinterwand hängen mit Nasen in Aussparungen oben in Trennwand und rechter
# Seitenwand.
PLAY = Workpiece.BESTECKEINSATZ_SPIEL                                 # 1: Spiel zu den Wänden
X_TRAY_LEFT = X_PARTITION + PLAY                                     # 182,15
X_TRAY_RIGHT = X_TRAY_LEFT + Workpiece.BESTECKEINSATZ_BREITE         # 427,15
Y_TRAY_FRONT = Y_FRONT + PLAY                                        # 16
Y_TRAY_BACK = Y_TRAY_FRONT + Workpiece.BESTECKEINSATZ_TIEFE          # 276
Z_TRAY = H - Workpiece.BESTECKEINSATZ_HOEHE                          # 40: Unterkante
HOOK_HEIGHT = Workpiece.BESTECKEINSATZ_EINRASTER                     # 6: Höhe der Nasen
HOOK_WIDTH = T + PLAY                                                # 4: Nase reicht über die Wand
DIVIDERS = [Y_TRAY_FRONT + pos for pos in Workpiece.BESTECKEINSATZ_POS_TRENNWAND]  # 74, 146,5, 219

# Baugruppen: Ordner in FreeCAD
GROUPS = {
    # Baugruppe  Name in FreeCAD
    "body":      "Schubladenkörper",
    "front":     "Front",
    "tray":      "Besteckeinsatz",
}

# Platten als Quader an der Endposition, je von (x, y, z) bis (x, y, z). Eine Platte aus mehreren
# Quadern wird zu einem Körper vereinigt (Grundplatte: Streifen unter der Front, linke
# Verlängerung, Mittelteil, rechte Verlängerung). Die Wände beginnen bei y = 12 und greifen in die
# Rückseite der Front. Die Bauteilnamen entsprechen PARTS in drawer/model.py (Vergleich mit
# tests/reference.json).
PLATES = {
    # Schlüssel     Baugruppe Bauteilname                                                    Quader: von (x, y, z), bis (x, y, z)
    "base_plate":  ("body",  "Schubladenkörper Grundplatte",                               [((0,               0,            0), (X_FRONT,     Y_FRONT,  T)),
                                                                                            ((X_LEFT,          Y_FRONT,      0), (X_PARTITION, Y_BACK,   T)),
                                                                                            ((X_PARTITION,     Y_FRONT,      0), (X_EXTENSION, Y_MIDDLE, T)),
                                                                                            ((X_EXTENSION,     Y_FRONT,      0), (X_RIGHT,     Y_BACK,   T))]),
    "left_side":   ("body",  "Schubladenkörper Linke Seitenwand",                          [((X_LEFT,          Y_FRONT - T,  0), (X_LEFT + T,  Y_BACK,   H))]),
    "right_side":  ("body",  "Schubladenkörper Rechte Seitenwand",                         [((X_RIGHT - T,     Y_FRONT - T,  0), (X_RIGHT,     Y_BACK,   H))]),
    "partition":   ("body",  "Schubladenkörper Trennwand",                                 [((X_PARTITION - T, Y_FRONT - T,  0), (X_PARTITION, Y_BACK,   H))]),
    "extension":   ("body",  "Schubladenkörper Linke Seitenwand Der Rechten Verlängerung", [((X_EXTENSION,     Y_MIDDLE - T, 0), (X_EXTENSION + T, Y_BACK, H))]),
    "center_back": ("body",  "Schubladenkörper Mittlere Rückseite",                        [((X_PARTITION - T, Y_MIDDLE - T, 0), (X_RIGHT,     Y_MIDDLE, H))]),
    "left_back":   ("body",  "Schubladenkörper Linke Rückseite",                           [((X_LEFT,          Y_BACK - T,   0), (X_PARTITION, Y_BACK,   H))]),
    "right_back":  ("body",  "Schubladenkörper Rechte Rückseite",                          [((X_EXTENSION,     Y_BACK - T,   0), (X_RIGHT,     Y_BACK,   H))]),
    "outer_panel": ("front", "Front Vorderseite",                                          [((0,               0,            0), (X_FRONT,     T,        Z_FRONT))]),
    "inner_panel": ("front", "Front Rückseite",                                            [((0,               Y_FRONT - T,  0), (X_FRONT,     Y_FRONT,  Z_FRONT))]),
    "left_end":    ("front", "Front Stirnseite links",                                     [((0,               0,            0), (T,           Y_FRONT,  Z_FRONT))]),
    "right_end":   ("front", "Front Stirnseite rechts",                                    [((X_FRONT - T,     0,            0), (X_FRONT,     Y_FRONT,  Z_FRONT))]),
    "cover":       ("front", "Front Deckel",                                               [((0,               0,  Z_FRONT - T), (X_FRONT,     Y_FRONT,  Z_FRONT))]),
    "tray_base":   ("tray",  "Besteckträger Grundplatte",                                  [((X_TRAY_LEFT,     Y_TRAY_FRONT,     Z_TRAY), (X_TRAY_RIGHT,     Y_TRAY_BACK,      Z_TRAY + T))]),
    "tray_left":   ("tray",  "Besteckträger Linke Seitenwand",                             [((X_TRAY_LEFT,     Y_TRAY_FRONT,     Z_TRAY), (X_TRAY_LEFT + T,  Y_TRAY_BACK,      H))]),
    "tray_right":  ("tray",  "Besteckträger Rechte Seitenwand",                            [((X_TRAY_RIGHT - T, Y_TRAY_FRONT,    Z_TRAY), (X_TRAY_RIGHT,     Y_TRAY_BACK,      H))]),
    "tray_front":  ("tray",  "Besteckträger Vordere Seitenwand",                           [((X_TRAY_LEFT,     Y_TRAY_FRONT,     Z_TRAY), (X_TRAY_RIGHT,     Y_TRAY_FRONT + T, H)),
                                                                                            ((X_TRAY_LEFT - HOOK_WIDTH, Y_TRAY_FRONT, H - HOOK_HEIGHT), (X_TRAY_LEFT, Y_TRAY_FRONT + T, H)),
                                                                                            ((X_TRAY_RIGHT,    Y_TRAY_FRONT,     H - HOOK_HEIGHT), (X_TRAY_RIGHT + HOOK_WIDTH, Y_TRAY_FRONT + T, H))]),
    "tray_back":   ("tray",  "Besteckträger Hintere Seitenwand",                           [((X_TRAY_LEFT,     Y_TRAY_BACK - T,  Z_TRAY), (X_TRAY_RIGHT,     Y_TRAY_BACK,      H)),
                                                                                            ((X_TRAY_LEFT - HOOK_WIDTH, Y_TRAY_BACK - T, H - HOOK_HEIGHT), (X_TRAY_LEFT, Y_TRAY_BACK, H)),
                                                                                            ((X_TRAY_RIGHT,    Y_TRAY_BACK - T,  H - HOOK_HEIGHT), (X_TRAY_RIGHT + HOOK_WIDTH, Y_TRAY_BACK, H))]),
} | {
    f"divider_{i}": ("tray", f"Besteckträger Unterteiler {i}",                            [((X_TRAY_LEFT,     y,                Z_TRAY), (X_TRAY_RIGHT,     y + T,            H))])
    for i, y in enumerate(DIVIDERS, start=1)
}


def make_box(low: tuple, high: tuple) -> Part.Shape:
    """Quader von Ecke low bis Ecke high (je x, y, z)."""
    size = [h - l for l, h in zip(low, high)]
    return Part.makeBox(size[0], size[1], size[2], App.Vector(*low))


# ---- Ausschnitte in der Front ----------------------------------------------------------------------
# Profile werden flach in der xy-Ebene gezeichnet (x = Breite, y = Höhe der Front), einmal
# aufgestellt (90° um die x-Achse: aus y wird z) und als Körper quer durch die Platte gezogen.

def through_front(face: Part.Face, y_from: float, y_to: float) -> Part.Shape:
    """Stellt ein Profil aus der xy-Ebene in die Ebene der Front und zieht es von y_from bis y_to."""
    face = face.copy()
    face.rotate(App.Vector(0, 0, 0), App.Vector(1, 0, 0), 90)   # (x, y, 0) → (x, 0, y)
    solid = face.extrude(App.Vector(0, y_to - y_from, 0))
    solid.translate(App.Vector(0, y_from, 0))
    return solid


def handle_recess(y_from: float, y_to: float) -> Part.Shape:
    """Griffmulde: Langloch 112 × 26 mm (Kontur aus der bestehenden Klasse HandleRecess)."""
    face = HandleRecess("Griffmulde").draw_handle_shape(HandleRecess.AUSSPARUNG_BREITE, HandleRecess.AUSSPARUNG_HOEHE)
    face.translate(App.Vector(Workpiece.GRIFF_X_POS, Workpiece.GRIFF_Y_POS, 0))
    return through_front(face, y_from, y_to)


def push_button_slot(y_from: float, y_to: float) -> Part.Shape:
    """Schlitz für den Drücker in der Vorderseite: so breit wie der Drücker, so hoch wie das Material."""
    width = PushButton.DRUECKER_BREITE
    face = Part.makePlane(width, T, App.Vector(Workpiece.DRUECKER_X_POS - width / 2, Workpiece.DRUECKER_Y_POS - T / 2, 0))
    return through_front(face, y_from, y_to)


def push_button_inner_cutout(y_from: float, y_to: float) -> Part.Shape:
    """Aussparung in der Rückseite: Loch für den Stössel.

    Die beiden Schraubenlöcher (Ø 4,5 mm, 22 mm auseinander) sind vorerst weggelassen: Das
    linke läge bei x 23,75–28,25 mm und schnitte in den Zapfen der linken Seitenwand
    (x 22,85–25,85 mm). Siehe docs/VORSCHLAEGE.md, Prototyp Schritt 2.
    """
    width = PushButton.STOESSEL_BREITE
    x, y = Workpiece.DRUECKER_X_POS, Workpiece.DRUECKER_Y_POS
    face = Part.makePlane(width, T, App.Vector(x - width / 2, y - T / 2, 0))
    return through_front(face, y_from, y_to)



# ---- Muster auf der Vorderseite --------------------------------------------------------------------
PATTERN_COLUMNS, PATTERN_ROWS = 15, 3   # Elemente nebeneinander und übereinander (wie im bestehenden Code)
MIN_HOLE_AREA = 0.5                     # mm²: kleinere Reste vom Zuschneiden weglassen (kleinstes Loch
                                        # des Musters: 1,08 mm²)


def pattern_holes() -> Part.Shape:
    """Löcher des Musters auf der Vorderseite, flach in der xy-Ebene (x = Breite, y = Höhe der Front).

    Das Muster (front.Pattern) besteht aus gleichen Elementen in einem Raster: Jedes Element ist ein
    Ornament aus Linien von 2,5 mm Breite in einem Quadrat von 32 mm. Nebeneinanderliegende Elemente
    überlappen um eine Linienbreite, sie teilen sich ihre Randlinie; ein Element beginnt deshalb alle
    32 − 2,5 = 29,5 mm. Aus der Front geschnitten wird das Inverse: alle Flächen zwischen den Linien.
    Dazu gehören auch die kleinen Lücken dort, wo die abgerundeten Ecken von vier Elementen
    zusammenstossen.

    Der bestehende Code zeichnet alle 45 Elemente einzeln (je rund 15 Boolesche Operationen),
    vereinigt sie und zieht sie von einer Rechteckfläche ab: etwa 48 s. Weil das Muster sich alle
    29,5 mm wiederholt, wiederholen sich auch die Löcher. Es genügt, die Löcher eines einzigen
    Elements einmal zu berechnen und sie dann nur noch zu verschieben (etwa 7 s). Am 2026-12-13
    verglichen: Loch für Loch dasselbe Ergebnis wie der bestehende Code (870 Löcher, gleiche Lage
    und Fläche).
    """
    line = Pattern.STRUKTUR_DICKE                               # Linienbreite: 2,5 mm
    pitch = Pattern.Q1_AUSSEN - line                            # Raster: ein Element alle 29,5 mm

    # 1. Löcher eines Elements bestimmen.
    #    Der bestehende Code zeichnet ein kleines Feld von 3 × 3 Elementen invers; das dauert nur
    #    wenige Sekunden. Element (i, j) beginnt dort bei (i × 29,5, j × 29,5). Vom mittleren
    #    Element (1, 1) nehmen wir die Löcher: Es ist auf allen Seiten von Nachbarn umgeben, seine
    #    Löcher sehen deshalb genau so aus wie mitten im grossen Feld. Am Rand des kleinen Felds
    #    wären die Löcher abgeschnitten.
    #    Welche Löcher gehören zum mittleren Element? Wir nehmen alle, deren Schwerpunkt im
    #    Quadrat von 29,5 bis 59 mm liegt (x und y), also in einem Rasterfeld:
    #
    #       59 ┌──────────────┐   Die Löcher im Inneren des Elements liegen ganz darin.
    #          │              │   Von den Lücken an den vier Ecken des Elements liegt nur die
    #          │   Element    │   unten links darin (Schwerpunkt bei 30,75 / 30,75); die anderen
    #          │    (1, 1)    │   drei gehören zu den Nachbarn rechts, oben und oben rechts.
    #          │              │   So wird jedes Loch genau einem Element zugeteilt: Beim
    #     29,5 └──────────────┘   Verschieben entsteht keines doppelt und keines fehlt.
    #         29,5           59
    block = Pattern("Musterzelle", 3, 3)
    block.draw(0, 0, [])                                        # Löcher des 3 × 3-Felds
    cell = [face for face in block.shapes["Musterzelle"].Faces
            if pitch <= face.CenterOfMass.x < 2 * pitch and pitch <= face.CenterOfMass.y < 2 * pitch]

    # 2. Die Löcher auf jedes Element des grossen Felds verschieben.
    #    Das Feld liegt mittig auf der Front. get_dimension() liefert die Fläche innerhalb der
    #    äusseren Randlinie (15 × 29,5 − 2,5 = 440 mm breit, 3 × 29,5 − 2,5 = 86 mm hoch);
    #    die Randlinie liegt aussen herum. (x0, y0) ist die linke untere Ecke von Element (0, 0),
    #    also die Aussenkante der Randlinie: (454 − 440) / 2 − 2,5 = 4,5 mm und
    #    (98 − 86) / 2 − 2,5 = 3,5 mm, wie im bestehenden Code.
    #    Element (column, row) beginnt bei (x0 + column × 29,5, y0 + row × 29,5). Die Löcher aus
    #    Schritt 1 gehören zu einem Element, das bei (29,5, 29,5) beginnt; deshalb wird um eine
    #    Rasterweite weniger verschoben: (column − 1) und (row − 1).
    field = Pattern("Muster", PATTERN_COLUMNS, PATTERN_ROWS).get_dimension()
    x0 = (X_FRONT - field["length"]) / 2 - line
    y0 = (Z_FRONT - field["width"]) / 2 - line
    copies = [face.translated(App.Vector(x0 + (column - 1) * pitch, y0 + (row - 1) * pitch, 0))
              for row in range(PATTERN_ROWS)
              for column in range(PATTERN_COLUMNS)
              for face in cell]

    # 3. Auf die Fläche zuschneiden, in der Löcher sein dürfen.
    #    Das ist die Fläche innerhalb der äusseren Randlinie, ohne einen Rand um Griffmulde und
    #    Drücker. Die Umrisse dieser Ränder kommen aus den bestehenden Klassen (wie im bestehenden
    #    Code). Der Umriss um den Drücker ist dort nicht zentriert (Fehler Nr. 8 in
    #    docs/REVIEW.md): Er beginnt beim Mittelpunkt des Schlitzes statt um ihn herum. Wir
    #    verschieben ihn deshalb um die Hälfte seines geraden Stücks nach links.
    #    Wo ein Umriss ein Loch anschneidet, bleibt nur der Teil ausserhalb stehen.
    handle = HandleRecess("Griffmulde")
    handle.draw()
    handle_outline = handle.shapes["outline"]
    handle_outline.Placement = handle_outline.Placement.multiply(handle.move(Workpiece.GRIFF_X_POS, Workpiece.GRIFF_Y_POS, 0))
    button = PushButtonCutout("Drückeraussparung")
    button.draw()
    button_outline = button.shapes["outline"]                   # Langloch 19 × 9 mm
    bb = button_outline.BoundBox
    straight = bb.XLength - bb.YLength                          # gerades Stück zwischen den Rundungen: 10 mm
    button_outline.Placement = button_outline.Placement.multiply(
        button.move(Workpiece.DRUECKER_X_POS - straight / 2, Workpiece.DRUECKER_Y_POS, 0))
    region = Part.makePlane(field["length"], field["width"], App.Vector(x0 + line, y0 + line, 0))
    region = region.cut(handle_outline).cut(button_outline)
    holes = Part.makeCompound(copies).common(region)

    # 4. Winzige Reste weglassen, die beim Anschneiden entstehen können (2026-12-13: einer von
    #    0,12 × 0,05 mm am Rand um die Griffmulde). Der Laser kann sie nicht sinnvoll schneiden.
    return Part.makeCompound([face for face in holes.Faces if face.Area >= MIN_HOLE_AREA])

# Ausschnitte, die vor dem Verbinden aus den Platten geschnitten werden. Die Körper ragen 1 mm über
# die Platte hinaus, damit keine hauchdünnen Reste an den Oberflächen stehen bleiben.
CUTOUTS = (
    # Platte         Ausschnitt                     Körper
    ("outer_panel",  "Griffmulde",                  handle_recess(-1, T + 1)),
    ("inner_panel",  "Griffmulde",                  handle_recess(Y_FRONT - T - 1, Y_FRONT + 1)),
    ("outer_panel",  "Schlitz für den Drücker",     push_button_slot(-1, T + 1)),
    ("inner_panel",  "Aussparung für den Drücker",  push_button_inner_cutout(Y_FRONT - T - 1, Y_FRONT + 1)),
) + tuple(
    # Aussparungen oben in Trennwand und rechter Seitenwand, in denen die Nasen des Besteckeinsatzes
    # hängen: so breit wie die Wand des Besteckeinsatzes plus Spiel auf beiden Seiten.
    (wall, f"Aussparung für die {side} Nase", make_box((x - T - 1, y - PLAY, H - HOOK_HEIGHT), (x + 1, y + T + PLAY, H + 1)))
    for wall, x in (("partition", X_PARTITION), ("right_side", X_RIGHT))
    for side, y in (("vordere", Y_TRAY_FRONT), ("hintere", Y_TRAY_BACK - T))
)

# Teile, die (noch) nicht aus Quadern bestehen, sondern aus dem bestehenden Code kommen
OTHER_PARTS = {
    # Schlüssel      Baugruppe Bauteilname
    "push_button":  ("front",  "Drücker"),
}

# Überschneidungen, die bekannt sind und noch nicht behoben werden (Begründung)
ALLOWED_OVERLAPS = {
    frozenset(("outer_panel", "push_button")): "Fehler Nr. 6 in docs/REVIEW.md: Rundungen am Anschlag des "
                                               "Drückers ragen 0,4 mm in die Vorderseite",
}

# Verbindungen in der Reihenfolge, in der sie zugeschnitten werden. Die erste Platte hat an
# beiden Enden einen Finger. Wo eine Wand mitten auf einer Platte steht (T-Verbindung), werden
# die Finger der Wand zu Zapfen und die der Platte zu Schlitzen. Bei einem T-Stoss steht die
# durchgehende Platte an erster Stelle: Sie behält dann den Würfel, der auch in einer dritten
# Platte liegt, statt dass ihr Finger dort in ein 1-mm-Stück zerfällt.
# Front: wie im bestehenden Code haben Vorder- und Rückseite an allen Kanten die Endfinger, die
# Stirnseiten an ihren kurzen Kanten (gegen Grundplatte und Deckel), der Deckel nirgends.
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
    ("partition",    "center_back", WIDE),     # T-Stoss: durchgehende Wand zuerst
    ("center_back",  "extension",   WIDE),
    ("right_side",   "center_back", WIDE),     # T-Stoss: durchgehende Wand zuerst
    ("right_back",   "extension",   WIDE),
    ("right_back",   "right_side",  WIDE),
    ("outer_panel",  "base_plate",  WIDE),
    ("inner_panel",  "base_plate",  WIDE),
    ("left_end",     "base_plate",  SHORT),
    ("right_end",    "base_plate",  SHORT),
    ("outer_panel",  "cover",       WIDE),
    ("inner_panel",  "cover",       WIDE),
    ("left_end",     "cover",       SHORT),
    ("right_end",    "cover",       SHORT),
    ("outer_panel",  "left_end",    NARROW),
    ("outer_panel",  "right_end",   NARROW),
    ("inner_panel",  "left_end",    NARROW),
    ("inner_panel",  "right_end",   NARROW),
    ("inner_panel",  "left_side",   WIDE),     # T-Stoss: Wände greifen in die Rückseite der Front
    ("inner_panel",  "partition",   WIDE),
    ("inner_panel",  "right_side",  WIDE),
    # Besteckeinsatz: an der Grundplatte (Länge und Breite) 12 mm, an den 45 mm hohen Kanten 6 mm;
    # Grundplatte und Seitenwände laufen durch
    ("tray_base",    "tray_front",  WIDE),
    ("tray_base",    "tray_back",   WIDE),
    ("tray_base",    "tray_left",   WIDE),
    ("tray_base",    "tray_right",  WIDE),
    ("tray_base",    "divider_1",   WIDE),     # T-Stoss: Unterteiler stehen auf der Grundplatte
    ("tray_base",    "divider_2",   WIDE),
    ("tray_base",    "divider_3",   WIDE),
    ("tray_front",   "tray_left",   NARROW),
    ("tray_front",   "tray_right",  NARROW),
    ("tray_back",    "tray_left",   NARROW),
    ("tray_back",    "tray_right",  NARROW),
    ("tray_left",    "divider_1",   NARROW),   # T-Stoss: Unterteiler greifen durch die Seitenwände
    ("tray_right",   "divider_1",   NARROW),
    ("tray_left",    "divider_2",   NARROW),
    ("tray_right",   "divider_2",   NARROW),
    ("tray_left",    "divider_3",   NARROW),
    ("tray_right",   "divider_3",   NARROW),
)

NAMES = {key: name for key, (_, name, _) in PLATES.items()} | {key: name for key, (_, name) in OTHER_PARTS.items()}
GROUP_OF = {key: group for key, (group, _, _) in PLATES.items()} | {key: group for key, (group, _) in OTHER_PARTS.items()}


def make_parts() -> dict:
    """Erzeugt alle Teile ohne Finger: Platten aus ihren Quadern, mit Ausschnitten; dazu die
    übrigen Teile aus dem bestehenden Code."""
    parts = {}
    for key, (_, _, boxes) in PLATES.items():
        shapes = [make_box(low, high) for low, high in boxes]
        shape = shapes[0] if len(shapes) == 1 else shapes[0].fuse(shapes[1:]).removeSplitter()
        parts[key] = Part.Solid(shape.Solids[0]) if len(shape.Solids) == 1 else shape
    for key, _, tool in CUTOUTS:
        parts[key] = parts[key].cut(tool).removeSplitter()
    specs = {spec.part_name: spec for spec in PARTS}
    for key, (_, name) in OTHER_PARTS.items():
        parts[key] = build_part(specs[name])
    return parts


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
    """Bauteilname ohne den Vorsatz „Schubladenkörper“, für kürzere Ausgaben."""
    return NAMES[key].removeprefix("Schubladenkörper ")


def check(originals: dict, parts: dict, removed_volume: float = 0.0) -> tuple:
    """Prüft das Ergebnis. Gibt (Fehlermeldungen, erlaubte Ausnahmen) zurück. removed_volume: was
    nach dem Verbinden noch ausgeschnitten wurde (Muster)."""
    errors, allowed = [], []

    # 1. Jedes Teil ist ein gültiger, einzelner Körper
    for key, shape in parts.items():
        if not shape.isValid() or len(shape.Solids) != 1:
            errors.append(f"{short_name(key)}: kein gültiger Einzelkörper ({len(shape.Solids)} Körper)")

    # 2. Keine Teile überlappen sich mehr (auch keine, die in JOINTS fehlen), ausser bekannten
    allowed_volume = 0.0
    for a, b in combinations(parts, 2):
        if not parts[a].BoundBox.intersect(parts[b].BoundBox):
            continue  # weit auseinander; spart Zeit, vor allem mit dem Muster
        volume = parts[a].common(parts[b]).Volume
        if volume > VOLUME_TOL:
            reason = ALLOWED_OVERLAPS.get(frozenset((a, b)))
            if reason:
                allowed.append(f"{short_name(a)} × {short_name(b)} überlappen {volume:.3f} mm³: {reason}")
                allowed_volume += volume
            else:
                errors.append(f"{short_name(a)} × {short_name(b)} überlappen noch: {volume:.3f} mm³")

    # 3. Kein Material verloren oder doppelt: Summe der Teile = Volumen aller vollen Teile vereinigt
    #    (bekannte Überschneidungen zählen in der Summe doppelt)
    shapes = list(originals.values())
    expected = shapes[0].fuse(shapes[1:]).Volume - removed_volume
    total = sum(shape.Volume for shape in parts.values()) - allowed_volume
    if abs(total - expected) > 1e-3:
        errors.append(f"Volumen: Summe der Teile {total:.3f} mm³, alle Teile vereinigt {expected:.3f} mm³")

    # 4. Jede Verbindung hat Finger: Die vollen Platten überlappen sich
    for a, b, _ in JOINTS:
        if originals[a].common(originals[b]).Volume < VOLUME_TOL:
            errors.append(f"{short_name(a)} und {short_name(b)} berühren sich nicht")

    # 5. Die flache Kontur für den Laser entspricht dem Teil: flach, Fläche × Dicke = Volumen
    for key, shape in parts.items():
        face = flatten(shape)
        if face.BoundBox.ZLength > 1e-6 or abs(face.Area * T - shape.Volume) > 1e-3:
            errors.append(f"{short_name(key)}: flache Kontur passt nicht zum Teil")
    return errors, allowed


def compare_with_reference(parts: dict) -> list:
    """Vergleicht die Lage (Bounding Box) jedes Teils mit dem bestehenden Modell
    (tests/reference.json). Gibt Fehlermeldungen zurück; Volumen und Flächen unterscheiden sich
    wegen der anderen Fingereinteilung und werden nur angezeigt."""
    with open(REFERENCE_FILE, encoding="utf-8") as f:
        reference = json.load(f)["parts"]
    errors = []
    print("\nVergleich mit dem bestehenden Modell (tests/reference.json)")
    for key, shape in parts.items():
        ref = reference[NAMES[key]]
        bb = shape.BoundBox
        box = [bb.XMin, bb.YMin, bb.ZMin, bb.XMax, bb.YMax, bb.ZMax]
        deviation = max(abs(a - b) for a, b in zip(box, ref["bound_box"]))
        status = "OK    " if deviation <= BOUND_BOX_TOL else "FEHLER"
        print(f"  {status}  {short_name(key):<42} Lage {deviation:.4f} mm, "
              f"Volumen {shape.Volume - ref['volume']:+9.1f} mm³ gegenüber bisher")
        if deviation > BOUND_BOX_TOL:
            errors.append(f"{short_name(key)}: Lage weicht {deviation:.3f} mm vom bestehenden Modell ab")
    return errors


def save(parts: dict) -> None:
    """Speichert die Teile in output/prototype/prototype.FCStd, ein Ordner pro Baugruppe."""
    doc = App.newDocument("Prototype")
    doc.Label = "Prototyp Schublade"
    folders = {}
    for key, shape in parts.items():
        group = GROUP_OF[key]
        if group not in folders:
            folders[group] = doc.addObject("App::DocumentObjectGroup", group)
            folders[group].Label = GROUPS[group]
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
    print(f"Prototyp Schublade: {len(PLATES)} Platten, {len(OTHER_PARTS)} weitere Teile, "
          f"{len(CUTOUTS)} Ausschnitte, {len(JOINTS)} Verbindungen, Material {T} mm")

    originals = make_parts()
    parts = join_all(originals, JOINTS)

    print("\nVerbindungen (Einteilung der vollen Kante; nachgemessen: Finger, die jede Platte behält)")
    for a, b, finger_width in JOINTS:
        full_overlap = originals[a].common(originals[b])
        bb = full_overlap.BoundBox
        length = max(bb.XLength, bb.YLength, bb.ZLength)
        lengths = finger_layout(length, finger_width)
        print(f"  {short_name(a)} × {short_name(b)}: {length:.1f} mm = {len(lengths) - 2} × {finger_width} mm "
              f"+ 2 Endstücke à {lengths[0]:.2f} mm")
        for key in (a, b):
            print(f"      {short_name(key):<42} {describe_fingers(measure_fingers(parts[key], full_overlap))}")

    removed_volume = 0.0
    if with_pattern:
        # Erst nach den Verbindungen: Jede Operation an einer Platte mit 870 Löchern dauert länger.
        pattern_start = time.perf_counter()
        holes = pattern_holes()
        panel = parts["outer_panel"]
        parts["outer_panel"] = panel.cut(through_front(holes, -1, T + 1))
        removed_volume = panel.Volume - parts["outer_panel"].Volume
        print(f"\nMuster: {PATTERN_COLUMNS} × {PATTERN_ROWS} Elemente, {len(holes.Faces)} Löcher, "
              f"{holes.Area:.1f} mm², aus der Vorderseite geschnitten in {time.perf_counter() - pattern_start:.1f} s")
        if abs(removed_volume - holes.Area * T) > 1e-3:
            print(f"  FEHLER  Muster: {removed_volume:.3f} mm³ entfernt, erwartet {holes.Area * T:.3f} mm³")
            return 1

    print("\nTeile")
    for key, shape in parts.items():
        bb = shape.BoundBox
        print(f"  {short_name(key):<42} {bb.XLength:6.1f} × {bb.YLength:5.1f} × {bb.ZLength:4.1f} mm, "
              f"{shape.Volume:9.1f} mm³, {len(shape.Faces):3d} Flächen")

    errors, allowed = check(originals, parts, removed_volume)
    errors += compare_with_reference(parts)
    print("\nPrüfung")
    for error in errors:
        print(f"  FEHLER  {error}")
    for note in allowed:
        print(f"  ERLAUBT {note}")
    if not errors:
        print("  OK      gültige Körper, keine Überlappungen, kein Material verloren, Lage wie bisher")

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    save(parts)
    flat = {key: flatten(shape) for key, shape in parts.items()}
    files = export_flat(flat, OUTPUT_DIR, {key: key for key in parts})
    print(f"\nGespeichert: {os.path.relpath(FCSTD_FILE, PROJECT_DIR)}")
    print(f"Exportiert:  {len(files)} Dateien in {os.path.relpath(OUTPUT_DIR, PROJECT_DIR)}")
    for key, face in flat.items():
        bb = face.BoundBox
        print(f"  {key + '.dxf/.svg':<22} {bb.XLength:6.1f} × {bb.YLength:5.1f} mm, {len(face.Edges)} Kanten")

    print(f"\nDauer: {time.perf_counter() - start:.1f} s")
    return 1 if errors else 0


# freecadcmd führt das Skript nicht als "__main__" aus, sondern unter seinem Dateinamen
if __name__ in ("__main__", os.path.splitext(os.path.basename(__file__))[0]):
    sys.exit(main(sys.argv[1:]))
