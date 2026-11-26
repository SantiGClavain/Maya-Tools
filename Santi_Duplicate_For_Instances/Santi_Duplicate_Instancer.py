import maya.cmds as cmds
import re


title = "Santi_Duplicate_Instancer"
DuplicateInstancerLayout = "DuplicateInstancerLayout"
windowHeight = 300
windowWidth = 300

colorGreen = (0.35, 0.75, 0.35)
colorRed = (0.85, 0.25, 0.25)
coloBlue = (0.25, 0.45, 0.85)
colorWhite = (1.0, 1.0, 1.0)
colorBlack = (0.0, 0.0, 0.0)

selectionList = "selectionList"
addSelectionButton = "addSelectionButton"
quitItemButton = "quitItemButton"
clearListButton = "clearListButton"
parentTextField = "parentTextField"
addParentButton = "addParentButton"
clearParentButton = "clearParentButton"
duplicateInstanceButton = "duplicateInstanceButton"
duplicateSelectedInstanceButton = "duplicateSelectedInstanceButton"
createClusterButton = "createClusterButton"
repeatDuplicateInstanceCommand = 'python("import {0}; {0}.run_duplicate_instances()")'.format(__name__)
multiObjectClustersSet = "MultiObject_Clusters_Set"


def duplicate_objects_to_parent(original_objects, empty_warning):
    previous_selection = cmds.ls(selection=True, long=True) or []

    try:
        parent_group = cmds.textFieldGrp(parentTextField, query=True, text=True)

        if not original_objects:
            cmds.warning(empty_warning)
            return

        if not parent_group:
            cmds.warning("Parent Group is empty.")
            return

        if not cmds.objExists(parent_group):
            cmds.warning("Parent Group does not exist: {0}".format(parent_group))
            return

        for original_object in original_objects:
            if not cmds.objExists(original_object):
                cmds.warning("Original object does not exist: {0}".format(original_object))
                continue

            original_short_name = original_object.rsplit("|", 1)[-1]
            duplicate_name = "{0}_1".format(original_short_name)
            duplicate_object = cmds.duplicate(
                original_object,
                name=duplicate_name,
                returnRootsOnly=True,
            )[0]
            cmds.parent(duplicate_object, parent_group)
    finally:
        existing_previous_selection = [
            selected_object
            for selected_object in previous_selection
            if cmds.objExists(selected_object)
        ]

        if existing_previous_selection:
            cmds.select(existing_previous_selection, replace=True)
        else:
            cmds.select(clear=True)


def duplicate_instances_action():
    original_objects = cmds.textScrollList(selectionList, query=True, allItems=True) or []
    duplicate_objects_to_parent(
        original_objects,
        "Original objects list is empty.",
    )


def duplicate_selected_instances_action(*args):
    selected_original_objects = cmds.textScrollList(
        selectionList,
        query=True,
        selectItem=True,
    ) or []

    duplicate_objects_to_parent(
        selected_original_objects,
        "No original objects selected in the list.",
    )


def get_selected_edges():
    selection = cmds.ls(selection=True, flatten=True) or []
    return cmds.filterExpand(selection, selectionMask=32) or []


def get_mesh_from_edge(edge):
    return edge.split(".e[", 1)[0]


def get_edge_index(edge):
    match = re.search(r"\.e\[(\d+)\]$", edge)
    if not match:
        return None
    return int(match.group(1))


def get_numbers_after_colon(poly_info_line):
    if ":" not in poly_info_line:
        return []
    return [int(number) for number in re.findall(r"\d+", poly_info_line.split(":", 1)[1])]


def get_edge_faces(edge):
    info = cmds.polyInfo(edge, edgeToFace=True) or []
    if not info:
        return []
    return get_numbers_after_colon(info[0])


def get_edge_vertices(edge):
    info = cmds.polyInfo(edge, edgeToVertex=True) or []
    if not info:
        return []
    return get_numbers_after_colon(info[0])


def is_border_edge(edge):
    return len(get_edge_faces(edge)) == 1


def build_border_components(mesh):
    edge_count = cmds.polyEvaluate(mesh, edge=True) or 0
    border_edges = {}
    vertex_to_edges = {}

    for edge_index in range(edge_count):
        edge = "{}.e[{}]".format(mesh, edge_index)

        if not is_border_edge(edge):
            continue

        vertices = get_edge_vertices(edge)
        if len(vertices) != 2:
            continue

        border_edges[edge_index] = vertices

        for vertex in vertices:
            vertex_to_edges.setdefault(vertex, set()).add(edge_index)

    component_by_edge = {}
    edges_by_component = {}
    visited_edges = set()
    component_id = 0

    for edge_index in border_edges:
        if edge_index in visited_edges:
            continue

        stack = [edge_index]
        component_edges = []
        visited_edges.add(edge_index)

        while stack:
            current_edge = stack.pop()
            component_edges.append(current_edge)
            component_by_edge[current_edge] = component_id

            for vertex in border_edges[current_edge]:
                for connected_edge in vertex_to_edges.get(vertex, set()):
                    if connected_edge in visited_edges:
                        continue

                    visited_edges.add(connected_edge)
                    stack.append(connected_edge)

        edges_by_component[component_id] = component_edges
        component_id += 1

    return {
        "component_by_edge": component_by_edge,
        "edges_by_component": edges_by_component,
    }


def get_unique_selected_border_components():
    selected_edges = get_selected_edges()
    component_cache = {}
    used_borders = set()
    unique_components = []

    for edge in selected_edges:
        if not is_border_edge(edge):
            continue

        mesh = get_mesh_from_edge(edge)
        edge_index = get_edge_index(edge)

        if edge_index is None:
            continue

        if mesh not in component_cache:
            component_cache[mesh] = build_border_components(mesh)

        border_id = component_cache[mesh]["component_by_edge"].get(edge_index)
        if border_id is None:
            continue

        border_key = (mesh, border_id)
        if border_key in used_borders:
            continue

        used_borders.add(border_key)
        unique_components.append((mesh, border_id, component_cache[mesh]))

    return unique_components


def get_border_component_edges(mesh, border_data, border_id):
    edge_indices = border_data["edges_by_component"].get(border_id, [])
    return ["{}.e[{}]".format(mesh, edge_index) for edge_index in edge_indices]


def get_cluster_name(mesh, border_id):
    clean_mesh_name = re.sub(r"\W+", "_", mesh).strip("_")
    return "{}_border_{}_cluster".format(clean_mesh_name, border_id + 1)


def add_clusters_to_set(cluster_handles):
    if not cluster_handles:
        return None

    if cmds.objExists(multiObjectClustersSet):
        cmds.sets(cluster_handles, addElement=multiObjectClustersSet)
        return multiObjectClustersSet

    return cmds.sets(cluster_handles, name=multiObjectClustersSet)


def create_clusters_on_selected_borders():
    border_components = get_unique_selected_border_components()
    created_clusters = []
    cluster_handles = []

    if not border_components:
        cmds.select(clear=True)
        cmds.warning("No border edges found in the current selection.")
        return []

    for mesh, border_id, border_data in border_components:
        border_edges = get_border_component_edges(mesh, border_data, border_id)

        if not border_edges:
            continue

        cluster_result = cmds.cluster(
            border_edges,
            name=get_cluster_name(mesh, border_id),
        )
        created_clusters.append(cluster_result)

        if len(cluster_result) > 1:
            cluster_handles.append(cluster_result[1])

    add_clusters_to_set(cluster_handles)

    if cluster_handles:
        cmds.select(cluster_handles, replace=True)

    return created_clusters


def create_cluster_button_callback(*args):
    create_clusters_on_selected_borders()



def add_selection(control, *args):
    selected_objects = cmds.ls(selection=True, long=True) or []

    if cmds.textScrollList(control, exists=True):
        for selected_object in selected_objects:
            cmds.textScrollList(control, edit=True, append=selected_object)
    elif cmds.textFieldGrp(control, exists=True) and selected_objects:
        cmds.textFieldGrp(control, edit=True, text=selected_objects[0])


def add_parent(*args):
    add_selection(parentTextField)


def select_item_from_list(*args):
    selected_items = cmds.textScrollList(selectionList, query=True, selectItem=True) or []

    if selected_items:
        cmds.select(selected_items, replace=True)


def quit_item(*args):
    selected_items = cmds.textScrollList(selectionList, query=True, selectItem=True) or []

    if selected_items:
        cmds.textScrollList(selectionList, edit=True, removeItem=selected_items)


def clear_List(control, *args):
    if cmds.textScrollList(control, exists=True):
        cmds.textScrollList(control, edit=True, removeAll=True)
    elif cmds.textFieldGrp(control, exists=True):
        cmds.textFieldGrp(control, edit=True, text="")


def run_duplicate_instances(*args):
    duplicate_instances_action()
    cmds.repeatLast(
        addCommand=repeatDuplicateInstanceCommand,
        addCommandLabel="Duplicate Instances",
    )


def show_duplicate_instancer_window():
    if cmds.window(DuplicateInstancerLayout, exists=True):
        cmds.deleteUI(DuplicateInstancerLayout, window=True)

    window = cmds.window(
        DuplicateInstancerLayout,
        title=title,
        widthHeight=(windowWidth, windowHeight),
        sizeable=True,
    )

    cmds.columnLayout(adjustableColumn=True, rowSpacing=4)

    cmds.text(label="Original objects list", align="left")
    cmds.textScrollList(
        selectionList,
        height=105,
        allowMultiSelection=True,
        doubleClickCommand=select_item_from_list,
    )

    selection_buttons_layout = cmds.formLayout(height=28)
    cmds.button(
        addSelectionButton,
        label="Add Selection",
        backgroundColor=colorGreen,
        command=lambda *args: add_selection(selectionList),
    )
    cmds.button(
        quitItemButton,
        label="Remove Item",
        backgroundColor=colorRed,
        command=quit_item,
    )
    cmds.button(
        clearListButton,
        label="Clear List",
        command=lambda *args: clear_List(selectionList),
    )
    cmds.formLayout(
        selection_buttons_layout,
        edit=True,
        attachForm=[
            (addSelectionButton, "left", 0),
            (addSelectionButton, "top", 0),
            (addSelectionButton, "bottom", 0),
            (quitItemButton, "top", 0),
            (quitItemButton, "bottom", 0),
            (clearListButton, "right", 0),
            (clearListButton, "top", 0),
            (clearListButton, "bottom", 0),
        ],
        attachPosition=[
            (addSelectionButton, "right", 1, 34),
            (quitItemButton, "left", 1, 34),
            (quitItemButton, "right", 1, 67),
            (clearListButton, "left", 1, 67),
        ],
    )
    cmds.setParent("..")

    cmds.textFieldGrp(
        parentTextField,
        label="Parent Group",
        columnWidth2=(85, 100),
        adjustableColumn=2,
    )

    parent_buttons_layout = cmds.formLayout(height=28)
    cmds.button(
        addParentButton,
        label="Add Selection",
        backgroundColor=colorGreen,
        command=add_parent,
    )
    cmds.button(
        clearParentButton,
        label="Clear List",
        command=lambda *args: clear_List(parentTextField),
    )
    cmds.formLayout(
        parent_buttons_layout,
        edit=True,
        attachForm=[
            (addParentButton, "left", 0),
            (addParentButton, "top", 0),
            (addParentButton, "bottom", 0),
            (clearParentButton, "right", 0),
            (clearParentButton, "top", 0),
            (clearParentButton, "bottom", 0),
        ],
        attachPosition=[
            (addParentButton, "right", 1, 50),
            (clearParentButton, "left", 1, 50),
        ],
    )
    cmds.setParent("..")

    cmds.separator(height=12, style="none")
    cmds.button(
        createClusterButton,
        label="Create Multi Cluster",
        height=28,
        backgroundColor=colorGreen,
        command=create_cluster_button_callback,
    )

    cmds.separator(height=12, style="none")
    cmds.button(
        duplicateInstanceButton,
        label="Duplicate Instances",
        height=40,
        backgroundColor=coloBlue,
        command=run_duplicate_instances,
    )
    cmds.button(
        duplicateSelectedInstanceButton,
        label="Duplicate Selected Instances",
        height=40,
        backgroundColor=coloBlue,
        command=duplicate_selected_instances_action,
    )

    cmds.showWindow(window)
    return window


show_duplicate_instancer_window()
