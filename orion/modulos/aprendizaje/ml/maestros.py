"""maestros.py — Las IAs que educan al módulo: modelos locales de Ollama y las IAs de la persona por su vía oficial (claude, gemini, codex, opencode). Lo que dicen se trata como entrada NO confiable."""   # qué es

# Preparar las herramientas

import json                                                    # mensajes y respuestas
import os                                                      # variables de entorno
import re                                                      # sacar el JSON de una respuesta con texto alrededor
import shutil                                                  # buscar programas instalados
import subprocess                                              # llamar a las IAs de línea de comandos
import urllib.request                                          # hablar con Ollama por HTTP (sin dependencias)

OLLAMA = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434")   # servidor local de IA (el mismo que usa el núcleo)
VIAS = {                                                       # IA → programa y orden (igual que nucleo/orion-nucleo/src/puente.rs)
    "claude": lambda p: ["claude", "-p", p, "--output-format", "json", "--max-turns", "1"],   # Claude Code con la cuenta de la persona
    "gemini": lambda p: ["gemini", "-p", p],                   # Gemini CLI
    "codex": lambda p: ["codex", "exec", p],                   # ChatGPT / Codex CLI
    "opencode": lambda p: ["opencode", "run", p],              # OpenCode
}                                                              # fin de las vías


# 1) ¿Qué maestros hay en este equipo?

def modelos_ollama(timeout=2):                                 # modelos descargados en Ollama ([] si no está corriendo)
    try:                                                       # intenta
        with urllib.request.urlopen(f"{OLLAMA}/api/tags", timeout=timeout) as r:   # lista de modelos
            return [m["name"] for m in json.load(r).get("models", [])]   # nombres
    except Exception:                                          # Ollama apagado o no instalado
        return []                                              # ninguno


def disponibles():                                             # todos los maestros que se pueden usar ahora
    salida = [f"ollama:{m}" for m in modelos_ollama()]         # locales
    salida += [v for v in VIAS if shutil.which(v)]             # de la persona, si el programa está instalado
    return salida + ["reglas"]                                 # «reglas» siempre existe (no es una IA: responde desde el curso escrito)


def crear(nombre):                                             # «ollama:qwen3:8b», «claude», «reglas» → objeto maestro
    if nombre.startswith("ollama:"):                           # modelo local
        return MaestroOllama(nombre.split(":", 1)[1])          # Ollama
    if nombre in VIAS:                                         # IA de la persona
        return MaestroCLI(nombre)                              # línea de comandos
    if nombre == "reglas":                                     # sin IA
        return MaestroReglas()                                 # determinista
    raise ValueError(f"maestro desconocido: {nombre}. Disponibles: {disponibles()}")   # error claro


# 2) Respuestas como JSON y su validación (la salida de una IA no es confiable)

def extraer_json(texto):                                       # primer objeto o lista JSON dentro de un texto
    try:                                                       # ¿es JSON directo?
        return json.loads(texto)                               # sí
    except (json.JSONDecodeError, TypeError):                  # tiene texto alrededor o bloques ```json
        m = re.search(r"(\{.*\}|\[.*\])", texto or "", re.S)   # desde la primera llave hasta la última
        if not m:                                              # no hay JSON
            raise ValueError("el maestro no devolvió JSON")    # error
        return json.loads(m.group(1))                          # el bloque


def validar(obj, esquema):                                     # revisa campos obligatorios y tipos: {"campo": tipo}
    if not isinstance(obj, dict):                              # debe ser un objeto
        raise ValueError("se esperaba un objeto JSON")         # error
    for campo, tipo in esquema.items():                        # cada campo pedido
        if campo not in obj or not isinstance(obj[campo], tipo):   # falta o tiene otro tipo
            raise ValueError(f"campo «{campo}» falta o no es {tipo.__name__}")   # error
    return obj                                                 # válido


# 3) Maestros

class Maestro:                                                 # interfaz común
    nombre = "maestro"                                         # nombre para la procedencia

    def texto(self, instruccion, sistema=""):                  # respuesta en texto libre
        raise NotImplementedError                              # cada maestro la implementa

    def pedir(self, instruccion, esquema, sistema="", intentos=2):   # respuesta JSON validada (reintenta si viene mal)
        error = None                                           # último error
        for _ in range(intentos):                              # intentos
            t = self.texto(instruccion + "\n\nResponde SOLO con un objeto JSON válido, sin texto adicional." + (f"\nError anterior: {error}" if error else ""), sistema)   # pide
            try:                                               # intenta leer
                return validar(extraer_json(t), esquema)       # JSON válido
            except (ValueError, json.JSONDecodeError) as e:    # vino mal
                error = str(e)                                 # se le dice al reintentar
        raise ValueError(f"{self.nombre}: respuesta inválida tras {intentos} intentos ({error})")   # no se acepta


class MaestroOllama(Maestro):                                  # IA local (no sale nada del equipo)
    def __init__(self, modelo, temperatura=0.2, timeout=600):  # modelo de Ollama
        self.modelo, self.temp, self.timeout = modelo, temperatura, timeout   # guarda
        self.nombre = f"ollama:{modelo}"                       # procedencia

    def texto(self, instruccion, sistema=""):                  # chat de Ollama
        cuerpo = {"model": self.modelo, "stream": False, "options": {"temperature": self.temp},   # parámetros
                  "messages": ([{"role": "system", "content": sistema}] if sistema else []) + [{"role": "user", "content": instruccion}]}   # mensajes
        req = urllib.request.Request(f"{OLLAMA}/api/chat", json.dumps(cuerpo).encode(), {"Content-Type": "application/json"})   # petición
        with urllib.request.urlopen(req, timeout=self.timeout) as r:   # envía
            return json.load(r)["message"]["content"]          # texto de la respuesta

    def embeddings(self, textos):                              # vectores de significado (para buscar lecciones parecidas)
        req = urllib.request.Request(f"{OLLAMA}/api/embed", json.dumps({"model": self.modelo, "input": textos}).encode(), {"Content-Type": "application/json"})   # petición
        with urllib.request.urlopen(req, timeout=self.timeout) as r:   # envía
            return json.load(r)["embeddings"]                  # lista de vectores


class MaestroCLI(Maestro):                                     # IA de la persona por su programa oficial (usa SU cuenta)
    def __init__(self, via, timeout=600):                      # claude | gemini | codex | opencode
        self.via, self.timeout, self.nombre = via, timeout, via   # guarda

    def texto(self, instruccion, sistema=""):                  # llama al programa
        p = (sistema + "\n\n" if sistema else "") + instruccion   # el sistema va al comienzo del mensaje
        r = subprocess.run(VIAS[self.via](p), capture_output=True, text=True, timeout=self.timeout)   # ejecuta
        if r.returncode != 0:                                  # falló (sin sesión iniciada, sin internet…)
            raise RuntimeError(f"{self.via}: {r.stderr.strip()[:300]}")   # error claro
        if self.via == "claude":                               # Claude Code devuelve JSON con el campo «result»
            try:                                               # intenta
                return json.loads(r.stdout).get("result", r.stdout)   # solo el texto
            except json.JSONDecodeError:                       # texto plano
                return r.stdout                                # tal cual
        return r.stdout                                        # salida


class MaestroReglas(Maestro):                                  # NO es una IA: responde con el curso escrito y plantillas (sirve sin internet y para probar)
    nombre = "reglas"                                          # procedencia

    def texto(self, instruccion, sistema=""):                  # respuestas fijas según lo que se pide
        from . import curso                                    # lecciones escritas del curso
        if "LECCION" in instruccion:                           # piden una lección
            tema = re.search(r"TEMA: (.+)", instruccion).group(1).strip().lower()   # tema pedido
            l = curso.buscar(tema)                             # lección del curso más parecida
            return json.dumps({"titulo": l["titulo"], "idea": l["idea"], "formulas": l["formulas"], "pasos": l["pasos"],   # contenido
                               "ejemplo": l["ejemplo"], "errores_tipicos": l["errores"], "verificacion": l["verificacion"]}, ensure_ascii=False)   # resto
        if "EJEMPLOS" in instruccion:                          # piden ejemplos etiquetados
            plantillas = json.loads(re.search(r"PLANTILLAS: (\{.*\})", instruccion).group(1))   # etiqueta → frases de muestra
            return json.dumps({"ejemplos": [{"texto": t, "etiqueta": e} for e, ts in plantillas.items() for t in ts]}, ensure_ascii=False)   # una fila por frase
        if "REVISAR" in instruccion:                           # piden revisar algo
            return json.dumps({"acuerdo": True, "observaciones": "revisión automática por reglas: solo se verificó el formato"}, ensure_ascii=False)   # sin criterio propio
        if "RESPONDER" in instruccion:                         # piden responder con lecciones
            ids = re.findall(r"\[(L[^\]]+)\]", instruccion)    # lecciones entregadas
            return json.dumps({"respuesta": "Según las lecciones entregadas: " + " ".join(re.findall(r"IDEA: (.+)", instruccion)), "lecciones_usadas": ids, "confianza": "baja"}, ensure_ascii=False)   # repite las ideas
        return json.dumps({"texto": "sin plantilla para esta petición"})   # otro caso
