"""07_lenguaje.py — Lecciones L21–L22 (dominio «lenguaje»): clasificar órdenes de trabajo de mantenimiento con TF-IDF + regresión logística, palabras que más pesan y similitud coseno."""   # qué es

# Preparar las herramientas

import numpy as np                                             # números
from comun import guardar                                      # evidencia

from ml import metricas as M                                   # métricas
from ml.algoritmos import KVecinos, RegresionLogistica         # clasificadores
from ml.datos import Conjunto, TfIdf, dividir                  # texto → números

# Datos: órdenes de trabajo escritas como las escribe un técnico (combinando trozos al azar)

rng = np.random.default_rng(7)                                 # repetible
TROZOS = {                                                     # especialidad → (equipos, síntomas)
    "electrica": (["tablero", "disyuntor", "enchufe", "luminaria", "diferencial", "motor trifásico", "contactor"], ["salta al encender", "no da tensión", "huele a quemado", "chispea", "parpadea", "calienta mucho"]),   # eléctrica
    "mecanica": (["rodamiento", "correa", "reductor", "eje de la bomba", "cadena", "acoplamiento"], ["hace ruido", "vibra fuerte", "está suelta", "pierde aceite", "se trabó", "tiene juego"]),   # mecánica
    "climatizacion": (["split", "equipo de aire", "chiller", "condensadora", "fan coil", "compresor"], ["no enfría", "gotea agua", "congela la cañería", "baja presión de gas", "no calienta", "filtro tapado"]),   # climatización
    "sanitaria": (["llave", "WC", "cañería", "lavamanos", "estanque", "desagüe"], ["gotea", "está tapado", "no corre el agua", "filtra por la pared", "sin presión", "rebalsa"]),   # sanitaria
}                                                              # fin de los trozos
LUGARES = ["en el piso 2", "en bodega", "de la sala de máquinas", "en la oficina 502", "del casino", "en el baño de personal", ""]   # dónde
CLASES = list(TROZOS)                                          # especialidades
textos, y = [], []                                             # corpus
for _ in range(900):                                           # 900 órdenes
    k = int(rng.integers(0, 4)); eq, si = TROZOS[CLASES[k]]    # especialidad al azar
    textos.append(f"{rng.choice(eq)} {rng.choice(LUGARES)} {rng.choice(si)}".strip()); y.append(k)   # orden escrita
indices = Conjunto(np.arange(900)[:, None].astype(float), np.array(y), clases=CLASES)   # para dividir estratificado
ent, val, pru = dividir(indices, semilla=0)                    # partes
T = lambda c: [textos[int(i)] for i in c.X[:, 0]]              # textos de una parte
vec = TfIdf().ajustar(T(ent))                                  # vocabulario solo del entrenamiento
Xe, Xp = vec.transformar(T(ent)), vec.transformar(T(pru))      # números

res = {}                                                       # resultados
for nombre, m in (("tfidf_logistica", RegresionLogistica(lr=2.0, epocas=300)), ("tfidf_k_vecinos", KVecinos(5))):   # dos modelos
    m.ajustar(Xe, ent.y); r = M.reporte(pru.y, m.predecir(Xp), CLASES)   # prueba
    res[nombre] = {"exactitud": round(r["exactitud"], 3), "f1_macro": round(r["f1_macro"], 3)}   # resumen
rl = RegresionLogistica(lr=2.0, epocas=300).ajustar(Xe, ent.y) # modelo para explicar
voc = sorted(vec.vocab, key=vec.vocab.get)                     # palabra de cada columna
res["palabras_que_mas_pesan"] = {c: [voc[j] for j in np.argsort(-rl.W[:, k])[:6]] for k, c in enumerate(CLASES)}   # explicación
nuevas = ["el aire acondicionado del segundo piso gotea", "el motor del portón huele a quemado", "ruido raro en el reductor de la cinta"]   # frases nunca vistas (con palabras nuevas)
res["frases_nuevas"] = {t: CLASES[int(p)] for t, p in zip(nuevas, rl.predecir(vec.transformar(nuevas)))}   # cómo las clasifica
A, B, C = vec.transformar(["split no enfría", "equipo de aire no enfría", "disyuntor salta al encender"])   # tres frases (vectores de largo 1)
res["similitud_coseno"] = {"split/equipo de aire": round(float(A @ B), 3), "split/disyuntor": round(float(A @ C), 3)}   # parecido: coseno = producto punto
res["limite"] = "TF-IDF solo compara palabras exactas: «aire acondicionado» no se parece a «split» si nunca aparecieron juntas; los embeddings de un modelo local resuelven eso"   # lección L21
guardar("07_lenguaje", {"ordenes": 900, "vocabulario": len(vec.vocab), **res})   # JSON
