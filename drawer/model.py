"""Welche Teile zum Modell gehören und wie sie erzeugt werden.

Die Teileliste wird von scripts/main.py (Anzeige) und scripts/check.py (Prüfung) gemeinsam genutzt,
damit beide garantiert dasselbe Modell verwenden. Siehe docs/PRUEFUNG.md.
"""
from dataclasses import dataclass

import Part

from .body_center_rear import BodyCenterRear
from .body_left_rear import BodyLeftRear
from .body_left_sidewall import BodyLeftSidewall
from .body_left_sidewall_right_extension import BodyLeftSidewallRightExtension
from .body_partition_wall import BodyPartitionWall
from .body_right_rear import BodyRightRear
from .body_right_sidewall import BodyRightSidewall
from .cutlery_tray_back_sidewall import CutleryTrayBackSidewall
from .cutlery_tray_base_plate import CutleryTrayBasePlate
from .cutlery_tray_divider import CutleryTrayDivider
from .cutlery_tray_front_sidewall import CutleryTrayFrontSidewall
from .cutlery_tray_left_sidewall import CutleryTrayLeftSidewall
from .cutlery_tray_right_sidewall import CutleryTrayRightSidewall
from .drawer_body import DrawerBody
from .front import Front
from .front_cover import FrontCover
from .front_left_face import FrontLeftFace
from .front_rear import FrontRear
from .front_right_face import FrontRightFace
from .pushbuttom import Pushbutton

# Gruppen
DRAWER = "drawer"              # Schubladenkörper, Front und Drücker (wird in main.py angezeigt)
CUTLERY_TRAY = "cutlery_tray"  # Besteckeinsatz
ALL_GROUPS = (DRAWER, CUTLERY_TRAY)

# Name der Baugruppe in FreeCAD (Ordner im Baum)
GROUP_NAMES = {
    # Baugruppe   Name in FreeCAD
    DRAWER:       "Schublade",
    CUTLERY_TRAY: "Besteckeinsatz",
}


@dataclass(frozen=True)
class PartSpec:
    """Ein Teil des Modells."""
    group: str          # Baugruppe, z. B. DRAWER oder CUTLERY_TRAY
    cls: type           # Python-Klasse, die das Teil zeichnet und positioniert (Unterklasse von Workpiece)
    index: int | None   # nur bei mehrfach vorhandenen Teilen: welches (Unterteiler: 0, 1, 2), sonst None
    part_name: str      # Bauteilname in FreeCAD, zugleich Schlüssel in tests/reference.json


PARTS = (
    #     Baugruppe        Python-Klasse                   Index Bauteilname
    PartSpec(DRAWER,       DrawerBody,                     None, "Schubladenkörper Grundplatte"),
    PartSpec(DRAWER,       Front,                          None, "Front Vorderseite"),
    PartSpec(DRAWER,       FrontRear,                      None, "Front Rückseite"),
    PartSpec(DRAWER,       FrontLeftFace,                  None, "Front Stirnseite links"),
    PartSpec(DRAWER,       FrontRightFace,                 None, "Front Stirnseite rechts"),
    PartSpec(DRAWER,       FrontCover,                     None, "Front Deckel"),
    PartSpec(DRAWER,       BodyRightSidewall,              None, "Schubladenkörper Rechte Seitenwand"),
    PartSpec(DRAWER,       BodyLeftSidewall,               None, "Schubladenkörper Linke Seitenwand"),
    PartSpec(DRAWER,       BodyPartitionWall,              None, "Schubladenkörper Trennwand"),
    PartSpec(DRAWER,       BodyLeftSidewallRightExtension, None, "Schubladenkörper Linke Seitenwand Der Rechten Verlängerung"),
    PartSpec(DRAWER,       BodyCenterRear,                 None, "Schubladenkörper Mittlere Rückseite"),
    PartSpec(DRAWER,       BodyLeftRear,                   None, "Schubladenkörper Linke Rückseite"),
    PartSpec(DRAWER,       BodyRightRear,                  None, "Schubladenkörper Rechte Rückseite"),
    PartSpec(DRAWER,       Pushbutton,                     None, "Drücker"),
    PartSpec(CUTLERY_TRAY, CutleryTrayBasePlate,           None, "Besteckträger Grundplatte"),
    PartSpec(CUTLERY_TRAY, CutleryTrayRightSidewall,       None, "Besteckträger Rechte Seitenwand"),
    PartSpec(CUTLERY_TRAY, CutleryTrayLeftSidewall,        None, "Besteckträger Linke Seitenwand"),
    PartSpec(CUTLERY_TRAY, CutleryTrayFrontSidewall,       None, "Besteckträger Vordere Seitenwand"),
    PartSpec(CUTLERY_TRAY, CutleryTrayDivider,             0,    "Besteckträger Unterteiler 1"),
    PartSpec(CUTLERY_TRAY, CutleryTrayDivider,             1,    "Besteckträger Unterteiler 2"),
    PartSpec(CUTLERY_TRAY, CutleryTrayDivider,             2,    "Besteckträger Unterteiler 3"),
    PartSpec(CUTLERY_TRAY, CutleryTrayBackSidewall,        None, "Besteckträger Hintere Seitenwand"),
)


def build_part(spec: PartSpec) -> Part.Shape:
    """Erzeugt ein Teil an seiner Endposition: zeichnen, extrudieren, positionieren."""
    if spec.index is None:
        workpiece = spec.cls(spec.part_name)
    else:
        workpiece = spec.cls(spec.part_name, spec.index)
    workpiece.draw()
    shape = workpiece.extrude(workpiece.shapes.get(workpiece.name))
    shape.Placement = shape.Placement.multiply(workpiece.move_to_final_position())
    return shape


def build_parts(groups=(DRAWER,)) -> list:
    """Erzeugt alle Teile der angegebenen Gruppen. Gibt eine Liste von (group, part_name, shape) zurück."""
    return [(spec.group, spec.part_name, build_part(spec)) for spec in PARTS if spec.group in groups]
