from math import dist      # Calcula la distancia entre dos puntos.
objetos = [ # Lista de objetos con posición (m) y memoria.
    {"nombre": "taza", "pos": (1., 0.), "ancla": False}, # Sin evento.
    {"nombre": "maquina", "pos": (0., 0.), "ancla": True}, # Con evento.
    {"nombre": "mesa", "pos": (8., 0.), "ancla": False}, # Sin evento.
] # Cada diccionario representa un objeto del mundo.
for objeto in objetos: # Recorre todos los objetos registrados.
    objeto["estado"] = "comprimido" # Estado inicial de memoria.
def actualizar(robot, entrada=2., salida=2.5): # Radios en metros.
    for objeto in objetos: # Evalúa la distancia de cada objeto.
        d = dist(objeto["pos"], robot) # Distancia real del modelo.
        limite = entrada # Radio para ingresar a la burbuja.
        if objeto["estado"] == "activo": # Si ya estaba activo...
            limite = salida # Usa otro radio para evitar parpadeos.
        if d <= limite: # Objeto dentro del rango permitido.
            objeto["estado"] = "activo" # Activa su representación.
        elif objeto["ancla"]: # Si existe un evento pendiente...
            objeto["estado"] = "predictivo" # Conserva la predicción.
        else: # Fuera de rango y sin evento pendiente.
            objeto["estado"] = "comprimido" # Reduce su detalle.
actualizar((0., 0.)) # Robot en la primera ubicación.
assert objetos[0]["estado"] == "activo" # Comprueba la taza.
actualizar((8., 0.)) # Robot en la segunda ubicación.
assert objetos[0]["estado"] == "comprimido" # Taza en memoria.
assert objetos[1]["estado"] == "predictivo" # Conserva el evento.
assert objetos[2]["estado"] == "activo" # Activa la mesa.
for objeto in objetos: # Recorre resultados para mostrarlos.
    print(objeto["nombre"], objeto["estado"]) # Evidencia en consola.
