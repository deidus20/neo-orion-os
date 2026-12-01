from math import sqrt # Importa la función raíz cuadrada.
x_robot = 0.0 # Posición X del robot, en metros.
y_robot = 0.0 # Posición Y del robot, en metros.
x_obj = 3.0 # Posición X del objeto, en metros.
y_obj = 4.0 # Posición Y del objeto, en metros.
dx = x_obj - x_robot # Diferencia horizontal, en metros.
dy = y_obj - y_robot # Diferencia vertical, en metros.
d = sqrt(dx**2 + dy**2) # Distancia recta por Pitágoras.
print("Distancia (m):", d) # Muestra el resultado en consola.
assert d == 5.0 # Comprueba el resultado del ejemplo.
