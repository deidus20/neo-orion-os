"""06_control.py — Dominio «control»: identificar una planta de primer orden con retardo usando regresión lineal (ARX por mínimos cuadrados) y comparar con la regla del 63,2 % de Bajo Control."""   # qué es

# Preparar las herramientas

import numpy as np                                             # números
from comun import figura, guardar, guardar_figura              # evidencia

from ml.algoritmos import RegresionLineal                      # mínimos cuadrados
from ml.datos import regresores_arx                            # señales → regresores
from ml import metricas                                        # errores

# Planta verdadera: G(s) = K·e^(−θs)/(τs + 1), con K = 2 °C/%, τ = 5 s, θ = 1 s, muestreada cada 0,1 s

K, TAU, THETA, DT = 2.0, 5.0, 1.0, 0.1                         # ganancia, constante de tiempo (s), retardo (s), paso (s)
a_real = np.exp(-DT / TAU); b_real = K * (1 - a_real)          # discretización exacta (retenedor de orden cero)
d = int(round(THETA / DT)) + 1                                 # retardo en muestras (+1 del muestreo)


def planta(u, ruido, rng):                                     # simula la planta y mide con ruido
    y = np.zeros(len(u))                                       # salida verdadera
    for k in range(1, len(u)):                                 # cada paso
        y[k] = a_real * y[k - 1] + b_real * (u[k - d] if k >= d else 0.0)   # y[k] = a·y[k−1] + b·u[k−d]
    return y + rng.normal(0, ruido, len(u))                    # medición con ruido del sensor (°C)


rng = np.random.default_rng(6)                                 # repetible
n = 600                                                        # 60 s
u = np.where(np.arange(n) * DT >= 2, 10.0, 0.0)                # escalón de 10 % a los 2 s
y = planta(u, 0.05, rng)                                       # respuesta medida (°C)

# Identificación con aprendizaje automático: y[k] = a·y[k−1] + b·u[k−d]

X, Y = regresores_arx(u, y, na=1, nb=1, retardo=d)             # filas de regresores
m = RegresionLineal("normal").ajustar(X, Y)                    # mínimos cuadrados (con sesgo libre)
a, b = m.w                                                     # parámetros aprendidos
K_ml, tau_ml = b / (1 - a), -DT / np.log(a)                    # de vuelta a K y τ

# Regla del 63,2 % (Bajo Control): τ = tiempo en llegar al 63,2 % del cambio final, contado desde que empieza a subir

final = y[-50:].mean(); K_bc = final / 10.0                    # ganancia = Δy/Δu
inicio = 2.0 + THETA                                           # empieza a subir tras el retardo (se lee en el gráfico)
t632 = np.argmax(y >= 0.632 * final) * DT                      # primer instante sobre el 63,2 %
tau_bc = t632 - inicio                                         # constante de tiempo (s)

# Validación con otra entrada (pulsos de amplitud al azar) que el modelo no vio

uv = np.repeat(rng.uniform(0, 20, 30), 20)                     # 30 escalones de 2 s
yv = planta(uv, 0.05, rng)                                     # medición
yp = np.zeros(len(uv))                                         # simulación del modelo aprendido
for k in range(1, len(uv)):                                    # paso a paso (simulación libre: el modelo no ve la medición)
    yp[k] = a * yp[k - 1] + b * (uv[k - d] if k >= d else 0.0) + m.b   # y = a·y + b·u
fig, ax = figura(1, 2)                                         # dos gráficos
t = np.arange(n) * DT                                          # tiempo (s)
ax[0].plot(t, y, lw=0.8, label="medido"); ax[0].axhline(0.632 * final, ls=":", c="k"); ax[0].axvline(t632, ls=":", c="k")   # escalón y 63,2 %
ax[0].set(title="Escalón de 10 %", xlabel="s", ylabel="°C"); ax[0].legend()   # rótulos
ax[1].plot(t, yv, lw=0.8, label="medido"); ax[1].plot(t, yp, "--", label="modelo aprendido"); ax[1].set(title="Validación con otra entrada", xlabel="s"); ax[1].legend()   # validación
guardar_figura(fig, "06_control")                              # PNG
guardar("06_control", {"real": {"K": K, "tau_s": TAU, "theta_s": THETA}, "aprendido_arx": {"a": round(a, 5), "b": round(b, 5), "K": round(K_ml, 3), "tau_s": round(tau_ml, 3)},   # resultados
                       "regla_63_2": {"K": round(K_bc, 3), "tau_s": round(tau_bc, 3)}, "validacion_rmse_C": round(metricas.rmse(yv, yp), 4), "ruido_sensor_C": 0.05})   # validación
