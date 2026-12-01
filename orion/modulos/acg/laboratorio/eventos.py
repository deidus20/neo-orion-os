t0 = 0.0 # Tiempo inicial de la tarea, en segundos.
duracion = 120.0 # Tiempo previsto de trabajo, en segundos.
t_fin = t0 + duracion # Instante en que se debe verificar.
for t in [0.0, 119.0, 120.0]: # Tres instantes de prueba.
    restante = max(0.0, t_fin-t) # Segundos que faltan.
    if t >= t_fin: # Llegó el momento de comprobar la máquina.
        estado = "verificar" # No significa que ya terminó.
    else: # Todavía falta tiempo para la revisión.
        estado = "pendiente" # Mantiene el ancla de memoria.
    print(t, restante, estado) # Registra las tres variables.
