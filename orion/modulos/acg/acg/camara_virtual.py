"""camara_virtual.py — F7: cámara RGB virtual en MuJoCo (solo produce IMÁGENES). La verdad del simulador se usa únicamente para EVALUAR."""   # qué es

# Preparar las herramientas

import os                                                      # variable MUJOCO_GL
from pathlib import Path                                       # rutas

os.environ.setdefault("MUJOCO_GL", "egl")                      # dibujo sin pantalla (EGL); en el escritorio también funciona «glfw»
import numpy as np                                             # vectores e imágenes
import cv2                                                     # OpenCV: genera los marcadores ArUco y el patrón de ajedrez
import mujoco                                                  # motor que dibuja la escena

TEX = Path(__file__).resolve().parents[1] / "modelos" / "texturas"   # carpeta de texturas generadas
DICC = cv2.aruco.DICT_4X4_50                                   # diccionario ArUco 4×4 (50 códigos): cuadrados blanco y negro con un número
MARCA_M = 0.10                                                 # lado del marcador negro (m)
MAPA = {0: (-0.40, -0.20), 1: (0.40, -0.20), 2: (0.40, 0.20), 3: (-0.40, 0.20), 4: (0.0, -0.22), 5: (0.0, 0.22)}   # centro de cada marcador (4 esquinas + 2 al medio de los lados largos), respecto del centro de la mesa (m)
ANCHO, ALTO, FOVY = 640, 480, 60.0                             # resolución de la cámara (px) y campo de visión vertical (grados), como una webcam común


def texturas():                                                # crea los PNG de los marcadores y del ajedrez (una sola vez)
    TEX.mkdir(parents=True, exist_ok=True)                     # carpeta
    d = cv2.aruco.getPredefinedDictionary(DICC)                # diccionario
    for i in MAPA:                                             # cada marcador
        img = cv2.aruco.generateImageMarker(d, i, 240)         # marcador de 240 px
        img = cv2.copyMakeBorder(img, 40, 40, 40, 40, cv2.BORDER_CONSTANT, value=255)   # borde blanco de 1/6 del lado (zona de silencio)
        cv2.imwrite(str(TEX / f"aruco_{i}.png"), cv2.cvtColor(img, cv2.COLOR_GRAY2RGB))   # PNG en color
    a = np.kron((np.indices((7, 10)).sum(0) % 2) * 255, np.ones((60, 60))).astype(np.uint8)   # ajedrez de 7×10 cuadros de 60 px
    a = cv2.copyMakeBorder(a, 60, 60, 60, 60, cv2.BORDER_CONSTANT, value=255)   # borde blanco
    cv2.imwrite(str(TEX / "ajedrez.png"), cv2.cvtColor(a, cv2.COLOR_GRAY2RGB))   # PNG


def mjcf(escena, cam_pos, cam_mira, tablero=None):             # MJCF de la sala A vista por la cámara (posiciones de la escena F3)
    texturas()                                                 # asegura las texturas
    m, t, p = (escena.poses[k]["pos"] for k in ("mesa", "taza", "pelota"))   # mesa, taza y pelota (m)
    f = np.asarray(cam_mira, float) - np.asarray(cam_pos, float); f /= np.linalg.norm(f)   # dirección de la mirada
    x = np.cross(f, [0, 0, 1.0]); x /= np.linalg.norm(x); y = np.cross(x, f)   # ejes de la cámara: x a la derecha, y hacia arriba (MuJoCo mira por −z)
    tex = "".join(f'<texture name="t{i}" type="2d" file="{TEX / f"aruco_{i}.png"}"/><material name="m{i}" texture="t{i}"/>' for i in MAPA)   # marcadores
    tex += f'<texture name="taj" type="2d" file="{TEX / "ajedrez.png"}"/><material name="maj" texture="taj"/>'   # ajedrez
    s = MARCA_M * (320 / 240) / 2                              # semilado de la pegatina con borde (m): el negro (240 px de 320) mide MARCA_M
    pegatinas = "".join(f'<geom type="box" size="{s} {s} 0.0005" pos="{m[0] + cx} {m[1] + cy} {m[2] + 0.0005}" material="m{i}"/>' for i, (cx, cy) in MAPA.items())   # sobre el tablero
    aj = ""                                                    # tablero de ajedrez para calibrar (opcional)
    if tablero is not None:                                    # (pos, euler) del tablero
        aj = f'<body pos="{tablero[0][0]} {tablero[0][1]} {tablero[0][2]}" euler="{tablero[1][0]} {tablero[1][1]} {tablero[1][2]}"><geom type="box" size="{0.03 * 12 / 2} {0.03 * 9 / 2} 0.001" material="maj"/></body>'   # 12×9 cuadros de 3 cm con borde
    return f"""<mujoco><compiler angle="degree"/><visual><global offwidth="{ANCHO}" offheight="{ALTO}"/><headlight ambient="0.45 0.45 0.45" diffuse="0.5 0.5 0.5"/></visual>
<asset>{tex}</asset><worldbody><light pos="2.2 2.2 2.6" dir="0.2 0.1 -1"/>
<geom type="plane" pos="2.5 2.5 0" size="3 3 0.1" rgba="0.42 0.42 0.45 1"/>
<geom type="box" pos="{m[0]} {m[1]} {m[2] - 0.02}" size="0.5 0.3 0.02" rgba="0.55 0.38 0.22 1"/>
<geom type="cylinder" pos="{t[0]} {t[1]} {t[2] + 0.05}" size="0.04 0.05" rgba="0.85 0.12 0.12 1"/>
<geom type="sphere" pos="{p[0]} {p[1]} {p[2]}" size="0.06" rgba="0.95 0.55 0.1 1"/>
{pegatinas}{aj}
<camera name="cam" pos="{cam_pos[0]} {cam_pos[1]} {cam_pos[2]}" xyaxes="{x[0]} {x[1]} {x[2]} {y[0]} {y[1]} {y[2]}" fovy="{FOVY}"/>
</worldbody></mujoco>"""                                       # escena completa


class CamaraVirtual:                                           # dibuja lo que vería una webcam montada en la máquina
    def __init__(self, escena, cam_pos=None, cam_mira=None):   # pose de la cámara (m)
        self.escena = escena                                   # escena F3 (de ahí salen las posiciones de los objetos)
        mq = escena.maquina                                    # máquina
        self.cam_pos = np.array(cam_pos if cam_pos is not None else (mq[0] + 0.05, mq[1] - 0.15, 1.40))   # cámara en la «cabeza» de la máquina (m)
        self.cam_mira = np.array(cam_mira if cam_mira is not None else (escena.poses["mesa"]["pos"][0], escena.poses["mesa"]["pos"][1], 0.75))   # mira al centro de la mesa

    def foto(self, tablero=None, ruido=2.0, semilla=0):        # imagen RGB (alto × ancho × 3, uint8) con ruido de sensor
        m = mujoco.MjModel.from_xml_string(mjcf(self.escena, self.cam_pos, self.cam_mira, tablero))   # escena
        d = mujoco.MjData(m); mujoco.mj_forward(m, d)          # estado
        r = mujoco.Renderer(m, ALTO, ANCHO); r.update_scene(d, "cam")   # cámara
        img = r.render().astype(np.float32)                    # dibujo
        r.close()                                              # libera el contexto gráfico
        if ruido:                                              # ruido gaussiano del sensor (niveles de gris)
            img += np.random.default_rng(semilla).normal(0, ruido, img.shape)   # ruido
        return np.clip(img, 0, 255).astype(np.uint8)           # imagen final

    def fotos_calibracion(self, n=14, semilla=1):              # el ajedrez en varias poses frente a la cámara (como al calibrar una webcam)
        rng = np.random.default_rng(semilla)                   # poses repetibles
        f = (self.cam_mira - self.cam_pos) / np.linalg.norm(self.cam_mira - self.cam_pos)   # dirección de la mirada
        fotos = []                                             # imágenes
        for _ in range(n):                                     # cada pose
            centro = self.cam_pos + f * rng.uniform(0.45, 0.8) + rng.uniform(-0.08, 0.08, 3)   # delante de la cámara (m)
            az = np.degrees(np.arctan2(f[1], f[0]))            # azimut de la mirada
            el = np.degrees(np.arcsin(f[2]))                   # elevación de la mirada
            euler = (90 + el + rng.uniform(-25, 25), rng.uniform(-25, 25), az - 90 + rng.uniform(-20, 20))   # tablero casi de frente, inclinado al azar (grados)
            fotos.append(self.foto(tablero=(centro, euler), semilla=int(rng.integers(1e6))))   # foto
        return fotos                                           # lista de imágenes

    # Verdad del simulador: SOLO para evaluar (nunca entra a la percepción)

    def verdad(self):                                          # posiciones e intrínsecos reales, para medir el error
        fy = ALTO / 2 / np.tan(np.radians(FOVY) / 2)           # foco vertical ideal (px)
        return {"K": [[fy, 0, ANCHO / 2], [0, fy, ALTO / 2], [0, 0, 1]], "cam_pos": self.cam_pos.tolist(),   # intrínsecos y pose
                "taza_centro_base": self.escena.poses["taza"]["pos"].tolist(), "taza_R": 0.04, "taza_alto": 0.10,   # taza
                "pelota_centro": self.escena.poses["pelota"]["pos"].tolist(), "pelota_R": 0.06,   # pelota
                "mesa_z": float(self.escena.poses["mesa"]["pos"][2])}   # plano de la mesa (m)
