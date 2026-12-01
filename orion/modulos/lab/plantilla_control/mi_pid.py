"""mi_pid.py — el PID digital con saturación y anti-windup (el mismo de la Biblia «Bajo Control»)."""   # qué es


class PID:                                                     # un controlador PID que se llama una vez por muestreo
    def __init__(self, Kp, Ki, Kd, u_min=0.0, u_max=float("inf"), antiwindup=True):   # recibe ganancias y límites
        self.Kp = Kp                                           # ganancia proporcional: empuja según el error de ahora
        self.Ki = Ki                                           # ganancia integral: corrige el error que se acumula
        self.Kd = Kd                                           # ganancia derivativa: frena según qué tan rápido cambia
        self.u_min = u_min                                     # lo mínimo que entrega el actuador (0 kW: no enfría)
        self.u_max = u_max                                     # lo máximo que entrega el actuador (P_MAX)
        self.antiwindup = antiwindup                           # True = clamping: congela la integral al saturar
        self.integral = 0.0                                    # suma acumulada del error (parte en cero)
        self.error_anterior = 0.0                              # error de la vuelta anterior (parte en cero)

    def calcular(self, referencia, medicion, dt):              # una vuelta: recibe lo que se quiere y lo que se mide
        error = referencia - medicion                          # cuánto falta para llegar
        integral_nueva = self.integral + error * dt            # HUECO 1: suma el error de este instante
        derivada = (error - self.error_anterior) / dt          # HUECO 2: qué tan rápido cambia el error
        u = self.Kp * error + self.Ki * integral_nueva + self.Kd * derivada   # HUECO 3: suma de las tres acciones
        u_saturada = min(max(u, self.u_min), self.u_max)       # el actuador no puede dar más que sus límites
        if (not self.antiwindup) or (u_saturada == u):         # anti-windup: si saturó, no sigue sumando
            self.integral = integral_nueva                     # guarda la integral solo cuando corresponde
        self.error_anterior = error                            # recuerda el error para la próxima derivada
        return u_saturada                                      # potencia que se aplica de verdad

    def reiniciar(self):                                       # deja el PID como recién creado
        self.integral = 0.0                                    # borra lo acumulado
        self.error_anterior = 0.0                              # borra el error anterior
