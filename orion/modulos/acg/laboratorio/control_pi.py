Kp = 2.0 # Ganancia proporcional de la planta virtual.
Ki = 1.0 # Ganancia integral de la planta virtual.
Kd = 0.0 # Derivada desactivada para la prueba PI.
dt = 0.01 # Intervalo de muestreo en segundos.
referencia = 1.0 # Objetivo normalizado del ensayo.
medicion = 0.0 # Salida inicial normalizada.
integral = 0.0 # Error acumulado inicial.
error_anterior = referencia-medicion # Error inicial.
u_min = 0.0 # Mando mínimo permitido.
u_max = 2.0 # Mando máximo permitido.
for paso in range(2000): # 2000 pasos: 20 segundos.
    error = referencia-medicion # Diferencia objetivo-salida.
    integral_nueva = integral+error*dt # Acumulación del error.
    derivada = (error-error_anterior)/dt # Cambio del error/s.
    u = Kp*error+Ki*integral_nueva+Kd*derivada # Mando PI/PID.
    u_saturada = min(max(u,u_min),u_max) # Limita el mando.
    if u_saturada == u: # Clamping sencillo de Bajo Control.
        integral = integral_nueva # Integra solo sin saturar.
    medicion = medicion+dt*(u_saturada-medicion)/2 # Planta.
    error_anterior = error # Guarda el error para el paso siguiente.
print("Salida final:", medicion) # Resultado del último paso.
print("Error final:", referencia-medicion) # Error residual.
assert abs(referencia-medicion) < 0.01 # Tolerancia del ejemplo.
