"""Das Modell: welche Teile zur Schublade gehören, wie sie verbunden sind und wie sie entstehen.

Platten als Quader an der Endposition (PLATES), Ausschnitte abziehen (CUTOUTS), Finger aus den
Überlappungen (JOINTS, drawer/joints.py), auf Wunsch das Muster aus der Vorderseite schneiden.
Genutzt von scripts/main.py (Anzeige), scripts/check.py (Prüfung), scripts/export.py (Laserdateien)
und scripts/pattern_steps.py (Bilder für docs/MUSTER.md), damit alle dasselbe Modell verwenden.
Hergeleitet im Prototyp, siehe docs/VORSCHLAEGE.md, Abschnitt „Prototyp“.

Koordinaten: x links → rechts, y vorne → hinten, z unten → oben; Nullpunkt = vordere untere linke
Ecke der Front.
"""
from dataclasses import dataclass

import FreeCAD as App
import Part

from .front import HandleRecess, PushButton, PushButtonCutout
from .front_pattern import FrontPattern
from .joints import join_all
from .workpiece import Workpiece

# ---- Masse (aus workpiece.py) ----------------------------------------------------------------------
T = Workpiece.MATERIALDICKE
H = Workpiece.SCHUBLADE_HOEHE
WIDE = Workpiece.FINGER_BREITE_BREIT       # 12 mm: lange Kanten
NARROW = Workpiece.FINGER_BREITE_SCHMAL    # 6 mm: senkrechte Kanten der Stirnseiten (98 mm)
SHORT = 3                                 # 3 mm: 15-mm-Kanten der Stirnseiten (Grundplatte, Deckel)
OVER = Workpiece.FINGER_UEBERSTAND        # 0,2 mm: Finger stehen über die andere Platte vor
FLUSH = 0                                 # kein Überstand (Finger enden bündig)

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

# Drücker: Schlitz in der Vorderseite und Loch für den Stössel sind in Breite und Höhe um dieses
# Spiel grösser als der Drücker (je zur Hälfte auf beiden Seiten).
PUSH_BUTTON_PLAY = 0.1
X_TRAY_LEFT = X_PARTITION + PLAY                                     # 182,15
X_TRAY_RIGHT = X_TRAY_LEFT + Workpiece.BESTECKEINSATZ_BREITE         # 427,15
Y_TRAY_FRONT = Y_FRONT + PLAY                                        # 16
Y_TRAY_BACK = Y_TRAY_FRONT + Workpiece.BESTECKEINSATZ_TIEFE          # 276
Z_TRAY = H - Workpiece.BESTECKEINSATZ_HOEHE                          # 40: Unterkante
HOOK_HEIGHT = Workpiece.BESTECKEINSATZ_EINRASTER                     # 6: Höhe der Nasen
HOOK_WIDTH = T + PLAY                                                # 4: Nase reicht über die Wand
DIVIDERS = [Y_TRAY_FRONT + pos for pos in Workpiece.BESTECKEINSATZ_POS_TRENNWAND]  # 74, 146,5, 219

# ---- Baugruppen ------------------------------------------------------------------------------------
BODY = "body"
FRONT = "front"
CUTLERY_TRAY = "cutlery_tray"
ALL_GROUPS = (BODY, FRONT, CUTLERY_TRAY)

GROUP_NAMES = {
    # Baugruppe   Name in FreeCAD (Ordner im Baum)
    BODY:         "Schubladenkörper",
    FRONT:        "Front",
    CUTLERY_TRAY: "Besteckeinsatz",
}

# ---- Platten ---------------------------------------------------------------------------------------
# Platten als Quader an der Endposition, je von (x, y, z) bis (x, y, z). Eine Platte aus mehreren
# Quadern wird zu einem Körper vereinigt (Grundplatte: Streifen unter der Front, linke
# Verlängerung, Mittelteil, rechte Verlängerung). Die Wände beginnen bei y = 12 und greifen in die
# Rückseite der Front.
PLATES = {
    # Schlüssel     Baugruppe     Bauteilname                                                    Quader: von (x, y, z), bis (x, y, z)
    "base_plate":  (BODY,         "Schubladenkörper Grundplatte",                               [((0,               0,            0), (X_FRONT,     Y_FRONT,  T)),
                                                                                                 ((X_LEFT,          Y_FRONT,      0), (X_PARTITION, Y_BACK,   T)),
                                                                                                 ((X_PARTITION,     Y_FRONT,      0), (X_EXTENSION, Y_MIDDLE, T)),
                                                                                                 ((X_EXTENSION,     Y_FRONT,      0), (X_RIGHT,     Y_BACK,   T))]),
    "left_side":   (BODY,         "Schubladenkörper linke Seitenwand",                          [((X_LEFT,          Y_FRONT - T,  0), (X_LEFT + T,  Y_BACK,   H))]),
    "right_side":  (BODY,         "Schubladenkörper rechte Seitenwand",                         [((X_RIGHT - T,     Y_FRONT - T,  0), (X_RIGHT,     Y_BACK,   H))]),
    "partition":   (BODY,         "Schubladenkörper Trennwand",                                 [((X_PARTITION - T, Y_FRONT - T,  0), (X_PARTITION, Y_BACK,   H))]),
    "extension":   (BODY,         "Schubladenkörper linke Seitenwand der rechten Verlängerung", [((X_EXTENSION,     Y_MIDDLE - T, 0), (X_EXTENSION + T, Y_BACK, H))]),
    "center_back": (BODY,         "Schubladenkörper mittlere Rückseite",                        [((X_PARTITION - T, Y_MIDDLE - T, 0), (X_RIGHT,     Y_MIDDLE, H))]),
    "left_back":   (BODY,         "Schubladenkörper linke Rückseite",                           [((X_LEFT,          Y_BACK - T,   0), (X_PARTITION, Y_BACK,   H))]),
    "right_back":  (BODY,         "Schubladenkörper rechte Rückseite",                          [((X_EXTENSION,     Y_BACK - T,   0), (X_RIGHT,     Y_BACK,   H))]),
    "outer_panel": (FRONT,        "Front Vorderseite",                                          [((0,               0,            0), (X_FRONT,     T,        Z_FRONT))]),
    "inner_panel": (FRONT,        "Front Rückseite",                                            [((0,               Y_FRONT - T,  0), (X_FRONT,     Y_FRONT,  Z_FRONT))]),
    "left_end":    (FRONT,        "Front Stirnseite links",                                     [((0,               0,            0), (T,           Y_FRONT,  Z_FRONT))]),
    "right_end":   (FRONT,        "Front Stirnseite rechts",                                    [((X_FRONT - T,     0,            0), (X_FRONT,     Y_FRONT,  Z_FRONT))]),
    "cover":       (FRONT,        "Front Deckel",                                               [((0,               0,  Z_FRONT - T), (X_FRONT,     Y_FRONT,  Z_FRONT))]),
    "tray_base":   (CUTLERY_TRAY, "Besteckträger Grundplatte",                                  [((X_TRAY_LEFT,     Y_TRAY_FRONT,     Z_TRAY), (X_TRAY_RIGHT,     Y_TRAY_BACK,      Z_TRAY + T))]),
    "tray_left":   (CUTLERY_TRAY, "Besteckträger linke Seitenwand",                             [((X_TRAY_LEFT,     Y_TRAY_FRONT,     Z_TRAY), (X_TRAY_LEFT + T,  Y_TRAY_BACK,      H))]),
    "tray_right":  (CUTLERY_TRAY, "Besteckträger rechte Seitenwand",                            [((X_TRAY_RIGHT - T, Y_TRAY_FRONT,    Z_TRAY), (X_TRAY_RIGHT,     Y_TRAY_BACK,      H))]),
    "tray_front":  (CUTLERY_TRAY, "Besteckträger vordere Seitenwand",                           [((X_TRAY_LEFT,     Y_TRAY_FRONT,     Z_TRAY), (X_TRAY_RIGHT,     Y_TRAY_FRONT + T, H)),
                                                                                                 ((X_TRAY_LEFT - HOOK_WIDTH, Y_TRAY_FRONT, H - HOOK_HEIGHT), (X_TRAY_LEFT, Y_TRAY_FRONT + T, H)),
                                                                                                 ((X_TRAY_RIGHT,    Y_TRAY_FRONT,     H - HOOK_HEIGHT), (X_TRAY_RIGHT + HOOK_WIDTH, Y_TRAY_FRONT + T, H))]),
    "tray_back":   (CUTLERY_TRAY, "Besteckträger hintere Seitenwand",                           [((X_TRAY_LEFT,     Y_TRAY_BACK - T,  Z_TRAY), (X_TRAY_RIGHT,     Y_TRAY_BACK,      H)),
                                                                                                 ((X_TRAY_LEFT - HOOK_WIDTH, Y_TRAY_BACK - T, H - HOOK_HEIGHT), (X_TRAY_LEFT, Y_TRAY_BACK, H)),
                                                                                                 ((X_TRAY_RIGHT,    Y_TRAY_BACK - T,  H - HOOK_HEIGHT), (X_TRAY_RIGHT + HOOK_WIDTH, Y_TRAY_BACK, H))]),
} | {
    f"divider_{i}": (CUTLERY_TRAY, f"Besteckträger Unterteiler {i}",                            [((X_TRAY_LEFT,     y,                Z_TRAY), (X_TRAY_RIGHT,     y + T,            H))])
    for i, y in enumerate(DIVIDERS, start=1)
}

# Teile, die nicht aus Quadern bestehen, sondern aus dem bestehenden Code kommen
OTHER_PARTS = {
    # Schlüssel      Baugruppe Bauteilname Klasse
    "push_button":  (FRONT,    "Drücker",  PushButton),
}

NAMES = {key: name for key, (_, name, *_) in (PLATES | OTHER_PARTS).items()}
GROUP_OF = {key: group for key, (group, *_) in (PLATES | OTHER_PARTS).items()}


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
    """Griffmulde: Langloch 112 × 26 mm (Kontur aus der Klasse front.HandleRecess)."""
    face = HandleRecess("Griffmulde").draw_handle_shape(HandleRecess.AUSSPARUNG_BREITE, HandleRecess.AUSSPARUNG_HOEHE)
    face.translate(App.Vector(Workpiece.GRIFF_X_POS, Workpiece.GRIFF_Y_POS, 0))
    return through_front(face, y_from, y_to)


def push_button_slot(y_from: float, y_to: float) -> Part.Shape:
    """Schlitz für den Drücker in der Vorderseite: so breit wie der Drücker, so hoch wie das Material,
    beides plus PUSH_BUTTON_PLAY."""
    width, height = PushButton.DRUECKER_BREITE + PUSH_BUTTON_PLAY, T + PUSH_BUTTON_PLAY
    face = Part.makePlane(width, height, App.Vector(Workpiece.DRUECKER_X_POS - width / 2, Workpiece.DRUECKER_Y_POS - height / 2, 0))
    return through_front(face, y_from, y_to)


def push_button_inner_cutout(y_from: float, y_to: float) -> Part.Shape:
    """Aussparung in der Rückseite: Loch für den Stössel. Die Schraubenlöcher daneben erzeugt
    push_button_screw_holes()."""
    width, height = PushButton.STOESSEL_BREITE + PUSH_BUTTON_PLAY, T + PUSH_BUTTON_PLAY
    x, y = Workpiece.DRUECKER_X_POS, Workpiece.DRUECKER_Y_POS
    face = Part.makePlane(width, height, App.Vector(x - width / 2, y - height / 2, 0))
    return through_front(face, y_from, y_to)


def push_button_screw_holes(y_from: float, y_to: float) -> Part.Shape:
    """Zwei Schraubenlöcher Ø 4,5 mm links und rechts vom Stössel, 22 mm auseinander.

    Daran wird innen der Verschluss (PushLock, docs/Besteckschublade_PushLock.svg) mit M4
    festgeschraubt. Er ist 31 mm breit; damit er nicht an die linke Seitenwand stösst (innen bei
    x = 25,85 mm), sitzt der Drücker bei x = 43 mm (Workpiece.DRUECKER_X_POS).
    """
    radius = PushButton.DURCHMESSER_SCHRAUBENLOCH / 2
    x, y = Workpiece.DRUECKER_X_POS, Workpiece.DRUECKER_Y_POS
    offset = PushButton.ABSTAND_SCHRAUBENLÖCHER / 2
    circles = [Part.Face(Part.Wire(Part.makeCircle(radius, App.Vector(x + dx, y, 0)))) for dx in (-offset, offset)]
    return Part.makeCompound([through_front(face, y_from, y_to) for face in circles])


# Ausschnitte, die vor dem Verbinden aus den Platten geschnitten werden. Die Körper ragen 1 mm über
# die Platte hinaus, damit keine hauchdünnen Reste an den Oberflächen stehen bleiben.
CUTOUTS = (
    # Platte         Ausschnitt                     Körper
    ("outer_panel",  "Griffmulde",                  handle_recess(-1, T + 1)),
    ("inner_panel",  "Griffmulde",                  handle_recess(Y_FRONT - T - 1, Y_FRONT + 1)),
    ("outer_panel",  "Schlitz für den Drücker",     push_button_slot(-1, T + 1)),
    ("inner_panel",  "Aussparung für den Drücker",  push_button_inner_cutout(Y_FRONT - T - 1, Y_FRONT + 1)),
    ("inner_panel",  "Schraubenlöcher",             push_button_screw_holes(Y_FRONT - T - 1, Y_FRONT + 1)),
) + tuple(
    # Aussparungen oben in Trennwand und rechter Seitenwand, in denen die Nasen des Besteckeinsatzes
    # hängen: so breit wie die Wand des Besteckeinsatzes plus Spiel auf beiden Seiten.
    (wall, f"Aussparung für die {side} Nase", make_box((x - T - 1, y - PLAY, H - HOOK_HEIGHT), (x + 1, y + T + PLAY, H + 1)))
    for wall, x in (("partition", X_PARTITION), ("right_side", X_RIGHT))
    for side, y in (("vordere", Y_TRAY_FRONT), ("hintere", Y_TRAY_BACK - T))
)

# ---- Muster auf der Vorderseite --------------------------------------------------------------------
PATTERN_COLUMNS, PATTERN_ROWS = 15, 3   # Elemente nebeneinander und übereinander (wie im bestehenden Code)


def pattern_holes() -> Part.Shape:
    """Löcher des Musters auf der Vorderseite, flach in der xy-Ebene (x = Breite, y = Höhe der Front).

    Das Muster selbst steht in drawer/front_pattern.py (FrontPattern). Hier wird nur festgelegt, wo
    es liegt und wo es Platz lassen muss:
    - Das Muster liegt mittig auf der Front: linke untere Ecke aussen an der Randlinie bei
      ((454 − 445) / 2, (98 − 91) / 2) = (4,5, 3,5) mm, wie im bestehenden Code.
    - Um Griffmulde und Drücker bleibt ein Rand frei. Die Umrisse dafür kommen aus den bestehenden
      Klassen. Der Umriss um den Drücker ist dort nicht zentriert (Fehler Nr. 8 in
      docs/REVIEW.md): Er beginnt beim Mittelpunkt des Schlitzes statt um ihn herum. Er wird
      deshalb um die Hälfte seines geraden Stücks nach links verschoben.
    """
    pattern = FrontPattern(PATTERN_COLUMNS, PATTERN_ROWS)
    width, height = pattern.outer_size()
    return pattern.holes((X_FRONT - width) / 2, (Z_FRONT - height) / 2, pattern_keep_free())


def pattern_keep_free() -> tuple:
    """Umrisse um Griffmulde und Drücker, in denen das Muster keine Löcher hat (siehe pattern_holes)."""
    handle = HandleRecess("Griffmulde")
    handle.draw()
    handle_outline = handle.shapes["outline"]
    handle_outline.Placement = handle_outline.Placement.multiply(handle.move(Workpiece.GRIFF_X_POS, Workpiece.GRIFF_Y_POS, 0))
    button = PushButtonCutout("Drückeraussparung")
    button.draw()
    button_outline = button.shapes["outline"]                   # Langloch 19 × 9 mm, zentriert
    button_outline.Placement = button_outline.Placement.multiply(
        button.move(Workpiece.DRUECKER_X_POS, Workpiece.DRUECKER_Y_POS, 0))
    return handle_outline, button_outline


# ---- Verbindungen ----------------------------------------------------------------------------------
# In der Reihenfolge, in der sie zugeschnitten werden. Die erste Platte hat an beiden Enden einen
# Finger. Wo eine Wand mitten auf einer Platte steht (T-Verbindung), werden die Finger der Wand zu
# Zapfen und die der Platte zu Schlitzen. Bei einem T-Stoss steht die durchgehende Platte an erster
# Stelle: Sie behält dann den Würfel, der auch in einer dritten Platte liegt, statt dass ihr Finger
# dort in ein 1-mm-Stück zerfällt.
# Front: Vorder- und Rückseite haben an allen Kanten die Endfinger, die Stirnseiten an ihren kurzen
# Kanten (gegen Grundplatte und Deckel), der Deckel nirgends.
# Überstand: Die Finger jeder Platte stehen OVER über die Aussenfläche der anderen Platte vor
# (Skizze docs/Besteckschublade_Fingerüberstand.svg). Bündig (FLUSH) bleiben die Verbindungen, deren
# Finger in einen Hohlraum oder ein Fach vorstehen würden: die Wände in der Rückseite der Front und
# die mittlere Rückseite an Trennwand und Verlängerung.
JOINTS = (
    # Platte a       Platte b       Fingerbreite  Überstand
    ("base_plate",   "left_side",   WIDE,         OVER),
    ("base_plate",   "right_side",  WIDE,         OVER),
    ("base_plate",   "partition",   WIDE,         OVER),
    ("base_plate",   "extension",   WIDE,         OVER),
    ("base_plate",   "center_back", WIDE,         OVER),
    ("base_plate",   "left_back",   WIDE,         OVER),
    ("base_plate",   "right_back",  WIDE,         OVER),
    ("left_back",    "left_side",   WIDE,         OVER),
    ("left_back",    "partition",   WIDE,         OVER),
    ("partition",    "center_back", WIDE,         FLUSH),  # T-Stoss: durchgehende Wand zuerst
    ("center_back",  "extension",   WIDE,         FLUSH),
    ("right_side",   "center_back", WIDE,         OVER),  # T-Stoss: durchgehende Wand zuerst
    ("right_back",   "extension",   WIDE,         OVER),
    ("right_back",   "right_side",  WIDE,         OVER),
    ("outer_panel",  "base_plate",  WIDE,         OVER),
    ("inner_panel",  "base_plate",  WIDE,         OVER),
    ("left_end",     "base_plate",  SHORT,        OVER),
    ("right_end",    "base_plate",  SHORT,        OVER),
    ("outer_panel",  "cover",       WIDE,         OVER),
    ("inner_panel",  "cover",       WIDE,         OVER),
    ("left_end",     "cover",       SHORT,        OVER),
    ("right_end",    "cover",       SHORT,        OVER),
    ("outer_panel",  "left_end",    NARROW,       OVER),
    ("outer_panel",  "right_end",   NARROW,       OVER),
    ("inner_panel",  "left_end",    NARROW,       OVER),
    ("inner_panel",  "right_end",   NARROW,       OVER),
    ("inner_panel",  "left_side",   WIDE,         FLUSH),  # T-Stoss: Wände greifen in die Rückseite der Front
    ("inner_panel",  "partition",   WIDE,         FLUSH),
    ("inner_panel",  "right_side",  WIDE,         FLUSH),
    # Besteckeinsatz: an der Grundplatte (Länge und Breite) 12 mm, an den 45 mm hohen Kanten 6 mm;
    # Grundplatte und Seitenwände laufen durch
    ("tray_base",    "tray_front",  WIDE,         OVER),
    ("tray_base",    "tray_back",   WIDE,         OVER),
    ("tray_base",    "tray_left",   WIDE,         OVER),
    ("tray_base",    "tray_right",  WIDE,         OVER),
    ("tray_base",    "divider_1",   WIDE,         OVER),  # T-Stoss: Unterteiler stehen auf der Grundplatte
    ("tray_base",    "divider_2",   WIDE,         OVER),
    ("tray_base",    "divider_3",   WIDE,         OVER),
    ("tray_front",   "tray_left",   NARROW,       OVER),
    ("tray_front",   "tray_right",  NARROW,       OVER),
    ("tray_back",    "tray_left",   NARROW,       OVER),
    ("tray_back",    "tray_right",  NARROW,       OVER),
    ("tray_left",    "divider_1",   NARROW,       OVER),  # T-Stoss: Unterteiler greifen durch die Seitenwände
    ("tray_right",   "divider_1",   NARROW,       OVER),
    ("tray_left",    "divider_2",   NARROW,       OVER),
    ("tray_right",   "divider_2",   NARROW,       OVER),
    ("tray_left",    "divider_3",   NARROW,       OVER),
    ("tray_right",   "divider_3",   NARROW,       OVER),
)


# ---- Erzeugen --------------------------------------------------------------------------------------
@dataclass
class Model:
    """Ergebnis von build_model()."""
    blanks: dict           # Teile vor dem Verbinden (mit Ausschnitten, ohne Finger), für die Prüfung
    parts: dict            # fertige Teile
    pattern_volume: float  # mit dem Muster aus der Vorderseite geschnittenes Volumen (0 ohne Muster)
    pattern_holes: int     # Anzahl Löcher des Musters (0 ohne Muster)
    overhang_volume: float # durch den Überstand der Finger hinzugekommenes Volumen


def make_blanks() -> dict:
    """Erzeugt alle Teile ohne Finger: Platten aus ihren Quadern, mit Ausschnitten; dazu die
    übrigen Teile aus dem bestehenden Code."""
    blanks = {}
    for key, (_, _, boxes) in PLATES.items():
        shapes = [make_box(low, high) for low, high in boxes]
        shape = shapes[0] if len(shapes) == 1 else shapes[0].fuse(shapes[1:]).removeSplitter()
        blanks[key] = Part.Solid(shape.Solids[0]) if len(shape.Solids) == 1 else shape
    for key, _, tool in CUTOUTS:
        blanks[key] = blanks[key].cut(tool).removeSplitter()
    for key, (_, name, cls) in OTHER_PARTS.items():
        workpiece = cls(name)
        workpiece.draw()
        shape = workpiece.extrude(workpiece.shapes.get(workpiece.name))
        shape.Placement = shape.Placement.multiply(workpiece.move_to_final_position())
        blanks[key] = shape
    return blanks


def build_model(pattern: bool = False) -> Model:
    """Erzeugt alle Teile mit Fingern; mit pattern=True zusätzlich das Muster in der Vorderseite.
    Das Muster wird erst nach den Verbindungen geschnitten: Jede Operation an einer Platte mit 870
    Löchern dauert deutlich länger."""
    blanks = make_blanks()
    parts, overhang_volume = join_all(blanks, JOINTS)
    pattern_volume, hole_count = 0.0, 0
    if pattern:
        holes = pattern_holes()
        panel = parts["outer_panel"]
        parts["outer_panel"] = panel.cut(through_front(holes, -1, T + 1))
        pattern_volume = panel.Volume - parts["outer_panel"].Volume
        hole_count = len(holes.Faces)
        if abs(pattern_volume - holes.Area * T) > 1e-3:
            raise RuntimeError(f"Muster: {pattern_volume:.3f} mm³ entfernt, erwartet {holes.Area * T:.3f} mm³ "
                               "(Löcher schneiden in andere Ausschnitte)")
    return Model(blanks, parts, pattern_volume, hole_count, overhang_volume)


def build_parts(groups=ALL_GROUPS, pattern: bool = False) -> list:
    """Erzeugt das Modell und gibt die Teile der angegebenen Baugruppen als Liste von
    (group, part_name, shape) zurück (für scripts/main.py)."""
    parts = build_model(pattern).parts
    return [(GROUP_OF[key], NAMES[key], shape) for key, shape in parts.items() if GROUP_OF[key] in groups]
