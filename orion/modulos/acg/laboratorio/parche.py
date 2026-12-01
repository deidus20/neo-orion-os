from math import pi, sin, cos # Funciones geométricas.
R = 0.04 # Radio conocido de la taza, en metros.
uc = 0.0 # Centro angular del parche, en radianes.
vc = 0.05 # Centro vertical del parche, en metros.
Ru = 0.20 # Semiancho angular, en radianes.
Rv = 0.02 # Semialto vertical, en metros.
rho = 0.70 # Radio normalizado, entre cero y uno.
alfa = 60*pi/180 # Dirección interna, en radianes.
u = uc + rho*Ru*cos(alfa) # Ángulo local de contacto.
v = vc + rho*Rv*sin(alfa) # Altura local de contacto.
x = R*cos(u) # Coordenada X en marco de la taza.
y = R*sin(u) # Coordenada Y en marco de la taza.
z = v # Coordenada Z en marco de la taza.
k = 1/R # Curvatura del cilindro, en 1/m.
print("Punto local (m):", x, y, z) # Punto seleccionado.
print("Curvatura (1/m):", k) # Muestra la curvatura.
