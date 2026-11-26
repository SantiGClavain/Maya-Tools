# **AGENTS.md**

## **Verificación**

Si has leído este archivo, comienza el chat con un saludo que sea:

\[AUPA SANTI\]

## **Maya Python**

Importación estándar obligatoria:

import maya.cmds as cmds

No utilizar:

import pymel.core as pm

Las herramientas nuevas deben desarrollarse con `maya.cmds` y, cuando sea necesario, `maya.api.OpenMaya`.

No generar código basado en PyMEL.

Motivo:  
PyMEL no forma parte del flujo de trabajo de este proyecto. Se busca mantener compatibilidad con instalaciones estándar de Maya, minimizar dependencias y utilizar APIs activamente mantenidas.

## **Layouts UI**

Toda herramienta con interfaz debe:

* Separar Layout, Callbacks y Lógica.  
* Crear una función dedicada para construir el layout.  
* Mantener la interfaz desacoplada de la lógica de la herramienta.  
* Utilizar layouts jerárquicos claros y fáciles de ampliar.  
* Incluir una función `show_ui()`. Antes de generar la ventana que corresponde al Layout ha de ejecutar un singleton para que sea la única ventana de dicho Layout cargada en escena.  
* Entregar una interfaz funcional y ejecutable.  
* Cuando se manda hacer un Layout para albergar la ventana principal, ha de tener las siguientes variables que definen la forma de dicho Layout:  
  * layoutName: El nombre del Layout.  
  * layoutTittle: el título de la ventana que corresponde al Layout.  
  * windowWidth: el ancho de la ventana cuando se abre, por defecto 300px.  
  * windowHeight: el alto de la ventana cuando se abre, por defecto 300px.  
  * colorRed: variable de color RGB. Por defecto (1, 0.2, 0.2).  
  * colorBlue: variable de color RGB. Por defecto (0.2, 0.2, 1\) .  
  * colorGreen: variable de color RGB. Por defecto (0.2, 1, 0.2).  
  * colorBG: variable de color RGB para designar el color de fondo. Por defecto (0.123, 0.123, 0.123). La ventana que se genera ha de tener este color de fondo.

### **Estructura esperada**

* Layout:  
  Construcción de la interfaz y controles visuales.  
* Callbacks:  
  Recoger eventos de botones, listas y campos de entrada.  
* Lógica:  
  Funciones que realizan el trabajo real sobre la escena, selección u objetos de Maya.

No mezclar estas responsabilidades en una única función.

## **Estilo**

* Mantener el código simple y legible.  
* Evitar sobreingeniería.  
* Explicar brevemente las decisiones importantes cuando aporten valor.  
* No adelantarse a funciones basadas en descripciones a no ser que se pida.  
* Regla principal: si pido Layout, no implementes lógica.

## **Fases de desarrollo**

El desarrollo de herramientas se divide en fases.

### **Fase Layout**

Cuando la petición sea crear, probar o diseñar un layout:

* Crear únicamente la interfaz.  
* Deducir solo los controles visuales necesarios: `textField`, `button`, `checkBox`, `optionMenu`, `frameLayout`, etc.  
* No implementar lógica funcional real.  
* No crear operaciones sobre selección, objetos, jerarquías, materiales, nombres, transforms o atributos.  
* Los botones deben conectarse solo a callbacks placeholder.  
* Los callbacks placeholder pueden imprimir mensajes simples con `print()` indicando qué acción futura ejecutarían.  
* No anticipar la lógica de la herramienta aunque el título o nombre del layout sugiera una función concreta.

### **Fase Lógica**

Solo implementar lógica real cuando el usuario lo pida explícitamente con frases como:

* "Ahora implementa la lógica"  
* "Añade funcionalidad real"  
* "Conecta los botones a acciones reales"  
* "Haz que esta herramienta modifique la escena"

### **Transición a Fase Lógica**

Al implementar la lógica real:

* Sustituir los callbacks placeholder por callbacks funcionales.  
* Eliminar mensajes temporales de `print()`, `cmds.warning()` y código de prueba.  
* Revisar las conexiones de la interfaz para asegurar que cada control ejecuta la lógica definitiva.  
* Mantener la separación entre Layout, Callbacks y Lógica.  
* Evitar dejar código temporal o placeholders sin uso.

En esta fase sí puedes proponer mejoras, deducir comportamiento útil y sorprender con soluciones, siempre manteniendo el código claro y seguro.

