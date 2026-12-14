"""f6_comparar.py — F6: matemático (M0) vs neuronal (M1) vs híbrido (M2, con y sin Scheduler) en las MISMAS condiciones."""   # qué es

# Preparar las herramientas

import json                                                    # guardar resultados
import platform                                                # versiones
import resource                                                # memoria máxima del proceso (RAM)
import sys                                                     # rutas y argumentos
import time                                                    # fecha
from pathlib import Path                                       # rutas

import numpy as np                                             # vectores

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))   # deja importar «acg»
from acg.escena import Escena                                  # escena F3
from acg import inteligencia as I, neuronal as N               # lazo F6 y redes

SALIDA = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("evidencia")   # carpeta de evidencia
SALIDA.mkdir(parents=True, exist_ok=True)                      # la crea
POL = N.RedNumpy.cargar("politica_m1")                         # política neuronal (M1)
RES = N.Conjunto.cargar("residual")                            # conjunto residual (M2)

ESCENARIOS = [                                                 # condiciones de prueba (semilla distinta a la del entrenamiento)
    ("nominal", {}, None),                                     # sin sorpresas
    ("carga 1 kg", {"carga_kg": 1.0}, None),                   # carga no modelada
    ("carga 2 kg", {"carga_kg": 2.0}, None),                   # en el borde de lo entrenado
    ("amortiguación ×2", {"amortiguacion_x": 2.0}, None),      # roce viscoso mayor
    ("empujón lateral 25 N", {}, ((0, 25, 0), 0.3)),           # perturbación a los 5 s
    ("carga 1,5 kg + amort. ×1,5 + empujón", {"carga_kg": 1.5, "amortiguacion_x": 1.5}, ((0, -20, 0), 0.3)),   # combinado
    ("FUERA de lo entrenado: carga 3 kg", {"carga_kg": 3.0}, None),   # para ver la duda y la protección
]
CONTROLES = [("M0 matemático", "M0", {}), ("M1 neuronal", "M1", {}), ("M2 híbrido (red siempre)", "M2", {"planificar": False}),   # los cuatro controladores
             ("M2 híbrido + Scheduler", "M2", {"planificar": True})]   # el último usa el Scheduler


def correr(cond, empujon, modo, extra, rho=0.6, alfa=30):      # una corrida: 5 s (+2 s si hay empujón)
    e = Escena(); e.seleccionar("taza", "taza_lado", rho, alfa)   # bloque NO usado al entrenar (ρ 0,6, α 30°)
    L = I.LazoInteligente(e, red_m1=POL, conjunto_m2=RES, semilla=99, ruido_rad=2e-4, **cond, **extra)   # mismo dominio y semilla para todos
    if modo != "M0":                                           # modo neuronal pedido
        L.pedir_modo(modo)                                     # se activa con autoridad progresiva
    L.correr(5.0)                                              # tarea
    rec = None                                                 # recuperación
    if empujon:                                                # empujón
        L.perturbar(*empujon); L.correr(2.0)                   # 2 s más
        rec = L.recuperacion(5.0)                              # tiempo para volver a < 5 mm (s)
    else:                                                      # sin empujón
        L.correr(2.0)                                          # los mismos 2 s más (todas las corridas duran 7 s)
    m, r = L.metricas(), L.recursos()                          # precisión y recursos
    pasos = len(L.registro)                                    # pasos simulados
    return {"rms_mm": round(m["rms_seguimiento_m"] * 1000, 3), "final_mm": round(m["error_final_m"] * 1000, 3),   # precisión (mm)
            "recuperacion_s": rec, "modos": m["modos"], "saturacion_pct": m["saturacion_pct"],   # recuperación y supervisor
            "cpu_us_por_paso": round(r["cpu_s"] / pasos * 1e6, 1), "lat_p50_us": r["latencia_us_p50"], "lat_p95_us": r["latencia_us_p95"], "lat_p99_us": r["latencia_us_p99"],   # costo
            "red_pct": round(100 * r["red_evaluaciones"] / pasos, 1), "energia_mec_J": r["energia_mec_J"], "energia_cu": r["energia_cu_N2m2s"],   # uso de la red y energía
            "alfa_max": max(x["alfa"] for x in L.registro), "beta_max": max(x["beta"] for x in L.registro), "eventos": L.eventos[-4:]}, L   # autoridad y eventos


if __name__ == "__main__":                                     # solo al correrlo directo
    tabla, guardados = {}, {}                                  # resultados
    for nombre_e, cond, emp in ESCENARIOS:                     # cada escenario
        tabla[nombre_e] = {}                                   # fila
        for nombre_c, modo, extra in CONTROLES:                # cada controlador
            tabla[nombre_e][nombre_c], L = correr(cond, emp, modo, extra)   # corre
            if nombre_e in ("carga 2 kg", "empujón lateral 25 N"):   # guarda dos escenarios para graficar
                guardados[(nombre_e, nombre_c)] = L.registro   # registro
            print(nombre_e, "|", nombre_c, "|", {k: tabla[nombre_e][nombre_c][k] for k in ("rms_mm", "final_mm", "recuperacion_s", "red_pct", "lat_p95_us", "modos")}, flush=True)   # avance
    info = {"fecha": time.strftime("%Y-%m-%d %H:%M"), "python": platform.python_version(), "numpy": np.__version__, "cpu": platform.machine(),   # equipo
            "ram_max_proceso_mb": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 1),   # memoria máxima (MB) del proceso completo
            "parametros": {"politica_m1": POL.parametros(), "residual_m2": sum(r.parametros() for r in RES.redes)},   # tamaño de las redes
            "memoria_redes_kb": round((POL.parametros() + sum(r.parametros() for r in RES.redes)) * 8 / 1024, 1),   # pesos en float64 (KB)
            "energia_cpu": "no medible aquí (sin RAPL en la nube); medir en la Steam Deck/PC con: sudo cat /sys/class/powercap/intel-rapl:0/energy_uj antes y después",   # honestidad
            "nota": "Simulación MuJoCo en la nube. La energía de motores es trabajo simulado (∫|τ·q̇|dt) y ∫τ²dt (proporcional a pérdidas I²R).",   # alcance
            "tabla": tabla}                                    # resultados
    (SALIDA / "f6_comparacion.json").write_text(json.dumps(info, ensure_ascii=False, indent=1, default=str))   # guarda
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt   # gráficos sin ventana
    fig, ejes = plt.subplots(2, 2, figsize=(13, 8))            # 2 × 2
    for c, (nombre_e) in enumerate(["carga 2 kg", "empujón lateral 25 N"]):   # dos escenarios
        for nombre_c, _, _ in CONTROLES:                       # cada controlador
            R = guardados[(nombre_e, nombre_c)]                # registro
            ejes[0, c].semilogy([x["t"] for x in R], [max(x["e_seg"], 1e-5) * 1000 for x in R], label=nombre_c, lw=1)   # |p − y| (mm)
        ejes[0, c].set_title(f"{nombre_e}: |p − y|"); ejes[0, c].set_ylabel("mm"); ejes[0, c].grid(True); ejes[0, c].legend(fontsize=7)   # rótulos
        R = guardados[(nombre_e, "M2 híbrido + Scheduler")]    # el híbrido con Scheduler
        ejes[1, c].plot([x["t"] for x in R], [x["alfa"] for x in R], label="autoridad α de la red")   # α
        ejes[1, c].plot([x["t"] for x in R], [1.0 if x["red"] else 0.0 for x in R], lw=0.6, label="red evaluada (Scheduler)")   # cuándo se evaluó
        ejes[1, c].plot([x["t"] for x in R], np.array([x["necesidad"] for x in R]) / 10, lw=0.8, label="necesidad / 10 (N·m)")   # torque no explicado
        ejes[1, c].set_title(f"{nombre_e}: Scheduler y autoridad"); ejes[1, c].set_xlabel("Tiempo (s)"); ejes[1, c].grid(True); ejes[1, c].legend(fontsize=7)   # rótulos
    fig.suptitle("ACG F6: matemático vs neuronal vs híbrido (MuJoCo, mismas condiciones)"); fig.tight_layout()   # título
    fig.savefig(SALIDA / "f6_comparacion.png", dpi=110)        # guarda
