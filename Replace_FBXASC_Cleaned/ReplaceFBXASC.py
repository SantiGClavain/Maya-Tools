import pymel.core as pm

def GetName (obj):
    name = obj.shortName()
    return name

def hasASCII (Name):
    i = Name.find("FBX")
    isAscii = True
    if i == -1:
        isAscii = False
       # print (Name + " ya no contiene ningun ASCII")
    return isAscii

def checkAscii (obj):
    Name = obj.nodeName()
    if hasASCII(Name) == True:
        ReplaceASCII(obj, "FBXASC")
        
    
def getFirstASCII (Name, FBX):
    i = Name.find(FBX)
    char = ''
    for l in range(9):
        char = char + Name[i+l]    
    return char

def ReplaceASCII(obj, FBX):
    oldName = obj.nodeName()
    if hasASCII (oldName) == True:
        word = getFirstASCII(oldName, FBX)
        name = oldName.replace(word, "_")
        pm.rename(obj, name)
        checkAscii(obj)

def CleanFBXASC():
    selection = pm.ls(sl = True)
    totalCount = len(selection)
    fbx = 'FBXASC'
    count = 0
    for obj in selection:
        if hasASCII (obj) == True:
            count += 1
            oldName = obj.nodeName()
            ReplaceASCII(obj, fbx)
            newName = obj.nodeName()
            print (oldName + " se ha renombrado como " + newName )
    print ("Se ha renombrado " + str(count) + " nodos de un total de " + str(totalCount) + " nodos")
    
def CleanHierarchy():
    pm.select(hierarchy = True)
    CleanFBXASC()
    
def CleanAll():
    pm.select(all = True)
    pm.select(hierarchy = True)
    CleanFBXASC()

#CleanHierarchy()
#CleanAll()
#CleanFBXASC()