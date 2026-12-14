"""percepcion.py — F7: percepción espacial con UNA cámara RGB (capítulos 07 y 08). Entra solo la imagen; no importa MuJoCo ni lee el simulador."""   # qué es

# Preparar las herramientas

import numpy as np                                             # vectores y matrices
import cv2                                                     # OpenCV: visión por computador (calibración, ArUco, segmentación)

DICC = cv2.aruco.DICT_4X4_50                                   # mismo diccionario de marcadores que se imprime (o se dibuja)
PROCEDENCIAS = ("observada", "estimada", "recordada", "imaginada")   # de dónde sale cada geometría (capítulo 08 + F8)


# 1) Calibración intrínseca con un patrón de ajedrez (igual con una webcam real)

def calibrar(fotos, esquinas=(9, 6), cuadro_m=0.03):           # K (matriz de cámara), distorsión y error de reproyección
    """Modelo pinhole: u = fx·X/Z + cx, v = fy·Y/Z + cy. calibrateCamera busca fx, fy, cx, cy y la distorsión que mejor explican las esquinas vistas."""   # fórmula
    obj = np.zeros((esquinas[0] * esquinas[1], 3), np.float32) # esquinas del patrón en su propio plano (m)
    obj[:, :2] = np.mgrid[0:esquinas[0], 0:esquinas[1]].T.reshape(-1, 2) * cuadro_m   # grilla de 3 cm
    pts_obj, pts_img, tam = [], [], None                       # correspondencias y tamaño de imagen
    for f in fotos:                                            # cada foto
        gris = cv2.cvtColor(f, cv2.COLOR_RGB2GRAY)             # a gris
        ok, c = cv2.findChessboardCorners(gris, esquinas)      # busca las esquinas internas
        if ok:                                                 # encontró el patrón completo
            c = cv2.cornerSubPix(gris, c, (5, 5), (-1, -1), (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 1e-3))   # afina a subpíxel
            pts_obj.append(obj); pts_img.append(c); tam = gris.shape[::-1]   # guarda
    if len(pts_obj) < 5:                                       # muy pocas vistas
        raise ValueError(f"solo {len(pts_obj)} fotos con el patrón completo (se necesitan ≥ 5)")   # error explicado
    rms, K, dist, _, _ = cv2.calibrateCamera(pts_obj, pts_img, tam, None, None)   # calibración
    return {"K": K, "dist": dist, "rms_px": float(rms), "vistas": len(pts_obj)}   # resultado


# 2) Pose de la cámara con marcadores ArUco pegados en posiciones conocidas (mapa «especificado»)

def esquinas_mundo(centro, lado):                              # 4 esquinas de un marcador horizontal: sup-izq, sup-der, inf-der, inf-izq (m)
    h = lado / 2                                               # semilado
    c = np.asarray(centro, float)                              # centro
    return np.array([c + [-h, h, 0], c + [h, h, 0], c + [h, -h, 0], c + [-h, -h, 0]])   # en el plano de la mesa


def pose_camara(img, cal, mapa, lado):                         # T (mundo → cámara) desde los marcadores vistos
    prm = cv2.aruco.DetectorParameters()                       # parámetros del detector
    prm.cornerRefinementMethod = cv2.aruco.CORNER_REFINE_SUBPIX   # esquinas con precisión subpíxel
    prm.minMarkerPerimeterRate = 0.01                          # acepta marcadores pequeños (lejanos): perímetro ≥ 1 % de la imagen
    det = cv2.aruco.ArucoDetector(cv2.aruco.getPredefinedDictionary(DICC), prm)   # detector
    esq, ids, _ = det.detectMarkers(img)                       # esquinas e identidades
    if ids is None:                                            # no vio ninguno
        raise ValueError("no se ve ningún marcador")           # error explicado
    obj, imgp, vistos = [], [], []                             # correspondencias
    for i, c in zip(ids.ravel(), esq):                         # cada marcador visto
        if int(i) in mapa:                                     # conocido en el mapa
            obj.extend(esquinas_mundo(mapa[int(i)], lado)); imgp.extend(c[0]); vistos.append(int(i))   # 4 esquinas
    if len(vistos) < 2:                                        # con uno solo la pose es frágil
        raise ValueError(f"solo veo {len(vistos)} marcador(es) del mapa")   # error explicado
    obj, imgp = np.array(obj, float), np.array(imgp, float)    # a matrices
    ok, rv, tv = cv2.solvePnP(obj, imgp, cal["K"], cal["dist"], flags=cv2.SOLVEPNP_ITERATIVE)   # PnP: rotación y traslación que explican lo visto
    pr, _ = cv2.projectPoints(obj, rv, tv, cal["K"], cal["dist"])   # reproyección
    R, _ = cv2.Rodrigues(rv)                                   # vector de rotación → matriz 3×3
    return {"R_cw": R, "t_cw": tv.ravel(), "centro_w": (-R.T @ tv).ravel(), "marcadores": vistos,   # pose
            "reproy_px": float(np.abs(pr.reshape(-1, 2) - imgp).mean())}   # error medio (px)


def rayo(u, v, cal, pose):                                     # píxel → rayo en el mundo (origen y dirección unitaria)
    p = cv2.undistortPoints(np.array([[[u, v]]], float), cal["K"], cal["dist"]).ravel()   # coordenadas normalizadas sin distorsión
    d_c = np.array([p[0], p[1], 1.0])                          # dirección en la cámara (x derecha, y abajo, z adelante)
    d_w = pose["R_cw"].T @ d_c                                 # a mundo
    return pose["centro_w"], d_w / np.linalg.norm(d_w)         # origen = centro óptico


def a_plano(u, v, cal, pose, z):                               # intersección del rayo con el plano horizontal z (m)
    o, d = rayo(u, v, cal, pose)                               # rayo
    s = (z - o[2]) / d[2]                                      # parámetro donde cruza z
    return o + s * d                                           # punto (m)


# 3) Segmentación por color (la red de detección, YOLO, queda como alternativa: ver ficha F7)

def mascara(img, rangos):                                      # píxeles dentro de rangos HSV (matiz, saturación, valor)
    hsv = cv2.cvtColor(img, cv2.COLOR_RGB2HSV)                 # a HSV: el matiz separa colores aunque cambie la luz
    m = sum(cv2.inRange(hsv, np.array(a), np.array(b)) for a, b in rangos)   # une los rangos
    m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))   # quita puntos sueltos
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)        # regiones conectadas
    if n < 2:                                                  # nada
        return None                                            # sin objeto
    k = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))           # la región más grande
    return (lab == k)                                          # máscara booleana


ROJO = [((0, 120, 60), (8, 255, 255)), ((172, 120, 60), (180, 255, 255))]   # taza roja (el rojo da la vuelta al círculo de matices)
NARANJA = [((8, 170, 170), (26, 255, 255))]                    # pelota naranja: muy saturada y clara (la mesa café tiene el mismo matiz pero es más oscura)


def circulo_3puntos_ajuste(P):                                 # círculo por mínimos cuadrados (método de Kasa) en el plano XY
    """x² + y² + a·x + b·y + c = 0 es lineal en (a, b, c): se resuelve con mínimos cuadrados; centro (−a/2, −b/2), R = √(a²/4 + b²/4 − c)."""   # fórmula
    A = np.c_[P[:, 0], P[:, 1], np.ones(len(P))]               # matriz del sistema
    rhs = -(P[:, 0] ** 2 + P[:, 1] ** 2)                       # lado derecho
    a, b, c = np.linalg.lstsq(A, rhs, rcond=None)[0]           # solución
    cx, cy = -a / 2, -b / 2                                    # centro
    return np.array([cx, cy]), float(np.sqrt(max(cx * cx + cy * cy - c, 0)))   # centro y radio


def estimar_taza(img, cal, pose, z_mesa):                      # cilindro: centro de la base, radio y alto (estimados)
    m = mascara(img, ROJO)                                     # píxeles rojos
    if m is None:                                              # no se ve
        return None                                            # sin estimación
    cols = np.where(m.any(axis=0))[0]                          # columnas con taza
    abajo = [(c, np.where(m[:, c])[0].max() + 0.5) for c in cols[2:-2]]   # borde inferior de la silueta (arco frontal de la base)
    P = np.array([a_plano(u, v, cal, pose, z_mesa) for u, v in abajo])   # esos puntos llevados al plano de la mesa (m)
    usar = np.ones(len(P), bool)                               # puntos aceptados
    for _ in range(4):                                         # ajuste robusto: en los extremos el borde inferior es el COSTADO del cilindro, no la base
        centro, R = circulo_3puntos_ajuste(P[usar, :2])        # círculo con los puntos aceptados
        res = np.abs(np.linalg.norm(P[:, :2] - centro, axis=1) - R)   # residuo de cada punto (m)
        mad = np.median(res[usar]) + 1e-4                      # dispersión típica (mediana de desviaciones absolutas)
        usar = res < 3 * mad + 0.001                           # descarta los que se alejan más de 3·MAD + 1 mm
    c3 = np.array([centro[0], centro[1], z_mesa])              # centro de la base (m)
    arriba = [(c, np.where(m[:, c])[0].min() - 0.5) for c in cols[len(cols) // 3: 2 * len(cols) // 3]]   # borde superior (zona central)
    altos = []                                                 # alturas candidatas
    for u, v in arriba:                                        # cada punto del borde superior: está sobre el borde lejano del aro superior
        o, d = rayo(u, v, cal, pose)                           # rayo
        dh = d[:2]; oh = o[:2] - centro                        # parte horizontal del rayo, relativa al centro
        a, b, c = dh @ dh, 2 * oh @ dh, oh @ oh - R * R        # |oh + s·dh|² = R²  (distancia horizontal al eje = R)
        disc = b * b - 4 * a * c                               # discriminante
        if disc > 0:                                           # el rayo toca el cilindro
            s = (-b + np.sqrt(disc)) / (2 * a)                 # el cruce más lejano (borde de atrás del aro)
            altos.append(o[2] + s * d[2] - z_mesa)             # altura sobre la mesa (m)
    alto = float(np.median(altos)) if altos else None          # alto (m)
    res = np.linalg.norm(P[usar, :2] - centro, axis=1) - R     # residuo del ajuste con los puntos aceptados (m)
    return {"centro_base": c3.tolist(), "R": R, "alto": alto, "puntos_borde": int(usar.sum()), "descartados": int((~usar).sum()), "residuo_rms_m": float(np.sqrt((res ** 2).mean())),   # estimación
            "px": int(m.sum())}                                # tamaño en la imagen


def estimar_pelota(img, cal, pose, z_mesa, iter=8):            # esfera apoyada en la mesa: centro y radio (estimados)
    m = mascara(img, NARANJA)                                  # píxeles naranjos
    if m is None:                                              # no se ve
        return None                                            # sin estimación
    ys, xs = np.nonzero(m)                                     # píxeles
    r_px = (xs.max() - xs.min() + 1) / 2                       # radio aparente desde el ancho (px): a los lados la iluminación es pareja
    u = (xs.max() + xs.min()) / 2                              # centro horizontal (px)
    v = ys.min() - 0.5 + r_px                                  # centro vertical desde el borde SUPERIOR (bien iluminado); la parte de abajo queda en sombra
    f = float(cal["K"][1, 1])                                  # foco (px)
    R = 0.05                                                   # radio inicial supuesto (m)
    for _ in range(iter):                                      # punto fijo: el centro está a R sobre la mesa y su tamaño aparente da R
        o, d = rayo(u, v, cal, pose)                           # rayo al centro
        s = (z_mesa + R - o[2]) / d[2]                         # cruce con z = mesa + R
        c = o + s * d                                          # centro candidato (m)
        R = r_px * np.linalg.norm(c - o) / f                   # R = r_px · distancia / f (proyección pinhole)
    return {"centro": c.tolist(), "R": float(R), "px": int(m.sum())}   # estimación


def percibir(img, cal, mapa, lado, z_mesa):                    # todo junto: pose de cámara + objetos (solo desde la imagen)
    pose = pose_camara(img, cal, mapa, lado)                   # dónde está la cámara
    return {"pose": pose, "taza": estimar_taza(img, cal, pose, z_mesa), "pelota": estimar_pelota(img, cal, pose, z_mesa)}   # resultado


# 4) Procedencia de cada parte de la geometría

def visible(p, n, centro_cam):                                 # ¿la cámara ve la cara con normal n en el punto p? (sin oclusiones de terceros)
    return float(np.dot(n, np.asarray(centro_cam) - p)) > 0    # la normal apunta hacia la cámara


# 5) Superponer la geometría creída sobre la foto (Studio y evidencia)

COLOR_PROC = {"observada": (60, 220, 90), "estimada": (255, 220, 40), "recordada": (150, 150, 150), "imaginada": (190, 120, 255)}   # color por procedencia (RGB)


def superponer(img, mallas, res, cal, objetos=("taza", "pelota", "mesa")):   # dibuja cada arista con el color de su procedencia
    out = img.copy()                                           # copia de la foto
    rv, _ = cv2.Rodrigues(res["pose"]["R_cw"])                 # rotación estimada como vector
    for m in mallas:                                           # cada parche exportado por la escena
        if m["objeto"] not in objetos:                         # solo lo que está sobre la mesa
            continue                                           # se salta
        for l in m["lineas"]:                                  # cada arista
            pts, _ = cv2.projectPoints(np.array(l["p"], float), rv, res["pose"]["t_cw"], cal["K"], cal["dist"])   # mundo → píxeles
            cv2.polylines(out, [pts.reshape(-1, 2).astype(np.int32)], False, COLOR_PROC[l["proc"]], 1, cv2.LINE_AA)   # dibuja
    for i, (txt, col) in enumerate(COLOR_PROC.items()):        # leyenda
        cv2.putText(out, txt, (10, 20 + 18 * i), cv2.FONT_HERSHEY_SIMPLEX, 0.5, col, 1, cv2.LINE_AA)   # texto
    return out                                                 # imagen anotada
