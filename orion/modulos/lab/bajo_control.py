"""bajo_control.py — control automático del laboratorio, con el método de la Biblia de Davis («Bajo Control», EAI6132 Duoc UC).   # qué es este archivo

Camino: identificar la planta → control P y Kcr → PI → Ziegler-Nichols → saturación y anti-windup → PID digital
en Python (igual al de MATLAB) → IoT por MQTT. Regla de la casa: cada línea lleva su comentario de qué hace.
"""
import csv                                                     # leer el archivo del escalón (tiempo, salida)
import json                                                    # guardar y leer las ganancias (puente MATLAB → Python)
import math                                                    # pi, exp, raíces
import random                                                  # ruido del sensor en los experimentos

import numpy as np                                             # vectores y cuentas rápidas
import control                                                 # python-control: tf, feedback, margin, step


# ------------------------------------------------------------------ Etapa 1 · identificar la planta
def identificar(ruta_csv, du, col_t=0, col_y=1):               # G(s) = K·e^(−θs)/(τs+1) desde un escalón
    t, y = [], []                                              # listas para tiempo y salida
    with open(ruta_csv, newline="") as f:                      # abre el CSV
        for fila in csv.reader(f):                             # recorre cada fila
            try:                                               # las filas de texto (encabezado) se saltan
                t.append(float(fila[col_t])); y.append(float(fila[col_y]))   # guarda tiempo y salida
            except (ValueError, IndexError):                   # si no es número
                continue                                       # sigue con la próxima fila
    t, y = np.array(t), np.array(y)                            # pasa a vectores
    yf = float(np.mean(y[-10:]))                               # valor final: promedio de los últimos 10
    i0 = int(np.argmax(y > 0))                                 # primer dato que se mueve
    theta = float(t[i0 - 1]) if i0 > 0 else 0.0                # retardo θ: el instante anterior
    K = yf / du                                                # ganancia: Δsalida / Δentrada
    i63 = int(np.argmax(y >= 0.632 * yf))                      # cuándo llega al 63,2 % del final
    tau = float(t[i63]) - theta                                # constante de tiempo τ, contada desde θ
    ym = np.where(t >= theta, K * du * (1 - np.exp(-(t - theta) / tau)), 0.0)   # curva del modelo
    err = float(np.max(np.abs(y - ym)))                        # error máximo entre datos y modelo
    return {"K": K, "tau": tau, "theta": theta, "valor_final": yf,              # devuelve el modelo
            "error_max": err, "error_pct": 100 * err / yf if yf else None,     # y qué tan bien calza
            "t98": theta + 4 * tau}                                             # tiempo al 98 %


# ------------------------------------------------------------------ bloques del lazo
def tf(num, den):                                              # función de transferencia desde listas
    return control.tf(num, den)                                # usa python-control


def lazo_cerrado(C, Ga, Gp, H):                                # T(s) = C·Ga·Gp / (1 + C·Ga·Gp·H)
    return control.feedback(C * Ga * Gp, H)                    # igual que feedback(C*Ga*Gp, H) en MATLAB


def respuesta(T, salto=1.0, t_fin=150.0, dt=0.01):             # respuesta al escalón de un lazo cerrado
    t = np.arange(0, t_fin + dt, dt)                           # vector de tiempo
    t, y = control.step_response(salto * T, t)                 # simula el escalón
    return t, np.asarray(y).ravel()                            # devuelve tiempo y salida


def metricas(t, y, ref):                                       # Mp, ts (±2 %) y ess, como stepinfo + dcgain
    final = float(y[-1])                                       # valor final
    mp = max(0.0, (float(np.max(y)) - final) / abs(final) * 100) if final else 0.0   # sobreimpulso en %
    fuera = np.where(np.abs(y - final) > 0.02 * abs(final))[0] # instantes fuera de la banda de ±2 %
    ts = float(t[fuera[-1] + 1]) if len(fuera) and fuera[-1] + 1 < len(t) else (0.0 if not len(fuera) else None)   # último ingreso a la banda
    return {"Mp": round(mp, 2), "ts": None if ts is None else round(ts, 2),   # sobreimpulso y establecimiento
            "ess": round(ref - final, 4), "final": round(final, 4)}          # error estacionario y final


# ------------------------------------------------------------------ Etapa 2 · ganancia crítica
def kcr_pcr(Ga, Gp, H):                                        # [Kcr,~,wcr] = margin(Ga*Gp*H); Pcr = 2π/wcr
    gm, _pm, wcg, _wcp = control.margin(Ga * Gp * H)           # margen de ganancia y su frecuencia
    return float(gm), 2 * math.pi / float(wcg)                 # Kcr (veces) y Pcr (segundos)


# ------------------------------------------------------------------ Etapa 4 · Ziegler-Nichols
def ziegler_nichols(Kcr, Pcr):                                 # tabla de ZN por oscilación sostenida
    p = {"Kp": 0.50 * Kcr, "Ki": 0.0, "Kd": 0.0}               # P: Kp = 0,5·Kcr
    pi_kp = 0.45 * Kcr                                         # PI: Kp = 0,45·Kcr
    pi = {"Kp": pi_kp, "Ki": pi_kp / (Pcr / 1.2), "Kd": 0.0}   # PI: Ti = Pcr/1,2 → Ki = Kp/Ti
    pid_kp = 0.60 * Kcr                                        # PID: Kp = 0,6·Kcr
    pid = {"Kp": pid_kp, "Ki": pid_kp / (Pcr / 2), "Kd": pid_kp * (Pcr / 8)}   # Ti = Pcr/2, Td = Pcr/8
    return {"P": p, "PI": pi, "PID": pid}                      # las tres sintonías


def controlador(g, N=None):                                    # C(s) = Kp + Ki/s + Kd·s (D filtrada si hay N)
    s = control.tf("s")                                        # variable de Laplace
    C = control.tf([g["Kp"]], [1])                             # parte proporcional
    if g.get("Ki"):                                            # si hay integral
        C = C + g["Ki"] / s                                    # suma Ki/s
    if g.get("Kd"):                                            # si hay derivada
        C = C + (g["Kd"] * s if not N else g["Kd"] * N * s / (s + N))   # D pura o filtrada (Simulink: N = 100)
    return C                                                   # devuelve el controlador


# ------------------------------------------------------------------ Etapa 6 · el PID digital (mi_pid.py)
class PID:                                                     # el mismo PID de la Biblia, con anti-windup
    def __init__(self, Kp, Ki, Kd, u_min=0.0, u_max=float("inf"), antiwindup=True):   # ganancias y límites
        self.Kp, self.Ki, self.Kd = Kp, Ki, Kd                 # ganancias
        self.u_min, self.u_max = u_min, u_max                  # límites del actuador
        self.antiwindup = antiwindup                           # True = clamping
        self.integral = 0.0                                    # suma acumulada del error
        self.error_anterior = 0.0                              # error de la vez anterior

    def calcular(self, referencia, medicion, dt):              # una vuelta del controlador
        error = referencia - medicion                          # cuánto falta
        integral_nueva = self.integral + error * dt            # HUECO 1: acumula el error
        derivada = (error - self.error_anterior) / dt          # HUECO 2: qué tan rápido cambia el error
        u = self.Kp * error + self.Ki * integral_nueva + self.Kd * derivada   # HUECO 3: suma de las tres acciones
        u_sat = min(max(u, self.u_min), self.u_max)            # saturación: el actuador no da más que su límite
        if (not self.antiwindup) or (u_sat == u):              # anti-windup: solo guarda la integral si no saturó
            self.integral = integral_nueva                     # actualiza la integral
        self.error_anterior = error                            # recuerda el error para la próxima derivada
        return u_sat                                           # potencia que se aplica


def simular_digital(Ga, Gp, H, g, salto=10.0, t_fin=150.0, dt=0.01, Ts=None, u_min=-math.inf, u_max=math.inf,   # bloques, ganancias, salto, tiempos y límites
                    antiwindup=True, ruido=0.0, usar_d=True, semilla=1):          # como simulacion.py de la Biblia
    bloques = [_Bloque(Ga, dt), _Bloque(Gp, dt), _Bloque(H, dt)]   # actuador, planta y sensor, cada uno por su lado
    pid = PID(g["Kp"], g["Ki"], g["Kd"] if usar_d else 0.0, u_min, u_max, antiwindup)   # el controlador
    Ts = Ts or dt                                              # tiempo de muestreo (si no, el mismo dt)
    cada = max(1, round(Ts / dt))                              # cada cuántos pasos mide y actúa
    rng = random.Random(semilla)                               # ruido repetible
    t, y, u_hist = [], [], []                                  # historial
    u, medida = 0.0, 0.0                                       # potencia y medición iniciales
    for k in range(int(round(t_fin / dt))):                    # avanza en el tiempo, paso a paso
        if k % cada == 0:                                      # toca muestrear
            leida = medida + (rng.gauss(0, ruido) if ruido else 0.0)   # lo que lee el sensor, con ruido
            u = pid.calcular(salto, leida, Ts)                 # el PID decide la potencia
        p = bloques[0].paso(u)                                 # el actuador responde a la potencia
        salida = bloques[1].paso(p)                            # la planta responde al actuador
        medida = bloques[2].paso(salida)                       # el sensor responde a la planta
        t.append((k + 1) * dt); y.append(salida); u_hist.append(u)   # guarda el instante ya avanzado
        if not math.isfinite(salida) or abs(salida) > 1e9:     # si explota
            break                                              # se corta: el lazo es inestable
    return np.array(t), np.array(y), np.array(u_hist)          # tiempo, salida y potencia


class _Bloque:                                                 # un bloque Transfer Fcn discretizado (ZOH exacto)
    def __init__(self, G, dt):                                 # recibe la función y el paso
        d = control.c2d(control.tf2ss(G), dt, "zoh")           # espacio de estados discreto
        self.A, self.B = np.asarray(d.A), np.asarray(d.B)      # matrices de avance
        self.C, self.D = np.asarray(d.C), np.asarray(d.D)      # matrices de salida
        self.x = np.zeros((self.A.shape[0], 1))                # parte en reposo

    def paso(self, entrada):                                   # avanza un dt con la entrada dada
        self.x = self.A @ self.x + self.B * entrada            # nuevo estado
        return float((self.C @ self.x + self.D * entrada).item())   # salida ya actualizada (igual que estanque.py)


# ------------------------------------------------------------------ el camino completo de una planta
def camino(Ga, Gp, H, salto=10.0, Pmax=None, t_fin=150.0):     # etapas 2 a 6 de una vez
    Kcr, Pcr = kcr_pcr(Ga, Gp, H)                              # ganancia y período críticos
    zn = ziegler_nichols(Kcr, Pcr)                             # sintonías de Ziegler-Nichols
    tabla = {}                                                 # resultados por controlador
    for nombre, g in zn.items():                               # P, PI y PID
        t, y = respuesta(lazo_cerrado(controlador(g), Ga, Gp, H), salto, t_fin)   # lazo cerrado lineal
        tabla[nombre] = metricas(t, y, salto)                  # Mp, ts, ess
    res = {"Kcr": round(Kcr, 3), "Pcr": round(Pcr, 3), "zn": zn, "tabla": tabla}   # junta todo
    if Pmax:                                                   # si el actuador tiene límite
        for aw in (False, True):                               # sin y con anti-windup
            t, y, _ = simular_digital(Ga, Gp, H, zn["PID"], salto, t_fin, u_min=0.0, u_max=Pmax, antiwindup=aw)   # simula de 0 a Pmax
            res["antiwindup" if aw else "sin_antiwindup"] = metricas(t, y, salto)   # guarda el resultado
    return res                                                 # devuelve el camino completo


def guardar_ganancias(ruta, Pmax, zn_pid, pidtune=None):       # JSON igual al del Paso 6 (MATLAB → Python)
    datos = {"Pmax": Pmax, "zn": zn_pid}                       # potencia máxima y ZN
    if pidtune:                                                # si vino pidtune desde MATLAB
        datos["pidtune"] = pidtune                             # también se guarda
    with open(ruta, "w") as f:                                 # abre el archivo
        json.dump(datos, f, indent=2)                          # lo escribe ordenado
    return ruta                                                # devuelve dónde quedó


# ------------------------------------------------------------------ sintonía libre (parecida a pidtune)
def sintonia_libre(Ga, Gp, H, mp_max=10.0, t_fin=150.0):     # busca un PID tranquilo cuando no hay MATLAB
    from scipy.optimize import minimize                        # optimizador de SciPy
    Kcr, Pcr = kcr_pcr(Ga, Gp, H)                              # parte desde lo crítico
    z = ziegler_nichols(Kcr, Pcr)["PID"]                       # semilla: ZN dividido por 5 (más calmado)
    x0 = np.array([z["Kp"], z["Ki"], z["Kd"]]) / 5             # punto de partida
    t = np.arange(0, t_fin, 0.05)                              # tiempo de evaluación

    def costo(x):                                              # qué tan mala es una sintonía
        if np.any(x < 0):                                      # ganancias negativas no valen
            return 1e9                                         # castigo enorme
        T = lazo_cerrado(controlador({"Kp": x[0], "Ki": x[1], "Kd": x[2]}), Ga, Gp, H)   # lazo cerrado
        if np.any(np.real(control.poles(T)) >= 0):             # si es inestable
            return 1e9                                         # castigo enorme
        _, y = control.step_response(T, t)                     # escalón unitario
        y = np.asarray(y).ravel()                              # a vector plano
        itae = float(np.sum(t * np.abs(1 - y)) * 0.05)         # ITAE: error por tiempo, castiga lo lento
        mp = max(0.0, (y.max() - 1) * 100)                     # sobreimpulso en %
        return itae + 50 * max(0.0, mp - mp_max) ** 2          # castiga pasarse del Mp pedido

    r = minimize(costo, x0, method="Nelder-Mead", options={"maxiter": 600, "xatol": 1e-4, "fatol": 1e-4})   # busca
    kp, ki, kd = (float(v) for v in r.x)                       # ganancias encontradas
    return {"Kp": round(kp, 3), "Ki": round(ki, 3), "Kd": round(kd, 3),          # resultado
            "nota": "Sintonía libre (ITAE con Mp ≤ %.0f %%). Parecida a pidtune, no idéntica: si tienes MATLAB, usa pidtune." % mp_max}   # aviso honesto: no es pidtune
