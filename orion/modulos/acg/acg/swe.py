"""swe.py — F2: el mundo matemático selectivo (capítulos 04, 05, 06 y 11). Detalle solo donde sirve; el resto, memoria, fórmula o ancla."""   # qué es
import numpy as np                                             # vectores y mallas

from .contratos import ObjectState, Region                     # contratos de objeto y región
from .eventos import ColaEventos, RelojVirtual                 # memoria temporal

ORDEN = {"S0_purgado": 0, "S1_anclado": 1, "S2_comprimido": 2, "S3_predictivo": 3, "S4_activo": 4}   # para comparar niveles
PESOS = {"D": 0.15, "O": 0.25, "R": 0.30, "T": 0.10, "U": 0.10, "S": 0.10}   # pesos de ejemplo del capítulo 05 (suman 1)


def prioridad(valores, pesos=PESOS):                           # P = Σ w_i·valor_i, todo entre 0 y 1
    if abs(sum(pesos.values()) - 1) > 1e-9:                    # los pesos deben sumar 1
        raise ValueError("los pesos deben sumar 1")            # error explicado
    return sum(pesos[k] * float(valores.get(k, 0.0)) for k in pesos)   # suma ponderada


class Objeto:                                                  # un objeto del mundo con su nivel de detalle
    def __init__(self, id, region, pos, radio=0.1, puntos=2000, riesgo=0.0, interes=0.0, semilla=0):   # datos de partida
        self.id, self.region = id, region                      # identificador y sala
        self.pos = np.asarray(pos, float)                      # posición recordada (m)
        self.radio = radio                                     # tamaño aproximado (m)
        self.puntos = puntos                                   # cuántos puntos tiene la malla detallada
        self.riesgo, self.interes = riesgo, interes            # 0–1: riesgo y «interés de personalidad»
        self.semilla = semilla                                 # para reconstruir siempre la misma malla
        self.objetivo = False                                  # True si una tarea lo necesita
        self.anclas = []                                       # eventos pendientes de este objeto
        self.malla = None                                      # S4: puntos de la superficie (lo pesado)
        self.velocidades = None                                # S4: velocidad de cada punto (física de ejemplo)
        self.primitiva = {"centro": self.pos.copy(), "radio": radio}   # S2: forma compacta
        self.error_m = 0.0                                     # error de la forma compacta (m)
        self.estado = "S2_comprimido"                          # nivel de memoria actual
        self.desde_s = 0.0                                     # desde cuándo está en ese nivel (histéresis temporal)
        self.ultima_obs_s = -1.0                               # cuándo se observó (−1 = nunca)
        self.confirmado = False                                # memoria ≠ presencia: hay que volver a verlo
        self.reconstrucciones = 0                              # cuántas veces se rearmó la malla (coste de despertar)

    # -- transiciones con trabajo real (liberan o crean memoria de verdad) --
    def activar(self):                                         # S2/S3 → S4: rearma la malla desde la primitiva
        if self.malla is None:                                 # solo si no la tiene
            if self.primitiva is None:                         # venía purgado: no queda forma guardada
                self.primitiva = {"centro": self.pos.copy(), "radio": self.radio}   # se rearma desde el índice y la observación
                self.confirmado = False                        # hasta verlo de nuevo, es una reconstrucción
            rng = np.random.default_rng(self.semilla)          # misma malla cada vez (reproducible)
            d = rng.normal(size=(self.puntos, 3))              # direcciones al azar
            d /= np.linalg.norm(d, axis=1, keepdims=True)      # las deja de largo 1 (puntos sobre una esfera)
            self.malla = self.primitiva["centro"] + self.primitiva["radio"] * d   # superficie alrededor del centro
            self.velocidades = np.zeros_like(self.malla)       # parte quieta
            self.reconstrucciones += 1                         # cuenta el coste de despertar

    def comprimir(self):                                       # S4 → S2: guarda la forma compacta y BORRA la malla
        if self.malla is not None:                             # si había malla
            c = self.malla.mean(axis=0)                        # centro de los puntos
            r = np.linalg.norm(self.malla - c, axis=1)         # distancia de cada punto al centro
            self.primitiva = {"centro": c, "radio": float(r.mean())}   # esfera que mejor resume la malla
            self.error_m = float(np.abs(r - r.mean()).max())   # cuánto se aparta (m): se conserva el error
            self.malla = None                                  # libera la memoria de verdad
            self.velocidades = None                            # libera también las velocidades

    def purgar(self):                                          # → S0: solo queda el índice mínimo
        self.comprimir()                                       # primero sin malla
        self.primitiva = None                                  # sin forma compacta
        self.error_m = float("nan")                            # ya no se sabe el error

    def a_contrato(self, t):                                   # pasa a ObjectState para exponerlo (MCP, Studio)
        return ObjectState(id=self.id, timestamp_s=t, region_id=self.region, pos_m=[float(v) for v in self.pos],   # identidad y posición
                           ultima_observacion_s=self.ultima_obs_s, estado_memoria=self.estado,   # memoria
                           riesgo=self.riesgo, procedencia="simulado").validar()   # validado


class Mundo:                                                   # SWE: decide el nivel de cada objeto en cada paso
    def __init__(self, entrada_m=2.0, salida_m=2.5, residencia_s=0.5, ttl_purga_s=60.0, siempre_activo=False):   # parámetros
        self.reloj = RelojVirtual()                            # reloj simulado
        self.eventos = ColaEventos(self.reloj)                 # memoria temporal
        self.regiones = {}                                     # id → Region
        self.objetos = {}                                      # id → Objeto
        self.entrada_m, self.salida_m = entrada_m, salida_m    # radios de la burbuja con histéresis (capítulo 35)
        self.residencia_s = residencia_s                       # tiempo mínimo antes de bajar de nivel
        self.ttl_purga_s = ttl_purga_s                         # sin ver una sala por este tiempo → purgar
        self.siempre_activo = siempre_activo                   # línea base: todo en S4 siempre (para comparar)
        self.registro = []                                     # (t, id, de, a, motivo)
        self.cambios_detectados = []                           # objetos que se movieron mientras no se miraba

    def agregar_region(self, id, caja, conexiones=()):         # agrega una sala
        self.regiones[id] = Region(id=id, caja_m=list(caja), conexiones=list(conexiones)).validar()   # contrato validado

    def agregar(self, obj):                                    # agrega un objeto
        self.objetos[obj.id] = obj                             # lo guarda
        if self.siempre_activo:                                # en la línea base
            obj.activar(); obj.estado = "S4_activo"            # parte con todo el detalle

    def region_de(self, p):                                    # en qué sala está un punto
        for r in self.regiones.values():                       # recorre las salas
            c = r.caja_m                                       # su caja
            if c[0] <= p[0] <= c[3] and c[1] <= p[1] <= c[4]:  # dentro en x e y
                return r.id                                    # esta sala
        return None                                            # fuera de todo mapa conocido

    def _poner(self, o, nuevo, motivo):                        # cambia el nivel, hace el trabajo real y lo anota
        if o.estado == nuevo:                                  # nada que hacer
            return                                             # sale
        if nuevo == "S4_activo":                               # subir a activo
            o.activar()                                        # rearma la malla
        elif nuevo == "S0_purgado":                            # bajar a purgado
            o.purgar()                                         # borra casi todo
        else:                                                  # S1, S2 o S3
            o.comprimir()                                      # sin malla, con forma compacta
        self.registro.append((self.reloj.t, o.id, o.estado, nuevo, motivo))   # motivo de activación o suspensión
        o.estado, o.desde_s = nuevo, self.reloj.t              # nivel nuevo y desde cuándo

    def actualizar(self, robot):                               # decide el nivel de cada objeto (ciclo del capítulo 04)
        robot = np.asarray(robot, float)                       # posición del robot (m)
        sala = self.region_de(robot)                           # sala actual
        if sala:                                               # si está en una sala conocida
            self.regiones[sala].ultima_observacion_s = self.reloj.t   # la sala se está observando
        self.eventos.revisar()                                 # vence lo que corresponda
        vivos = {a.object_id for a in self.eventos.pendientes()}   # objetos con eventos pendientes
        for o in self.objetos.values():                        # recorre los objetos
            if self.siempre_activo:                            # la línea base no decide nada
                continue                                       # todo queda en S4
            d = float(np.linalg.norm(o.pos[:2] - robot[:2]))   # distancia en el plano (m)
            limite = self.salida_m if o.estado == "S4_activo" else self.entrada_m   # histéresis de radios
            puede_bajar = self.reloj.t - o.desde_s >= self.residencia_s   # histéresis de tiempo
            if o.riesgo >= 1.0:                                # riesgo inadmisible: restricción dura, no promedio
                nuevo, motivo = "S4_activo", "riesgo inadmisible: se mantiene vigilado"   # nunca se degrada
            elif d <= limite or o.objetivo:                    # dentro de la burbuja o lo pide una tarea
                nuevo, motivo = "S4_activo", f"dentro de la burbuja ({d:.2f} m ≤ {limite} m)" if d <= limite else "objetivo pendiente"   # activar
            elif o.id in vivos:                                # fuera, pero con evento pendiente
                nuevo, motivo = "S3_predictivo", "evento pendiente: se conserva la predicción"   # predictivo
            elif o.region == sala:                             # en la misma sala, lejos
                nuevo, motivo = "S2_comprimido", "misma sala, fuera de la burbuja"   # comprimido
            else:                                              # en otra sala
                vista = self.regiones[o.region].ultima_observacion_s   # cuándo se vio esa sala
                if self.reloj.t - vista > self.ttl_purga_s:    # hace mucho
                    nuevo, motivo = "S0_purgado", "sala sin ver más allá del TTL"   # purgar
                else:                                          # hace poco
                    nuevo, motivo = "S1_anclado", "otra sala: solo índice y última observación"   # anclado
            if ORDEN[nuevo] < ORDEN[o.estado] and not puede_bajar:   # quiere bajar demasiado pronto
                continue                                       # espera el tiempo mínimo (evita parpadeo)
            self._poner(o, nuevo, motivo)                      # aplica el cambio
            if o.region != sala and o.estado != "S4_activo":   # lo que no se ve
                o.confirmado = False                           # deja de estar confirmado

    def observar(self, vistos, tolerancia_m=0.05):             # al (re)entrar: comparar lo visto con la memoria (SWE-02)
        for id, pos in vistos.items():                         # cada objeto que la cámara ve
            pos = np.asarray(pos, float)                       # posición observada
            o = self.objetos.get(id)                           # lo recordado
            if o is None:                                      # objeto nuevo
                continue                                       # (se agregaría al mapa con su propia identificación)
            if np.linalg.norm(pos - o.pos) > tolerancia_m:     # se movió mientras no se miraba
                self.cambios_detectados.append((self.reloj.t, id, o.pos.copy(), pos.copy()))   # se registra el cambio
                o.pos = pos                                    # se corrige la memoria
                o.primitiva = {"centro": pos.copy(), "radio": o.radio}   # forma compacta en el lugar nuevo
                o.malla = None                                 # la malla vieja ya no sirve
                if o.estado == "S4_activo":                    # si estaba activo
                    o.activar()                                # se rearma en el lugar correcto
                self.regiones[o.region].version += 1           # nueva revisión del mapa de esa sala
            o.confirmado, o.ultima_obs_s = True, self.reloj.t  # visto ahora: confirmado

    def paso_fisica(self, dt=0.01, robot=(0, 0, 0)):           # trabajo por paso: solo los objetos activos tienen física
        robot = np.asarray(robot, float)                       # posición del robot
        n = 0                                                  # puntos calculados (medida de trabajo)
        for o in self.objetos.values():                        # recorre
            if o.malla is None:                                # sin malla no hay física por fotograma
                continue                                       # S0–S3 cuestan cero aquí
            o.velocidades[:, 2] -= 9.81 * dt                   # gravedad sobre cada punto
            o.malla += o.velocidades * dt                      # integra posición (Euler)
            bajo = o.malla[:, 2] < 0.0                         # puntos que atraviesan el piso
            o.malla[bajo, 2] = 0.0                             # contacto: quedan sobre el piso
            o.velocidades[bajo] *= 0.0                         # y se detienen
            dist = np.linalg.norm(o.malla - robot, axis=1)     # distancia de cada punto al robot (colisión)
            o.cerca_m = float(dist.min())                      # punto más cercano (para el color por distancia)
            n += len(o.malla)                                  # suma trabajo
        self.reloj.avanzar(dt)                                 # avanza el reloj virtual
        return n                                               # puntos calculados en este paso

    def resumen(self):                                         # cuántos objetos hay en cada nivel
        r = {k: 0 for k in ORDEN}                              # contador por nivel
        for o in self.objetos.values():                        # recorre
            r[o.estado] += 1                                   # suma
        return r                                               # devuelve el conteo
