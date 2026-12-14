"""modelos.py — robots de referencia (Unitree y otros de MuJoCo Menagerie) y la revisión «estándar Unitree» para robots propios."""   # qué es
import subprocess                                              # git y el visor
import sys                                                     # el mismo Python para el visor
from pathlib import Path                                       # rutas

DIR = Path.home() / ".orion" / "modelos" / "menagerie"         # dónde se guardan los modelos bajados
ISO = Path("/usr/share/orion/modelos/menagerie")               # los que ya vienen en la ISO (Go1 y G1)
REPO = "https://github.com/google-deepmind/mujoco_menagerie.git"   # colección oficial de DeepMind (licencias por modelo)

REFERENCIAS = {                                                # robots de ejemplo (carpeta, qué es, licencia)
    "go1": ("unitree_go1", "Unitree Go1 · cuadrúpedo, 12 motores", "BSD-3"),        # perro robot
    "go2": ("unitree_go2", "Unitree Go2 · cuadrúpedo, 12 motores", "BSD-3"),        # perro robot nuevo
    "a1": ("unitree_a1", "Unitree A1 · cuadrúpedo, 12 motores", "BSD-3"),           # perro robot anterior
    "g1": ("unitree_g1", "Unitree G1 · humanoide, 29 motores (y versión con manos)", "BSD-3"),   # humanoide chico
    "h1": ("unitree_h1", "Unitree H1 · humanoide, 19 motores", "BSD-3"),            # humanoide grande
    "z1": ("unitree_z1", "Unitree Z1 · brazo, 6 ejes", "BSD-3"),                    # brazo robótico
    "spot": ("boston_dynamics_spot", "Boston Dynamics Spot · cuadrúpedo", "BSD-3"), # para comparar
    "panda": ("franka_emika_panda", "Franka Panda · brazo 7 ejes", "Apache-2.0"),   # brazo de laboratorio
}


def lista():                                                   # qué hay y qué está bajado
    return [{"id": k, "carpeta": c, "que_es": q, "licencia": l,   # datos del robot
             "bajado": escena(k).exists()} for k, (c, q, l) in REFERENCIAS.items()]   # ¿ya está?


def bajar(ids=("go1", "go2", "g1", "h1", "z1")):               # baja solo las carpetas pedidas (sparse checkout)
    ids = [i for i in ids if i in REFERENCIAS]                 # solo los conocidos
    carpetas = [REFERENCIAS[i][0] for i in ids]                # sus carpetas en el repositorio
    if not (DIR / ".git").exists():                            # primera vez
        DIR.parent.mkdir(parents=True, exist_ok=True)          # crea ~/.orion/modelos
        subprocess.run(["git", "clone", "-q", "--depth", "1", "--filter=blob:none", "--sparse", REPO, str(DIR)], check=True)   # clona sin archivos
    actuales = subprocess.run(["git", "-C", str(DIR), "sparse-checkout", "list"], capture_output=True, text=True).stdout.split()   # lo ya bajado
    subprocess.run(["git", "-C", str(DIR), "sparse-checkout", "set", *sorted(set(actuales) | set(carpetas))], check=True)   # suma lo nuevo
    return lista()                                             # devuelve el estado


def escena(robot):                                             # ruta del scene.xml (id de referencia o ruta propia)
    if robot in REFERENCIAS:                                   # es uno de referencia
        propio = DIR / REFERENCIAS[robot][0] / "scene.xml"     # el bajado por la persona
        de_iso = ISO / REFERENCIAS[robot][0] / "scene.xml"     # el que trae la ISO
        return propio if propio.exists() or not de_iso.exists() else de_iso   # prefiere el bajado
    p = Path(robot).expanduser()                               # es una ruta propia
    return p / "scene.xml" if p.is_dir() else p                # carpeta → su scene.xml


def abrir(robot):                                              # abre el visor interactivo de MuJoCo
    f = escena(robot)                                          # qué archivo
    if not f.exists() and robot in REFERENCIAS:                # de referencia y no está
        bajar([robot]); f = escena(robot)                      # se baja solo la primera vez
    if not f.exists():                                         # sigue sin estar
        return {"ok": False, "error": f"no está {f}: orion-lab modelos bajar {robot}"}   # cómo bajarlo
    subprocess.Popen([sys.executable, "-m", "mujoco.viewer", f"--mjcf={f}"], start_new_session=True)   # abre el visor aparte
    return {"ok": True, "abierto": str(f)}                     # listo


def ficha(robot):                                              # radiografía del robot: piezas, motores, masas, sensores
    import mujoco                                              # motor de física
    f = escena(robot)                                          # archivo a leer
    m = mujoco.MjModel.from_xml_path(str(f))                   # compila el modelo
    nombre = lambda t, i: mujoco.mj_id2name(m, t, i) or f"#{i}"   # nombre de un objeto o su número
    T = mujoco.mjtObj                                          # tipos de objeto
    motores = [{"nombre": nombre(T.mjOBJ_ACTUATOR, i),         # cada motor
                "articulacion": nombre(T.mjOBJ_JOINT, int(m.actuator_trnid[i, 0])),   # qué articulación mueve
                "fuerza_max": float(m.actuator_forcerange[i, 1]) if m.actuator_forcelimited[i] else None,   # torque máximo (N·m)
                "rango_control": [round(float(v), 3) for v in m.actuator_ctrlrange[i]],   # rango de la orden
                "kp": round(float(m.actuator_gainprm[i, 0]), 2)} for i in range(m.nu)]   # rigidez del servo de posición
    piezas = [{"nombre": nombre(T.mjOBJ_BODY, i), "masa_kg": round(float(m.body_mass[i]), 3)} for i in range(1, m.nbody)]   # cada pieza
    visuales = int(sum(1 for g in range(m.ngeom) if m.geom_contype[g] == 0 and m.geom_conaffinity[g] == 0))   # geometrías solo para ver (carcasa)
    return {"archivo": str(f), "piezas": len(piezas), "articulaciones": int(m.njnt), "motores": int(m.nu),   # conteo general
            "mallas": int(m.nmesh), "geometrias_visuales": visuales, "geometrias_choque": int(m.ngeom) - visuales,   # carcasa vs colisión
            "sensores": [nombre(T.mjOBJ_SENSOR, i) for i in range(m.nsensor)],   # sensores
            "masa_total_kg": round(float(sum(m.body_mass)), 2),   # masa total
            "detalle_piezas": piezas, "detalle_motores": motores}   # el detalle


ESTANDAR = [                                                   # el «estándar Unitree»: lo que todo robot de Davis debe tener
    ("piezas separadas", "Cada eslabón es su propia pieza (malla STL/OBJ por pieza: tronco, cadera, muslo, pantorrilla)."),   # punto del estándar: nombre y qué exige
    ("carcasa y choque", "Cada pieza tiene una geometría visual (la malla, la carcasa) y otra simple para choques (cápsulas, cilindros)."),   # punto del estándar: nombre y qué exige
    ("masas reales", "Toda pieza tiene masa e inercia (de CAD o medidas), nunca cero."),   # punto del estándar: nombre y qué exige
    ("articulaciones completas", "Cada articulación trae eje, rango, amortiguación (damping), armadura (inercia del rotor) y roce."),   # punto del estándar: nombre y qué exige
    ("un motor por articulación", "Cada articulación movida tiene su motor con torque máximo (forcerange), rango de orden y ganancia."),   # punto del estándar: nombre y qué exige
    ("sensores", "Al menos una IMU en el tronco (gyro + acelerómetro) y lectura de posición/velocidad de las articulaciones."),   # punto del estándar: nombre y qué exige
    ("escena aparte", "scene.xml incluye el robot y agrega piso, luz y cámara; el robot no sabe del escenario."),   # punto del estándar: nombre y qué exige
    ("licencia y origen", "Carpeta con LICENSE, README y CHANGELOG: de dónde salió cada malla y cada dato."),   # punto del estándar: nombre y qué exige
]


def revisar(robot):                                            # compara un robot propio contra el estándar
    import mujoco                                              # motor de física
    try:                                                       # puede no compilar
        fi = ficha(robot)                                      # radiografía
    except Exception as e:                                     # el XML tiene errores
        return {"ok": False, "error": f"no compila: {e}"}      # avisa cuál
    m = mujoco.MjModel.from_xml_path(fi["archivo"])            # el modelo otra vez, para revisar detalles
    movidas = {d["articulacion"] for d in fi["detalle_motores"]}   # articulaciones con motor
    libres = [mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_JOINT, j) for j in range(m.njnt)   # articulaciones sin motor
              if m.jnt_type[j] != mujoco.mjtJoint.mjJNT_FREE and mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_JOINT, j) not in movidas]   # (sin contar la base libre)
    carpeta = Path(fi["archivo"]).parent                       # carpeta del robot
    chequeos = {                                               # resultado de cada punto
        "piezas separadas": fi["mallas"] >= 2 and fi["piezas"] >= 3,                     # hay mallas por pieza
        "carcasa y choque": fi["geometrias_visuales"] > 0 and fi["geometrias_choque"] > 0,   # las dos capas
        "masas reales": all(p["masa_kg"] > 0 for p in fi["detalle_piezas"]),           # ninguna pieza sin masa
        "articulaciones completas": bool(m.njnt) and all(m.dof_damping[d] > 0 or m.dof_armature[d] > 0 for d in range(m.nv) if m.dof_jntid[d] < m.njnt and m.jnt_type[m.dof_jntid[d]] != mujoco.mjtJoint.mjJNT_FREE),   # damping o armadura en todas
        "un motor por articulación": fi["motores"] > 0 and not libres,                  # nada sin motor
        "sensores": len(fi["sensores"]) > 0,                                            # hay sensores
        "escena aparte": Path(fi["archivo"]).name == "scene.xml" and bool(m.ngeom),     # existe scene.xml
        "licencia y origen": (carpeta / "LICENSE").exists() and (carpeta / "README.md").exists(),   # documentación
    }
    return {"ok": True, "archivo": fi["archivo"],              # resultado
            "puntos": [{"punto": p, "cumple": chequeos[p], "que_pide": q} for p, q in ESTANDAR],   # punto por punto
            "articulaciones_sin_motor": libres, "nota": f"{sum(chequeos.values())}/{len(ESTANDAR)}"}   # resumen
