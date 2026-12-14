# Laboratorio de simulación y automatización

Lo que en la universidad se hace con MATLAB/Simulink y un PLC de banco, en Neo Orión:

- **Simular lazos de control** con el motor que elijas, **siempre preguntando cuál**: MATLAB o Simulink (con tu
  licencia), GNU Octave, Scilab (Xcos), Python (python-control) o bdsim (diagramas de bloques en Python). Un mismo
  modelo neutro (`ejemplos/lazo_pid.json`) se traduce a cada uno, para comparar resultados.
- **Programar PLC sin máquina**: plantas virtuales (cinta, estanque, brazo) que son esclavos Modbus TCP. Se manejan
  con OpenPLC (nativo, IEC 61131-3) o con Siemens TIA + PLCSIM Advanced en una máquina virtual Windows (`plc/`).
- **Verlo**: el HUD tiene la página `laboratorio.html` con las plantas en vivo y la tabla de simulaciones.

Comandos: `orion-lab motores · simular · comparar · planta · estado · plc · instalar [matlab|openplc]`.
La IA lo usa por MCP (`servidor.py`, herramientas `lab_*`). Pruebas hechas: Octave, Scilab, Python y bdsim dan el
mismo resultado del lazo PID (sobrepaso 17,74 %, establecimiento 2,44 s); las tres plantas funcionan con un PLC de
prueba por Modbus. MATLAB/Simulink, OpenPLC y Siemens quedan por probar en el equipo real.

## Control automático: el método «Bajo Control»

La base de cómo se hace control en Neo Orión es la Biblia de Control Automático de Davis (EAI6132, Duoc UC).
El camino es: **identificar → control P y Kcr → PI → Ziegler-Nichols → saturación y anti-windup → PID digital
en Python → IoT por MQTT**.

- `bajo_control.py` hace todo el camino. Incluye `identificar`, `kcr_pcr` (equivale a `margin`), `ziegler_nichols`,
  `camino`, `simular_digital`, el PID de `mi_pid.py` y `sintonia_libre`. Esta última es una alternativa libre a
  `pidtune`: parecida, pero no idéntica.
- `orion-lab proyecto <nombre> --abrir` crea una carpeta lista para **PyCharm**. Trae `config.py`, `mi_pid.py`,
  `simulacion.py` (experimentos A–E), `estanque_iot.py`, `controlador_iot.py`, `matlab/*.m`, `ganancias.json` y
  configuraciones de ejecución (`.run/`).
- **Regla del sistema: cada línea del código lleva su comentario** de qué hace, como en las plantillas de la Biblia (ver `docs/REGLA_CODIGO.md`).

Validado contra los números del Grupo 14:

| Caso | Biblia | Neo Orión |
|---|---|---|
| P, Kp = 1/2/3 | Mp 5,8 / 25 / 44 %, ess 0,385 / 0,238 / 0,172 | igual |
| PI 0,9 / 0,12 | Mp 0,08 %, ts 9,6 s | igual |
| Kcr / Pcr | 15,18 / 4,80 s | 15,179 / 4,799 |
| ZN PID | 9,107 / 3,796 / 5,463 → Mp 116,5 %, ts 15,5 s | igual |
| Python Paso 8 | Tmax 41,64, Mp 116,4 %, ts 15,5 s | igual |
| Exp. A / B | 68,6 % / 12,3 % | 68,6 % / 12,3 % |
| Exp. C (TS 0,1 / 1) | 131,7 % / diverge | 131,8 % / diverge |
| Exp. E (pidtune) | 11,7 %, ts 23,4 s | 11,8 %, ts 23,3 s |

La IA lo usa con las herramientas `lab_control` y `lab_proyecto`.

## Robots: el estándar Unitree

Todo robot propio se modela con el mismo detalle que los Unitree de MuJoCo Menagerie (BSD-3). Lo mínimo es:

- piezas separadas, con una malla por pieza;
- carcasa visual y geometría de choque;
- masas e inercias reales;
- articulaciones con rango, amortiguación y armadura;
- un motor por articulación, con su torque máximo;
- IMU y sensores;
- `scene.xml` aparte;
- `LICENSE` y `README`.

Comandos:
- `orion-lab modelos bajar` baja los robots de referencia (Go1 y G1 ya vienen en la ISO).
- `orion-lab mujoco go1` abre uno.
- `orion-lab modelos ficha g1` muestra su radiografía.
- `orion-lab modelos revisar <carpeta>` compara tu robot punto por punto contra el estándar.
