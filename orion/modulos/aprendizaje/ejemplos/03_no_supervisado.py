"""03_no_supervisado.py — Lección L17: k-medias y PCA sobre perfiles de carga eléctrica diarios (24 h) sin etiquetas."""   # qué es

# Preparar las herramientas

import numpy as np                                             # números
from comun import figura, guardar, guardar_figura              # evidencia

from ml.algoritmos import KMedias, PCA                         # no supervisado

# Datos: 300 clientes con su curva diaria de potencia (kW por hora); el tipo real queda oculto

rng = np.random.default_rng(3)                                 # repetible
h = np.arange(24)                                              # horas del día
residencial = 0.4 + 0.3 * np.exp(-((h - 8) / 1.5) ** 2) + 1.2 * np.exp(-((h - 20.5) / 2) ** 2)   # mañana chica y peak nocturno (kW)
comercial = 0.3 + 2.0 * ((h >= 9) & (h <= 19))                 # horario de atención (kW)
industrial = 3.0 + 0.3 * np.sin(2 * np.pi * h / 8)             # tres turnos casi planos (kW)
tipos = rng.integers(0, 3, 300)                                # tipo de cada cliente (oculto)
base = np.array([residencial, comercial, industrial])          # curvas tipo
X = base[tipos] * rng.uniform(0.7, 1.3, (300, 1)) + rng.normal(0, 0.12, (300, 24))   # escala del cliente + ruido de medición

# Elegir k mirando la inercia (método del codo)

inercias = {k: round(KMedias(k, semilla=0).ajustar(X).inercia, 1) for k in range(1, 7)}   # suma de distancias² por k
km = KMedias(3, semilla=0).ajustar(X); grupos = km.asignar(X) # k = 3
pureza = sum(np.bincount(tipos[grupos == g]).max() for g in range(3) if np.any(grupos == g)) / len(X)   # qué fracción cae en un grupo de su mismo tipo (se puede medir solo porque aquí conocemos la verdad)

# PCA: de 24 columnas a 2

pca = PCA(2).ajustar(X); Z = pca.transformar(X)                # proyección

fig, ax = figura(1, 3, 14, 4)                                  # tres gráficos
ax[0].plot(list(inercias), list(inercias.values()), "o-"); ax[0].set(title="Codo: inercia según k", xlabel="k", ylabel="inercia (kW²)")   # codo
for g in range(3):                                             # cada grupo
    ax[1].plot(h, km.C[g], lw=2, label=f"centro {g}")          # curva promedio del grupo
    ax[2].scatter(Z[grupos == g, 0], Z[grupos == g, 1], s=8, label=f"grupo {g}")   # puntos en 2D
ax[1].set(title="Curva media de cada grupo", xlabel="hora", ylabel="kW"); ax[1].legend()   # rótulos
ax[2].set(title=f"PCA: 2 componentes = {100 * pca.varianza_explicada.sum():.1f} % de la variación", xlabel="CP1", ylabel="CP2"); ax[2].legend()   # rótulos
guardar_figura(fig, "03_no_supervisado")                       # PNG
guardar("03_no_supervisado", {"clientes": 300, "horas": 24, "inercia_por_k": inercias, "pureza_k3": round(float(pureza), 3),   # resultados
                              "varianza_explicada_pca": np.round(pca.varianza_explicada, 3), "pico_por_grupo_h": [int(np.argmax(c)) for c in km.C]})   # interpretación
