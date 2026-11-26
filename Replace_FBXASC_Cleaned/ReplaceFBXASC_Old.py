import pymel.core as pm

def getFirstASCII (Name, FBX):
    i = Name.find(FBX)
    char = ''
    for l in range(9):
        char = char + Name[i+l]    
    return char

def ReplaceASCII(obj, FBX):
    oldName = obj.nodeName()
    word = getFirstASCII(oldName, FBX)
    name = oldName.replace(word, "_")
    pm.rename(obj, name)

def CleanFBXASC():
    if len(pm.ls(sl = True)) > 0:
        selection = pm.ls(sl = True)[0]
        fbx = 'FBXASC'
        ReplaceASCII(selection, fbx)
    else:
        print ("No se ha seleccionado nada")

CleanFBXASC()            
"""Trash"""
    """if len(selection) > 0:
        ReplaceASCII(selection, fbx)
    else:

"""

selection = pm.ls(sl = True)[0]
short = selection. nodeName()
print (short)

if len(pm.ls(sl = True)) > 0:
    selection = pm.ls(sl = True)[0]
    print (selection)


"""
selection = pm.ls(sl = True)
fbx = 'FBXASC'
"""

"""
#Estas 4 lineas sirve para testear los def
testFirstObj = selection[0]
testWord = getFirstASCII(testFirstObj, fbx)
print (testWord)
ReplaceASCII(testFirstObj, fbx)
"""
"""    
for i in range(selection):
    #Name = obj.shortName()
    #n = Name.count(fbx)
    print (selection[i].shortName())
"""
"""
    while Name().count(fbx) > 0:
        ReplaceASCII(obj, fbx)
        """
        
"""        
    if fbx in oldName:
        n = oldName.count(fbx)        
        for _ in range(n):
"""       
        
            """print ('repeticion' + str(a+1))
            i = oldName.find(fbx)
            print (i)
            char = ''
            for l in range(9):
                char = char+name[i+l] #Aqui se crea la palabra completa a reemplazar                
        name = oldName.replace(char, "_")
        pm.rename(oldName, name)
        print (char)
        print(oldName)
        print (oldName.count(char))
        print (name)"""


                
            