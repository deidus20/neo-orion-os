import numpy as np # Biblioteca para vectores y funciones.
import matplotlib.pyplot as plt # Biblioteca para gráficos.
t = np.linspace(0, 10, 101) # Tiempo (s), 101 puntos.
r = np.ones(101) # Objetivo normalizado igual a uno.
p = 1-np.exp(-t) # Referencia planificada ilustrativa.
y = 1-np.exp(-t/2) # Salida hipotética, no una medición.
plt.plot(t,r,label="Objetivo") # Dibuja la primera onda.
plt.plot(t,p,label="Plan") # Dibuja la segunda onda.
plt.plot(t,y,label="Salida hipotetica") # Tercera onda ilustrativa.
plt.xlabel("Tiempo (s)") # Nombra el eje horizontal.
plt.ylabel("Posicion normalizada") # Nombra el eje vertical.
plt.title("ACG: demostracion de tres ondas") # Título.
plt.grid(True) # Agrega cuadrícula.
plt.legend() # Identifica cada curva.
plt.savefig("ondas_acg.png") # Guarda el gráfico como PNG.
plt.show() # Abre la ventana si hay entorno gráfico.
