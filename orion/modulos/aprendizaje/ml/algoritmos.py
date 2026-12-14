"""algoritmos.py — Algoritmos clásicos escritos a mano en NumPy, para entender qué hace cada uno: regresión lineal y logística, k vecinos, árbol, bosque, boosting, k-medias y PCA."""   # qué es

# Preparar las herramientas

import numpy as np                                             # vectores y matrices


# 1) Regresión lineal: y ≈ X·w + b

class RegresionLineal:                                         # supervisado, salida continua
    def __init__(self, metodo="normal", lr=0.05, epocas=200, lote=None, l2=0.0, semilla=0):   # cómo se entrena
        self.metodo, self.lr, self.epocas, self.lote, self.l2, self.semilla = metodo, lr, epocas, lote, l2, semilla   # guarda opciones
        self.curva = []                                        # pérdida (ECM) por época

    def ajustar(self, X, y):                                   # aprende w y b
        n, d = X.shape                                         # muestras y características
        if self.metodo == "normal":                            # ecuación normal: w = (XᵀX + λI)⁻¹ Xᵀy (solución exacta)
            A = np.c_[X, np.ones(n)]                           # columna de unos para el sesgo b
            R = self.l2 * np.eye(d + 1); R[-1, -1] = 0         # regularización (no castiga el sesgo)
            sol = np.linalg.solve(A.T @ A + R, A.T @ y)        # resuelve el sistema lineal
            self.w, self.b = sol[:-1], sol[-1]                 # separa pesos y sesgo
            self.curva = [float(np.mean((A @ sol - y) ** 2))]  # ECM final
            return self                                        # listo
        rng = np.random.default_rng(self.semilla)              # descenso de gradiente: mismo arranque siempre
        self.w, self.b = np.zeros(d), 0.0                      # parte de cero
        lote = self.lote or n                                  # sin lote = gradiente completo; con lote = estocástico (SGD)
        for _ in range(self.epocas):                           # cada pasada por los datos
            idx = rng.permutation(n)                           # orden al azar
            for i in range(0, n, lote):                        # cada mini-lote
                j = idx[i:i + lote]                            # sus filas
                e = X[j] @ self.w + self.b - y[j]              # error de predicción
                gw = 2 * X[j].T @ e / len(j) + 2 * self.l2 * self.w   # ∂ECM/∂w
                gb = 2 * e.mean()                              # ∂ECM/∂b
                self.w -= self.lr * gw; self.b -= self.lr * gb # paso contra el gradiente (cuesta abajo)
            self.curva.append(float(np.mean((X @ self.w + self.b - y) ** 2)))   # ECM de la época
        return self                                            # listo

    def predecir(self, X):                                     # y = X·w + b
        return X @ self.w + self.b                             # predicción


# 2) Regresión logística (softmax): probabilidad de cada clase

def softmax(Z):                                                # convierte puntajes en probabilidades que suman 1
    Z = Z - Z.max(axis=1, keepdims=True)                       # resta el máximo (evita desborde numérico)
    E = np.exp(Z); return E / E.sum(axis=1, keepdims=True)     # e^z / Σe^z


class RegresionLogistica:                                      # supervisado, clasificación; con 2 clases equivale a la sigmoide
    def __init__(self, lr=0.5, epocas=300, l2=1e-3, lote=None, semilla=0):   # opciones
        self.lr, self.epocas, self.l2, self.lote, self.semilla = lr, epocas, l2, lote, semilla   # guarda
        self.curva = []                                        # entropía cruzada por época

    def ajustar(self, X, y):                                   # aprende W (d × clases) y b
        n, d = X.shape; k = int(y.max()) + 1                   # tamaños
        Y = np.eye(k)[y]                                       # etiquetas en one-hot
        rng = np.random.default_rng(self.semilla)              # repetible
        self.W, self.b = np.zeros((d, k)), np.zeros(k)         # parte de cero
        lote = self.lote or n                                  # lote completo por defecto
        for _ in range(self.epocas):                           # épocas
            idx = rng.permutation(n)                           # mezcla
            for i in range(0, n, lote):                        # mini-lotes
                j = idx[i:i + lote]                            # filas
                P = softmax(X[j] @ self.W + self.b)            # probabilidades
                G = (P - Y[j]) / len(j)                        # gradiente de la entropía cruzada respecto de los puntajes: P − Y
                self.W -= self.lr * (X[j].T @ G + self.l2 * self.W); self.b -= self.lr * G.sum(axis=0)   # paso
            P = softmax(X @ self.W + self.b)                   # todas las probabilidades
            self.curva.append(float(-np.mean(np.log(P[np.arange(n), y] + 1e-12))))   # pérdida de la época
        return self                                            # listo

    def probabilidades(self, X):                               # P(clase | x)
        return softmax(X @ self.W + self.b)                    # matriz (muestras × clases)

    def predecir(self, X):                                     # la clase más probable
        return self.probabilidades(X).argmax(axis=1)           # índice


# 3) k vecinos más cercanos: no entrena, recuerda

class KVecinos:                                                # clasifica por mayoría (o promedia) entre los k más parecidos
    def __init__(self, k=5, regresion=False):                  # opciones
        self.k, self.regresion = k, regresion                  # guarda

    def ajustar(self, X, y):                                   # «entrenar» = guardar los ejemplos
        self.X, self.y = X, y; return self                     # memoria

    def predecir(self, X):                                     # para cada punto nuevo
        D = ((X[:, None, :] - self.X[None]) ** 2).sum(axis=2)  # distancia² a todos los ejemplos
        cerca = np.argsort(D, axis=1)[:, :self.k]              # los k más cercanos
        vecinos = self.y[cerca]                                # sus etiquetas
        if self.regresion:                                     # salida continua
            return vecinos.mean(axis=1)                        # promedio
        return np.array([np.bincount(v).argmax() for v in vecinos])   # votación


# 4) Árbol de decisión (CART): preguntas de sí/no

class Arbol:                                                   # clasificación (Gini) o regresión (varianza)
    def __init__(self, profundidad=5, minimo_hoja=2, regresion=False, caracteristicas=None, semilla=0):   # opciones
        self.prof, self.min_hoja, self.regresion = profundidad, minimo_hoja, regresion   # límites de crecimiento (contra el sobreajuste)
        self.m = caracteristicas                               # cuántas columnas mirar en cada corte (None = todas; bosque usa menos)
        self.rng = np.random.default_rng(semilla)              # azar del bosque

    def _impureza(self, y):                                    # qué tan mezclado está un grupo
        if self.regresion:                                     # regresión
            return y.var() if len(y) else 0.0                  # varianza
        p = np.bincount(y, minlength=self.k) / max(len(y), 1)  # proporción de cada clase
        return 1.0 - np.sum(p ** 2)                            # Gini: 0 = puro

    def _hoja(self, y):                                        # valor de una hoja
        return float(y.mean()) if self.regresion else np.bincount(y, minlength=self.k) / len(y)   # promedio o proporciones

    def _crecer(self, X, y, nivel):                            # construye un nodo
        if nivel >= self.prof or len(y) < 2 * self.min_hoja or self._impureza(y) == 0:   # condición de parada
            return ("hoja", self._hoja(y))                     # hoja
        cols = np.arange(X.shape[1]) if not self.m else self.rng.choice(X.shape[1], self.m, replace=False)   # columnas candidatas
        mejor = (self._impureza(y), None, None)                # (impureza ponderada, columna, umbral)
        for c in cols:                                         # cada columna
            valores = np.unique(X[:, c])                       # valores distintos
            if len(valores) > 32:                              # muchos: se prueban 32 percentiles
                valores = np.unique(np.percentile(X[:, c], np.linspace(3, 97, 32)))   # umbrales candidatos
            for u in valores:                                  # cada umbral
                izq = X[:, c] <= u                             # pregunta: ¿x_c ≤ u?
                ni = izq.sum()                                 # cuántos van a la izquierda
                if ni < self.min_hoja or len(y) - ni < self.min_hoja:   # hoja demasiado chica
                    continue                                   # se salta
                imp = (ni * self._impureza(y[izq]) + (len(y) - ni) * self._impureza(y[~izq])) / len(y)   # impureza después del corte
                if imp < mejor[0] - 1e-12:                     # mejora
                    mejor = (imp, c, u)                        # guarda
        if mejor[1] is None:                                   # ningún corte mejora
            return ("hoja", self._hoja(y))                     # hoja
        c, u = mejor[1], mejor[2]; izq = X[:, c] <= u          # mejor pregunta
        return ("nodo", c, u, self._crecer(X[izq], y[izq], nivel + 1), self._crecer(X[~izq], y[~izq], nivel + 1))   # dos ramas

    def ajustar(self, X, y):                                   # aprende el árbol
        self.k = 0 if self.regresion else int(y.max()) + 1     # clases
        self.raiz = self._crecer(X, y, 0); return self         # crece desde la raíz

    def _bajar(self, x, n):                                    # recorre el árbol con una muestra
        while n[0] == "nodo":                                  # mientras haya preguntas
            n = n[3] if x[n[1]] <= n[2] else n[4]              # responde y baja
        return n[1]                                            # valor de la hoja

    def valores(self, X):                                      # hoja de cada muestra
        return np.array([self._bajar(x, self.raiz) for x in X])   # promedios o proporciones

    def predecir(self, X):                                     # predicción
        V = self.valores(X)                                    # hojas
        return V if self.regresion else V.argmax(axis=1)       # valor o clase


# 5) Bosque aleatorio: muchos árboles en paralelo, cada uno con otra muestra y otras columnas, votan

class Bosque:                                                  # reduce la varianza de un árbol solo
    def __init__(self, arboles=50, profundidad=8, regresion=False, semilla=0):   # opciones
        self.n, self.prof, self.regresion, self.semilla = arboles, profundidad, regresion, semilla   # guarda

    def ajustar(self, X, y):                                   # entrena los árboles
        rng = np.random.default_rng(self.semilla); n, d = X.shape   # azar y tamaños
        m = max(1, int(np.sqrt(d))) if not self.regresion else max(1, d // 3)   # columnas por corte (regla usual)
        self.k = 0 if self.regresion else int(y.max()) + 1     # clases
        self.arboles = []                                      # lista
        for i in range(self.n):                                # cada árbol
            j = rng.integers(0, n, n)                          # muestra con reemplazo (bootstrap)
            self.arboles.append(Arbol(self.prof, 2, self.regresion, m, semilla=self.semilla + i).ajustar(X[j], y[j]))   # árbol
            if not self.regresion:                             # clasificación: fija el número de clases del árbol
                self.arboles[-1].k = self.k                    # aunque su muestra no tenga todas
        return self                                            # listo

    def predecir(self, X):                                     # voto (o promedio)
        if self.regresion:                                     # regresión
            return np.mean([a.predecir(X) for a in self.arboles], axis=0)   # promedio
        P = np.mean([np.array([np.pad(v, (0, self.k - len(v))) for v in a.valores(X)]) for a in self.arboles], axis=0)   # proporciones promedio
        return P.argmax(axis=1)                                # clase con más votos


# 6) Boosting por gradiente: árboles en serie, cada uno corrige el error del anterior

class Boosting:                                                # regresión (ECM) o clasificación binaria (logística)
    def __init__(self, arboles=100, profundidad=3, lr=0.1, regresion=True):   # opciones
        self.n, self.prof, self.lr, self.regresion = arboles, profundidad, lr, regresion   # guarda

    def ajustar(self, X, y):                                   # entrena en serie
        y = y.astype(float)                                    # números
        self.base = y.mean() if self.regresion else np.log((y.mean() + 1e-9) / (1 - y.mean() + 1e-9))   # arranque: media o log-odds
        F = np.full(len(y), self.base); self.arboles = []      # predicción acumulada
        for _ in range(self.n):                                # cada árbol
            r = y - (F if self.regresion else 1 / (1 + np.exp(-F)))   # residuo = −gradiente de la pérdida
            a = Arbol(self.prof, 5, regresion=True).ajustar(X, r)   # árbol que aprende el residuo
            F += self.lr * a.predecir(X); self.arboles.append(a)   # suma un poco de su corrección
        return self                                            # listo

    def puntaje(self, X):                                      # suma de todos los árboles
        return self.base + self.lr * np.sum([a.predecir(X) for a in self.arboles], axis=0)   # F(x)

    def predecir(self, X):                                     # predicción
        F = self.puntaje(X)                                    # puntaje
        return F if self.regresion else (F > 0).astype(int)    # valor o clase (probabilidad > 0,5)


# 7) k-medias: agrupa sin etiquetas

class KMedias:                                                 # no supervisado
    def __init__(self, k=3, iteraciones=100, semilla=0):       # opciones
        self.k, self.it, self.semilla = k, iteraciones, semilla   # guarda

    def ajustar(self, X):                                      # busca k centros
        rng = np.random.default_rng(self.semilla)              # repetible
        C = [X[rng.integers(len(X))]]                          # primer centro al azar
        for _ in range(1, self.k):                             # k-means++: los demás, lejos de los ya elegidos
            d = np.min([((X - c) ** 2).sum(axis=1) for c in C], axis=0)   # distancia² al centro más cercano
            C.append(X[rng.choice(len(X), p=d / d.sum())])     # más probable cuanto más lejos
        self.C = np.array(C)                                   # centros iniciales
        for _ in range(self.it):                               # repetir hasta que no cambie
            g = self.asignar(X)                                # 1) cada punto a su centro más cercano
            nuevo = np.array([X[g == j].mean(axis=0) if np.any(g == j) else self.C[j] for j in range(self.k)])   # 2) centro = promedio del grupo
            if np.allclose(nuevo, self.C):                     # se estabilizó
                break                                          # termina
            self.C = nuevo                                     # actualiza
        self.inercia = float(((X - self.C[self.asignar(X)]) ** 2).sum())   # suma de distancias² (menor = grupos más compactos)
        return self                                            # listo

    def asignar(self, X):                                      # grupo de cada punto
        return ((X[:, None, :] - self.C[None]) ** 2).sum(axis=2).argmin(axis=1)   # centro más cercano


# 8) PCA: menos columnas, casi la misma información

class PCA:                                                     # análisis de componentes principales
    def __init__(self, componentes=2):                         # cuántas dimensiones dejar
        self.n = componentes                                   # guarda

    def ajustar(self, X):                                      # direcciones de mayor varianza
        self.media = X.mean(axis=0)                            # centro
        _, s, Vt = np.linalg.svd(X - self.media, full_matrices=False)   # descomposición en valores singulares
        self.ejes = Vt[:self.n]                                # componentes principales (direcciones)
        var = s ** 2; self.varianza_explicada = var[:self.n] / var.sum()   # fracción de información que guarda cada una
        return self                                            # listo

    def transformar(self, X):                                  # proyecta
        return (X - self.media) @ self.ejes.T                  # coordenadas en las nuevas direcciones
