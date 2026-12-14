"""studio.py — ACG Studio (capítulo 22): servidor local que expone el MISMO estado de ACG a la interfaz 3D. Solo simulación."""   # qué es

# Preparar las herramientas

import ast                                                     # leer ecuaciones como árbol (para evaluarlas sin ejecutar código arbitrario)
import csv                                                     # guardar señales como CSV
import json                                                    # mensajes JSON
import math                                                    # funciones matemáticas para el editor
import os                                                      # leer /proc (CPU y RAM del proceso)
import threading                                               # el reloj de la simulación corre aparte
import time                                                    # tiempo real
import traceback                                               # texto de un error para el registro
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler   # servidor HTTP de la biblioteca estándar
from pathlib import Path                                       # rutas

import base64                                                  # fotos de la cámara virtual como texto para la página
import numpy as np                                             # vectores
if not os.environ.get("DISPLAY"):                              # sin pantalla (servidor o SSH)
    os.environ.setdefault("MUJOCO_GL", "egl")                  # la cámara virtual de F7 dibuja con EGL
import mujoco                                                  # para leer la pose del brazo

from .escena import Escena                                     # F3
from . import brazo, hibrido                                   # F4 y F5

AQUI = Path(__file__).resolve().parents[1]                     # carpeta del módulo ACG
PAGINA = AQUI / "studio" / "index.html"                        # la interfaz
THREE = [Path("/usr/share/orion/hud/lib/three.min.js"), AQUI.parents[2] / "hud" / "lib" / "three.min.js"]   # three.js (ISO o repo)
EVIDENCIA = Path.home() / "Orion" / "acg" / "evidencia"        # carpeta de evidencias de la persona
EVIDENCIA_REPO = AQUI.parents[2] / "docs" / "acg" / "evidencia"   # evidencias medidas que acompañan al repositorio (F6–F8)


# Editor de ecuaciones: solo números, variables y funciones matemáticas conocidas

PERMITIDAS = {k: getattr(np, k) for k in ("sin", "cos", "tan", "exp", "log", "sqrt", "abs", "arctan2", "minimum", "maximum", "sign", "tanh")}   # funciones aceptadas
PERMITIDAS.update({"pi": math.pi, "e": math.e})                # constantes aceptadas
NODOS = (ast.Expression, ast.BinOp, ast.UnaryOp, ast.Call, ast.Name, ast.Load, ast.Constant, ast.Add, ast.Sub, ast.Mult, ast.Div,   # piezas de árbol permitidas
         ast.Pow, ast.USub, ast.UAdd, ast.Mod)                 # (no hay atributos, índices, lambda ni importaciones)


def evaluar(expr, variables):                                  # evalúa «expr» con variables numéricas (vectores numpy)
    arbol = ast.parse(expr.replace("^", "**"), mode="eval")    # convierte el texto en árbol (^ se acepta como potencia, igual que MATLAB)
    for nodo in ast.walk(arbol):                               # revisa cada pieza
        if not isinstance(nodo, NODOS):                        # algo no permitido
            raise ValueError(f"no permitido en una ecuación: {type(nodo).__name__}")   # se rechaza
        if isinstance(nodo, ast.Name) and nodo.id not in PERMITIDAS and nodo.id not in variables:   # nombre desconocido
            raise ValueError(f"nombre desconocido: {nodo.id}")  # se rechaza
    return eval(compile(arbol, "<ecuacion>", "eval"), {"__builtins__": {}}, {**PERMITIDAS, **variables})   # evalúa sin funciones internas de Python


class Estado:                                                  # todo lo que vive en Studio (una sola instancia)
    def __init__(self):                                        # arma la escena y el lazo
        self.cerrojo = threading.RLock()                       # un solo hilo modifica a la vez
        self.escena = Escena()                                 # F3
        self.escena.seleccionar("taza", "taza_lado", 0.7, 60)  # bloque de ejemplo de la Biblia (ρ = 0,7, α = 60°)
        self.lazo = None                                       # F5 (se crea al iniciar)
        self.f5_corriendo = False                              # si el lazo avanza solo
        self.reloj_corriendo = True                            # si el reloj del SWE avanza solo
        self.velocidad = 1.0                                   # 1 = tiempo real
        self.f4 = None                                         # último resultado de F4
        self.log = []                                          # registro de errores y evidencias
        self.cpu = (time.process_time(), time.time(), 0.0)     # para calcular % de CPU
        self.redes = None                                      # F6: redes cargadas (política M1 y conjunto residual M2), se cargan al primer uso
        self.cal = None                                        # F7: calibración de la cámara virtual (se calcula al primer uso)
        self.f7 = None                                         # F7: última percepción (números, sin imagen)
        self.f8 = None                                         # F8: última imaginación
        self.anotar("info", "ACG Studio iniciado en modo simulation_only")   # primera línea

    def anotar(self, tipo, texto):                             # agrega una línea al registro
        self.log.append({"t": time.strftime("%H:%M:%S"), "tipo": tipo, "texto": texto})   # hora, tipo y texto
        self.log = self.log[-300:]                             # se guardan las últimas 300

    def recursos(self):                                        # CPU (%) y RAM (MB) de este proceso, medidos
        c0, t0, ult = self.cpu                                 # medición anterior
        c1, t1 = time.process_time(), time.time()              # ahora
        pct = 100 * (c1 - c0) / (t1 - t0) if t1 - t0 > 0.5 else ult   # % de un núcleo desde la última vez
        if t1 - t0 > 0.5:                                      # actualiza cada medio segundo
            self.cpu = (c1, t1, pct)                           # guarda
        rss = 0.0                                              # memoria residente (MB)
        try:                                                   # Linux: /proc/self/status
            for l in open("/proc/self/status"):                # cada línea
                if l.startswith("VmRSS:"):                     # memoria residente
                    rss = int(l.split()[1]) / 1024             # kB → MB
        except OSError:                                        # otro sistema
            pass                                               # queda en 0
        return {"cpu_pct": round(pct, 1), "ram_mb": round(rss, 1), "hilos": threading.active_count()}   # medidos, no estimados

    def brazo_pose(self):                                      # geometrías del brazo para dibujar (del lazo F5 o de F4)
        if self.lazo is not None:                              # hay lazo: estado dinámico real
            m, d = self.lazo.m, self.lazo.d                    # modelo y datos de MuJoCo
        else:                                                  # sin lazo: pose de reposo
            m, d = brazo.cargar(self.escena)                   # modelo nuevo
            brazo.poner(m, d, brazo.HOME)                      # reposo
        piezas = []                                            # resultado
        for g in range(m.ngeom):                               # cada geometría
            nombre = mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_GEOM, g) or ""   # su nombre
            if m.geom_bodyid[g] == 0 or nombre == "columna":   # el mundo y la columna ya se dibujan aparte
                continue                                       # se salta
            piezas.append({"tipo": int(m.geom_type[g]), "tam": m.geom_size[g].round(4).tolist(),   # tipo y tamaño
                           "pos": d.geom_xpos[g].round(4).tolist(), "rot": d.geom_xmat[g].round(5).tolist(), "nombre": nombre})   # pose
        return piezas                                          # lista de piezas

    def senales(self, desde=0.0, max_puntos=600):              # muestras del lazo para el osciloscopio
        if self.lazo is None:                                  # sin lazo
            return []                                          # nada
        R = [x for x in self.lazo.registro if x["t"] > desde]  # muestras nuevas
        paso = max(1, len(R) // max_puntos)                    # diezmado para no saturar la interfaz
        return R[::paso]                                       # muestras

    def accion(self, a):                                       # ejecuta una orden de la interfaz
        e, nombre = self.escena, a.get("accion")               # escena y acción
        if nombre == "mover_maquina":                          # mover la máquina (m, grados)
            e.mover_maquina(a["x"], a["y"], a.get("yaw"))      # aplica
        elif nombre == "mover_objeto":                         # mover un objeto (m)
            e.mover_objeto(a["id"], a["x"], a["y"], a.get("z"))   # aplica
        elif nombre == "avanzar":                              # avanzar el reloj virtual (s)
            e.avanzar(float(a.get("dt", 10)))                  # aplica
        elif nombre == "reloj":                                # pausar o reanudar el reloj
            self.reloj_corriendo = bool(a.get("corriendo"))    # aplica
            self.velocidad = float(a.get("velocidad", self.velocidad))   # velocidad del reloj
        elif nombre == "seleccionar":                          # elegir bloque y coordenada radial
            return e.seleccionar(a["objeto"], a["parche"], float(a["rho"]), float(a["alfa"]))   # punto, normal, curvatura, MUT
        elif nombre == "observar":                             # la cámara «ve» un objeto en una posición
            e.mundo.observar({a["id"]: a["pos"]})              # SWE-02: compara memoria y observación
        elif nombre == "evento_programar":                     # nueva ancla temporal
            e.mundo.eventos.programar(a["id"], "expected_completion", {"duracion_s": float(a["duracion_s"])}, float(a["duracion_s"]), float(a["duracion_s"]) * 1.5, a.get("zona", ""), a["objeto"])   # programa
        elif nombre == "evento_verificar":                     # observación directa del evento
            e.mundo.eventos.verificar(a["id"], bool(a.get("ok", True)))   # verificado o fallido
        elif nombre == "evento_cancelar":                      # anular
            e.mundo.eventos.cancelar(a["id"])                  # cancelado
        elif nombre == "f4":                                   # F4: aproximación con servos de posición
            self.f4 = brazo.aproximar(e)                       # IK + trayectoria + simulación
            self.f4.pop("traza", None)                         # la traza larga no se manda
            self.anotar("evidencia" if self.f4.get("ok") else "error", f"F4: {json.dumps({k: self.f4.get(k) for k in ('ok', 'error', 'error_final_m', 'angulo_final_grados', 'holgura_m')})}")   # registro
            return self.f4                                     # resultado
        elif nombre == "f5_iniciar":                           # F5: nuevo lazo con las ganancias pedidas
            g = a.get("ganancias") or {}                       # ganancias opcionales
            self.lazo = hibrido.Lazo(e, Kp=g.get("Kp", (400, 600, 400, 60, 60, 20)), Ki=g.get("Ki", (300, 400, 300, 40, 40, 10)),   # Kp y Ki por eje
                                     Kd=g.get("Kd", (40, 60, 40, 4, 4, 1)), fisica=bool(a.get("fisica", True)), ruido_rad=float(a.get("ruido_rad", 0)))   # Kd, física y ruido
            self.f5_corriendo = True                           # empieza a correr
            self.anotar("info", "F5: lazo iniciado")           # registro
        elif nombre == "f5_pausa":                             # pausar o seguir el lazo
            self.f5_corriendo = bool(a.get("corriendo"))       # aplica
        elif nombre == "f5_ganancias" and self.lazo:           # cambiar ganancias en caliente (sin reiniciar integrales)
            for i, c in enumerate(self.lazo.pids):             # cada eje
                c.Kp, c.Ki, c.Kd = float(a["Kp"][i]), float(a["Ki"][i]), float(a["Kd"][i])   # nuevas ganancias
            self.anotar("info", f"F5: ganancias Kp={a['Kp']} Ki={a['Ki']} Kd={a['Kd']}")   # registro
        elif nombre == "f5_perturbar" and self.lazo:           # empujón (N) por un tiempo (s)
            self.lazo.perturbar(a.get("fuerza", (0, 25, 0)), float(a.get("duracion_s", 0.3)))   # aplica
        elif nombre == "f5_carga" and self.lazo:               # carga en la herramienta (kg)
            self.lazo.cargar_masa(float(a.get("kg", 1.0)))     # aplica
        elif nombre == "f5_modo" and self.lazo:                # pedir un modo del supervisor
            return {"aceptado": self.lazo.pedir_modo(a["modo"]), "modo": self.lazo.modo}   # M1/M2 se rechazan (F6)
        elif nombre == "f6_iniciar":                           # F6: lazo inteligente (PID + física + red residual o política, con Scheduler y supervisor)
            from . import inteligencia, neuronal                # se importan solo si se usan (PyTorch no hace falta: las redes corren en NumPy)
            if self.redes is None:                             # primera vez
                self.redes = {"m1": neuronal.RedNumpy.cargar("politica_m1"), "m2": neuronal.Conjunto.cargar("residual")}   # redes entrenadas (modelos/redes)
            self.lazo = inteligencia.LazoInteligente(e, red_m1=self.redes["m1"], conjunto_m2=self.redes["m2"], planificar=bool(a.get("planificar", True)),   # redes y Scheduler
                                                     carga_kg=float(a.get("carga_kg", 0)), amortiguacion_x=float(a.get("amortiguacion_x", 1)))   # dominio que el modelo nominal no conoce
            modo = a.get("modo", "M0")                         # modo pedido
            if modo != "M0":                                   # M1 o M2
                self.lazo.pedir_modo(modo)                     # lo pide al supervisor
            self.f5_corriendo = True                           # empieza a correr (mismo reloj que F5)
            self.anotar("info", f"F6: lazo {modo} · Scheduler {'sí' if a.get('planificar', True) else 'no'} · carga {a.get('carga_kg', 0)} kg · amortiguación ×{a.get('amortiguacion_x', 1)}")   # registro
        elif nombre == "f7_foto":                              # F7: foto de la cámara virtual → percepción → (opcional) aplicar a la escena
            from . import camara_virtual, percepcion           # cámara (MuJoCo) y percepción (solo imagen)
            cam = camara_virtual.CamaraVirtual(e)              # cámara en la cabeza de la máquina, mirando la mesa
            if self.cal is None:                               # primera vez: calibrar con el ajedrez, como una webcam
                self.cal = percepcion.calibrar(cam.fotos_calibracion(int(a.get("vistas", 20))))   # K y distorsión
                self.anotar("evidencia", f"F7: calibración con {self.cal['vistas']} vistas · reproyección {self.cal['rms_px']:.3f} px")   # registro
            img = cam.foto(ruido=float(a.get("ruido", 2.0)), semilla=int(time.time()) % 1000)   # foto con ruido de sensor
            m0 = e.poses["mesa"]["pos"]                        # centro de la mesa (m): los marcadores se pegaron en lugares conocidos
            mapa = {i: (m0[0] + cx, m0[1] + cy, m0[2] + 0.001) for i, (cx, cy) in camara_virtual.MAPA.items()}   # mapa de marcadores (m)
            res = percepcion.percibir(img, self.cal, mapa, camara_virtual.MARCA_M, m0[2])   # entra solo la imagen
            V = cam.verdad()                                   # verdad: solo para mostrar el error, nunca para planificar
            err = {"camara_mm": round(1000 * float(np.linalg.norm(res["pose"]["centro_w"] - V["cam_pos"])), 1), "marcadores": res["pose"]["marcadores"]}   # pose de cámara
            if res["taza"]:                                    # taza vista
                err.update(taza_mm=round(1000 * float(np.linalg.norm(np.array(res["taza"]["centro_base"]) - V["taza_centro_base"])), 1), taza_R_mm=round(1000 * (res["taza"]["R"] - V["taza_R"]), 1))   # centro y radio
            if res["pelota"]:                                  # pelota vista
                err.update(pelota_mm=round(1000 * float(np.linalg.norm(np.array(res["pelota"]["centro"]) - V["pelota_centro"])), 1))   # centro
            if a.get("aplicar"):                               # la persona pide que la escena crea lo que vio la cámara
                e.aplicar_percepcion(res)                      # SWE: observado / estimado / recordado
            mallas = e.exportar()["mallas"]                    # geometría creída con su procedencia
            ok, jpg = cv2_codificar(percepcion.superponer(img, mallas, res, self.cal))   # foto anotada
            self.f7 = {"error": err, "aplicada": bool(a.get("aplicar")), "taza": res["taza"], "pelota": res["pelota"], "calibracion": {"vistas": self.cal["vistas"], "rms_px": round(self.cal["rms_px"], 3), "fx": round(float(self.cal["K"][0, 0]), 1), "fx_real": round(float(V["K"][0][0]), 1)}}   # resumen
            self.anotar("evidencia", f"F7: {json.dumps(err)}")  # registro
            return {**json.loads(json.dumps(self.f7, default=lambda o: np.asarray(o).round(4).tolist())), "imagen": "data:image/jpeg;base64," + base64.b64encode(jpg).decode()}   # números + foto
        elif nombre == "f8_imaginar":                          # F8: imaginar → simular → registrar como candidata
            from . import imaginacion                          # imaginación
            reg, res = imaginacion.imaginar(e, a["tarea"], n=int(a.get("n", 6)), ident=a.get("id") or None)   # ciclo completo (escribe solo en experiencias/candidatas)
            archivos = imaginacion.storyboard(e, reg, res, EVIDENCIA / "f8") if res else []   # guion visual en la carpeta de la persona
            svgs = [Path(f).read_text() for f in archivos if f.endswith(".svg")]   # vistas superiores para la página
            self.f8 = {k: reg[k] for k in ("id", "estado", "novedad", "elegido", "candidatos")}   # resumen
            self.f8["fundamental_intacta"] = imaginacion.verificar_fundamental()   # comprobación del manifiesto
            self.anotar("evidencia", f"F8: {reg['id']} → {reg['estado']} ({sum(c['viable'] for c in reg['candidatos'])}/{len(reg['candidatos'])} viables)")   # registro
            return json.loads(json.dumps({**self.f8, "svgs": svgs}, default=str))   # resultado
        elif nombre == "ecuacion":                             # editor de funciones y ecuaciones
            t = np.linspace(float(a.get("desde", 0)), float(a.get("hasta", 10)), int(a.get("puntos", 200)))   # variable independiente
            vars_ = {"t": t, "x": t}                           # t y x valen lo mismo (el eje horizontal)
            vars_.update({k: float(v) for k, v in (a.get("variables") or {}).items()})   # constantes del usuario (Kp, tau…)
            y = np.broadcast_to(np.asarray(evaluar(a["expr"], vars_), float), t.shape)   # evalúa en todos los puntos
            return {"t": t.round(5).tolist(), "y": np.round(y, 6).tolist()}   # curva para graficar
        elif nombre == "evidencia":                            # guardar evidencia real en disco
            return self.guardar_evidencia()                    # carpeta con archivos
        else:                                                  # acción desconocida o sin lazo
            raise ValueError(f"acción no disponible: {nombre}")   # error explicado
        return {"ok": True}                                    # respuesta simple

    def guardar_evidencia(self):                               # escena, señales y métricas a ~/Orion/acg/evidencia/studio-<fecha>
        dest = EVIDENCIA / time.strftime("studio-%Y%m%d-%H%M%S")   # carpeta nueva
        dest.mkdir(parents=True, exist_ok=True)                # la crea
        (dest / "escena.json").write_text(json.dumps(self.escena.exportar(), ensure_ascii=False))   # estado del mundo
        if self.lazo:                                          # hay lazo
            with open(dest / "senales.csv", "w", newline="") as f:   # tres señales
                w = csv.writer(f); w.writerow(["t_s", "rx", "ry", "rz", "px", "py", "pz", "yx", "yy", "yz", "e_seg_m", "modo"])   # cabecera
                for x in self.lazo.registro:                   # cada muestra
                    w.writerow([x["t"], *x["r"], *x["p"], *x["y"], x["e_seg"], x["modo"]])   # fila
            (dest / "metricas.json").write_text(json.dumps({"metricas": self.lazo.metricas(), "eventos": self.lazo.eventos}, ensure_ascii=False, indent=1))   # CTRL-01
        if self.f4:                                            # hay resultado F4
            (dest / "f4.json").write_text(json.dumps(self.f4, ensure_ascii=False, indent=1))   # F4
        (dest / "registro.json").write_text(json.dumps(self.log, ensure_ascii=False, indent=1))   # registro
        self.anotar("evidencia", f"guardada en {dest}")        # anota
        return {"ok": True, "carpeta": str(dest)}              # dónde quedó

    def bucle(self):                                           # hilo: el reloj del SWE y el lazo F5 avanzan en tiempo real
        ultimo = time.time()                                   # última vuelta
        while True:                                            # para siempre
            time.sleep(0.05)                                   # 20 vueltas por segundo
            ahora = time.time(); dt = (ahora - ultimo) * self.velocidad; ultimo = ahora   # tiempo transcurrido (s)
            with self.cerrojo:                                 # un hilo a la vez
                try:                                           # nada debe botar el hilo
                    if self.reloj_corriendo:                   # reloj del SWE
                        self.escena.avanzar(dt)                # avanza eventos y niveles
                    if self.lazo is not None and self.f5_corriendo:   # lazo F5
                        for _ in range(max(1, int(dt / self.lazo.dt))):   # pasos de 2 ms que caben
                            self.lazo.paso()                   # un paso
                except Exception as ex:                        # cualquier falla
                    self.anotar("error", f"{ex}")              # se registra
                    self.f5_corriendo = False                  # se detiene el lazo


def cv2_codificar(img_rgb):                                    # RGB → JPEG (bytes) para mandarlo a la página
    import cv2                                                 # OpenCV (solo para F7)
    ok, buf = cv2.imencode(".jpg", cv2.cvtColor(img_rgb, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 85])   # comprime
    return ok, buf.tobytes()                                   # bytes


def leer_evidencia(nombre):                                    # JSON de evidencia del repositorio, o None si aún no se generó
    f = EVIDENCIA_REPO / nombre                                # ruta
    return json.loads(f.read_text()) if f.exists() else None   # contenido


ESTADO = None                                                  # instancia única (se crea al servir)


class Manejador(BaseHTTPRequestHandler):                       # responde a la interfaz
    def log_message(self, *a):                                 # sin ruido en la consola
        pass                                                   # nada

    def _enviar(self, cuerpo, tipo="application/json", codigo=200):   # respuesta HTTP
        datos = cuerpo if isinstance(cuerpo, bytes) else json.dumps(cuerpo, ensure_ascii=False, default=lambda o: np.asarray(o).tolist()).encode()   # a bytes (los números de NumPy se convierten)
        self.send_response(codigo)                             # código
        self.send_header("Content-Type", tipo + ("; charset=utf-8" if "json" in tipo or "html" in tipo else ""))   # tipo
        self.send_header("Content-Length", str(len(datos)))    # largo
        self.end_headers()                                     # fin de cabeceras
        self.wfile.write(datos)                                # cuerpo

    def do_GET(self):                                          # lecturas
        ruta, _, q = self.path.partition("?")                  # ruta y consulta
        with ESTADO.cerrojo:                                   # estado consistente
            if ruta in ("/", "/index.html"):                   # la interfaz
                return self._enviar(PAGINA.read_bytes(), "text/html")   # HTML
            if ruta == "/lib/three.min.js":                    # three.js
                f = next((p for p in THREE if p.exists()), None)   # dónde está
                return self._enviar(f.read_bytes(), "text/javascript") if f else self._enviar({"error": "sin three.js"}, codigo=404)   # JS
            if ruta == "/api/estado":                          # todo el estado
                x = ESTADO.escena.exportar()                   # F3
                x["recursos"] = ESTADO.recursos()              # CPU y RAM medidos
                x["log"] = ESTADO.log[-80:]                    # registro
                x["f4"] = ESTADO.f4                            # último F4
                x["reloj"] = {"corriendo": ESTADO.reloj_corriendo, "velocidad": ESTADO.velocidad}   # reloj
                if ESTADO.lazo:                                # F5
                    L = ESTADO.lazo                            # atajo
                    x["f5"] = {"modo": L.modo, "modos": hibrido.MODOS, "corriendo": ESTADO.f5_corriendo, "eventos": L.eventos[-20:],   # supervisor
                               "metricas": L.metricas() if L.registro else None, "t": round(L.d.time, 3),   # métricas CTRL-01
                               "Kp": [c.Kp for c in L.pids], "Ki": [c.Ki for c in L.pids], "Kd": [c.Kd for c in L.pids]}   # ganancias actuales
                    if hasattr(L, "alfa"):                     # es un lazo F6
                        u = L.registro[-1] if L.registro else {}   # última muestra
                        x["f6"] = {"modo_base": L.modo_base, "alfa": u.get("alfa"), "beta": u.get("beta"), "necesidad": u.get("necesidad"), "duda": u.get("duda"),   # autoridad y Scheduler
                                   "f_contacto": u.get("f_contacto"), "red_pct": round(100 * sum(1 for r in L.registro if r["red"]) / max(1, len(L.registro)), 1),   # uso de la red (%)
                                   "recursos": L.recursos(), "m4": L.m4}   # CPU, latencia, energía y parada física
                x["f7"] = ESTADO.f7                            # última percepción
                x["f8"] = ESTADO.f8                            # última imaginación
                return self._enviar(x)                         # JSON
            if ruta == "/api/brazo":                           # pose del brazo
                return self._enviar(ESTADO.brazo_pose())       # piezas
            if ruta == "/api/senales":                         # osciloscopio
                desde = float(q.split("=")[1]) if q.startswith("desde=") else 0.0   # desde qué tiempo
                return self._enviar(ESTADO.senales(desde))     # muestras
            if ruta == "/api/f6":                              # evidencia F6 medida (entrenamiento y comparación)
                return self._enviar({"entrenamiento": leer_evidencia("f6_entrenamiento.json"), "comparacion": leer_evidencia("f6_comparacion.json")})   # JSON
            if ruta == "/api/f7":                              # evidencia F7 medida (6 configuraciones)
                return self._enviar({"percepcion": leer_evidencia("f7_percepcion.json")})   # JSON
            if ruta == "/api/biblioteca":                      # F8: habilidades fundamentales y experiencias candidatas
                from . import imaginacion                      # imaginación
                return self._enviar({"habilidades": imaginacion.habilidades(), "fundamental_intacta": imaginacion.verificar_fundamental()})   # JSON
            if ruta == "/api/fases":                           # seguimiento F0–F13
                return self._enviar(json.loads((AQUI / "fases.json").read_text()))   # fases
        return self._enviar({"error": "no existe"}, codigo=404)   # otra ruta

    def do_POST(self):                                         # órdenes
        largo = int(self.headers.get("Content-Length", 0))     # tamaño del cuerpo
        a = json.loads(self.rfile.read(largo) or b"{}")        # orden en JSON
        with ESTADO.cerrojo:                                   # un hilo a la vez
            try:                                               # puede fallar
                return self._enviar(ESTADO.accion(a) or {"ok": True})   # ejecuta y responde
            except Exception as ex:                            # error de la orden
                ESTADO.anotar("error", f"{a.get('accion')}: {ex}")   # al registro
                return self._enviar({"ok": False, "error": str(ex), "detalle": traceback.format_exc(limit=1)}, codigo=400)   # respuesta con el motivo


def servir(puerto=7810):                                       # arranca ACG Studio en http://127.0.0.1:<puerto>
    global ESTADO                                              # instancia única
    ESTADO = Estado()                                          # crea el estado
    threading.Thread(target=ESTADO.bucle, daemon=True).start() # reloj en segundo plano
    srv = ThreadingHTTPServer(("127.0.0.1", puerto), Manejador)   # solo local (no se expone a la red)
    print(f"ACG Studio: http://127.0.0.1:{puerto}/", flush=True)   # aviso
    srv.serve_forever()                                        # atiende para siempre
