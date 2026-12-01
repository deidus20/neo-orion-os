"""controlador_iot.py — nuestro PID por internet: lee la medida por MQTT, calcula con mi_pid.py y publica la potencia."""   # qué es
import json                                                    # mensajes en JSON
import threading                                               # candado para compartir datos entre hilos

import matplotlib                                              # gráficos
import matplotlib.pyplot as plt                                # funciones de gráfico
from matplotlib.animation import FuncAnimation                 # gráfico en vivo
import paho.mqtt.client as mqtt                                # cliente MQTT

import config as c                                             # los datos del proyecto
from mi_pid import PID                                         # nuestro controlador

GANANCIAS = "pidtune"                                          # "pidtune", "zn" o "libre" (desde ganancias.json)
g = json.load(open("ganancias.json"))[GANANCIAS]               # lee las ganancias elegidas
pid = PID(g["Kp"], g["Ki"], g["Kd"], 0.0, c.P_MAX, True)       # PID con saturación 0..P_MAX y anti-windup
ref = {"valor": c.REFERENCIA}                                  # referencia (el docente la puede cambiar)
datos = {"t": [], "temp": [], "pot": []}                       # historial para el gráfico
candado = threading.Lock()                                     # evita leer y escribir a la vez
ultimo = {"t": None}                                           # tiempo de la medida anterior (para el dt)


def al_llegar(cli, _u, msg):                                   # se llama con cada mensaje
    m = json.loads(msg.payload)                                # pasa el texto a datos
    if msg.topic == c.TOPICO_DOCENTE:                          # evento del docente
        if "referencia" in m:                                  # si cambia la referencia
            ref["valor"] = float(m["referencia"])              # la actualiza
        return                                                 # nada más que hacer
    dt = (m["t"] - ultimo["t"]) if ultimo["t"] is not None else 0.5   # tiempo desde la medida anterior
    ultimo["t"] = m["t"]                                       # recuerda esta medida
    if dt <= 0:                                                # medida repetida o desordenada
        return                                                 # se ignora
    u = pid.calcular(ref["valor"], m["temperatura"], dt)       # el PID decide la potencia
    cli.publish(c.TOPICO_POTENCIA, json.dumps({"potencia": round(u, 3)}), qos=0)   # la envía a la planta
    with candado:                                              # guarda para el gráfico
        datos["t"].append(m["t"]); datos["temp"].append(m["temperatura"]); datos["pot"].append(u)   # agrega el punto


cli = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)            # crea el cliente
cli.on_message = al_llegar                                     # qué hacer al recibir
cli.connect(c.BROKER, c.PUERTO)                                # se conecta
cli.subscribe([(c.TOPICO_MEDIDA, 0), (c.TOPICO_DOCENTE, 1)])   # escucha medida y docente
cli.loop_start()                                               # escucha en segundo plano
print(f"Controlando {c.NOMBRE} con {GANANCIAS}: Kp={g['Kp']} Ki={g['Ki']} Kd={g['Kd']}")   # aviso

fig, (a1, a2) = plt.subplots(2, 1, sharex=True, figsize=(9, 6))   # dos gráficos
l1, = a1.plot([], [], label="Medida")                          # línea de la medida
l2, = a2.plot([], [], color="tab:red")                         # línea de la potencia
a1.set_ylabel(f"Salida ({c.UNIDAD})"); a2.set_ylabel("Potencia (kW)"); a2.set_xlabel("Tiempo (s)")   # ejes
a1.grid(True); a2.grid(True)                                   # grillas


def dibujar(_):                                                # refresca el gráfico
    with candado:                                              # lee los datos sin choques
        l1.set_data(datos["t"], datos["temp"]); l2.set_data(datos["t"], datos["pot"])   # actualiza las líneas
    for a in (a1, a2):                                         # en ambos gráficos
        a.relim(); a.autoscale_view()                          # reajusta la escala
    a1.set_title(f"{c.NOMBRE} · ref {ref['valor']} {c.UNIDAD}")   # título con la referencia
    return l1, l2                                              # líneas cambiadas


anim = FuncAnimation(fig, dibujar, interval=500, cache_frame_data=False)   # refresca cada 0,5 s (se guarda en variable)
if matplotlib.get_backend().lower() == "agg":                  # sin ventana (PyCharm OSS sin Qt)
    print("Sin ventana: corre con  MPLBACKEND=QtAgg python controlador_iot.py  (pip install PyQt6)")   # cómo verlo
    import time                                                # para esperar
    while True:                                                # sigue controlando igual
        time.sleep(1)                                          # sin gráfico
plt.show()                                                     # abre la ventana en vivo
