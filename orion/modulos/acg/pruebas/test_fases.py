"""test_fases.py — El seguimiento no olvida nada: F0–F13 en fases.json y en CONTINUAR.md, F12 bloqueada."""   # qué es

# Preparar las herramientas

import json                                                    # leer fases.json
from pathlib import Path                                       # rutas

AQUI = Path(__file__).resolve().parents[1]                     # carpeta del módulo


def test_fases_completas_y_sincronizadas():                    # todas las fases están y coinciden
    d = json.loads((AQUI / "fases.json").read_text())          # fuente única
    ids = [f["id"] for f in d["fases"]]                        # sus ids
    assert ids == [f"F{i}" for i in range(14)]                 # F0 a F13, en orden
    texto = (AQUI / "CONTINUAR.md").read_text()                # tabla para Claude
    for f in d["fases"]:                                       # cada fase
        assert f"**{f['id']}** {f['nombre']}" in texto and f"**{f['estado']}**" in texto   # aparece con su estado
        assert f["capitulos"] and f["requisitos"]              # tiene capítulos y requisitos
        if f["estado"] == "cerrada":                           # cerrada exige evidencia
            assert f["evidencia"]                              # no se cierra sin evidencia
    assert next(f for f in d["fases"] if f["id"] == "F12")["estado"] == "bloqueada"   # hardware bloqueado
    assert len(d["studio"]) >= 15                              # las doce ventanas de Studio + F6, F7 y F8
