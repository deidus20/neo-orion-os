"""test_f7.py — F7: percepción con una cámara RGB (calibración, pose, taza, pelota, procedencia, brazo con lo percibido)."""   # qué es

# Preparar las herramientas

import subprocess                                              # proceso aparte para revisar importaciones
import sys                                                     # rutas
from pathlib import Path                                       # rutas

import numpy as np                                             # vectores
import pytest                                                  # marco de pruebas

AQUI = Path(__file__).resolve().parents[1]                     # carpeta del módulo
sys.path.insert(0, str(AQUI))                                  # deja importar «acg»
from acg.escena import Escena                                  # F3
from acg import camara_virtual as C, percepcion as P, brazo    # cámara virtual, percepción, brazo


@pytest.fixture(scope="module")                                # se calcula una vez para todas las pruebas del archivo
def calib():                                                   # calibración con el ajedrez
    return P.calibrar(C.CamaraVirtual(Escena()).fotos_calibracion(20))   # 20 fotos


def mapa_de(e):                                                # mapa de marcadores (especificado al instalarlos)
    m = e.poses["mesa"]["pos"]                                 # centro de la mesa
    return {i: (m[0] + cx, m[1] + cy, m[2] + 0.001) for i, (cx, cy) in C.MAPA.items()}   # centros (m)


def test_percepcion_no_usa_el_simulador():                     # la percepción no importa MuJoCo ni la escena
    codigo = "import sys; sys.path.insert(0, '.'); import acg.percepcion; print('mujoco' in sys.modules, 'acg.escena' in sys.modules)"   # revisa los módulos cargados
    out = subprocess.run([sys.executable, "-c", codigo], cwd=AQUI, capture_output=True, text=True).stdout.split()   # en un proceso limpio
    assert out == ["False", "False"]                           # ni MuJoCo ni la escena


def test_calibracion(calib):                                   # intrínsecos cercanos a los reales
    K = np.array(C.CamaraVirtual(Escena()).verdad()["K"])      # verdad (solo para evaluar)
    assert calib["vistas"] >= 6 and calib["rms_px"] < 1.0      # suficientes vistas y error de reproyección < 1 px
    assert abs(calib["K"][0, 0] / K[0, 0] - 1) < 0.02 and abs(calib["K"][1, 1] / K[1, 1] - 1) < 0.02   # foco dentro del 2 %


def test_percepcion_caso_biblia(calib):                        # errores en el caso base
    real = Escena(); cam = C.CamaraVirtual(real); V = cam.verdad()   # mundo y cámara
    r = P.percibir(cam.foto(), calib, mapa_de(real), C.MARCA_M, real.poses["mesa"]["pos"][2])   # solo la imagen
    assert np.linalg.norm(r["pose"]["centro_w"] - V["cam_pos"]) < 0.01   # cámara < 1 cm
    t, b = r["taza"], r["pelota"]                              # estimaciones
    assert np.linalg.norm(np.array(t["centro_base"]) - V["taza_centro_base"]) < 0.01 and abs(t["R"] - 0.04) < 0.005 and abs(t["alto"] - 0.10) < 0.01   # taza
    assert np.linalg.norm(np.array(b["centro"]) - V["pelota_centro"]) < 0.02 and abs(b["R"] - 0.06) < 0.005   # pelota


def test_procedencia_y_brazo_con_lo_percibido(calib):          # observada/estimada/recordada/imaginada y el brazo en el mundo verdadero
    real = Escena(); cam = C.CamaraVirtual(real)               # mundo verdadero
    r = P.percibir(cam.foto(), calib, mapa_de(real), C.MARCA_M, real.poses["mesa"]["pos"][2])   # percepción
    cree = Escena(); cree.seleccionar("taza", "taza_lado", 0.7, 60); cree.aplicar_percepcion(r)   # creencia
    cree.imaginados.add("caja")                                # una hipótesis (F8) para probar la etiqueta
    proc = {m["objeto"]: {l["proc"] for l in m["lineas"]} for m in cree.exportar()["mallas"]}   # procedencias por objeto
    assert proc["taza"] == {"observada", "estimada"}           # cara visible observada; la de atrás, completada por el modelo
    assert proc["caja"] == {"imaginada"} and proc["lavadora"] == {"recordada"}   # hipótesis y memoria
    res = brazo.aproximar(cree, escena_real=real)              # plan con lo percibido, física verdadera
    assert res["ok"] and not res["choques_dinamicos"] and -0.003 < res["holgura_real_m"] < 0.006   # toca la taza VERDADERA (−3 … +6 mm)


def test_swe_detecta_lo_que_la_camara_ve_movido(calib):        # la cámara corrige la memoria (SWE-02 con percepción real)
    cree = Escena()                                            # la máquina recuerda la taza en (2,40; 2,40)
    real = Escena(); real.mover_objeto("taza", 2.55, 2.45)     # pero alguien la movió 16 cm
    r = P.percibir(C.CamaraVirtual(real).foto(), calib, mapa_de(real), C.MARCA_M, real.poses["mesa"]["pos"][2])   # foto
    cree.aplicar_percepcion(r)                                 # se aplica lo visto
    assert cree.mundo.cambios_detectados and cree.mundo.cambios_detectados[-1][1] == "taza"   # cambio detectado
    assert np.linalg.norm(cree.poses["taza"]["pos"][:2] - [2.55, 2.45]) < 0.015   # memoria corregida con lo VISTO (< 1,5 cm)
