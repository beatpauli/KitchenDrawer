"""Bilder für docs/MUSTER.md: wie das Muster der Front Schritt für Schritt entsteht.

Zeichnet mit denselben Methoden wie der Prototyp (drawer/front_pattern.py, scripts/prototype.py)
und speichert ein SVG pro Schritt in docs/images/pattern/. Nach jeder Änderung am Muster neu
erzeugen. Läuft ohne Fenster, etwa 15 s.

Aufruf:  "C:\\Program Files\\FreeCAD 26.3\\bin\\python.exe" scripts\\pattern_steps.py
"""
import FreeCAD as App  # zuerst importieren, siehe CLAUDE.md

import math
import os
import runpy
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import PathPatch  # noqa: E402
from matplotlib.path import Path  # noqa: E402

PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_DIR)

from drawer.front_pattern import FrontPattern as FP  # noqa: E402

IMAGE_DIR = os.path.join(PROJECT_DIR, "docs", "images", "pattern")

# Farben: was im Schritt dazukommt, was schon da ist, Löcher, Masse, Hilfslinien
NEW = "#1f6fb2"
OLD = "#c8c8c8"
HOLE = "#202020"
DIM = "#c0392b"
HELP = "#555555"
PANEL = "#e8d3a9"
COARSE = 0.1        # Auflösung der Rundungen in den Bildern der ganzen Front (mm)

plt.rcParams["svg.fonttype"] = "none"      # Text bleibt Text (klein, durchsuchbar)
plt.rcParams["svg.hashsalt"] = "pattern"   # gleiche Bilder bei gleichem Code (saubere Diffs)
plt.rcParams["font.size"] = 9


# ---- Zeichnen ------------------------------------------------------------------------------------
def face_path(face, deflection: float) -> Path:
    """Umriss einer Fläche (mit Löchern) als matplotlib-Pfad. Aussenkontur gegen den Uhrzeigersinn,
    Löcher im Uhrzeigersinn, damit die Löcher frei bleiben. deflection: grösste Abweichung der
    Polygone von den Rundungen (mm); gröber für Bilder der ganzen Front (kleinere Dateien)."""
    vertices, codes = [], []
    for wire in face.Wires:
        points = [(round(v.x, 3), round(v.y, 3)) for v in wire.discretize(Deflection=deflection)]
        if points[0] != points[-1]:
            points.append(points[0])
        area = sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(points, points[1:]))
        outer = wire.isSame(face.OuterWire)
        if (area > 0) != outer:
            points.reverse()
        vertices += points
        codes += [Path.MOVETO] + [Path.LINETO] * (len(points) - 2) + [Path.CLOSEPOLY]
    return Path(vertices, codes)


def fill(ax, shapes, color, deflection=0.01):
    """Flächen füllen; shapes: eine Form oder eine Liste davon."""
    for shape in shapes if isinstance(shapes, list) else [shapes]:
        for face in shape.Faces:
            ax.add_patch(PathPatch(face_path(face, deflection), facecolor=color, edgecolor="none"))


def outline(ax, shapes, color=HELP, style="--", width=0.8, deflection=0.01):
    """Nur die Umrisse zeichnen (gestrichelt)."""
    for shape in shapes if isinstance(shapes, list) else [shapes]:
        for face in shape.Faces:
            ax.add_patch(PathPatch(face_path(face, deflection), facecolor="none", edgecolor=color,
                                   linestyle=style, linewidth=width))


def num(value) -> str:
    """Zahl mit Dezimalkomma, ohne unnötige Nullen (12.09 → "12,09", 32.0 → "32")."""
    return f"{round(value, 2):g}".replace(".", ",")


def dim(ax, p1, p2, text, side=1.5, align="center"):
    """Mass zwischen p1 und p2 mit Pfeilen; Text um side mm neben der Masslinie (negativ: darunter
    bzw. links)."""
    ax.annotate("", xy=p2, xytext=p1,
                arrowprops=dict(arrowstyle="<|-|>", color=DIM, lw=0.7, shrinkA=0, shrinkB=0,
                                mutation_scale=7))
    (x1, y1), (x2, y2) = p1, p2
    mx, my = (x1 + x2) / 2, (y1 + y2) / 2
    if abs(y2 - y1) < 1e-9:      # waagrecht: Text darüber oder darunter
        ax.text(mx, my + side, text, color=DIM, ha=align, va="bottom" if side > 0 else "top")
    else:                        # senkrecht: Text daneben
        ax.text(mx + side, my, text, color=DIM, ha="left" if side > 0 else "right", va="center")


def radius(ax, center, r, angle, text, text_at=None):
    """Radius: Pfeil vom Mittelpunkt auf den Bogen; Text an der Spitze oder bei text_at."""
    a = math.radians(angle)
    tip = (center[0] + r * math.cos(a), center[1] + r * math.sin(a))
    ax.annotate("", xy=tip, xytext=center,
                arrowprops=dict(arrowstyle="-|>", color=DIM, lw=0.7, shrinkA=0, shrinkB=0, mutation_scale=7))
    ax.plot(*center, marker="+", color=DIM, markersize=5)
    if text_at:
        ax.text(*text_at, text, color=DIM, ha="left", va="top")
    else:
        ax.text(tip[0] + 0.6 * math.cos(a), tip[1] + 0.6 * math.sin(a), text, color=DIM,
                ha="right" if math.cos(a) < 0 else "left", va="top" if math.sin(a) < 0 else "bottom")


def note(ax, x, y, text, color=HELP, **kwargs):
    ax.text(x, y, text, color=color, **kwargs)


def label(ax, point, text, text_at):
    """Beschriftung mit Pfeil auf einen Punkt, Text auf weissem Grund."""
    ax.annotate(text, xy=point, xytext=text_at, color=DIM,
                bbox=dict(facecolor="white", edgecolor="none", pad=1.5),
                arrowprops=dict(arrowstyle="-|>", color=DIM, lw=0.7, mutation_scale=7))


def save(fig, ax, name, xlim, ylim, title):
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.set_aspect("equal")
    ax.set_title(title, loc="left", fontsize=10)
    ax.axis("off")
    path = os.path.join(IMAGE_DIR, name + ".svg")
    fig.savefig(path, bbox_inches="tight", metadata={"Date": None})
    plt.close(fig)
    print(f"  {os.path.relpath(path, PROJECT_DIR)}")


def figure(width_mm, height_mm, scale=0.16):
    """Bildgrösse proportional zum gezeigten Ausschnitt (scale: Zoll pro mm)."""
    return plt.subplots(figsize=(width_mm * scale, height_mm * scale))


# ---- Die Schritte --------------------------------------------------------------------------------
def element_steps(parts):
    s, line, c = FP.SIZE, FP.LINE, FP.SIZE / 2
    view = ((-7, 40), (-7, 37))
    names = [name for name, _ in parts]
    shapes = dict(parts)

    def base(upto):
        fig, ax = figure(47, 44)
        for name in names[:names.index(upto)]:
            fill(ax, shapes[name], OLD)
        fill(ax, shapes[upto], NEW)
        return fig, ax

    # 1. Äusserer Rahmen
    fig, ax = base("outer_frame")
    core = s - 2 * FP.OUTER_RADIUS
    outline(ax, FP.rounded_square(c, c, core, 0))
    dim(ax, (0, -3), (s, -3), num(s), side=-1)
    dim(ax, (0, c), (line, c), num(line), side=1)
    corner = (FP.OUTER_RADIUS, s - FP.OUTER_RADIUS)            # gemeinsamer Mittelpunkt beider Bögen
    radius(ax, corner, FP.OUTER_RADIUS, 150, f"R {num(FP.OUTER_RADIUS)}")
    radius(ax, corner, FP.OUTER_RADIUS - line, 110, f"R {num(FP.OUTER_RADIUS - line)}",
           text_at=(corner[0] + 1, corner[1] - 1))
    note(ax, c, c, f"Hilfsquadrat {num(core)} mm,\num {num(FP.OUTER_RADIUS)} mm nach aussen versetzt\n"
                   "→ Ecken werden rund", ha="center", va="center")
    save(fig, ax, "01_outer_frame", *view, "1. Äusserer Rahmen")

    # 2. Innerer Rahmen
    fig, ax = base("inner_frame")
    offset = (s - FP.INNER_SIZE) / 2
    dim(ax, (offset, -3), (offset + FP.INNER_SIZE, -3), num(FP.INNER_SIZE), side=-1)
    r_center = (offset + FP.INNER_RADIUS, offset + FP.INNER_SIZE - FP.INNER_RADIUS)
    radius(ax, r_center, FP.INNER_RADIUS, 150, f"R {num(FP.INNER_RADIUS)}")
    radius(ax, r_center, FP.INNER_RADIUS - line, 110, f"R {num(FP.INNER_RADIUS - line)}",
           text_at=(r_center[0] + 1, r_center[1] - 1))
    save(fig, ax, "02_inner_frame", *view, "2. Innerer Rahmen, in der Mitte")

    # 3. Viertel innerer Rahmen an den Ecken
    fig, ax = figure(64, 64)
    fill(ax, shapes["outer_frame"] + shapes["inner_frame"], OLD)
    fill(ax, shapes["corner_quarters"], NEW)
    corners = [(x, y) for x in (line / 2, s - line / 2) for y in (line / 2, s - line / 2)]
    for x, y in corners:
        outline(ax, FP.frame(x, y, FP.INNER_SIZE, FP.INNER_RADIUS), width=0.5)
        ax.plot(x, y, marker="+", color=DIM, markersize=6)
    label(ax, (line / 2, line / 2), f"Mitte bei ({num(line / 2)} / {num(line / 2)})", (-14, -12))
    note(ax, c, -19, "Mitte der gestrichelten Rahmen: auf der Mittellinie des äusseren Rahmens.\n"
                     "Nur das Viertel innerhalb des Elements gehört dazu.", ha="center", va="top")
    save(fig, ax, "03_corner_quarters", (-16, 48), (-26, 48), "3. Viertel innerer Rahmen an den vier Ecken")

    # 4. Zentrales Quadrat
    fig, ax = base("diamond")
    hole = FP.DIAMOND_HOLE
    half = (hole / 2 + line) * math.sqrt(2)
    dim(ax, (c - half, c - 9), (c + half, c - 9), f"Diagonale {num(2 * half)}", side=-1)
    note(ax, c, -3, "Rahmen 2 + 2 × 2,5 = 7 mm um ein Loch von 2 × 2 mm,\num 45° gedreht",
         ha="center", va="top", color=DIM)
    save(fig, ax, "04_diamond", (-7, 40), (-11, 37), "4. Zentrales Quadrat, auf der Ecke stehend")

    # 5. Stege
    fig, ax = base("bars")
    tip = hole / math.sqrt(2)
    dim(ax, (c + tip, c + 4), (s - line, c + 4), num(c - line - tip))
    note(ax, c, -3, "Länge: von der Spitze des Lochs bis an den äusseren Rahmen",
         ha="center", va="top", color=DIM)
    save(fig, ax, "05_bars", (-7, 40), (-8, 37), "5. Vier Stege")


def element_figure(element):
    fig, ax = figure(47, 44)
    fill(ax, element, NEW)
    dim(ax, (0, -3), (FP.SIZE, -3), num(FP.SIZE), side=-1)
    dim(ax, (FP.SIZE + 2, 0), (FP.SIZE + 2, FP.SIZE), num(FP.SIZE), side=1)
    save(fig, ax, "06_element", (-7, 40), (-7, 37), "6. Das fertige Element: alle Teile vereinigt")


def block_figures(element):
    p, line = FP.PITCH, FP.LINE
    nine = [(i, j, element.translated(App.Vector(i * p, j * p, 0))) for i in range(3) for j in range(3)]
    extent = 3 * p + line

    # 7. 3 × 3 Elemente
    fig, ax = figure(extent + 14, extent + 12)
    for i, j, shape in nine:
        fill(ax, shape, NEW if (i, j) == (1, 1) else OLD)
    dim(ax, (0, -3), (p, -3), num(p), side=-1)
    dim(ax, (p, -3), (2 * p, -3), num(p), side=-1)
    note(ax, extent / 2, -10, "Nachbarn teilen sich die Randlinie (32 − 2,5 = 29,5 mm). "
                             "An den Kreuzungen ergeben die Viertel ganze innere Rahmen.",
         ha="center", va="top")
    save(fig, ax, "07_block", (-4, extent + 4), (-17, extent + 3), "7. Drei mal drei Elemente")

    # 8. Löcher des 3 × 3-Felds
    holes = FP.block_holes()
    fig, ax = figure(extent + 14, extent + 12)
    fill(ax, [shape for _, _, shape in nine], OLD)
    fill(ax, holes, HOLE)
    outline(ax, App_plane(line, line, 3 * p - line, 3 * p - line), color=DIM, style="-", width=0.6)
    note(ax, extent / 2, -3, "Fläche innerhalb der Randlinie (rot) minus die Linien = Löcher (schwarz)",
         ha="center", va="top")
    save(fig, ax, "08_block_holes", (-4, extent + 4), (-9, extent + 3), "8. Das Inverse: die Löcher")

    # 9. Löcher eines Elements
    fig, ax = figure(extent + 14, extent + 12)
    fill(ax, [shape for _, _, shape in nine], OLD)
    middle = []
    for face in holes.Faces:
        m = face.CenterOfMass
        inside = p <= m.x < 2 * p and p <= m.y < 2 * p
        fill(ax, face, NEW if inside else "#9a9a9a")
        if inside:
            middle.append(face)
            ax.plot(m.x, m.y, marker=".", color=DIM, markersize=3)
    outline(ax, App_plane(p, p, p, p), color=DIM, style="--", width=0.9)
    gap = min(middle, key=lambda f: f.CenterOfMass.x + f.CenterOfMass.y).CenterOfMass
    label(ax, (gap.x, gap.y), "Lücke unten links:\ngehört zu diesem Element", (gap.x - 26, gap.y - 20))
    dim(ax, (p, -3), (2 * p, -3), f"Rasterfeld {num(p)}", side=-1)
    note(ax, extent / 2, -10, f"Zum mittleren Element gehören die {len(middle)} Löcher (blau), deren Schwerpunkt (rot)\n"
                             "im Rasterfeld (gestrichelt) liegt. Jedes Loch gehört so genau einem Element.",
         ha="center", va="top")
    save(fig, ax, "09_element_holes", (-4, extent + 4), (-19, extent + 3), "9. Die Löcher eines Elements")


def App_plane(x, y, width, height):
    """Rechteckfläche (nur für Umrisse in den Bildern)."""
    import Part
    return Part.makePlane(width, height, App.Vector(x, y, 0))


def field_figures(prototype):
    pattern = FP(prototype["PATTERN_COLUMNS"], prototype["PATTERN_ROWS"])
    front_w, front_h = prototype["X_FRONT"], prototype["Z_FRONT"]
    width, height = pattern.outer_size()
    x0, y0 = (front_w - width) / 2, (front_h - height) / 2
    inner_w, inner_h = pattern.inner_size()
    cell = FP.element_holes()
    size = (front_w + 18, front_h + 24)

    # 10. Verschoben
    copies = [face.translated(App.Vector(x0 + col * FP.PITCH, y0 + row * FP.PITCH, 0))
              for row in range(pattern.rows) for col in range(pattern.columns) for face in cell]
    fig, ax = figure(*size, scale=0.045)
    fill(ax, copies, HOLE, deflection=COARSE)
    outline(ax, App_plane(x0, y0, width, height), color=DIM, style="-", width=0.5)
    dim(ax, (x0, -5), (x0 + width, -5), f"{pattern.columns} × {num(FP.PITCH)} + {num(FP.LINE)} = {num(width)}",
        side=-1.5)
    dim(ax, (front_w + 3, y0), (front_w + 3, y0 + height), num(height), side=1)
    save(fig, ax, "10_field", (-6, front_w + 12), (-16, front_h + 4), f"10. Die Löcher auf alle {pattern.columns} × {pattern.rows} Elemente verschoben")

    # 11. Zugeschnitten
    keep_free = prototype["pattern_keep_free"]()
    holes = prototype["pattern_holes"]()
    fig, ax = figure(*size, scale=0.045)
    fill(ax, holes, HOLE, deflection=COARSE)
    outline(ax, App_plane(x0 + FP.LINE, y0 + FP.LINE, inner_w, inner_h), color=DIM, style="-", width=0.5)
    outline(ax, list(keep_free), color=DIM, style="--", width=0.7)
    dim(ax, (x0 + FP.LINE, -5), (x0 + FP.LINE + inner_w, -5), num(inner_w), side=-1.5)
    dim(ax, (front_w + 3, y0 + FP.LINE), (front_w + 3, y0 + FP.LINE + inner_h), num(inner_h), side=1)
    note(ax, 2, front_h + 2, "Nur innerhalb der Randlinie, ohne den Rand um Griffmulde und Drücker (gestrichelt). "
                             f"{len(holes.Faces)} Löcher.", va="bottom", color=DIM)
    save(fig, ax, "11_clipped", (-6, front_w + 12), (-16, front_h + 9), "11. Zugeschnitten")

    # 12. Auf der Vorderseite der Front
    fig, ax = figure(*size, scale=0.045)
    fill(ax, App_plane(0, 0, front_w, front_h), PANEL)
    for tool in (prototype["handle_recess"](-1, 4), prototype["push_button_slot"](-1, 4)):
        for wire in tool.slice(App.Vector(0, 1, 0), 1.5):      # Schnitt in der Mitte der Platte
            import Part
            face = Part.Face(Part.Wire([Part.LineSegment(App.Vector(e.x, e.z, 0), App.Vector(f.x, f.z, 0)).toShape()
                                        for e, f in zip(wire.discretize(Deflection=0.01)[:-1],
                                                        wire.discretize(Deflection=0.01)[1:])]))
            fill(ax, face, "white")
    fill(ax, holes, "white", deflection=COARSE)
    dim(ax, (0, -5), (front_w, -5), num(front_w), side=-1.5)
    dim(ax, (front_w + 3, 0), (front_w + 3, front_h), num(front_h), side=1)
    note(ax, 2, front_h + 2, f"Muster mittig: aussen an der Randlinie {num(x0)} mm vom Rand links und rechts, "
                             f"{num(y0)} mm oben und unten.", va="bottom", color=DIM)
    save(fig, ax, "12_front", (-6, front_w + 12), (-16, front_h + 9), "12. Auf der Vorderseite der Front")


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except AttributeError:
        pass
    os.makedirs(IMAGE_DIR, exist_ok=True)
    print(f"Bilder in {os.path.relpath(IMAGE_DIR, PROJECT_DIR)}:")
    parts = FP.element_parts()
    element_steps(parts)
    element = FP.element()
    element_figure(element)
    block_figures(element)
    # Lage auf der Front und freie Ränder wie im Prototyp (ohne dessen Hauptprogramm auszuführen)
    prototype = runpy.run_path(os.path.join(PROJECT_DIR, "scripts", "prototype.py"), run_name="pattern_steps")
    field_figures(prototype)
    return 0


# freecadcmd führt das Skript nicht als "__main__" aus, sondern unter seinem Dateinamen
if __name__ in ("__main__", os.path.splitext(os.path.basename(__file__))[0]):
    sys.exit(main())
