"""eventos.py — memoria temporal (capítulo 06): eventos que se guardan como fórmula y se revisan cuando toca, sin simularlos."""   # qué es
import heapq                                                   # cola de prioridad: saca siempre el evento más próximo
import math                                                    # exp para el modelo de enfriamiento

from .contratos import TemporalAnchor, ErrorContrato           # el contrato del evento


class RelojVirtual:                                            # reloj simulado: no hay que esperar minutos reales
    def __init__(self, t=0.0):                                 # parte en t segundos
        self.t = float(t)                                      # tiempo actual (s)

    def avanzar(self, dt):                                     # avanza dt segundos
        if dt < 0:                                             # el reloj monotónico no retrocede
            raise ValueError("el reloj no puede retroceder")   # error explicado
        self.t += dt                                           # suma el tiempo
        return self.t                                          # devuelve la hora nueva


MODELOS = {                                                    # modelos F(x0, t − t0) conocidos (capítulo 06)
    "expected_completion": lambda x0, dt: max(0.0, x0["duracion_s"] - dt),   # segundos que faltan (nunca negativo)
    "llegada": lambda x0, dt: max(0.0, x0["d_m"] / x0["v_ms"] - dt) if x0["v_ms"] > 0 else None,   # t = d/v; sin v no hay estimación
    "enfriamiento": lambda x0, dt: x0["Ta"] + (x0["T0"] - x0["Ta"]) * math.exp(-x0["k"] * dt),   # T = Ta + (T0−Ta)·e^(−k·t)
}


class ColaEventos:                                             # guarda anclas y las va venciendo según el reloj
    def __init__(self, reloj):                                 # recibe el reloj (virtual o real)
        self.reloj = reloj                                     # reloj compartido
        self.anclas = {}                                       # id → (ancla, estado inicial x0)
        self._cola = []                                        # montón (heap) de (due_s, id)
        self.registro = []                                     # bitácora: (t, id, de, a, motivo)

    def _cambiar(self, a, nuevo, motivo):                      # cambia el estado y lo anota
        self.registro.append((self.reloj.t, a.id, a.status, nuevo, motivo))   # bitácora con motivo
        a.status = nuevo                                       # estado nuevo

    def programar(self, id, modelo, x0, duracion_revision_s, ttl_s, region_id="", object_id=""):   # crea un evento
        if modelo not in MODELOS:                              # modelo conocido
            raise ErrorContrato(f"modelo desconocido {modelo}")   # error explicado
        t0 = self.reloj.t                                      # inicia ahora
        a = TemporalAnchor(id=id, timestamp_s=t0, region_id=region_id, object_id=object_id, model=modelo,   # el ancla
                           t0_s=t0, due_s=t0 + duracion_revision_s, ttl_s=t0 + ttl_s).validar()   # con sus tiempos validados
        self.anclas[id] = (a, dict(x0))                        # guarda el ancla y su estado inicial
        heapq.heappush(self._cola, (a.due_s, id))              # la pone en la cola por fecha de revisión
        return a                                               # devuelve el ancla

    def estimar(self, id):                                     # evalúa x̂(t) = F(x0, t − t0) solo cuando se pide
        a, x0 = self.anclas[id]                                # busca el ancla
        return MODELOS[a.model](x0, self.reloj.t - a.t0_s)     # calcula la predicción ahora

    def revisar(self):                                         # vence lo que corresponda según el reloj
        vencidos = []                                          # eventos que pasan a "due"
        while self._cola and self._cola[0][0] <= self.reloj.t:   # mientras el más próximo ya llegó
            _, id = heapq.heappop(self._cola)                  # lo saca de la cola
            a, _ = self.anclas.get(id, (None, None))           # busca el ancla
            if a is None or a.status != "scheduled":           # cancelado o ya tratado
                continue                                       # se salta
            self._cambiar(a, "due", "llegó la hora de revisar: pedir observación o telemetría")   # no significa terminado
            vencidos.append(a)                                 # se informa
        for a, _ in self.anclas.values():                      # revisa caducidad
            if a.status in ("scheduled", "due") and self.reloj.t > a.ttl_s:   # se pasó del TTL sin verificar
                self._cambiar(a, "expired", "TTL vencido sin verificación: la predicción ya no vale")   # caduca
        return vencidos                                        # lista de eventos por revisar

    def verificar(self, id, observado_ok):                     # una observación real confirma o desmiente
        a, _ = self.anclas[id]                                 # busca el ancla
        if a.status not in ("due", "scheduled"):               # solo lo pendiente se verifica
            raise ErrorContrato(f"{id} está en {a.status}: no se puede verificar")   # error explicado
        self._cambiar(a, "verified" if observado_ok else "failed", "observación directa")   # resultado
        return a                                               # devuelve el ancla

    def cancelar(self, id):                                    # anula un evento
        a, _ = self.anclas[id]                                 # busca el ancla
        if a.status in ("scheduled", "due"):                   # solo lo pendiente se cancela
            self._cambiar(a, "cancelled", "cancelado")         # anotado
        return a                                               # devuelve el ancla

    def pendientes(self):                                      # anclas que siguen vivas
        return [a for a, _ in self.anclas.values() if a.status in ("scheduled", "due")]   # filtro
