"""ecuaciones.py — Evaluador seguro de funciones matemáticas (editor de ecuaciones de Studio y trayectorias de F8)."""   # qué es

# Preparar las herramientas

import ast                                                     # leer la ecuación como árbol (sin ejecutar código arbitrario)
import math                                                    # constantes

import numpy as np                                             # funciones vectorizadas

PERMITIDAS = {k: getattr(np, k) for k in ("sin", "cos", "tan", "exp", "log", "sqrt", "abs", "arctan2", "minimum", "maximum", "sign", "tanh")}   # funciones aceptadas
PERMITIDAS.update({"pi": math.pi, "e": math.e})                # constantes aceptadas
NODOS = (ast.Expression, ast.BinOp, ast.UnaryOp, ast.Call, ast.Name, ast.Load, ast.Constant, ast.Add, ast.Sub, ast.Mult, ast.Div,   # piezas permitidas
         ast.Pow, ast.USub, ast.UAdd, ast.Mod)                 # (sin atributos, índices, lambda ni importaciones)


def evaluar(expr, variables):                                  # evalúa «expr» con variables numéricas (números o vectores)
    """Se revisa cada nodo del árbol: solo números, + − × ÷ ^, variables dadas y funciones de la lista. Cualquier otra cosa se rechaza."""   # seguridad
    arbol = ast.parse(str(expr).replace("^", "**"), mode="eval")   # ^ como potencia (estilo MATLAB)
    for nodo in ast.walk(arbol):                               # cada pieza
        if not isinstance(nodo, NODOS):                        # no permitida
            raise ValueError(f"no permitido en una ecuación: {type(nodo).__name__}")   # rechazo
        if isinstance(nodo, ast.Name) and nodo.id not in PERMITIDAS and nodo.id not in variables:   # nombre desconocido
            raise ValueError(f"nombre desconocido: {nodo.id}")  # rechazo
    return eval(compile(arbol, "<ecuacion>", "eval"), {"__builtins__": {}}, {**PERMITIDAS, **variables})   # evalúa sin funciones internas de Python
