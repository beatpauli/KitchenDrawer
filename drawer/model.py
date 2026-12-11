"""Welche Teile zum Modell gehören und wie sie erzeugt werden.

Die Teileliste wird von scripts/main.py (Anzeige) und scripts/check.py (Prüfung) gemeinsam genutzt,
damit beide garantiert dasselbe Modell verwenden. Siehe docs/PRUEFUNG.md.
"""
from dataclasses import dataclass

import Part

from . import body, cutlery_tray, front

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
    #     Baugruppe        Python-Klasse                Index Bauteilname
    PartSpec(DRAWER,       body.BasePlate,              None, "Schubladenkörper Grundplatte"),
    PartSpec(DRAWER,       front.OuterPanel,            None, "Front Vorderseite"),
    PartSpec(DRAWER,       front.InnerPanel,            None, "Front Rückseite"),
    PartSpec(DRAWER,       front.LeftEnd,               None, "Front Stirnseite links"),
    PartSpec(DRAWER,       front.RightEnd,              None, "Front Stirnseite rechts"),
    PartSpec(DRAWER,       front.Cover,                 None, "Front Deckel"),
    PartSpec(DRAWER,       body.RightSideWall,          None, "Schubladenkörper rechte Seitenwand"),
    PartSpec(DRAWER,       body.LeftSideWall,           None, "Schubladenkörper linke Seitenwand"),
    PartSpec(DRAWER,       body.PartitionWall,          None, "Schubladenkörper Trennwand"),
    PartSpec(DRAWER,       body.RightExtensionLeftWall, None, "Schubladenkörper linke Seitenwand der rechten Verlängerung"),
    PartSpec(DRAWER,       body.CenterBackWall,         None, "Schubladenkörper mittlere Rückseite"),
    PartSpec(DRAWER,       body.LeftBackWall,           None, "Schubladenkörper linke Rückseite"),
    PartSpec(DRAWER,       body.RightBackWall,          None, "Schubladenkörper rechte Rückseite"),
    PartSpec(DRAWER,       front.PushButton,            None, "Drücker"),
    PartSpec(CUTLERY_TRAY, cutlery_tray.BasePlate,      None, "Besteckträger Grundplatte"),
    PartSpec(CUTLERY_TRAY, cutlery_tray.RightWall,      None, "Besteckträger rechte Seitenwand"),
    PartSpec(CUTLERY_TRAY, cutlery_tray.LeftWall,       None, "Besteckträger linke Seitenwand"),
    PartSpec(CUTLERY_TRAY, cutlery_tray.FrontWall,      None, "Besteckträger vordere Seitenwand"),
    PartSpec(CUTLERY_TRAY, cutlery_tray.Divider,        0,    "Besteckträger Unterteiler 1"),
    PartSpec(CUTLERY_TRAY, cutlery_tray.Divider,        1,    "Besteckträger Unterteiler 2"),
    PartSpec(CUTLERY_TRAY, cutlery_tray.Divider,        2,    "Besteckträger Unterteiler 3"),
    PartSpec(CUTLERY_TRAY, cutlery_tray.BackWall,       None, "Besteckträger hintere Seitenwand"),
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
