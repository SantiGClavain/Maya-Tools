# PROJECT.md — Maya GearBuilder

## 1. Descripción del proyecto

Maya GearBuilder es una herramienta para Autodesk Maya destinada al diseño, configuración, previsualización y generación de mecanismos de transmisión mediante engranajes.

La herramienta dispondrá de un editor gráfico 2D integrado en Maya que permitirá diseñar mecanismos sin necesidad de generar previamente objetos en la escena 3D.

Una vez configurado y validado el mecanismo, se podrá generar su correspondiente rig en Maya.

## 2. Objetivos generales

- Crear engranajes desde una interfaz gráfica interactiva.
- Modificar sus dimensiones, posiciones y propiedades.
- Establecer relaciones mecánicas entre engranajes.
- Reconfigurar mecanismos existentes.
- Seleccionar y modificar los elementos motrices.
- Admitir sistemas con múltiples entradas independientes.
- Previsualizar el comportamiento cinemático.
- Detectar configuraciones mecánicamente incompatibles.
- Generar mecanismos funcionales en Maya.
- Recuperar y editar mecanismos previamente creados.
- Permitir representaciones geométricas simplificadas orientadas a dispositivos VR standalone.

## 3. Tipologías mecánicas previstas

### 3.1. Tipologías de engranajes

- Exterior.
- Interior.
- Cónico.
- Tornillo sin fin.
- Piñón y cremallera.
- Sectorial.

### 3.2. Relaciones cinemáticas

- Convencional: engranajes con ejes de posición fija.
- Orbital: engranajes cuyos ejes orbitan alrededor de otros.
- Solidaria: elementos unidos rígidamente que comparten rotación.
- Translacional: conversión entre movimiento angular y lineal.
- Conmutable: relaciones mecánicas que pueden activarse y desactivarse.

Los sistemas planetarios, diferenciales y trenes compuestos deberán surgir de la combinación de relaciones elementales.

La condición coaxial describe una relación geométrica entre ejes y no implica necesariamente una unión solidaria.

### 3.3. Estados cinemáticos

- Driver: elemento con movimiento de entrada controlado.
- Driven: elemento cuyo movimiento es calculado.
- Fixed: elemento inmovilizado.
- Free: elemento sin movimiento impuesto directamente.

### 3.4. Representación geométrica

La geometría deberá ser independiente de la resolución cinemática.

Se contemplarán inicialmente tres niveles de representación:

- Cinemática: círculos primitivos y ejes.
- Simplificada: geometría de baja complejidad.
- Detallada: geometría con dentado.

La generación de dentados detallados no será una prioridad inicial.

## 4. Arquitectura general

La herramienta estará dividida en tres módulos principales:

### UI

Responsable de la interfaz gráfica, la interacción con el usuario y la representación visual del mecanismo.

### Core

Responsable de las estructuras de datos, relaciones mecánicas y resolución matemática.

### Maya Integration

Responsable de trasladar los mecanismos diseñados a la escena de Maya mediante objetos, atributos, jerarquías y nodos.

## 5. Diseño general del layout

La interfaz estará desarrollada mediante PySide6 y será acoplable al espacio de trabajo de Maya.

Se contemplan cinco áreas principales:

- Toolbar: operaciones generales de edición.
- Gear Manager: listado de elementos del mecanismo.
- Gear Editor: área gráfica interactiva 2D.
- Properties: propiedades del elemento seleccionado.
- Mechanism Controls: controles de previsualización, validación y generación del rig.

El editor gráfico utilizará QGraphicsView y QGraphicsScene.

La distribución de los paneles deberá permitir su redimensionamiento.

## 6. Fases de desarrollo

| Fase | Objetivo | Estado |
|---|---|---|
| 0 | Infraestructura y layout | Actual |
| 1 | Creación y edición gráfica de engranajes | Pendiente |
| 2 | Conexiones y posicionamiento automático | Pendiente |
| 3 | Resolución cinemática y previsualización | Pendiente |
| 4 | Reconfiguración avanzada de mecanismos | Pendiente |
| 5 | Generación de objetos y rigs en Maya | Pendiente |
| 6 | Persistencia y edición de mecanismos existentes | Pendiente |
| 7 | Generación y optimización de geometría | Pendiente |

Las fases podrán modificarse, subdividirse o ampliarse conforme evolucione el desarrollo.

## 7. Fase actual: Fase 0

### 7.1. Objetivo

Construir la infraestructura gráfica inicial de Maya GearBuilder y validar su integración con Maya 2026.

### 7.2. Requisitos funcionales

- Crear una ventana denominada GearBuilder.
- Permitir su apertura mediante una llamada Python desde Maya.
- Permitir su acoplamiento al espacio de trabajo de Maya.
- Evitar la creación de múltiples instancias de la ventana.
- Permitir cerrar y volver a abrir la herramienta.
- Crear las cinco áreas principales del layout.
- Permitir el redimensionamiento de los paneles principales.
- Incorporar un QGraphicsView con su correspondiente QGraphicsScene.
- Mostrar una cuadrícula de referencia en el editor gráfico.
- Permitir zoom mediante la rueda del ratón.
- Permitir desplazamiento por el lienzo.
- Mostrar una referencia visual del origen de coordenadas.

### 7.3. Restricciones

- No generar objetos en la escena de Maya.
- No implementar todavía la creación de engranajes.
- No implementar conexiones mecánicas.
- No implementar cálculos cinemáticos.
- No implementar generación de geometría.
- No implementar sistemas de persistencia propios.
- Los controles de fases posteriores podrán aparecer como elementos provisionales desactivados.

### 7.4. Criterios de validación

La fase se considerará completada cuando:

- La herramienta pueda abrirse correctamente en Maya 2026.
- La ventana pueda acoplarse y desacoplarse.
- Los paneles puedan redimensionarse.
- El lienzo permita hacer zoom y desplazarse correctamente.
- La ventana pueda cerrarse y reabrirse sin errores.
- No se generen instancias duplicadas.
- La escena 3D de Maya permanezca intacta.
- El desarrollador haya validado visualmente el funcionamiento.

## 8. Decisiones pendientes

Las siguientes cuestiones se definirán en fases posteriores:

- Modelo de datos de los engranajes.
- Modelo de conexiones mecánicas.
- Sistema de coordenadas y unidades.
- Gestión de capas y planos de transmisión.
- Resolución de sistemas con múltiples Drivers.
- Tratamiento de circuitos cinemáticos cerrados.
- Generación de rigs mediante nodos nativos.
- Almacenamiento y recuperación de mecanismos.
- Representación geométrica de los engranajes.