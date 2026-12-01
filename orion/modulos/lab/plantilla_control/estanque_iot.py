"""estanque_iot.py — planta virtual conectada: publica la medida y obedece la potencia (con un ESP32 real, solo cambia este archivo)."""   # qué es
import collections                                             # fila de espera para simular retardo de red
import json                                                    # mensajes del docente en JSON
import math                                                    # exp
import random                                                  # ruido del sensor
import time                                                    # reloj

import paho.mqtt.client as mqtt                                # cliente MQTT

import config as c                                             # los datos del proyecto

DT = 0.5                                                       # cada cuánto publica (s), como en el curso
RUIDO = 0.05                                                   # ruido del sensor
estado = {"u": 0.0, "perturbacion": 0.0, "retardo": 0.0}       # potencia recibida y eventos del docente
bloques = [[c.GA[0], c.GA[1], 0.0], [c.GP[0], c.GP[1], 0.0], [c.H[0], c.H[1], 0.0]]   # K, τ y salida de cada bloque


def al_llegar(cli, _u, msg):                                   # se llama con cada mensaje recibido
    datos = json.loads(msg.payload)                            # lo pasa de texto a datos
    if msg.topic == c.TOPICO_POTENCIA:                         # si es la potencia del controlador
        estado["u"] = float(datos["potencia"])                 # la guarda
    elif msg.topic == c.TOPICO_DOCENTE:                        # si es un evento del docente
        estado.update({k: float(v) for k, v in datos.items() if k in ("perturbacion", "retardo")})   # lo aplica
        print("Evento:", datos)                                # lo muestra


cli = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)            # crea el cliente
cli.on_message = al_llegar                                     # qué hacer al recibir
cli.connect(c.BROKER, c.PUERTO)                                # se conecta al broker
cli.subscribe([(c.TOPICO_POTENCIA, 1), (c.TOPICO_DOCENTE, 1)]) # escucha potencia y docente
cli.loop_start()                                               # escucha en segundo plano
fila = collections.deque()                                     # mediciones esperando (retardo de red)
t0 = time.time()                                               # hora de partida
print(f"Planta virtual publicando en {c.TOPICO_MEDIDA} cada {DT} s. Ctrl-C para parar.")   # aviso
while True:                                                    # para siempre
    entrada = estado["u"]                                      # potencia actual
    for b in bloques:                                          # actuador → planta → sensor
        a = math.exp(-DT / b[1])                               # cuánto se conserva en un paso
        b[2] = a * b[2] + (1 - a) * b[0] * entrada             # nueva salida del bloque
        entrada = b[2] + (estado["perturbacion"] if b is bloques[1] else 0.0)   # pasa al siguiente (+ perturbación en la planta)
    medida = c.T_AMBIENTE + bloques[2][2] + random.gauss(0, RUIDO)   # lo que mide el sensor
    ahora = time.time() - t0                                   # segundos desde que partió
    fila.append((ahora + estado["retardo"], {"t": round(ahora, 2), "temperatura": round(medida, 3)}))   # la deja en la fila
    while fila and fila[0][0] <= ahora:                        # publica las que ya cumplieron su retardo
        cli.publish(c.TOPICO_MEDIDA, json.dumps(fila.popleft()[1]), qos=0)   # envía la medida
    time.sleep(DT)                                             # espera al próximo paso
