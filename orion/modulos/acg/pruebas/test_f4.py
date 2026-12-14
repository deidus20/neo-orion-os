"""test_f4.py — F4: el brazo virtual llega al bloque elegido de la taza (capítulos 12, 14 y 37)."""   # qué es

# Preparar las herramientas

import sys                                                     # rutas de importación
from pathlib import Path                                       # rutas

import numpy as np                                             # vectores
import pytest                                                  # marco de pruebas

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))   # deja importar «acg»
from acg.escena import Escena                                  # escena de F3
from acg import brazo                                          # brazo de F4


@pytest.mark.parametrize("rho,alfa", [(0.7, 60), (0.0, 0), (1.0, 180), (0.5, 270)])   # varios bloques del círculo local
def test_aproximacion_al_bloque(rho, alfa):                    # IK + trayectoria + simulación sin choques
    e = Escena()                                               # escena nueva (máquina a ~0,9 m de la taza)
    e.seleccionar("taza", "taza_lado", rho, alfa)              # bloque y coordenada radial interna
    r = brazo.aproximar(e)                                     # F4 completo
    assert r["ok"] and r["distancia_hombro_m"] < 0.95 * r["alcance_m"]   # dentro del alcance útil
    assert r["ik_toque"]["error_pos_m"] < 5e-4 and r["ik_toque"]["error_ang_grados"] < 0.5   # IK: < 0,5 mm y < 0,5°
    assert r["ik_previo"]["en_limites"] and r["ik_toque"]["en_limites"]   # dentro de los límites articulares
    assert not r["choques_cinematicos"] and not r["choques_dinamicos"]   # sin choques con mesa, taza, pelota ni columna
    assert r["error_final_m"] < 0.01 and r["angulo_final_grados"] < 1.0   # servo P con gravedad: < 1 cm y < 1° (F5 quita el error estacionario)
    assert -0.003 < r["holgura_m"] < 0.01                      # la punta queda pegada a la superficie (sin atravesarla más de 3 mm)


def test_fuera_de_alcance_no_se_intenta():                     # «considera distancia»: no fuerza una postura imposible
    e = Escena()                                               # escena nueva
    e.seleccionar("taza", "taza_lado", 0.7, 60)                # bloque elegido
    e.mover_maquina(0.6, 2.5)                                  # la máquina se aleja 1,8 m
    r = brazo.aproximar(e)                                     # intento
    assert not r["ok"] and "alcance" in r["error"]             # lo rechaza y explica por qué


def test_min_jerk_suave():                                     # la trayectoria parte y llega con velocidad cero
    q = brazo.min_jerk(np.zeros(6), np.ones(6), 101)           # 101 puntos de 0 a 1 rad
    v = np.diff(q, axis=0)                                     # velocidad discreta
    assert np.allclose(q[0], 0) and np.allclose(q[-1], 1)      # extremos exactos
    assert abs(v[0, 0]) < 1e-3 and abs(v[-1, 0]) < 1e-3        # arranca y frena suave
