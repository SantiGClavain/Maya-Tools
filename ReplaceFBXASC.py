import pymel.core as pm

def CreateFBXASCList():
    start = pm.timerX()
    print("Creating FBXASC Selection List")
    pm.select(hi = True, ado = True)
    for i in pm.ls(sl = True):
        isFBXASC = "FBXASC" in i.name()
        if isFBXASC == False:        
            pm.select( i , d = True)
            print(i + " purged from FBXASC selection list")            
    totalTime = pm.timerX(startTime = start)
    print("FBXASC Selection List created in " + str(totalTime) + " seconds. " + str(len(pm.ls(sl = True)))+ " objects selected")
    print("Start FBXASC Renaming")

#Esta función toma la primera palabra que empieze por FBXASC y añade los tres numeros posteriores = FBXASC***
def getFirstASCII (Name, FBX):
    i = Name.find(FBX)
    char = ''
    for l in range(9):
        char = char + Name[i+l]    
    return char

#Esta función reemplaza todas las palabras que coincidan con el FBXASC que nos devolvió la función getFirstASCII() por "_"
def ReplaceASCII(obj, FBX):
    oldName = obj.name()
    word = getFirstASCII(oldName, FBX)
    name = oldName.replace(word, "_")
    pm.rename(obj, name)

#Esta función ejecuta los comandos que reemplaza el FBXASC en las palabras que aún la contenga y deselecciona los elementos que no contiene dicha coincidencia
def CleanFBXASC():
    selection = pm.ls(sl = True)
    fbx = 'FBXASC'
    for obj in selection:
        objName = obj.name()
        if fbx in objName:
            ReplaceASCII(obj, fbx)
        else:
            pm.select( obj , d = True)
            print (obj + " ya no contiene FBXASC")

#Esta función solo checkea si entre toda la selección hay un FBXASC, si la hay para de buscar y ejecuta la limpieza otra vez, es necesario para generar ciclos
def CheckFBXASC():
    selection = pm.ls(sl = True)
    fbx = 'FBXASC'
    for obj in selection:
        objName = obj.name()
        isFBX = fbx in objName
        #print(objName + ", " + str(isFBX))
        if isFBX == True:
            #print ("Se ha encontrado un FBXASC")
            return True

#Esta función revisa si hay FBXASC para hacer una tanda de CleanFBXASC y ejecuta RepeatCleanFBXASC al final
def StartCleanFBXASC():
    if CheckFBXASC() == True:
        CleanFBXASC()
        RepeatCleanFBXASC()

#Esta RepeatCleanFBXASC() hace lo mismo que StartCleanFBXASC pero ejecutando StartCleanFBXASC al final si se da coincidencia
def RepeatCleanFBXASC():
    if CheckFBXASC() == True:
        CleanFBXASC()
        StartCleanFBXASC()

start = pm.timerX() 
CreateFBXASCList()
elements = str(len(pm.ls(sl = True)))
StartCleanFBXASC() 
totalTime = pm.timerX(startTime = start)
print("Renamed "+ elements +" FBXASC objects in " + str(totalTime) + " seconds. ")


""" TRASH ----------------------------------------------------------------

La gracia del Script consiste en ejecutar dos funciones 
que hacen lo mismo pero con distinto nombre
de manera que una se dirige a la otra si se cumple una misma condición
y el ciclo se rompe tan pronto una de las funciones se de cuenta
que ya no quedan FBXASC

print("Selecting Items")
pm.select(hi = True, ado = True)

selection =  pm.ls(sl = True)
name = selection[0]
print ("FBXASC" in selection[0].shortName())


print("Se ha limpiado con exito los FBXASC de la seleccion")    
"""









