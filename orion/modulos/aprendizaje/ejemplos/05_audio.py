"""05_audio.py — Lección L25 (y dominio «audio»): diagnóstico de motores por sonido con espectrograma, energía por banda y bosque aleatorio."""   # qué es

# Preparar las herramientas

import numpy as np                                             # números
from comun import figura, guardar, guardar_figura              # evidencia

from ml import metricas as M                                   # métricas
from ml.algoritmos import Bosque, RegresionLogistica           # clasificadores
from ml.datos import Conjunto, Escalador, bandas, dividir, espectrograma   # audio → números

FS = 8000                                                      # muestreo (Hz): suficiente hasta 4 kHz
CLASES = ["normal", "desbalance", "rodamiento", "zumbido_electrico"]   # estados del motor


def sonido(clase, rng, dur=1.0):                               # 1 s de sonido sintético de un motor de 1500 rpm (25 Hz)
    t = np.arange(int(dur * FS)) / FS                          # tiempo (s)
    f = 25 * rng.uniform(0.95, 1.05)                           # velocidad de giro (Hz) con ±5 %
    a1 = 0.3 * (1 + rng.uniform(1.0, 3.0) * (clase == 1))      # amplitud de 1× (el desbalance la multiplica por 2 a 4)
    s = sum(a * np.sin(2 * np.pi * k * f * t + rng.uniform(0, 6.3)) for k, a in ((1, a1), (2, 0.15), (3, 0.08)))   # armónicos de giro
    s = s + rng.uniform(0.3, 0.8) * rng.normal(size=t.size)   # ruido del ambiente (varía según la sala)
    if clase == 2:                                           # rodamiento dañado: golpes cortos que excitan 2–3 kHz
        golpes = np.zeros_like(t); golpes[(np.arange(0, t.size, int(FS / (f * 3.6))))] = 1   # ~3,6 golpes por vuelta (frecuencia de defecto)
        s += np.convolve(golpes, np.sin(2 * np.pi * 2600 * np.arange(60) / FS) * np.exp(-np.arange(60) / 12), "same") * rng.uniform(0.4, 1.0)   # resonancia amortiguada (daño incipiente a avanzado)
    elif clase == 3:                                           # zumbido eléctrico: 100 Hz (2 × 50 Hz de la red) y armónicos
        g = rng.uniform(0.05, 0.3); s += g * (np.sin(2 * np.pi * 100 * t) + 0.5 * np.sin(2 * np.pi * 200 * t) + 0.25 * np.sin(2 * np.pi * 300 * t))   # magnetostricción (leve a fuerte)
    return s                                                   # señal


rng = np.random.default_rng(5)                                 # repetible
cortes = [0, 20, 40, 60, 90, 120, 180, 250, 350, 500, 1000, 1500, 2000, 2500, 3000, 4000]   # bordes de banda (Hz)
y = rng.integers(0, 4, 800)                                    # clase de cada grabación
X = []                                                         # características
for k in y:                                                    # cada grabación
    S, fr = espectrograma(sonido(k, rng), FS, 0.256, 0.128)    # ventana de 256 ms (resolución de ~4 Hz para separar 25 Hz de 50 Hz)
    e = bandas(S, fr, cortes)                                  # 15 energías por banda (dB)
    X.append(e - np.median(e))                                 # relativas a la mediana: no depende de qué tan fuerte grabó el micrófono
c = Conjunto(np.array(X), y, [f"{a}-{b}Hz_dB" for a, b in zip(cortes[:-1], cortes[1:])], CLASES, "simulado")   # conjunto
ent, val, pru = dividir(c, semilla=0)                          # partes
esc = Escalador().ajustar(ent.X)                               # escalado

res = {}                                                       # resultados
for nombre, m in (("regresion_logistica", RegresionLogistica(lr=0.5, epocas=300)), ("bosque_60", Bosque(60, 8))):   # dos modelos
    m.ajustar(esc.transformar(ent.X), ent.y)                   # entrena
    r = M.reporte(pru.y, m.predecir(esc.transformar(pru.X)), CLASES)   # prueba
    res[nombre] = {"exactitud": round(r["exactitud"], 3), "f1_macro": round(r["f1_macro"], 3), "recall": {k: v["recall"] for k, v in r["por_clase"].items()}}   # resumen

fig, ax = figura(1, 4, 16, 3.6)                                # un espectrograma por clase
for k in range(4):                                             # cada estado
    S, fr = espectrograma(sonido(k, np.random.default_rng(10 + k)), FS)   # espectrograma de 32 ms (fino en tiempo)
    ax[k].imshow(S.T, origin="lower", aspect="auto", extent=[0, 1, 0, FS / 2], vmin=-60, vmax=40); ax[k].set(title=CLASES[k], xlabel="s", ylabel="Hz")   # imagen
guardar_figura(fig, "05_audio")                                # PNG
guardar("05_audio", {"grabaciones": len(y), "fs_Hz": FS, "caracteristicas": c.caracteristicas, **res})   # JSON
