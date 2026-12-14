"""registro.py — Registro de modelos: cada modelo guardado con su tarjeta (datos, huella, métricas, procedencia, fecha, versión)."""   # qué es

# Preparar las herramientas

import json                                                    # tarjetas
import os                                                      # variables de entorno
import pickle                                                  # guardar modelos NumPy (solo los que este módulo creó)
import time                                                    # fecha
from pathlib import Path                                       # rutas

import numpy as np                                             # números

BASE = Path(os.environ.get("ORION_ML", Path.home() / "Orion" / "ml"))   # carpeta de trabajo de la persona (modelos, datos, conocimiento)


def carpeta(nombre):                                           # carpeta de un modelo
    return BASE / "modelos" / nombre                           # ~/Orion/ml/modelos/<nombre>


def guardar(nombre, modelo, tarjeta):                          # guarda el modelo y su tarjeta; devuelve la versión
    c = carpeta(nombre); c.mkdir(parents=True, exist_ok=True)  # crea la carpeta
    version = len(list(c.glob("v*.json"))) + 1                 # versiones anteriores + 1 (no se pisa nada)
    if hasattr(modelo, "state_dict"):                          # red de PyTorch
        import torch                                           # PyTorch
        torch.save(modelo, c / f"v{version}.pt")               # red completa
    else:                                                      # modelo NumPy de este módulo
        (c / f"v{version}.pkl").write_bytes(pickle.dumps(modelo))   # serializado
    tarjeta = {"nombre": nombre, "version": version, "fecha": time.strftime("%Y-%m-%d %H:%M"), **tarjeta}   # datos de la tarjeta
    (c / f"v{version}.json").write_text(json.dumps(tarjeta, ensure_ascii=False, indent=1, default=lambda o: np.asarray(o).tolist()))   # tarjeta
    return version                                             # número de versión


def cargar(nombre, version=None):                              # modelo + tarjeta (última versión si no se indica)
    c = carpeta(nombre)                                        # carpeta
    version = version or max(int(p.stem[1:]) for p in c.glob("v*.json"))   # última
    tarjeta = json.loads((c / f"v{version}.json").read_text()) # tarjeta
    if (c / f"v{version}.pt").exists():                        # red
        import torch                                           # PyTorch
        return torch.load(c / f"v{version}.pt", weights_only=False), tarjeta   # red completa (archivo propio, de confianza)
    return pickle.loads((c / f"v{version}.pkl").read_bytes()), tarjeta   # modelo NumPy (archivo propio, de confianza)


def lista():                                                   # todos los modelos con su última tarjeta
    salida = []                                                # resultado
    for c in sorted((BASE / "modelos").glob("*")) if (BASE / "modelos").exists() else []:   # cada modelo
        vs = sorted(c.glob("v*.json"), key=lambda p: int(p.stem[1:]))   # versiones
        if vs:                                                 # hay al menos una
            salida.append(json.loads(vs[-1].read_text()))      # última
    return salida                                              # lista
