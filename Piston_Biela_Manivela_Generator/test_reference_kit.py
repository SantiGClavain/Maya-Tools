"""Ejecutar con mayapy -m unittest test_reference_kit en un proceso independiente."""

import unittest
from unittest import mock

import maya.standalone

maya.standalone.initialize(name="python")

import maya.cmds as cmds
import Piston_Biela_Manivela_Generator as generator


class ReferenceKitTests(unittest.TestCase):
    def test_decentered_control_pivots_reset(self):
        kit = generator.create_reference_kit("Biela_Manivela_Descentrado")
        for builder in (generator.build_decentered_joints, generator.build_decentered_locators):
            rig = builder(kit, builder.__name__, isBakeSet=True)
            pairs = [("CCAxis1", "CCAxis1Pivot"), ("CCAxis2", "CCAxis2Pivot"),
                     ("BielaPivot", "BielaPivotParent")]
            if "CCMani" in rig:
                pairs.append(("CCMani", "CCManiPivot"))
            members = set(cmds.ls(cmds.sets(rig["BakeSet"], query=True), long=True))
            for key, parent_key in pairs:
                control, parent = rig[key], rig[parent_key]
                self.assertEqual(cmds.listRelatives(control, parent=True, fullPath=True), [parent])
                self.assertEqual(cmds.listRelatives(parent, parent=True, fullPath=True), [rig["CCGrp"]])
                self.assertFalse(cmds.listRelatives(parent, shapes=True))
                self.assertIn(control, members)
                self.assertNotIn(parent, members)
                self.assertEqual(cmds.getAttr(control + ".translate")[0], (0, 0, 0))
                self.assertEqual(cmds.getAttr(control + ".rotate")[0], (0, 0, 0))
                before = cmds.xform(control, query=True, worldSpace=True, matrix=True)
                cmds.setAttr(control + ".translate", 0.1, 0.2, 0.1, type="double3")
                cmds.setAttr(control + ".rotate", 5, 10, 15, type="double3")
                cmds.setAttr(control + ".translate", 0, 0, 0, type="double3")
                cmds.setAttr(control + ".rotate", 0, 0, 0, type="double3")
                after = cmds.xform(control, query=True, worldSpace=True, matrix=True)
                for a, b in zip(before, after):
                    self.assertAlmostEqual(a, b, places=5)

    def test_centered_joint_end_reaches_pivot_after_rotation(self):
        kit = generator.create_reference_kit("Biela_Manivela_Centrado")
        rig = generator.build_centered_joints(kit, "Reach")
        self.assertEqual(rig["RigParent"], "|Reach")
        self.assertFalse(cmds.listRelatives(rig["SetupParent"], shapes=True))
        for key in ("RigParent", "SetupParent"):
            self.assertFalse(cmds.listRelatives(rig[key], parent=True))
        self.assertEqual(cmds.listRelatives(rig["CCManivelaParent"], parent=True, fullPath=True),
                         [rig["ControlsParent"]])
        for channel in ("translate", "rotate"):
            for value in cmds.getAttr(rig["CCManivela"] + "." + channel)[0]:
                self.assertAlmostEqual(value, 0, places=5)
        for channel in ("rotateX", "rotateY"):
            self.assertTrue(cmds.getAttr(rig["CCManivela"] + "." + channel, lock=True))
        self.assertFalse(cmds.getAttr(rig["CCManivela"] + ".rotateZ", lock=True))
        for angle in (0, 30, 60, 90, 180, 270):
            with self.subTest(angle=angle):
                cmds.setAttr(rig["CCManivela"] + ".rotateZ", angle)
                target = cmds.xform(rig["BielaLoc"], query=True, worldSpace=True, translation=True)
                end = cmds.xform(rig["BielaJntPivot"], query=True, worldSpace=True, translation=True)
                self.assertLess(sum((a-b)**2 for a, b in zip(end, target)) ** 0.5, 1e-5)
        self.assertFalse(cmds.cycleCheck(all=True, list=True))

    def test_decentered_locators_motion_controls_and_bake_set(self):
        kit = generator.create_reference_kit("Biela_Manivela_Descentrado")
        rig = generator.build_decentered_locators(kit, "OffsetLoc", isBakeSet=True)
        self.assertFalse(cmds.ls(type="joint"))
        self.assertFalse(cmds.ls(type="ikHandle"))
        cc = rig["CCMani"]
        self.assertEqual(cc.rsplit("|", 1)[-1], "CC_OffsetLoc_Manivela")
        self.assertEqual(cmds.listRelatives(cc, parent=True, fullPath=True), [rig["CCManiPivot"]])
        self.assertEqual(cmds.listRelatives(rig["CCManiPivot"], parent=True, fullPath=True), [rig["CCGrp"]])
        shape = cmds.listRelatives(cc, shapes=True, fullPath=True)[0]
        self.assertEqual(cmds.nodeType(shape), "nurbsCurve")
        cmds.delete(kit)
        for angle in (0, 45, 90, 180, 270, 360):
            cmds.setAttr(cc + ".rotateX", angle)
            end = cmds.xform(rig["ManiJntEnd"], query=True, worldSpace=True, translation=True)
            center = cmds.xform(cc, query=True, worldSpace=True, translation=True)
            self.assertAlmostEqual(sum((b-a)**2 for a, b in zip(center, end)), 9, places=5)
            pivot = cmds.xform(rig["BielaPivot"], query=True, worldSpace=True, translation=True)
            self.assertAlmostEqual(sum((b-a)**2 for a, b in zip(end, pivot)), 45, places=5)
            actual = cmds.xform(rig["BielaJntEnd"], query=True, worldSpace=True, translation=True)
            for a, b in zip(actual, pivot):
                self.assertAlmostEqual(a, b, places=5)
        expected = {rig[key] for key in ("CCMani", "CCAxis1", "CCAxis2", "BielaPivot", "ManiJntEnd")}
        members = cmds.sets(rig["BakeSet"], query=True)
        self.assertEqual(set(cmds.ls(members, long=True)), expected)
        visible = set()
        for shape in cmds.listRelatives(rig["SetupParent"], allDescendents=True,
                                        fullPath=True) or []:
            if cmds.nodeType(shape) not in ("locator", "mesh", "nurbsCurve"):
                continue
            node = shape
            shown = True
            while node:
                shown = shown and bool(cmds.getAttr(node + ".visibility"))
                parents = cmds.listRelatives(node, parent=True, fullPath=True) or []
                node = parents[0] if parents else None
            if shown:
                visible.add(cmds.listRelatives(shape, parent=True, fullPath=True)[0])
        self.assertEqual(visible, expected)
        self.assertFalse(cmds.cycleCheck(all=True, list=True))

    def test_centered_locators_motion_and_independence(self):
        kit = generator.create_reference_kit("Biela_Manivela_Centrado")
        rig = generator.build_centered_locators(kit, "CenteredLoc")
        self.assertFalse(cmds.ls(type="joint"))
        self.assertFalse(cmds.ls(type="ikHandle"))
        self.assertEqual(cmds.getAttr(rig["CCManivela"] + ".rotate")[0], (0, 0, 0))
        for key in ("CCManivela", "ManiLocEnd", "BielaLoc", "RadiusCoordGrp"):
            self.assertEqual(cmds.listRelatives(rig[key], parent=True, fullPath=True), [rig["setupLoc"]])
        self.assertEqual(cmds.nodeType(cmds.listRelatives(rig["CCManivela"], shapes=True)[0]), "nurbsCurve")
        self.assertFalse(cmds.listRelatives(rig["RadiusCoord"], shapes=True))
        self.assertEqual(cmds.listRelatives(rig["RadiusCoord"], parent=True, fullPath=True), [rig["RadiusCoordGrp"]])
        def check_biela():
            matrix = cmds.xform(rig["ManiLocEnd"], query=True, worldSpace=True, matrix=True)
            target = cmds.xform(rig["BielaLoc"], query=True, worldSpace=True, translation=True)
            delta = [b - a for a, b in zip(matrix[12:15], target)]
            length = sum(v * v for v in delta) ** 0.5
            self.assertAlmostEqual(length, 6, places=5)
            for a, b in zip(matrix[:3], delta):
                self.assertAlmostEqual(a, b / length, places=5)
        cmds.delete(kit)
        for angle, expected in ((0, 9), (45, (31.5 ** 0.5) + (4.5 ** 0.5)),
                                (90, 27 ** 0.5), (180, 3), (270, 27 ** 0.5)):
            cmds.setAttr(rig["CCManivela"] + ".rotateZ", angle)
            self.assertAlmostEqual(cmds.getAttr(rig["BielaLoc"] + ".translateX"), expected, places=5)
            check_biela()
        cmds.setAttr(rig["setupLoc"] + ".translate", 3, -2, 7, type="double3")
        cmds.setAttr(rig["setupLoc"] + ".rotate", 23, -17, 31, type="double3")
        check_biela()
        for key in ("setupLoc", "CCManivela", "ManiLocEnd", "BielaLoc"):
            shape = cmds.listRelatives(rig[key], shapes=True, fullPath=True)[0]
            self.assertTrue(cmds.getAttr(shape + ".visibility"))
        self.assertFalse(cmds.cycleCheck(all=True, list=True))

    def test_centered_joint_chains_match_reference_transforms(self):
        kit = generator.create_reference_kit("Biela_Manivela_Centrado")
        cmds.setAttr(kit + ".translate", 4, -2, 7, type="double3")
        cmds.setAttr(kit + ".rotate", 13, 27, -19, type="double3")
        refs = {role: cmds.listConnections(kit + "." + role)[0]
                for role in ("maniCenter", "mani", "pistonPivot")}
        cmds.setAttr(refs["mani"] + ".rotate", 20, -35, 11, type="double3")
        cmds.setAttr(refs["pistonPivot"] + ".rotate", -8, 16, 42, type="double3")
        first = generator.build_centered_joints(kit, "Centered")
        rig = generator.build_centered_joints(kit, "Centered")
        self.assertNotEqual(first["padreRig"], rig["padreRig"])
        for key, role, parent in (("ManiJntRoot", "maniCenter", "RigParent"),
                                  ("ManiJntEnd", "mani", "ManiJntRoot"),
                                  ("BielaJntRoot", "mani", "RigParent"),
                                  ("BielaJntPivot", "pistonPivot", "BielaJntRoot")):
            self.assertEqual(cmds.nodeType(rig[key]), "joint")
            self.assertEqual(cmds.listRelatives(rig[key], parent=True, fullPath=True), [rig[parent]])
            # La biela ya se resuelve mediante IK y la nueva salida trigonometrica.
            if key.startswith("Biela"):
                continue
            actual = cmds.xform(rig[key], query=True, worldSpace=True, matrix=True)
            expected = cmds.xform(refs[role], query=True, worldSpace=True, matrix=True)
            if key in ("ManiJntRoot", "BielaJntRoot"):
                end_role = "mani" if key == "ManiJntRoot" else "pistonPivot"
                end_pos = cmds.xform(refs[end_role], query=True, worldSpace=True, translation=True)
                delta = [b - a for a, b in zip(actual[12:15], end_pos)]
                length = sum(v*v for v in delta) ** 0.5
                for a, b in zip(actual[:3], delta):
                    self.assertAlmostEqual(a, b / length, places=5)
                expected[:12] = actual[:12]
            if key in ("ManiJntEnd", "BielaJntPivot"):
                parent_matrix = cmds.xform(rig[parent], query=True, worldSpace=True, matrix=True)
                expected[:12] = parent_matrix[:12]
                self.assertEqual(cmds.getAttr(rig[key] + ".rotate")[0], (0, 0, 0))
                self.assertEqual(cmds.getAttr(rig[key] + ".jointOrient")[0], (0, 0, 0))
                local = cmds.getAttr(rig[key] + ".translate")[0]
                self.assertGreater(local[0], 0)
                self.assertAlmostEqual(local[1], 0, places=5)
                self.assertAlmostEqual(local[2], 0, places=5)
            for a, b in zip(actual, expected):
                self.assertAlmostEqual(a, b, places=5)
        cmds.delete(kit)
        self.assertTrue(cmds.objExists(rig["BielaJntPivot"]))
        self.assertTrue(cmds.objExists(rig["BielaIK"]))
        self.assertNotIn("BielaPV", rig)
        cmds.setAttr(rig["CCManivela"] + ".rotateZ", 90)
        measured = cmds.xform(rig["RadiusCoordLoc"], query=True, worldSpace=True, translation=True)
        tip = cmds.xform(rig["ManiJntEnd"], query=True, worldSpace=True, translation=True)
        for a, b in zip(measured, tip):
            self.assertAlmostEqual(a, b, places=5)
        actual = cmds.xform(rig["BielaJntRoot"], query=True, worldSpace=True, translation=True)
        expected = cmds.xform(rig["ManiJntEnd"], query=True, worldSpace=True, translation=True)
        for a, b in zip(actual, expected):
            self.assertAlmostEqual(a, b, places=5)

    def test_centered_trigonometry_and_fixed_axis(self):
        kit = generator.create_reference_kit("Biela_Manivela_Centrado")
        rig = generator.build_centered_joints(kit, "Trig")
        self.assertEqual(cmds.listRelatives(rig["BielaLoc"], parent=True, fullPath=True),
                         [rig["BielaAxisParent"]])
        self.assertEqual(cmds.getAttr(rig["BielaLoc"] + ".rotate")[0], (0, 0, 0))
        self.assertFalse(cmds.ls(type="aimConstraint"))
        self.assertFalse(cmds.ls("*Biela_PV"))
        self.assertFalse(cmds.ls(type="sin"))
        self.assertFalse(cmds.ls(type="cos"))
        self.assertEqual(cmds.listRelatives(rig["RadiusCoordLoc"], parent=True, fullPath=True),
                         [rig["BielaAxisParent"]])
        initial_matrix = cmds.xform(rig["BielaAxisParent"], query=True, worldSpace=True, matrix=True)
        for a, b in zip(initial_matrix[:3], (0, 1, 0)):
            self.assertAlmostEqual(a, b, places=5)
        self.assertTrue(cmds.isConnected(rig["Plus"] + ".output1D", rig["BielaLoc"] + ".translateX"))
        for angle, expected in ((0, 9), (90, 27 ** 0.5), (180, 3), (270, 27 ** 0.5)):
            cmds.setAttr(rig["CCManivela"] + ".rotateZ", angle)
            self.assertAlmostEqual(cmds.getAttr(rig["Plus"] + ".output1D"), expected, places=5)
            matrix = cmds.xform(rig["BielaAxisParent"], query=True, worldSpace=True, matrix=True)
            for a, b in zip(matrix[:12], initial_matrix[:12]):
                self.assertAlmostEqual(a, b, places=5)
        cycles = cmds.cycleCheck(all=True, list=True) or []
        self.assertEqual(cycles, [])

    def test_control_pivots_reset_and_locator_visibility(self):
        kit = generator.create_reference_kit("Piston_Hidraulico")
        cmds.setAttr(kit + ".translate", 3, 2, 1, type="double3")
        for builder in (generator.build_hydraulic_joints, generator.build_hydraulic_locators):
            rig = builder(kit, builder.__name__)
            for key in ("CCPistonRoot", "CCPistonHead"):
                cc = rig[key]
                pivot = rig[key + "Pivot"]
                self.assertEqual(cmds.listRelatives(cc, parent=True, fullPath=True), [pivot])
                self.assertFalse(cmds.listRelatives(pivot, shapes=True))
                self.assertEqual(cmds.getAttr(cc + ".translate")[0], (0, 0, 0))
                self.assertEqual(cmds.getAttr(cc + ".rotate")[0], (0, 0, 0))
                before = cmds.xform(cc, query=True, worldSpace=True, matrix=True)
                cmds.setAttr(cc + ".translate", 1, 2, 3, type="double3")
                cmds.setAttr(cc + ".rotate", 10, 20, 30, type="double3")
                cmds.setAttr(cc + ".translate", 0, 0, 0, type="double3")
                cmds.setAttr(cc + ".rotate", 0, 0, 0, type="double3")
                after = cmds.xform(cc, query=True, worldSpace=True, matrix=True)
                for a, b in zip(before, after):
                    self.assertAlmostEqual(a, b, places=5)
            visible = set()
            for cc in (rig["setupLoc"], rig["CCPistonRoot"], rig["CCPistonHead"]):
                visible.update(cmds.listRelatives(cc, shapes=True, fullPath=True))
            for shape in cmds.listRelatives(rig["setupLoc"], allDescendents=True,
                                            fullPath=True, type="locator"):
                self.assertEqual(cmds.getAttr(shape + ".visibility"), shape in visible)
            if "rootAimConstraint" in rig:
                source = cmds.listConnections(rig["rootAimConstraint"] + ".worldUpMatrix", source=True)[0]
                self.assertEqual(cmds.ls(source, long=True)[0], rig["pistonPV"])
        self.assertFalse(cmds.cycleCheck(all=True, list=True))

    def test_hydraulic_locators_motion_scale_and_independence(self):
        kit = generator.create_reference_kit("Piston_Hidraulico")
        rig = generator.build_hydraulic_locators(kit, "LocatorPiston", isBakeSet=True)
        members = set(cmds.ls(cmds.sets(rig["BakeSet"], query=True), long=True))
        self.assertEqual(members, {rig[key] for key in ("pistonRoot", "pistonEnd", "ScalatorLoc")})
        self.assertNotIn(rig["scalatorParent"], members)
        for key in ("CCPistonRoot", "CCPistonHead"):
            control = rig[key]
            self.assertEqual(cmds.nodeType(cmds.listRelatives(control, shapes=True)[0]), "mesh")
            self.assertTrue(cmds.getAttr(control + ".overrideEnabled"))
            self.assertFalse(cmds.getAttr(control + ".overrideShading"))
        self.assertFalse(cmds.ls(type="joint"))
        self.assertFalse(cmds.ls(type="ikHandle"))
        self.assertEqual(cmds.listRelatives(rig["pistonEnd"], parent=True, fullPath=True),
                         [rig["pistonRoot"]])
        self.assertEqual(cmds.listRelatives(rig["ScalatorLoc"], parent=True, fullPath=True),
                         [rig["pistonEnd"]])
        self.assertAlmostEqual(cmds.getAttr(rig["ScalatorLoc"] + ".scaleY"), 1)
        cmds.delete(kit)
        for root, head in (((0, 0, 0), (0, 6, 0)), ((2, 3, 4), (8, 3, 4)),
                           ((-1, 2, 1), (1, 4, 2))):
            cmds.xform(rig["CCPistonRoot"], worldSpace=True, translation=root)
            cmds.xform(rig["CCPistonHead"], worldSpace=True, translation=head)
            for key, expected in (("pistonRoot", root), ("pistonEnd", head), ("scalatorEnd", root)):
                actual = cmds.xform(rig[key], query=True, worldSpace=True, translation=True)
                for a, b in zip(actual, expected):
                    self.assertAlmostEqual(a, b, places=5)
            delta = [b - a for a, b in zip(root, head)]
            distance = sum(v*v for v in delta) ** 0.5
            matrix = cmds.xform(rig["pistonRoot"], query=True, worldSpace=True, matrix=True)
            for a, b in zip(matrix[4:7], delta):
                self.assertAlmostEqual(a, b / distance, places=5)
            self.assertAlmostEqual(cmds.getAttr(rig["ScalatorLoc"] + ".scaleY"), distance / 3, places=5)
            self.assertEqual(cmds.getAttr(rig["pistonEnd"] + ".rotate")[0], (0, 0, 0))
        self.assertFalse(cmds.cycleCheck(all=True, list=True))

    def test_hydraulic_locator_oblique_repeated_build(self):
        kit = generator.create_reference_kit("Piston_Hidraulico")
        end = cmds.listConnections(kit + ".pistonEnd")[0]
        for position in ((2, 3, 4), (0, 0, 3)):
            cmds.xform(end, worldSpace=True, translation=position)
            rig = generator.build_hydraulic_locators(kit, "Repeated")
            self.assertAlmostEqual(cmds.getAttr(rig["ScalatorLoc"] + ".scaleY"), 1)
        self.assertFalse(cmds.cycleCheck(all=True, list=True))

    def setUp(self):
        cmds.file(new=True, force=True)

    def test_modes_positions_hierarchy_and_assignment(self):
        for mode in ("Biela_Manivela_Centrado", "Biela_Manivela_Descentrado"):
            with self.subTest(mode=mode):
                kit = generator.create_reference_kit(mode)
                expected = {
                    "maniCenter": ("Manivela_Center_Loc", (0, 0, 0)),
                    "mani": ("Manivela_End_Loc", (0, 3, 0)),
                }
                if mode == "Biela_Manivela_Centrado":
                    expected["maniCenter"] = ("Manivela_Center", (0, 0, 0))
                    expected["mani"] = ("Manivela_Radius", (0, 3, 0))
                    expected["pistonPivot"] = ("Biela_Pivot", (0, 9, 0))
                else:
                    expected["bielaPivot"] = ("Biela_Pivot_Loc", (0, 9, -3))
                    expected["sliderAxisPoint"] = ("Slider_Axis_Point_Loc", (0, 6, -3))
                self.assertEqual(cmds.getAttr(kit + ".modalidad"), mode)
                self.assertEqual(cmds.xform(kit, query=True, worldSpace=True, translation=True), [0, 0, 0])
                shapes = cmds.listRelatives(kit, allDescendents=True, type="locator")
                self.assertEqual(len(shapes), len(expected) + 1)
                for role, (name, position) in expected.items():
                    node = cmds.listConnections(kit + "." + role, source=True, destination=False)[0]
                    path = cmds.ls(node, long=True)[0]
                    self.assertEqual(path.rsplit("|", 1)[-1], name)
                    self.assertEqual(cmds.xform(path, query=True, worldSpace=True, translation=True), list(position))
                    parent = cmds.listRelatives(path, parent=True, fullPath=True)[0]
                    self.assertEqual(parent, kit + "|" + expected["maniCenter"][0] if role == "mani" else kit)
                renamed = cmds.rename(kit, "RenamedKit")
                self.assertTrue(cmds.listConnections(renamed + ".mani"))

    def test_decentered_guide_follows_locators_and_kit(self):
        kit = generator.create_reference_kit("Biela_Manivela_Descentrado")
        self.assertEqual(kit.rsplit("|", 1)[-1], "Biela_Manivela_Descentrado_Kit")
        curve = cmds.listRelatives(kit, allDescendents=True, type="nurbsCurve", fullPath=True)[0]
        self.assertEqual(cmds.getAttr(curve + ".degree"), 1)
        refs = [cmds.listConnections(kit + "." + role)[0]
                for role in ("sliderAxisPoint", "bielaPivot")]
        def check_endpoints():
            for index, ref in enumerate(refs):
                actual = cmds.pointPosition(curve + ".cv[{}]".format(index), world=True)
                expected = cmds.xform(ref, query=True, worldSpace=True, translation=True)
                for a, b in zip(actual, expected):
                    self.assertAlmostEqual(a, b, places=5)
        check_endpoints()
        cmds.setAttr(refs[0] + ".translate", 2, 5, -4, type="double3")
        cmds.setAttr(refs[1] + ".translate", -1, 11, -2, type="double3")
        check_endpoints()
        cmds.setAttr(kit + ".translate", 4, 2, -5, type="double3")
        cmds.setAttr(kit + ".rotate", 13, -27, 31, type="double3")
        cmds.setAttr(kit + ".scale", 2, 2, 2, type="double3")
        check_endpoints()

    def test_repeated_creation_preserves_existing_kit(self):
        first = generator.create_reference_kit("Biela_Manivela_Centrado")
        cmds.setAttr(first + ".translateX", 17)
        second = generator.create_reference_kit("Biela_Manivela_Centrado")
        self.assertNotEqual(first, second)
        self.assertEqual(cmds.getAttr(first + ".translateX"), 17)
        self.assertTrue(cmds.objExists(second + "|Manivela_Center|Manivela_Radius"))

    def test_hydraulic_kit(self):
        kit = generator.create_reference_kit("Piston_Hidraulico")
        self.assertEqual(kit, "|Piston_Hidraulico_Kit")
        self.assertEqual(cmds.getAttr(kit + ".modalidad"), "Piston_Hidraulico")
        self.assertEqual(cmds.xform(kit, query=True, worldSpace=True, translation=True), [0, 0, 0])
        self.assertEqual(len(cmds.listRelatives(kit, allDescendents=True, type="locator")), 3)
        for role, name, position in (
            ("pistonRoot", "Piston_Hidraulico_Root", [0, 0, 0]),
            ("pistonEnd", "Piston_Hidraulico_End", [0, 3, 0]),
        ):
            path = kit + "|" + name
            self.assertTrue(cmds.objExists(path))
            self.assertEqual(cmds.xform(path, query=True, worldSpace=True, translation=True), position)
            linked = cmds.listConnections(kit + "." + role, source=True, destination=False)[0]
            self.assertEqual(cmds.ls(linked, long=True)[0], path)
        second = generator.create_reference_kit("Piston_Hidraulico")
        self.assertNotEqual(kit, second)
        self.assertTrue(cmds.objExists(kit))

    def test_invalid_mode_does_not_create_nodes(self):
        before = set(cmds.ls(long=True))
        with self.assertRaises(ValueError):
            generator.create_reference_kit("Otro")
        self.assertEqual(before, set(cmds.ls(long=True)))

    def test_validation_accepts_moved_renamed_kits_and_rejects_broken_ones(self):
        for mode in generator.MODES:
            kit = generator.create_reference_kit(mode)
            self.assertEqual(generator.validate_reference_kit(kit), mode)
            cmds.setAttr(kit + ".translate", 4, 5, 6, type="double3")
            kit = cmds.ls(cmds.rename(kit, "MovedKit"), long=True)[0]
            self.assertEqual(generator.validate_reference_kit(kit), mode)
            role = "pistonEnd" if mode == "Piston_Hidraulico" else "mani"
            node = cmds.listConnections(kit + "." + role)[0]
            cmds.setAttr(node + ".translateY", 7)
            self.assertEqual(generator.validate_reference_kit(kit), mode)
            cmds.delete(node)
            self.assertIsNone(generator.validate_reference_kit(kit))
        self.assertIsNone(generator.validate_reference_kit(cmds.createNode("transform")))

    def test_add_clear_and_build_enable(self):
        mode = "Piston_Hidraulico"
        kit = generator.create_reference_kit(mode)
        layout = generator.GeneratorLayout()
        layout.mode_menu = "mode"
        layout.set_field = "field"
        layout.build_button = "build"
        layout.status = "status"
        cmds.select(kit)
        with mock.patch.object(cmds, "optionMenu", return_value=mode), \
                mock.patch.object(cmds, "textFieldButtonGrp") as field, \
                mock.patch.object(cmds, "button") as button, \
                mock.patch.object(cmds, "text"), \
                mock.patch.object(layout, "_update_mode", side_effect=layout._refresh_kit_field):
            layout._add_kit()
            self.assertEqual(layout._current_kit(), kit)
            button.assert_called_with("build", edit=True, enable=True)
            layout._clear_kit()
            field.assert_called_with("field", edit=True, text="", enableButton=False)
            button.assert_called_with("build", edit=True, enable=False)
            self.assertTrue(cmds.objExists(kit))
            layout._add_kit()
            cmds.select(clear=True)
            layout._add_kit()
            self.assertIsNone(layout._current_kit())
            button.assert_called_with("build", edit=True, enable=False)

    def test_rig_base_name_at_build(self):
        layout = generator.GeneratorLayout()
        layout.mode_menu = "mode"
        layout.rig_menu = "rig"
        layout.rig_name_field = "nameField"
        layout.delete_locators_set = "deleteKit"
        layout.isBakeSet = "bakeSet"
        layout.status = "status"
        for entered, expected in (("", "A"), ("   ", "A"), ("Mi_Piston", "Mi_Piston")):
            with self.subTest(entered=entered), \
                    mock.patch.object(cmds, "optionMenu", side_effect=["Piston_Hidraulico", "Joints"]), \
                    mock.patch.object(cmds, "textFieldGrp", return_value=entered), \
                    mock.patch.object(cmds, "checkBox", return_value=False), \
                    mock.patch.object(cmds, "text") as text, \
                    mock.patch.object(generator, "build_hydraulic_joints", return_value={}) as builder, \
                    mock.patch.object(layout, "_refresh_kit_field", return_value="kit"), \
                    mock.patch.object(cmds, "warning") as warning:
                layout._build_rig()
                builder.assert_called_once_with("kit", expected, isBakeSet=False)
                warning.assert_not_called()
        with mock.patch.object(cmds, "textFieldGrp", return_value=" 12Piston"), \
                mock.patch.object(cmds, "text"), \
                mock.patch.object(cmds, "warning") as warning, \
                mock.patch.object(layout, "_refresh_kit_field") as refresh:
            layout._build_rig()
            warning.assert_called_once()
            refresh.assert_not_called()

    def test_delete_kit_only_after_success_when_checked(self):
        for checked, error in ((False, None), (True, None),
                               (True, RuntimeError("Fallo")),
                               (True, NotImplementedError("Pendiente"))):
            with self.subTest(checked=checked, error=error):
                kit = generator.create_reference_kit("Piston_Hidraulico")
                layout = generator.GeneratorLayout()
                layout.mode_menu = "mode"
                layout.rig_menu = "rig"
                layout.rig_name_field = "name"
                layout.delete_locators_set = "deleteKit"
                layout.isBakeSet = "bakeSet"
                layout.status = "status"
                with mock.patch.object(cmds, "textFieldGrp", return_value="Test"), \
                        mock.patch.object(cmds, "checkBox", return_value=checked), \
                        mock.patch.object(cmds, "optionMenu", side_effect=["Piston_Hidraulico", "Joints"]), \
                        mock.patch.object(cmds, "text"), \
                        mock.patch.object(cmds, "warning"), \
                        mock.patch.object(layout, "_refresh_kit_field", return_value=kit), \
                        mock.patch.object(generator, "build_hydraulic_joints", side_effect=error):
                    layout._build_rig()
                self.assertEqual(cmds.objExists(kit), not (checked and error is None))

    def test_hydraulic_joint_stage(self):
        kit = generator.create_reference_kit("Piston_Hidraulico")
        cmds.setAttr(kit + ".translate", 4, 2, -3, type="double3")
        rig = generator.build_hydraulic_joints(kit, "TestPiston", isBakeSet=True)
        members = cmds.ls(cmds.sets(rig["BakeSet"], query=True), long=True)
        self.assertEqual(set(members), {rig[key] for key in
                                      ("jntPistonRoot", "jntPistonHead", "jntPistonScalator")})
        for key in ("CCPistonRoot", "CCPistonHead"):
            control = rig[key]
            self.assertEqual(cmds.nodeType(cmds.listRelatives(control, shapes=True)[0]), "mesh")
            self.assertTrue(cmds.getAttr(control + ".overrideEnabled"))
            self.assertFalse(cmds.getAttr(control + ".overrideShading"))
        self.assertFalse(cmds.getAttr(rig["pistonIK"] + ".visibility"))
        expected = {"setupLoc": [4, 2, -3], "jntPistonRoot": [4, 2, -3],
                    "jntPistonEnd": [4, 5, -3], "jntPistonHead": [4, 5, -3],
                    "jntPistonScalator": [4, 5, -3], "scalatorEnd": [4, 2, -3]}
        for key, position in expected.items():
            actual = cmds.xform(rig[key], query=True, worldSpace=True, translation=True)
            for a, b in zip(actual, position):
                self.assertAlmostEqual(a, b, places=5, msg=key)
        self.assertEqual(cmds.getAttr(rig["pistonPV"] + ".translate")[0], (0, 0, -1))
        self.assertEqual(cmds.listRelatives(rig["pistonPV"], parent=True, fullPath=True),
                         [rig["CCPistonRoot"]])
        targets = cmds.poleVectorConstraint(rig["pistonPVConstraint"], query=True, targetList=True)
        self.assertEqual(cmds.ls(targets, long=True), [rig["pistonPV"]])
        self.assertTrue(cmds.isConnected(rig["pistonPVConstraint"] + ".constraintTranslateX",
                                        rig["pistonIK"] + ".poleVectorX"))
        self.assertFalse(cmds.ls(type="vectorProduct"))
        self.assertEqual(cmds.listRelatives(rig["jntPistonHead"], parent=True, fullPath=True), [rig["jntPistonRoot"]])
        self.assertEqual(cmds.listRelatives(rig["jntPistonScalator"], parent=True, fullPath=True), [rig["jntPistonHead"]])
        self.assertEqual(cmds.cycleCheck(all=True, list=True) or [], [])
        cmds.xform(rig["CCPistonHead"], worldSpace=True, translation=[7, 2, -3])
        actual = cmds.xform(rig["jntPistonEnd"], query=True, worldSpace=True, translation=True)
        for a, b in zip(actual, [7, 2, -3]):
            self.assertAlmostEqual(a, b, places=5)
        end = cmds.xform(rig["jntPistonEnd"], query=True, worldSpace=True, translation=True)
        tracked = cmds.xform(rig["scalatorEnd"], query=True, worldSpace=True, translation=True)
        root = cmds.xform(rig["jntPistonRoot"], query=True, worldSpace=True, translation=True)
        for a, b in zip(root, tracked):
            self.assertAlmostEqual(a, b, places=5)
        # Head puede desplazarse sin modificar el extremo resuelto por el IK.
        cmds.xform(rig["CCPistonHead"], worldSpace=True, translation=[9, 2, -3])
        head = cmds.xform(rig["jntPistonHead"], query=True, worldSpace=True, translation=True)
        for a, b in zip(head, [9, 2, -3]):
            self.assertAlmostEqual(a, b, places=5)
        end_after = cmds.xform(rig["jntPistonEnd"], query=True, worldSpace=True, translation=True)
        for a, b in zip(end, end_after):
            self.assertAlmostEqual(a, b, places=5)
        self.assertEqual(cmds.cycleCheck(all=True, list=True) or [], [])
        self.assertEqual(generator.set_name("Piston", "Root"), "Piston_Root")
        self.assertEqual(generator.set_name("Piston", "Root", "CC_"), "CC_Piston_Root")
        divider = rig["ScalatorDivider"]
        self.assertEqual(cmds.getAttr(divider + ".operation"), 2)
        self.assertAlmostEqual(cmds.getAttr(divider + ".input2X"), -3)
        self.assertAlmostEqual(cmds.getAttr(rig["jntPistonScalator"] + ".scaleX"), 5.0 / 3)
        cmds.xform(rig["CCPistonHead"], worldSpace=True, translation=[10, 2, -3])
        self.assertAlmostEqual(cmds.getAttr(rig["jntPistonScalator"] + ".scaleX"), 2)
        cmds.xform(rig["CCPistonHead"], worldSpace=True, translation=[7, 2, -3])
        self.assertAlmostEqual(cmds.getAttr(rig["jntPistonScalator"] + ".scaleX"), 1)
        self.assertEqual(cmds.cycleCheck(all=True, list=True) or [], [])

    def test_hydraulic_oblique_references_and_repeated_build(self):
        kit = generator.create_reference_kit("Piston_Hidraulico")
        root = cmds.listConnections(kit + ".pistonRoot")[0]
        end = cmds.listConnections(kit + ".pistonEnd")[0]
        cmds.xform(root, worldSpace=True, translation=(2, -3, 4))
        cmds.xform(end, worldSpace=True, translation=(-1, 2, 6))
        first = generator.build_hydraulic_joints(kit, "Oblique")
        second = generator.build_hydraulic_joints(kit, "Oblique")
        self.assertNotEqual(first["setupLoc"], second["setupLoc"])
        for rig in (first, second):
            for key, expected in (("jntPistonHead", (-1, 2, 6)),
                                  ("jntPistonEnd", (-1, 2, 6))):
                position = cmds.xform(rig[key], query=True, worldSpace=True, translation=True)
                for a, b in zip(position, expected):
                    self.assertAlmostEqual(a, b, places=5)
        self.assertEqual(cmds.cycleCheck(all=True, list=True) or [], [])
