"""f8_imaginar.py — F8: imagina interacciones nuevas (dibujos vectoriales, funciones, secuencias 3D), las simula y las registra como experiencias candidatas."""   # qué es

# Preparar las herramientas

import json                                                    # guardar resultados
import sys                                                     # rutas y argumentos
import time                                                    # tiempos
from pathlib import Path                                       # rutas

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))   # deja importar «acg»
from acg.escena import Escena                                  # escena F3
from acg import imaginacion as Im                              # imaginación F8

SALIDA = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("evidencia")   # carpeta de evidencia
SALIDA.mkdir(parents=True, exist_ok=True)                      # la crea

# Tareas: (nombre, posición de la máquina o None, tarea)

TAREAS = [                                                     # cada una es una interacción que se le pide imaginar
    ("f8-segmento", None, {"tipo": "dibujar", "figura": "segmento", "escala_m": 0.10, "centro_w": [2.25, 2.50, 0.75]}),   # ya existe en la biblioteca fundamental
    ("f8-circulo", None, {"tipo": "dibujar", "figura": "circulo", "escala_m": 0.05, "centro_w": [2.25, 2.62, 0.75]}),   # vectorial: 4 Béziers
    ("f8-triangulo-svg", None, {"tipo": "dibujar", "figura": "svg", "svg": "M 0 0 L 60 0 L 30 52 Z", "unidad_m": 0.001, "escala_m": 0.06, "centro_w": [2.25, 2.40, 0.75]}),   # dibujo SVG (mm)
    ("f8-onda", None, {"tipo": "dibujar", "figura": "funcion", "x": "0.08*t-0.04", "y": "0.02*sin(2*pi*2*t)", "escala_m": 0.08, "centro_w": [2.20, 2.50, 0.75]}),   # función matemática
    ("f8-rodear-cerca", (1.75, 2.4), {"tipo": "rodear", "figura": "taza", "escala_m": 0.06, "altura_m": 0.16, "arco_grados": 120}),   # secuencia 3D desde una posición incómoda
    ("f8-rodear", (1.6, 2.4), {"tipo": "rodear", "figura": "taza", "escala_m": 0.06, "altura_m": 0.16, "arco_grados": 120}),   # la misma desde más atrás
    ("f8-tocar-pelota", (2.0, 2.5), {"tipo": "tocar", "figura": "pelota_arriba", "escala_m": 0.06}),   # secuencia 3D con contacto
]

# Imaginar cada tarea

assert Im.verificar_fundamental(), "la biblioteca fundamental no coincide con su manifiesto"   # punto de partida sano
salida = {"fecha": time.strftime("%Y-%m-%d %H:%M"), "fundamental_antes": Im.huellas_fundamental(), "tareas": []}   # resultados
for nombre, maquina, tarea in TAREAS:                          # cada tarea
    escena = Escena()                                          # escena F3 por defecto
    if maquina:                                                # posición pedida
        escena.mover_maquina(*maquina)                         # mueve la máquina (m)
    reg, res = Im.imaginar(escena, tarea, n=6, ident=nombre)   # imagina, simula y registra
    archivos = Im.storyboard(escena, reg, res, SALIDA / "f8") if res else []   # guion visual
    salida["tareas"].append({"nombre": nombre, "estado": reg["estado"], "novedad": reg["novedad"], "elegido": reg["elegido"], "cpu_s": reg.get("cpu_s"),   # resumen
                             "candidatos": reg["candidatos"], "storyboard": [Path(a).name for a in archivos]})   # detalle
    print(f"{nombre:18s} novedad {reg['novedad']:.2f}  {reg['estado']:28s} viables {sum(c['viable'] for c in reg['candidatos'])}/{len(reg['candidatos'])}")   # resumen en pantalla

# Memoria: la misma tarea pedida otra vez ya no se imagina

escena = Escena()                                              # escena nueva
reg, _ = Im.imaginar(escena, TAREAS[1][2], n=6, guardar=False, ident="f8-circulo-otra-vez")   # el círculo, de nuevo
salida["repeticion"] = {"estado": reg["estado"], "novedad": reg["novedad"]}   # debe decir «conocida»
print("repetición del círculo:", reg["estado"])                # en pantalla

# La biblioteca fundamental no cambió

salida["fundamental_despues"] = Im.huellas_fundamental()       # huellas al final
salida["fundamental_intacta"] = Im.verificar_fundamental()     # comparación con el manifiesto
print("biblioteca fundamental intacta:", salida["fundamental_intacta"])   # en pantalla
(SALIDA / "f8_imaginacion.json").write_text(json.dumps(salida, ensure_ascii=False, indent=1, default=str))   # guarda
