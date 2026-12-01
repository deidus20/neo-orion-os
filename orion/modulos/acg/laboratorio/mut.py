from math import pi, sin, cos # Constante pi y trigonometría.
r = 0.65 # Distancia radial en metros.
theta = 30*pi/180 # Azimut de B, convertido a radianes.
phi = 15*pi/180 # Elevación, convertida a radianes.
x = r*cos(phi)*cos(theta) # Coordenada frontal en metros.
y = -r*cos(phi)*sin(theta) # Coordenada lateral en metros.
z = r*sin(phi) # Coordenada vertical en metros.
print("XYZ (m):", x, y, z) # Coordenadas del objetivo.
