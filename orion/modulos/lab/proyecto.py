"""proyecto.py — crea un «proyecto de control» listo para PyCharm, con el método de la Biblia «Bajo Control»."""   # qué es
import json                                                    # escribir ganancias.json
import os                                                      # rutas y permisos
import shutil                                                  # copiar archivos
import subprocess                                              # crear el entorno y abrir PyCharm
from pathlib import Path                                       # rutas cómodas

AQUI = Path(__file__).resolve().parent                         # carpeta del laboratorio
PLANTILLA = AQUI / "plantilla_control"                         # carpeta con la plantilla
DESTINO = Path.home() / "Orion" / "lab" / "proyectos"          # donde quedan los proyectos

POR_DEFECTO = {                                                # valores del ejemplo del curso (estanque calefactor)
    "ga_k": 1, "ga_tau": 0.5,                                  # actuador 1/(0,5s+1)
    "gp_k": 1.6, "gp_tau": 7,                                  # planta 1,6/(7s+1)
    "h_k": 1, "h_tau": 1.5,                                    # sensor 1/(1,5s+1)
    "t_amb": 20, "salto": 10, "pmax": 12.5, "t_fin": 150,      # 20 °C → 30 °C, 12,5 kW, 150 s
    "unidad": "°C",                                            # unidad de la salida
    "broker": "broker.hivemq.com",                             # broker público de prueba
}


def crear(nombre, abrir=False, **datos):                       # arma la carpeta del proyecto
    d = dict(POR_DEFECTO, **{k: v for k, v in datos.items() if v is not None})   # mezcla lo pedido con lo por defecto
    d["nombre"] = nombre                                       # nombre del proyecto
    d.setdefault("topico", f"orion/lab/{nombre}")              # tópicos MQTT propios del proyecto
    if not d.get("topico"):                                    # si vino vacío
        d["topico"] = f"orion/lab/{nombre}"                    # usa el propio
    carpeta = DESTINO / nombre                                 # carpeta nueva
    if carpeta.exists():                                       # no pisa un proyecto existente
        return {"ok": False, "error": f"ya existe {carpeta}"}  # avisa
    for origen in PLANTILLA.rglob("*"):                        # recorre la plantilla
        if origen.is_dir() or "__pycache__" in origen.parts:   # salta carpetas y basura
            continue                                           # sigue
        rel = origen.relative_to(PLANTILLA)                    # ruta dentro del proyecto
        dest = carpeta / rel                                   # ruta final
        dest.parent.mkdir(parents=True, exist_ok=True)         # crea la carpeta si falta
        texto = origen.read_text()                             # lee la plantilla
        for k, v in d.items():                                 # cada dato del proyecto
            texto = texto.replace("{" + k + "}", str(v))       # rellena solo las marcas conocidas ({nombre}, {pmax}…)
        dest.write_text(texto)                                 # escribe el archivo
    gan = _ganancias(d)                                        # calcula ZN y sintonía libre
    (carpeta / "ganancias.json").write_text(json.dumps(gan, indent=2))   # deja el puente listo
    res = {"ok": True, "carpeta": str(carpeta), "ganancias": gan}   # resultado
    if abrir:                                                  # si se pidió abrir
        res["pycharm"] = abrir_pycharm(carpeta)                # abre en PyCharm
    return res                                                 # devuelve dónde quedó


def _ganancias(d):                                             # ZN y libre con python-control (pidtune lo pone MATLAB)
    try:                                                       # puede faltar python-control
        import bajo_control as b                               # nuestro módulo de control
        Ga, Gp, H = (b.tf([d[k + "_k"]], [d[k + "_tau"], 1]) for k in ("ga", "gp", "h"))   # los tres bloques
        Kcr, Pcr = b.kcr_pcr(Ga, Gp, H)                        # punto crítico
        zn = b.ziegler_nichols(Kcr, Pcr)["PID"]                # ZN del PID
        libre = b.sintonia_libre(Ga, Gp, H)                    # sintonía tranquila sin MATLAB
        libre.pop("nota", None)                                # deja solo las ganancias
        return {"Pmax": d["pmax"], "Kcr": round(Kcr, 3), "Pcr": round(Pcr, 3),   # datos del lazo
                "zn": {k: round(v, 3) for k, v in zn.items()},   # ZN
                "libre": libre, "pidtune": libre}              # pidtune = libre hasta que MATLAB lo reemplace
    except Exception as e:                                     # sin librerías
        return {"Pmax": d["pmax"], "error": str(e)}            # deja el error a la vista


def pycharm():                                                 # busca PyCharm instalado (flatpak, snap o PATH)
    for c in (["flatpak", "run", "com.jetbrains.PyCharm-Community"],   # Flathub
              ["/snap/bin/pycharm-community"], ["pycharm-community"], ["pycharm"], ["charm"]):   # snap o PATH
        if c[0] == "flatpak":                                  # flatpak: revisa que esté la app
            ok = subprocess.run(["flatpak", "info", c[2]], capture_output=True).returncode == 0 if shutil.which("flatpak") else False   # ¿está?
        else:                                                  # el resto: ¿existe el comando?
            ok = bool(shutil.which(c[0])) or Path(c[0]).exists()   # está en el PATH o en su ruta
        if ok:                                                 # lo encontró
            return c                                           # devuelve cómo abrirlo
    return None                                                # no hay PyCharm


def abrir_pycharm(carpeta):                                    # abre la carpeta como proyecto de PyCharm
    c = pycharm()                                              # cómo abrirlo
    if not c:                                                  # no está instalado
        return "PyCharm no está: orion-lab instalar pycharm"   # dice cómo instalarlo
    subprocess.Popen(c + [str(carpeta)], start_new_session=True,   # lo abre aparte
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)   # sin ensuciar la consola
    return "abierto"                                           # listo


def preparar_entorno(carpeta):                                 # crea .venv con lo que piden los scripts
    v = Path(carpeta) / ".venv"                                # entorno del proyecto (PyCharm lo reconoce solo)
    subprocess.run(["python3", "-m", "venv", str(v)], check=True)   # crea el entorno
    subprocess.run([str(v / "bin/pip"), "install", "-q", "-r", str(Path(carpeta) / "requirements.txt")], check=False)   # instala
    return str(v)                                              # devuelve la ruta
