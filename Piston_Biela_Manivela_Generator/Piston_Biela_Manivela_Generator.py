"""Referencias y rig hidraulico con joints o locators para Maya.

Uso desde una carpeta incluida en sys.path:
    import Piston_Biela_Manivela_Generator as pbm
    pbm.show()
"""

from pathlib import Path

from contextlib import contextmanager

import maya.cmds as cmds


@contextmanager
def _layout(command, **kwargs):
    """Restaura el parent de Maya tras construir cada bloque de controles."""
    previous = cmds.setParent(query=True)
    control = command(**kwargs)
    try:
        yield control
    finally:
        cmds.setParent(previous)


WINDOW_NAME = "pistonBielaManivelaGeneratorWindow"
TITLE = "Piston_Biela_Manivela_Generator"
VERSION = "1"
IMAGE_WIDTH = 480
IMAGE_HEIGHT = 270
MIN_WINDOW_WIDTH = 300
MAX_WINDOW_WIDTH = 800


def _qt_modules():
    """Qt integrado en Maya: Qt6 actual y Qt5 para versiones anteriores."""
    try:
        from PySide6 import QtCore, QtGui, QtWidgets
        from shiboken6 import wrapInstance, getCppPointer
    except ImportError:
        from PySide2 import QtCore, QtGui, QtWidgets
        from shiboken2 import wrapInstance, getCppPointer
    return QtCore, QtGui, QtWidgets, wrapInstance, getCppPointer


def _create_reference_view():
    """Inserta una imagen proporcional en el layout Maya actual."""
    from maya import OpenMayaUI
    QtCore, QtGui, QtWidgets, wrapInstance, getCppPointer = _qt_modules()

    class ReferenceView(QtWidgets.QWidget):
        def __init__(self, parent):
            super().__init__(parent)
            self.setObjectName("mechanismReferenceView")
            self._pixmap = QtGui.QPixmap()
            self._message = ""
            self.setMinimumWidth(1)
            self.setSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Fixed)
            self.setFixedHeight(IMAGE_HEIGHT)

        def sizeHint(self):
            return QtCore.QSize(320, 180)

        def set_reference(self, path, message):
            self._pixmap = QtGui.QPixmap(str(path)) if path else QtGui.QPixmap()
            self._message = message
            self.update()

        def resizeEvent(self, event):
            height = max(1, round(self.width() * IMAGE_HEIGHT / IMAGE_WIDTH))
            if self.height() != height:
                self.setFixedHeight(height)
            super().resizeEvent(event)

        def paintEvent(self, event):
            painter = QtGui.QPainter(self)
            painter.fillRect(self.rect(), QtGui.QColor(41, 46, 51))
            if self._pixmap.isNull():
                painter.setPen(self.palette().color(QtGui.QPalette.WindowText))
                painter.drawText(self.rect().adjusted(8, 8, -8, -8),
                                 QtCore.Qt.AlignCenter | QtCore.Qt.TextWordWrap, self._message)
            else:
                size = self._pixmap.size().scaled(self.size(), QtCore.Qt.KeepAspectRatio)
                target = QtCore.QRect((self.width() - size.width()) // 2,
                                     (self.height() - size.height()) // 2, size.width(), size.height())
                painter.setRenderHint(QtGui.QPainter.SmoothPixmapTransform, True)
                painter.drawPixmap(target, self._pixmap)
            painter.end()

    parent_pointer = OpenMayaUI.MQtUtil.getCurrentParent()
    view = ReferenceView(wrapInstance(int(parent_pointer), QtWidgets.QWidget))
    OpenMayaUI.MQtUtil.addWidgetToMayaLayout(int(getCppPointer(view)[0]), int(parent_pointer))
    return view


def _find_project_directory():
    """Busca el modulo importado o su archivo asociado en el Script Editor."""
    source_file = globals().get("__file__")
    if source_file and Path(source_file).is_file():
        return Path(source_file).resolve().parent

    candidates = set()
    for control in cmds.lsUI(type="cmdScrollFieldExecuter", long=True) or []:
        try:
            filename = cmds.cmdScrollFieldExecuter(control, query=True, filename=True)
            if not filename:
                continue
            path = Path(filename)
            if path.name.lower() != (TITLE + ".py").lower() or not path.is_file():
                continue
            directory = path.resolve().parent
            if cmds.cmdScrollFieldExecuter(control, query=True, hasFocus=True):
                return directory
            candidates.add(directory)
        except (RuntimeError, TypeError):
            # Algunas versiones no exponen el archivo asociado al control.
            continue
    if len(candidates) == 1:
        return candidates.pop()
    return None


PROJECT_DIRECTORY = _find_project_directory()
ASSET_DIRECTORY = PROJECT_DIRECTORY / "images" if PROJECT_DIRECTORY else None

MODES = {
    "Biela_Manivela_Centrado": {
        "rig_name": "Biela_Manivela_Centered",
        "image": "Centrado.png",
        "description": "La guia del piston pasa por el centro de la manivela.",
    },
    "Biela_Manivela_Descentrado": {
        "rig_name": "Biela_Manivela_Decentered",
        "image": "Descentrado.png",
        "description": "La guia del piston esta desplazada respecto al centro de la manivela.",
    },
    "Piston_Hidraulico": {
        "rig_name": "Hidraulic_Piston",
        "image": "Piston_Hidraulico.png",
        "description": "Coloca la raiz y el extremo del piston hidraulico.",
    },
}


def set_name(rigName, sufix, prefix=""):
    """Compone el nombre final de un elemento del rig."""
    base = rigName + "_" + sufix
    return prefix.rstrip("_") + "_" + base if prefix else base


def add_control_pivot(control):
    """Duplica solo el transform como Pivot y deja el CC con canales neutros."""
    name = control.rsplit("|", 1)[-1] + "_Pivot"
    pivot = cmds.duplicate(control, parentOnly=True, name=name)[0]
    pivot = cmds.ls(pivot, long=True)[0]
    control = cmds.parent(control, pivot, absolute=True)[0]
    control = cmds.ls(control, long=True)[0]
    cmds.setAttr(control + ".translate", 0, 0, 0, type="double3")
    cmds.setAttr(control + ".rotate", 0, 0, 0, type="double3")
    cmds.setAttr(control + ".scale", 1, 1, 1, type="double3")
    return control, pivot


def connect_cube_display_size(control, size_attribute, created):
    """Dimensiona la geometria del cubo sin escalar el transform ni sus hijos."""
    name = control.rsplit("|", 1)[-1]
    shape = cmds.listRelatives(control, shapes=True, fullPath=True, type="mesh")[0]
    # Maya reciente usa multDL; conservar compatibilidad con versiones anteriores.
    size_type = "multDL" if "multDL" in cmds.allNodeTypes() else "multDoubleLinear"
    size = cmds.createNode(size_type, name=name + "_DisplaySize")
    created.append(size)
    cmds.setAttr(size + ".input1", 0.25)
    cmds.connectAttr(size_attribute, size + ".input2")
    cube = cmds.createNode("polyCube", name=name + "_DisplayCube")
    created.append(cube)
    for dimension in ("width", "height", "depth"):
        cmds.connectAttr(size + ".output", cube + "." + dimension)
    cmds.connectAttr(cube + ".output", shape + ".inMesh")


def hide_auxiliary_locators(setup, controls):
    """Oculta las formas auxiliares, conservando visibles Setup y los CC."""
    visible_shapes = set(cmds.listRelatives(setup, shapes=True, fullPath=True,
                                           type="locator") or [])
    for control in controls:
        visible_shapes.update(cmds.listRelatives(control, shapes=True, fullPath=True,
                                                type="locator") or [])
    for shape in cmds.listRelatives(setup, allDescendents=True, fullPath=True,
                                   type="locator") or []:
        cmds.setAttr(shape + ".visibility", shape in visible_shapes)


def build_centered_joints(kit, rigName, isBakeSet=False):
    """Primer tramo: cadenas de manivela y biela con los transforms de referencia."""
    if not validate_reference_kit(kit, "Biela_Manivela_Centrado"):
        raise ValueError("Se necesita un kit de biela-manivela centrado completo.")
    references = {
        role: cmds.listConnections(kit + "." + role, source=True, destination=False)[0]
        for role in ("maniCenter", "mani", "pistonPivot")
    }
    center_pos = cmds.xform(references["maniCenter"], query=True, worldSpace=True, translation=True)
    radius_pos = cmds.xform(references["mani"], query=True, worldSpace=True, translation=True)
    if sum((b - a) ** 2 for a, b in zip(center_pos, radius_pos)) < 1e-12:
        raise ValueError("Manivela_Center y Manivela_Radius deben estar en posiciones distintas.")
    pivot_pos = cmds.xform(references["pistonPivot"], query=True, worldSpace=True, translation=True)
    if sum((b - a) ** 2 for a, b in zip(radius_pos, pivot_pos)) < 1e-12:
        raise ValueError("Manivela_Radius y Biela_Pivot deben estar en posiciones distintas.")
    padreRig = None
    RigParent = None
    extra_nodes = []
    cmds.undoInfo(openChunk=True, chunkName="Construir biela manivela centrada joints")
    try:
        padreRig = cmds.createNode("transform", name=set_name(rigName, "Setup"), skipSelect=True)
        padreRig = cmds.ls(padreRig, long=True)[0]
        cmds.matchTransform(padreRig, kit, position=True, rotation=True)
        SetupParent = padreRig
        RigParent = cmds.createNode("transform", name=rigName, skipSelect=True)
        RigParent = cmds.ls(RigParent, long=True)[0]
        cmds.createNode("locator", name=RigParent.rsplit("|", 1)[-1] + "Shape",
                        parent=RigParent, skipSelect=True)
        cmds.matchTransform(RigParent, kit, rotation=True)
        cmds.xform(RigParent, worldSpace=True, translation=center_pos)

        def joint(suffix, parent, reference, copy_orientation=True):
            item = cmds.createNode("joint", name=set_name(rigName, suffix),
                                   parent=parent, skipSelect=True)
            item = cmds.ls(item, long=True)[0]
            cmds.matchTransform(item, reference, position=True, rotation=copy_orientation)
            # Guardar la orientacion de referencia en jointOrient con rotate cero.
            # Se hace antes de crear los hijos para conservar sus transforms.
            cmds.makeIdentity(item, apply=True, rotate=True)
            return item

        ManiJntRoot = joint("Mani_Jnt_Root", RigParent, references["maniCenter"], copy_orientation=False)
        ManiJntEnd = joint("Mani_Jnt_End", ManiJntRoot, references["mani"], copy_orientation=False)
        # Maya orienta X hacia el hijo a partir de sus posiciones, no de los locators.
        cmds.joint(ManiJntRoot, edit=True, orientJoint="xyz", secondaryAxisOrient="yup",
                   children=True, zeroScaleOrient=True)
        cmds.joint(ManiJntEnd, edit=True, orientJoint="none", zeroScaleOrient=True)
        ControlsParent = cmds.createNode("transform", parent=SetupParent,
                                         name=set_name(rigName, "Controls_grp", prefix="CC"), skipSelect=True)
        ControlsParent = cmds.ls(ControlsParent, long=True)[0]
        radius = sum((b - a) ** 2 for a, b in zip(center_pos, radius_pos)) ** 0.5
        CCManivela = cmds.circle(name=set_name(rigName, "Manivela", prefix="CC"),
                                 normal=(0, 0, 1), radius=radius, constructionHistory=False)[0]
        CCManivela = cmds.parent(CCManivela, ControlsParent)[0]
        cmds.matchTransform(CCManivela, ManiJntRoot, position=True, rotation=True)
        CCManivela, CCManivelaParent = add_control_pivot(CCManivela)
        CCManivelaParentConstraint = cmds.parentConstraint(
            RigParent, CCManivelaParent, maintainOffset=True,
            name=set_name(rigName, "Manivela_Pivot_ParentConstraint"))[0]
        ManiRootParentConstraint = cmds.parentConstraint(
            CCManivela, ManiJntRoot, maintainOffset=False,
            name=set_name(rigName, "Mani_Root_ParentConstraint"))[0]
        # El control se anima en Z; el joint queda libre para recibir el constraint.
        for attribute in ("rotateX", "rotateY"):
            cmds.setAttr(CCManivela + "." + attribute, lock=True)
        BielaJntRoot = joint("Biela_Jnt_Root", RigParent, references["mani"], copy_orientation=False)
        BielaJntPivot = joint("Biela_Jnt_Pivot", BielaJntRoot, references["pistonPivot"], copy_orientation=False)
        cmds.joint(BielaJntRoot, edit=True, orientJoint="xyz", secondaryAxisOrient="yup",
                   children=True, zeroScaleOrient=True)
        cmds.joint(BielaJntPivot, edit=True, orientJoint="none", zeroScaleOrient=True)
        BielaRootPointConstraint = cmds.pointConstraint(
            ManiJntEnd, BielaJntRoot, maintainOffset=False,
            name=set_name(rigName, "Biela_Root_PointConstraint"))[0]

        BielaAxisParent = cmds.createNode("transform", parent=padreRig,
                                          name=set_name(rigName, "Axis_Biela_grp"), skipSelect=True)
        BielaAxisParent = cmds.ls(BielaAxisParent, long=True)[0]
        cmds.matchTransform(BielaAxisParent, ManiJntRoot, position=True, rotation=True)
        BielaAxisPointConstraint = cmds.pointConstraint(
            ManiJntRoot, BielaAxisParent, maintainOffset=False,
            name=set_name(rigName, "Axis_Biela_PointConstraint"))[0]
        # Orientar una sola vez antes de resolver el IK, sin dependencia permanente.
        axis_direction = [b - a for a, b in zip(center_pos, pivot_pos)]
        axis_length = sum(v * v for v in axis_direction) ** 0.5
        if axis_length < 1e-6:
            raise ValueError("El centro de manivela y Biela_Pivot deben estar separados para definir el eje.")
        axis_up = (0, 0, 1) if abs(axis_direction[2] / axis_length) < 0.99 else (0, 1, 0)
        initial_axis_aim = cmds.aimConstraint(
            BielaJntPivot, BielaAxisParent, aimVector=(1, 0, 0), upVector=(0, 0, 1),
            worldUpType="vector", worldUpVector=axis_up, maintainOffset=False)[0]
        cmds.delete(initial_axis_aim)
        BielaAxisParentGrp = cmds.createNode(
            "transform", parent=SetupParent,
            name=set_name(rigName, "Axis_Biela_Parent_Grp"), skipSelect=True)
        BielaAxisParentGrp = cmds.ls(BielaAxisParentGrp, long=True)[0]
        cmds.matchTransform(BielaAxisParentGrp, BielaAxisParent, position=True, rotation=True)
        BielaAxisParent = cmds.parent(BielaAxisParent, BielaAxisParentGrp, absolute=True)[0]
        BielaAxisParent = cmds.ls(BielaAxisParent, long=True)[0]
        BielaAxisParentOrientConstraint = cmds.orientConstraint(
            RigParent, BielaAxisParentGrp, maintainOffset=True,
            name=set_name(rigName, "Axis_Biela_Parent_OrientConstraint"))[0]
        BielaLoc = cmds.createNode("transform", parent=BielaAxisParent,
                                   name=set_name(rigName, "Biela_Pivot_Loc"), skipSelect=True)
        BielaLoc = cmds.ls(BielaLoc, long=True)[0]
        cmds.createNode("locator", parent=BielaLoc,
                        name=BielaLoc.rsplit("|", 1)[-1] + "Shape", skipSelect=True)
        cmds.matchTransform(BielaLoc, BielaJntPivot, position=True)
        cmds.setAttr(BielaLoc + ".rotate", 0, 0, 0, type="double3")

        # Una sola articulacion: el solver SC no necesita un pole vector de IK.
        BielaIK, effector = cmds.ikHandle(name=set_name(rigName, "Biela_IK"),
                                         startJoint=BielaJntRoot, endEffector=BielaJntPivot,
                                         solver="ikSCsolver")
        BielaIK = "|" + BielaIK.lstrip("|")
        extra_nodes.append(BielaIK)
        BielaIK = cmds.parent(BielaIK, padreRig)[0]
        BielaIK = cmds.ls(BielaIK, long=True)[0]
        extra_nodes[-1] = BielaIK
        cmds.rename(effector, set_name(rigName, "Biela_Effector"))
        BielaIKPointConstraint = cmds.pointConstraint(
            BielaLoc, BielaIK, maintainOffset=False,
            name=set_name(rigName, "Biela_IK_PointConstraint"))[0]

        PistonJntRoot = cmds.createNode("joint", parent=BielaJntPivot,
                                        name=set_name(rigName, "Piston"), skipSelect=True)
        PistonJntRoot = cmds.ls(PistonJntRoot, long=True)[0]
        cmds.setAttr(PistonJntRoot + ".translate", 1, 0, 0, type="double3")
        # BielaLoc es el locator Biela_Pivot_Loc del mecanismo.
        # Orientar el extremo de la biela y el piston desde el locator del pivot.
        BielaPivotOrientConstraint = cmds.orientConstraint(
            BielaLoc, BielaJntPivot, maintainOffset=False,
            name=set_name(rigName, "Biela_Pivot_OrientConstraint"))[0]

        RadiusCoordLoc = cmds.createNode("transform", parent=BielaAxisParent,
                                         name=set_name(rigName, "RadiusCoord_Loc"), skipSelect=True)
        RadiusCoordLoc = cmds.ls(RadiusCoordLoc, long=True)[0]
        cmds.createNode("locator", parent=RadiusCoordLoc,
                        name=RadiusCoordLoc.rsplit("|", 1)[-1] + "Shape", skipSelect=True)
        RadiusCoordPointConstraint = cmds.pointConstraint(
            ManiJntEnd, RadiusCoordLoc, maintainOffset=False,
            name=set_name(rigName, "RadiusCoord_PointConstraint"))[0]
        # Coordenadas respecto al eje fijo: X longitudinal, Y lateral.
        def math_node(node_type, suffix):
            item = cmds.createNode(node_type, name=set_name(rigName, suffix))
            extra_nodes.append(item)
            return item

        Power2 = math_node("multiplyDivide", "Power2")
        cmds.setAttr(Power2 + ".operation", 3)
        cmds.connectAttr(BielaJntPivot + ".translateX", Power2 + ".input1X")
        cmds.setAttr(Power2 + ".input2X", 2)
        BielaMinus = math_node("plusMinusAverage", "BielaMinus")
        cmds.setAttr(BielaMinus + ".operation", 2)
        cmds.connectAttr(Power2 + ".outputX", BielaMinus + ".input1D[0]")
        RadiusCoordPower2 = math_node("multiplyDivide", "RadiusCoordPower2")
        cmds.setAttr(RadiusCoordPower2 + ".operation", 3)
        cmds.connectAttr(RadiusCoordLoc + ".translateY", RadiusCoordPower2 + ".input1X")
        cmds.setAttr(RadiusCoordPower2 + ".input2X", 2)
        cmds.connectAttr(RadiusCoordPower2 + ".outputX", BielaMinus + ".input1D[1]")
        Square2 = math_node("multiplyDivide", "Square2")
        cmds.setAttr(Square2 + ".operation", 3)
        cmds.connectAttr(BielaMinus + ".output1D", Square2 + ".input1X")
        cmds.setAttr(Square2 + ".input2X", 0.5)
        Plus = math_node("plusMinusAverage", "Plus")
        cmds.setAttr(Plus + ".operation", 1)
        cmds.connectAttr(Square2 + ".outputX", Plus + ".input1D[0]")
        cmds.connectAttr(RadiusCoordLoc + ".translateX", Plus + ".input1D[1]")
        cmds.connectAttr(Plus + ".output1D", BielaLoc + ".translateX")
        # Ocultar solo las formas auxiliares para conservar visibles sus jerarquias.
        hide_auxiliary_locators(padreRig, ())
        cmds.setAttr(BielaIK + ".visibility", False)
        bake_nodes = {}
        if isBakeSet:
            BakeSet = cmds.sets([ManiJntRoot, BielaJntRoot, BielaJntPivot],
                                name=set_name(rigName, "Bake_Set"))
            extra_nodes.append(BakeSet)
            bake_nodes["BakeSet"] = BakeSet
        return dict(padreRig=padreRig, setupLoc=padreRig,
                    SetupParent=SetupParent, RigParent=RigParent,
                    ControlsParent=ControlsParent, CCManivela=CCManivela,
                    CCManivelaParent=CCManivelaParent,
                    CCManivelaParentConstraint=CCManivelaParentConstraint,
                    ManiRootParentConstraint=ManiRootParentConstraint,
                    ManiJntRoot=ManiJntRoot, ManiJntEnd=ManiJntEnd,
                    BielaJntRoot=BielaJntRoot, BielaJntPivot=BielaJntPivot,
                    PistonJntRoot=PistonJntRoot,
                    BielaPivotOrientConstraint=BielaPivotOrientConstraint,
                    BielaRootPointConstraint=BielaRootPointConstraint,
                    BielaIK=BielaIK, RadiusCoordLoc=RadiusCoordLoc,
                    RadiusCoordPointConstraint=RadiusCoordPointConstraint,
                    BielaAxisParent=BielaAxisParent, BielaLoc=BielaLoc,
                    BielaAxisParentGrp=BielaAxisParentGrp,
                    BielaAxisParentOrientConstraint=BielaAxisParentOrientConstraint,
                    BielaAxisPointConstraint=BielaAxisPointConstraint,
                    BielaIKPointConstraint=BielaIKPointConstraint,
                    Power2=Power2, RadiusCoordPower2=RadiusCoordPower2,
                    BielaMinus=BielaMinus,
                    Square2=Square2, Plus=Plus, **bake_nodes)
    except Exception:
        for item in reversed(extra_nodes):
            if cmds.objExists(item):
                cmds.delete(item)
        if padreRig and cmds.objExists(padreRig):
            cmds.delete(padreRig)
        if RigParent and cmds.objExists(RigParent):
            cmds.delete(RigParent)
        raise
    finally:
        cmds.undoInfo(closeChunk=True)


def build_centered_locators(kit, rigName, isBakeSet=False):
    """Biela-manivela con X longitudinal, coordenadas locales y aim sin IK."""
    if not validate_reference_kit(kit, "Biela_Manivela_Centrado"):
        raise ValueError("Se necesita un kit de biela-manivela centrado completo.")
    refs = {role: cmds.listConnections(kit + "." + role, source=True, destination=False)[0]
            for role in ("maniCenter", "mani", "pistonPivot")}
    positions = {role: cmds.xform(ref, query=True, worldSpace=True, translation=True)
                 for role, ref in refs.items()}
    def distance(a, b):
        return sum((y - x) ** 2 for x, y in zip(a, b)) ** 0.5
    center, radius, pivot = (positions[role] for role in ("maniCenter", "mani", "pistonPivot"))
    radius_length = distance(center, radius)
    biela_length = distance(radius, pivot)
    axis_length = distance(center, pivot)
    if min(radius_length, biela_length, axis_length) < 1e-6:
        raise ValueError("Centro, radio y pivot deben definir tramos de longitud no nula.")
    setup = None
    extra_nodes = []
    result = {}
    cmds.undoInfo(openChunk=True, chunkName="Construir biela manivela centrada locators")
    try:
        def transform(key, suffix, parent=None, reference=None, locator=True, prefix=""):
            kwargs = dict(name=set_name(rigName, suffix, prefix), skipSelect=True)
            if parent:
                kwargs["parent"] = parent
            item = cmds.createNode("transform", **kwargs)
            item = cmds.ls(item, long=True)[0]
            result[key] = item
            if locator:
                cmds.createNode("locator", parent=item,
                                name=item.rsplit("|", 1)[-1] + "Shape", skipSelect=True)
            if reference:
                cmds.matchTransform(item, reference, position=True, rotation=False)
            return item

        setup = transform("setupLoc", "Setup")
        result["padreRig"] = setup
        cmds.matchTransform(setup, kit, position=True, rotation=True)
        axis = transform("RadiusCoordGrp", "RadiusCoord_Grp", setup, refs["maniCenter"], False)
        axis_up = (0, 0, 1) if abs((pivot[2] - center[2]) / axis_length) < 0.99 else (0, 1, 0)
        initial_aim = cmds.aimConstraint(
            refs["pistonPivot"], axis, aimVector=(1, 0, 0), upVector=(0, 0, 1),
            worldUpType="vector", worldUpVector=axis_up, maintainOffset=False)[0]
        cmds.delete(initial_aim)

        CCManivela = transform("CCManivela", "Manivela", setup,
                              refs["maniCenter"], False, prefix="CC")
        circle = cmds.circle(normal=(0, 0, 1), radius=radius_length,
                             constructionHistory=False, name=set_name(rigName, "CircleTemp"))[0]
        try:
            shape = cmds.listRelatives(circle, shapes=True, fullPath=True)[0]
            shape = cmds.parent(shape, CCManivela, shape=True, relative=True)[0]
            cmds.rename(shape, CCManivela.rsplit("|", 1)[-1] + "Shape")
        finally:
            cmds.delete(circle)
        initial_aim = cmds.aimConstraint(
            refs["mani"], CCManivela, aimVector=(1, 0, 0), upVector=(0, 0, 1),
            worldUpType="objectrotation", worldUpObject=axis,
            worldUpVector=(0, 0, 1), maintainOffset=False)[0]
        cmds.delete(initial_aim)
        # Guardar el reposo sin un grupo Pivot y dejar canales de control a cero.
        rest_matrix = cmds.getAttr(CCManivela + ".matrix")
        cmds.setAttr(CCManivela + ".offsetParentMatrix", *rest_matrix, type="matrix")
        cmds.setAttr(CCManivela + ".translate", 0, 0, 0, type="double3")
        cmds.setAttr(CCManivela + ".rotate", 0, 0, 0, type="double3")

        for attribute in ("rotateX", "rotateY"):
            cmds.setAttr(CCManivela + "." + attribute, lock=True)

        mani_end = transform("ManiLocEnd", "Mani_Loc_End", setup, refs["mani"])
        # Sigue la orbita del circulo; el aim controla la rotacion por separado.
        result["ManiEndParentConstraint"] = cmds.parentConstraint(
            CCManivela, mani_end, maintainOffset=True, skipRotate=("x", "y", "z"),
            name=set_name(rigName, "Mani_End_ParentConstraint"))[0]
        result["RadiusCoordGrpPointConstraint"] = cmds.pointConstraint(
            CCManivela, axis, maintainOffset=False,
            name=set_name(rigName, "RadiusCoord_Grp_PointConstraint"))[0]
        biela_loc = transform("BielaLoc", "Biela_Pivot_Loc", setup)
        # Ambos tienen Setup como padre: su matriz local define el marco del piston.
        cmds.connectAttr(axis + ".matrix", biela_loc + ".offsetParentMatrix")
        coord = transform("RadiusCoord", "RadiusCoord", axis, locator=False)
        result["RadiusCoordPointConstraint"] = cmds.pointConstraint(
            mani_end, coord, maintainOffset=False,
            name=set_name(rigName, "RadiusCoord_PointConstraint"))[0]

        # La longitud es una entrada independiente del resultado del aim.
        cmds.addAttr(setup, longName="bielaLength", attributeType="double",
                     minValue=1e-6, defaultValue=biela_length, keyable=True)
        def math_node(kind, key):
            item = cmds.createNode(kind, name=set_name(rigName, key))
            extra_nodes.append(item)
            result[key] = item
            return item
        power = math_node("multiplyDivide", "Power2")
        lateral = math_node("multiplyDivide", "RadiusCoordPower2")
        for node, source in ((power, setup + ".bielaLength"), (lateral, coord + ".translateY")):
            cmds.setAttr(node + ".operation", 3)
            cmds.connectAttr(source, node + ".input1X")
            cmds.setAttr(node + ".input2X", 2)
        minus = math_node("plusMinusAverage", "BielaMinus")
        cmds.setAttr(minus + ".operation", 2)
        cmds.connectAttr(power + ".outputX", minus + ".input1D[0]")
        cmds.connectAttr(lateral + ".outputX", minus + ".input1D[1]")
        square = math_node("multiplyDivide", "Square2")
        cmds.setAttr(square + ".operation", 3)
        cmds.setAttr(square + ".input2X", 0.5)
        cmds.connectAttr(minus + ".output1D", square + ".input1X")
        plus = math_node("plusMinusAverage", "Plus")
        cmds.setAttr(plus + ".operation", 1)
        cmds.connectAttr(square + ".outputX", plus + ".input1D[0]")
        cmds.connectAttr(coord + ".translateX", plus + ".input1D[1]")
        cmds.connectAttr(plus + ".output1D", biela_loc + ".translateX")

        result["ManiEndAimConstraint"] = cmds.aimConstraint(
            biela_loc, mani_end, aimVector=(1, 0, 0), upVector=(0, 0, 1),
            worldUpType="objectrotation", worldUpObject=axis, worldUpVector=(0, 0, 1),
            maintainOffset=False, name=set_name(rigName, "Mani_End_AimConstraint"))[0]
        hide_auxiliary_locators(setup, (mani_end, biela_loc))
        if isBakeSet:
            BakeSet = cmds.sets([CCManivela, mani_end, biela_loc],
                                name=set_name(rigName, "Bake_Set"))
            extra_nodes.append(BakeSet)
            result["BakeSet"] = BakeSet
        return result

    except Exception:
        for item in reversed(extra_nodes):
            if cmds.objExists(item):
                cmds.delete(item)
        if setup and cmds.objExists(setup):
            cmds.delete(setup)
        raise
    finally:
        cmds.undoInfo(closeChunk=True)


def build_decentered_joints(kit, rigName, isBakeSet=False):
    """Construye el mecanismo descentrado con joints e IK."""
    return _build_decentered(kit, rigName, isBakeSet=isBakeSet, use_joints=True)


def _build_decentered(kit, rigName, isBakeSet=False, use_joints=True):
    """Calculo y controles comunes a las versiones joints y locators."""
    if not validate_reference_kit(kit, "Biela_Manivela_Descentrado"):
        raise ValueError("Se necesita un kit de biela-manivela descentrado completo.")
    refs = {role: cmds.listConnections(kit + "." + role, source=True, destination=False)[0]
            for role in ("maniCenter", "mani", "bielaPivot", "sliderAxisPoint")}
    positions = {role: cmds.xform(ref, query=True, worldSpace=True, translation=True)
                 for role, ref in refs.items()}
    for start, end in (("maniCenter", "mani"), ("mani", "bielaPivot")):
        if sum((b - a) ** 2 for a, b in zip(positions[start], positions[end])) < 1e-12:
            raise ValueError("Las referencias de cada hueso deben estar separadas.")
    SetupParent = None
    RigParent = None
    BielaIK = None
    BielaEffector = None
    math_nodes = []
    cmds.undoInfo(openChunk=True, chunkName="Construir biela manivela descentrada")
    try:
        SetupParent = cmds.createNode("transform", name=set_name(rigName, "Setup"), skipSelect=True)
        SetupParent = cmds.ls(SetupParent, long=True)[0]
        if not use_joints:
            cmds.createNode("locator", parent=SetupParent,
                            name=SetupParent.rsplit("|", 1)[-1] + "Shape", skipSelect=True)
        cmds.matchTransform(SetupParent, kit, position=True, rotation=True)
        if use_joints:
            RigParent = cmds.createNode("transform", name=rigName, skipSelect=True)
            RigParent = cmds.ls(RigParent, long=True)[0]
            cmds.createNode("locator", parent=RigParent,
                            name=RigParent.rsplit("|", 1)[-1] + "Shape", skipSelect=True)
            cmds.matchTransform(RigParent, kit, position=True, rotation=True)
            cmds.xform(RigParent, worldSpace=True, translation=positions["maniCenter"])

        def bone(root_suffix, end_suffix, start_role, end_role):
            root = cmds.createNode("joint" if use_joints else "transform", name=set_name(rigName, root_suffix),
                                   parent=RigParent if use_joints else SetupParent, skipSelect=True)
            root = cmds.ls(root, long=True)[0]
            cmds.xform(root, worldSpace=True, translation=positions[start_role])
            if not use_joints:
                # Orientacion inicial por posiciones; nunca apuntar a un hijo propio.
                aim = cmds.aimConstraint(
                    refs[end_role], root, aimVector=(1, 0, 0), upVector=(0, 1, 0),
                    worldUpType="objectrotation", worldUpObject=SetupParent,
                    worldUpVector=(1, 0, 0), maintainOffset=False)[0]
                cmds.delete(aim)
            end = cmds.createNode("joint" if use_joints else "transform", name=set_name(rigName, end_suffix),
                                  parent=root, skipSelect=True)
            end = cmds.ls(end, long=True)[0]
            cmds.xform(end, worldSpace=True, translation=positions[end_role])
            if use_joints:
                cmds.joint(root, edit=True, orientJoint="xyz", secondaryAxisOrient="yup",
                           children=True, zeroScaleOrient=True)
                cmds.joint(end, edit=True, orientJoint="none", zeroScaleOrient=True)
            else:
                for item in (root, end):
                    cmds.createNode("locator", parent=item,
                                    name=item.rsplit("|", 1)[-1] + "Shape", skipSelect=True)
            return root, end

        ManiJntRoot, ManiJntEnd = bone("Mani_Root", "Mani_End", "maniCenter", "mani")
        BielaJntRoot, BielaJntEnd = bone("Biela_Root", "Biela_End",
                                        "mani", "bielaPivot")
        # X longitudinal: capturar la longitud antes del IK sin leer su resultado.
        biela_length = abs(cmds.getAttr(BielaJntEnd + ".translateX"))
        # Crear el IK con la longitud y orientacion iniciales del hueso.
        if use_joints:
            BielaIK, effector = cmds.ikHandle(name=set_name(rigName, "Biela_IK"),
                                             startJoint=BielaJntRoot, endEffector=BielaJntEnd,
                                             solver="ikSCsolver")
            BielaIK = "|" + BielaIK.lstrip("|")
            BielaIK = cmds.parent(BielaIK, SetupParent, absolute=True)[0]
            BielaIK = cmds.ls(BielaIK, long=True)[0]
            BielaEffector = cmds.rename(effector, set_name(rigName, "Biela_Effector"))
        BielaRootPointConstraint = cmds.pointConstraint(
            ManiJntEnd, BielaJntRoot, maintainOffset=False,
            name=set_name(rigName, "Biela_Root_PointConstraint"))[0]

        AxisPoint2 = cmds.createNode("transform", parent=SetupParent,
                                     name=set_name(rigName, "Slider_Axis_Point_2"), skipSelect=True)
        AxisPoint2 = cmds.ls(AxisPoint2, long=True)[0]
        cmds.createNode("locator", parent=AxisPoint2,
                        name=AxisPoint2.rsplit("|", 1)[-1] + "Shape", skipSelect=True)
        cmds.matchTransform(AxisPoint2, refs["sliderAxisPoint"], position=True, rotation=True)
        axis_nodes = {}

        def axis_node(key, suffix, parent, reference=None, locator=True):
            item = cmds.createNode("transform", parent=parent,
                                   name=set_name(rigName, suffix), skipSelect=True)
            item = cmds.ls(item, long=True)[0]
            if locator:
                cmds.createNode("locator", parent=item,
                                name=item.rsplit("|", 1)[-1] + "Shape", skipSelect=True)
            if reference:
                cmds.matchTransform(item, reference, position=True, rotation=True)
            axis_nodes[key] = item
            return item

        AxisPoint1 = axis_node("AxisPoint1", "Axis_Point_1", SetupParent, refs["bielaPivot"])
        AxisPV = axis_node("AxisPV", "Axis_Point_2_PV", SetupParent, AxisPoint2)
        cmds.move(-1, 0, 0, AxisPV, relative=True, objectSpace=True)
        # El PV comparte el padre del eje, no su rotacion resuelta por el aim.
        AxisPoint2Parent = axis_node("AxisPoint2Parent", "Axis_Point_2_Grp",
                                     SetupParent, AxisPoint2, locator=False)
        AxisPoint2 = cmds.parent(AxisPoint2, AxisPoint2Parent, absolute=True)[0]
        AxisPoint2 = cmds.ls(AxisPoint2, long=True)[0]
        AxisPV = cmds.parent(AxisPV, AxisPoint2Parent, absolute=True)[0]
        AxisPV = cmds.ls(AxisPV, long=True)[0]
        axis_nodes["AxisPV"] = AxisPV
        axis_nodes["AxisAimConstraint"] = cmds.aimConstraint(
            AxisPoint1, AxisPoint2, aimVector=(0, 1, 0), upVector=(-1, 0, 0),
            worldUpType="object", worldUpObject=AxisPV, maintainOffset=False,
            name=set_name(rigName, "Axis_AimConstraint"))[0]

        CCGrp = axis_node("CCGrp", "CC_Grp", SetupParent, locator=False)
        if use_joints:
            axis_nodes["RigParent"] = RigParent
            radius = sum((b - a) ** 2 for a, b in zip(positions["maniCenter"], positions["mani"])) ** 0.5
            CCManivela = cmds.circle(name=set_name(rigName, "Manivela", prefix="CC"),
                                     normal=(0, 1, 0), radius=radius, constructionHistory=False)[0]
            CCManivela = cmds.parent(CCManivela, CCGrp, relative=True)[0]
            cmds.matchTransform(CCManivela, ManiJntRoot, position=True, rotation=True)
            CCManivela, CCManivelaParent = add_control_pivot(CCManivela)
            axis_nodes["CCManivela"] = CCManivela
            axis_nodes["CCManivelaParent"] = CCManivelaParent
            axis_nodes["CCGrpParentConstraint"] = cmds.parentConstraint(
                RigParent, CCGrp, maintainOffset=True,
                name=set_name(rigName, "CC_Grp_ParentConstraint"))[0]
            axis_nodes["ManiRootOrientConstraint"] = cmds.orientConstraint(
                CCManivela, ManiJntRoot, maintainOffset=False,
                name=set_name(rigName, "Mani_Root_OrientConstraint"))[0]
            for channel in ("rotateX", "rotateZ"):
                cmds.setAttr(CCManivela + "." + channel, lock=True)
        if not use_joints:
            radius = sum((b - a) ** 2 for a, b in zip(positions["maniCenter"], positions["mani"])) ** 0.5
            CCMani = cmds.circle(name=set_name(rigName, "Manivela", prefix="CC"),
                                 normal=(1, 0, 0), radius=radius, constructionHistory=False)[0]
            CCMani = cmds.parent(CCMani, CCGrp, relative=True)[0]
            CCMani = cmds.ls(CCMani, long=True)[0]
            cmds.xform(CCMani, worldSpace=True, translation=positions["maniCenter"])
            CCMani, CCManiPivot = add_control_pivot(CCMani)
            axis_nodes["CCMani"] = CCMani
            axis_nodes["CCManiPivot"] = CCManiPivot
            axis_nodes["ManiRootParentConstraint"] = cmds.parentConstraint(
                CCMani, ManiJntRoot, maintainOffset=True,
                name=set_name(rigName, "Mani_Root_ParentConstraint"))[0]

        def axis_control(key, suffix, reference):
            # Cubo de lado 0.25: 25% del tamano del cubo por defecto.
            control = cmds.polyCube(name=set_name(rigName, suffix, prefix="CC"),
                                    width=0.25, height=0.25, depth=0.25,
                                    constructionHistory=False)[0]
            control = cmds.parent(control, CCGrp, relative=True)[0]
            control = cmds.ls(control, long=True)[0]
            cmds.matchTransform(control, reference, position=True, rotation=True)
            cmds.setAttr(control + ".overrideEnabled", True)
            cmds.setAttr(control + ".overrideShading", False)
            control, pivot = add_control_pivot(control)
            axis_nodes[key + "Pivot"] = pivot
            axis_nodes[key] = control
            return control

        CCAxis1 = axis_control("CCAxis1", "Axis_1", AxisPoint1)
        CCAxis2 = axis_control("CCAxis2", "Axis_2", AxisPoint2)
        axis_scale_control = CCManivela if use_joints else CCMani
        cmds.addAttr(axis_scale_control, longName="CC_Axis_Scale", attributeType="double",
                     defaultValue=1, keyable=True)
        for control in (CCAxis1, CCAxis2):
            for channel in ("scaleX", "scaleY", "scaleZ"):
                cmds.connectAttr(axis_scale_control + ".CC_Axis_Scale", control + "." + channel)
        axis_nodes["AxisPoint1PointConstraint"] = cmds.pointConstraint(
            CCAxis1, AxisPoint1, maintainOffset=False,
            name=set_name(rigName, "Axis_Point_1_PointConstraint"))[0]
        axis_nodes["AxisPoint2ParentPointConstraint"] = cmds.pointConstraint(
            CCAxis2, AxisPoint2Parent, maintainOffset=False,
            name=set_name(rigName, "Axis_Point_2_Grp_PointConstraint"))[0]

        AxisReference = axis_node("AxisReference", "Axis_Reference", AxisPoint2)
        # Dos targets con igual peso en un unico constraint: punto medio del eje.
        axis_nodes["AxisReferencePointConstraint"] = cmds.pointConstraint(
            AxisPoint1, AxisPoint2, AxisReference, maintainOffset=False, weight=1,
            name=set_name(rigName, "Axis_Reference_PointConstraint"))[0]
        ManiFollower = axis_node("ManiFollower", "Manivela_Follower", AxisReference)
        BielaPivotAux = axis_node("BielaPivotAux", "Biela_Pivot_Aux", ManiFollower)
        cmds.matchTransform(BielaPivotAux, refs["bielaPivot"], position=True, rotation=False)
        for item in (ManiFollower, BielaPivotAux):
            cmds.transformLimits(item, translationX=(0, 0), enableTranslationX=(True, True),
                                 translationZ=(0, 0), enableTranslationZ=(True, True))
        axis_nodes["ManiFollowerPointConstraint"] = cmds.pointConstraint(
            ManiJntEnd, ManiFollower, maintainOffset=False, skip=("x", "z"),
            name=set_name(rigName, "Manivela_Follower_PointConstraint"))[0]
        # Reubicar tras evaluar el follower para conservar la posicion inicial del set.
        cmds.matchTransform(BielaPivotAux, refs["bielaPivot"], position=True, rotation=False)
        if use_joints:
            axis_nodes["BielaIKPointConstraint"] = cmds.pointConstraint(
                BielaPivotAux, BielaIK, maintainOffset=False,
                name=set_name(rigName, "Biela_IK_PointConstraint"))[0]
        else:
            axis_nodes["BielaRootAimConstraint"] = cmds.aimConstraint(
                BielaPivotAux, BielaJntRoot, aimVector=(1, 0, 0), upVector=(0, 1, 0),
                worldUpType="objectrotation", worldUpObject=CCMani,
                worldUpVector=(1, 0, 0), maintainOffset=False,
                name=set_name(rigName, "Biela_Root_AimConstraint"))[0]

        def math_node(kind, key, suffix=None, source=None):
            name = (source.rsplit("|", 1)[-1] + "_Position" if source
                    else set_name(rigName, suffix))
            node = cmds.createNode(kind, name=name)
            math_nodes.append(node)
            axis_nodes[key] = node
            if source:
                cmds.connectAttr(source + ".worldMatrix[0]", node + ".inputMatrix")
            return node

        ManiEndPosition = math_node("decomposeMatrix", "ManiEndPosition", source=ManiJntEnd)
        ManiFollowerPosition = math_node("decomposeMatrix", "ManiFollowerPosition", source=ManiFollower)
        FollowerDistance = math_node("distanceBetween", "FollowerDistance", "Follower_Distance")
        cmds.connectAttr(ManiFollowerPosition + ".outputTranslate", FollowerDistance + ".point1")
        cmds.connectAttr(ManiEndPosition + ".outputTranslate", FollowerDistance + ".point2")
        Power2 = math_node("multiplyDivide", "Power2", "Power2")
        cmds.setAttr(Power2 + ".operation", 1)
        # Longitud inicial almacenada en el nodo; editar ambas X si cambia la biela.
        cmds.setAttr(Power2 + ".input1X", biela_length)
        cmds.setAttr(Power2 + ".input2X", biela_length)
        cmds.connectAttr(FollowerDistance + ".distance", Power2 + ".input1Y")
        cmds.connectAttr(FollowerDistance + ".distance", Power2 + ".input2Y")
        BielaMinusFollower = math_node("plusMinusAverage", "BielaMinusFollower", "Biela_Minus_Follower")
        cmds.setAttr(BielaMinusFollower + ".operation", 2)
        cmds.connectAttr(Power2 + ".outputX", BielaMinusFollower + ".input1D[0]")
        cmds.connectAttr(Power2 + ".outputY", BielaMinusFollower + ".input1D[1]")
        SquareRoot = math_node("multiplyDivide", "SquareRoot", "SquareRoot")
        cmds.setAttr(SquareRoot + ".operation", 3)
        cmds.setAttr(SquareRoot + ".input2X", 0.5)
        cmds.connectAttr(BielaMinusFollower + ".output1D", SquareRoot + ".input1X")
        # El destino del IK depende solo de la manivela, el eje y la longitud inicial.
        cmds.connectAttr(SquareRoot + ".outputX", BielaPivotAux + ".translateY")
        BielaPivot = axis_node("BielaPivot", "Biela_Pivot", CCGrp)
        cmds.matchTransform(BielaPivot, BielaPivotAux, position=True, rotation=True)
        BielaPivot, BielaPivotParent = add_control_pivot(BielaPivot)
        axis_nodes["BielaPivot"] = BielaPivot
        axis_nodes["BielaPivotParent"] = BielaPivotParent
        # El seguimiento mueve el padre; el locator visible conserva canales libres.
        axis_nodes["BielaPivotParentConstraint"] = cmds.parentConstraint(
            BielaPivotAux, BielaPivotParent, maintainOffset=False,
            name=set_name(rigName, "Biela_Pivot_ParentConstraint"))[0]
        if use_joints:
            # X del extremo coincide inicialmente con Y de AxisPoint1.
            cmds.matchTransform(BielaJntEnd, AxisPoint1, position=False, rotation=True)
            cmds.rotate(0, 0, 90, BielaJntEnd, relative=True, objectSpace=True)
            PistonJnt = cmds.createNode("joint", parent=BielaJntEnd,
                                        name=set_name(rigName, "Piston_Jnt"), skipSelect=True)
            PistonJnt = cmds.ls(PistonJnt, long=True)[0]
            cmds.setAttr(PistonJnt + ".translate", 1, 0, 0, type="double3")
            axis_nodes["PistonJnt"] = PistonJnt
            # Conservar la alineacion X/Y al seguir la rotacion del locator.
            axis_nodes["BielaEndOrientConstraint"] = cmds.orientConstraint(
                BielaPivot, BielaJntEnd, maintainOffset=True,
                name=set_name(rigName, "Biela_End_OrientConstraint"))[0]
            cmds.setAttr(BielaPivot + ".visibility", False)

        # Solo visibilidad de transforms: la representacion visible vive bajo CCGrp.
        for item in (AxisPoint1, AxisPoint2Parent, AxisPoint2, AxisPV,
                     AxisReference, ManiFollower, BielaPivotAux, BielaIK):
            if item:
                cmds.setAttr(item + ".visibility", False)
        if not use_joints:
            axis_nodes["ManiEndAimConstraint"] = cmds.aimConstraint(
                BielaJntEnd, ManiJntEnd, aimVector=(1, 0, 0), upVector=(0, 1, 0),
                worldUpType="objectrotation", worldUpObject=CCMani,
                worldUpVector=(1, 0, 0), maintainOffset=False,
                name=set_name(rigName, "Mani_End_AimConstraint"))[0]
            cmds.setAttr(BielaJntRoot + ".visibility", False)
            # Ocultar el dibujo de la raiz sin ocultar ManiJntEnd ni crear un grupo Display.
            for shape in cmds.listRelatives(ManiJntRoot, shapes=True, fullPath=True, type="locator") or []:
                cmds.setAttr(shape + ".visibility", False)
        if isBakeSet:
            if use_joints:
                bake_members = [ManiJntRoot, CCAxis1, CCAxis2, PistonJnt, BielaJntRoot, BielaJntEnd]
            else:
                bake_members = [ManiJntEnd, CCAxis1, CCAxis2, BielaPivot, CCMani]
            BakeSet = cmds.sets(bake_members, name=set_name(rigName, "Bake_Set"))
            math_nodes.append(BakeSet)
            axis_nodes["BakeSet"] = BakeSet
        return dict(SetupParent=SetupParent, setupLoc=SetupParent,
                    ManiJntRoot=ManiJntRoot, ManiJntEnd=ManiJntEnd,
                    BielaJntRoot=BielaJntRoot, BielaJntEnd=BielaJntEnd,
                    BielaRootPointConstraint=BielaRootPointConstraint,
                    BielaIK=BielaIK, BielaEffector=BielaEffector, AxisPoint2=AxisPoint2,
                    **axis_nodes)
    except Exception:
        for node in reversed(math_nodes):
            if cmds.objExists(node):
                cmds.delete(node)
        if BielaIK and cmds.objExists(BielaIK):
            cmds.delete(BielaIK)
        if SetupParent and cmds.objExists(SetupParent):
            cmds.delete(SetupParent)
        if RigParent and cmds.objExists(RigParent):
            cmds.delete(RigParent)
        raise
    finally:
        cmds.undoInfo(closeChunk=True)


def build_decentered_locators(kit, rigName, isBakeSet=False):
    """Construye el mecanismo descentrado con locators, sin joints ni IK."""
    return _build_decentered(kit, rigName, isBakeSet=isBakeSet, use_joints=False)


def build_hydraulic_joints(kit, rigName, isBakeSet=False):
    """Primer tramo del piston: joints, IK, controles y referencias Scalator."""
    if not validate_reference_kit(kit, "Piston_Hidraulico"):
        raise ValueError("Se necesita un kit de piston hidraulico completo.")
    root_ref = cmds.listConnections(kit + ".pistonRoot", source=True, destination=False)[0]
    end_ref = cmds.listConnections(kit + ".pistonEnd", source=True, destination=False)[0]
    root_pos = cmds.xform(root_ref, query=True, worldSpace=True, translation=True)
    end_pos = cmds.xform(end_ref, query=True, worldSpace=True, translation=True)
    direction = [b - a for a, b in zip(root_pos, end_pos)]
    length = sum(v * v for v in direction) ** 0.5
    if length < 1e-6:
        raise ValueError("Root y End deben estar en posiciones distintas.")
    up = (0, 1, 0) if abs(direction[1] / length) < 0.99 else (0, 0, 1)
    created = []
    result = {}
    cmds.undoInfo(openChunk=True, chunkName="Construir piston hidraulico joints")
    try:
        def node(kind, suffix, parent=None, position=None, prefix=""):
            options = dict(name=set_name(rigName, suffix, prefix), skipSelect=True)
            if parent:
                options["parent"] = parent
            item = cmds.createNode("joint" if kind == "joint" else "transform", **options)
            item = cmds.ls(item, long=True)[0]
            created.append(item)
            if kind == "cube":
                cube = cmds.polyCube(width=0.25, height=0.25, depth=0.25,
                                     constructionHistory=False)[0]
                try:
                    shape = cmds.listRelatives(cube, shapes=True, fullPath=True)[0]
                    shape = cmds.parent(shape, item, shape=True, relative=True)[0]
                    cmds.rename(shape, item.rsplit("|", 1)[-1] + "Shape")
                finally:
                    cmds.delete(cube)
                cmds.setAttr(item + ".overrideEnabled", True)
                cmds.setAttr(item + ".overrideShading", False)
            if kind == "locator":
                cmds.createNode("locator", name=item.rsplit("|", 1)[-1] + "Shape",
                                parent=item, skipSelect=True)
            if position is not None:
                cmds.xform(item, worldSpace=True, translation=position)
            return item

        def orient(joint, target):
            constraint = cmds.aimConstraint(target, joint, aimVector=(1, 0, 0),
                                            upVector=(0, 1, 0), worldUpType="vector",
                                            worldUpVector=up)[0]
            cmds.delete(constraint)
            cmds.makeIdentity(joint, apply=True, rotate=True)

        setupLoc = node("group", "Setup", position=root_pos)
        SetupParent = setupLoc
        RigParent = cmds.createNode("transform", name=rigName, skipSelect=True)
        RigParent = cmds.ls(RigParent, long=True)[0]
        created.append(RigParent)
        cmds.createNode("locator", name=RigParent.rsplit("|", 1)[-1] + "Shape",
                        parent=RigParent, skipSelect=True)
        cmds.xform(RigParent, worldSpace=True, translation=root_pos)
        SetupParentConstraint = cmds.parentConstraint(
            RigParent, SetupParent, maintainOffset=True,
            name=set_name(rigName, "Setup_ParentConstraint"))[0]
        cmds.addAttr(RigParent, longName="CC_Axis_Scale", attributeType="double",
                     defaultValue=1, keyable=True)
        jntPistonRoot = node("joint", "Root", RigParent, root_pos)
        orient(jntPistonRoot, end_ref)
        jntPistonEnd = node("joint", "End", jntPistonRoot, end_pos)
        jntPistonHead = node("joint", "Head", jntPistonRoot, end_pos)
        orient(jntPistonHead, root_ref)
        jntPistonScalator = node("joint", "Scalator", jntPistonHead, end_pos)
        JntPistonScalatorEnd = node("joint", "Scalator_End", jntPistonScalator, root_pos)
        # Hereda la orientacion de Head: X apunta hacia Root.
        pistonIK, effector = cmds.ikHandle(name=set_name(rigName, "IK"),
                                         startJoint=jntPistonRoot, endEffector=jntPistonEnd,
                                         solver="ikRPsolver")
        # ikHandle nace en la raiz del DAG; su nombre corto puede coincidir
        # con el de otro IK ya agrupado dentro de un Setup anterior.
        pistonIK = "|" + pistonIK.lstrip("|")
        created.append(pistonIK)
        pistonIK = cmds.parent(pistonIK, setupLoc)[0]
        pistonIK = cmds.ls(pistonIK, long=True)[0]
        created[-1] = pistonIK
        cmds.setAttr(pistonIK + ".visibility", False)
        cmds.rename(effector, set_name(rigName, "Effector"))

        controlGrp = node("group", "Control_grp", setupLoc)
        CCPistonRoot = node("cube", "Root", controlGrp, prefix="CC")
        cmds.matchTransform(CCPistonRoot, jntPistonRoot, position=True, rotation=True)
        CCPistonHead = node("cube", "Head", controlGrp, prefix="CC")
        cmds.matchTransform(CCPistonHead, jntPistonHead, position=True, rotation=True)
        CCPistonRoot, CCPistonRootPivot = add_control_pivot(CCPistonRoot)
        created.append(CCPistonRootPivot)
        CCPistonHead, CCPistonHeadPivot = add_control_pivot(CCPistonHead)
        created.append(CCPistonHeadPivot)
        for control in (CCPistonRoot, CCPistonHead):
            connect_cube_display_size(control, RigParent + ".CC_Axis_Scale", created)
        # El PV depende del control independiente, no del joint resuelto por IK.
        pistonPV = node("locator", "PV", CCPistonRoot)
        cmds.setAttr(pistonPV + ".translate", 0, 0, -1, type="double3")
        pistonPVConstraint = cmds.poleVectorConstraint(
            pistonPV, pistonIK, name=set_name(rigName, "PV_Constraint"),
        )[0]
        cmds.pointConstraint(CCPistonRoot, jntPistonRoot, maintainOffset=False,
                             name=set_name(rigName, "Root_PointConstraint"))
        cmds.pointConstraint(CCPistonHead, pistonIK, maintainOffset=False,
                             name=set_name(rigName, "IK_PointConstraint"))
        headPointConstraint = cmds.pointConstraint(
            CCPistonHead, jntPistonHead, maintainOffset=False,
            name=set_name(rigName, "Head_PointConstraint"),
        )[0]
        scalatorParent = node("group", "Scalator", CCPistonHead)
        scalatorOrientConstraint = cmds.orientConstraint(
            jntPistonRoot, scalatorParent, maintainOffset=False,
            name=set_name(rigName, "Scalator_OrientConstraint"),
        )[0]
        scalatorInit = node("group", "Scalator_Init", scalatorParent)
        scalatorEnd = node("group", "Scalator_End", scalatorParent, root_pos)
        initial_distance = cmds.getAttr(scalatorEnd + ".translateX")
        if abs(initial_distance) < 1e-6:
            raise ValueError("La distancia inicial X de Scalator_End no puede ser cero.")
        ScalatorDivider = cmds.createNode(
            "multiplyDivide", name=set_name(rigName, "DistanceDivider", prefix="Scalator"),
        )
        created.append(ScalatorDivider)
        cmds.setAttr(ScalatorDivider + ".operation", 2)
        cmds.setAttr(ScalatorDivider + ".input2X", initial_distance)
        cmds.connectAttr(scalatorEnd + ".translateX", ScalatorDivider + ".input1X")
        cmds.connectAttr(ScalatorDivider + ".outputX", jntPistonScalator + ".scaleX")
        scalatorPointConstraint = cmds.pointConstraint(
            jntPistonRoot, scalatorEnd, maintainOffset=False,
            name=set_name(rigName, "Scalator_End_PointConstraint"),
        )[0]
        cmds.setAttr(jntPistonRoot + ".radius", 3)
        cmds.setAttr(jntPistonHead + ".radius", 2)
        result.update(setupLoc=setupLoc, SetupParent=SetupParent, RigParent=RigParent,
                      SetupParentConstraint=SetupParentConstraint, jntPistonRoot=jntPistonRoot,
                      jntPistonEnd=jntPistonEnd, jntPistonHead=jntPistonHead,
                      jntPistonScalator=jntPistonScalator,
                      JntPistonScalatorEnd=JntPistonScalatorEnd, pistonPV=pistonPV,
                      pistonIK=pistonIK, controlGrp=controlGrp,
                      CCPistonRoot=CCPistonRoot, CCPistonHead=CCPistonHead,
                      scalatorParent=scalatorParent, scalatorInit=scalatorInit,
                      scalatorEnd=scalatorEnd, pistonPVConstraint=pistonPVConstraint,
                      headPointConstraint=headPointConstraint,
                      scalatorOrientConstraint=scalatorOrientConstraint,
                      scalatorPointConstraint=scalatorPointConstraint,
                      ScalatorDivider=ScalatorDivider)
        result.update(CCPistonRootPivot=CCPistonRootPivot, CCPistonHeadPivot=CCPistonHeadPivot)
        hide_auxiliary_locators(setupLoc, (CCPistonRoot, CCPistonHead))
        if isBakeSet:
            BakeSet = cmds.sets([jntPistonRoot, jntPistonHead, jntPistonScalator],
                                name=set_name(rigName, "Bake_Set"))
            created.append(BakeSet)
            result["BakeSet"] = BakeSet
        return result
    except Exception:
        for item in reversed(created):
            if cmds.objExists(item):
                cmds.delete(item)
        raise
    finally:
        cmds.undoInfo(closeChunk=True)


def build_hydraulic_locators(kit, rigName, isBakeSet=False):
    """Piston sin joints ni IK; eje longitudinal Y y escala relativa a reposo."""
    if not validate_reference_kit(kit, "Piston_Hidraulico"):
        raise ValueError("Se necesita un kit de piston hidraulico completo.")
    root_ref = cmds.listConnections(kit + ".pistonRoot", source=True, destination=False)[0]
    end_ref = cmds.listConnections(kit + ".pistonEnd", source=True, destination=False)[0]
    root_pos = cmds.xform(root_ref, query=True, worldSpace=True, translation=True)
    end_pos = cmds.xform(end_ref, query=True, worldSpace=True, translation=True)
    direction = [b - a for a, b in zip(root_pos, end_pos)]
    length = sum(v * v for v in direction) ** 0.5
    if length < 1e-6:
        raise ValueError("Root y End deben estar en posiciones distintas.")
    up = (0, 0, 1) if abs(direction[2] / length) < 0.99 else (1, 0, 0)
    created = []
    cmds.undoInfo(openChunk=True, chunkName="Construir piston hidraulico locators")
    try:
        def node(kind, suffix, parent=None, position=None, prefix=""):
            options = dict(name=set_name(rigName, suffix, prefix), skipSelect=True)
            if parent:
                options["parent"] = parent
            item = cmds.createNode("transform", **options)
            item = cmds.ls(item, long=True)[0]
            created.append(item)
            if kind == "cube":
                cube = cmds.polyCube(width=0.25, height=0.25, depth=0.25,
                                     constructionHistory=False)[0]
                try:
                    shape = cmds.listRelatives(cube, shapes=True, fullPath=True)[0]
                    shape = cmds.parent(shape, item, shape=True, relative=True)[0]
                    cmds.rename(shape, item.rsplit("|", 1)[-1] + "Shape")
                finally:
                    cmds.delete(cube)
                cmds.setAttr(item + ".overrideEnabled", True)
                cmds.setAttr(item + ".overrideShading", False)
            if kind == "locator":
                cmds.createNode("locator", name=item.rsplit("|", 1)[-1] + "Shape",
                                parent=item, skipSelect=True)
            if position is not None:
                cmds.xform(item, worldSpace=True, translation=position)
            return item

        setupLoc = node("locator", "Setup", position=root_pos)
        pistonRoot = node("locator", "Root", setupLoc, root_pos)
        initial_aim = cmds.aimConstraint(end_ref, pistonRoot, aimVector=(0, 1, 0),
                                         upVector=(0, 0, 1), worldUpType="vector",
                                         worldUpVector=up)[0]
        cmds.delete(initial_aim)
        controlGrp = node("group", "Control_grp", setupLoc)
        CCPistonRoot = node("cube", "Root", controlGrp, prefix="CC")
        cmds.matchTransform(CCPistonRoot, pistonRoot, position=True, rotation=True)
        CCPistonHead = node("cube", "Head", controlGrp, end_pos, prefix="CC")
        cmds.matchTransform(CCPistonHead, pistonRoot, rotation=True)
        CCPistonRoot, CCPistonRootPivot = add_control_pivot(CCPistonRoot)
        created.append(CCPistonRootPivot)
        CCPistonHead, CCPistonHeadPivot = add_control_pivot(CCPistonHead)
        created.append(CCPistonHeadPivot)
        cmds.addAttr(setupLoc, longName="CC_Axis_Sale", attributeType="double",
                     defaultValue=1, keyable=True)
        for control in (CCPistonRoot, CCPistonHead):
            connect_cube_display_size(control, setupLoc + ".CC_Axis_Sale", created)
        pistonPV = node("locator", "PV", CCPistonRoot)
        cmds.setAttr(pistonPV + ".translate", 0, 0, -1, type="double3")
        rootPointConstraint = cmds.pointConstraint(
            CCPistonRoot, pistonRoot, maintainOffset=False,
            name=set_name(rigName, "Root_PointConstraint"))[0]
        # El PV independiente del locator resuelto fija el lateral negativo Z.
        rootAimConstraint = cmds.aimConstraint(
            CCPistonHead, pistonRoot, aimVector=(0, 1, 0), upVector=(0, 0, -1),
            worldUpType="object", worldUpObject=pistonPV, maintainOffset=False,
            name=set_name(rigName, "Root_AimConstraint"))[0]
        pistonEnd = node("locator", "End", pistonRoot, end_pos)
        endPointConstraint = cmds.pointConstraint(
            CCPistonHead, pistonEnd, maintainOffset=False,
            name=set_name(rigName, "End_PointConstraint"))[0]
        ScalatorLoc = node("group", "Scalator", pistonEnd)
        scalatorParent = node("group", "Scalator", CCPistonHead)
        scalatorOrientConstraint = cmds.orientConstraint(
            pistonRoot, scalatorParent, maintainOffset=False,
            name=set_name(rigName, "Scalator_OrientConstraint"))[0]
        scalatorInit = node("group", "Scalator_Init", scalatorParent)
        scalatorEnd = node("group", "Scalator_End", scalatorParent, root_pos)
        scalatorPointConstraint = cmds.pointConstraint(
            pistonRoot, scalatorEnd, maintainOffset=False,
            name=set_name(rigName, "Scalator_End_PointConstraint"))[0]
        initial_distance = cmds.getAttr(scalatorEnd + ".translateY")
        if abs(initial_distance) < 1e-6:
            raise ValueError("La distancia inicial Y de Scalator_End no puede ser cero.")
        ScalatorDivider = cmds.createNode(
            "multiplyDivide", name=set_name(rigName, "DistanceDivider", prefix="Scalator"))
        created.append(ScalatorDivider)
        cmds.setAttr(ScalatorDivider + ".operation", 2)
        cmds.setAttr(ScalatorDivider + ".input2Y", initial_distance)
        cmds.connectAttr(scalatorEnd + ".translateY", ScalatorDivider + ".input1Y")
        cmds.connectAttr(ScalatorDivider + ".outputY", ScalatorLoc + ".scaleY")
        hide_auxiliary_locators(setupLoc, (CCPistonRoot, CCPistonHead))
        bake_nodes = {}
        if isBakeSet:
            BakeSet = cmds.sets([pistonRoot, pistonEnd, ScalatorLoc],
                                name=set_name(rigName, "Bake_Set"))
            created.append(BakeSet)
            bake_nodes["BakeSet"] = BakeSet
        return dict(setupLoc=setupLoc, pistonRoot=pistonRoot, pistonEnd=pistonEnd,
                    CCPistonRootPivot=CCPistonRootPivot, CCPistonHeadPivot=CCPistonHeadPivot,
                    pistonPV=pistonPV,
                    ScalatorLoc=ScalatorLoc, controlGrp=controlGrp,
                    CCPistonRoot=CCPistonRoot, CCPistonHead=CCPistonHead,
                    scalatorParent=scalatorParent, scalatorInit=scalatorInit,
                    scalatorEnd=scalatorEnd, ScalatorDivider=ScalatorDivider,
                    rootPointConstraint=rootPointConstraint, rootAimConstraint=rootAimConstraint,
                    endPointConstraint=endPointConstraint,
                    scalatorOrientConstraint=scalatorOrientConstraint,
                    scalatorPointConstraint=scalatorPointConstraint, **bake_nodes)
    except Exception:
        for item in reversed(created):
            if cmds.objExists(item):
                cmds.delete(item)
        raise
    finally:
        cmds.undoInfo(closeChunk=True)


def create_reference_kit(mode):
    """Crea locators en coordenadas locales bajo un kit situado en el origen."""
    if mode not in MODES:
        raise ValueError("Modalidad desconocida: {}".format(mode))
    kit = None
    auxiliary_nodes = []
    cmds.undoInfo(openChunk=True, chunkName="Crear kit de referencias")
    try:
        def locator(name, parent=None, position=(0, 0, 0)):
            options = {"name": name, "skipSelect": True}
            if parent:
                options["parent"] = parent
            node = cmds.createNode("transform", **options)
            node = cmds.ls(node, long=True)[0]
            cmds.createNode("locator", name=name + "Shape", parent=node, skipSelect=True)
            cmds.setAttr(node + ".translate", *position, type="double3")
            return node

        kit_names = {"Piston_Hidraulico": "Piston_Hidraulico_Kit",
                     "Biela_Manivela_Centrado": "Biela_Manivela_Kit",
                     "Biela_Manivela_Descentrado": "Biela_Manivela_Descentrado_Kit"}
        kit = locator(kit_names[mode])
        cmds.addAttr(kit, longName="modalidad", dataType="string")
        cmds.setAttr(kit + ".modalidad", mode, type="string", lock=True)
        if mode == "Piston_Hidraulico":
            references = {
                "pistonRoot": locator("Piston_Hidraulico_Root", kit),
                "pistonEnd": locator("Piston_Hidraulico_End", kit, (0, 3, 0)),
            }
        else:
            centered = mode == "Biela_Manivela_Centrado"
            center = locator("Manivela_Center" if centered else "Manivela_Center_Loc", kit)
            references = {
                "maniCenter": center,
                "mani": locator("Manivela_Radius" if centered else "Manivela_End_Loc", center, (0, 3, 0)),
            }
            if centered:
                references["pistonPivot"] = locator("Biela_Pivot", kit, (0, 9, 0))
            else:
                references["bielaPivot"] = locator("Biela_Pivot_Loc", kit, (0, 9, -3))
                references["sliderAxisPoint"] = locator("Slider_Axis_Point_Loc", kit, (0, 6, -3))
                guide = cmds.curve(name="Slider_Axis_Guide_Crv", degree=1,
                                   point=[(0, 6, -3), (0, 9, -3)])
                auxiliary_nodes.append(guide)
                guide = cmds.parent(guide, kit, absolute=True)[0]
                guide = cmds.ls(guide, long=True)[0]
                auxiliary_nodes[-1] = guide
                # Los clusters reciben el movimiento global de los locators.
                # La curva no lo hereda otra vez desde el kit.
                cmds.setAttr(guide + ".inheritsTransform", False)
                for index, role in enumerate(("sliderAxisPoint", "bielaPivot")):
                    cluster, handle = cmds.cluster(
                        guide + ".cv[{}]".format(index), relative=False, bindState=True,
                        name="Slider_Axis_{}_Cluster".format(index))
                    auxiliary_nodes.extend((cluster, handle))
                    handle = cmds.parent(handle, references[role], absolute=True)[0]
                    auxiliary_nodes[-1] = cmds.ls(handle, long=True)[0]
                    cmds.setAttr(handle + ".visibility", False)
        # Las conexiones conservan la asignacion aunque se renombren los locators.
        for role, node in references.items():
            cmds.addAttr(kit, longName=role, attributeType="message")
            cmds.connectAttr(node + ".message", kit + "." + role)
        return kit
    except Exception:
        for item in reversed(auxiliary_nodes):
            if cmds.objExists(item):
                cmds.delete(item)
        if kit and cmds.objExists(kit):
            cmds.delete(kit)
        raise
    finally:
        cmds.undoInfo(closeChunk=True)


def validate_reference_kit(kit, expected_mode=None):
    """Valida identidad, referencias y jerarquia, sin exigir posiciones iniciales."""
    aliases = {"Centrado": "Biela_Manivela_Centrado",
               "Descentrado": "Biela_Manivela_Descentrado"}
    roles = {
        "Biela_Manivela_Centrado": ("maniCenter", "mani", "pistonPivot"),
        "Biela_Manivela_Descentrado": ("maniCenter", "mani", "bielaPivot", "sliderAxisPoint"),
        "Piston_Hidraulico": ("pistonRoot", "pistonEnd"),
    }
    try:
        matches = cmds.ls(kit, long=True) if kit else []
        if len(matches) != 1:
            return None
        kit = matches[0]
        if not cmds.attributeQuery("modalidad", node=kit, exists=True):
            return None
        mode = cmds.getAttr(kit + ".modalidad")
        mode = aliases.get(mode, mode)
        if mode not in roles or (expected_mode and mode != expected_mode):
            return None
        if not cmds.listRelatives(kit, shapes=True, type="locator"):
            return None
        references = {}
        for role in roles[mode]:
            if not cmds.attributeQuery(role, node=kit, exists=True):
                return None
            nodes = cmds.listConnections(kit + "." + role, source=True, destination=False) or []
            if len(nodes) != 1:
                return None
            node = cmds.ls(nodes[0], long=True)[0]
            if not cmds.listRelatives(node, shapes=True, type="locator"):
                return None
            references[role] = node
        if len(set(references.values())) != len(references):
            return None
        for role, node in references.items():
            parent = cmds.listRelatives(node, parent=True, fullPath=True) or []
            expected_parent = references["maniCenter"] if role == "mani" else kit
            if parent != [expected_parent]:
                return None
        return mode
    except (RuntimeError, ValueError, TypeError):
        return None


class GeneratorLayout:
    """Interfaz de referencias; conserva el ultimo kit creado por modalidad."""

    def __init__(self):
        self.kits = {}
        self._watched_nodes = ()
        self._delete_jobs = []
        self._watch_scene = False
        self._name_mode = None

    def show(self):
        if cmds.window(WINDOW_NAME, exists=True):
            cmds.deleteUI(WINDOW_NAME, window=True)

        self.window = cmds.window(
            WINDOW_NAME, title="{} - v{}".format(TITLE, VERSION),
            widthHeight=(520, 760), sizeable=True,
        )
        with _layout(cmds.scrollLayout, childResizable=True, minChildWidth=MIN_WINDOW_WIDTH - 40):
            with _layout(cmds.columnLayout, adjustableColumn=True, rowSpacing=10,
                                 columnAttach=("both", 12)):
                with _layout(cmds.frameLayout, label="Modalidad", collapsable=False,
                                    marginWidth=10, marginHeight=10):
                    with _layout(cmds.columnLayout, adjustableColumn=True, rowSpacing=8):
                        self.mode_menu = cmds.optionMenu(
                            label="Mecanismo", changeCommand=self._update_mode,
                        )
                        for mode in MODES:
                            cmds.menuItem(label=mode)
                        self.description = cmds.text(label="", align="left", wordWrap=True)

                with _layout(cmds.frameLayout, label="Referencia de colocacion", collapsable=False,
                                    marginWidth=4, marginHeight=8):
                    with _layout(cmds.columnLayout, adjustableColumn=True):
                        self.reference_view = _create_reference_view()

                with _layout(cmds.frameLayout, label="Set de referencia", collapsable=False,
                                    marginWidth=10, marginHeight=10):
                    with _layout(cmds.columnLayout, adjustableColumn=True, rowSpacing=8):
                        self.create_button = cmds.button(
                            label="", height=34, command=self._create_kit,
                        )
                        with _layout(cmds.rowLayout, numberOfColumns=3, adjustableColumn=1,
                                     columnWidth3=(150, 40, 40)):
                            self.set_field = cmds.textFieldButtonGrp(
                                label="Set", text="", editable=False,
                                buttonLabel="Seleccionar", enableButton=False,
                                buttonCommand=self._select_kit,
                                columnWidth3=(25, 45, 80), adjustableColumn=2,
                                annotation="Kit de locators asociado a la modalidad actual.",
                            )
                            self.addKit = cmds.button("addKit", label="Add", width=40,
                                                      command=self._add_kit)
                            self.clearKit = cmds.button("clearKit", label="Clear", width=40,
                                                        command=self._clear_kit)
                        self.rig_name_field = cmds.textFieldGrp(
                            label="Rig Base Name", text="", editable=True,
                            columnWidth2=(100, 130), adjustableColumn=2,
                            annotation="Nombre base del rig. Vacio usa A; no puede empezar por un numero.",
                        )
                        self.delete_locators_set = cmds.checkBox(
                            label="Delete Locators Set", value=True,
                            annotation="Borra el kit asignado solo si el rig se construye correctamente.",
                        )
                        self.isBakeSet = cmds.checkBox(
                            label="Create Baking Set", value=False,
                            annotation="Crea el set de elementos a bakear para el mecanismo seleccionado.",
                        )

                with _layout(cmds.frameLayout, label="Rig", collapsable=False,
                                    marginWidth=10, marginHeight=10):
                    with _layout(cmds.columnLayout, adjustableColumn=True, rowSpacing=8):
                        self.rig_menu = cmds.optionMenu(
                            label="Tipo de rig", changeCommand=self._update_rig,
                        )
                        cmds.menuItem(label="Joints")
                        cmds.menuItem(label="Locators")
                        self.rig_summary = cmds.text(label="", align="left")
                        self.build_button = cmds.button(
                            label="Construir rig", height=38, enable=False,
                            command=self._build_rig,
                            annotation="Requiere un kit valido. Piston hidraulico disponible con joints o locators.",
                        )

        self._update_mode()
        self._update_rig()
        available_events = set(cmds.scriptJob(listEvents=True) or [])
        for event in ("SelectionChanged", "Undo", "Redo", "NameChanged"):
            if event in available_events:
                cmds.scriptJob(event=[event, self._refresh_kit_field], parent=self.window)
        self._watch_scene = True
        self._refresh_kit_field()
        from maya import OpenMayaUI
        _, _, QtWidgets, wrapInstance, _ = _qt_modules()
        self._window_widget = wrapInstance(int(OpenMayaUI.MQtUtil.findWindow(self.window)),
                                           QtWidgets.QWidget)
        self._window_widget.setMinimumWidth(MIN_WINDOW_WIDTH)
        self._window_widget.setMaximumWidth(MAX_WINDOW_WIDTH)
        cmds.showWindow(self.window)
        self._window_widget.resize(520, 760)
        return self

    def _update_mode(self, *_):
        mode = cmds.optionMenu(self.mode_menu, query=True, value=True)
        config = MODES[mode]
        if self._name_mode != mode:
            cmds.textFieldGrp(self.rig_name_field, edit=True, text=config["rig_name"])
            self._name_mode = mode
        cmds.text(self.description, edit=True, label=config["description"])
        cmds.button(self.create_button, edit=True,
                  label="Crear set de locators")
        image_path = ASSET_DIRECTORY / config["image"] if ASSET_DIRECTORY else None
        has_image = image_path is not None and image_path.is_file()
        self.reference_view.set_reference(
            image_path if has_image else None,
            "{}\n\nImagen de referencia pendiente\n\n{}".format(mode, config["image"]))
        self._update_rig()
        self._refresh_kit_field()

    def _update_rig(self, *_):
        rig_type = cmds.optionMenu(self.rig_menu, query=True, value=True)
        mode = cmds.optionMenu(self.mode_menu, query=True, value=True)
        cmds.checkBox(self.isBakeSet, edit=True, enable=True)
        cmds.text(self.rig_summary, edit=True,
                label="Salida seleccionada: {}".format(rig_type))

    def _current_kit(self):
        mode = cmds.optionMenu(self.mode_menu, query=True, value=True)
        uuid = self.kits.get(mode)
        nodes = cmds.ls(uuid, long=True) if uuid else []
        return nodes[0] if nodes else None

    def _refresh_kit_field(self):
        kit = self._current_kit()
        mode = cmds.optionMenu(self.mode_menu, query=True, value=True)
        valid = bool(validate_reference_kit(kit, mode))
        cmds.textFieldButtonGrp(self.set_field, edit=True,
                               text=kit or "", enableButton=bool(kit))
        cmds.button(self.build_button, edit=True, enable=valid)
        if self._watch_scene:
            self._watch_kit_deletion(kit)
        return kit if valid else None

    def _watch_kit_deletion(self, kit):
        # nodeDeleted es una bandera de scriptJob, no un nombre de evento.
        nodes = tuple(sorted([kit] + (cmds.listRelatives(kit, allDescendents=True,
                                                       fullPath=True) or []))) if kit else ()
        if nodes == self._watched_nodes:
            return
        for job in self._delete_jobs:
            if cmds.scriptJob(exists=job):
                cmds.scriptJob(kill=job, force=True)
        self._delete_jobs = []
        self._watched_nodes = nodes
        for node in nodes:
            self._delete_jobs.append(cmds.scriptJob(
                nodeDeleted=[node, self._kit_node_deleted], parent=self.window,
            ))

    def _kit_node_deleted(self, *_):
        # Esperar a que Maya termine de borrar la jerarquia antes de validarla.
        cmds.evalDeferred(self._refresh_after_deletion)

    def _refresh_after_deletion(self):
        if cmds.window(self.window, exists=True):
            self._refresh_kit_field()

    def _clear_kit(self, *_):
        mode = cmds.optionMenu(self.mode_menu, query=True, value=True)
        self.kits.pop(mode, None)
        self._refresh_kit_field()

    def _add_kit(self, *_):
        selected = cmds.ls(selection=True, long=True) or []
        self._clear_kit()
        mode = validate_reference_kit(selected[0]) if len(selected) == 1 else None
        if not mode:
            cmds.warning("Selecciona un unico locator padre de un kit completo creado por la herramienta.")
            return
        self.kits[mode] = cmds.ls(selected[0], uuid=True)[0]
        cmds.optionMenu(self.mode_menu, edit=True, value=mode)
        self._update_mode()

    def _build_rig(self, *_):
        # Equivalente Python a $rigName en MEL; se lee al ejecutar, no se cachea.
        rigName = cmds.textFieldGrp(self.rig_name_field, query=True, text=True).strip() or "A"
        if rigName[0].isdigit():
            message = "Rig Base Name no puede empezar por un numero."
            cmds.warning(message)
            return
        kit = self._refresh_kit_field()
        if not kit:
            cmds.warning("El kit no es valido o le faltan referencias.")
            return
        mode = cmds.optionMenu(self.mode_menu, query=True, value=True)
        rig_type = cmds.optionMenu(self.rig_menu, query=True, value=True)
        builders = {
            ("Biela_Manivela_Centrado", "Joints"): build_centered_joints,
            ("Biela_Manivela_Centrado", "Locators"): build_centered_locators,
            ("Biela_Manivela_Descentrado", "Joints"): build_decentered_joints,
            ("Biela_Manivela_Descentrado", "Locators"): build_decentered_locators,
            ("Piston_Hidraulico", "Joints"): build_hydraulic_joints,
            ("Piston_Hidraulico", "Locators"): build_hydraulic_locators,
        }
        delete_kit = cmds.checkBox(self.delete_locators_set, query=True, value=True)
        isBakeSet = cmds.checkBox(self.isBakeSet, query=True, value=True)
        cmds.undoInfo(openChunk=True, chunkName="Construir rig y procesar kit")
        try:
            builders[(mode, rig_type)](kit, rigName, isBakeSet=isBakeSet)
        except NotImplementedError as error:
            cmds.warning("Nombre base: {}. {}".format(rigName, error))
        except (ValueError, RuntimeError) as error:
            cmds.warning(str(error))
        else:
            if delete_kit:
                try:
                    cmds.delete(kit)
                except RuntimeError as error:
                    message = "Rig creado, pero no se pudo borrar el kit: {}".format(error)
                    cmds.warning(message)
                    return
                # Conservamos el UUID para que Undo recupere la asignacion.
                # Al no existir el kit, el campo queda vacio y Construir se desactiva.
                self._refresh_kit_field()
        finally:
            cmds.undoInfo(closeChunk=True)

    def _create_kit(self, *_):
        mode = cmds.optionMenu(self.mode_menu, query=True, value=True)
        try:
            kit = create_reference_kit(mode)
        except Exception as error:
            cmds.warning("No se pudo crear el kit: {}".format(error))
            raise
        self.kits[mode] = cmds.ls(kit, uuid=True)[0]
        self._refresh_kit_field()
        cmds.select(kit, replace=True)

    def _select_kit(self, *_):
        kit = self._refresh_kit_field()
        if kit:
            cmds.select(kit, replace=True)
        else:
            cmds.warning("El kit ya no existe. Crea un nuevo set de referencias.")


def show():
    """Abre la ventana y sustituye cualquier instancia anterior."""
    return GeneratorLayout().show()


if __name__ == "__main__":
    show()
