import sys

import FreeCAD as App
import FreeCADGui
from PySide2.QtWidgets import QApplication

from body_center_rear import BodyCenterRear
from body_left_rear import BodyLeftRear
from body_left_sidewall import BodyLeftSidewall
from body_left_sidewall_right_extension import BodyLeftSidewallRightExtension
from body_partition_wall import BodyPartitionWall
from body_right_rear import BodyRightRear
from body_right_sidewall import BodyRightSidewall
from cutlery_tray_back_sidewall import CutleryTrayBackSidewall
from cutlery_tray_base_plate import CutleryTrayBasePlate
from cutlery_tray_divider import CutleryTrayDivider
from cutlery_tray_front_sidewall import CutleryTrayFrontSidewall
from cutlery_tray_left_sidewall import CutleryTrayLeftSidewall
from cutlery_tray_right_sidewall import CutleryTrayRightSidewall
from drawer_body import DrawerBody
from front import Front
from front_cover import FrontCover
from front_left_face import FrontLeftFace
from front_patern import FrontPatern
from front_rear import FrontRear
from front_right_face import FrontRightFace
from pushbuttom import Pushbutton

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

    FreeCADGui.SendMsgToActiveView("ViewFit")

    sys.exit(app.exec_())

    # x1 = 0 * start_finger
# Part.LineSegment(App.Vector(0,0,0),App.Vector(start_finger,0,0))
# Part.LineSegment(App.Vector(start_finger,0,0)),App.Vector(start_finger,finger_width,0))
# Part.LineSegment(App.Vector(start_finger,0,0)),App.Vector(start_finger,finger_width,0))
