"""Fingerverbindungen aus der Überlappung zweier Platten (Neuaufbau, Prototyp).

Die Platten werden als Quader an ihrer Endposition gezeichnet und überlappen sich an den Kanten.
finger_joint() teilt diese Überlappung in Stücke und gibt sie abwechselnd der einen oder der
anderen Platte. Siehe docs/VORSCHLAEGE.md, Abschnitt 3 und „Prototyp“.
"""
import math

import FreeCAD as App
import Part

VOLUME_TOL = 1e-6  # kleinere Überlappungen gelten als Berührung, nicht als Verbindung


def finger_layout(length: float, finger_width: float) -> list:
    """Teilt eine Kante in Stücke: innen feste Finger, die beiden Endstücke nehmen den Rest auf.

    Innen liegt eine ungerade Anzahl Stücke von genau finger_width, an beiden Enden je ein gleich
    langes Endstück zwischen 0,5 und 1,5 × finger_width (bei 12 mm: 6 bis 18 mm). Insgesamt ist
    die Anzahl damit ungerade (mindestens 3), und die Kante ist symmetrisch.
    Gibt die Längen der Stücke von einem Ende zum anderen zurück.

    Warum das immer aufgeht: Zwei innere Finger mehr oder weniger verändern jedes Endstück um
    genau finger_width. Es gibt also immer genau eine Anzahl, bei der die Endstücke im Bereich
    0,5 bis 1,5 × finger_width liegen.
    """
    # Grösste ungerade Anzahl innerer Finger, bei der jedes Endstück noch mindestens 0,5 × w lang
    # ist: 2 × 0,5 × w + inner × w <= length  →  inner <= length / w - 1
    inner = math.floor(length / finger_width - 1)
    if inner % 2 == 0:
        inner -= 1
    if inner < 1:
        raise ValueError(f"Kante {length:.1f} mm zu kurz für Finger von {finger_width} mm "
                         f"(mindestens {2 * finger_width} mm); schmalere Fingerbreite wählen")
    end = (length - inner * finger_width) / 2
    return [end] + [finger_width] * inner + [end]


def finger_joint(a: Part.Shape, b: Part.Shape, finger_width: float, full_overlap: Part.Shape = None) -> tuple:
    """Verbindet die Platten a und b mit Fingern. Gibt (a, b) zugeschnitten zurück.

    Die Verbindung läuft entlang der längsten Seite der Überlappung. a behält die Stücke
    0, 2, 4, …, b die Stücke 1, 3, 5, …; a hat damit an beiden Enden einen Finger.
    Berühren sich a und b nicht, kommen sie unverändert zurück.

    full_overlap: Überlappung der noch unbeschnittenen Platten (siehe join_all). Die Finger werden
    von dieser vollen Kante aus eingeteilt, nicht von dem, was frühere Verbindungen übrig gelassen
    haben. Ohne Angabe wird die heutige Überlappung von a und b verwendet.

    Voraussetzung: Die Platten sind Quader parallel zu den Achsen (siehe docs/VORSCHLAEGE.md).
    """
    # 1. Überlappung bestimmen: common() liefert den Körper, der zu a UND b gehört. Bei zwei
    #    Platten, die sich an einer Kante treffen, ist das ein Stab mit dem Querschnitt
    #    Materialdicke × Materialdicke (z. B. 3 × 3 × 427 mm). Genau dieser Stab wird später auf
    #    die beiden Platten aufgeteilt.
    #    Wichtig: Haben frühere Verbindungen an einer Ecke schon etwas weggeschnitten, ist die
    #    heutige Überlappung kürzer als die Kante (z. B. 82 statt 85 mm). Die Einteilung würde sich
    #    dann verschieben und die Finger würden ungleich breit. Deshalb wird, wenn vorhanden, die
    #    volle Überlappung der unbeschnittenen Platten verwendet.
    overlap = full_overlap if full_overlap is not None else a.common(b)

    # 2. Keine echte Überlappung → nichts zu verbinden. Das betrifft Platten, die sich gar nicht
    #    berühren (Volumen 0), aber auch solche, die sich nur an einer Fläche oder Kante berühren:
    #    common() liefert dann eine Form ohne Volumen. Die Toleranz statt "== 0" fängt
    #    Rundungsfehler der Geometrie-Berechnung ab (z. B. 1e-12 mm³).
    if overlap.Volume < VOLUME_TOL:
        return a, b

    # 3. Lage und Grösse des Stabs: Die Bounding Box ist der kleinste Quader parallel zu den
    #    Achsen, der die Überlappung umschliesst. Bei achsparallelen Platten ist sie genau der
    #    Stab. XMin/YMin/ZMin = Ecke, XLength/YLength/ZLength = Grösse in x, y, z.
    bb = overlap.BoundBox
    sizes = [bb.XLength, bb.YLength, bb.ZLength]

    # 4. Richtung der Verbindung: Der Stab ist in zwei Richtungen so dick wie das Material,
    #    in der dritten so lang wie die gemeinsame Kante. Die längste Seite ist also die Kante,
    #    entlang der die Finger aufgereiht werden (0 = x, 1 = y, 2 = z).
    axis = sizes.index(max(sizes))

    # 5. Kante einteilen: innen Finger von genau finger_width, der Rest geht zu gleichen Teilen
    #    an die beiden Endstücke (siehe finger_layout). Die Anzahl ist ungerade, damit a an beiden
    #    Enden einen Finger hat (symmetrisch).
    lengths = finger_layout(sizes[axis], finger_width)

    # 6. Den Stab in Stücke schneiden und abwechselnd verteilen: Jedes Stück ist ein Quader mit
    #    dem Querschnitt des Stabs und seiner Länge aus lengths, aneinandergereiht entlang der
    #    Kante. Gerade Stücke (0, 2, 4, …) bleiben Finger von a, ungerade (1, 3, 5, …) von b.
    pieces_a, pieces_b = [], []
    start = 0.0                                # Abstand des Stücks vom Anfang der Kante
    for i, length in enumerate(lengths):
        origin = [bb.XMin, bb.YMin, bb.ZMin]   # Ecke des Stabs …
        size = sizes[:]                        # … und seine Grösse (Kopie, wird verändert)
        origin[axis] += start                  # Stück i beginnt nach den vorherigen Stücken
        size[axis] = length                    # und ist entlang der Kante length lang
        piece = Part.makeBox(size[0], size[1], size[2], App.Vector(*origin))
        (pieces_a if i % 2 == 0 else pieces_b).append(piece)
        start += length

    # 7. Ausschneiden: Jede Platte verliert die Stücke, die die andere behält, aber nur dort, wo
    #    die andere das Material auch wirklich noch hat (common). Danach gehört jedes Stück des
    #    Stabs genau einer Platte, die Platten greifen ineinander und überlappen nicht mehr.
    #    Warum "wo die andere es noch hat": An einem T-Stoss liegt ein Würfel in drei Platten
    #    (z. B. Grundplatte, Seitenwand, Rückwand). Hat eine frühere Verbindung ihn schon einer
    #    dritten Platte gegeben, darf er hier nicht beiden weggenommen werden – sonst gehört er am
    #    Ende niemandem, und es fehlt Material.
    #    Alle Stücke auf einmal (als Compound) schneiden ist schneller als einzeln.
    #    removeSplitter() fasst Teilflächen zusammen, die beim Schneiden in derselben Ebene
    #    entstehen (sonst bestünde z. B. die Oberseite des Bodens aus vielen Einzelflächen).
    kept_by_a = a.common(Part.makeCompound(pieces_a))   # was a von seinen Stücken wirklich hat
    kept_by_b = b.common(Part.makeCompound(pieces_b))   # was b von seinen Stücken wirklich hat
    a = a.cut(kept_by_b).removeSplitter()
    b = b.cut(kept_by_a).removeSplitter()
    return a, b


def join_all(plates: dict, joints: list) -> tuple:
    """Wendet finger_joint() auf alle Verbindungen der Reihe nach an, danach add_overhangs().

    joints: Einträge (Platte a, Platte b, Fingerbreite, Überstand); a und b sind Schlüssel in plates.
    Gibt (plates, Volumen aller Überstände) zurück.

    Die Finger jeder Verbindung werden von der vollen Kante der unbeschnittenen Platten aus
    eingeteilt; die Reihenfolge ändert die Fingerbreiten deshalb nicht. Sie entscheidet nur, wem
    an einer Ecke mit drei Platten der Eckwürfel gehört: Nach der ersten Verbindung gehört er
    nur noch einer Platte, spätere Verbindungen schneiden mit den bereits zugeschnittenen Platten
    weiter.
    """
    originals = dict(plates)
    plates = dict(plates)
    for name_a, name_b, finger_width, _ in joints:
        full_overlap = originals[name_a].common(originals[name_b])
        plates[name_a], plates[name_b] = finger_joint(plates[name_a], plates[name_b], finger_width, full_overlap)
    return add_overhangs(plates, originals, joints)


def add_overhangs(plates: dict, originals: dict, joints: list) -> tuple:
    """Verlängert die Finger um den Überstand der Verbindung (Skizze
    docs/Besteckschublade_Fingerüberstand.svg). Gibt (plates, hinzugefügtes Volumen) zurück.

    Erst nach allen Verbindungen, weil erst dann feststeht, welcher Platte jeder Finger gehört
    (an Ecken mit drei Platten wechselt der Eckwürfel noch). Für jede Verbindung a–b:
    - Jeder Finger, den a in der Überlappung von a und b behält, wird um den Überstand quer durch b
      hindurch verlängert: in Richtung der Dicke von b, weg von a. Dort liegt die Aussenfläche
      von b. Für die Finger von b ebenso, durch a hindurch.
    - Die Aussparungen bleiben so tief wie das Material; die Nennmasse der Platten ändern sich nicht.
    - Angesetzt wird nur, was in der freien Luft liegt: nicht in einem Teil vor dem Verbinden und
      nicht in einem bereits angesetzten Überstand. Zeigt die Verlängerung in die eigene Platte
      (die durchgehende Platte eines T-Stosses), fällt sie also weg; an einer Ecke, wo sich zwei
      Überstände treffen, bekommt der erste das gemeinsame Stück.
    - Die Verlängerung liegt in der Ebene der Platte; die Platte bleibt flach (Kontur für den Laser).
    """
    # Erst alle Verlängerungen bestimmen, dann pro Platte einmal vereinigen (schneller als pro
    # Verbindung). Belegt sind die Teile vor dem Verbinden und die schon bestimmten Verlängerungen;
    # ihre Bounding Boxes werden einmal berechnet.
    occupied = [(shape.BoundBox, shape) for shape in originals.values()]
    slabs = {key: [] for key in plates}
    for name_a, name_b, _, overhang in joints:
        if overhang <= 0:
            continue
        overlap = originals[name_a].common(originals[name_b])
        if overlap.Volume < VOLUME_TOL:
            continue
        for owner, other in ((name_a, name_b), (name_b, name_a)):
            for slab in _overhang_slabs(plates[owner], originals[owner], originals[other], overlap, overhang, occupied):
                slabs[owner].append(slab)
                occupied.append((slab.BoundBox, slab))

    plates = dict(plates)
    added = 0.0
    for key, shapes in slabs.items():
        if not shapes:
            continue
        before = plates[key].Volume
        shape = plates[key].fuse(shapes).removeSplitter()
        plates[key] = Part.Solid(shape.Solids[0]) if len(shape.Solids) == 1 else shape
        added += plates[key].Volume - before
    return plates, added


def _thin_axis(shape: Part.Shape) -> int:
    """Achse (0 = x, 1 = y, 2 = z), in der eine Platte so dick wie das Material ist."""
    bb = shape.BoundBox
    sizes = [bb.XLength, bb.YLength, bb.ZLength]
    return sizes.index(min(sizes))


def _boxes_overlap(bb1, bb2) -> bool:
    """True, wenn sich zwei Bounding Boxes mit Volumen überschneiden (Berühren zählt nicht)."""
    return (bb1.XMin < bb2.XMax and bb2.XMin < bb1.XMax and bb1.YMin < bb2.YMax and bb2.YMin < bb1.YMax
            and bb1.ZMin < bb2.ZMax and bb2.ZMin < bb1.ZMax)


def _overhang_slabs(owner: Part.Shape, owner_original: Part.Shape, other_original: Part.Shape,
                    overlap: Part.Shape, overhang: float, occupied: list) -> list:
    """Verlängerungen der Finger von owner in der Überlappung, durch die andere Platte hindurch.
    occupied: Liste (Bounding Box, Körper) der belegten Bereiche."""
    axis = _thin_axis(other_original)
    center = lambda bb: (bb.XMin + bb.XMax, bb.YMin + bb.YMax, bb.ZMin + bb.ZMax)[axis] / 2
    outward = 1 if center(overlap.BoundBox) >= center(owner_original.BoundBox) else -1   # weg von owner
    fingers = owner.common(overlap)                    # die Finger, die owner hier wirklich behält
    slabs = []
    for finger in fingers.Solids:
        bb = finger.BoundBox
        low, high = [bb.XMin, bb.YMin, bb.ZMin], [bb.XMax, bb.YMax, bb.ZMax]
        if outward > 0:
            low[axis], high[axis] = high[axis], high[axis] + overhang
        else:
            low[axis], high[axis] = low[axis] - overhang, low[axis]
        slab = Part.makeBox(*(h - l for l, h in zip(low, high)), App.Vector(*low))
        slab_bb = slab.BoundBox
        for shape_bb, shape in occupied:
            if _boxes_overlap(shape_bb, slab_bb):
                slab = slab.cut(shape)
        if slab.Volume > VOLUME_TOL:
            slabs.append(slab)
    return slabs
