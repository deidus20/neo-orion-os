#!/usr/bin/env python3
"""Laboratorio de simulación de Neo Orión como servidor MCP (stdio, sin dependencias externas para el protocolo).

Herramientas: motores, simular (siempre pregunta el motor), comparar, modelo nuevo, plantas virtuales Modbus para PLC
(cinta, estanque, brazo) y ayuda de PLC (OpenPLC nativo, Siemens en máquina virtual).
"""
import json, os, signal, subprocess, sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import motores, plantas  # noqa: E402

MODELOS = motores.SALIDA / "modelos"

HERRAMIENTAS = [
    {"name": "lab_motores", "description": "Qué motores de simulación hay en este equipo: MATLAB, Simulink (con la licencia de la persona), Octave, Scilab/Xcos, Python (python-control) y bdsim (bloques tipo Simulink).",
     "inputSchema": {"type": "object", "properties": {}}},
    {"name": "lab_simular", "description": "Simula un modelo: un sistema neutro .json (planta + PID + entrada, se traduce a cualquier motor) o un archivo propio (.m, .slx, .sce, .zcos, .py). REGLA: SIEMPRE se pregunta a la persona con qué motor; si no viene «motor», devuelve la pregunta con las opciones y NO simula. No elijas el motor por tu cuenta ni reutilices el de la vez anterior.",
     "inputSchema": {"type": "object", "properties": {"modelo": {"type": "string"}, "motor": {"type": "string", "enum": list(motores.NOMBRES)}}, "required": ["modelo"]}},
    {"name": "lab_comparar", "description": "Compara los resultados de un mismo modelo en distintos motores (sobrepaso, tiempos, error), para ver si MATLAB y lo libre coinciden.",
     "inputSchema": {"type": "object", "properties": {"nombre": {"type": "string"}}, "required": ["nombre"]}},
    {"name": "lab_modelo_nuevo", "description": "Crea un modelo neutro de lazo de control: planta como función de transferencia (num, den), PID (kp, ki, kd), escalón y tiempo. Queda en ~/Orion/lab/modelos/<nombre>.json.",
     "inputSchema": {"type": "object", "properties": {"nombre": {"type": "string"}, "num": {"type": "array", "items": {"type": "number"}}, "den": {"type": "array", "items": {"type": "number"}},
                     "kp": {"type": "number"}, "ki": {"type": "number"}, "kd": {"type": "number"}, "escalon": {"type": "number"}, "tiempo": {"type": "number"}}, "required": ["nombre", "num", "den"]}},
    {"name": "lab_planta", "description": "Plantas virtuales para programar un PLC sin máquina: cinta (transportadora con empujador), estanque (nivel con bomba y válvula) y brazo (3 ejes con pinza). Cada una es un esclavo Modbus TCP. accion: lista | mapa | iniciar | detener | estado.",
     "inputSchema": {"type": "object", "properties": {"accion": {"type": "string", "enum": ["lista", "mapa", "iniciar", "detener", "estado"]}, "planta": {"type": "string", "enum": list(plantas.MAPAS)}, "puerto": {"type": "integer"}}, "required": ["accion"]}},
    {"name": "lab_plc", "description": "Ayuda para el PLC contra la planta virtual. accion: openplc (cómo instalar OpenPLC y cargar el programa de ejemplo de la planta) | siemens (TIA Portal + PLCSIM Advanced en una máquina virtual Windows, conectado por Modbus TCP) | ejemplo (programa ST de la planta).",
     "inputSchema": {"type": "object", "properties": {"accion": {"type": "string", "enum": ["openplc", "siemens", "ejemplo"]}, "planta": {"type": "string", "enum": list(plantas.MAPAS)}}, "required": ["accion"]}},
    {"name": "lab_control", "description": "Control automático con el método de la Biblia «Bajo Control» de Davis. accion: camino (Kcr y Pcr con margin, tabla Ziegler-Nichols P/PI/PID con Mp, ts y ess, y saturación sin/con anti-windup) | identificar (K, τ, θ de un CSV de escalón con la regla del 63,2 %) | sintonia (sintonía libre parecida a pidtune). Bloques Ga, Gp, H como [K, tau] de K/(τs+1).",
     "inputSchema": {"type": "object", "properties": {"accion": {"type": "string", "enum": ["camino", "identificar", "sintonia"]},
                     "ga": {"type": "array", "items": {"type": "number"}}, "gp": {"type": "array", "items": {"type": "number"}}, "h": {"type": "array", "items": {"type": "number"}},
                     "pmax": {"type": "number"}, "salto": {"type": "number"}, "csv": {"type": "string"}, "du": {"type": "number"}}, "required": ["accion"]}},
    {"name": "lab_proyecto", "description": "Crea un proyecto de control listo para PyCharm en ~/Orion/lab/proyectos/<nombre>: config.py, mi_pid.py, simulacion.py (experimentos A–E), estanque_iot.py y controlador_iot.py (MQTT), scripts .m de las etapas y ganancias.json. Todo el código lleva un comentario por línea.",
     "inputSchema": {"type": "object", "properties": {"nombre": {"type": "string"}, "abrir": {"type": "boolean"}, "ga": {"type": "array", "items": {"type": "number"}}, "gp": {"type": "array", "items": {"type": "number"}},
                     "h": {"type": "array", "items": {"type": "number"}}, "pmax": {"type": "number"}, "salto": {"type": "number"}, "unidad": {"type": "string"}}, "required": ["nombre"]}},
    {"name": "lab_modelos", "description": "Robots de referencia de MuJoCo Menagerie (Unitree Go1, Go2, A1, G1, H1, Z1; Spot; Panda) y el «estándar Unitree» que deben cumplir los robots propios: piezas separadas, carcasa + choque, masas reales, articulaciones completas, motor por articulación, sensores, escena aparte, licencia. accion: lista | bajar | abrir (visor MuJoCo) | ficha (piezas, motores, masas, sensores) | revisar (robot propio contra el estándar).",
     "inputSchema": {"type": "object", "properties": {"accion": {"type": "string", "enum": ["lista", "bajar", "abrir", "ficha", "revisar"]}, "robot": {"type": "string"}, "ids": {"type": "array", "items": {"type": "string"}}}, "required": ["accion"]}},
]


def _pidf(n):
    return plantas.ESTADO / f"{n}.pid"


def planta(a):
    acc, n = a.get("accion", "lista"), a.get("planta", "cinta")
    if acc == "lista":
        return {"ok": True, "plantas": {k: v["descripcion"] for k, v in plantas.MAPAS.items()}}
    if n not in plantas.MAPAS:
        return {"ok": False, "error": f"planta desconocida: {n}"}
    if acc == "mapa":
        return {"ok": True, "mapa": plantas.mapa_texto(n)}
    if acc == "iniciar":
        puerto = int(a.get("puerto") or 5020)
        plantas.ESTADO.mkdir(parents=True, exist_ok=True)
        p = subprocess.Popen([sys.executable, str(AQUI / "plantas.py"), n, str(puerto)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        _pidf(n).write_text(str(p.pid))
        return {"ok": True, "planta": n, "puerto": puerto, "pid": p.pid, "mapa": plantas.mapa_texto(n),
                "conectar": f"Modbus TCP en este equipo, puerto {puerto} (desde una máquina virtual: la IP del anfitrión, p. ej. 192.168.122.1)"}
    if acc == "detener":
        try:
            os.killpg(int(_pidf(n).read_text()), signal.SIGTERM)
        except (OSError, ValueError):
            pass
        _pidf(n).unlink(missing_ok=True)
        return {"ok": True, "planta": n, "detenida": True}
    f = plantas.ESTADO / f"{n}.json"
    return json.loads(f.read_text()) if f.exists() else {"ok": False, "error": f"la planta {n} no está corriendo"}


def plc(a):
    n = a.get("planta", "cinta")
    if a["accion"] == "ejemplo":
        f = AQUI / "plc" / f"{n}.st"
        return {"ok": f.exists(), "archivo": str(f), "programa": f.read_text() if f.exists() else ""}
    f = AQUI / "plc" / ("openplc.md" if a["accion"] == "openplc" else "siemens.md")
    return {"ok": True, "guia": f.read_text(), "mapa": plantas.mapa_texto(n)}


def modelo_nuevo(a):
    MODELOS.mkdir(parents=True, exist_ok=True)
    nombre = "".join(c if c.isalnum() or c in "-_" else "_" for c in a["nombre"])[:40] or "modelo"
    s = {"nombre": nombre, "planta": {"num": a["num"], "den": a["den"]},
         "control": {"tipo": "PID", "kp": a.get("kp", 1), "ki": a.get("ki", 0), "kd": a.get("kd", 0)},
         "entrada": {"tipo": "escalon", "valor": a.get("escalon", 1)}, "tiempo": a.get("tiempo", 10)}
    f = MODELOS / f"{nombre}.json"
    f.write_text(json.dumps(s, ensure_ascii=False, indent=1))
    return {"ok": True, "modelo": str(f), **motores.pregunta(str(f))}


def llamar(nombre, a):
    if nombre == "lab_motores":
        return {"ok": True, "motores": motores.disponibles()}
    if nombre == "lab_simular":
        return motores.simular(a["modelo"], a.get("motor"))
    if nombre == "lab_comparar":
        return motores.comparar(a["nombre"])
    if nombre == "lab_modelo_nuevo":
        return modelo_nuevo(a)
    if nombre == "lab_planta":
        return planta(a)
    if nombre == "lab_plc":
        return plc(a)
    if nombre == "lab_control":
        import bajo_control as b
        if a["accion"] == "identificar":
            return {"ok": True, **b.identificar(a["csv"], float(a["du"]))}
        bl = [b.tf([v[0]], [v[1], 1]) for v in (a.get("ga", [1, 0.5]), a.get("gp", [1.6, 7]), a.get("h", [1, 1.5]))]
        if a["accion"] == "sintonia":
            return {"ok": True, **b.sintonia_libre(*bl)}
        return {"ok": True, **b.camino(*bl, float(a.get("salto", 10)), a.get("pmax"))}
    if nombre == "lab_proyecto":
        import proyecto
        bl = {k + s: v for k in ("ga", "gp", "h") if a.get(k) for s, v in zip(("_k", "_tau"), a[k])}
        return proyecto.crear(a["nombre"], bool(a.get("abrir")), pmax=a.get("pmax"), salto=a.get("salto"), unidad=a.get("unidad"), **bl)
    if nombre == "lab_modelos":
        import modelos
        acc = a["accion"]
        if acc == "lista":
            return {"ok": True, "modelos": modelos.lista(), "estandar": [{"punto": p, "que_pide": q} for p, q in modelos.ESTANDAR]}
        if acc == "bajar":
            return {"ok": True, "modelos": modelos.bajar(a.get("ids") or ("go1", "go2", "g1", "h1", "z1"))}
        r = getattr(modelos, acc)(a.get("robot", "go1"))
        return r if "ok" in r else {"ok": True, **r}
    raise KeyError(nombre)


def main():
    for linea in sys.stdin:
        try:
            m = json.loads(linea)
        except json.JSONDecodeError:
            continue
        i, metodo = m.get("id"), m.get("method", "")
        if i is None:
            continue
        if metodo == "initialize":
            r = {"protocolVersion": "2024-11-05", "capabilities": {"tools": {}}, "serverInfo": {"name": "orion-lab", "version": "1.0"},
                 "instructions": "Laboratorio de simulación. Antes de simular pregunta SIEMPRE a la persona con qué motor (lab_simular sin motor devuelve las opciones)."}
        elif metodo == "tools/list":
            r = {"tools": HERRAMIENTAS}
        elif metodo == "tools/call":
            p = m.get("params", {})
            try:
                v = llamar(p.get("name"), p.get("arguments") or {})
                r = {"content": [{"type": "text", "text": json.dumps(v, ensure_ascii=False)}], "structuredContent": v, "isError": v.get("ok") is False}
            except KeyError:
                print(json.dumps({"jsonrpc": "2.0", "id": i, "error": {"code": -32602, "message": "herramienta desconocida"}}), flush=True)
                continue
            except Exception as e:  # la herramienta falló: se informa sin botar el servidor
                r = {"content": [{"type": "text", "text": f"error: {e}"}], "isError": True}
        elif metodo == "ping":
            r = {}
        else:
            print(json.dumps({"jsonrpc": "2.0", "id": i, "error": {"code": -32601, "message": "método desconocido"}}), flush=True)
            continue
        print(json.dumps({"jsonrpc": "2.0", "id": i, "result": r}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
