"""imaginacion.py — F8: imaginación matemática (capítulo 17). Dibujos vectoriales, funciones y secuencias 3D → candidatos → simulación → experiencia candidata."""   # qué es

# Preparar las herramientas

import hashlib                                                 # huellas de la biblioteca fundamental
import json                                                    # guardar experiencias
import math                                                    # pi, cos, sin
import re                                                      # leer trayectorias SVG
import time                                                    # fecha y presupuesto de tiempo
from pathlib import Path                                       # rutas

import numpy as np                                             # vectores

from . import brazo, ecuaciones                                # IK, contactos y ecuaciones seguras
from .escena import Escena                                     # escena F3
from .inteligencia import LazoInteligente                      # control F6 (PID + física, con red si hay)

AQUI = Path(__file__).resolve().parents[1]                     # carpeta del módulo
FUNDAMENTAL = AQUI / "biblioteca" / "fundamental"              # habilidades validadas (solo lectura para la imaginación)
CANDIDATAS = AQUI / "experiencias" / "candidatas"              # experiencias nuevas (aquí sí se escribe)
K_BEZIER = 0.5523                                              # constante para aproximar un cuarto de círculo con una curva de Bézier cúbica


# 1) Bibliotecas: la fundamental no se toca

def huellas_fundamental():                                     # SHA-256 actual de cada habilidad fundamental
    return {p.stem: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(FUNDAMENTAL.glob("*.json")) if p.stem != "manifiesto"}   # huella por archivo


def verificar_fundamental():                                   # ¿la biblioteca fundamental sigue intacta?
    man = json.loads((FUNDAMENTAL / "manifiesto.json").read_text())["huellas"]   # huellas registradas
    return huellas_fundamental() == man                        # True si nada cambió


def _escribir(ruta, texto):                                    # única forma de escribir de la imaginación
    ruta = Path(ruta).resolve()                                # ruta absoluta
    if FUNDAMENTAL.resolve() in ruta.parents or ruta.parent == FUNDAMENTAL.resolve():   # dentro de la biblioteca fundamental
        raise PermissionError("la imaginación no puede escribir en la biblioteca fundamental")   # prohibido
    ruta.parent.mkdir(parents=True, exist_ok=True); ruta.write_text(texto)   # escribe en candidatas
    return str(ruta)                                           # dónde quedó


def habilidades():                                             # fundamentales + candidatas ya guardadas
    fund = [json.loads(p.read_text()) | {"origen": "fundamental"} for p in sorted(FUNDAMENTAL.glob("*.json")) if p.stem != "manifiesto"]   # validadas
    cand = [json.loads(p.read_text()) | {"origen": "candidata"} for p in sorted(CANDIDATAS.glob("*.json"))]   # imaginadas antes
    return fund + cand                                         # todas


def novedad(tarea, excluir=None):                              # 0 = ya existe algo igual; 1 = totalmente nueva (excluir: id propio que se va a reemplazar)
    """Se compara (tipo, figura, superficie) y la escala: si existe una habilidad igual con escala ±20 %, no hace falta imaginar."""   # regla
    mejor = 1.0                                                # sin parecido
    for h in habilidades():                                    # cada habilidad conocida
        if excluir and h.get("id") == excluir:                 # re-imaginar la misma experiencia la reemplaza: no cuenta contra sí misma
            continue                                           # se salta
        t = h.get("tarea", h)                                  # su descripción
        if t.get("tipo") == tarea["tipo"] and t.get("figura") == tarea.get("figura"):   # mismo tipo y figura
            e1, e2 = float(t.get("escala_m", 0) or 0), float(tarea.get("escala_m", 0) or 0)   # escalas (m)
            rangos = [v for k, v in h.get("parametros", {}).items() if k.endswith("_m") and isinstance(v, list)]   # rangos validados (m) de una habilidad fundamental
            if rangos and e2:                                  # la fundamental declara para qué tamaños sirve
                d = 0.0 if any(lo <= e2 <= hi for lo, hi in rangos) else 0.5   # dentro del rango = ya se sabe hacer
            else:                                              # candidata: se compara la escala
                d = 0.0 if not e1 or not e2 else min(1.0, abs(e1 - e2) / max(e1, e2) / 0.2 * 0.5)   # 0 si igual, 0,5 si difiere 20 %
            if h.get("estado", "validada") in ("validada", "simulada-viable") or h.get("origen") == "fundamental":   # solo lo que funcionó
                mejor = min(mejor, d)                          # la más parecida
        elif t.get("tipo") == tarea["tipo"]:                   # mismo tipo, otra figura
            mejor = min(mejor, 0.6)                            # parecida a medias
    return round(mejor, 3)                                     # novedad


# 2) Dibujos vectoriales y funciones → caminos 2D (m, en el plano de la superficie)

def bezier(p0, p1, p2, p3, n=16):                              # curva de Bézier cúbica: B(t) = (1−t)³p0 + 3(1−t)²t·p1 + 3(1−t)t²·p2 + t³·p3
    t = np.linspace(0, 1, n)[:, None]                          # parámetro 0–1
    return (1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t ** 2 * p2 + t ** 3 * p3   # puntos


def circulo(radio, n=16, inicio_grados=0.0, horario=False):    # círculo con 4 Béziers cúbicas (como lo dibuja un programa vectorial)
    pts = []                                                   # puntos
    for q in range(4):                                         # cuatro cuartos
        a0 = math.radians(inicio_grados) + (-1 if horario else 1) * q * math.pi / 2   # ángulo inicial del cuarto
        a1 = a0 + (-1 if horario else 1) * math.pi / 2         # ángulo final
        p0 = radio * np.array([math.cos(a0), math.sin(a0)]); p3 = radio * np.array([math.cos(a1), math.sin(a1)])   # extremos
        t0 = np.array([-math.sin(a0), math.cos(a0)]) * (-1 if horario else 1); t1 = np.array([-math.sin(a1), math.cos(a1)]) * (-1 if horario else 1)   # tangentes
        seg = bezier(p0, p0 + K_BEZIER * radio * t0, p3 - K_BEZIER * radio * t1, p3, n)   # cuarto de círculo
        pts.extend(seg if q == 0 else seg[1:])                 # sin repetir el punto de unión
    return np.array(pts)                                       # (N × 2) m


def svg(ruta, escala_m=0.001):                                 # trayectoria SVG (comandos M, L, C, Z absolutos y relativos) → puntos (m)
    fichas = re.findall(r"[MLCZmlcz]|-?\d*\.?\d+(?:e-?\d+)?", ruta)   # comandos y números
    pts, actual, inicio, i, cmd = [], np.zeros(2), np.zeros(2), 0, "M"   # estado del «lápiz»
    def num():                                                 # lee el siguiente número
        nonlocal i; i += 1; return float(fichas[i - 1])        # número
    while i < len(fichas):                                     # recorre
        if fichas[i] in "MLCZmlcz":                            # comando nuevo
            cmd = fichas[i]; i += 1                            # lo toma
            if cmd in "Zz":                                    # cerrar figura
                pts.append(inicio.copy()); actual = inicio.copy(); continue   # vuelve al inicio
        rel = cmd.islower()                                    # coordenadas relativas
        if cmd in "Mm":                                        # mover
            actual = (actual if rel else 0) + np.array([num(), num()]); inicio = actual.copy(); pts.append(actual.copy())   # punto inicial
            cmd = "l" if rel else "L"                          # los números siguientes son líneas (regla SVG)
        elif cmd in "Ll":                                      # línea
            p = (actual if rel else 0) + np.array([num(), num()])   # destino
            pts.extend(np.linspace(actual, p, 8)[1:]); actual = p   # 7 puntos intermedios
        elif cmd in "Cc":                                      # curva cúbica
            c1 = (actual if rel else 0) + np.array([num(), num()]); c2 = (actual if rel else 0) + np.array([num(), num()])   # controles
            p = (actual if rel else 0) + np.array([num(), num()])   # destino
            pts.extend(bezier(actual, c1, c2, p)[1:]); actual = p   # curva
    P = np.array(pts) * escala_m                               # unidades SVG → m
    P[:, 1] *= -1                                              # en SVG el eje y apunta hacia abajo
    return P - P.mean(axis=0)                                  # centrado en el origen


def funcion(x_expr, y_expr, n=60):                             # camino desde ecuaciones x(t), y(t) con t ∈ [0, 1] (m)
    t = np.linspace(0, 1, n)                                   # parámetro
    return np.c_[np.broadcast_to(ecuaciones.evaluar(x_expr, {"t": t}), t.shape), np.broadcast_to(ecuaciones.evaluar(y_expr, {"t": t}), t.shape)]   # puntos


# 3) De la tarea a una secuencia 3D (puntos + dirección de la herramienta)

def secuencia(escena, tarea, cand):                            # waypoints (m) y dirección de aproximación de la herramienta
    if tarea["tipo"] == "dibujar":                             # dibujar sobre la mesa
        if tarea["figura"] == "circulo":                       # círculo
            P2 = circulo(tarea["escala_m"], inicio_grados=cand["inicio_grados"], horario=cand["horario"])   # vectorial
        elif tarea["figura"] == "svg":                         # dibujo SVG
            P2 = svg(tarea["svg"], tarea.get("unidad_m", 0.001))   # vectorial
            P2 = P2[::-1] if cand["horario"] else P2           # sentido
        elif tarea["figura"] == "segmento":                    # segmento recto (habilidad fundamental)
            P2 = funcion(f"{tarea['escala_m']}*(t-0.5)", "0*t", n=20)   # de −L/2 a +L/2 en x
            P2 = P2[::-1] if cand["horario"] else P2           # sentido
        else:                                                  # función matemática
            P2 = funcion(tarea["x"], tarea["y"])               # ecuación
            P2 = P2[::-1] if cand["horario"] else P2           # sentido
        c = np.array(tarea.get("centro_w", escena.poses["mesa"]["pos"]))   # dónde se dibuja (m)
        z = escena.poses["mesa"]["pos"][2] - cand.get("presion_m", 0.0)   # el sitio «punta» es la cara delantera de la esfera: va sobre la cubierta (z = 0,75 m) menos una leve presión (m)
        P = np.c_[c[0] + P2[:, 0], c[1] + P2[:, 1], np.full(len(P2), z)]   # puntos 3D sobre la mesa
        inc = math.radians(cand["inclinacion_grados"])         # inclinación de la herramienta hacia la máquina (rad)
        hacia = escena.maquina[:2] - c[:2]; hacia /= np.linalg.norm(hacia)   # dirección horizontal hacia la máquina
        direc = np.array([hacia[0] * math.sin(inc), hacia[1] * math.sin(inc), -math.cos(inc)])   # la punta apunta hacia abajo; la inclinación la lleva hacia la máquina (inclinarla hacia afuera hace chocar el brazo con la columna)
        return P, np.tile(direc, (len(P), 1)), [("punta", "mesa")]   # puntos, direcciones y contacto permitido
    if tarea["tipo"] == "rodear":                              # rodear la taza a cierta distancia (secuencia 3D)
        eje = escena.poses["taza"]["pos"]; R = tarea.get("radio_objeto_m", 0.04) + tarea["escala_m"]   # eje de la taza y radio del recorrido (m)
        hacia = math.degrees(math.atan2(escena.maquina[1] - eje[1], escena.maquina[0] - eje[0]))   # ángulo de la cara que mira a la máquina (grados)
        medio = hacia + (cand["inicio_grados"] - 180.0) / 2    # centro del arco: frente a la máquina ± 45° o 90° según el candidato
        arco = tarea.get("arco_grados", 120) * (-1 if cand["horario"] else 1)   # largo y sentido del arco (grados)
        ang = np.radians(np.linspace(medio - arco / 2, medio + arco / 2, 48))   # ángulos del recorrido
        P = np.c_[eje[0] + R * np.cos(ang), eje[1] + R * np.sin(ang), np.full(len(ang), eje[2] + tarea.get("altura_m", 0.05))]   # circunferencia a media altura
        fi = math.radians(30.0 + cand["inclinacion_grados"])   # la punta mira al eje de la taza, inclinada hacia abajo 30° + inclinación (rad): horizontal pone el brazo contra la columna
        D = np.c_[-np.cos(ang) * math.cos(fi), -np.sin(ang) * math.cos(fi), np.full(len(ang), -math.sin(fi))]   # dirección de la herramienta
        return P, D, []                                        # sin contactos permitidos
    if tarea["tipo"] == "tocar":                               # tocar la pelota por arriba (secuencia 3D)
        c = escena.poses["pelota"]["pos"]; R = 0.06            # centro y radio (m)
        z = np.linspace(c[2] + R + 0.05, c[2] + R - cand.get("presion_m", 0.0), 12)   # baja en línea recta hasta tocar
        inc = math.radians(cand["inclinacion_grados"])         # inclinación (rad)
        z = np.r_[z, np.full(6, z[-1])]                        # y se queda apoyada (1/3 del tiempo) para comprobar que el toque se sostiene
        return np.c_[np.full(18, c[0]), np.full(18, c[1]), z], np.tile([math.sin(inc), 0, -math.cos(inc)], (18, 1)), [("punta", "pelota")]   # puntos, direcciones, contacto
    raise ValueError(f"tipo de tarea desconocido: {tarea['tipo']}")   # otra cosa


# 4) Simular un candidato y juzgar su viabilidad física

def distancia_a_camino(R, P):                                  # distancia (m) de cada punto R a la poligonal P (error de forma de un dibujo)
    A, B = P[:-1], P[1:]                                       # segmentos A→B
    AB = B - A                                                 # vectores de cada segmento
    L2 = np.maximum((AB ** 2).sum(1), 1e-12)                   # largo² (evita dividir por cero)
    t = np.clip(((R[:, None, :] - A[None]) * AB[None]).sum(2) / L2[None], 0, 1)   # proyección de cada punto en cada segmento (0–1)
    cerca = A[None] + t[..., None] * AB[None]                  # punto más cercano de cada segmento
    return np.linalg.norm(R[:, None, :] - cerca, axis=2).min(1)   # el segmento más cercano manda

def simular(escena, tarea, cand, conjunto_m2=None):            # cinemática + dinámica en MuJoCo; devuelve métricas y motivos de rechazo
    P, D, permitidos = secuencia(escena, tarea, cand)          # camino deseado
    m, d = brazo.cargar(escena, "posicion")                    # modelo para la cinemática
    motivos, qs, q = [], [], brazo.HOME.copy()                 # rechazos, poses y semilla
    hombro = np.array([escena.maquina[0], escena.maquina[1], brazo.HOMBRO_Z])   # hombro (m)
    if np.linalg.norm(P - hombro, axis=1).max() > 0.95 * brazo.ALCANCE_M:   # algún punto fuera de alcance
        motivos.append("fuera de alcance")                     # rechazo
    pre = P[0] - 0.04 * D[0]                                   # punto previo: 4 cm antes, contra la dirección de la herramienta
    q, r = brazo.ik(m, d, pre, D[0], q0=q); qs.append(q)       # IK del punto previo
    err_ik = [r["error_pos_m"]]                                # errores de IK (m)
    for p, dd in zip(P, D):                                    # cada punto del camino
        q, r = brazo.ik(m, d, p, dd, q0=q, iteraciones=300)    # IK con semilla anterior (camino continuo)
        qs.append(q); err_ik.append(r["error_pos_m"])          # guarda
        if brazo.contactos(m, d, permitir_taza=False, permitidos=permitidos):   # choque no permitido en esa pose
            if "choque cinemático" not in motivos:             # se anota una vez
                motivos.append("choque cinemático")            # rechazo
    if max(err_ik) > 0.001:                                    # la IK no alcanza algún punto (> 1 mm)
        motivos.append(f"IK no alcanza ({max(err_ik) * 1000:.1f} mm)")   # rechazo
    Q = np.array(qs)                                           # poses (rad)
    dur = cand["duracion_s"]                                   # tiempo del trazo (s)
    if np.abs(np.diff(Q[1:], axis=0)).max() / (dur / len(P)) > 2.0:   # velocidad articular > 2 rad/s
        motivos.append("demasiado rápido para los motores")    # rechazo
    if motivos:                                                # falla ya en la cinemática: no se gasta una simulación dinámica (como el Scheduler)
        met = {"puntos": len(P), "ik_max_mm": round(max(err_ik) * 1000, 3), "etapa": "cinemática", "trazo_rms_mm": None, "contacto_pct": 0.0,   # solo lo medido
               "fuerza_max_N": 0.0, "fuerza_media_N": 0.0, "torque_max_Nm": None, "energia_J": 0.0, "tiempo_s": 0.0, "modos": []}   # sin dinámica
        return {"parametros": cand, "viable": False, "motivos": motivos, "metricas": met, "deseado": P.round(4).tolist(), "real": [], "_lazo": None}   # rechazo temprano
    # Plan articular completo: reposo → previo (1,5 s) → primer punto (0,5 s) → trazo (dur) → levantar (0,5 s)
    dt = 0.002                                                 # paso (s)
    trazo = np.vstack([np.interp(np.linspace(0, len(Q) - 2, int(dur / dt)), np.arange(len(Q) - 1), Q[1:, j]) for j in range(6)]).T   # interpolación lineal articular del trazo
    plan = np.vstack([brazo.min_jerk(brazo.HOME, Q[0], int(1.5 / dt)), brazo.min_jerk(Q[0], Q[1], int(0.5 / dt)), trazo, brazo.min_jerk(trazo[-1], Q[0], int(0.5 / dt))])   # plan
    sel_e = Escena(); sel_e.poses = escena.poses; sel_e.maquina = escena.maquina; sel_e.yaw = escena.yaw   # misma escena
    sel_e.seleccionar("taza", "taza_lado", 0.7, 60)            # (el lazo necesita un bloque elegido; el plan se reemplaza)
    L = LazoInteligente(sel_e, conjunto_m2=conjunto_m2)        # control F6 (PID + física; residual si hay)
    if conjunto_m2 is not None:                                # híbrido disponible
        L.pedir_modo("M2")                                     # con Scheduler
    L.plan, L.k_plan, L.k_previo = plan, 0.0, len(plan)        # plan propio de la tarea
    L.permitidos = tuple(permitidos)                           # contactos que la tarea permite
    L.r = P[-1]                                                # objetivo final r (m)
    i0, i1 = int(2.0 / dt), int(2.0 / dt) + len(trazo)         # tramo del trazo en el plan
    reales, fuerzas = [], []                                   # punta real y fuerza de contacto durante el trazo
    for k in range(len(plan) + 200):                           # todo el plan + 0,4 s
        L.paso()                                               # un paso
        if i0 <= k < i1:                                       # durante el trazo
            reales.append(L.registro[-1]["y"]); fuerzas.append(L.registro[-1]["f_contacto"])   # punta y fuerza
        if L.modo == "M4":                                     # protección: el candidato falla
            motivos.append(f"protección M4: {L.eventos[-1][1]}"); break   # rechazo
    Rr = np.array(reales) if reales else np.zeros((1, 3))      # recorrido real (m)
    err_lat = distancia_a_camino(Rr, P) if len(Rr) > 1 else np.array([1.0])   # error de forma: distancia de cada punto real al camino deseado (m)
    if tarea["tipo"] == "dibujar":                             # holgura entre la punta y la superficie (m)
        holgura = Rr[:, 2] - escena.poses["mesa"]["pos"][2]    # altura sobre la cubierta
    elif tarea["tipo"] == "tocar":                             # sobre la pelota
        holgura = np.linalg.norm(Rr - escena.poses["pelota"]["pos"], axis=1) - 0.06   # distancia a la superficie de la esfera
    else:                                                      # rodear: no se busca contacto
        holgura = np.full(len(Rr), 1.0)                        # siempre lejos
    marca = (holgura <= 0.0005) | (np.array(fuerzas or [0.0] * len(Rr)) > 0.05) if len(Rr) > 1 else np.array([False])   # marca = punta a ≤ 0,5 mm de la superficie o con fuerza
    contacto = float(np.mean(marca)) if permitidos else 0.0    # fracción del trazo que deja marca
    met = {"puntos": len(P), "ik_max_mm": round(max(err_ik) * 1000, 3), "trazo_rms_mm": round(float(np.sqrt((err_lat ** 2).mean())) * 1000, 2) if len(Rr) > 1 else None,   # precisión
           "contacto_pct": round(100 * contacto, 1), "fuerza_max_N": round(float(max(fuerzas or [0])), 2), "fuerza_media_N": round(float(np.mean(fuerzas or [0])), 2), "torque_max_Nm": round(max(abs(u) for x in L.registro for u in x["u"]), 1),   # contacto y esfuerzo
           "energia_J": round(L.energia_mec, 2), "tiempo_s": round(L.d.time, 2), "modos": sorted({x["modo"] for x in L.registro})}   # energía, tiempo y supervisor
    if tarea["tipo"] == "tocar" and len(Rr) > 1:               # tocar: lo que importa es el apoyo al final de la bajada
        contacto = float(np.mean(marca[int(0.75 * len(marca)):]))   # último 25 % del tramo
        met["contacto_pct"] = round(100 * contacto, 1)         # se corrige la métrica
    if permitidos and contacto < 0.8:                          # la punta debe ir apoyada (dibujar, tocar)
        motivos.append(f"contacto insuficiente ({met['contacto_pct']} %)")   # rechazo
    if met["fuerza_max_N"] > 25:                               # aprieta demasiado
        motivos.append(f"fuerza excesiva ({met['fuerza_max_N']} N)")   # rechazo
    if met["trazo_rms_mm"] is None or (met["trazo_rms_mm"] > 3.0 and tarea["tipo"] != "tocar"):   # sin trazo o trazo impreciso
        motivos.append(f"trazo impreciso ({met['trazo_rms_mm']} mm)")   # rechazo
    return {"parametros": cand, "viable": not motivos, "motivos": motivos, "metricas": met, "deseado": P.round(4).tolist(), "real": Rr.round(4).tolist(), "_lazo": L}   # resultado


# 5) Imaginar: candidatos → simular → elegir o abstenerse → registrar

def candidatos(tarea, n=6, semilla=0):                         # variantes razonables dentro de un presupuesto
    rng = np.random.default_rng(semilla)                       # repetible
    base = [{"inclinacion_grados": 0.0, "horario": False, "inicio_grados": 180.0, "duracion_s": 4.0, "presion_m": 0.001}]   # la opción «obvia» primero
    for _ in range(n - 1):                                     # el resto, variando lo que importa físicamente
        base.append({"inclinacion_grados": float(rng.choice([0, 15, 30, 45])), "horario": bool(rng.random() < 0.5),   # inclinación y sentido
                     "inicio_grados": float(rng.choice([0, 90, 180, 270])), "duracion_s": float(rng.choice([2.0, 3.0, 4.0, 6.0])),   # inicio y duración
                     "presion_m": float(rng.choice([0.0, 0.001, 0.002]))})   # presión (m que la punta «entra» en la superficie: la blandura del contacto la convierte en fuerza)
    return base                                                # lista


def imaginar(escena, tarea, n=6, presupuesto_s=120.0, conjunto_m2=None, guardar=True, semilla=0, ident=None):   # el ciclo del capítulo 17
    ident = ident or time.strftime("exp-%Y%m%d-%H%M%S") + f"-{tarea['tipo']}"   # nombre de la experiencia
    nov = novedad(tarea, excluir=ident)                        # ¿ya se sabe hacer?
    registro = {"id": ident, "fecha": time.strftime("%Y-%m-%d %H:%M"),   # identidad
                "tarea": tarea, "novedad": nov, "basada_en": [h["id"] for h in habilidades() if h.get("tipo") == tarea["tipo"] and h.get("origen") == "fundamental"],   # habilidades comparables
                "candidatos": [], "elegido": None, "estado": None, "procedencia": "imaginada → simulada (nunca probada en hardware)",   # resultado
                "maquina": [round(float(x), 3) for x in escena.maquina[:2]]}   # desde dónde se imaginó (m)
    if nov < 0.2:                                              # ya existe algo casi igual
        registro["estado"] = "conocida: no hace falta imaginar"   # como el Scheduler: no se gasta cómputo
        return registro, []                                    # nada que simular
    t0 = time.process_time()                                   # presupuesto de CPU
    resultados = []                                            # simulaciones
    for c in candidatos(tarea, n, semilla):                    # cada candidato
        if time.process_time() - t0 > presupuesto_s:           # se acabó el presupuesto
            registro["presupuesto_agotado"] = True; break      # se corta
        r = simular(escena, tarea, c, conjunto_m2)             # simula
        resultados.append(r)                                   # guarda
        registro["candidatos"].append({k: r[k] for k in ("parametros", "viable", "motivos", "metricas")})   # sin los datos pesados
    viables = [r for r in resultados if r["viable"]]           # los que pasan todo
    if viables:                                                # hay al menos uno
        mejor = min(viables, key=lambda r: (r["metricas"]["trazo_rms_mm"] or 0) + 0.02 * r["metricas"]["energia_J"] + 0.05 * r["metricas"]["tiempo_s"])   # precisión, energía y tiempo
        registro["elegido"] = resultados.index(mejor); registro["estado"] = "simulada-viable"   # elegido
    else:                                                      # ninguno funciona
        registro["estado"] = "rechazada"                       # se abstiene (y se guarda: un resultado negativo también es conocimiento)
    registro["cpu_s"] = round(time.process_time() - t0, 2)     # costo de imaginar
    if guardar:                                                # registro en la biblioteca de candidatas
        registro["archivo"] = _escribir(CANDIDATAS / f"{registro['id']}.json", json.dumps(registro, ensure_ascii=False, indent=1, default=str))   # nunca en la fundamental
    return registro, resultados                                # registro y simulaciones completas


def storyboard(escena, registro, resultados, carpeta):         # guion visual: vista superior (SVG) y cuadros 3D (PNG)
    carpeta = Path(carpeta); carpeta.mkdir(parents=True, exist_ok=True)   # carpeta
    archivos = []                                              # rutas
    for i, r in enumerate(resultados):                         # cada candidato
        P, R = np.array(r["deseado"]), np.array(r["real"])     # deseado y real (m)
        allp = np.vstack([P[:, :2], R[:, :2]]) if len(R) > 1 else P[:, :2]   # todos los puntos
        lo, hi = allp.min(0) - 0.02, allp.max(0) + 0.02        # caja (m)
        esc = 300 / max(hi - lo)                               # px por m
        pt = lambda q: f"{(q[0] - lo[0]) * esc:.1f},{(hi[1] - q[1]) * esc:.1f}"   # m → px (y hacia abajo)
        col = "#3ad07a" if r["viable"] else "#ff2438"          # verde viable, rojo rechazado
        svgtxt = (f'<svg xmlns="http://www.w3.org/2000/svg" width="320" height="340" style="background:#0d0e10;font:11px monospace">'   # lienzo
                  f'<polyline fill="none" stroke="#c9a2ff" stroke-dasharray="4 3" points="{" ".join(pt(q) for q in P)}"/>'   # imaginado (violeta, discontinuo)
                  + (f'<polyline fill="none" stroke="{col}" stroke-width="1.5" points="{" ".join(pt(q) for q in R)}"/>' if len(R) > 1 else "")   # simulado
                  + f'<text x="6" y="330" fill="#e6e8ea">cand. {i}: {"VIABLE" if r["viable"] else "rechazado: " + "; ".join(r["motivos"])[:60]}</text></svg>')   # rótulo
        archivos.append(_escribir(carpeta / f"{registro['id']}_c{i}.svg", svgtxt))   # vista superior
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt   # cuadros 3D
    ok = registro.get("elegido")                               # el elegido (o el primero)
    con_lazo = [x for x in resultados if x["_lazo"] is not None]   # candidatos que llegaron a la dinámica
    if not con_lazo:                                           # todos cayeron en la cinemática
        return archivos                                        # solo las vistas superiores
    r = resultados[ok] if ok is not None else con_lazo[0]; L = r["_lazo"]   # el elegido (o el primero simulado)
    fig = plt.figure(figsize=(12, 3.4))                        # 4 cuadros
    idx = np.linspace(0, len(L.registro) - 1, 4).astype(int)   # instantes
    for j, k in enumerate(idx):                                # cada cuadro
        ax = fig.add_subplot(1, 4, j + 1, projection="3d")     # ejes 3D
        q = np.array(L.registro[k]["q"])                       # pose en ese instante
        brazo.poner(*L._fk, q)                                 # cinemática directa
        cuerpos = [L._fk[1].xpos[b] for b in range(2, L._fk[0].nbody)]   # posiciones de los eslabones
        C = np.array(cuerpos); ax.plot(C[:, 0], C[:, 1], C[:, 2], "o-", color="#c0c3c8")   # brazo
        P = np.array(r["deseado"]); ax.plot(P[:, 0], P[:, 1], P[:, 2], "--", color="#a659ff", lw=1)   # camino imaginado
        Rr = np.array(r["real"]); n = max(1, int(len(Rr) * j / 3)) if len(Rr) > 1 else 0   # avance del trazo real
        if n > 1: ax.plot(Rr[:n, 0], Rr[:n, 1], Rr[:n, 2], color="#3ad07a", lw=1.5)   # lo ya trazado
        ax.set_title(f"t = {L.registro[k]['t']:.1f} s", fontsize=9); ax.set_box_aspect((1, 1, 0.8)); ax.tick_params(labelsize=6)   # rótulos
    fig.suptitle(f"Storyboard {registro['id']} · {registro['estado']}", fontsize=10); fig.tight_layout()   # título
    archivos.append(str(carpeta / f"{registro['id']}_3d.png")); fig.savefig(archivos[-1], dpi=100); plt.close(fig)   # guarda
    return archivos                                            # rutas
