"""04_redes.py — Lecciones L18–L20: red densa (MLP) contra red convolucional (CNN) en imágenes de 16×16, y gradientes que se desvanecen con sigmoide."""   # qué es

# Preparar las herramientas

import numpy as np                                             # números
from comun import figura, guardar, guardar_figura              # evidencia

from ml import redes                                           # redes neuronales
from ml.algoritmos import RegresionLogistica                   # línea base
from ml.datos import Conjunto, dividir                        # datos

# Datos: figuras de 16×16 en posición, tamaño y grosor al azar, con ruido

def figura_aleatoria(tipo, rng):                               # dibuja una figura en una grilla de 16×16 (0–1)
    yy, xx = np.mgrid[0:16, 0:16]                              # coordenadas de cada píxel
    cx, cy, r = rng.uniform(5, 11), rng.uniform(5, 11), rng.uniform(3, 5)   # centro y tamaño (píxeles)
    g = rng.uniform(0.8, 1.6)                                  # grosor del trazo (píxeles)
    if tipo == 0:                                              # círculo
        m = np.abs(np.hypot(xx - cx, yy - cy) - r) < g         # anillo
    elif tipo == 1:                                            # cuadrado
        m = (np.maximum(np.abs(xx - cx), np.abs(yy - cy)) - r < g) & (np.maximum(np.abs(xx - cx), np.abs(yy - cy)) > r - g)   # borde
    elif tipo == 2:                                            # cruz
        m = ((np.abs(xx - cx) < g) & (np.abs(yy - cy) < r)) | ((np.abs(yy - cy) < g) & (np.abs(xx - cx) < r))   # dos barras
    else:                                                      # diagonal (X)
        m = ((np.abs((xx - cx) - (yy - cy)) < g) | (np.abs((xx - cx) + (yy - cy)) < g)) & (np.hypot(xx - cx, yy - cy) < r)   # dos diagonales
    return np.clip(m * 1.0 + rng.normal(0, 0.25, (16, 16)), 0, 1)   # con ruido de sensor


rng = np.random.default_rng(4)                                 # repetible
y = rng.integers(0, 4, 2400)                                   # clase de cada imagen
imgs = np.array([figura_aleatoria(t, rng) for t in y])         # 2400 imágenes
c = Conjunto(imgs.reshape(len(y), -1), y, clases=["circulo", "cuadrado", "cruz", "equis"], procedencia="simulado")   # conjunto
ent, val, pru = dividir(c, semilla=0)                          # partes

# Tres modelos con los mismos datos

base = RegresionLogistica(lr=0.5, epocas=200).ajustar(ent.X, ent.y)   # lineal sobre píxeles
res = {"logistica": {"parametros": 256 * 4 + 4, "exactitud_prueba": round(float(np.mean(base.predecir(pru.X) == pru.y)), 3)}}   # línea base
m = redes.mlp(256, [64, 64], 4); m, hm = redes.entrenar(m, ent.X, ent.y, val.X, val.y, epocas=40, lr=2e-3)   # red densa
res["mlp_64_64"] = {"parametros": redes.parametros(m), "exactitud_prueba": round(redes.evaluar(m, pru.X, pru.y), 3), "segundos": hm["segundos"]}   # resultado
r4 = lambda X: X.reshape(-1, 1, 16, 16)                        # vector → imagen con 1 canal
cn = redes.cnn(1, 16, 16, 4); cn, hc = redes.entrenar(cn, r4(ent.X), ent.y, r4(val.X), val.y, epocas=40, lr=2e-3)   # convolucional
res["cnn_8_16"] = {"parametros": redes.parametros(cn), "exactitud_prueba": round(redes.evaluar(cn, r4(pru.X), pru.y), 3), "segundos": hc["segundos"]}   # resultado

# Gradientes por capa: 8 capas con sigmoide contra 8 con ReLU (misma inicialización de semilla)

import torch                                                   # PyTorch
torch.manual_seed(0)                                           # repetible
grad = {}                                                      # norma del gradiente por capa
for act in ("sigmoide", "relu"):                               # dos activaciones
    torch.manual_seed(0); red = redes.mlp(256, [32] * 8, 4, act)   # red profunda
    grad[act] = redes.gradientes_por_capa(red, ent.X[:256], ent.y[:256])   # de la primera a la última capa
res["gradiente_capa1_sobre_ultima"] = {a: float(g[0] / max(g[-1], 1e-12)) for a, g in grad.items()}   # cuánto llega a la primera capa

fig, ax = figura(1, 3, 14, 4)                                  # tres gráficos
for i in range(4):                                             # una imagen de cada clase
    ax[0].imshow(np.hstack([imgs[np.flatnonzero(y == k)[0]] for k in range(4)]), cmap="gray"); ax[0].set(title="círculo · cuadrado · cruz · equis"); ax[0].axis("off")   # muestras
ax[1].plot(hm["val"], label=f"MLP ({res['mlp_64_64']['parametros']} pesos)"); ax[1].plot(hc["val"], label=f"CNN ({res['cnn_8_16']['parametros']} pesos)")   # curvas
ax[1].axhline(res["logistica"]["exactitud_prueba"], ls="--", c="k", lw=0.8, label="logística"); ax[1].set(title="Exactitud en validación", xlabel="época"); ax[1].legend()   # rótulos
for a, g in grad.items():                                      # cada activación
    ax[2].semilogy(range(1, len(g) + 1), g, "o-", label=a)     # norma por capa
ax[2].set(title="Norma del gradiente por capa (1 = entrada)", xlabel="capa"); ax[2].legend()   # rótulos
guardar_figura(fig, "04_redes")                                # PNG
guardar("04_redes", {"imagenes": len(y), "tamano": "16×16", **res, "gradiente_por_capa": grad})   # JSON
