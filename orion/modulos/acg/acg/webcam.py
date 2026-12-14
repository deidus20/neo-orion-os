"""webcam.py — F7 con una webcam REAL (Steam Deck / PC): imprimir marcadores, calibrar y percibir. Pendiente de verificación local."""   # qué es

# Preparar las herramientas

import json                                                    # guardar la calibración
import sys                                                     # argumentos
import time                                                    # pausas entre capturas
from pathlib import Path                                       # rutas

import numpy as np                                             # vectores
import cv2                                                     # OpenCV: cámara, marcadores y calibración

from . import percepcion as P                                  # la MISMA percepción que se probó con la cámara virtual

CAL = Path.home() / ".orion" / "acg" / "camara.json"           # calibración guardada de tu webcam
SALIDA = Path.home() / "Orion" / "acg" / "camara"              # imágenes y resultados


def imprimir(lado_mm=100, dpi=300):                            # PNG de los marcadores y del ajedrez a tamaño real para imprimir
    SALIDA.mkdir(parents=True, exist_ok=True)                  # carpeta
    px = int(lado_mm / 25.4 * dpi)                             # lado del marcador en píxeles a 300 dpi
    d = cv2.aruco.getPredefinedDictionary(P.DICC)              # diccionario
    for i in range(6):                                         # los 6 marcadores del mapa
        img = cv2.copyMakeBorder(cv2.aruco.generateImageMarker(d, i, px), px // 6, px // 6, px // 6, px // 6, cv2.BORDER_CONSTANT, value=255)   # con borde blanco
        cv2.imwrite(str(SALIDA / f"marcador_{i}_{lado_mm}mm.png"), img)   # PNG (imprimir al 100 %, sin «ajustar a la página»)
    c = int(30 / 25.4 * dpi)                                   # cuadro de 30 mm
    a = np.kron((np.indices((7, 10)).sum(0) % 2) * 255, np.ones((c, c))).astype(np.uint8)   # 7×10 cuadros
    cv2.imwrite(str(SALIDA / "ajedrez_30mm.png"), cv2.copyMakeBorder(a, c, c, c, c, cv2.BORDER_CONSTANT, value=255))   # ajedrez
    return str(SALIDA)                                         # dónde quedaron


def calibrar(dispositivo=0, fotos=25):                         # mueve el ajedrez impreso frente a la cámara; guarda K y distorsión
    cap = cv2.VideoCapture(dispositivo)                        # abre la webcam (0 = la primera)
    if not cap.isOpened():                                     # no hay cámara
        raise RuntimeError("no pude abrir la cámara (¿está conectada? ¿permisos de /dev/video0?)")   # error explicado
    vistas = []                                                # fotos válidas
    while len(vistas) < fotos:                                 # hasta juntar las pedidas
        ok, f = cap.read()                                     # una foto (BGR)
        if not ok:                                             # falló la lectura
            continue                                           # reintenta
        rgb = cv2.cvtColor(f, cv2.COLOR_BGR2RGB)               # a RGB
        if cv2.findChessboardCorners(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), (9, 6))[0]:   # se ve el patrón completo
            vistas.append(rgb); print(f"vista {len(vistas)}/{fotos}: cambia la inclinación del patrón", flush=True)   # avisa
            time.sleep(0.7)                                    # tiempo para mover el patrón
    cap.release()                                              # suelta la cámara
    cal = P.calibrar(vistas)                                   # misma función que con la cámara virtual
    CAL.parent.mkdir(parents=True, exist_ok=True)              # carpeta
    CAL.write_text(json.dumps({"K": cal["K"].tolist(), "dist": cal["dist"].tolist(), "rms_px": cal["rms_px"], "vistas": cal["vistas"],   # guarda
                               "fecha": time.strftime("%Y-%m-%d %H:%M")}, indent=1))   # fecha
    return cal                                                 # resultado


def percibir(mapa, lado_m=0.10, z_mesa=0.75, dispositivo=0):   # una foto real → pose, taza y pelota (mapa: centros de los marcadores en tu mesa, m)
    c = json.loads(CAL.read_text())                            # calibración guardada
    cal = {"K": np.array(c["K"]), "dist": np.array(c["dist"])} # a matrices
    cap = cv2.VideoCapture(dispositivo); ok, f = cap.read(); cap.release()   # una foto
    if not ok:                                                 # sin imagen
        raise RuntimeError("la cámara no entregó imagen")      # error explicado
    SALIDA.mkdir(parents=True, exist_ok=True); cv2.imwrite(str(SALIDA / "ultima.png"), f)   # guarda la foto como evidencia
    return P.percibir(cv2.cvtColor(f, cv2.COLOR_BGR2RGB), cal, mapa, lado_m, z_mesa)   # misma percepción


if __name__ == "__main__":                                     # uso por consola
    orden = sys.argv[1] if len(sys.argv) > 1 else ""           # comando
    if orden == "imprimir":                                    # marcadores y ajedrez
        print(imprimir())                                      # carpeta
    elif orden == "calibrar":                                  # calibración
        r = calibrar(); print({"rms_px": r["rms_px"], "vistas": r["vistas"], "K": r["K"].round(1).tolist()})   # resultado
    else:                                                      # ayuda
        print("uso: python -m acg.webcam imprimir | calibrar")  # ayuda
