import os
import sys

import FreeCAD as App
import FreeCADGui
from PySide.QtWidgets import QApplication  # FreeCAD-Wrapper: PySide2 (FreeCAD 0.21) bzw. PySide6 (ab 1.0)

# Workaround FreeCAD-Issue #33882: Das python.exe von FreeCAD 26.3 findet die Qt-Plattform-Plugins nicht.
# setdefault ist gewollt: Ist QT_PLUGIN_PATH schon gesetzt, bleibt diese Einstellung bestehen.
_qt_plugins = os.path.join(App.getHomePath(), "lib", "qt6", "plugins")
if os.path.isdir(_qt_plugins):
    os.environ.setdefault("QT_PLUGIN_PATH", _qt_plugins)

# Projektordner in den Suchpfad, damit das Paket 'drawer' gefunden wird, egal von wo das Skript startet
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from drawer.model import BODY, CUTLERY_TRAY, FRONT, GROUP_NAMES, build_parts  # noqa: E402

# Angezeigte Baugruppen. Besteckeinsatz dazunehmen: (BODY, FRONT, CUTLERY_TRAY)
GROUPS = (BODY, FRONT)
PATTERN = False   # True: Muster aus der Vorderseite schneiden (dauert etwa 65 s länger)

DOCUMENT_NAME = "KitchenDrawer"      # interner Name des FreeCAD-Dokuments
DOCUMENT_LABEL = "Küchenschublade"   # Beschriftung im Baum


def fill_document(doc, groups):
    """Legt pro Baugruppe einen Ordner an und darin ihre Bauteile."""
    folders = {}
    for group, part_name, shape in build_parts(groups, PATTERN):
        if group not in folders:
            folders[group] = doc.addObject("App::DocumentObjectGroup", group)
            folders[group].Label = GROUP_NAMES[group]
        obj = doc.addObject("Part::Feature", part_name)  # interner Name: Leerzeichen werden zu "_"
        obj.Label = part_name                             # Beschriftung im Baum: Bauteilname wie geschrieben
        obj.Shape = shape
        folders[group].addObject(obj)


if __name__ == "__main__":
    app = QApplication(sys.argv)

    FreeCADGui.showMainWindow()
    doc = App.newDocument(DOCUMENT_NAME)
    doc.Label = DOCUMENT_LABEL

    fill_document(doc, GROUPS)

    doc.recompute()

    FreeCADGui.ActiveDocument.ActiveView.fitAll()

    sys.exit(app.exec())
