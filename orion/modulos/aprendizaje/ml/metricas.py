"""metricas.py — Cómo saber si un modelo sirve: errores de regresión, exactitud, precisión, exhaustividad (recall), F1 y diagnóstico de sobreajuste."""   # qué es

# Preparar las herramientas

import numpy as np                                             # vectores


# 1) Regresión (salida continua)

def rmse(y, p):                                                # raíz del error cuadrático medio (mismas unidades que y)
    return float(np.sqrt(np.mean((np.asarray(y) - np.asarray(p)) ** 2)))   # √(Σ(y−p)²/n)


def mae(y, p):                                                 # error absoluto medio
    return float(np.mean(np.abs(np.asarray(y) - np.asarray(p))))   # Σ|y−p|/n


def r2(y, p):                                                  # coeficiente de determinación: 1 = perfecto, 0 = igual que predecir la media
    y = np.asarray(y); return float(1 - np.sum((y - p) ** 2) / (np.sum((y - y.mean()) ** 2) + 1e-12))   # 1 − SSres/SStot


# 2) Clasificación (salida por categorías)

def confusion(y, p, n):                                        # matriz n × n: fila = clase real, columna = clase predicha
    M = np.zeros((n, n), int)                                  # ceros
    np.add.at(M, (np.asarray(y, int), np.asarray(p, int)), 1)  # cuenta cada par (real, predicha)
    return M                                                   # matriz de confusión


def reporte(y, p, clases):                                     # exactitud y, por clase, precisión, recall y F1
    M = confusion(y, p, len(clases))                           # matriz
    vp = np.diag(M).astype(float)                              # verdaderos positivos de cada clase
    precision = vp / np.maximum(M.sum(axis=0), 1)              # de los que dije «clase k», cuántos lo eran: VP/(VP+FP)
    recall = vp / np.maximum(M.sum(axis=1), 1)                 # de los que eran «clase k», cuántos encontré: VP/(VP+FN)
    f1 = 2 * precision * recall / np.maximum(precision + recall, 1e-12)   # media armónica: castiga si una de las dos es baja
    return {"exactitud": float(vp.sum() / M.sum()), "f1_macro": float(f1.mean()),   # resumen (macro = promedio sin pesar por tamaño de clase)
            "por_clase": {c: {"precision": round(float(a), 4), "recall": round(float(b), 4), "f1": round(float(d), 4), "muestras": int(M[i].sum())}   # detalle
                          for i, (c, a, b, d) in enumerate(zip(clases, precision, recall, f1))},   # una entrada por clase
            "confusion": M.tolist()}                           # matriz


def entropia_cruzada(y, P):                                    # pérdida de clasificación: −ln(probabilidad que el modelo dio a la clase correcta), promedio
    return float(-np.mean(np.log(np.clip(P[np.arange(len(y)), np.asarray(y, int)], 1e-12, 1))))   # nats


# 3) Diagnóstico: ¿memoriza o generaliza?

def diagnostico(puntaje_ent, puntaje_val, mayor_es_mejor=True, tolerancia=0.05, minimo=0.7):   # compara entrenamiento con validación
    if not mayor_es_mejor:                                     # para errores (menor es mejor) se invierte el signo
        puntaje_ent, puntaje_val = -puntaje_ent, -puntaje_val  # así la regla es la misma
    brecha = puntaje_ent - puntaje_val                         # cuánto mejor le va con lo que ya vio
    if brecha > tolerancia:                                    # mucho mejor en entrenamiento que en datos nuevos
        return "sobreajuste: memoriza el entrenamiento; simplifica el modelo, regulariza o junta más datos"   # overfitting
    if mayor_es_mejor and puntaje_ent < minimo:                # malo incluso con lo que ya vio
        return "subajuste: el modelo es demasiado simple o faltan características"   # underfitting
    return "equilibrado: generaliza"                           # bien
