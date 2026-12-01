# Proyecto de control «{nombre}»

Hecho con el método de la Biblia «Bajo Control»: identificar → P y Kcr → PI → Ziegler-Nichols → saturación
y anti-windup → PID en Python → IoT por MQTT. Regla de la casa: **cada línea del código lleva su comentario**.

| Archivo | Qué es | Qué se cambia |
|---|---|---|
| `config.py` | Bloques Ga, Gp, H, ambiente, salto, Pmax, broker y tópicos | Todo lo del proceso |
| `mi_pid.py` | El PID digital con saturación y anti-windup | Nada |
| `simulacion.py` | Lazo cerrado en Python y experimentos A–E | Solo el bloque EXPERIMENTO |
| `estanque_iot.py` | Planta virtual por MQTT (con un ESP32 real se cambia solo este) | — |
| `controlador_iot.py` | Nuestro PID por internet, con gráfico en vivo | `GANANCIAS` |
| `matlab/*.m` | Etapas 1, 2–4 y 5 en MATLAB (o Octave) | Las líneas marcadas `<-- CAMBIAR` |
| `ganancias.json` | Puente MATLAB → Python (zn, pidtune, libre) | Lo reescribe MATLAB |

## En PyCharm
1. Abre esta carpeta (File → Open). Si no hay `.venv`: `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`.
2. Abre `simulacion.py` y aprieta ▶. El gráfico queda como PNG en la carpeta.
3. IoT con ventana en vivo (en la Terminal de PyCharm):
   `MPLBACKEND=QtAgg .venv/bin/python controlador_iot.py` (antes: `.venv/bin/pip install PyQt6`).
   En otra terminal: `.venv/bin/python estanque_iot.py`.

## Experimentos (bloque EXPERIMENTO de simulacion.py)
| Exp. | Cambio | Qué se ve |
|---|---|---|
| Paso 8 | nada | Igual a MATLAB |
| A | `SATURACION=True, ANTIWINDUP=False` | Windup |
| B | `SATURACION=True, ANTIWINDUP=True` | Integral congelada al saturar |
| C | `TS = 0.1 / 0.5 / 1` | Muestrear lento = más retardo |
| D | `SATURACION=True, RUIDO=0.1, TS=0.1` (y `USAR_D=False`) | La D amplifica el ruido |
| E | `GANANCIAS="pidtune", SATURACION=True` | El más tranquilo |

Si el proceso es otro (nivel, motor, presión) cambian las unidades y el actuador, pero las fórmulas,
los scripts y el PID son los mismos.
