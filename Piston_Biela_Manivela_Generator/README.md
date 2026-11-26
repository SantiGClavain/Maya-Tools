# Piston_Biela_Manivela_Generator — v1

Herramienta para Maya con maya.cmds. Crea y asigna kits de locators de referencia.
Incluye rigs hidraulicos y de biela-manivela centrada o descentrada,
con variantes Joints y Locators.

## Abrir en Maya

Ejecutar en Maya, en la pestana Python
del Script Editor (ajustar la ruta si se mueve el proyecto):

```python
import sys

project_path = r"C:\Users\sgonzalez\OneDrive - Virtualware 2007 S.A\Programacion\MEL\Piston_Biela_Manivela_Generator"
if project_path not in sys.path:
    sys.path.insert(0, project_path)

import Piston_Biela_Manivela_Generator as pbm
pbm.show()
```

Tambien se puede abrir el archivo Python en el Script Editor y ejecutarlo.
Cuando no existe `__file__`, se consulta el archivo asociado a las pestanas
del Script Editor para localizar `images` junto al script, sin rutas fijas.
Mantener el nombre `Piston_Biela_Manivela_Generator.py`. Si hay varias copias
abiertas, se prioriza la que tiene el foco; si la ruta es ambigua o solo se ha
pegado codigo sin archivo asociado, se muestra el panel provisional sin imagen.

Se puede cambiar la modalidad y el tipo de rig. La modalidad actualiza el
texto, la imagen de referencia y el boton de crear set. Este boton crea un locator
padre `Biela_Manivela_Kit` en el origen y carga su ruta en el campo Set.
Seleccionar selecciona ese kit en Maya. Cada pulsacion crea un kit nuevo;
Maya resuelve las colisiones de nombres con sufijos numericos, sin reemplazar kits.
La ventana recuerda el ultimo kit creado para cada modalidad mientras permanece
abierta. Add limpia la asignacion actual y carga el unico kit seleccionado,
ajustando la modalidad a la del kit. Si la seleccion no es valida, el campo
queda vacio. Clear limpia la asignacion de la modalidad actual sin borrar objetos.

Construir rig se activa cuando el kit asignado tiene su modalidad, locators,
conexiones de referencia y jerarquia completas. Se permite recolocar y renombrar
los elementos. Se admiten tambien los nombres de modalidad antiguos Centrado y
Descentrado. La interfaz refresca el estado al cambiar seleccion, borrar o
renombrar objetos y al usar Undo/Redo, y vuelve a validar al pulsar Construir rig.
Para Piston_Hidraulico construye la variante Joints o Locators descrita abajo.
Para Biela_Manivela_Centrado + Joints crea las cadenas, el seguimiento de la
manivela y el IK de la biela. La variante Locators sustituye los huesos por transforms.
El mecanismo descentrado dispone tambien de ambas variantes.

### Biela-manivela descentrada con locators

Comparte los controles de eje, la proyeccion ManiFollower y el calculo de
Pitágoras con la variante Joints. No crea joints, IK ni effectors. Los nombres
de referencia ManiJntRoot/End y BielaJntRoot/End se conservan en el resultado,
pero en esta modalidad contienen transforms con formas locator.
CCMani es un circulo `CC_<RigName>_Manivela` dentro de CCGrp, de radio igual
a la distancia inicial entre centro y extremo de manivela. Su plano es YZ
del Setup (normal X); rotateX gira la manivela. Un parentConstraint lleva
el locator raiz y un aimConstraint orienta la biela hacia BielaPivotAux.
El extremo de la biela hereda orientacion y longitud local de su raiz.
Solo se ven CCMani, CCAxis1, CCAxis2, BielaPivot y ManiJntEnd. Los dibujos
de Setup y ManiJntRoot se alojan en transforms Display ocultos para mantener
visibles sus descendientes sin cambiar visibility de los shapes.
Create Baking Set incluye los cuatro elementos de CCGrp y ManiJntEnd.
Se mantiene la limitacion existente: el calculo no compensa escalado del rig.

## Referencias generadas

El campo editable Rig Base Name, bajo la asignacion del kit, establece el nombre
base para la futura construccion. Al cambiar de modalidad se carga su valor:
`Hidraulic_Piston`, `Biela_Manivela_Centered` o `Biela_Manivela_Decentered`.
Al construir se consulta en la variable Python `rigName` (equivalente a `$rigName`
en MEL), se eliminan espacios al inicio/final y se usa `A` si queda vacio.
Si comienza por un numero, se muestra un aviso y se interrumpe la ejecucion.

Debajo aparece **Delete Locators Set**, desmarcado por defecto. Al marcarlo,
Construir Rig elimina el kit asignado solo despues de una construccion correcta,
vacia su campo y desactiva el boton. Los errores o modalidades pendientes no
borran el kit. Construccion y borrado se agrupan en el mismo paso de Undo.
El IK del piston hidraulico se crea con visibility desactivada.

En ambas variantes hidraulicas cada CC tiene un grupo padre con su mismo nombre
y sufijo `_Pivot`, obtenido duplicando solo su transform. `CCPistonRootPivot` y
`CCPistonHeadPivot` guardan la colocacion inicial; los CC quedan con translate y
rotate a cero y scale a uno, para poder resetearlos desde sus canales.
Las formas de los locators auxiliares generados se ocultan; las formas de Setup
y de los CC quedan visibles en ambas versiones. Se ocultan shapes, no sus transform padres, para que
los controles sigan visibles. El kit de referencias conserva su propia visibilidad.

El desplegable Mecanismo ofrece `Biela_Manivela_Centrado`,
`Biela_Manivela_Descentrado` y `Piston_Hidraulico`.

La modalidad `Piston_Hidraulico` muestra `images/Piston_Hidraulico.png` y crea
un locator `Piston_Hidraulico_Kit` en (0, 0, 0), con dos locators hijos directos:
`Piston_Hidraulico_Root` en (0, 0, 0) y `Piston_Hidraulico_End` en (0, 3, 0).
El kit se asigna al campo Set igual que en las otras modalidades.
Con salida Joints se puede construir el primer tramo del rig hidraulico.

### Primer tramo del rig hidraulico con joints

`set_name(rigName, sufix, prefix="")` devuelve `rigName_sufix` o
`prefix_rigName_sufix`. Los prefijos `CC` y `CC_` producen el mismo resultado.

Se crea Setup en Root, un joint Root con End y Head como hijos directos,
ambos situados inicialmente en el extremo del piston. Head queda fuera de la
cadena del IK, disponible para la parte extensible. Scalator es hijo de Head, coincidente
con el y orientado hacia Root. El eje longitudinal de los joints es X.
El IK RP va de Root a End y cuelga de Setup. El locator `pistonPV` se crea
despues del control `CCPistonRoot`, como hijo suyo en (0, 0, -1) local.
Un `poleVectorConstraint`, referenciado como `pistonPVConstraint`, lo conecta
al `pistonIK`. Al depender del control independiente, no del joint resuelto,
no se necesita el vectorProduct de la version anterior.

Las referencias Python no llevan `$` (ese prefijo pertenece a MEL).
`build_hydraulic_joints` devuelve un diccionario con las referencias de los
elementos principales: `setupLoc`, `jntPistonRoot`, `jntPistonEnd`,
`jntPistonHead`, `jntPistonScalator`, `pistonPV`, `pistonIK`,
`pistonPVConstraint`, `controlGrp`, `CCPistonRoot`, `CCPistonHead`,
`scalatorParent`, `scalatorInit`, `scalatorEnd`, `ScalatorDivider`,
`headPointConstraint`, `scalatorOrientConstraint` y `scalatorPointConstraint`.

Control_grp contiene los locators CC_Root y CC_Head (con el nombre base entre
prefijo y sufijo), alineados inicialmente con sus joints. Controlan mediante
pointConstraint el joint Root y el IK, respectivamente. CC_Head tambien controla
la posicion de Head mediante pointConstraint; Head hereda la rotacion de Root
por jerarquia y puede extenderse independientemente del tramo Root-End del IK.
Bajo CC_Head se crea Scalator, orientado mediante orientConstraint hacia la
rotacion de Root, con Scalator_Init reseteado y Scalator_End siguiendo la posicion
del joint Root mediante pointConstraint.

`ScalatorDivider` es un multiplyDivide llamado `Scalator_<rigName>_DistanceDivider`,
en modo Divide. input2X guarda el translateX inicial de Scalator_End; input1X
recibe translateX actual de Scalator_End, y outputX controla scaleX del
joint Scalator. La proporcion es distancia actual sobre distancia inicial:
la escala empieza en 1 y se actualiza al mover CC_Head.
La construccion se agrupa en un Undo; el IK conserva la longitud inicial Root-End.

### Rig hidraulico con locators

Seleccionar Piston_Hidraulico y Tipo de rig Locators. Se mantienen Setup,
Control_grp y los controles CCPistonRoot y CCPistonHead. No se crean joints ni IK.
`pistonRoot` (sufijo Root) sigue a CCPistonRoot mediante pointConstraint y apunta
con Y positivo a CCPistonHead mediante aimConstraint. `pistonPV`, hijo de
CCPistonRoot en (0, 0, -1) local, sirve como worldUpObject del constraint con
worldUpType object y upVector (0, 0, -1), sin depender de los locators resueltos.
`pistonEnd` (sufijo End) es hijo de Root, conserva rotacion local cero y sigue
la posicion de CCPistonHead. Bajo End se crea el grupo `ScalatorLoc` (sufijo Scalator).

Los grupos de medida scalatorParent, scalatorInit y scalatorEnd se conservan,
adaptados a Y: scalatorParent sigue la orientacion de Root y scalatorEnd su
posicion. ScalatorDivider divide translateY actual de scalatorEnd por su valor
inicial usando input1Y/input2Y; outputY controla ScalatorLoc.scaleY. La escala
inicial es 1. La opcion Delete Locators Set tambien funciona con esta variante.
Root y Head no deben coincidir ni alinearse con el vector de referencia Z del
aimConstraint durante el movimiento, pues en esos casos la orientacion es singular.

Para las dos modalidades de biela-manivela:

En Centrado + Joints, `padreRig` (tambien devuelto como `setupLoc`) es un locator
con sufijo Setup y copia posicion y orientacion del kit. Contiene dos cadenas:
`ManiJntRoot` (Mani_Jnt_Root) -> `ManiJntEnd` (Mani_Jnt_End), y
`BielaJntRoot` (Biela_Jnt_Root) -> `BielaJntPivot` (Biela_Jnt_Pivot).
Los joints copian posicion global de Center, Radius, Radius y Biela_Pivot,
respectivamente. Maya orienta ManiJntRoot con X hacia ManiJntEnd mediante
orientJoint xyz y referencia secundaria yup, usando las posiciones de los
locators. ManiJntEnd hereda esa orientacion, con rotate y jointOrient a cero.
La biela usa la misma logica: BielaJntRoot orienta X hacia BielaJntPivot y este
hereda su orientacion. En ambas cadenas, translateX del hijo da la longitud
local inicial; translateY/Z quedan en cero salvo precision numerica. No se copia
la escala del kit. Se rechazan tramos con posiciones iniciales coincidentes.

BielaJntRoot sigue a ManiJntEnd mediante pointConstraint. BielaIK usa ikSCsolver
desde BielaJntRoot hasta BielaJntPivot y cuelga de Setup.
`BielaAxisParent` (sufijo Axis_Biela_grp) sigue la posicion de ManiJntRoot.
Al crearse orienta +X hacia la posicion inicial de BielaJntPivot; el Aim temporal
se elimina antes de conectar el IK. La orientacion queda fija respecto a Setup,
sin BielaPV ni AimConstraint permanente. Su hijo locator `BielaLoc` (Biela_Pivot_Loc) tiene rotacion
local cero y conduce BielaIK mediante pointConstraint.

`RadiusCoordLoc` (sufijo RadiusCoord_Loc) es hijo de BielaAxisParent y sigue
a ManiJntEnd mediante pointConstraint. Su translateX mide la componente
longitudinal y su translateY la lateral en el plano del mecanismo.
Power2 calcula L^2 desde BielaJntPivot.translateX; RadiusCoordPower2 eleva
la componente lateral al cuadrado. BielaMinus resta ambos cuadrados;
Square2 extrae la raiz (potencia 0.5) y Plus suma la componente longitudinal.
Su output1D conduce BielaLoc.translateX:
`sqrt(L^2 - RadiusCoordLoc.translateY^2) + RadiusCoordLoc.translateX`.
No se necesitan nodos sin/cos ni un desfase del rotateZ.
El eje fijo elimina la dependencia circular Axis -> Loc -> IK -> Pivot -> Axis
que tenia el montaje anterior con el Aim vivo.

La variante Centrado / Locators mantiene como hijos directos de Setup:
CCManivela (circulo NURBS en su plano XY), ManiLocEnd, BielaLoc y RadiusCoordGrp
(sufijo RadiusCoord_Grp). El radio del circulo corresponde al radio inicial de
la manivela. Su offsetParentMatrix conserva el reposo y deja rotateZ en cero.
ManiLocEnd sigue la orbita del circulo con un parentConstraint solo de posicion
y apunta con +X hacia BielaLoc mediante aimConstraint.
RadiusCoordGrp conserva la orientacion del eje del piston y sigue la posicion
del circulo mediante pointConstraint. Su hijo RadiusCoord es un grupo sin shape
que sigue a ManiLocEnd mediante pointConstraint: X longitudinal, Y lateral.
BielaLoc recibe el marco de RadiusCoordGrp mediante offsetParentMatrix y el
calculo del recorrido en translateX. Setup.bielaLength conserva la longitud
inicial de la biela como entrada independiente. Se mantienen los cinco nodos
matematicos separados. Setup, circulo y ambos locators quedan visibles.
No se crean joints ni IK. El Layout aplica Delete Locators Set al terminar.

Las referencias son locators. Las posiciones iniciales se expresan en las
unidades de la escena. En Centrado, `Manivela_Radius` es hijo de `Manivela_Center`;
en Descentrado, `Manivela_End_Loc` es hijo de `Manivela_Center_Loc`. El resto son
hijos directos del kit, cuyo transform inicial es identidad. El kit descentrado
se llama `Biela_Manivela_Descentrado_Kit`. Incluye una curva lineal entre
Slider_Axis_Point_Loc y Biela_Pivot_Loc: cada CV tiene un cluster cuyo handle
oculto es hijo del locator correspondiente. La curva no hereda el transform
del kit para evitar duplicar el movimiento recibido mediante los clusters.

| Locator | Centrado | Descentrado |
| --- | --- | --- |
| Manivela_Center | (0, 0, 0) | No se crea |
| Manivela_Radius | (0, 3, 0) | No se crea |
| Biela_Pivot | (0, 9, 0) | No se crea |
| Manivela_Center_Loc | No se crea | (0, 0, 0) |
| Manivela_End_Loc | No se crea | (0, 3, 0) |
| Biela_Pivot_Loc | No se crea | (0, 9, -3) |
| Slider_Axis_Point_Loc | No se crea | (0, 6, -3) |

El kit guarda su modalidad y conexiones message a sus referencias para conservar
sus funciones aunque se renombren. La creacion se agrupa en un paso de Undo.

## Imagenes

Preparar dos PNG de **960 x 540 px (16:9)**, con el mismo estilo y encuadre:

- `images/Centrado.png`
- `images/Descentrado.png`

La interfaz reserva **480 x 270 px** para cada imagen. Usar textos de al menos
28–32 px en los originales para que resulten legibles al reducirlos. Identificar
claramente los locators y la guia de deslizamiento. Hasta que se incorporen las
imagenes, se muestra un panel de texto por modalidad. Volver a seleccionar la
modalidad o reabrir la ventana para cargar archivos nuevos.

La sintaxis se puede comprobar fuera de Maya, pero la verificacion visual
requiere Maya. No necesita PyMEL.
