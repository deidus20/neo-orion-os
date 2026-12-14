#!/usr/bin/env python3
"""servidor.py — ACG como servidor MCP (capítulo 10). Solo lectura y simulación: ninguna herramienta toca motores."""   # qué es
import json                                                    # mensajes JSON-RPC
import subprocess                                              # correr los scripts del laboratorio
import sys                                                     # entrada y salida estándar
from pathlib import Path                                       # rutas

AQUI = Path(__file__).resolve().parent                         # carpeta del módulo
sys.path.insert(0, str(AQUI))                                  # deja importar «acg»
from acg import contratos as C, mut                            # contratos y MUT  # noqa: E402
from acg.escena import Escena                                  # F3: escena matemática  # noqa: E402

LAB = AQUI / "laboratorio"                                     # scripts de las etapas 1–7 de la Biblia
ETAPAS = {"1": "distancia.py", "2": "swe_min.py", "3": "eventos.py", "4": "mut.py", "4b": "parche.py",   # etapa → archivo
          "6": "control_pi.py", "7": "ondas.py", "7b": "simulacion_mujoco.py"}   # (la 5 es MATLAB: control_acg.m)

HERRAMIENTAS = [                                               # lo que la IA puede pedir
    {"name": "acg_resolver_objetivo", "description": "MUT: convierte un sector corporal (A–L, A = frente, horario), distancia r (m) y elevación φ (°) en x, y, z del cuerpo (X adelante, Y izquierda, Z arriba). Opcional: valida una orden ActionRequest completa (siempre simulation_only).",   # descripción
     "inputSchema": {"type": "object", "properties": {"sector": {"type": "string"}, "r": {"type": "number"}, "phi": {"type": "number"}, "orden": {"type": "object"}}}},   # parámetros
    {"name": "acg_inspeccionar_superficie", "description": "Parche de superficie S(u,v): plano, cilindro o esfera. Con (uc, vc, Ru, Rv, rho, alfa) devuelve el punto, la normal y las curvaturas (1/m). Ejemplo taza: forma=cilindro, R=0.04.",   # descripción
     "inputSchema": {"type": "object", "properties": {"forma": {"type": "string", "enum": ["plano", "cilindro", "esfera"]}, "parametros": {"type": "object"},   # forma y parámetros
                     "uc": {"type": "number"}, "vc": {"type": "number"}, "Ru": {"type": "number"}, "Rv": {"type": "number"}, "rho": {"type": "number"}, "alfa": {"type": "number"}}, "required": ["forma", "parametros"]}},   # selector radial
    {"name": "acg_laboratorio", "description": "Corre una etapa del laboratorio didáctico de la Biblia ACG (1 distancia, 2 swe_min, 3 eventos, 4 mut, 4b parche, 6 control_pi, 7 ondas, 7b MuJoCo) y devuelve la consola. accion: lista | correr.",   # descripción
     "inputSchema": {"type": "object", "properties": {"accion": {"type": "string", "enum": ["lista", "correr"]}, "etapa": {"type": "string"}}, "required": ["accion"]}},   # parámetros
    {"name": "acg_swe_tres_salas", "description": "Corre el experimento F2 (tres salas, 120 objetos) comparando SWE selectivo contra todo activo con la misma semilla. Devuelve CPU, RAM, latencias, reconstrucciones, evento remoto y cambio detectado, medidos en este equipo. Tarda ~1 minuto.",   # descripción
     "inputSchema": {"type": "object", "properties": {}}},     # sin parámetros
    {"name": "acg_validar", "description": "Valida un mensaje contra los contratos ACG (RobotState, Region, SurfacePatch, ObjectState, TemporalAnchor, ActionRequest, ControlSample). La salida de una IA se trata como entrada no confiable.",   # descripción
     "inputSchema": {"type": "object", "properties": {"tipo": {"type": "string"}, "mensaje": {"type": "object"}}, "required": ["tipo", "mensaje"]}},   # parámetros
    {"name": "acg_escena", "description": "F3: escena de tres salas con mallas adheridas (piso, muros, mesa, taza, pelota), niveles S0–S4 del SWE, MUT y anclas temporales. Mueve la máquina (x, y en m, yaw en grados) y opcionalmente elige un bloque (objeto, parche, rho 0–1, alfa en grados). Devuelve zonas, objetos, anclas y el bloque elegido (punto, normal, curvatura, sector MUT).",   # descripción
     "inputSchema": {"type": "object", "properties": {"x": {"type": "number"}, "y": {"type": "number"}, "yaw": {"type": "number"}, "avanzar_s": {"type": "number"},   # máquina y reloj
                     "objeto": {"type": "string"}, "parche": {"type": "string"}, "rho": {"type": "number"}, "alfa": {"type": "number"}}}},   # bloque
    {"name": "acg_brazo", "description": "F4: el brazo virtual (MuJoCo) se acerca al bloque elegido de la taza (rho, alfa): cinemática inversa con Jacobiano, trayectoria min-jerk, límites y colisiones. Solo simulación.",   # descripción
     "inputSchema": {"type": "object", "properties": {"rho": {"type": "number"}, "alfa": {"type": "number"}}}},   # bloque
    {"name": "acg_control", "description": "F5: control híbrido (PID de Bajo Control + física + supervisor M0–M4) hacia el bloque. Opciones: carga_kg, empujon [fx, fy, fz] N, fisica true/false, Ki cero (sin integral). Devuelve métricas CTRL-01 y eventos del supervisor. M1/M2 (neuronales) son pendientes de F6.",   # descripción
     "inputSchema": {"type": "object", "properties": {"carga_kg": {"type": "number"}, "empujon": {"type": "array", "items": {"type": "number"}}, "fisica": {"type": "boolean"}, "sin_integral": {"type": "boolean"}}}},   # opciones
    {"name": "acg_studio", "description": "Abre ACG Studio (escena 3D, mallas, MUT, brazo, osciloscopio r-p-y, PID, eventos, recursos, registro y fases) en http://127.0.0.1:7810.",   # descripción
     "inputSchema": {"type": "object", "properties": {}}},     # sin parámetros
]


def _lista(v):                                                 # numpy → lista para JSON
    return [round(float(x), 10) for x in v]                    # redondeo legible


def llamar(nombre, a):                                         # ejecuta una herramienta
    if nombre == "acg_resolver_objetivo":                      # MUT
        r = {"ok": True}                                       # respuesta
        if a.get("sector"):                                    # si viene sector
            p = mut.objetivo_sector(a["sector"].upper(), float(a.get("r", 0.5)), float(a.get("phi", 0)))   # xyz
            r.update(xyz_m=_lista(p), marco="B", nota="Región corporal, no posición articular: falta cinemática y colisiones.")   # resultado y aviso
        if a.get("orden"):                                     # si viene una orden completa
            r["orden"] = C.ActionRequest.desde_dict(a["orden"]).a_dict()   # validada (simulation_only)
        return r                                               # devuelve
    if nombre == "acg_inspeccionar_superficie":                # parche
        x = mut.punto_en_parche(a["forma"], a["parametros"], a.get("uc", 0), a.get("vc", 0), a.get("Ru", 0.2), a.get("Rv", 0.02), a.get("rho", 0), a.get("alfa", 0))   # cálculo
        return {"ok": True, "u": x["u"], "v": x["v"], "punto_m": _lista(x["punto"]), "normal": _lista(x["normal"]),   # punto y normal
                "curvaturas_1_m": list(x["curvaturas"]), "marco": "object", "nota": "Curvatura describe forma, no tensión del material."}   # curvaturas y aviso
    if nombre == "acg_laboratorio":                            # laboratorio didáctico
        if a["accion"] == "lista":                             # qué etapas hay
            return {"ok": True, "etapas": ETAPAS, "matlab": "control_acg.m (etapa 5)"}   # lista
        f = ETAPAS.get(str(a.get("etapa")))                    # archivo de la etapa
        if not f:                                              # etapa desconocida
            return {"ok": False, "error": "etapa desconocida"} # error
        p = subprocess.run([sys.executable, f], cwd=LAB, capture_output=True, text=True, timeout=120, env={"MPLBACKEND": "Agg", "PATH": "/usr/bin:/bin"})   # corre el script
        return {"ok": p.returncode == 0, "archivo": f, "consola": p.stdout[-4000:], "error": p.stderr[-2000:]}   # consola real
    if nombre == "acg_swe_tres_salas":                         # experimento F2
        dest = Path.home() / "Orion" / "acg" / "evidencia"     # evidencia en la carpeta de la persona
        p = subprocess.run([sys.executable, str(AQUI / "ejemplos" / "tres_salas.py"), str(dest)], capture_output=True, text=True, timeout=900)   # corre
        return json.loads((dest / "tres_salas.json").read_text()) | {"ok": p.returncode == 0, "carpeta": str(dest)}   # resultado medido
    if nombre == "acg_validar":                                # contratos
        cls = {c.__name__: c for c in C.CONTRATOS}.get(a["tipo"])   # busca el contrato
        if not cls:                                            # tipo desconocido
            return {"ok": False, "error": f"tipo desconocido; usa uno de {list(c.__name__ for c in C.CONTRATOS)}"}   # error
        try:                                                   # intenta validar
            return {"ok": True, "mensaje": cls.desde_dict(a["mensaje"]).a_dict()}   # válido
        except (C.ErrorContrato, TypeError) as e:              # inválido
            return {"ok": False, "error": str(e)}              # explica por qué
    if nombre in ("acg_escena", "acg_brazo", "acg_control"):   # F3, F4 y F5 sobre una escena nueva
        e = Escena()                                           # escena de tres salas
        if "x" in a and "y" in a:                              # mover la máquina
            e.mover_maquina(a["x"], a["y"], a.get("yaw"))      # aplica
        if a.get("avanzar_s"):                                 # avanzar el reloj
            e.avanzar(float(a["avanzar_s"]))                   # aplica
        e.seleccionar(a.get("objeto", "taza"), a.get("parche", "taza_lado"), float(a.get("rho", 0.7)), float(a.get("alfa", 60)))   # bloque
        if nombre == "acg_escena":                             # F3
            x = e.exportar()                                   # estado
            return {"ok": True, "zonas": x["zonas"], "objetos": x["objetos"], "anclas": x["anclas"], "seleccion": x["seleccion"], "registro": x["registro"]}   # sin las aristas (son muchas)
        if nombre == "acg_brazo":                              # F4
            from acg import brazo                              # MuJoCo
            r = brazo.aproximar(e); r.pop("traza", None)       # aproximación
            return r                                           # resultado
        from acg import hibrido                                # F5
        L = hibrido.Lazo(e, fisica=a.get("fisica", True), **({"Ki": (0,) * 6} if a.get("sin_integral") else {}))   # lazo
        if a.get("carga_kg"):                                  # carga no modelada
            L.cargar_masa(float(a["carga_kg"]))                # aplica
        L.correr(5.0)                                          # 5 s
        if a.get("empujon"):                                   # perturbación
            L.perturbar(a["empujon"], 0.3); L.correr(2.0)      # empujón y 2 s más
        return {"ok": True, "metricas": L.metricas(), "eventos": L.eventos, "modo_final": L.modo}   # CTRL-01
    if nombre == "acg_studio":                                 # abrir Studio
        subprocess.Popen([str(AQUI / "orion-acg"), "studio"], start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)   # lo lanza aparte
        return {"ok": True, "url": "http://127.0.0.1:7810/"}   # dirección
    raise KeyError(nombre)                                     # herramienta desconocida


def main():                                                    # bucle JSON-RPC por stdio
    for linea in sys.stdin:                                    # cada mensaje es una línea
        try:                                                   # puede venir basura
            m = json.loads(linea)                              # lo interpreta
        except json.JSONDecodeError:                           # no es JSON
            continue                                           # lo ignora
        i, metodo = m.get("id"), m.get("method", "")           # id y método
        if i is None:                                          # notificación: no se responde
            continue                                           # sigue
        if metodo == "initialize":                             # saludo inicial
            r = {"protocolVersion": "2024-11-05", "capabilities": {"tools": {}}, "serverInfo": {"name": "orion-acg", "version": "0.1"},   # datos del servidor
                 "instructions": "ACG (Biblia ACG 0.3): mundo selectivo, MUT, parches y laboratorio. Todo en simulation_only; nunca se activan motores."}   # regla
        elif metodo == "tools/list":                           # lista de herramientas
            r = {"tools": HERRAMIENTAS}                        # las de arriba
        elif metodo == "tools/call":                           # llamada
            p = m.get("params", {})                            # parámetros
            try:                                               # puede fallar
                v = llamar(p.get("name"), p.get("arguments") or {})   # ejecuta
                r = {"content": [{"type": "text", "text": json.dumps(v, ensure_ascii=False)}], "structuredContent": v, "isError": v.get("ok") is False}   # respuesta
            except KeyError:                                   # herramienta desconocida
                print(json.dumps({"jsonrpc": "2.0", "id": i, "error": {"code": -32602, "message": "herramienta desconocida"}}), flush=True); continue   # error JSON-RPC
            except Exception as e:                             # falla de la herramienta
                r = {"content": [{"type": "text", "text": f"error: {e}"}], "isError": True}   # se informa sin botar el servidor
        elif metodo == "ping":                                 # latido
            r = {}                                             # vacío
        else:                                                  # método desconocido
            print(json.dumps({"jsonrpc": "2.0", "id": i, "error": {"code": -32601, "message": "método desconocido"}}), flush=True); continue   # error
        print(json.dumps({"jsonrpc": "2.0", "id": i, "result": r}, ensure_ascii=False), flush=True)   # responde


if __name__ == "__main__":                                     # al correrlo directo
    main()                                                     # arranca
