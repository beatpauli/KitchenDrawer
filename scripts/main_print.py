import os
import sys

import FreeCAD as App
import FreeCADGui
from PySide.QtWidgets import QApplication  # FreeCAD-Wrapper: PySide2 (FreeCAD 0.21) bzw. PySide6 (ab 1.0)

# Workaround FreeCAD-Issue #33882: Das python.exe von FreeCAD 26.3 findet die Qt-Plattform-Plugins nicht.
_qt_plugins = os.path.join(App.getHomePath(), "lib", "qt6", "plugins")
if os.path.isdir(_qt_plugins):
    os.environ.setdefault("QT_PLUGIN_PATH", _qt_plugins)

# Projektordner in den Suchpfad, damit das Paket 'drawer' gefunden wird, egal von wo das Skript startet
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from drawer.body_center_rear import BodyCenterRear
from drawer.body_left_rear import BodyLeftRear
from drawer.body_left_sidewall import BodyLeftSidewall
from drawer.body_left_sidewall_right_extension import BodyLeftSidewallRightExtension
from drawer.body_partition_wall import BodyPartitionWall
from drawer.body_right_rear import BodyRightRear
from drawer.body_right_sidewall import BodyRightSidewall
from drawer.cutlery_tray_back_sidewall import CutleryTrayBackSidewall
from drawer.cutlery_tray_base_plate import CutleryTrayBasePlate
from drawer.cutlery_tray_divider import CutleryTrayDivider
from drawer.cutlery_tray_front_sidewall import CutleryTrayFrontSidewall
from drawer.cutlery_tray_left_sidewall import CutleryTrayLeftSidewall
from drawer.cutlery_tray_right_sidewall import CutleryTrayRightSidewall
from drawer.drawer_body import DrawerBody
from drawer.front import Front
from drawer.front_cover import FrontCover
from drawer.front_left_face import FrontLeftFace
from drawer.front_patern import FrontPatern
from drawer.front_rear import FrontRear
from drawer.front_right_face import FrontRightFace
from drawer.pushbuttom import Pushbutton

if __name__ == "__main__":
    app = QApplication(sys.argv)

    FreeCADGui.showMainWindow()
    doc = App.newDocument()

    front = Front("Front Vorderseite")
    front.draw()
    front_shape = front.shapes.get(front.name)
    front_shape = front.extrude(front_shape)
#    new_pos = front.move_to_final_position()
#    front_shape.Placement = front_shape.Placement.multiply(new_pos)
    front_obj = doc.addObject("Part::Feature", front.name)
    front_obj.Shape = front_shape

    doc.recompute()

    FreeCADGui.ActiveDocument.ActiveView.fitAll()

    sys.exit(app.exec())

    # x1 = 0 * start_finger
# Part.LineSegment(App.Vector(0,0,0),App.Vector(start_finger,0,0))
# Part.LineSegment(App.Vector(start_finger,0,0)),App.Vector(start_finger,finger_width,0))
# Part.LineSegment(App.Vector(start_finger,0,0)),App.Vector(start_finger,finger_width,0))
