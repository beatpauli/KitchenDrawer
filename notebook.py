# FreeCAD zuerst importieren: FreeCAD 26.3 entfernt beim Import u. a. 'math' wieder aus dem
# Namensraum des Hauptskripts, wenn es vorher importiert wurde.
import FreeCAD as App
import Part
from PySide.QtWidgets import QApplication  # FreeCAD-Wrapper: PySide2 (FreeCAD 0.21) bzw. PySide6 (ab 1.0)
import math

def angle2(vecteur_x1, vecteur_y1, vecteur_x2, vecteur_y2, mode):
# calcul de l'inclinaison d'une ligne a partir de deux Vecteurs
# si "mode" = 1 alors affichage en degres sinon en radian
    try:
        deltaX = vecteur_x2 - vecteur_x1
        deltaY = vecteur_y2 - vecteur_y1
        if mode ==1:
            angle = math.degrees(math.atan2(float(deltaY), float(deltaX)))         # degrees
        else:
            angle = math.atan2(float(deltaY), float(deltaX))                  # radian
#        return round(angle,6)
        return angle
    except Exception:
        return 0


if __name__ == "__main__":
    v1 = App.Vector(1, 0, 0)
    v2 = App.Vector(-10000, -10000, 0)

    v1_norm = v1.normalize()
    v2_norm = v2.normalize()
    v_dot = v1_norm.dot(v2_norm)
    print(math.degrees(math.acos(v_dot)))

    angel = angle2(v1.x, v1.y, v2.x, v2.y, 1)
    print(angel)

