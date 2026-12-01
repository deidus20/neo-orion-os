"""tres_salas.py — F2 / P2: el robot recorre tres salas; se compara SWE selectivo contra «todo activo siempre» con la misma semilla."""   # qué es
import csv                                                     # guardar la traza
import json                                                    # guardar el resumen
import platform                                                # datos del equipo para la evidencia
import sys                                                     # rutas
import time                                                    # medir tiempo de CPU
import tracemalloc                                             # medir memoria de Python (pico)
from pathlib import Path                                       # rutas

import numpy as np                                             # vectores

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))   # deja importar «acg»
from acg import swe                                            # el mundo selectivo

SALIDA = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("evidencia")   # carpeta de evidencia (argumento opcional)
OBJ_POR_SALA, PUNTOS, PASOS, DT = 40, 2000, 1500, 0.01         # 120 objetos de 2000 puntos; 15 s simulados a 0,01 s
SEMILLA = 7                                                    # misma semilla para los dos casos


def armar(siempre_activo):                                     # el mismo escenario para los dos casos
    m = swe.Mundo(siempre_activo=siempre_activo, residencia_s=0.3, ttl_purga_s=8.0)   # mundo (purga si no ve una sala en 8 s)
    for i, sala in enumerate("ABC"):                           # tres salas en fila de 5×5 m
        m.agregar_region(sala, (5 * i, 0, 0, 5 * i + 5, 5, 3), [])   # caja de la sala
    rng = np.random.default_rng(SEMILLA)                       # posiciones reproducibles
    for i, sala in enumerate("ABC"):                           # objetos de cada sala
        for k in range(OBJ_POR_SALA):                          # 40 por sala
            p = (5 * i + rng.uniform(0.3, 4.7), rng.uniform(0.3, 4.7), rng.uniform(0.2, 1.0))   # posición al azar dentro
            m.agregar(swe.Objeto(f"{sala}{k:02d}", sala, p, puntos=PUNTOS, semilla=SEMILLA * 1000 + i * 100 + k))   # objeto
    m.eventos.programar("EVT-001", "expected_completion", {"duracion_s": 12}, 12, 20, "A", "A00")   # evento remoto en la sala A
    return m                                                   # listo


def ruta(k):                                                   # el robot va de A a C y vuelve a A (posición en el paso k)
    s = k / PASOS                                              # avance 0–1
    x = 1 + 26 * s if s < 0.5 else 1 + 26 * (1 - s)            # 1 → 14 → 1 m
    return np.array([x, 2.5, 0.0])                             # centro del pasillo


def correr(siempre_activo):                                    # corre un caso y mide
    tracemalloc.start()                                        # empieza a medir memoria
    m = armar(siempre_activo)                                  # escenario
    traza, cpu0 = [], time.process_time()                      # traza y reloj de CPU
    lat = []                                                   # latencia de cada paso (ms)
    movido = False                                             # si ya se movió el objeto mientras no se miraba
    for k in range(PASOS):                                     # recorre el tiempo
        t0 = time.perf_counter()                               # inicio del paso
        robot = ruta(k)                                        # dónde está el robot
        if not movido and robot[0] > 10:                       # el robot está en C: alguien mueve un objeto de A
            movido, real_A05 = True, m.objetos["A05"].pos + np.array([1.0, 0.0, 0.0])   # posición real nueva (la memoria no se entera)
        m.actualizar(robot)                                    # SWE decide niveles (o nada, en la línea base)
        if movido and robot[0] < 5 and not m.cambios_detectados:   # vuelve a A: la cámara ve el objeto en su lugar real
            m.observar({"A05": real_A05})                      # observación al regresar
        puntos = m.paso_fisica(DT, robot)                      # física solo de lo activo
        lat.append((time.perf_counter() - t0) * 1000)          # ms del paso
        traza.append([round(m.reloj.t, 2), *[m.resumen()[e] for e in swe.ORDEN], puntos])   # fila de la traza
    cpu = time.process_time() - cpu0                           # segundos de CPU
    _, pico = tracemalloc.get_traced_memory(); tracemalloc.stop()   # pico de memoria de Python (bytes)
    ev = m.eventos.anclas["EVT-001"][0].status                 # cómo quedó el evento remoto
    return {"cpu_s": round(cpu, 3), "ram_pico_mb": round(pico / 2**20, 1),   # CPU y memoria
            "latencia_ms_p50": round(float(np.percentile(lat, 50)), 3), "latencia_ms_p95": round(float(np.percentile(lat, 95)), 3),   # latencias
            "latencia_ms_p99": round(float(np.percentile(lat, 99)), 3),   # p99
            "puntos_promedio_por_paso": round(float(np.mean([f[-1] for f in traza])), 1),   # trabajo físico promedio
            "reconstrucciones": sum(o.reconstrucciones for o in m.objetos.values()),   # coste de despertar
            "evento_remoto": ev, "cambio_detectado": bool(m.cambios_detectados)}, traza   # memoria temporal y SWE-02


if __name__ == "__main__":                                     # solo al correrlo directo
    SALIDA.mkdir(parents=True, exist_ok=True)                  # crea la carpeta de evidencia
    base, _ = correr(True)                                     # línea base: todo activo
    sel, traza = correr(False)                                 # SWE selectivo
    with open(SALIDA / "tres_salas_traza.csv", "w", newline="") as f:   # traza del caso selectivo
        w = csv.writer(f); w.writerow(["t_s", *swe.ORDEN, "puntos_fisica"]); w.writerows(traza)   # cabecera y filas
    info = {"fecha": time.strftime("%Y-%m-%d %H:%M"), "python": platform.python_version(), "numpy": np.__version__,   # versiones
            "cpu": platform.processor() or platform.machine(), "escenario": {"salas": 3, "objetos": 3 * OBJ_POR_SALA,   # equipo y escenario
            "puntos_por_objeto": PUNTOS, "pasos": PASOS, "dt_s": DT, "semilla": SEMILLA},   # …
            "siempre_activo": base, "swe_selectivo": sel,      # resultados medidos
            "nota": "Medido en el entorno de desarrollo (nube), no en la Steam Deck ni en un robot. Física de ejemplo (gravedad + piso + distancia), no MuJoCo."}   # honestidad
    (SALIDA / "tres_salas.json").write_text(json.dumps(info, ensure_ascii=False, indent=1))   # guarda el resumen
    print(json.dumps(info, ensure_ascii=False, indent=1))      # muestra en consola
    try:                                                       # gráfico (si hay matplotlib)
        import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt   # sin ventana
        tr = np.array(traza)                                   # traza a matriz
        fig, ax = plt.subplots(figsize=(9, 4))                 # figura
        for i, e in enumerate(swe.ORDEN):                      # una curva por nivel
            ax.plot(tr[:, 0], tr[:, 1 + i], label=e)           # objetos en ese nivel
        ax.set_xlabel("Tiempo simulado (s)"); ax.set_ylabel("Objetos"); ax.grid(True); ax.legend(fontsize=8)   # ejes
        ax.set_title(f"SWE: niveles de memoria (A → C → A). CPU {sel['cpu_s']} s vs {base['cpu_s']} s todo activo")   # título con el resultado
        fig.tight_layout(); fig.savefig(SALIDA / "tres_salas.png", dpi=120)   # guarda el PNG
    except ImportError:                                        # sin matplotlib
        pass                                                   # queda solo el CSV y el JSON
