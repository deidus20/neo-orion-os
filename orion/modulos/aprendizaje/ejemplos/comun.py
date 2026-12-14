"""comun.py — Utilidades de los experimentos: rutas, guardar evidencia y gráficos."""   # qué es

# Preparar las herramientas

import json                                                    # evidencia
import sys                                                     # rutas
import time                                                    # fecha
from pathlib import Path                                       # rutas

import numpy as np                                             # números

AQUI = Path(__file__).resolve().parents[1]                     # carpeta del módulo
sys.path.insert(0, str(AQUI))                                  # deja importar «ml»
EVIDENCIA = Path(sys.argv[1]) if len(sys.argv) > 1 else AQUI.parents[2] / "docs" / "ml" / "evidencia"   # carpeta de evidencia
EVIDENCIA.mkdir(parents=True, exist_ok=True)                   # la crea


def guardar(nombre, datos):                                    # JSON de evidencia con fecha
    datos = {"fecha": time.strftime("%Y-%m-%d %H:%M"), **datos}   # agrega la fecha
    (EVIDENCIA / f"{nombre}.json").write_text(json.dumps(datos, ensure_ascii=False, indent=1, default=lambda o: np.asarray(o).tolist()))   # escribe
    print(json.dumps(datos, ensure_ascii=False, indent=1, default=lambda o: np.asarray(o).tolist())[:3000])   # muestra


def figura(filas=1, columnas=2, ancho=11, alto=4):             # figura de matplotlib sin pantalla
    import matplotlib; matplotlib.use("Agg")                   # dibuja en archivo
    import matplotlib.pyplot as plt                            # gráficos
    return plt.subplots(filas, columnas, figsize=(ancho, alto))   # figura y ejes


def guardar_figura(fig, nombre):                               # PNG de evidencia
    fig.tight_layout(); fig.savefig(EVIDENCIA / f"{nombre}.png", dpi=110)   # escribe
    import matplotlib.pyplot as plt; plt.close(fig)            # libera memoria
