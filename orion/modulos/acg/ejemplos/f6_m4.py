"""f6_m4.py — F6: M4 físico (parada categoría 1) contra la congelación de F5, con el mismo empujón de 60 N contra la mesa."""   # qué es

# Preparar las herramientas

import json                                                    # guardar resultados
import sys                                                     # rutas y argumentos
from pathlib import Path                                       # rutas

import numpy as np                                             # vectores

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))   # deja importar «acg»
from acg.escena import Escena                                  # escena F3
from acg import hibrido, inteligencia as I                     # F5 y F6

SALIDA = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("evidencia")   # carpeta de evidencia
SALIDA.mkdir(parents=True, exist_ok=True)                      # la crea


def escena():                                                  # mismo bloque que las pruebas F6
    e = Escena(); e.seleccionar("taza", "taza_lado", 0.6, 30)  # ρ 0,6, α 30°
    return e                                                   # lista


def medir(L, t_empuje):                                        # picos y estado final después del empujón
    R = [x for x in L.registro if x["t"] >= t_empuje]          # tramo desde el empujón
    return {"modos": sorted({x["modo"] for x in L.registro}), "pico_torque_Nm": round(max(abs(u) for x in R for u in x["u"]), 1),   # modos y torque máximo
            "pico_fuerza_N": round(max(x.get("f_contacto", 0) for x in R), 1) if "f_contacto" in R[0] else None,   # fuerza máxima (si se mide)
            "vel_final_rad_s": round(float(np.abs(L.d.qvel[:6]).max()), 5), "torque_motor_final_Nm": round(float(np.abs(L.d.ctrl[:6]).max()), 2)}   # quieto y sin torque


# M4 físico (F6)

L = I.LazoInteligente(escena(), semilla=99, ruido_rad=2e-4)    # lazo F6 en M0 (la protección no depende de las redes)
L.correr(5); L.perturbar((0, 0, -60), 0.3); L.correr(3)        # empujón contra la mesa
nuevo = medir(L, 5.0) | {k: (v if not isinstance(v, np.ndarray) else v.tolist()) for k, v in L.m4.items()}   # métricas + datos de la parada
nuevo["fuerza_contacto_final_N"] = round(L._fuerza_contacto(), 2)   # ¿sigue apretando la mesa?
L.pedir_modo("M0"); L.correr(3)                                # rearme
nuevo["error_tras_rearme_mm"] = round(1000 * L.metricas(L.registro[-1]["t"] - 0.5)["error_final_m"], 2)   # termina la tarea

# Congelación de F5 (referencia)

V = hibrido.Lazo(escena(), semilla=99, ruido_rad=2e-4)         # lazo F5
V.correr(5); V.perturbar((0, 0, -60), 0.3); V.correr(3)        # mismo empujón
viejo = medir(V, 5.0)                                          # métricas
F = I.LazoInteligente.__new__(I.LazoInteligente); F.m, F.d = V.m, V.d   # objeto mínimo para reutilizar el medidor de fuerza
viejo["fuerza_contacto_final_N"] = round(I.LazoInteligente._fuerza_contacto(F), 2)   # fuerza con la que queda apretando
viejo["pico_fuerza_N"] = None                                  # F5 no registraba la fuerza durante la corrida

salida = {"escenario": "empujón de 60 N hacia la mesa durante 0,3 s a los 5 s", "m4_fisico_f6": nuevo, "congelacion_f5": viejo,   # resultados
          "norma": "IEC 60204-1, parada categoría 1: detener con los motores, luego quitar energía con el freno puesto (categoría 2 si el freno no alcanza)"}   # referencia
(SALIDA / "f6_m4.json").write_text(json.dumps(salida, ensure_ascii=False, indent=1, default=float))   # guarda
print(json.dumps(salida, ensure_ascii=False, indent=1, default=float))   # en pantalla
