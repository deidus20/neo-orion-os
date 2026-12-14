"""test_f8.py — F8: imaginación matemática. Caminos vectoriales correctos, viabilidad física simulada, registro solo en candidatas."""   # qué es

# Preparar las herramientas

import math                                                    # pi
import sys                                                     # rutas
from pathlib import Path                                       # rutas

import numpy as np                                             # vectores
import pytest                                                  # pruebas

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))   # deja importar «acg»
from acg.escena import Escena                                  # escena F3
from acg import imaginacion as Im                              # imaginación F8


# Geometría de los caminos

def test_circulo_bezier_radio():                               # 4 Béziers con k = 0,5523 aproximan un círculo con error < 0,03 %
    P = Im.circulo(0.05, n=64)                                 # radio 5 cm
    r = np.linalg.norm(P, axis=1)                              # radio de cada punto (m)
    assert np.abs(r - 0.05).max() < 0.05 * 3e-4                # error máximo < 15 µm
    assert np.allclose(P[0], P[-1], atol=1e-9)                 # cerrado


def test_svg_triangulo():                                      # M/L/Z en mm → m, centrado y con el eje y invertido
    P = Im.svg("M 0 0 L 60 0 L 30 52 Z")                       # triángulo de 60 mm de base
    assert abs((P[:, 0].max() - P[:, 0].min()) - 0.060) < 1e-9   # base 60 mm
    assert abs((P[:, 1].max() - P[:, 1].min()) - 0.052) < 1e-9   # alto 52 mm
    assert np.allclose(P.mean(axis=0), 0, atol=1e-12)          # centrado
    assert np.allclose(P[0], P[-1])                            # Z cierra la figura


def test_funcion_segura():                                     # ecuaciones evaluadas sin «eval» de Python
    P = Im.funcion("0.1*t", "0.02*sin(2*pi*t)", n=5)           # media onda completa
    assert np.allclose(P[:, 0], [0, 0.025, 0.05, 0.075, 0.1])  # x lineal
    assert abs(P[1, 1] - 0.02) < 1e-12                         # pico en t = 0,25
    with pytest.raises(Exception):                             # código arbitrario rechazado
        Im.funcion("__import__('os').system('ls')", "t")       # intento de inyección


def test_distancia_a_camino():                                 # error de forma = distancia a la poligonal
    P = np.array([[0, 0, 0], [1, 0, 0.0]])                     # segmento en x
    R = np.array([[0.5, 0.003, 0], [2, 0, 0.0]])               # 3 mm al lado; 1 m más allá del extremo
    assert np.allclose(Im.distancia_a_camino(R, P), [0.003, 1.0])   # resultado exacto


# Biblioteca y novedad

def test_novedad_y_proteccion():                               # lo conocido no se imagina; la fundamental no se puede escribir
    assert Im.novedad({"tipo": "dibujar", "figura": "segmento", "escala_m": 0.10}) == 0.0   # dentro del rango validado
    assert Im.novedad({"tipo": "dibujar", "figura": "segmento", "escala_m": 0.30}) > 0.2    # fuera del rango
    assert Im.novedad({"tipo": "dibujar", "figura": "espiral", "escala_m": 0.05}) >= 0.6    # figura nueva
    with pytest.raises(PermissionError):                       # escribir en la fundamental está prohibido
        Im._escribir(Im.FUNDAMENTAL / "intruso.json", "{}")    # intento
    assert not (Im.FUNDAMENTAL / "intruso.json").exists()      # no quedó nada
    assert Im.verificar_fundamental()                          # huellas iguales al manifiesto


# Simulación física

def test_segmento_fundamental_valido():                        # la habilidad fundamental «trazar_segmento» se cumple en MuJoCo
    e = Escena()                                               # escena por defecto
    c = {"inclinacion_grados": 0.0, "horario": False, "inicio_grados": 0.0, "duracion_s": 4.0, "presion_m": 0.001}   # parámetros obvios
    r = Im.simular(e, {"tipo": "dibujar", "figura": "segmento", "escala_m": 0.10, "centro_w": [2.25, 2.50, 0.75]}, c)   # simula
    assert r["viable"], r["motivos"]                           # pasa todos los criterios
    assert r["metricas"]["trazo_rms_mm"] < 3.0                 # forma < 3 mm
    assert r["metricas"]["contacto_pct"] >= 80                 # deja marca
    assert "M4" not in r["metricas"]["modos"]                  # sin protección


def test_imaginar_circulo_registra_candidata(tmp_path, monkeypatch):   # el ciclo completo escribe solo en candidatas
    monkeypatch.setattr(Im, "CANDIDATAS", tmp_path / "candidatas")   # carpeta temporal (no ensucia el repo)
    antes = Im.huellas_fundamental()                           # huellas antes
    tarea = {"tipo": "dibujar", "figura": "circulo", "escala_m": 0.05, "centro_w": [2.25, 2.62, 0.75]}   # círculo de 5 cm
    reg, res = Im.imaginar(Escena(), tarea, n=4, ident="prueba-circulo")   # imagina
    assert reg["estado"] == "simulada-viable"                  # hay al menos un candidato físico
    elegido = reg["candidatos"][reg["elegido"]]                # el elegido
    assert elegido["metricas"]["trazo_rms_mm"] < 3.0 and elegido["metricas"]["fuerza_max_N"] < 25   # criterios
    assert any(not c["viable"] for c in reg["candidatos"])     # y también sabe rechazar
    assert (tmp_path / "candidatas" / "prueba-circulo.json").exists()   # registrada como candidata
    assert Im.huellas_fundamental() == antes                   # la fundamental no cambió
    reg2, _ = Im.imaginar(Escena(), tarea, n=4, guardar=False, ident="otra")   # la misma tarea otra vez
    assert reg2["estado"].startswith("conocida")               # ya no se gasta cómputo


def test_rodear_depende_de_la_posicion(tmp_path, monkeypatch): # la misma secuencia 3D: rechazada de cerca, viable desde más atrás
    monkeypatch.setattr(Im, "CANDIDATAS", tmp_path)            # carpeta temporal
    tarea = {"tipo": "rodear", "figura": "taza", "escala_m": 0.06, "altura_m": 0.16, "arco_grados": 120}   # arco alrededor de la taza
    cerca = Escena(); cerca.mover_maquina(1.75, 2.4)           # máquina a 0,65 m de la taza
    lejos = Escena(); lejos.mover_maquina(1.6, 2.4)            # máquina a 0,80 m
    assert Im.imaginar(cerca, tarea, n=6, ident="c")[0]["estado"] == "rechazada"   # se abstiene: el brazo choca con su columna
    assert Im.imaginar(lejos, tarea, n=6, ident="l")[0]["estado"] == "simulada-viable"   # viable
