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

    # patern.draw()
    # for shape_key in patern.shapes.keys():
    #     patern_shape = patern.shapes.get(shape_key)
    #     patern_obj = doc.addObject("PartDesign::Body", shape_key)
    #     patern_obj.Shape = patern_shape

    # scaleFactor = 0.5
    # bodys = App.ActiveDocument.findObjects("PartDesign::Body")
    # for body in bodys:
    #     print("Cloning Object: {} Label: {} Name: {}".format(body, body.Label, body.Name))
    #     clone = Draft.make_clone(body)
    #     clone.setExpression('.Scale.x', scaleFactor)
    #     clone.setExpression('.Scale.y', scaleFactor)
    #     clone.setExpression('.Scale.z', scaleFactor)
    #     clone.Placement.Base.scale(float(scaleFactor),
    #                                float(scaleFactor), float(scaleFactor))
    drawer_body = DrawerBody("Schubladenkoerper Grundplatte")
    drawer_body.draw()
    drawer_body_shape = drawer_body.shapes.get(drawer_body.name)
    drawer_body_shape = drawer_body.extrude(drawer_body_shape)
    new_pos = drawer_body.move_to_final_position()
    drawer_body_shape.Placement = drawer_body_shape.Placement.multiply(new_pos)
    drawer_body_obj = doc.addObject("Part::Feature", drawer_body.name)
    drawer_body_obj.Shape = drawer_body_shape

    front = Front("Front Vorderseite")
    front.draw()
    front_shape = front.shapes.get(front.name)
    front_shape = front.extrude(front_shape)
    new_pos = front.move_to_final_position()
    front_shape.Placement = front_shape.Placement.multiply(new_pos)
    front_obj = doc.addObject("Part::Feature", front.name)
    front_obj.Shape = front_shape

    front_rear = FrontRear("Front Rueckseite")
    front_rear.draw()
    front_rear_shape = front_rear.shapes.get(front_rear.name)
    front_rear_shape = front_rear.extrude(front_rear_shape)
    new_pos = front_rear.move_to_final_position()
    front_rear_shape.Placement = front_rear_shape.Placement.multiply(new_pos)
    front_rear_obj = doc.addObject("Part::Feature", front_rear.name)
    front_rear_obj.Shape = front_rear_shape

    front_left_face = FrontLeftFace("Front Stirnseite links")
    front_left_face.draw()
    front_left_face_shape = front_left_face.shapes.get(front_left_face.name)
    front_left_face_shape = front_left_face.extrude(front_left_face_shape)
    new_pos = front_left_face.move_to_final_position()
    front_left_face_shape.Placement = front_left_face_shape.Placement.multiply(new_pos)
    front_left_face_obj = doc.addObject("Part::Feature", front_left_face.name)
    front_left_face_obj.Shape = front_left_face_shape

    front_right_face = FrontRightFace("Front Stirnseite rechts")
    front_right_face.draw()
    front_right_face_shape = front_right_face.shapes.get(front_right_face.name)
    front_right_face_shape = front_right_face.extrude(front_right_face_shape)
    new_pos = front_right_face.move_to_final_position()
    front_right_face_shape.Placement = front_right_face_shape.Placement.multiply(new_pos)
    front_right_face_obj = doc.addObject("Part::Feature", front_right_face.name)
    front_right_face_obj.Shape = front_right_face_shape

    front_cover = FrontCover("Front Deckel")
    front_cover.draw()
    front_cover_shape = front_cover.shapes.get(front_cover.name)
    front_cover_shape = front_cover.extrude(front_cover_shape)
    new_pos = front_cover.move_to_final_position()
    front_cover_shape.Placement = front_cover_shape.Placement.multiply(new_pos)
    front_cover_obj = doc.addObject("Part::Feature", front_cover.name)
    front_cover_obj.Shape = front_cover_shape

    body_right_sidewall = BodyRightSidewall("Schubladenkoerper Rechte Seitenwand")
    body_right_sidewall.draw()
    body_right_sidewall_shape = body_right_sidewall.shapes.get(body_right_sidewall.name)
    body_right_sidewall_shape = body_right_sidewall.extrude(body_right_sidewall_shape)
    new_pos = body_right_sidewall.move_to_final_position()
    body_right_sidewall_shape.Placement = body_right_sidewall_shape.Placement.multiply(new_pos)
    body_right_sidewall_obj = doc.addObject("Part::Feature", body_right_sidewall.name)
    body_right_sidewall_obj.Shape = body_right_sidewall_shape

    body_left_sidewall = BodyLeftSidewall("Schubladenkoerper Linke Seitenwand")
    body_left_sidewall.draw()
    body_left_sidewall_shape = body_left_sidewall.shapes.get(body_left_sidewall.name)
    body_left_sidewall_shape = body_left_sidewall.extrude(body_left_sidewall_shape)
    new_pos = body_left_sidewall.move_to_final_position()
    body_left_sidewall_shape.Placement = body_left_sidewall_shape.Placement.multiply(new_pos)
    body_left_sidewall_obj = doc.addObject("Part::Feature", body_left_sidewall.name)
    body_left_sidewall_obj.Shape = body_left_sidewall_shape

    body_partition_wall = BodyPartitionWall("Schubladenkoerper Trennwand")
    body_partition_wall.draw()
    body_partition_wall_shape = body_partition_wall.shapes.get(body_partition_wall.name)
    body_partition_wall_shape = body_partition_wall.extrude(body_partition_wall_shape)
    new_pos = body_partition_wall.move_to_final_position()
    body_partition_wall_shape.Placement = body_partition_wall_shape.Placement.multiply(new_pos)
    body_partition_wall_obj = doc.addObject("Part::Feature", body_partition_wall.name)
    body_partition_wall_obj.Shape = body_partition_wall_shape

    body_left_sidewall_right_extension = BodyLeftSidewallRightExtension("Schubladenkoerper Linke Seitenwand Der Rechten Verlaengerung")
    body_left_sidewall_right_extension.draw()
    body_left_sidewall_right_extension_shape = body_left_sidewall_right_extension.shapes.get(body_left_sidewall_right_extension.name)
    body_left_sidewall_right_extension_shape = body_left_sidewall_right_extension.extrude(body_left_sidewall_right_extension_shape)
    new_pos = body_left_sidewall_right_extension.move_to_final_position()
    body_left_sidewall_right_extension_shape.Placement = body_left_sidewall_right_extension_shape.Placement.multiply(new_pos)
    body_left_sidewall_right_extension_obj = doc.addObject("Part::Feature", body_left_sidewall_right_extension.name)
    body_left_sidewall_right_extension_obj.Shape = body_left_sidewall_right_extension_shape

    body_center_rear = BodyCenterRear("Schubladenkoerper Mittlere Rueckseite")
    body_center_rear.draw()
    body_center_rear_shape = body_center_rear.shapes.get(body_center_rear.name)
    body_center_rear_shape = body_center_rear.extrude(body_center_rear_shape)
    new_pos = body_center_rear.move_to_final_position()
    body_center_rear_shape.Placement = body_center_rear_shape.Placement.multiply(new_pos)
    body_center_rear_obj = doc.addObject("Part::Feature", body_center_rear.name)
    body_center_rear_obj.Shape = body_center_rear_shape

    body_left_rear = BodyLeftRear("Schubladenkoerper Linke Rueckseite")
    body_left_rear.draw()
    body_left_rear_shape = body_left_rear.shapes.get(body_left_rear.name)
    body_left_rear_shape = body_left_rear.extrude(body_left_rear_shape)
    new_pos = body_left_rear.move_to_final_position()
    body_left_rear_shape.Placement = body_left_rear_shape.Placement.multiply(new_pos)
    body_left_rear_obj = doc.addObject("Part::Feature", body_left_rear.name)
    body_left_rear_obj.Shape = body_left_rear_shape

    body_right_rear = BodyRightRear("Schubladenkoerper Rechte Rueckseite")
    body_right_rear.draw()
    body_right_rear_shape = body_right_rear.shapes.get(body_right_rear.name)
    body_right_rear_shape = body_right_rear.extrude(body_right_rear_shape)
    new_pos = body_right_rear.move_to_final_position()
    body_right_rear_shape.Placement = body_right_rear_shape.Placement.multiply(new_pos)
    body_right_rear_obj = doc.addObject("Part::Feature", body_right_rear.name)
    body_right_rear_obj.Shape = body_right_rear_shape

    # cutlery_tray_base_plate = CutleryTrayBasePlate("Bestecktraeger Grundplatte")
    # cutlery_tray_base_plate.draw()
    # cutlery_tray_base_plate_shape = cutlery_tray_base_plate.shapes.get(cutlery_tray_base_plate.name)
    # cutlery_tray_base_plate_shape = cutlery_tray_base_plate.extrude(cutlery_tray_base_plate_shape)
    # new_pos = cutlery_tray_base_plate.move_to_final_position()
    # cutlery_tray_base_plate_shape.Placement = cutlery_tray_base_plate_shape.Placement.multiply(new_pos)
    # cutlery_tray_base_plate = doc.addObject("Part::Feature", cutlery_tray_base_plate.name)
    # cutlery_tray_base_plate.Shape = cutlery_tray_base_plate_shape
    #
    # cutlery_tray_right_sidewall = CutleryTrayRightSidewall("Bestecktraeger Rechte Seitenwand")
    # cutlery_tray_right_sidewall.draw()
    # cutlery_tray_right_sidewall_shape = cutlery_tray_right_sidewall.shapes.get(cutlery_tray_right_sidewall.name)
    # cutlery_tray_right_sidewall_shape = cutlery_tray_right_sidewall.extrude(cutlery_tray_right_sidewall_shape)
    # new_pos = cutlery_tray_right_sidewall.move_to_final_position()
    # cutlery_tray_right_sidewall_shape.Placement = cutlery_tray_right_sidewall_shape.Placement.multiply(new_pos)
    # cutlery_tray_right_sidewall = doc.addObject("Part::Feature", cutlery_tray_right_sidewall.name)
    # cutlery_tray_right_sidewall.Shape = cutlery_tray_right_sidewall_shape
    #
    # cutlery_tray_left_sidewall = CutleryTrayLeftSidewall("Bestecktraeger Linke Seitenwand")
    # cutlery_tray_left_sidewall.draw()
    # cutlery_tray_left_sidewall_shape = cutlery_tray_left_sidewall.shapes.get(cutlery_tray_left_sidewall.name)
    # cutlery_tray_left_sidewall_shape = cutlery_tray_left_sidewall.extrude(cutlery_tray_left_sidewall_shape)
    # new_pos = cutlery_tray_left_sidewall.move_to_final_position()
    # cutlery_tray_left_sidewall_shape.Placement = cutlery_tray_left_sidewall_shape.Placement.multiply(new_pos)
    # cutlery_tray_left_sidewall = doc.addObject("Part::Feature", cutlery_tray_left_sidewall.name)
    # cutlery_tray_left_sidewall.Shape = cutlery_tray_left_sidewall_shape
    #
    # cutlery_tray_front_sidewall = CutleryTrayFrontSidewall("Bestecktraeger Vordere Seitenwand")
    # cutlery_tray_front_sidewall.draw()
    # cutlery_tray_front_sidewall_shape = cutlery_tray_front_sidewall.shapes.get(cutlery_tray_front_sidewall.name)
    # cutlery_tray_front_sidewall_shape = cutlery_tray_front_sidewall.extrude(cutlery_tray_front_sidewall_shape)
    # new_pos = cutlery_tray_front_sidewall.move_to_final_position()
    # cutlery_tray_front_sidewall_shape.Placement = cutlery_tray_front_sidewall_shape.Placement.multiply(new_pos)
    # cutlery_tray_front_sidewall = doc.addObject("Part::Feature", cutlery_tray_front_sidewall.name)
    # cutlery_tray_front_sidewall.Shape = cutlery_tray_front_sidewall_shape
    #
    # cutlery_tray_divider_1 = CutleryTrayDivider("Bestecktraeger Unterteiler 1", 0)
    # cutlery_tray_divider_1.draw()
    # cutlery_tray_divider_1_shape = cutlery_tray_divider_1.shapes.get(cutlery_tray_divider_1.name)
    # cutlery_tray_divider_1_shape = cutlery_tray_divider_1.extrude(cutlery_tray_divider_1_shape)
    # new_pos = cutlery_tray_divider_1.move_to_final_position()
    # cutlery_tray_divider_1_shape.Placement = cutlery_tray_divider_1_shape.Placement.multiply(new_pos)
    # cutlery_tray_divider_1 = doc.addObject("Part::Feature", cutlery_tray_divider_1.name)
    # cutlery_tray_divider_1.Shape = cutlery_tray_divider_1_shape
    #
    # cutlery_tray_divider_2 = CutleryTrayDivider("Bestecktraeger Unterteiler 2", 1)
    # cutlery_tray_divider_2.draw()
    # cutlery_tray_divider_2_shape = cutlery_tray_divider_2.shapes.get(cutlery_tray_divider_2.name)
    # cutlery_tray_divider_2_shape = cutlery_tray_divider_2.extrude(cutlery_tray_divider_2_shape)
    # new_pos = cutlery_tray_divider_2.move_to_final_position()
    # cutlery_tray_divider_2_shape.Placement = cutlery_tray_divider_2_shape.Placement.multiply(new_pos)
    # cutlery_tray_divider_2 = doc.addObject("Part::Feature", cutlery_tray_divider_2.name)
    # cutlery_tray_divider_2.Shape = cutlery_tray_divider_2_shape
    #
    # cutlery_tray_divider_3 = CutleryTrayDivider("Bestecktraeger Unterteiler 3", 2)
    # cutlery_tray_divider_3.draw()
    # cutlery_tray_divider_3_shape = cutlery_tray_divider_3.shapes.get(cutlery_tray_divider_3.name)
    # cutlery_tray_divider_3_shape = cutlery_tray_divider_3.extrude(cutlery_tray_divider_3_shape)
    # new_pos = cutlery_tray_divider_3.move_to_final_position()
    # cutlery_tray_divider_3_shape.Placement = cutlery_tray_divider_3_shape.Placement.multiply(new_pos)
    # cutlery_tray_divider_3 = doc.addObject("Part::Feature", cutlery_tray_divider_3.name)
    # cutlery_tray_divider_3.Shape = cutlery_tray_divider_3_shape
    #
    # cutlery_tray_back_sidewall = CutleryTrayBackSidewall("Bestecktraeger Hintere Seitenwand")
    # cutlery_tray_back_sidewall.draw()
    # cutlery_tray_back_sidewall_shape = cutlery_tray_back_sidewall.shapes.get(cutlery_tray_back_sidewall.name)
    # cutlery_tray_back_sidewall_shape = cutlery_tray_back_sidewall.extrude(cutlery_tray_back_sidewall_shape)
    # new_pos = cutlery_tray_back_sidewall.move_to_final_position()
    # cutlery_tray_back_sidewall_shape.Placement = cutlery_tray_back_sidewall_shape.Placement.multiply(new_pos)
    # cutlery_tray_back_sidewall = doc.addObject("Part::Feature", cutlery_tray_back_sidewall.name)
    # cutlery_tray_back_sidewall.Shape = cutlery_tray_back_sidewall_shape

    pushbutton = Pushbutton("Druecker")
    pushbutton.draw()
    pushbutton_shape = pushbutton.shapes.get(pushbutton.name)
    pushbutton_shape = pushbutton.extrude(pushbutton_shape)
    new_pos = pushbutton.move_to_final_position()
    pushbutton_shape.Placement = pushbutton_shape.Placement.multiply(new_pos)
    pushbutton_obj = doc.addObject("Part::Feature", pushbutton.name)
    pushbutton_obj.Shape = pushbutton_shape

    doc.recompute()

    FreeCADGui.ActiveDocument.ActiveView.fitAll()

    sys.exit(app.exec())

    # x1 = 0 * start_finger
# Part.LineSegment(App.Vector(0,0,0),App.Vector(start_finger,0,0))
# Part.LineSegment(App.Vector(start_finger,0,0)),App.Vector(start_finger,finger_width,0))
# Part.LineSegment(App.Vector(start_finger,0,0)),App.Vector(start_finger,finger_width,0))
