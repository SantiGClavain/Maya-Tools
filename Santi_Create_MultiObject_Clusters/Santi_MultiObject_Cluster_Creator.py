import maya.cmds as cmds
import re


# Layout variables
layoutName = "Santi_MultiObject_Cluster_Creator"
layoutTittle = "Santi_Multi_Object_Cluster_Creator"
windowWidth = 300
windowHeight = 300

colorRed = (1, 0.2, 0.2)
colorBlue = (0.1690000295639038, 0.4879000186920166, 1.0)
colorGreen = (0.2, 1, 0.2)
colorBG = (0.3, 0.3, 0.3)

multiObjectClustersSet = "MultiObject_Clusters_Set"


# ---------------------------------------------------------------------------
# Logic
# ---------------------------------------------------------------------------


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


# ---------------------------------------------------------------------------
# Callbacks
# ---------------------------------------------------------------------------


def create_cluster_button_callback(*args):
    create_clusters_on_selected_borders()


# ---------------------------------------------------------------------------
# Layout
# ---------------------------------------------------------------------------


def build_layout():
    main_column = cmds.columnLayout(
        adjustableColumn=True,
        rowSpacing=8,
        columnAttach=("both", 10),
        backgroundColor=colorBG,
    )

    cmds.button(
        "createClusterButton",
        label="Create Clusters",
        backgroundColor=colorBlue,
        command=create_cluster_button_callback,
    )

    return main_column


def show_ui():
    if cmds.window(layoutName, exists=True):
        cmds.deleteUI(layoutName, window=True)

    window = cmds.window(
        layoutName,
        title=layoutTittle,
        widthHeight=(windowWidth, windowHeight),
        sizeable=True,
        backgroundColor=colorBG,
    )

    build_layout()
    cmds.showWindow(window)
    return window


if __name__ == "__main__":
    show_ui()
