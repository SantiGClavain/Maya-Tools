import maya.cmds as cmds


def create_center_pivot_snap_ui():
    layout = "SantiCenterPivotSnap"

    width = 320
    height = 200
    testButtonWidth = 70
    resultTextWidth = 70

    result = "Null"
    resultTextColor = None
    resultBGColor = (1.0, 1.0, 1.0)

    def limit_key_text_field(*_):
        text = cmds.textField("keyTextField", query=True, text=True)
        if len(text) > 1:
            cmds.textField("keyTextField", edit=True, text=text[:1])

    if cmds.window(layout, exists=True):
        cmds.deleteUI(layout, window=True)

    window = cmds.window(
        layout,
        title="Santi Center Pivot Snap",
        widthHeight=(width, height),
        sizeable=True,
        resizeToFitChildren=False,
    )

    main_layout = cmds.columnLayout(adjustableColumn=True, parent=window)

    controls_layout = cmds.rowLayout(
        numberOfColumns=6,
        adjustableColumn=4,
        columnWidth6=(
            50,
            40,
            45,
            width - 135 - testButtonWidth - resultTextWidth,
            testButtonWidth,
            resultTextWidth,
        ),
        parent=main_layout,
    )

    cmds.checkBox(
        "shiftCheckBox",
        label="Shit",
        parent=controls_layout,
    )
    cmds.checkBox(
        "altCheckBox",
        label="Alt",
        parent=controls_layout,
    )
    cmds.checkBox(
        "ctrlCheckBox",
        label="Ctrl",
        parent=controls_layout,
    )
    cmds.textField(
        "keyTextField",
        text="",
        editable=True,
        changeCommand=limit_key_text_field,
        parent=controls_layout,
    )
    cmds.button(
        "testButton",
        label="Test",
        width=testButtonWidth,
        parent=controls_layout,
    )
    cmds.text(
        "resultText",
        label=result,
        align="center",
        width=resultTextWidth,
        backgroundColor=resultBGColor,
        parent=controls_layout,
    )

    cmds.showWindow(window)
    cmds.window(window, edit=True, widthHeight=(width, height))


create_center_pivot_snap_ui()
