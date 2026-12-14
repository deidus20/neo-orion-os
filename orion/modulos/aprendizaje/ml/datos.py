"""datos.py — Conjuntos de datos: muestras (filas), características (columnas), etiquetas, limpieza, división y paso a números."""   # qué es

# Preparar las herramientas

import csv                                                     # leer tablas CSV
import hashlib                                                 # huella del conjunto (qué datos entrenaron qué modelo)
import re                                                      # separar palabras
from dataclasses import dataclass, field                       # estructura de datos con campos

import numpy as np                                             # vectores y matrices


# 1) El conjunto de datos

@dataclass                                                     # clase de solo datos
class Conjunto:                                                # X: muestras × características; y: etiqueta de cada muestra
    X: np.ndarray                                              # matriz de entrada (n × d)
    y: np.ndarray | None = None                                # salida conocida (n); None = sin etiquetas (no supervisado)
    caracteristicas: list = field(default_factory=list)        # nombre de cada columna (con unidad)
    clases: list = field(default_factory=list)                 # nombre de cada clase (clasificación)
    procedencia: str = "desconocida"                           # de dónde salió: medido, simulado, maestro:<ia>, humano

    def huella(self):                                          # SHA-256 corta de los datos (12 caracteres)
        h = hashlib.sha256(np.ascontiguousarray(self.X, dtype=float).tobytes())   # huella de X
        if self.y is not None:                                 # con etiquetas
            h.update(np.ascontiguousarray(self.y).tobytes())   # suma y
        return h.hexdigest()[:12]                              # corta

    def __len__(self):                                         # número de muestras
        return len(self.X)                                     # filas


def desde_csv(ruta, objetivo=None):                            # tabla CSV → Conjunto (la columna «objetivo» es la etiqueta)
    with open(ruta, newline="", encoding="utf-8") as f:        # abre el archivo
        filas = list(csv.DictReader(f))                        # lista de diccionarios
    columnas = [c for c in filas[0] if c != objetivo]          # columnas de entrada
    X = np.array([[float(r[c]) for c in columnas] for r in filas])   # entradas numéricas
    if objetivo is None:                                       # sin etiqueta
        return Conjunto(X, None, columnas, procedencia=f"csv:{ruta}")   # no supervisado
    etiquetas = [r[objetivo] for r in filas]                   # etiquetas como texto
    try:                                                       # ¿son números? → regresión
        y = np.array([float(e) for e in etiquetas]); clases = []   # valores continuos
    except ValueError:                                         # son categorías → clasificación
        clases = sorted(set(etiquetas)); y = np.array([clases.index(e) for e in etiquetas])   # índice de cada clase
    return Conjunto(X, y, columnas, clases, procedencia=f"csv:{ruta}")   # listo


# 2) Limpieza: datos reales vienen sucios

def limpiar(c, k=3.0):                                         # quita filas con valores no numéricos o atípicos (regla de Tukey con k·IQR)
    ok = np.all(np.isfinite(c.X), axis=1)                      # sin NaN ni infinitos
    q1, q3 = np.nanpercentile(c.X[ok], [25, 75], axis=0)       # cuartiles por columna
    iqr = q3 - q1                                              # rango intercuartil
    dentro = np.all((c.X >= q1 - k * iqr) & (c.X <= q3 + k * iqr), axis=1)   # dentro de las vallas
    sel = ok & dentro                                          # filas que se quedan
    return Conjunto(c.X[sel], None if c.y is None else c.y[sel], c.caracteristicas, c.clases, c.procedencia), int((~sel).sum())   # limpio + cuántas se quitaron


# 3) Dividir: entrenamiento, validación y prueba

def dividir(c, val=0.15, prueba=0.15, semilla=0):              # tres partes; estratificado si es clasificación
    rng = np.random.default_rng(semilla)                       # repetible
    n = len(c)                                                 # muestras
    if c.y is not None and c.clases:                           # clasificación: mismas proporciones de cada clase en cada parte
        partes = [[], [], []]                                  # índices de entrenamiento, validación y prueba
        for k in range(len(c.clases)):                         # cada clase
            idx = rng.permutation(np.flatnonzero(c.y == k))    # sus filas, mezcladas
            a, b = int(len(idx) * (1 - val - prueba)), int(len(idx) * (1 - prueba))   # cortes
            partes[0] += list(idx[:a]); partes[1] += list(idx[a:b]); partes[2] += list(idx[b:])   # reparte
        i_ent, i_val, i_pru = (np.array(p, int) for p in partes)   # a arreglos
    else:                                                      # regresión o sin etiquetas
        idx = rng.permutation(n); a, b = int(n * (1 - val - prueba)), int(n * (1 - prueba))   # mezcla y cortes
        i_ent, i_val, i_pru = idx[:a], idx[a:b], idx[b:]       # partes
    sub = lambda i: Conjunto(c.X[i], None if c.y is None else c.y[i], c.caracteristicas, c.clases, c.procedencia)   # sub-conjunto
    return sub(i_ent), sub(i_val), sub(i_pru)                  # tres conjuntos


# 4) Escalar: que ninguna columna domine por sus unidades

class Escalador:                                               # z = (x − media) / desviación, aprendido SOLO del entrenamiento
    def ajustar(self, X):                                      # aprende media y desviación
        self.media = X.mean(axis=0); self.desv = X.std(axis=0) + 1e-12   # por columna (evita dividir por cero)
        return self                                            # para encadenar

    def transformar(self, X):                                  # aplica
        return (X - self.media) / self.desv                    # columnas con media 0 y desviación 1


# 5) Paso a números: categorías, texto, imágenes, audio y señales

def one_hot(indices, n):                                       # categoría k → vector con un 1 en la posición k
    M = np.zeros((len(indices), n)); M[np.arange(len(indices)), indices] = 1.0   # matriz de ceros con un 1 por fila
    return M                                                   # (muestras × categorías)


def tokens(texto):                                             # texto → palabras en minúscula (tokens simples)
    return re.findall(r"[a-záéíóúñü0-9]+", texto.lower())     # letras del español y números


class TfIdf:                                                   # texto → vector: frecuencia de cada palabra × qué tan rara es en el corpus
    def ajustar(self, textos, minimo=1):                       # aprende el vocabulario
        df = {}                                                # en cuántos documentos aparece cada palabra
        for t in textos:                                       # cada documento
            for w in set(tokens(t)):                           # palabras distintas
                df[w] = df.get(w, 0) + 1                       # cuenta
        self.vocab = {w: i for i, w in enumerate(sorted(w for w, k in df.items() if k >= minimo))}   # palabra → columna
        n = len(textos)                                        # documentos
        self.idf = np.array([np.log((1 + n) / (1 + df[w])) + 1 for w in sorted(self.vocab, key=self.vocab.get)])   # rareza: idf = ln((1+n)/(1+df)) + 1
        return self                                            # para encadenar

    def transformar(self, textos):                             # textos → matriz (documentos × vocabulario)
        M = np.zeros((len(textos), len(self.vocab)))           # ceros
        for i, t in enumerate(textos):                         # cada texto
            for w in tokens(t):                                # cada palabra
                j = self.vocab.get(w)                          # su columna
                if j is not None:                              # conocida
                    M[i, j] += 1.0                             # frecuencia
        M *= self.idf                                          # × rareza
        return M / (np.linalg.norm(M, axis=1, keepdims=True) + 1e-12)   # largo 1 (el coseno compara documentos)


def imagen_a_vector(img):                                      # imagen (alto × ancho [× 3 RGB], 0–255) → vector 0–1
    return np.asarray(img, float).reshape(-1) / 255.0          # cada píxel es una característica


def espectrograma(senal, fs, ventana_s=0.032, paso_s=0.016):   # audio → energía por frecuencia y tiempo (dB)
    n = int(ventana_s * fs); h = int(paso_s * fs)              # muestras por ventana y por salto
    w = np.hanning(n)                                          # ventana de Hann (bordes suaves)
    cuadros = np.array([senal[i:i + n] * w for i in range(0, len(senal) - n + 1, h)])   # trozos solapados
    S = np.abs(np.fft.rfft(cuadros, axis=1)) ** 2              # potencia de cada frecuencia (transformada de Fourier)
    return 10 * np.log10(S + 1e-12), np.fft.rfftfreq(n, 1 / fs)   # (cuadros × frecuencias) en dB y eje de frecuencias en Hz


def bandas(S_db, freqs, cortes_hz):                            # resume un espectrograma en energía media por banda (dB) → pocas características
    return np.array([S_db[:, (freqs >= a) & (freqs < b)].mean() for a, b in zip(cortes_hz[:-1], cortes_hz[1:])])   # una por banda


def regresores_arx(u, y, na=1, nb=1, retardo=1):               # señal de control → filas para y[k] = Σ a·y[k−i] + Σ b·u[k−retardo−j] (identificación)
    k0 = max(na, nb + retardo - 1)                             # primera muestra con historia completa
    filas = [[*(y[k - i] for i in range(1, na + 1)), *(u[k - retardo - j] for j in range(nb))] for k in range(k0, len(y))]   # historia
    return np.array(filas), np.asarray(y[k0:])                 # X (regresores) e y (salida)
