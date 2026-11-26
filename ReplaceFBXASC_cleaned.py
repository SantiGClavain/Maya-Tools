import pymel.core as pm

def GetName (obj):
    name = obj.shortName()
    return name

def getFirstASCII (Name, FBX):
    i = Name.find(FBX)
    char = ''
    for l in range(9):
        char = char + Name[i+l]    
    return char

def ReplaceASCII(obj, FBX):
    oldName = obj.shortName()
    word = getFirstASCII(oldName, FBX)
    name = oldName.replace(word, "_")
    pm.rename(obj, name)

def CleanFBXASC():
    selection = pm.ls(sl = True)
    fbx = 'FBXASC'
    for obj in selection:
        objName = GetName(obj)
        ReplaceASCII(obj, fbx)

CleanFBXASC()