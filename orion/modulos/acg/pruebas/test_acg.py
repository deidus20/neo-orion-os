"""Pruebas de la Biblia ACG (capítulo 26): SWE-01, SWE-02, SWE-03, GEO-01, GEO-02 y contratos."""   # qué es
import math                                                    # pi y comparaciones
import sys                                                     # para agregar la carpeta del módulo
from pathlib import Path                                       # rutas

import numpy as np                                             # vectores
import pytest                                                  # marco de pruebas

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))   # deja importar «acg» desde la carpeta del módulo
from acg import contratos as C, mut, swe, navegacion as nav    # piezas a probar
from acg.eventos import ColaEventos, RelojVirtual              # memoria temporal


def mundo_tres_salas():                                        # escenario de prueba: tres salas en fila
    m = swe.Mundo(residencia_s=0.0)                            # sin espera mínima para pruebas rápidas
    m.agregar_region("A", (0, 0, 0, 5, 5, 3), ["B"])           # sala A de 5×5 m
    m.agregar_region("B", (5, 0, 0, 10, 5, 3), ["A", "C"])     # sala B
    m.agregar_region("C", (10, 0, 0, 15, 5, 3), ["B"])         # sala C
    m.agregar(swe.Objeto("taza", "A", (1, 1, 0.8), puntos=100))   # taza en A
    m.agregar(swe.Objeto("maquina", "A", (4, 4, 0), puntos=100))  # máquina en A
    m.agregar(swe.Objeto("mesa", "C", (12, 2, 0), puntos=100))    # mesa en C
    return m                                                   # listo


def test_swe01_carga_y_descarga():                             # fuera de la región pierde detalle; el ancla persiste
    m = mundo_tres_salas()                                     # escenario
    m.eventos.programar("EVT-001", "expected_completion", {"duracion_s": 120}, 120, 180, "A", "maquina")   # evento en la máquina
    m.actualizar((1, 1))                                       # robot junto a la taza
    assert m.objetos["taza"].estado == "S4_activo" and m.objetos["taza"].malla is not None   # activa y con malla real
    m.actualizar((12, 2))                                      # robot en la sala C
    assert m.objetos["taza"].estado == "S1_anclado" and m.objetos["taza"].malla is None   # otra sala: sin malla (memoria liberada)
    assert m.objetos["maquina"].estado == "S3_predictivo"      # el evento la mantiene predictiva
    assert m.objetos["mesa"].estado == "S4_activo"             # la mesa se activa


def test_purgado_se_reconstruye_al_volver():                  # S0 → S4: rearma desde el índice y queda sin confirmar
    m = mundo_tres_salas(); m.ttl_purga_s = 5                  # purga rápida para la prueba
    m.actualizar((1, 1)); m.actualizar((12, 2))                # ve la taza y se va
    m.reloj.avanzar(6); m.actualizar((12, 2))                  # pasan 6 s sin ver la sala A
    assert m.objetos["taza"].estado == "S0_purgado" and m.objetos["taza"].primitiva is None   # purgada de verdad
    m.actualizar((1, 1))                                       # vuelve
    assert m.objetos["taza"].estado == "S4_activo" and not m.objetos["taza"].confirmado   # activa, pero sin confirmar


def test_histeresis_no_parpadea():                             # cerca del límite el estado no salta
    m = mundo_tres_salas()                                     # escenario
    m.actualizar((1, 1 + 1.9))                                 # taza a 1,9 m: entra (≤ 2 m)
    assert m.objetos["taza"].estado == "S4_activo"             # activa
    m.actualizar((1, 1 + 2.2))                                 # a 2,2 m: sigue (radio de salida 2,5 m)
    assert m.objetos["taza"].estado == "S4_activo"             # no parpadea
    m.actualizar((1, 1 + 2.6))                                 # a 2,6 m: sale
    assert m.objetos["taza"].estado == "S2_comprimido"         # misma sala, comprimida


def test_swe02_retorno_detecta_cambio():                       # memoria no es observación
    m = mundo_tres_salas()                                     # escenario
    m.actualizar((1, 1)); m.observar({"taza": (1, 1, 0.8)})    # ve la taza
    m.actualizar((12, 2))                                      # se va a C
    assert not m.objetos["taza"].confirmado                    # ya no está confirmada
    m.actualizar((1, 1)); m.observar({"taza": (3, 1, 0.8)})    # vuelve: alguien la movió
    assert m.cambios_detectados and m.cambios_detectados[-1][1] == "taza"   # cambio detectado
    assert np.allclose(m.objetos["taza"].pos, (3, 1, 0.8)) and m.regiones["A"].version == 1   # memoria corregida y mapa con versión nueva


def test_swe03_temporal():                                     # el evento vence, pide verificación y caduca
    q = ColaEventos(RelojVirtual())                            # cola con reloj virtual
    q.programar("EVT-001", "expected_completion", {"duracion_s": 120}, 120, 180)   # revisar a los 120 s
    q.reloj.avanzar(119); assert q.revisar() == [] and q.estimar("EVT-001") == 1   # falta 1 s
    q.reloj.avanzar(1); v = q.revisar()                        # llega a 120 s
    assert v and v[0].status == "due"                          # «verificar», no «terminado»
    q.reloj.avanzar(61); q.revisar()                           # pasa el TTL sin verificar
    assert q.anclas["EVT-001"][0].status == "expired"          # caduca
    q.programar("EVT-002", "llegada", {"d_m": 15, "v_ms": 1.2}, 10, 30)   # persona a 15 m y 1,2 m/s
    assert math.isclose(q.estimar("EVT-002"), 12.5)            # t = d/v = 12,5 s
    q.cancelar("EVT-002"); assert q.anclas["EVT-002"][0].status == "cancelled"   # cancelación


def test_geo02_mut_ida_y_vuelta():                             # transformación ida/vuelta y sectores sin saltos
    p = mut.objetivo_sector("B", 0.65, 15)                     # orden del capítulo 37
    assert np.allclose(p, (0.5437355974, -0.3139258935, 0.1682323793))   # mismo resultado que la Biblia
    r, th, ph = mut.xyz_a_radial(p)                            # vuelta
    assert math.isclose(r, 0.65) and math.isclose(th, 30) and math.isclose(ph, 15)   # recupera r, θ, φ
    assert [mut.sector(t) for t in (0, 14.9, 15.1, 90, 345, 359.9)] == ["A", "A", "B", "D", "A", "A"]   # bordes de sector


def test_geo01_parche_taza():                                  # punto, normal y curvatura del parche cilíndrico
    r = mut.punto_en_parche("cilindro", {"R": 0.04}, 0.0, 0.05, 0.20, 0.02, 0.70, 60)   # capítulo 37
    assert np.allclose(r["punto"], (0.0399020400, 0.0027977139, 0.0621243557))   # mismo resultado que la Biblia
    assert r["curvaturas"] == (25.0, 0.0)                      # 1/R = 25 1/m
    assert np.isclose(np.linalg.norm(r["normal"]), 1)          # normal unitaria
    assert mut.color_distancia(0.1) == "rojo" and mut.color_distancia(4) == "azul"   # color por distancia
    with pytest.raises(ValueError):                            # un punto fuera del dominio se rechaza
        mut.punto_en_parche("cilindro", {"R": 0.04}, 0, 0, 1, 1, 1, 0, dominio=[-0.1, 0.1, 0, 1])   # u = 1 rad fuera


def test_retroproyeccion_y_marcos():                           # capítulo 43: X = (u−cx)Z/fx
    p = mut.retroproyectar(420, 240, 1.0, 500, 500, 320, 240)  # ejemplo de la ficha
    assert np.allclose(p, (0.2, 0, 1))                         # X = 0,20 m
    TWB = mut.T(mut.rot_z(90), (1, 0, 0))                      # cuerpo girado 90° y corrido 1 m
    assert np.allclose(mut.aplicar(TWB, (1, 0, 0)), (1, 1, 0)) # el punto 1 m adelante queda en (1, 1, 0)


def test_contratos_rechazan_lo_invalido():                     # la salida de una IA es entrada no confiable
    pedido = {"id": "x", "request_id": "req-017", "action": "A03", "effector": "ARM_R", "body_region": "B",   # el ejemplo del capítulo 10
              "object_id": "017", "surface_id": "F17", "patch_id": "B06", "rho": 0.7, "angle_deg": 60, "frame": "object:017", "map_revision": 12}   # …
    assert C.ActionRequest.desde_dict(pedido).mode == "simulation_only"   # se acepta en simulación
    for malo in ({**pedido, "mode": "physical_authorized"}, {**pedido, "action": "A99"}, {**pedido, "rho": 2}, {**pedido, "motor": 5}):   # variantes inválidas
        with pytest.raises(C.ErrorContrato):                   # cada una debe rechazarse
            C.ActionRequest.desde_dict(malo)                   # intento
    with pytest.raises(C.ErrorContrato):                       # cuaternión no unitario
        C.RobotState(id="r", pose=[0, 0, 0, 2, 0, 0, 0]).validar()   # |q| = 2
    s = C.ControlSample(id="c", r=1, p=0.9, y=0.8).validar()   # tres señales
    assert math.isclose(s.error_seguimiento, 0.1) and math.isclose(s.desvio_plan, 0.1)   # p−y y r−p


def test_navegacion_no_cruza_desconocido():                    # espacio desconocido no es libre
    g = nav.Grilla(15, 5)                                      # tres salas en fila
    g.marcar_rect(0, 0, 10, 5, nav.LIBRE)                      # A y B conocidas y libres; C desconocida
    assert g.ruta((1, 1), (12, 2)) is None                     # no planifica hacia lo desconocido
    g.marcar_rect(10, 0, 15, 5, nav.LIBRE); g.marcar_rect(4.75, 0, 5.25, 4, nav.OCUPADO)   # observa C; muro con puerta arriba
    r = g.ruta((1, 1), (12, 2))                                # ahora sí
    assert r and all(not (4.75 <= x <= 5.25 and y < 4) for x, y in r)   # rodea el muro por la puerta


def test_prioridad_ejemplo():                                  # ficha del capítulo 43: P = 0,575
    v = {"D": 0.8, "O": 0.9, "R": 0.2, "T": 0.4, "U": 0.6, "S": 0.7}   # valores del ejemplo
    assert math.isclose(swe.prioridad(v), 0.575)               # resultado de la Biblia
