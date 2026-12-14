"""test_f6.py — F6: redes reales, Scheduler, autoridad progresiva, fuera de distribución y M4 físico (capítulos 05, 13, 14 y 26)."""   # qué es

# Preparar las herramientas

import sys                                                     # rutas
from pathlib import Path                                       # rutas

import numpy as np                                             # vectores
import pytest                                                  # marco de pruebas

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))   # deja importar «acg»
from acg.escena import Escena                                  # F3
from acg import inteligencia as I, neuronal as N               # F6

POL = N.RedNumpy.cargar("politica_m1")                         # política entrenada (M1)
RES = N.Conjunto.cargar("residual")                            # conjunto residual entrenado (M2)


def lazo(modo="M0", **kw):                                     # lazo F6 sobre un bloque no usado al entrenar
    e = Escena(); e.seleccionar("taza", "taza_lado", 0.6, 30)  # ρ 0,6, α 30°
    L = I.LazoInteligente(e, red_m1=POL, conjunto_m2=RES, semilla=99, ruido_rad=2e-4, **kw)   # mismas condiciones
    if modo != "M0":                                           # modo pedido
        assert L.pedir_modo(modo)                              # se acepta (hay red cargada)
    return L                                                   # listo


def test_redes_reales_cargadas():                              # pesos de verdad, con huella
    assert POL.parametros() > 10000 and all(r.parametros() > 4000 for r in RES.redes)   # miles de pesos aprendidos
    assert len({r.huella() for r in RES.redes}) == 3           # tres redes distintas (otra semilla)
    assert POL(np.zeros(36)).shape == (6,)                     # la política da 6 torques


def test_sin_red_no_hay_modo_neuronal():                       # no se finge M1/M2
    e = Escena(); e.seleccionar("taza", "taza_lado", 0.6, 30)  # escena
    L = I.LazoInteligente(e)                                   # sin redes
    assert not L.pedir_modo("M1") and not L.pedir_modo("M2") and L.modo == "M0"   # rechazados


def test_scheduler_no_usa_la_red_si_la_matematica_basta():     # caso nominal: la red no se evalúa
    a = lazo(); a.correr(5)                                    # M0
    b = lazo("M2", planificar=True); b.correr(5)               # M2 con Scheduler
    assert b.recursos()["red_evaluaciones"] == 0               # cero evaluaciones de la red
    assert abs(a.metricas()["rms_seguimiento_m"] - b.metricas()["rms_seguimiento_m"]) < 5e-5   # misma precisión que M0


def test_hibrido_resuelve_lo_que_la_matematica_no():           # carga de 2 kg no modelada
    m0 = lazo(carga_kg=2.0); m0.correr(7)                      # matemático solo
    m2 = lazo("M2", carga_kg=2.0); m2.correr(7)                # híbrido con Scheduler
    assert "M4" in m0.metricas()["modos"]                      # M0 no puede y termina en protección
    assert m2.metricas()["error_final_m"] < 0.002 and "M4" not in m2.metricas()["modos"]   # M2 llega a < 2 mm
    a = np.array([x["alfa"] for x in m2.registro])             # autoridad α en el tiempo
    assert np.abs(np.diff(a)).max() <= 5 * m2.dt + 1e-9        # transferencia progresiva: sin saltos de autoridad


def test_fuera_de_lo_entrenado_devuelve_el_mando():            # 3 kg: la red no se usa a ciegas
    L = lazo("M2", carga_kg=3.0); L.correr(9)                  # 9 s
    assert any("fuera de lo entrenado" in t for _, t in L.eventos)   # detecta la situación nueva
    assert L.modo == "M4"                                      # sin autoridad neuronal, la matemática no puede: protección


def test_m4_fisico_viable():                                   # parada categoría 1: detener, retirarse, frenar, sin torque
    L = lazo(); L.correr(5); L.perturbar((0, 0, -60), 0.3); L.correr(3)   # empujón contra la mesa
    s = L.m4                                                   # datos de la parada
    assert L.modo == "M4" and s["fase"] == "freno" and s["viable"]   # terminó frenado
    assert s["t_detencion"] < 0.5 and s["pico_torque"] < 80    # se detiene en < 0,5 s sin saturar los motores
    assert s["fuerza_final"] < 1.0                             # se retiró: ya no aprieta la mesa (N)
    assert s["torque_freno"] < L.freno_nm and min(s["margen_freno"]) > 0   # el freno sostiene con margen (N·m)
    assert np.abs(L.d.qvel[:6]).max() < 1e-3 and np.allclose(L.d.ctrl[:6], 0)   # quieto y sin torque de motor
    assert L.pedir_modo("M0"); L.correr(3)                     # rearme
    assert L.metricas(L.registro[-1]["t"] - 0.5)["error_final_m"] < 0.001   # termina la tarea (< 1 mm)


# Paridad: la red exportada a NumPy da lo mismo que en PyTorch (requisito «exportar política compacta tras pruebas de paridad»)

def test_paridad_numpy_pytorch():                              # misma red, dos motores de cálculo
    torch = pytest.importorskip("torch")                       # sin PyTorch se salta (en el robot no hace falta)
    from acg import neuronal                                   # redes
    for nombre in ("politica_m1", "residual_0"):               # política y un residual
        red = neuronal.RedNumpy.cargar(nombre)                 # versión NumPy
        capas = []                                             # capas de PyTorch
        for i, (W, b) in enumerate(red.capas):                 # cada capa
            lin = torch.nn.Linear(W.shape[1], W.shape[0]).double()   # capa lineal en doble precisión
            lin.weight.data, lin.bias.data = torch.tensor(W), torch.tensor(b)   # mismos pesos
            capas += [lin] + ([torch.nn.Tanh()] if i < len(red.capas) - 1 else [])   # tanh entre capas
        modelo = torch.nn.Sequential(*capas)                   # red PyTorch
        X = np.random.default_rng(0).normal(red.x_media, red.x_desv, (500, len(red.x_media)))   # 500 entradas típicas
        y_np = np.array([red(x) for x in X])                   # NumPy
        with torch.no_grad():                                  # sin gradientes
            y_pt = modelo(torch.tensor((X - red.x_media) / red.x_desv)).numpy() * red.y_desv + red.y_media   # PyTorch
        assert np.abs(y_np - y_pt).max() < 1e-9                # diferencia < 1 nN·m: paridad
