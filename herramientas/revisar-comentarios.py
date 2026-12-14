#!/usr/bin/env python3
"""revisar-comentarios.py — Revisar que cada línea de código tenga su comentario (docs/REGLA_CODIGO.md)."""   # qué hace este archivo

# Preparar las herramientas

import re                                                      # buscar patrones en el texto
import sys                                                     # leer argumentos y salir con un código
from pathlib import Path                                       # manejar rutas de archivos

# Definir el comentario de cada lenguaje

COMENTARIO = {".py": "#", ".sh": "#", ".m": "%", ".rs": "//", ".js": "//", ".c": "//", ".cpp": "//", ".h": "//"}   # marca por extensión
CIERRES = re.compile(r"^[\s\)\]\}]*[,;]?\s*$|^\s*(end|fi|done|esac|else:?|try:|finally:|\}\s*else\s*\{)\s*$")   # líneas que solo cierran un bloque


def sin_comentario(ruta):                                      # Devolver las líneas de código sin comentario de un archivo
    marca = COMENTARIO.get(ruta.suffix)                        # Comentario que usa este lenguaje
    if marca is None:                                          # Lenguaje que no se revisa (JSON, HTML…)
        return []                                              # Nada que informar
    faltan = []                                                # Lista de líneas sin comentario
    en_texto = False                                           # True mientras se está dentro de un texto de varias líneas
    for n, linea in enumerate(ruta.read_text(errors="ignore").splitlines(), 1):   # Recorrer cada línea con su número
        limpia = linea.strip()                                 # Línea sin espacios a los lados
        if ruta.suffix == ".py" and limpia.count('"""') % 2 == 1:   # Abre o cierra un texto de varias líneas
            en_texto = not en_texto                            # Cambia de estado
            continue                                           # La propia línea del texto no se exige
        if en_texto or not limpia or limpia.startswith((marca, "#!", "/*", "*")):   # Texto, vacía o ya es comentario
            continue                                           # No se exige
        if CIERRES.match(limpia):                              # Solo cierra un bloque (paréntesis, llave, end, fi)
            continue                                           # Se permite sin comentario
        if marca not in linea:                                 # No tiene comentario al lado
            faltan.append((n, limpia[:90]))                    # Se anota número y comienzo de la línea
    return faltan                                              # Devuelve lo encontrado


# Recorrer lo pedido e informar

if __name__ == "__main__":                                     # Solo al ejecutar este archivo directamente
    rutas = [Path(a) for a in sys.argv[1:]] or [Path(".")]     # Archivos o carpetas pedidos (por defecto, la actual)
    total = 0                                                  # Contador de líneas sin comentario
    for base in rutas:                                         # Recorrer cada ruta pedida
        archivos = [base] if base.is_file() else sorted(p for p in base.rglob("*") if p.is_file() and "target" not in p.parts)   # Archivos a revisar
        for f in archivos:                                     # Recorrer cada archivo
            for n, texto in sin_comentario(f):                 # Cada línea que falta
                print(f"{f}:{n}: {texto}")                     # Mostrar dónde está
                total += 1                                     # Sumar al contador
    print(f"Líneas sin comentario: {total}")                   # Resumen final
    sys.exit(1 if total else 0)                                # Código 1 si falta alguna (sirve para pruebas automáticas)
