#!/usr/bin/env python3
"""servidor.py — Módulo de aprendizaje automático como servidor MCP (stdio). La IA lo usa para educar el módulo, entrenar modelos y consultar lo aprendido."""   # qué es
import json                                                    # mensajes JSON-RPC
import sys                                                     # entrada y salida estándar
from pathlib import Path                                       # rutas

sys.path.insert(0, str(Path(__file__).resolve().parent))       # deja importar «ml»
from ml import curso, dominios, educar, elegir, maestros, registro   # piezas  # noqa: E402

HERRAMIENTAS = [                                               # lo que la IA puede pedir
    {"name": "ml_dominios", "description": "Áreas que el módulo puede aprender (voz, audio, imagen, video, lenguaje, control, robótica, androides, ingeniería, medicina, ciencia) con sus datos, algoritmos, métricas, reglas de seguridad y procedimiento de pensamiento. Con «dominio» devuelve la ficha y el estado (lecciones y ejemplos por estado, modelos).",   # descripción
     "inputSchema": {"type": "object", "properties": {"dominio": {"type": "string"}}}},   # parámetros
    {"name": "ml_maestros", "description": "IAs que pueden educar el módulo en este equipo: modelos de Ollama (ollama:<modelo>), claude, gemini, codex, opencode (si están instalados y con sesión) y «reglas» (no es IA, responde con el curso escrito).",   # descripción
     "inputSchema": {"type": "object", "properties": {}}},     # sin parámetros
    {"name": "ml_curso", "description": "Lecciones base del curso (desglose del video «Machine Learning Explained in 27 Minutes» de Codist): con «tema» devuelve la más parecida; sin tema, el índice.",   # descripción
     "inputSchema": {"type": "object", "properties": {"tema": {"type": "string"}}}},   # parámetros
    {"name": "ml_elegir", "description": "Recomienda algoritmos según el problema. datos: tabla|texto|imagen|audio|video|senal|robot; salida: categoria|numero|grupos|menos_columnas|generar|accion; etiquetas, muestras, explicable, secuencia.",   # descripción
     "inputSchema": {"type": "object", "properties": {"datos": {"type": "string"}, "salida": {"type": "string"}, "etiquetas": {"type": "boolean"}, "muestras": {"type": "integer"}, "explicable": {"type": "boolean"}, "secuencia": {"type": "boolean"}}}},   # parámetros
    {"name": "ml_educar", "description": "Un maestro (IA) educa el módulo. accion: leccion (dominio, tema) | ejemplos (dominio, tarea, etiquetas, n) | revisar (dominio, id, maestros: lista; ≥2 IAs distintas de acuerdo → consenso) | decidir (dominio, id, aprobado, quien: SOLO cuando la persona lo dice explícitamente). Todo lo que escribe una IA queda «sin_validar» hasta que una persona lo apruebe.",   # descripción
     "inputSchema": {"type": "object", "properties": {"accion": {"type": "string", "enum": ["leccion", "ejemplos", "revisar", "decidir"]}, "dominio": {"type": "string"}, "tema": {"type": "string"},   # qué
                     "tarea": {"type": "string"}, "etiquetas": {"type": "array", "items": {"type": "string"}}, "n": {"type": "integer"}, "maestro": {"type": "string"}, "maestros": {"type": "array", "items": {"type": "string"}},   # cómo
                     "id": {"type": "string"}, "aprobado": {"type": "boolean"}, "quien": {"type": "string"}, "nota": {"type": "string"}, "tipo": {"type": "string", "enum": ["lecciones", "ejemplos"]}}, "required": ["accion", "dominio"]}},   # parámetros
    {"name": "ml_destilar", "description": "Convierte los ejemplos de una tarea en un modelo propio pequeño (TF-IDF + regresión logística). La prueba usa solo ejemplos validados por una persona; si no hay, lo avisa. Con «textos» clasifica usando el modelo.",   # descripción
     "inputSchema": {"type": "object", "properties": {"dominio": {"type": "string"}, "tarea": {"type": "string"}, "textos": {"type": "array", "items": {"type": "string"}}}, "required": ["dominio", "tarea"]}},   # parámetros
    {"name": "ml_consultar", "description": "Responde una pregunta de un área con el procedimiento de pensamiento y las lecciones validadas (RAG); cita las lecciones y agrega las reglas de seguridad del área (en medicina: apoyo educativo, no diagnóstico).",   # descripción
     "inputSchema": {"type": "object", "properties": {"dominio": {"type": "string"}, "pregunta": {"type": "string"}, "maestro": {"type": "string"}}, "required": ["dominio", "pregunta"]}},   # parámetros
    {"name": "ml_especialista", "description": "Prepara un especialista local de Ollama para un área (Modelfile con el procedimiento y las lecciones validadas) y/o exporta conversaciones para ajuste fino con LoRA. accion: ollama | lora.",   # descripción
     "inputSchema": {"type": "object", "properties": {"accion": {"type": "string", "enum": ["ollama", "lora"]}, "dominio": {"type": "string"}, "base": {"type": "string"}}, "required": ["accion", "dominio"]}},   # parámetros
    {"name": "ml_modelos", "description": "Modelos entrenados y registrados, con su tarjeta (datos, huella, métricas, procedencia, versión).",   # descripción
     "inputSchema": {"type": "object", "properties": {}}},     # sin parámetros
]                                                              # fin de las herramientas


def llamar(nombre, a):                                         # ejecuta una herramienta
    if nombre == "ml_dominios":                                # áreas
        if a.get("dominio"):                                   # una
            return {**dominios.ficha(a["dominio"]), "estado": educar.estado(a["dominio"])}   # ficha + estado
        return {k: v["nombre"] for k, v in dominios.DOMINIOS.items()}   # índice
    if nombre == "ml_maestros":                                # maestros
        return {"disponibles": maestros.disponibles()}         # lista
    if nombre == "ml_curso":                                   # curso
        if a.get("tema"):                                      # una lección
            return {**curso.buscar(a["tema"]), "fuente": curso.FUENTE}   # la más parecida
        return {"fuente": curso.FUENTE, "lecciones": [{"id": l["id"], "minuto": l["minuto"], "titulo": l["titulo"]} for l in curso.LECCIONES]}   # índice
    if nombre == "ml_elegir":                                  # elegir algoritmo
        return {"recomendaciones": [{"algoritmo": x, "razon": r} for x, r in elegir.recomendar(**a)]}   # lista
    if nombre == "ml_educar":                                  # educar
        acc, dom, m = a["accion"], a["dominio"], a.get("maestro", "reglas")   # qué, dónde y quién
        if acc == "leccion":                                   # lección
            return educar.ensenar_leccion(dom, a["tema"], m)   # nueva lección
        if acc == "ejemplos":                                  # ejemplos
            return educar.generar_ejemplos(dom, a["tarea"], a["etiquetas"], a.get("n", 20), m)   # nuevos ejemplos
        if acc == "revisar":                                   # revisión cruzada
            return educar.revisar(dom, a["id"], a.get("maestros", []), a.get("tipo", "lecciones"))   # revisada
        return educar.decidir(dom, a["id"], bool(a["aprobado"]), a["quien"], a.get("nota", ""), a.get("tipo", "lecciones"))   # decisión humana
    if nombre == "ml_destilar":                                # destilar
        if a.get("textos"):                                    # clasificar
            return {"resultado": educar.clasificar(f"{a['dominio']}-{a['tarea']}".replace(" ", "_"), a["textos"])}   # predicción
        return educar.destilar(a["dominio"], a["tarea"])       # entrenar
    if nombre == "ml_consultar":                               # consultar
        return educar.consultar(a["dominio"], a["pregunta"], a.get("maestro", "reglas"))   # respuesta
    if nombre == "ml_especialista":                            # especialista
        if a["accion"] == "ollama":                            # Modelfile
            return educar.especialista(a["dominio"], a.get("base", "qwen3:8b"))   # receta
        return educar.exportar_lora(a["dominio"])              # datos LoRA
    if nombre == "ml_modelos":                                 # modelos
        return {"modelos": registro.lista()}                   # lista
    raise ValueError(f"herramienta desconocida: {nombre}")     # error


def main():                                                    # bucle JSON-RPC por stdio
    for linea in sys.stdin:                                    # cada mensaje
        if not linea.strip():                                  # vacío
            continue                                           # se salta
        m = json.loads(linea); i = m.get("id")                 # mensaje e id
        if m.get("method") == "initialize":                    # saludo
            r = {"protocolVersion": "2024-11-05", "capabilities": {"tools": {}}, "serverInfo": {"name": "orion-aprendizaje", "version": "0.1.0"}}   # capacidades
        elif m.get("method") == "tools/list":                  # lista de herramientas
            r = {"tools": HERRAMIENTAS}                        # herramientas
        elif m.get("method") == "tools/call":                  # llamada
            p = m["params"]                                    # parámetros
            try:                                               # intenta
                salida = {"ok": True, **llamar(p["name"], p.get("arguments") or {})}   # resultado
            except Exception as e:                             # error controlado
                salida = {"ok": False, "error": str(e)}        # mensaje
            r = {"content": [{"type": "text", "text": json.dumps(salida, ensure_ascii=False, default=str)}]}   # respuesta MCP
        else:                                                  # notificación u otro
            continue                                           # sin respuesta
        print(json.dumps({"jsonrpc": "2.0", "id": i, "result": r}, ensure_ascii=False), flush=True)   # responde


if __name__ == "__main__":                                     # al ejecutarlo
    main()                                                     # sirve
