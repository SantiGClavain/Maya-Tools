# AGENTS.md — Maya GearBuilder

## 1. Objetivo del proyecto

Desarrollar una herramienta modular para Autodesk Maya que permita diseñar, configurar, previsualizar y generar mecanismos de transmisión mediante engranajes.

El desarrollo será incremental, dividido en objetivos pequeños que deberán implementarse y validarse antes de avanzar a la siguiente fase.

## 2. Entorno de desarrollo

- Autodesk Maya 2026.
- Python.
- PySide6 para interfaces gráficas.
- maya.cmds como librería principal de interacción con Maya.
- maya.api.OpenMaya únicamente cuando aporte una ventaja técnica justificada.
- No utilizar PyMEL.
- Evitar dependencias externas innecesarias.

## 3. Convenciones de nomenclatura

Todos los nombres de archivos, módulos, clases, funciones, variables, atributos y elementos de interfaz deberán estar en inglés.

| Elemento | Convención | Ejemplo |
|---|---|---|
| Archivos y módulos | snake_case | gear_editor.py |
| Clases | PascalCase | GearEditor |
| Funciones | snake_case | add_gear() |
| Variables | snake_case | gear_radius |
| Constantes | UPPER_SNAKE_CASE | DEFAULT_RADIUS |
| Atributos personalizados de Maya | camelCase | gearRadius |
| Controles de interfaz | Inglés legible | Add Gear |

Los nombres deberán ser descriptivos, concisos y fáciles de interpretar.

Evitar tanto las abreviaturas ambiguas como los nombres excesivamente largos.

## 4. Idioma

- Código y nomenclatura: inglés.
- Interfaz gráfica: inglés.
- Comentarios del código: castellano.
- Documentación técnica: castellano.
- Explicaciones durante el desarrollo: castellano.

## 5. Arquitectura del proyecto

El proyecto estará dividido inicialmente en tres áreas:

- `ui/`: interfaces gráficas, layouts y representación visual mediante PySide6.
- `core/`: estructuras de datos, matemáticas y resolución cinemática.
- `maya_integration/`: generación y modificación de objetos, atributos, jerarquías y nodos de Maya.

El módulo `core` deberá mantenerse independiente de Maya y PySide6 siempre que sea posible.

La interfaz gráfica no deberá contener directamente la lógica matemática ni la lógica de construcción de los rigs.

## 6. Principios de programación

- Priorizar la legibilidad y el mantenimiento del código.
- Evitar soluciones innecesariamente complejas.
- Dividir las funcionalidades en módulos con responsabilidades bien definidas.
- Evitar duplicidades de código.
- Mantener las funciones centradas en una responsabilidad concreta.
- Comentar especialmente las operaciones matemáticas y las decisiones técnicas que no resulten evidentes.
- Evitar abstracciones prematuras.
- No introducir optimizaciones que dificulten la comprensión del código sin una necesidad demostrada.

## 7. Integración con Maya

- Priorizar maya.cmds frente a otras alternativas.
- Utilizar PySide6 para desarrollar la interfaz gráfica.
- Permitir que la ventana pueda acoplarse al espacio de trabajo de Maya.
- Evitar dependencias cíclicas en los rigs generados.
- Priorizar los nodos nativos de Maya para la evaluación cinemática.
- Procurar que los mecanismos generados funcionen independientemente de que la herramienta esté abierta.
- No modificar ni eliminar objetos ajenos a la herramienta sin autorización explícita.

## 8. Metodología de desarrollo

El desarrollo seguirá un proceso incremental:

1. Definir un objetivo concreto.
2. Diseñar la solución.
3. Implementar únicamente las funcionalidades necesarias para dicho objetivo.
4. Realizar pruebas en Maya.
5. Corregir los errores encontrados.
6. Validar el resultado.
7. Actualizar la documentación.
8. Avanzar al siguiente objetivo.

No implementar funcionalidades de fases posteriores sin autorización explícita.

No realizar refactorizaciones generales ni cambios de arquitectura que no sean necesarios para el objetivo actual.

## 9. Documentación del proyecto

- `README.md`: presentación, instalación y utilización de la herramienta.
- `AGENTS.md`: instrucciones y convenciones de desarrollo.
- `PROJECT.md`: arquitectura funcional, objetivos, fases y decisiones de diseño.
- `CHANGELOG.md`: historial de modificaciones y avances.

Estos documentos deberán mantenerse actualizados conforme evolucione el proyecto.

Las instrucciones específicas de la fase actual se encontrarán en `PROJECT.md`.

## 10. Criterios de actuación del agente

El agente deberá:

- Consultar AGENTS.md y PROJECT.md antes de implementar modificaciones.
- Respetar las decisiones de diseño previamente establecidas.
- Revisar el código existente antes de introducir nuevas funcionalidades.
- Informar de posibles incompatibilidades, errores de diseño o limitaciones técnicas.
- Proponer alternativas cuando exista una solución más sencilla o mantenible.
- No modificar funcionalidades previamente validadas sin una justificación clara.
- No asumir requisitos funcionales que no hayan sido definidos.
- No dar por validadas pruebas que no se hayan ejecutado.
- Indicar qué archivos ha creado o modificado y explicar brevemente los cambios realizados.

El desarrollador humano tendrá siempre la última palabra sobre las decisiones funcionales y de arquitectura.

## 11. Filosofía del proyecto

La herramienta deberá crecer de forma progresiva, manteniendo una arquitectura comprensible, modular y fácil de modificar.

Se priorizará construir una base sólida antes de incorporar funcionalidades avanzadas.

La complejidad deberá estar justificada por las necesidades reales del proyecto, no por posibilidades hipotéticas.