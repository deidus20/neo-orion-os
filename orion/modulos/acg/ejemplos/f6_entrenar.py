"""f6_entrenar.py — F6: junta datos en MuJoCo con variación de dominio y entrena las redes reales (residual M2 y política M1 por DAgger)."""   # qué es

# Preparar las herramientas

import json                                                    # guardar el informe
import sys                                                     # rutas y argumentos
import time                                                    # tiempos
from pathlib import Path                                       # rutas

import numpy as np                                             # vectores

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))   # deja importar «acg»
from acg.escena import Escena                                  # escena F3
from acg import inteligencia as I, neuronal as N               # lazo F6 y redes

SALIDA = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("evidencia")   # carpeta de evidencia
SALIDA.mkdir(parents=True, exist_ok=True)                      # la crea
BLOQUES = [(0.7, 60), (0.0, 0), (1.0, 180), (0.5, 270), (1.0, 90), (0.3, 120), (0.8, 300)]   # bloques de la taza para entrenar


def episodio(rng, politica=None, beta=1.0):                    # un episodio con dominio al azar; devuelve (obs, u_experto, residual)
    rho, alfa = BLOQUES[rng.integers(len(BLOQUES))]            # bloque al azar
    e = Escena(); e.seleccionar("taza", "taza_lado", rho, alfa)   # escena con ese bloque
    L = I.LazoInteligente(e, carga_kg=float(rng.uniform(0, 2.0)), amortiguacion_x=float(rng.uniform(0.6, 2.0)),   # carga 0–2 kg y amortiguación ×0,6–2 (lo que el modelo nominal no sabe)
                          ruido_rad=float(rng.uniform(0, 5e-4)), semilla=int(rng.integers(1e6)), supervisar=False, etiquetar=True,   # ruido de encoder, sin supervisor (para no cortar el episodio)
                          red_m1=politica)                     # política actual (DAgger) o ninguna
    if politica is not None:                                   # DAgger: la política conduce, el experto etiqueta
        L.modo_base = L.modo = "M1"                            # la red manda…
        L.beta = beta                                          # …con autoridad completa desde el inicio
    t_empujon = rng.uniform(1.0, 4.5) if rng.random() < 0.6 else None   # 60 % de los episodios llevan un empujón
    for k in range(int(5.0 / L.dt)):                           # 5 s
        if t_empujon is not None and abs(L.d.time - t_empujon) < L.dt / 2:   # llegó el momento del empujón
            L.perturbar(rng.uniform(-30, 30, 3) * np.array([1, 1, 0.6]), float(rng.uniform(0.1, 0.3)))   # fuerza al azar (N) por 0,1–0,3 s
        L.paso()                                               # un paso
    O, U, D = (np.array(x) for x in zip(*L.datos))             # entradas, torque experto, residual verdadero
    return O, U, D, L.metricas()["error_final_m"]              # datos y error final del episodio


if __name__ == "__main__":                                     # solo al correrlo directo
    rng = np.random.default_rng(2026)                          # semilla del experimento
    t0 = time.time()                                           # reloj
    datos = [episodio(rng) for _ in range(24)]                 # 24 episodios con el experto matemático (M0) conduciendo
    O = np.concatenate([d[0] for d in datos]); U = np.concatenate([d[1] for d in datos]); D = np.concatenate([d[2] for d in datos])   # juntos
    print(f"datos M0: {len(O)} muestras en {time.time() - t0:.0f} s", flush=True)   # avance

    # Residual (M2): 3 redes con distinta semilla → conjunto con medida de duda
    informe = {"muestras_m0": int(len(O)), "residual": [], "politica": []}   # informe
    for s in range(3):                                         # tres semillas
        red = N.entrenar(O, D, ocultas=(64, 64), epocas=40, semilla=s)   # aprende Δu = sesgo_verdadero − sesgo_nominal (N·m)
        informe["residual"].append(red.guardar(f"residual_{s}"))   # guarda pesos y metadatos
        print(f"residual_{s}: RMSE val {red.meta['rmse_val_por_salida']} N·m", flush=True)   # avance

    # Política (M1): imitación del experto privilegiado + DAgger (la red conduce, el experto corrige)
    Op, Up = O.copy(), U.copy()                                # datos iniciales de imitación
    pol = N.entrenar(Op, Up, ocultas=(128, 128), epocas=40, semilla=10)   # primera política (clonación de comportamiento)
    for it in range(3):                                        # tres vueltas de DAgger
        nuevos = [episodio(rng, politica=pol) for _ in range(8)]   # la política conduce 8 episodios
        err = [n[3] for n in nuevos]                           # error final de cada episodio
        Op = np.concatenate([Op] + [n[0] for n in nuevos]); Up = np.concatenate([Up] + [n[1] for n in nuevos])   # agrega lo que el experto habría hecho
        pol = N.entrenar(Op, Up, ocultas=(128, 128), epocas=40, semilla=10 + it + 1)   # reentrena con todo
        informe["politica"].append({"vuelta": it + 1, "muestras": int(len(Op)), "error_final_mediana_m": float(np.median(err)),   # avance de DAgger
                                    "rmse_val": pol.meta["rmse_val_por_salida"]})   # error de imitación
        print(f"DAgger {it + 1}: mediana error final {np.median(err) * 1000:.1f} mm · {len(Op)} muestras", flush=True)   # avance
    informe["politica_meta"] = pol.guardar("politica_m1")      # guarda la política final
    informe["segundos_total"] = round(time.time() - t0, 1)     # tiempo total
    (SALIDA / "f6_entrenamiento.json").write_text(json.dumps(informe, ensure_ascii=False, indent=1, default=str))   # informe
    print(json.dumps({k: v for k, v in informe.items() if k != "residual"}, ensure_ascii=False, default=str)[:1500])   # resumen
