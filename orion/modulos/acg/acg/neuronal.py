"""neuronal.py — F6: redes neuronales reales (capítulos 13 y 14). Se entrenan con PyTorch y corren en NumPy (política compacta y exportable)."""   # qué es

# Preparar las herramientas

import hashlib                                                 # huella (hash) del modelo para reconocerlo
import json                                                    # metadatos legibles
import time                                                    # medir el tiempo de entrenamiento
from pathlib import Path                                       # rutas

import numpy as np                                             # vectores y matrices (la red corre aquí)

REDES = Path(__file__).resolve().parents[1] / "modelos" / "redes"   # carpeta de los modelos entrenados


class RedNumpy:                                                # perceptrón multicapa (MLP) evaluado solo con NumPy
    """y = W3·tanh(W2·tanh(W1·x̂ + b1) + b2) + b3, con x̂ = (x − media)/desv y la salida desnormalizada.   # fórmula
    tanh (tangente hiperbólica) aplasta cada valor entre −1 y 1: es la «no linealidad» que deja a la red aprender curvas."""   # explicación
    def __init__(self, capas, x_media, x_desv, y_media, y_desv, meta=None):   # pesos y normalización
        self.capas = [(np.asarray(W, np.float64), np.asarray(b, np.float64)) for W, b in capas]   # lista de (W, b) por capa
        self.x_media, self.x_desv = np.asarray(x_media), np.asarray(x_desv)   # normalización de la entrada
        self.y_media, self.y_desv = np.asarray(y_media), np.asarray(y_desv)   # desnormalización de la salida
        self.meta = meta or {}                                 # datos del entrenamiento (semilla, error, fecha)

    def __call__(self, x):                                     # evalúa la red: x (n_entradas) → y (n_salidas)
        h = (np.asarray(x, np.float64) - self.x_media) / self.x_desv   # normaliza la entrada
        for i, (W, b) in enumerate(self.capas):                # recorre las capas
            h = h @ W.T + b                                    # combinación lineal
            if i < len(self.capas) - 1:                        # todas menos la última
                h = np.tanh(h)                                 # no linealidad
        return h * self.y_desv + self.y_media                  # salida en unidades reales (N·m)

    def parametros(self):                                      # cantidad de números aprendidos
        return int(sum(W.size + b.size for W, b in self.capas))   # pesos + sesgos

    def huella(self):                                          # hash corto de los pesos (identifica la versión)
        h = hashlib.sha256()                                   # algoritmo SHA-256
        for W, b in self.capas:                                # cada capa
            h.update(W.tobytes()); h.update(b.tobytes())       # agrega sus bytes
        return h.hexdigest()[:12]                              # primeros 12 caracteres

    def guardar(self, nombre):                                 # guarda pesos (.npz) y metadatos (.json)
        REDES.mkdir(parents=True, exist_ok=True)               # crea la carpeta
        datos = {f"W{i}": W for i, (W, _) in enumerate(self.capas)} | {f"b{i}": b for i, (_, b) in enumerate(self.capas)}   # pesos por capa
        np.savez_compressed(REDES / f"{nombre}.npz", x_media=self.x_media, x_desv=self.x_desv, y_media=self.y_media, y_desv=self.y_desv, **datos)   # archivo comprimido
        meta = dict(self.meta, parametros=self.parametros(), huella=self.huella())   # metadatos con huella
        (REDES / f"{nombre}.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1))   # legible
        return meta                                            # devuelve los metadatos

    @classmethod                                               # se llama sobre la clase
    def cargar(cls, nombre):                                   # lee una red guardada
        z = np.load(REDES / f"{nombre}.npz")                   # pesos
        n = len([k for k in z.files if k.startswith("W")])     # cuántas capas
        meta = json.loads((REDES / f"{nombre}.json").read_text()) if (REDES / f"{nombre}.json").exists() else {}   # metadatos
        return cls([(z[f"W{i}"], z[f"b{i}"]) for i in range(n)], z["x_media"], z["x_desv"], z["y_media"], z["y_desv"], meta)   # red lista


class Conjunto:                                                # «ensemble»: varias redes iguales entrenadas con distinta semilla
    """La media es la predicción; la desviación entre ellas mide la duda (si discrepan, la situación no se parece al entrenamiento)."""   # idea
    def __init__(self, redes):                                 # lista de RedNumpy
        self.redes = redes                                     # las redes

    def __call__(self, x):                                     # predicción y duda
        Y = np.array([r(x) for r in self.redes])               # una salida por red
        return Y.mean(axis=0), float(Y.std(axis=0).max())      # media (N·m) y mayor desviación (N·m)

    @classmethod                                               # se llama sobre la clase
    def cargar(cls, base, n=3):                                # lee base_0, base_1, base_2
        return cls([RedNumpy.cargar(f"{base}_{i}") for i in range(n)])   # conjunto


def entrenar(X, Y, ocultas=(64, 64), epocas=60, lote=512, lr=2e-3, semilla=0, validacion=0.15):   # entrena una red con PyTorch
    """Minimiza el error cuadrático medio ECM = (1/N)·Σ‖ŷ − y‖² con el optimizador Adam (descenso de gradiente con paso adaptativo).   # fórmula
    PyTorch calcula los gradientes solo (diferenciación automática); al terminar los pesos se copian a NumPy."""   # explicación
    import torch                                               # PyTorch: biblioteca de redes neuronales (solo se usa para entrenar)
    torch.manual_seed(semilla); rng = np.random.default_rng(semilla)   # semillas: resultados repetibles
    X, Y = np.asarray(X, np.float32), np.asarray(Y, np.float32)   # datos a 32 bits
    idx = rng.permutation(len(X)); nv = int(len(X) * validacion)   # mezcla y separa validación
    iv, ie = idx[:nv], idx[nv:]                                # índices de validación y de entrenamiento
    xm, xs = X[ie].mean(0), X[ie].std(0) + 1e-6                # normalización de entrada (solo con datos de entrenamiento)
    ym, ys = Y[ie].mean(0), Y[ie].std(0) + 1e-6                # normalización de salida
    Xn, Yn = torch.tensor((X - xm) / xs), torch.tensor((Y - ym) / ys)   # tensores normalizados
    tamanos = [X.shape[1], *ocultas, Y.shape[1]]               # entradas → ocultas → salidas
    capas = []                                                 # módulos de la red
    for i in range(len(tamanos) - 1):                          # cada capa
        capas.append(torch.nn.Linear(tamanos[i], tamanos[i + 1]))   # capa lineal W·x + b
        if i < len(tamanos) - 2:                               # salvo la última
            capas.append(torch.nn.Tanh())                      # no linealidad
    red = torch.nn.Sequential(*capas)                          # la red completa
    opt = torch.optim.Adam(red.parameters(), lr=lr)            # optimizador Adam
    curva, t0 = [], time.time()                                # historial y reloj
    for ep in range(epocas):                                   # cada pasada por los datos
        orden = torch.tensor(rng.permutation(ie))              # orden al azar
        for k in range(0, len(orden), lote):                   # cada lote
            b = orden[k:k + lote]                              # índices del lote
            perdida = ((red(Xn[b]) - Yn[b]) ** 2).mean()       # ECM del lote
            opt.zero_grad(); perdida.backward(); opt.step()    # gradiente y paso
        with torch.no_grad():                                  # evaluación sin gradientes
            e_ent = float(((red(Xn[ie]) - Yn[ie]) ** 2).mean())   # ECM de entrenamiento (normalizado)
            e_val = float(((red(Xn[iv]) - Yn[iv]) ** 2).mean()) if nv else float("nan")   # ECM de validación
        curva.append((ep, round(e_ent, 6), round(e_val, 6)))   # guarda
    lin = [m for m in red if isinstance(m, torch.nn.Linear)]   # capas lineales
    with torch.no_grad():                                      # copia de pesos
        Yp = red(Xn[iv]).numpy() * ys + ym if nv else Y[:0]    # predicción de validación en unidades reales
    rmse = np.sqrt(((Yp - Y[iv]) ** 2).mean(axis=0)).round(4).tolist() if nv else None   # error por salida (N·m)
    meta = {"semilla": semilla, "ocultas": list(ocultas), "epocas": epocas, "muestras": int(len(X)), "segundos": round(time.time() - t0, 1),   # cómo se entrenó
            "ecm_val_normalizado": curva[-1][2], "rmse_val_por_salida": rmse, "curva": curva, "fecha": time.strftime("%Y-%m-%d %H:%M")}   # resultado
    return RedNumpy([(m.weight.detach().numpy(), m.bias.detach().numpy()) for m in lin], xm, xs, ym, ys, meta)   # red NumPy
