"""f3_f4_f5.py — Evidencia reproducible de F3 (mallas y SWE), F4 (brazo a la taza) y F5 (control híbrido y supervisor)."""   # qué es

# Preparar las herramientas

import json                                                    # guardar resultados
import platform                                                # versiones para la evidencia
import sys                                                     # rutas y argumentos
import time                                                    # fecha y tiempos de cálculo
from pathlib import Path                                       # rutas

import numpy as np                                             # vectores
import mujoco                                                  # versión del motor

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))   # deja importar «acg»
from acg.escena import Escena                                  # F3
from acg import brazo, hibrido                                 # F4 y F5

SALIDA = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("evidencia")   # carpeta de evidencia
SALIDA.mkdir(parents=True, exist_ok=True)                      # la crea


def escena_con_bloque(rho=0.7, alfa=60):                       # escena con el bloque de la taza elegido
    e = Escena()                                               # escena nueva
    e.seleccionar("taza", "taza_lado", rho, alfa)              # bloque
    return e                                                   # lista


# F3: geometría y SWE

e = escena_con_bloque()                                        # escena
x = e.exportar()                                               # estado completo
f3 = {"parches": len(x["mallas"]), "aristas": sum(len(m["lineas"]) for m in x["mallas"]),   # cuánta geometría
      "aristas_taza": len(next(m for m in x["mallas"] if m["id"] == "taza_lado")["lineas"]),   # subdivisión de la taza (curva)
      "aristas_mesa": len(next(m for m in x["mallas"] if m["id"] == "mesa_top")["lineas"]),   # y de la mesa (plana)
      "seleccion": {k: x["seleccion"][k] for k in ("u", "v", "punto_w", "normal_w", "curvaturas", "distancia_m", "mut")},   # bloque elegido
      "zonas_inicio": dict(e.estado_zona)}                     # niveles de las salas
e.mover_maquina(12, 2.5); e.avanzar(1); f3["zonas_en_C"] = dict(e.estado_zona)   # va a la sala C
e.avanzar(25); f3["zonas_25s"] = dict(e.estado_zona)           # pasa el TTL
e.mover_maquina(1.5, 2.5); f3["zonas_vuelta"] = dict(e.estado_zona); f3["reconstrucciones"] = dict(e.reconstrucciones)   # vuelve
f3["ancla"] = [{"id": a["id"], "estado": a["estado"], "restante_s": a["restante_s"]} for a in e.exportar()["anclas"]]   # ancla temporal

# F4: brazo hacia varios bloques

f4 = []                                                        # resultados
for rho, alfa in [(0.7, 60), (0.0, 0), (1.0, 180), (0.5, 270), (1.0, 90)]:   # bloques del círculo local
    t0 = time.process_time()                                   # mide CPU
    r = brazo.aproximar(escena_con_bloque(rho, alfa))          # F4 completo
    f4.append({"rho": rho, "alfa": alfa, "cpu_s": round(time.process_time() - t0, 3),   # bloque y costo
               **{k: r[k] for k in ("distancia_hombro_m", "error_final_m", "angulo_final_grados", "holgura_m", "desvio_normal_grados")},   # resultado
               "ik_error_mm": round(r["ik_toque"]["error_pos_m"] * 1000, 3), "ik_ang": round(r["ik_toque"]["error_ang_grados"], 3),   # IK
               "choques": len(r["choques_cinematicos"]) + len(r["choques_dinamicos"])})   # choques

# F5: escenarios del control híbrido

def correr(nombre, preparar=None, despues=None, **kw):          # corre un escenario y devuelve métricas y registro
    L = hibrido.Lazo(escena_con_bloque(), **kw)                # lazo
    if preparar:                                               # algo antes de partir (carga)
        preparar(L)                                            # lo aplica
    L.correr(5.0)                                              # 5 s
    if despues:                                                # algo después (perturbación)
        despues(L); L.correr(2.0)                              # 2 s más
    return {"escenario": nombre, "metricas": L.metricas(), "eventos": L.eventos}, L   # resultado

casos = [("nominal (PID + física)", None, None, {}),           # caso base
         ("sin compensación física", None, None, {"fisica": False}),   # solo PID
         ("carga 1 kg, PID", lambda L: L.cargar_masa(1.0), None, {}),   # carga no modelada con integral
         ("carga 1 kg, PD (Ki = 0)", lambda L: L.cargar_masa(1.0), None, {"Ki": (0,) * 6}),   # sin integral
         ("ruido encoder 1 mrad", None, None, {"ruido_rad": 0.001}),   # ruido del sensor
         ("empujón lateral 25 N · 0,3 s", None, lambda L: L.perturbar((0, 25, 0), 0.3), {}),   # recuperación
         ("empujón hacia la mesa 60 N · 0,3 s", None, lambda L: L.perturbar((0, 0, -60), 0.3), {})]   # protección
f5, lazos = [], {}                                             # resultados y lazos para graficar
for nombre, prep, desp, kw in casos:                           # cada escenario
    r, L = correr(nombre, prep, desp, **kw)                    # corre
    f5.append(r); lazos[nombre] = L                            # guarda
L = hibrido.Lazo(escena_con_bloque()); f5.append({"escenario": "pedir M1 y M2", "aceptados": [L.pedir_modo("M1"), L.pedir_modo("M2")], "eventos": L.eventos})   # modos neuronales

info = {"fecha": time.strftime("%Y-%m-%d %H:%M"), "python": platform.python_version(), "mujoco": mujoco.__version__, "numpy": np.__version__,   # versiones
        "nota": "Medido en el entorno de desarrollo (nube), no en la Steam Deck ni en un robot. Todo en simulación.",   # honestidad
        "F3": f3, "F4": f4, "F5": f5}                          # resultados
(SALIDA / "f3_f4_f5.json").write_text(json.dumps(info, ensure_ascii=False, indent=1, default=str))   # guarda
print(json.dumps({"F4": f4, "F5": [{"escenario": c["escenario"], **(c.get("metricas") or {})} for c in f5]}, ensure_ascii=False, indent=1))   # consola

# Gráficos: tres señales y error de seguimiento

import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt   # sin ventana
fig, ejes = plt.subplots(3, 2, figsize=(12, 9))                # 3 escenarios × (señales, error)
for fila, nombre in enumerate(["nominal (PID + física)", "carga 1 kg, PD (Ki = 0)", "empujón lateral 25 N · 0,3 s"]):   # escenarios a mostrar
    R = lazos[nombre].registro                                 # muestras
    t = [x["t"] for x in R]                                    # tiempo (s)
    for k, (col, et) in enumerate([("tab:red", "r objetivo"), ("goldenrod", "p plan"), ("tab:green", "y medida")]):   # tres señales
        ejes[fila, 0].plot(t, [x["rpy"[k]][2] for x in R], color=col, label=et)   # componente z (m)
    ejes[fila, 0].set_title(f"{nombre}: z de la punta"); ejes[fila, 0].set_ylabel("z (m)"); ejes[fila, 0].grid(True); ejes[fila, 0].legend(fontsize=7)   # rótulos
    ejes[fila, 1].plot(t, [x["e_seg"] * 1000 for x in R], color="tab:blue", label="|p − y|")   # error de seguimiento (mm)
    ejes[fila, 1].plot(t, [x["e_obj"] * 1000 for x in R], color="tab:gray", lw=0.8, label="|r − y|")   # distancia al objetivo (mm)
    for i in range(1, len(R)):                                 # marca los cambios de modo
        if R[i]["modo"] != R[i - 1]["modo"]:                   # cambió
            ejes[fila, 1].axvline(R[i]["t"], color="tab:red", ls="--", lw=0.8); ejes[fila, 1].text(R[i]["t"], 1, R[i]["modo"], fontsize=7)   # línea y nombre
    ejes[fila, 1].set_yscale("log"); ejes[fila, 1].set_ylabel("mm"); ejes[fila, 1].grid(True); ejes[fila, 1].legend(fontsize=7)   # rótulos
for a in ejes[-1]:                                             # última fila
    a.set_xlabel("Tiempo (s)")                                 # eje x
fig.suptitle("ACG F5: tres señales r, p, y y supervisor (MuJoCo, simulación)"); fig.tight_layout()   # título
fig.savefig(SALIDA / "f5_senales.png", dpi=110)                # guarda
