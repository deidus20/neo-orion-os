"""02_clasificacion.py — Lecciones L10–L16: clasificación de fallas de motor con regresión logística, k vecinos, árbol, bosque y boosting; precisión, recall, F1 y sobreajuste."""   # qué es

# Preparar las herramientas

import time                                                    # tiempos

import numpy as np                                             # números
from comun import figura, guardar, guardar_figura              # evidencia

from ml import algoritmos as A, metricas as M                  # algoritmos y métricas
from ml.datos import Conjunto, Escalador, dividir             # datos

# Datos: 2000 motores; falla si se calientan con corriente alta o vibran mucho (relación no lineal), ~15 % fallas

rng = np.random.default_rng(2)                                 # repetible
n = 2000                                                       # motores
corriente = rng.normal(12, 2.5, n)                             # corriente de línea (A)
temperatura = 40 + 2.2 * (corriente - 12) + rng.normal(0, 6, n)   # temperatura de carcasa (°C)
vibracion = np.abs(rng.normal(2.5, 1.2, n))                    # vibración RMS (mm/s)
horas = rng.uniform(0, 40000, n)                               # horas de uso (h)
riesgo = 0.09 * (temperatura - 50) + 0.9 * (vibracion - 4.5) + 0.00004 * (horas - 30000) + 0.05 * np.maximum(corriente - 15, 0) ** 2   # puntaje oculto
puntaje = riesgo + rng.normal(0, 0.4, n)                       # con ruido (las fallas reales no son perfectas)
falla = (puntaje > np.quantile(puntaje, 0.85)).astype(int)     # el 15 % con más riesgo falla (clases desbalanceadas, como en terreno)
c = Conjunto(np.c_[corriente, temperatura, vibracion, horas], falla, ["corriente_A", "temperatura_C", "vibracion_mm_s", "horas_h"], ["normal", "falla"], "simulado")   # conjunto
ent, val, pru = dividir(c, semilla=0)                          # 70 / 15 / 15 estratificado
esc = Escalador().ajustar(ent.X)                               # escalado aprendido del entrenamiento
Xe, Xv, Xp = esc.transformar(ent.X), esc.transformar(val.X), esc.transformar(pru.X)   # escalados

# Comparar algoritmos con los mismos datos

modelos = {"regresion_logistica": A.RegresionLogistica(lr=0.5, epocas=400), "k_vecinos_15": A.KVecinos(15), "arbol_prof_5": A.Arbol(5, 5),   # candidatos
           "bosque_60": A.Bosque(60, 8), "boosting_120": A.Boosting(120, 3, 0.1, regresion=False)}   # ensambles
tabla = {}                                                     # resultados
for nombre, m in modelos.items():                              # cada algoritmo
    t0 = time.process_time(); m.ajustar(Xe, ent.y); seg = time.process_time() - t0   # entrena (s de CPU)
    pe, pv = np.mean(m.predecir(Xe) == ent.y), M.reporte(val.y, m.predecir(Xv), c.clases)   # entrenamiento y validación
    tabla[nombre] = {"exactitud_ent": round(float(pe), 3), "exactitud_val": round(pv["exactitud"], 3), "f1_val": round(pv["f1_macro"], 3),   # puntajes
                     "recall_falla_val": pv["por_clase"]["falla"]["recall"], "cpu_s": round(seg, 3), "diagnostico": M.diagnostico(pe, pv["exactitud"])}   # detalle
mejor = max(tabla, key=lambda k: tabla[k]["f1_val"])           # elegido por validación (nunca por la prueba)
prueba = M.reporte(pru.y, modelos[mejor].predecir(Xp), c.clases)   # la prueba se mira una sola vez, al final

# Sobreajuste: árbol con más y más profundidad

profundidades = list(range(1, 16))                             # 1 a 15
curva_e, curva_v = [], []                                      # exactitud
for p in profundidades:                                        # cada profundidad
    a = A.Arbol(p, 1).ajustar(Xe, ent.y)                       # sin mínimo por hoja (para que pueda memorizar)
    curva_e.append(float(np.mean(a.predecir(Xe) == ent.y))); curva_v.append(float(np.mean(a.predecir(Xv) == val.y)))   # puntajes

# Umbral: bajar el umbral de la logística sube el recall de fallas

rl = modelos["regresion_logistica"]; pf = rl.probabilidades(Xv)[:, 1]   # probabilidad de falla
umbrales = {}                                                  # resultado por umbral
for u in (0.5, 0.3, 0.15):                                     # umbrales
    r = M.reporte(val.y, (pf > u).astype(int), c.clases)["por_clase"]["falla"]   # métricas de la clase falla
    umbrales[str(u)] = {"precision": r["precision"], "recall": r["recall"], "f1": r["f1"]}   # guarda

# Gráficos

fig, ax = figura(1, 2)                                         # dos gráficos
ax[0].plot(profundidades, curva_e, "o-", label="entrenamiento"); ax[0].plot(profundidades, curva_v, "s-", label="validación")   # curvas
ax[0].set(title="Árbol: más profundidad = memoriza (sobreajuste)", xlabel="profundidad máxima", ylabel="exactitud"); ax[0].legend()   # rótulos
nombres = list(tabla); ax[1].bar(nombres, [tabla[k]["f1_val"] for k in nombres], color="#5a8"); ax[1].set(title="F1 en validación", ylim=(0.5, 1))   # barras
ax[1].tick_params(axis="x", rotation=25)                       # nombres inclinados
guardar_figura(fig, "02_clasificacion")                        # PNG
guardar("02_clasificacion", {"muestras": n, "fallas_pct": round(100 * falla.mean(), 1), "tabla": tabla, "elegido_por_validacion": mejor,   # resultados
                             "prueba_final": {"exactitud": round(prueba["exactitud"], 3), "f1_macro": round(prueba["f1_macro"], 3), "falla": prueba["por_clase"]["falla"], "confusion": prueba["confusion"]},   # prueba
                             "arbol_profundidad": {"profundidad": profundidades, "entrenamiento": np.round(curva_e, 3), "validacion": np.round(curva_v, 3)},   # sobreajuste
                             "umbral_logistica": umbrales, "exactitud_de_decir_siempre_normal": round(1 - falla.mean(), 3)})   # trampas de la exactitud
