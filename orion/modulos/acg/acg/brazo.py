"""brazo.py — F4: brazo virtual en MuJoCo que se acerca a un bloque de la taza (capítulos 12, 14 y 37)."""   # qué es

# Preparar las herramientas

from pathlib import Path                                       # rutas
import math                                                    # pi

import numpy as np                                             # vectores y matrices
import mujoco                                                  # motor físico: MjModel (modelo), MjData (estado), mj_step (avanza)

MODELO = Path(__file__).resolve().parents[1] / "modelos" / "brazo_acg.xml"   # el MJCF comentado
ARTICULACIONES = ["j1", "j2", "j3", "j4", "j5", "j6"]          # los seis ejes
HOME = np.array([0.0, 0.6, -1.2, 0.0, 0.6, 0.0])               # pose de reposo (rad): brazo recogido sobre la columna
ALCANCE_M = 0.45 + 0.40 + 0.05 + 0.05 + 0.086                 # largo total hombro → punta (m): brazo + antebrazo + muñecas + herramienta
HOMBRO_Z = 1.0 + 0.25                                          # altura del hombro: columna 1,0 m + cintura 0,25 m


def cargar(escena, modo="posicion"):                           # arma el MJCF con las posiciones de la escena F3
    p = {k: escena.poses[k]["pos"] for k in ("mesa", "taza", "pelota")}   # poses de la mesa, la taza y la pelota (m)
    col_h = 1.0                                                # altura del hombro sobre el piso (m)
    if modo == "posicion":                                     # F4: servos de posición (el motor sigue un ángulo)
        act = "\n".join(f'    <position name="a_{j}" joint="{j}" kp="3000" kv="150" forcerange="-150 150"/>' for j in ARTICULACIONES)   # kp (N·m/rad), kv (N·m·s/rad), torque máx (N·m)
    else:                                                      # F5: motores de torque (manda el PID)
        act = "\n".join(f'    <motor name="a_{j}" joint="{j}" ctrlrange="-80 80"/>' for j in ARTICULACIONES)   # torque −80…80 N·m
    datos = dict(                                              # valores para las marcas {…} del XML
        mesa_x=p["mesa"][0], mesa_y=p["mesa"][1], mesa_z=p["mesa"][2], mesa_zc=p["mesa"][2] - 0.02,   # tablero
        taza_x=p["taza"][0], taza_y=p["taza"][1], taza_zc=p["taza"][2] + 0.05,   # taza
        pelota_x=p["pelota"][0], pelota_y=p["pelota"][1], pelota_zc=p["pelota"][2],   # pelota
        base_x=escena.maquina[0], base_y=escena.maquina[1], base_yaw=math.radians(escena.yaw),   # máquina
        col_h=col_h, col_hm=col_h / 2, actuadores=act)         # columna y actuadores
    x = MODELO.read_text()                                     # el XML con sus marcas
    for k, v in datos.items():                                 # cada marca conocida
        x = x.replace("{" + k + "}", str(v))                   # la reemplaza (las demás llaves del texto no se tocan)
    m = mujoco.MjModel.from_xml_string(x)                      # compila el modelo
    return m, mujoco.MjData(m)                                 # modelo y su estado


def poner(m, d, q):                                            # coloca el brazo en una pose (solo cinemática)
    d.qpos[:6] = q                                             # ángulos (rad)
    mujoco.mj_forward(m, d)                                    # recalcula posiciones sin avanzar el tiempo


def punta(m, d):                                               # posición (m) y eje de aproximación de la punta
    sid = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_SITE, "punta")   # número del sitio
    R = d.site_xmat[sid].reshape(3, 3)                         # orientación del sitio
    return d.site_xpos[sid].copy(), R[:, 2].copy()             # posición y su eje Z (dirección de aproximación)


def ik(m, d, objetivo, direccion, q0=HOME, iteraciones=1500, lam=0.03, w_rot=0.3):   # cinemática inversa por Jacobiano amortiguado
    """Busca q tal que la punta llegue a «objetivo» (m) con su eje apuntando en «direccion».   # qué resuelve
    Fórmula: Δq = Jᵀ (J Jᵀ + λ² I)⁻¹ e   (mínimos cuadrados amortiguados; λ evita saltos cerca de singularidades)."""   # cómo
    sid = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_SITE, "punta")   # sitio de la punta
    lo, hi = m.jnt_range[:6, 0], m.jnt_range[:6, 1]            # límites articulares (rad)
    q = np.array(q0, float)                                    # pose de partida
    jp, jr = np.zeros((3, m.nv)), np.zeros((3, m.nv))          # Jacobianos de posición y rotación
    direccion = np.asarray(direccion, float) / np.linalg.norm(direccion)   # dirección unitaria
    for _ in range(iteraciones):                               # itera hasta converger
        poner(m, d, q)                                         # aplica la pose
        p, z = punta(m, d)                                     # dónde está la punta y a dónde apunta
        e_pos = objetivo - p                                   # error de posición (m)
        e_rot = np.cross(z, direccion)                         # error de orientación (rad, ángulo pequeño): gira z hacia la dirección
        if np.linalg.norm(e_pos) < 1e-4 and np.linalg.norm(e_rot) < 1e-3:   # 0,1 mm y 0,06°
            break                                              # ya llegó
        mujoco.mj_jacSite(m, d, jp, jr, sid)                   # p_dot = J(q) q_dot (capítulo 12)
        J = np.vstack([jp[:, :6], w_rot * jr[:, :6]])          # Jacobiano de 6 filas (posición + orientación ponderada)
        e = np.concatenate([e_pos, w_rot * e_rot])             # error de 6 componentes
        dq = J.T @ np.linalg.solve(J @ J.T + lam ** 2 * np.eye(6), e)   # paso amortiguado
        q = np.clip(q + dq, lo, hi)                            # respeta los límites articulares
    poner(m, d, q)                                             # pose final
    p, z = punta(m, d)                                         # resultado
    return q, {"error_pos_m": float(np.linalg.norm(objetivo - p)),   # error de posición final
               "error_ang_grados": float(np.degrees(np.arccos(np.clip(z @ direccion, -1, 1)))),   # ángulo entre eje y dirección
               "en_limites": bool(np.all(q >= lo - 1e-9) and np.all(q <= hi + 1e-9))}   # ¿dentro de los rangos?


def min_jerk(q0, q1, n):                                       # trayectoria suave entre dos poses (n puntos)
    """s(τ) = 10τ³ − 15τ⁴ + 6τ⁵: velocidad y aceleración cero en los extremos (jerk acotado, capítulo 12)."""   # fórmula
    tau = np.linspace(0, 1, n)[:, None]                        # tiempo normalizado 0–1
    s = 10 * tau ** 3 - 15 * tau ** 4 + 6 * tau ** 5           # perfil de quinto grado
    return q0 + (q1 - q0) * s                                  # cada articulación interpola con ese perfil


def contactos(m, d, permitir_taza=False, permitidos=()):       # choques del brazo con el mundo (permitidos: pares extra, p. ej. {"punta", "mesa"} al dibujar)
    malos = []                                                 # lista de choques no permitidos
    for i in range(d.ncon):                                    # cada contacto activo
        c = d.contact[i]                                       # el contacto
        g1 = mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_GEOM, c.geom1) or f"#{c.geom1}"   # primera geometría
        g2 = mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_GEOM, c.geom2) or f"#{c.geom2}"   # segunda geometría
        par = {g1, g2}                                         # el par sin orden
        if permitir_taza and par == {"punta", "taza"}:         # la punta tocando la taza es el objetivo
            continue                                           # se permite
        if any(par == set(x) for x in permitidos):             # contacto pedido por la tarea (F8: la punta dibuja sobre la mesa)
            continue                                           # se permite
        if par & {"g_brazo", "g_antebrazo", "g_muneca1", "g_muneca2", "g_vastago", "punta"}:   # alguna pieza del brazo
            malos.append((g1, g2, round(float(c.dist), 4)))    # choque con su penetración (m)
    return malos                                               # lista de choques


def aproximar(escena, seleccion=None, separacion_m=0.05, pasos=400, escena_real=None):   # F4 completo: elegir bloque → IK → trayectoria → simulación
    """escena_real (F7): el plan se hace sobre lo que CREE la máquina (escena) y se ejecuta en el mundo verdadero (escena_real)."""   # uso
    sel = seleccion or escena.seleccion                        # bloque elegido en F3
    m, d = cargar(escena_real or escena, "posicion")           # física del mundo verdadero (o de la misma escena)
    p = np.array(sel["punto_w"])                               # punto del bloque (m)
    n = np.array(sel["normal_w"])                              # normal hacia afuera de la superficie
    hombro = np.array([escena.maquina[0], escena.maquina[1], HOMBRO_Z])   # centro del hombro en el mundo (m)
    distancia = float(np.linalg.norm(p - hombro))              # distancia hombro → bloque (m)
    if distancia > 0.95 * ALCANCE_M:                           # fuera del alcance útil (5 % de margen para orientar la muñeca)
        return {"ok": False, "error": f"bloque a {distancia:.3f} m del hombro; alcance útil {0.95 * ALCANCE_M:.3f} m: acerca la máquina"}   # no se intenta
    pre = p + separacion_m * n                                 # punto previo: 5 cm afuera, sobre la normal
    toque = p + 0.006 * n                                      # punto final: el centro de la punta (radio 6 mm) queda tocando
    q_pre, r_pre = ik(m, d, pre, -n)                           # IK del punto previo, apuntando hacia la superficie
    q_toq, r_toq = ik(m, d, toque, -n, q0=q_pre)               # IK del contacto, partiendo de la anterior
    tray = np.vstack([min_jerk(HOME, q_pre, pasos), min_jerk(q_pre, q_toq, pasos // 2)])   # reposo → previo → contacto
    choques_cine = []                                          # chequeo cinemático de cada punto de la trayectoria
    for k, q in enumerate(tray):                               # recorre la trayectoria
        poner(m, d, q)                                         # pose
        c = contactos(m, d, permitir_taza=k >= pasos)          # en la aproximación final se permite punta–taza
        if c:                                                  # hubo choque
            choques_cine.append((k, c))                        # lo anota
    mujoco.mj_resetData(m, d); d.qpos[:6] = HOME; d.ctrl[:6] = HOME   # simulación dinámica desde el reposo
    mujoco.mj_forward(m, d)                                    # estado inicial
    traza, choques_din = [], []                                # registros
    for k, q in enumerate(tray):                               # cada consigna de la trayectoria
        d.ctrl[:6] = q                                         # el servo de posición recibe la consigna
        for _ in range(5):                                     # 5 pasos de 2 ms = 10 ms por punto
            mujoco.mj_step(m, d)                               # avanza la física
        pt, _ = punta(m, d)                                    # posición real de la punta
        traza.append([round(d.time, 3), *pt.round(5).tolist()])   # registra t, x, y, z
        c = contactos(m, d, permitir_taza=k >= pasos)          # choques reales
        if c:                                                  # hubo
            choques_din.append((k, c))                         # se anota
    for _ in range(250):                                       # 0,5 s quieto al final para asentar
        mujoco.mj_step(m, d)                                   # avanza
    pf, zf = punta(m, d)                                       # punta al final
    k1 = sel["curvaturas"][0]                                  # curvatura de la superficie (1/m)
    holgura = float((pf - p) @ n) - 0.006                      # separación punta–superficie a lo largo de la normal (m); 0 = tocando
    tang = (pf - toque) - ((pf - toque) @ n) * n               # parte del error que corre sobre la superficie (m)
    if sel["curvaturas"][1] == 0:                              # cilindro: solo se curva alrededor de su eje (Z del objeto)
        tang = tang - tang[2] * np.array([0, 0, 1.0])          # el error a lo largo del eje no cambia la normal
    desvio = float(np.linalg.norm(tang)) * k1                  # Δn ≈ e_tangencial · k (rad)
    err = float(np.linalg.norm(pf - toque))                    # error de posición final (m)
    holgura_real = None                                        # separación real punta–taza (F7: con la taza verdadera)
    if escena_real is not None and sel["objeto"] == "taza":    # se planificó con una taza percibida
        eje = escena_real.poses["taza"]["pos"][:2]             # eje verdadero (m)
        holgura_real = round(float(np.linalg.norm(pf[:2] - eje)) - 0.04 - 0.006, 5)   # distancia horizontal al eje − R verdadero − radio de la punta (m)
    return {"ok": True, "distancia_hombro_m": round(distancia, 4), "alcance_m": round(ALCANCE_M, 3), "holgura_real_m": holgura_real,   # distancia, alcance y holgura real
            "objetivo_w": toque.round(5).tolist(), "previo_w": pre.round(5).tolist(), "normal_w": n.round(5).tolist(),   # geometría
            "q_previo": q_pre.round(4).tolist(), "q_toque": q_toq.round(4).tolist(), "ik_previo": r_pre, "ik_toque": r_toq,   # cinemática inversa
            "error_final_m": round(err, 5), "angulo_final_grados": round(float(np.degrees(np.arccos(np.clip(zf @ -n, -1, 1)))), 3),   # resultado dinámico
            "holgura_m": round(holgura, 5),                    # distancia que le falta para tocar (negativa = penetra)
            "desvio_normal_grados": round(math.degrees(desvio), 3),   # en una curva, un error tangencial e cambia la normal en e·k (rad)
            "choques_cinematicos": choques_cine[:5], "choques_dinamicos": choques_din[:5],   # colisiones
            "toca_taza": any({mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_GEOM, d.contact[i].geom1), mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_GEOM, d.contact[i].geom2)} == {"punta", "taza"} for i in range(d.ncon)),   # ¿hay contacto punta–taza?
            "traza": traza}                                    # recorrido de la punta
