"""test_f3.py — F3: pruebas GEO-01 completas y del entorno matemático (capítulos 08, 09, 26 y 37)."""   # qué es

# Preparar las herramientas

import math                                                    # pi y comparaciones
import sys                                                     # rutas de importación
from pathlib import Path                                       # rutas

import numpy as np                                             # vectores

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))   # deja importar «acg»
from acg.escena import Escena                                  # la escena de F3


def puntos(e, parche):                                         # todos los vértices de las aristas de un parche
    m = next(x for x in e.exportar()["mallas"] if x["id"] == parche)   # la malla exportada
    return np.array([p for l in m["lineas"] for p in l["p"]]), m   # vértices y la malla


def test_mallas_adheridas_y_curvas():                          # la taza se dibuja SOBRE el cilindro real (bloques curvos)
    e = Escena()                                               # escena nueva
    p, m = puntos(e, "taza_lado")                              # vértices de la taza
    eje = np.array(e.poses["taza"]["pos"][:2])                 # eje del cilindro en el plano
    r = np.linalg.norm(p[:, :2] - eje, axis=1)                 # distancia de cada vértice al eje
    assert np.allclose(r, 0.04, atol=1e-4)                     # todos a R = 0,04 m (± 0,1 mm del redondeo de exportación)
    assert m["nivel"] == "S4_activo" and len(m["lineas"]) >= 2 * 8   # activa y subdividida (más bloques por curvatura)
    piso, _ = puntos(e, "piso_A")                              # vértices del piso de la sala A
    assert np.allclose(piso[:, 2], 0)                          # el piso queda pegado al plano z = 0


def test_color_por_distancia_y_sin_relleno():                  # solo aristas; el color sale de la distancia
    e = Escena()                                               # escena nueva
    m = e.exportar()["mallas"][0]                              # una malla cualquiera
    assert set(m) == {"id", "objeto", "forma", "nivel", "zona", "confirmado", "lineas"}   # no hay caras (sin relleno)
    l = m["lineas"][0]                                         # una arista
    c = e.origen_mut()                                         # origen de distancias
    for p, d in zip(l["p"], l["d"]):                           # cada vértice
        assert math.isclose(d, np.linalg.norm(np.array(p) - c), abs_tol=2e-3)   # D = ||p − c|| (m)


def test_anclaje_independiente_de_la_camara_y_de_la_maquina():   # la geometría vive en el mundo, no en la pantalla
    e = Escena()                                               # escena nueva
    p1, m1 = puntos(e, "taza_lado")                            # vértices de la taza
    e.mover_maquina(2.0, 1.8)                                  # la máquina (y la cámara que la sigue) se mueve
    p2, m2 = puntos(e, "taza_lado")                            # vértices otra vez
    assert np.allclose(p1, p2)                                 # misma geometría: no se movió con la cámara
    assert m1["lineas"][0]["c"] != m2["lineas"][0]["c"] or m1["lineas"][0]["d"] != m2["lineas"][0]["d"]   # cambia la distancia y el color, no la identidad
    e.mover_objeto("taza", 2.50, 2.40)                         # se corre la taza 10 cm en x
    p3, _ = puntos(e, "taza_lado")                             # vértices nuevos
    assert np.allclose(p3 - p2, [0.10, 0, 0], atol=1e-9)       # la malla acompaña a la taza


def test_zonas_activar_comprimir_purgar_reconstruir():          # SWE aplicado a las salas
    e = Escena()                                               # escena nueva (máquina en A)
    assert e.estado_zona["A"] == "S4_activo" and e.estado_zona["C"] == "S1_anclado"   # A activa, C solo índice
    e.mover_maquina(12, 2.5); e.avanzar(1)                     # va a la sala C
    assert e.estado_zona["A"] == "S2_comprimido" and e.estado_zona["C"] == "S4_activo"   # A comprimida
    assert e.mundo.objetos["mesa"].malla is None               # la mesa soltó su malla (memoria liberada)
    e.avanzar(25)                                              # pasan 25 s sin ver A (TTL = 20 s)
    assert e.estado_zona["A"] == "S0_purgado"                  # A purgada
    assert not any(m["zona"] == "A" and m["objeto"].startswith("piso") for m in e.exportar()["mallas"])   # sin geometría de piso
    e.mover_maquina(1.5, 2.5)                                  # vuelve
    assert e.estado_zona["A"] == "S4_activo" and e.reconstrucciones["A"] == 1   # reconstruida una vez
    mesa = e.mundo.objetos["mesa"]                             # la mesa reconstruida
    assert mesa.confirmado and mesa.ultima_obs_s == e.mundo.reloj.t   # confirmada SOLO porque la cámara virtual la volvió a ver ahora
    e.mover_maquina(12, 2.5); e.avanzar(1)                     # se va otra vez
    assert not mesa.confirmado                                 # fuera de la vista: memoria, no observación


def test_ancla_temporal_fuera_de_la_zona():                    # el ciclo de la lavadora sigue sin simularse
    e = Escena()                                               # máquina en A, lavadora en C
    a = next(x for x in e.exportar()["anclas"] if x["id"] == "EVT-LAV")   # su ancla
    assert a["estado"] == "scheduled" and a["restante_s"] == 90   # programada, faltan 90 s
    assert e.mundo.objetos["lavadora"].estado == "S3_predictivo"   # fuera de la burbuja: predictiva
    e.avanzar(90)                                              # pasa el tiempo
    a = next(x for x in e.exportar()["anclas"] if x["id"] == "EVT-LAV")   # de nuevo
    assert a["estado"] == "due" and a["restante_s"] == 0       # toca verificar (no «terminado»)


def test_radial_interno_y_mut():                               # ρ, α sobre la superficie y sectores alrededor de la máquina
    e = Escena()                                               # escena nueva
    s = e.seleccionar("taza", "taza_lado", 0.7, 60)            # bloque de la taza
    assert s["curvaturas"] == [25.0, 0.0] and s["orden"]["mode"] == "simulation_only"   # 1/R y orden solo simulación
    eje = np.array(e.poses["taza"]["pos"][:2])                 # eje de la taza
    for anillo in e.radial():                                  # anillos y rayos del círculo local
        r = np.linalg.norm(np.array(anillo)[:, :2] - eje, axis=1)   # distancia al eje
        assert np.allclose(r, 0.04, atol=1e-4)                 # quedan sobre la taza (± 0,1 mm de redondeo)
    assert np.isclose(np.linalg.norm(s["normal_w"]), 1)        # normal unitaria
    g = e.geometria_mut()                                      # MUT
    assert [x["letra"] for x in g["sectores"]] == list("ABCDEFGHIJKL")   # doce sectores
    A0 = np.array(g["sectores"][0]["hasta"]) - np.array(g["centro"])   # dirección de A sin giro
    e.mover_maquina(1.5, 2.5, yaw=90)                          # la máquina gira 90°
    A1 = np.array(e.geometria_mut()["sectores"][0]["hasta"]) - np.array(e.geometria_mut()["centro"])   # dirección de A girada
    assert np.allclose(A0, [2.2, 0, 0]) and np.allclose(A1, [0, 2.2, 0], atol=1e-9)   # A siempre al frente de la máquina
