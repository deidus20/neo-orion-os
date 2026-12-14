"""01_regresion_descenso.py — Lecciones L06–L09: regresión lineal, pérdida, descenso de gradiente, tasa de aprendizaje y SGD, con consumo eléctrico de una casa."""   # qué es

# Preparar las herramientas

import numpy as np                                             # números
from comun import figura, guardar, guardar_figura              # evidencia

from ml.algoritmos import RegresionLineal                      # modelo
from ml.datos import Escalador                                 # escalado
from ml import metricas                                        # errores

# Datos: consumo (kW) = 0,8·personas + 0,05·(°C − 24 si hace calor) + 1,2 + ruido

rng = np.random.default_rng(1)                                 # repetible
n = 400                                                        # días medidos
personas = rng.integers(1, 6, n)                               # personas en la casa
temp = rng.uniform(10, 35, n)                                  # temperatura exterior (°C)
calor = np.maximum(temp - 24, 0)                               # grados sobre 24 °C (enciende el aire)
consumo = 0.8 * personas + 0.05 * calor + 1.2 + rng.normal(0, 0.15, n)   # kW medidos con ruido de 0,15 kW
X = np.c_[personas, calor]; y = consumo                        # entradas y salida
esc = Escalador().ajustar(X); Z = esc.transformar(X)           # escalado (el descenso converge mejor)

# Solución exacta (ecuación normal) y descenso con distintas tasas

exacta = RegresionLineal("normal").ajustar(X, y)               # sin escalar: pesos en unidades físicas
ecm_min = metricas.rmse(y, exacta.predecir(X)) ** 2            # la menor pérdida posible (kW²)
resultados = {"exacta": {"w": exacta.w.round(4), "b": round(exacta.b, 4), "ecm_kW2": round(ecm_min, 5)}}   # guarda
fig, ax = figura(1, 2)                                         # dos gráficos
for lr in (0.01, 0.1, 0.5, 1.05):                              # tasas de aprendizaje
    m = RegresionLineal("gd", lr=lr, epocas=60).ajustar(Z, y)  # gradiente completo
    curva = np.array(m.curva)                                  # pérdida por época
    llega = int(np.argmax(curva < 1.01 * ecm_min)) + 1 if np.any(curva < 1.01 * ecm_min) else None   # época en que queda a 1 % del óptimo
    resultados[f"gd_lr_{lr}"] = {"ecm_final": float(curva[-1]), "epoca_1pct": llega, "diverge": bool(not np.isfinite(curva[-1]) or curva[-1] > curva[0])}   # resumen
    ax[0].semilogy(np.clip(curva, 1e-3, 1e6), label=f"η = {lr}")   # curva
ax[0].axhline(ecm_min, ls="--", c="k", lw=0.8); ax[0].set(title="Descenso de gradiente: pérdida por época", xlabel="época", ylabel="ECM (kW²)"); ax[0].legend()   # rótulos
for lote in (None, 16):                                        # gradiente completo contra mini-lotes
    m = RegresionLineal("gd", lr=0.05, epocas=30, lote=lote).ajustar(Z, y)   # entrena
    resultados[f"lote_{lote or 'completo'}"] = {"ecm_final": round(m.curva[-1], 5), "pasos": 30 * (1 if lote is None else int(np.ceil(n / lote)))}   # pasos del optimizador
    ax[1].semilogy(m.curva, label=f"lote = {lote or n}")       # curva
ax[1].axhline(ecm_min, ls="--", c="k", lw=0.8); ax[1].set(title="SGD (mini-lotes) contra gradiente completo, η = 0,05", xlabel="época"); ax[1].legend()   # rótulos
guardar_figura(fig, "01_regresion_descenso")                   # PNG

# A mano: L(w) = (w − 3)², η = 0,1

w, pasos = 0.0, []                                             # parte de cero
for _ in range(4):                                             # cuatro pasos
    w = w - 0.1 * 2 * (w - 3); pasos.append(round(w, 4))       # w ← w − η·2(w − 3)
resultados["a_mano"] = {"funcion": "L(w) = (w − 3)²", "eta": 0.1, "w": pasos}   # 0,6; 1,08; 1,464; 1,7712
guardar("01_regresion_descenso", resultados)                   # JSON
