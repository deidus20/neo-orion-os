#!/usr/bin/env python3
"""emily-voz.py — Generar la voz de Emily con Kokoro (texto a voz libre, local, sin nube ni claves)."""   # qué hace este archivo
# Uso: python3 herramientas/emily-voz.py <carpeta>/guion.json
# Lee las frases del guion, las convierte en audio OGG (Opus) y calcula la curva de volumen que mueve la boca.
# Escribe voz/<id>.ogg y lineas.json junto al guion. El modelo (~350 MB) se baja una vez desde GitHub:
#   https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.0  → kokoro-v1.0.onnx y voices-v1.0.bin
#   y se deja en ~/.local/share/orion/kokoro (o en la carpeta que diga la variable EMILY_KOKORO).

# Preparar las herramientas
import json                                                    # leer el guion y escribir lineas.json
import os                                                      # leer variables de entorno
import subprocess                                              # llamar a ffmpeg para comprimir
import sys                                                     # leer argumentos y salir con error
from pathlib import Path                                       # manejar rutas
import numpy as np                                             # calcular la curva de volumen
import soundfile as sf                                         # guardar el audio WAV intermedio
from kokoro_onnx import Kokoro                                 # motor de texto a voz

# Ubicar el guion y el modelo
if len(sys.argv) < 2: sys.exit("Uso: python3 herramientas/emily-voz.py <carpeta>/guion.json")   # falta el guion
guion = Path(sys.argv[1])                                      # guion de frases
carpeta = guion.parent                                         # carpeta de Emily
modelo = Path(os.environ.get("EMILY_KOKORO", Path.home() / ".local/share/orion/kokoro"))   # carpeta del modelo
if not (modelo / "kokoro-v1.0.onnx").exists():                 # sin modelo descargado
    sys.exit(f"Falta el modelo en {modelo}: baja kokoro-v1.0.onnx y voices-v1.0.bin (ver arriba).")   # avisa y sale
k = Kokoro(str(modelo / "kokoro-v1.0.onnx"), str(modelo / "voices-v1.0.bin"))   # carga el motor
g = json.loads(guion.read_text())                              # lee el guion
(carpeta / "voz").mkdir(exist_ok=True)                         # carpeta de audios

# Generar cada frase
salida = []                                                    # frases con su audio y curva
for l in g["lineas"]:                                          # recorre las frases
    voz = l.get("voz", g["voz"])                               # voz de la frase (por defecto la de Emily)
    vel = l.get("velocidad", g["velocidad"])                   # velocidad (1.0 = normal)
    audio, hz = k.create(l["texto"], voice=voz, speed=vel, lang="es")   # texto → audio (24 000 muestras/s)
    audio = np.concatenate([audio, np.zeros(int(hz * 0.15))])  # 0,15 s de silencio al final
    wav = carpeta / "voz" / f"{l['id']}.wav"                   # archivo intermedio
    sf.write(wav, audio, hz)                                   # guarda el WAV
    ogg = wav.with_suffix(".ogg")                              # archivo final comprimido
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav), "-c:a", "libopus", "-b:a", "40k", str(ogg)], check=True)   # comprime a Opus 40 kb/s
    trozo = hz // 50                                           # muestras por cada 1/50 s
    n = len(audio) // trozo                                    # cantidad de trozos
    rms = np.sqrt(np.mean(audio[: n * trozo].reshape(n, trozo) ** 2, axis=1))   # volumen de cada trozo
    env = np.clip(rms / (np.percentile(rms, 95) + 1e-6), 0, 1) # volumen de 0 a 1 (el 95 % más fuerte = 1)
    salida.append({"id": l["id"], "texto": l["texto"], "voz": voz, "velocidad": vel, "archivo": f"voz/{l['id']}.ogg",   # frase con audio, duración y curva
                   "dur": round(len(audio) / hz, 2), "env": [round(float(v), 2) for v in env]})   # frase lista
    print(f"{l['id']}  {len(audio) / hz:5.1f} s  {l['texto'][:60]}")   # avance en pantalla

# Guardar el índice
(carpeta / "lineas.json").write_text(json.dumps({"voz": g["voz"], "lineas": salida}, ensure_ascii=False))   # índice para el HUD
print(f"Listo: {len(salida)} frases, {sum(x['dur'] for x in salida):.0f} s en total.")   # resumen
