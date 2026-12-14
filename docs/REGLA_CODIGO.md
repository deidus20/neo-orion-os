# Regla de código de Neo Orión

**Rige para todo el sistema operativo:** el núcleo Rust, los módulos Python, el HUD (JavaScript y HTML), los
scripts de compilación (bash), las plantillas MATLAB, los ejemplos y cualquier código que escriba una persona o
una IA (Claude, la IA local, CORO), sin importar el lenguaje ni la carpeta.

## El modelo (de Davis)

```matlab
% Calcular el error de posición del robot

referencia = 0.65;          % Posición deseada en metros
medicion = 0.50;            % Posición actual en metros
error = referencia-medicion; % Distancia que falta recorrer

Kp = 2;                     % Ganancia proporcional de ejemplo
u = Kp*error;               % Acción proporcional de control
```

## Qué exige

1. **Una línea de título** arriba de cada bloque. Va como comentario y dice qué se calcula o hace.
2. **Cada línea ejecutable lleva su comentario al lado.** El comentario es corto, en español claro y dice qué
   hace esa línea, no cómo funciona el lenguaje.
3. **Unidades visibles** cuando hay magnitudes: metros, segundos, kW, °C, rad.
4. **Comentarios alineados en una misma columna** dentro del bloque, para que se lean como una tabla.
5. **Nombres en español y con significado:** `referencia`, `medicion`, `error`, `integral`, `derivada`, `Kp`,
   `Ki`, `Kd`, `dt`, `u`, `u_saturada`. Si una interfaz existente exige nombres en inglés, se conservan y se
   explica la equivalencia.
6. **Bloques separados por una línea en blanco,** cada uno con su título.
7. Nada de `...` en lugar de código, ni funciones inexistentes, ni dependencias ocultas.

## En cada lenguaje

| Lenguaje | Comentario | Ejemplo |
|---|---|---|
| MATLAB / Octave | `%` | `u = Kp*error;               % Acción proporcional de control` |
| Python | `#` | `u = Kp * error              # Acción proporcional de control` |
| Rust / C / C++ / JavaScript | `//` | `let u = kp * error;         // Acción proporcional de control` |
| bash / terminal Linux | `#` | `python3 -m venv .venv       # Crea el entorno aislado` |
| HTML / XML / MJCF | `<!-- -->` en la línea de arriba (dentro de un atributo rompe la sintaxis) | `<!-- Esfera de 0.05 m y 0.1 kg -->` |
| JSON | **No admite comentarios.** Cada campo se explica en una tabla al lado (un `.md` junto al archivo) | — |

Nunca se rompe la sintaxis para cumplir la regla. Las líneas de cierre (`}`, `end`, `fi`) se comentan cuando no
es evidente qué cierran.

## Cómo se revisa

`herramientas/revisar-comentarios.py <archivo o carpeta>` lista las líneas de código sin comentario. Al cerrar
una etapa, el código nuevo debe pasar sin avisos.

## Código anterior

El código que ya existía antes de esta regla, unas 40 000 líneas sin comentario (medido con el revisor el 01-12-2026: ~14 000 en el núcleo Rust, ~18 000 en el HUD, el resto en scripts y módulos), se pone al día de a poco.
Cada vez que se toca un archivo, ese archivo queda cumpliendo la regla completa. No se hace en una sola pasada:
habría que reescribir todo sin revisión real. ACG y el laboratorio de control ya cumplen.
