"""navegacion.py — capítulo 11: ocupación libre/ocupada/desconocida y A* que nunca cruza lo desconocido."""   # qué es
import heapq                                                   # cola de prioridad para A*

import numpy as np                                             # la grilla

DESCONOCIDO, LIBRE, OCUPADO = -1, 0, 1                         # valores de cada celda


class Grilla:                                                  # mapa local de ocupación
    def __init__(self, ancho_m, alto_m, celda_m=0.25):         # tamaño del mapa y de cada celda (m)
        self.celda = celda_m                                   # lado de la celda (m)
        self.m = np.full((int(round(alto_m / celda_m)), int(round(ancho_m / celda_m))), DESCONOCIDO, dtype=np.int8)   # todo parte desconocido

    def ij(self, p):                                           # metros → fila y columna
        return int(p[1] / self.celda), int(p[0] / self.celda)  # fila = y, columna = x

    def marcar_rect(self, x0, y0, x1, y1, valor):              # marca un rectángulo (m) con un valor
        i0, j0 = self.ij((x0, y0)); i1, j1 = self.ij((x1, y1)) # esquinas en celdas
        self.m[max(i0, 0):i1, max(j0, 0):j1] = valor           # rellena

    def ruta(self, a, b, margen_celdas=0):                     # A* de a hasta b (m); solo por celdas LIBRES
        ini, fin = self.ij(a), self.ij(b)                      # inicio y fin en celdas
        bloq = self.m != LIBRE                                 # desconocido u ocupado: no se pisa
        if margen_celdas:                                      # margen por tamaño del robot
            from scipy.ndimage import binary_dilation          # engorda los obstáculos
            bloq = binary_dilation(self.m == OCUPADO, iterations=margen_celdas) | (self.m == DESCONOCIDO)   # ocupado engordado + desconocido
        if bloq[ini] or bloq[fin]:                             # inicio o fin bloqueados
            return None                                        # sin ruta
        h = lambda c: abs(c[0] - fin[0]) + abs(c[1] - fin[1])  # heurística: distancia Manhattan
        abiertos = [(h(ini), 0, ini)]                          # (f = g + h, g, celda)
        previo, g = {ini: None}, {ini: 0}                      # de dónde se llegó y costo hasta ahí
        while abiertos:                                        # mientras quede por explorar
            _, gc, c = heapq.heappop(abiertos)                 # la celda más prometedora
            if c == fin:                                       # llegó
                camino = []                                    # reconstruye el camino
                while c is not None:                           # hacia atrás
                    camino.append(((c[1] + 0.5) * self.celda, (c[0] + 0.5) * self.celda)); c = previo[c]   # centro de la celda en m
                return camino[::-1]                            # del inicio al fin
            for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):  # 4 vecinos
                n = (c[0] + di, c[1] + dj)                     # vecino
                if not (0 <= n[0] < self.m.shape[0] and 0 <= n[1] < self.m.shape[1]) or bloq[n]:   # fuera o bloqueado
                    continue                                   # se salta
                if gc + 1 < g.get(n, 1e18):                    # camino más corto a n
                    g[n], previo[n] = gc + 1, c                # lo guarda
                    heapq.heappush(abiertos, (gc + 1 + h(n), gc + 1, n))   # lo agrega a la cola
        return None                                            # no hay ruta por lo conocido
