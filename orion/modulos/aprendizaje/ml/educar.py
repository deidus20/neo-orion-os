"""educar.py — Cómo las IAs educan al módulo: lecciones (procedimiento de pensamiento), ejemplos etiquetados, revisión cruzada, aprobación humana, destilación a un modelo propio, especialista de Ollama y consulta con RAG."""   # qué es

# Preparar las herramientas

import json                                                    # archivos JSONL
import time                                                    # fechas
from pathlib import Path                                       # rutas

import numpy as np                                             # números

from . import curso, datos, dominios, metricas, registro       # piezas del módulo
from .algoritmos import RegresionLogistica                     # clasificador del alumno
from .maestros import Maestro, crear                           # maestros

ESTADOS = ("sin_validar", "consenso", "validada", "rechazada") # ciclo de vida de lo que enseña una IA
ESQ_LECCION = {"titulo": str, "idea": str, "formulas": list, "pasos": list, "ejemplo": str, "errores_tipicos": list, "verificacion": str}   # forma obligatoria de una lección
ESQ_EJEMPLOS = {"ejemplos": list}                              # forma de un lote de ejemplos
ESQ_REVISION = {"acuerdo": bool, "observaciones": str}         # forma de una revisión
ESQ_RESPUESTA = {"respuesta": str, "lecciones_usadas": list, "confianza": str}   # forma de una respuesta


# 1) Almacén: ~/Orion/ml/conocimiento/<dominio>/{lecciones,ejemplos}.jsonl

def _archivo(dominio, tipo):                                   # ruta del archivo de un dominio
    if dominio not in dominios.DOMINIOS and dominio != "fundamentos":   # dominio desconocido
        raise ValueError(f"dominio desconocido: {dominio}. Hay: {', '.join(dominios.DOMINIOS)}")   # error claro
    return registro.BASE / "conocimiento" / dominio / f"{tipo}.jsonl"   # ruta


def leer(dominio, tipo="lecciones", estados=None):             # lista de elementos (filtra por estado si se pide)
    f = _archivo(dominio, tipo)                                # archivo
    filas = [json.loads(l) for l in f.read_text().splitlines() if l.strip()] if f.exists() else []   # filas
    if dominio == "fundamentos" and tipo == "lecciones":       # las lecciones del curso vienen con el módulo
        filas = [{**l, "estado": "validada", "procedencia": curso.FUENTE} for l in curso.LECCIONES] + filas   # base verificada con experimentos
    return [x for x in filas if not estados or x.get("estado") in estados]   # filtradas


def _guardar_todo(dominio, tipo, filas):                       # reescribe el archivo (sin las lecciones fijas del curso)
    f = _archivo(dominio, tipo); f.parent.mkdir(parents=True, exist_ok=True)   # carpeta
    f.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in filas if not (dominio == "fundamentos" and x.get("procedencia") == curso.FUENTE)))   # una línea por elemento


def _agregar(dominio, tipo, elementos):                        # suma elementos nuevos
    filas = [x for x in leer(dominio, tipo) if not (dominio == "fundamentos" and x.get("procedencia") == curso.FUENTE)]   # existentes propios
    _guardar_todo(dominio, tipo, filas + elementos)            # guarda
    return elementos                                           # los agregados


def _maestro(m):                                               # acepta nombre o objeto
    return m if isinstance(m, Maestro) else crear(m)           # objeto


def _sistema(dominio):                                         # instrucciones de sistema para cualquier maestro
    f = dominios.ficha(dominio) if dominio in dominios.DOMINIOS else {"nombre": "Fundamentos", "procedimiento": dominios.PROCEDIMIENTO_BASE, "seguridad": []}   # ficha
    return (f"Eres un maestro que educa un módulo de aprendizaje automático en el área {f['nombre']}. Escribe en español de Chile, técnico y claro, "   # rol
            "con unidades en cada magnitud y sin inventar datos: si no sabes algo, dilo. Sigue este procedimiento de pensamiento:\n- "   # reglas
            + "\n- ".join(f["procedimiento"]) + ("\nReglas de seguridad obligatorias:\n- " + "\n- ".join(f["seguridad"]) if f["seguridad"] else ""))   # procedimiento y seguridad


# 2) Enseñar una lección (procedimiento de pensamiento para un tema)

def ensenar_leccion(dominio, tema, maestro="reglas"):          # el maestro escribe la lección; queda «sin_validar»
    M = _maestro(maestro)                                      # maestro
    pedido = (f"LECCION\nTEMA: {tema}\nEscribe una lección con: titulo, idea (2–4 frases), formulas (lista, con variables y unidades), "   # qué se pide
              "pasos (lista ordenada del procedimiento), ejemplo (resuelto a mano con números), errores_tipicos (lista) y verificacion (cómo comprobarlo con un experimento o cálculo).")   # campos
    L = M.pedir(pedido, ESQ_LECCION, _sistema(dominio))        # respuesta validada
    n = len(leer(dominio, "lecciones")) + 1                    # número correlativo
    item = {"id": f"L-{dominio}-{n:03d}", "dominio": dominio, "tema": tema, **{k: L[k] for k in ESQ_LECCION},   # contenido
            "procedencia": M.nombre, "fecha": time.strftime("%Y-%m-%d %H:%M"), "estado": "sin_validar", "revisiones": []}   # trazabilidad
    return _agregar(dominio, "lecciones", [item])[0]           # guardada


# 3) Generar ejemplos etiquetados (datos sintéticos de un maestro)

def generar_ejemplos(dominio, tarea, etiquetas, n=20, maestro="reglas", plantillas=None):   # textos con etiqueta para una tarea de clasificación
    M = _maestro(maestro)                                      # maestro
    pedido = (f"EJEMPLOS\nTAREA: {tarea}\nGenera {n} ejemplos distintos y realistas, repartidos entre estas etiquetas: {', '.join(etiquetas)}. "   # qué se pide
              'Formato: {"ejemplos": [{"texto": "...", "etiqueta": "..."}]}' + (f"\nPLANTILLAS: {json.dumps(plantillas, ensure_ascii=False)}" if plantillas else ""))   # formato
    lote = M.pedir(pedido, ESQ_EJEMPLOS, _sistema(dominio))["ejemplos"]   # respuesta
    vistos = {e["texto"].strip().lower() for e in leer(dominio, "ejemplos")}   # para no repetir
    nuevos, descartados = [], 0                                # resultado
    for e in lote:                                             # cada ejemplo
        ok = isinstance(e, dict) and isinstance(e.get("texto"), str) and e.get("etiqueta") in etiquetas and e["texto"].strip().lower() not in vistos   # válido y nuevo
        if not ok:                                             # mal formado, etiqueta inventada o repetido
            descartados += 1; continue                         # se descarta
        vistos.add(e["texto"].strip().lower())                 # marca
        nuevos.append({"id": f"E-{dominio}-{len(vistos):05d}", "tarea": tarea, "texto": e["texto"].strip(), "etiqueta": e["etiqueta"],   # contenido
                       "procedencia": M.nombre, "fecha": time.strftime("%Y-%m-%d %H:%M"), "estado": "sin_validar", "revisiones": []})   # trazabilidad
    _agregar(dominio, "ejemplos", nuevos)                      # guarda
    return {"agregados": len(nuevos), "descartados": descartados}   # resumen


# 4) Revisar (otra IA) y aprobar (una persona)

def revisar(dominio, ident, maestros, tipo="lecciones"):       # cada maestro da su opinión; ≥ 2 maestros distintos de acuerdo → «consenso»
    filas = leer(dominio, tipo)                                # todo
    x = next(f for f in filas if f["id"] == ident)             # el elemento
    for m in maestros:                                         # cada revisor
        M = _maestro(m)                                        # objeto
        if M.nombre == x["procedencia"]:                       # nadie se revisa a sí mismo
            continue                                           # se salta
        contenido = {k: v for k, v in x.items() if k not in ("revisiones", "estado")}   # lo que se revisa
        r = M.pedir("REVISAR\nRevisa este elemento con ojo de ingeniero: errores de cálculo, unidades, afirmaciones falsas o peligrosas. "   # pedido
                    "Responde {\"acuerdo\": true|false, \"observaciones\": \"...\"}.\n" + json.dumps(contenido, ensure_ascii=False), ESQ_REVISION, _sistema(dominio))   # elemento
        x["revisiones"].append({"maestro": M.nombre, **r, "fecha": time.strftime("%Y-%m-%d %H:%M")})   # anota
    acuerdos = {r["maestro"] for r in x["revisiones"] if r["acuerdo"] and r["maestro"] != "reglas"}   # IAs reales de acuerdo («reglas» no cuenta)
    desacuerdos = [r for r in x["revisiones"] if not r["acuerdo"]]   # objeciones
    if x["estado"] == "sin_validar" and len(acuerdos) >= 2 and not desacuerdos:   # dos IAs distintas de acuerdo y ninguna en contra
        x["estado"] = "consenso"                               # sube un nivel (sigue sin ser «validada»)
    _guardar_todo(dominio, tipo, filas)                        # guarda
    return x                                                   # elemento actualizado


def decidir(dominio, ident, aprobado, quien, nota="", tipo="lecciones"):   # decisión humana: única forma de llegar a «validada»
    filas = leer(dominio, tipo)                                # todo
    x = next(f for f in filas if f["id"] == ident)             # el elemento
    x["estado"] = "validada" if aprobado else "rechazada"      # decisión
    x["decision"] = {"quien": quien, "nota": nota, "fecha": time.strftime("%Y-%m-%d %H:%M")}   # quién y cuándo
    _guardar_todo(dominio, tipo, filas)                        # guarda
    return x                                                   # actualizado


# 5) Destilar: lo enseñado se convierte en un modelo propio, pequeño y rápido

def destilar(dominio, tarea, estados=("validada", "consenso", "sin_validar"), semilla=0):   # TF-IDF + regresión logística entrenado con los ejemplos de la tarea
    filas = [e for e in leer(dominio, "ejemplos") if e["tarea"] == tarea and e["estado"] != "rechazada"]   # ejemplos de la tarea
    prueba = [e for e in filas if e["estado"] == "validada"]   # la prueba es SOLO lo que aprobó una persona
    ent = [e for e in filas if e["estado"] in estados and e not in prueba]   # el resto entrena
    if len({e["etiqueta"] for e in ent}) < 2:                  # hace falta más de una clase
        raise ValueError("faltan ejemplos: se necesitan al menos dos etiquetas")   # error claro
    clases = sorted({e["etiqueta"] for e in filas})            # etiquetas
    vec = datos.TfIdf().ajustar([e["texto"] for e in ent])     # vocabulario del entrenamiento
    X, y = vec.transformar([e["texto"] for e in ent]), np.array([clases.index(e["etiqueta"]) for e in ent])   # números
    modelo = RegresionLogistica(lr=2.0, epocas=300, semilla=semilla).ajustar(X, y)   # alumno
    met = {"entrenamiento": metricas.reporte(y, modelo.predecir(X), clases)}   # puntaje con lo visto
    if prueba:                                                 # hay aprobación humana
        Xp, yp = vec.transformar([e["texto"] for e in prueba]), np.array([clases.index(e["etiqueta"]) for e in prueba])   # prueba
        met["prueba_humana"] = metricas.reporte(yp, modelo.predecir(Xp), clases)   # puntaje honesto
    else:                                                      # sin prueba humana
        met["aviso"] = "sin ejemplos validados por una persona: el puntaje solo mide cuánto imita al maestro"   # honestidad
    nombre = f"{dominio}-{tarea}".replace(" ", "_")            # nombre del modelo
    version = registro.guardar(nombre, {"tfidf": vec, "modelo": modelo, "clases": clases}, {   # guarda
        "tipo": "texto→clase (TF-IDF + regresión logística)", "dominio": dominio, "tarea": tarea, "clases": clases,   # qué es
        "ejemplos_entrenamiento": len(ent), "ejemplos_prueba_humana": len(prueba), "metricas": met,   # con qué y cuánto
        "procedencia_datos": sorted({e["procedencia"] for e in ent}), "huella_datos": datos.Conjunto(X, y).huella()})   # de quién aprendió
    return {"modelo": nombre, "version": version, "metricas": met}   # resumen


def clasificar(nombre, textos):                                # usa un modelo destilado
    m, tarjeta = registro.cargar(nombre)                       # modelo y tarjeta
    P = m["modelo"].probabilidades(m["tfidf"].transformar(textos))   # probabilidades
    return [{"texto": t, "etiqueta": m["clases"][int(p.argmax())], "probabilidad": round(float(p.max()), 3)} for t, p in zip(textos, P)]   # resultado


# 6) Consultar: responder con el procedimiento y las lecciones (RAG)

def buscar(dominio, pregunta, k=3, estados=("validada", "consenso")):   # las k lecciones más parecidas (TF-IDF, coseno)
    ls = leer(dominio, "lecciones", estados) + (leer("fundamentos", "lecciones", ("validada",)) if dominio != "fundamentos" else [])   # del área + fundamentos
    if not ls:                                                 # nada
        return []                                              # vacío
    textos = [f"{l['titulo']} {l['idea']} {' '.join(l.get('pasos', []))} {l.get('palabras', '')}" for l in ls]   # texto de cada lección
    vec = datos.TfIdf().ajustar(textos + [pregunta])           # vocabulario
    S = vec.transformar(textos) @ vec.transformar([pregunta])[0]   # similitud coseno (vectores de largo 1)
    return [ls[i] | {"similitud": round(float(S[i]), 3)} for i in np.argsort(-S)[:k] if S[i] > 0]   # las mejores


def consultar(dominio, pregunta, maestro="reglas", k=3):       # respuesta del maestro apoyada en lecciones verificadas
    M = _maestro(maestro)                                      # maestro
    ls = buscar(dominio, pregunta, k)                          # lecciones de apoyo
    contexto = "\n".join(f"[{l['id']}] {l['titulo']}\nIDEA: {l['idea']}\nFORMULAS: {'; '.join(l.get('formulas', []))}" for l in ls)   # texto para el maestro
    r = M.pedir(f"RESPONDER\nPregunta: {pregunta}\nUsa estas lecciones y cita sus id entre corchetes; si no alcanzan, dilo y pon confianza «baja».\n{contexto}\n"   # pedido
                'Formato: {"respuesta": "...", "lecciones_usadas": ["L.."], "confianza": "alta|media|baja"}', ESQ_RESPUESTA, _sistema(dominio))   # formato
    r["lecciones_usadas"] = [i for i in r["lecciones_usadas"] if i in {l["id"] for l in ls}]   # no acepta citas inventadas
    if dominio in dominios.DOMINIOS and dominios.DOMINIOS[dominio]["seguridad"]:   # el área tiene reglas
        r["avisos"] = dominios.DOMINIOS[dominio]["seguridad"]  # se agregan siempre
    r["maestro"] = M.nombre                                    # quién respondió
    return r                                                   # respuesta


# 7) Especialista local: un modelo de Ollama con el procedimiento y las lecciones validadas

def especialista(dominio, base="qwen3:8b", carpeta=None):     # escribe el Modelfile; `ollama create` lo arma en el equipo de la persona
    carpeta = Path(carpeta or registro.BASE / "especialistas" / dominio); carpeta.mkdir(parents=True, exist_ok=True)   # dónde
    ls = leer(dominio, "lecciones", ("validada",))             # SOLO lo aprobado por una persona
    resumen = "\n".join(f"- {l['titulo']}: {l['idea']}" for l in ls) or "- (aún no hay lecciones validadas en esta área)"   # conocimiento
    sistema = _sistema(dominio) + "\nLecciones validadas de esta área:\n" + resumen   # instrucciones
    (carpeta / "Modelfile").write_text(f'FROM {base}\nPARAMETER temperature 0.2\nSYSTEM """{sistema.replace(chr(34) * 3, "")}"""\n')   # receta de Ollama
    return {"modelfile": str(carpeta / "Modelfile"), "lecciones": len(ls), "comando": f"ollama create orion-{dominio} -f {carpeta / 'Modelfile'}"}   # cómo crearlo


# 8) Exportar para LoRA (ajuste fino con GPU, en el equipo de la persona)

def exportar_lora(dominio, ruta=None):                         # conversaciones de entrenamiento (formato «messages») con lo validado
    ruta = Path(ruta or registro.BASE / "lora" / f"{dominio}.jsonl"); ruta.parent.mkdir(parents=True, exist_ok=True)   # destino
    sistema = _sistema(dominio)                                # mismas reglas
    filas = []                                                 # conversaciones
    for l in leer(dominio, "lecciones", ("validada",)):        # cada lección aprobada
        respuesta = f"{l['idea']}\nFórmulas: {'; '.join(l['formulas'])}\nPasos:\n" + "\n".join(f"{i + 1}. {p}" for i, p in enumerate(l["pasos"])) + f"\nEjemplo: {l['ejemplo']}"   # respuesta modelo
        filas.append({"messages": [{"role": "system", "content": sistema}, {"role": "user", "content": f"Explícame {l['titulo']}"}, {"role": "assistant", "content": respuesta}]})   # conversación
    for e in leer(dominio, "ejemplos", ("validada",)):         # cada ejemplo aprobado
        filas.append({"messages": [{"role": "system", "content": sistema}, {"role": "user", "content": f"Clasifica ({e['tarea']}): {e['texto']}"}, {"role": "assistant", "content": e["etiqueta"]}]})   # conversación
    ruta.write_text("".join(json.dumps(f, ensure_ascii=False) + "\n" for f in filas))   # guarda
    return {"archivo": str(ruta), "conversaciones": len(filas)}   # resumen


# 9) Estado de un dominio

def estado(dominio):                                           # cuánto se ha enseñado y en qué estado está
    salida = {}                                                # resultado
    for tipo in ("lecciones", "ejemplos"):                     # cada tipo
        filas = leer(dominio, tipo)                            # todo
        salida[tipo] = {s: sum(1 for f in filas if f.get("estado") == s) for s in ESTADOS}   # cuántos por estado
    salida["modelos"] = [m for m in registro.lista() if m.get("dominio") == dominio]   # modelos destilados
    return salida                                              # resumen
