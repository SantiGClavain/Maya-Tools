import re

import maya.cmds as cmds


ASCII_PATTERN = re.compile(r"FBXASC.{3}")


def GetName(obj):
    """Return the short node name, without Maya DAG path."""
    return str(obj).split("|")[-1]


def hasASCII(name):
    return ASCII_PATTERN.search(GetName(name)) is not None


def getFirstASCII(name, fbx):
    short_name = GetName(name)
    index = short_name.find(fbx)
    if index == -1:
        return ""
    return short_name[index:index + 9]


def _clean_name(name):
    return ASCII_PATTERN.sub("_", GetName(name))


def _sort_for_safe_renaming(nodes):
    # Rename deeper DAG nodes first so parent renames do not invalidate child paths.
    return sorted(nodes, key=lambda node: str(node).count("|"), reverse=True)


def ReplaceASCII(obj, FBX="FBXASC"):
    old_name = GetName(obj)
    if not hasASCII(old_name):
        return obj

    new_name = _clean_name(old_name)
    if new_name == old_name:
        return obj

    return cmds.rename(obj, new_name)


def checkAscii(obj):
    if hasASCII(obj):
        return ReplaceASCII(obj, "FBXASC")
    return obj


def CleanFBXASC():
    selection = cmds.ls(selection=True, long=True) or []
    total_count = len(selection)
    count = 0

    for obj in _sort_for_safe_renaming(selection):
        if not cmds.objExists(obj):
            continue

        old_name = GetName(obj)
        if hasASCII(old_name):
            count += 1
            new_obj = ReplaceASCII(obj, "FBXASC")
            new_name = GetName(new_obj)
            print(old_name + " se ha renombrado como " + new_name)

    print("Se ha renombrado " + str(count) + " nodos de un total de " + str(total_count) + " nodos")


def CleanHierarchy():
    cmds.select(hierarchy=True)
    CleanFBXASC()


def CleanAll():
    cmds.select(all=True)
    cmds.select(hierarchy=True)
    CleanFBXASC()


# CleanHierarchy()
# CleanAll()
# CleanFBXASC()
