"""simulacion.py — el lazo cerrado en Python con mi_pid.py, y los experimentos A–E cambiando solo el bloque EXPERIMENTO."""   # qué es
import json                                                    # leer ganancias.json (puente MATLAB → Python)
import math                                                    # exp, isfinite
import os                                                      # ver si existe el CSV de MATLAB
import random                                                  # ruido del sensor

import matplotlib                                              # gráficos
if not os.environ.get("MPLBACKEND"):                           # si no se pidió una ventana (QtAgg)
    matplotlib.use("Agg")                                      # se guarda como PNG (así funciona en PyCharm OSS)
import matplotlib.pyplot as plt                                # funciones de gráfico

import config as c                                             # los datos del proyecto
from mi_pid import PID                                         # nuestro controlador

# ======================= EXPERIMENTO (lo único que se cambia) =======================
GANANCIAS = "zn"                                               # "zn" o "pidtune" (o "libre"), sale de ganancias.json
SATURACION = False                                             # True = el actuador va de 0 a P_MAX
ANTIWINDUP = True                                              # True = clamping (solo importa con saturación)
TS = c.DT                                                      # tiempo de muestreo del PID (0,01 / 0,1 / 0,5 / 1)
RUIDO = 0.0                                                    # ruido del sensor (desviación, en la unidad)
USAR_D = True                                                  # False = PI (sin derivada)
NOMBRE = "paso8"                                               # nombre del PNG, para no sobrescribir
# ====================================================================================


class Bloque:                                                  # un Transfer Fcn K/(τs+1) calculado exacto en cada dt
    def __init__(self, K, tau):                                # recibe ganancia y constante de tiempo
        self.K = K                                             # ganancia del bloque
        self.a = math.exp(-c.DT / tau)                         # cuánto se conserva del valor anterior en un dt
        self.y = 0.0                                           # salida del bloque (parte en reposo)

    def paso(self, entrada):                                   # avanza un dt
        self.y = self.a * self.y + (1 - self.a) * self.K * entrada   # se acerca a K·entrada sin pasarse
        return self.y                                          # devuelve la salida nueva


with open("ganancias.json") as f:                              # abre las ganancias
    g = json.load(f)[GANANCIAS]                                # elige zn, pidtune o libre
pid = PID(g["Kp"], g["Ki"], g["Kd"] if USAR_D else 0.0,        # crea el PID con o sin derivada
          0.0 if SATURACION else -math.inf,                    # mínimo: 0 si satura, sin límite si no
          c.P_MAX if SATURACION else math.inf, ANTIWINDUP)     # máximo: P_MAX si satura
actuador, planta, sensor = Bloque(*c.GA), Bloque(*c.GP), Bloque(*c.H)   # los tres bloques del lazo
cada = max(1, round(TS / c.DT))                                # cada cuántos dt muestrea el PID
azar = random.Random(1)                                        # ruido repetible (misma semilla)
t, temp, pot = [], [], []                                      # historial para el gráfico
u, medida = 0.0, 0.0                                           # potencia y medición al partir
for k in range(int(round(c.T_FIN / c.DT))):                    # recorre todo el tiempo
    if k % cada == 0:                                          # ¿toca muestrear?
        leida = medida + (azar.gauss(0, RUIDO) if RUIDO else 0.0)   # lo que lee el sensor (con ruido)
        u = pid.calcular(c.SALTO, leida, TS)                   # el PID decide la potencia
    salida = planta.paso(actuador.paso(u))                     # actuador y planta avanzan un dt
    medida = sensor.paso(salida)                               # el sensor avanza un dt
    t.append((k + 1) * c.DT)                                   # guarda el tiempo
    temp.append(c.T_AMBIENTE + salida)                         # guarda la salida real (sobre el ambiente)
    pot.append(u)                                              # guarda la potencia
    if not math.isfinite(salida) or abs(salida) > 1e9:         # si se dispara
        print("El lazo NO se estabiliza (inestable)."); break  # avisa y corta

final = temp[-1] - c.T_AMBIENTE                                # subida final
mp = max(0.0, (max(temp) - c.T_AMBIENTE - final) / abs(final) * 100) if final else 0.0   # sobreimpulso %
fuera = [i for i, v in enumerate(temp) if abs(v - c.T_AMBIENTE - final) > 0.02 * abs(final)]   # fuera de ±2 %
ts = t[fuera[-1] + 1] if fuera and fuera[-1] + 1 < len(t) else None   # cuándo entra para siempre a la banda
print(f"Tmax = {max(temp):.2f} {c.UNIDAD}   Mp = {mp:.1f} %   ts = {ts if ts is None else round(ts, 1)} s   ess = {c.SALTO - final:.3f}")   # consola

fig, (a1, a2) = plt.subplots(2, 1, sharex=True, figsize=(9, 6))   # dos gráficos: salida y potencia
a1.plot(t, temp, label="Python (mi_pid.py)")                   # la salida simulada
if os.path.exists("respuesta_matlab.csv"):                     # si MATLAB dejó su curva
    import csv                                                 # para leerla
    m = list(csv.reader(open("respuesta_matlab.csv")))         # lee tiempo y salida
    a1.plot([float(r[0]) for r in m], [float(r[1]) for r in m], "k--", label="MATLAB")   # la dibuja punteada
a1.axhline(c.REFERENCIA, color="gray", lw=0.8)                 # línea de la referencia
a1.set_ylabel(f"Salida ({c.UNIDAD})"); a1.legend(); a1.grid(True)   # ejes y leyenda
a1.set_title(f"{c.NOMBRE} · {NOMBRE} · {GANANCIAS} · Mp = {mp:.1f} %")   # título con el resultado
a2.plot(t, pot, color="tab:red")                               # la potencia
a2.set_ylabel("Potencia (kW)"); a2.set_xlabel("Tiempo (s)"); a2.grid(True)   # ejes
plt.tight_layout()                                             # ordena
plt.savefig(f"{NOMBRE}_{c.NOMBRE}.png", dpi=120)               # guarda el PNG en la carpeta
print(f"Gráfico: {NOMBRE}_{c.NOMBRE}.png")                     # avisa dónde quedó
if os.environ.get("MPLBACKEND"):                               # si hay ventana
    plt.show()                                                 # la muestra
