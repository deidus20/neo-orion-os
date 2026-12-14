"""08_educar.py — Lecciones L23 y L26: el ciclo completo de educar el módulo (lección → ejemplos → revisión → aprobación → destilar → especialista Ollama → LoRA) y la memoria de los modelos locales."""   # qué es

# Preparar las herramientas

import json                                                    # catálogo de modelos
import os                                                      # carpeta temporal
import tempfile                                                # no ensuciar la carpeta de Davis

from comun import AQUI, guardar                                # evidencia

os.environ["ORION_ML"] = tempfile.mkdtemp(prefix="orion-ml-demo-")   # la demostración trabaja en una carpeta temporal
from ml import educar as E, maestros                           # ciclo de educar (se importa después de fijar la carpeta)  # noqa: E402

res = {"maestros_disponibles_aqui": maestros.disponibles(), "nota": "En la nube de Claude no hay Ollama ni sesiones de las IAs de Davis: aquí solo corre el maestro «reglas», que NO es una IA."}   # qué hay

# 1) Lección

L = E.ensenar_leccion("control", "descenso de gradiente y tasa de aprendizaje", "reglas")   # el maestro escribe
res["leccion"] = {"id": L["id"], "titulo": L["titulo"], "estado_inicial": L["estado"], "procedencia": L["procedencia"]}   # queda sin validar

# 2) Revisión: «reglas» no cuenta como IA, así que no hay consenso

R = E.revisar("control", L["id"], ["reglas"])                  # revisión
res["leccion"]["estado_tras_revision"] = R["estado"]           # sigue «sin_validar» (hacen falta 2 IAs reales de acuerdo)

# 3) Decisión humana (aquí simulada y marcada como tal)

D = E.decidir("control", L["id"], True, "demo-automatica (no es Davis)", "solo para mostrar el ciclo")   # aprobación de prueba
res["leccion"]["estado_final"] = D["estado"]                   # «validada»

# 4) Ejemplos de un maestro y destilación a un modelo propio

plantillas = {"preventiva": ["revisar apriete de bornes del tablero", "limpiar filtros del split", "medir aislación del motor de la bomba", "lubricar rodamientos del ventilador", "termografía del tablero general"],   # frases
              "correctiva": ["el motor de la bomba no parte", "el disyuntor salta al encender el horno", "el split gotea agua", "luminaria del pasillo apagada", "el portón no abre"]}   # frases
res["ejemplos"] = E.generar_ejemplos("ingenieria", "tipo de orden", ["preventiva", "correctiva"], maestro="reglas", plantillas=plantillas)   # agregados
d = E.destilar("ingenieria", "tipo de orden")                  # entrena el alumno
res["destilado"] = {"modelo": d["modelo"], "aviso": d["metricas"].get("aviso"), "exactitud_imitando_al_maestro": round(d["metricas"]["entrenamiento"]["exactitud"], 3),   # resultado honesto
                    "prueba": E.clasificar(d["modelo"], ["no parte el compresor del chiller", "revisión mensual de luminarias de emergencia"])}   # dos frases nuevas

# 5) Especialista de Ollama y datos para LoRA

res["especialista"] = E.especialista("control", "qwen3:8b")    # Modelfile (se crea con `ollama create` en el equipo de Davis)
res["lora"] = E.exportar_lora("control")                       # conversaciones de entrenamiento
res["consulta"] = E.consultar("control", "¿cómo elijo la tasa de aprendizaje?", "reglas")   # respuesta con RAG

# 6) Memoria de los modelos locales del catálogo (lección L26): parámetros × bytes por peso

cat = json.loads((AQUI.parents[2] / "config" / "ia-catalogo.json").read_text())["locales"]   # catálogo de Neo Orión
res["memoria_modelos"] = [{"modelo": m["id"], "parametros_miles_millones": m["params_b"], "GB_16bit": round(m["params_b"] * 2, 1),   # cálculo
                           "GB_4bit": round(m["params_b"] * 0.5, 1), "GB_catalogo": m["memoria_gb"]} for m in cat[::4]]   # uno de cada cuatro
guardar("08_educar", res)                                      # JSON
