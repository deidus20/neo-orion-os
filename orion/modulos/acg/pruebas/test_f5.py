"""test_f5.py — F5: control híbrido (CTRL-01), supervisor M0–M4 y recuperación (capítulos 13 y 26)."""   # qué es

# Preparar las herramientas

import sys                                                     # rutas de importación
from pathlib import Path                                       # rutas

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))   # deja importar «acg»
from acg.escena import Escena                                  # escena F3
from acg import hibrido                                        # lazo F5


def lazo(**kw):                                                # lazo nuevo sobre el bloque ρ = 0,7, α = 60°
    e = Escena()                                               # escena
    e.seleccionar("taza", "taza_lado", 0.7, 60)                # bloque de la taza
    return hibrido.Lazo(e, **kw)                               # lazo con las opciones pedidas


def test_ctrl01_nominal():                                     # PID + física sigue el plan y llega
    L = lazo(); L.correr(5.0)                                  # 5 s simulados
    m = L.metricas()                                           # métricas CTRL-01
    assert m["rms_seguimiento_m"] < 0.002 and m["error_final_m"] < 0.001   # RMS < 2 mm y error final < 1 mm
    assert m["modos"] == ["M0"] and m["saturacion_pct"] == 0 and m["Mp_pct"] < 5   # sin cambios de modo, sin saturar, Mp < 5 %


def test_integral_corrige_carga_no_modelada():                 # la lección de Bajo Control: la I quita el error estacionario
    con_i = lazo(); con_i.cargar_masa(1.0); con_i.correr(5.0)  # PID con 1 kg que el modelo nominal no conoce
    sin_i = lazo(Ki=(0,) * 6); sin_i.cargar_masa(1.0); sin_i.correr(5.0)   # mismo caso sin integral (PD)
    assert con_i.metricas()["error_final_m"] < 0.003           # con integral: < 3 mm
    assert sin_i.metricas()["error_final_m"] > 0.01            # sin integral: se queda lejos
    assert sin_i.modo == "M4" and any("recuperación fallida" in t for _, t in sin_i.eventos)   # M3 no lo arregla en 2 s → M4


def test_recuperacion_tras_empujon_lateral():                  # M0 → M3 → M0
    L = lazo(); L.correr(5.0)                                  # llega al bloque
    L.perturbar((0, 25, 0), 0.3); L.correr(2.0)                # empujón lateral de 25 N por 0,3 s
    textos = [t for _, t in L.eventos]                         # eventos del supervisor
    assert any("M0 → M3" in t for t in textos) and any("M3 → M0" in t for t in textos)   # entró y salió de recuperación
    vuelta = next(t for t, x in L.eventos if "M3 → M0" in x)   # instante de la vuelta (s)
    assert vuelta - 5.0 < 1.0 and L.metricas(6.5)["error_final_m"] < 0.005   # recupera en < 1 s y queda a < 5 mm


def test_proteccion_ante_choque():                             # empujón hacia la mesa → M4 y pose congelada
    L = lazo(); L.correr(5.0)                                  # llega
    L.perturbar((0, 0, -60), 0.3); L.correr(1.0)               # empujón hacia abajo de 60 N
    assert L.modo == "M4" and L.p_fija is not None             # protección con la pose congelada
    assert L.pedir_modo("M0") and L.modo == "M0"               # rearme manual explícito


def test_modos_neuronales_pendientes_f6():                     # M1 y M2 no se simulan falsamente
    L = lazo()                                                 # lazo nuevo
    assert not L.pedir_modo("M1") and not L.pedir_modo("M2")   # rechazados
    assert L.modo == "M0" and all("pendiente de F6" in t for _, t in L.eventos)   # sigue en M0 y queda explicado
