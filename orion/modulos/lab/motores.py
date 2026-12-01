"""Motores de simulación del laboratorio: MATLAB, Simulink, Octave, Scilab, Python (python-control) y bdsim.

Regla de Davis: el sistema SIEMPRE pregunta con qué motor simular; nunca elige solo ni recuerda la última vez.
Un mismo modelo neutro (sistema.json: planta + controlador + entrada) se traduce a cada motor, así se puede comparar
el resultado de MATLAB con el libre. También se pueden correr archivos propios (.m, .slx, .sce, .zcos, .py).
"""
import json, math, os, shutil, subprocess, sys, tempfile
from pathlib import Path

CASA = Path(os.environ.get("HOME", "/tmp"))
SALIDA = Path(os.environ.get("ORION_LAB_DIR", CASA / "Orion/lab"))
VENV_PY = next((p for p in [CASA / ".orion/venvs/lab/bin/python", Path("/opt/orion/lab-venv/bin/python")] if p.exists()), CASA / ".orion/venvs/lab/bin/python")

NOMBRES = {
    "matlab": "MATLAB (con tu licencia)",
    "simulink": "Simulink (con tu licencia)",
    "octave": "GNU Octave (libre, compatible con MATLAB)",
    "scilab": "Scilab (libre; trae Xcos, tipo Simulink)",
    "python": "Python · python-control (libre)",
    "bdsim": "Python · bdsim, diagramas de bloques (libre, tipo Simulink)",
}
POR_EXTENSION = {
    ".m": ["matlab", "octave"], ".slx": ["simulink"], ".mdl": ["simulink"],
    ".sce": ["scilab"], ".sci": ["scilab"], ".zcos": ["scilab"], ".xcos": ["scilab"],
    ".py": ["python"], ".json": list(NOMBRES),
}


def _python():
    return str(VENV_PY) if VENV_PY.exists() else sys.executable


def _importa(mod):
    return subprocess.run([_python(), "-c", f"import {mod}"], capture_output=True).returncode == 0


def matlab_bin():
    for c in [os.environ.get("ORION_MATLAB", ""), shutil.which("matlab") or ""] + sorted(map(str, Path("/usr/local/MATLAB").glob("R*/bin/matlab")), reverse=True):
        if c and Path(c).exists():
            return c
    return None


def disponibles():
    """Qué motores hay en este equipo (y por qué falta alguno)."""
    m = matlab_bin()
    estado = {
        "matlab": (bool(m), m or "no instalado: orion-lab instalar matlab (necesita tu cuenta de MathWorks)"),
        "simulink": (bool(m), m or "viene con MATLAB"),
        "octave": (bool(shutil.which("octave-cli") or shutil.which("octave")), "apt install octave octave-control"),
        "scilab": (bool(shutil.which("scilab-cli") or shutil.which("scilab")), "apt install scilab"),
        "python": (_importa("control"), "orion-lab instalar (crea el entorno de Python del laboratorio)"),
        "bdsim": (_importa("bdsim"), "orion-lab instalar"),
    }
    return [{"motor": k, "nombre": NOMBRES[k], "listo": v[0], "detalle": v[1]} for k, v in estado.items()]


def pregunta(modelo=None):
    """La pregunta obligatoria antes de simular: con qué motor."""
    compatibles = POR_EXTENSION.get(Path(modelo).suffix.lower(), list(NOMBRES)) if modelo else list(NOMBRES)
    ops = [d for d in disponibles() if d["motor"] in compatibles]
    return {"ok": True, "pregunta": "¿Con qué lo simulo?", "modelo": modelo,
            "opciones": [{"motor": o["motor"], "nombre": o["nombre"], "listo": o["listo"], **({} if o["listo"] else {"falta": o["detalle"]})} for o in ops],
            "nota": "Elige siempre: el laboratorio no decide solo ni recuerda la última vez."}


# ------------------------------------------------------------------ modelo neutro → cada motor
def leer_sistema(ruta):
    s = json.loads(Path(ruta).read_text())
    s.setdefault("nombre", Path(ruta).stem)
    s.setdefault("control", {"tipo": "PID", "kp": 1, "ki": 0, "kd": 0})
    s.setdefault("entrada", {"tipo": "escalon", "valor": 1})
    s.setdefault("tiempo", 10)
    for k in ("kp", "ki", "kd"):
        s["control"].setdefault(k, 0)
    return s


def _vec(v, sep=" "):
    return "[" + sep.join(repr(float(x)) for x in v) + "]"


def codigo(s, motor, carpeta):
    """Script del motor para el modelo neutro. Todos dejan respuesta.csv (t,y) en la carpeta."""
    G, c, T, u = s["planta"], s["control"], float(s["tiempo"]), float(s["entrada"].get("valor", 1))
    kp, ki, kd = (float(c[k]) for k in ("kp", "ki", "kd"))
    csv = str(Path(carpeta) / "respuesta.csv")
    if motor in ("matlab", "octave"):
        pk = "pkg load control;\n" if motor == "octave" else ""
        return pk + f"""G = tf({_vec(G['num'])}, {_vec(G['den'])});
C = pid({kp}, {ki}, {kd}, 1/100);   % derivada filtrada N = 100, como el bloque PID de Simulink
T = feedback(C*G, 1);
t = linspace(0, {T}, 1001)';
y = {u} * step(T, t);
dlmwrite('{csv}', [t y], 'precision', 10);
"""
    if motor == "simulink":
        return f"""m = 'orion_lazo'; if bdIsLoaded(m), close_system(m, 0); end
new_system(m); 
add_block('simulink/Sources/Step', [m '/Entrada'], 'Time', '0', 'After', '{u}');
add_block('simulink/Math Operations/Sum', [m '/Suma'], 'Inputs', '|+-');
add_block('simulink/Continuous/PID Controller', [m '/PID'], 'P', '{kp}', 'I', '{ki}', 'D', '{kd}');
add_block('simulink/Continuous/Transfer Fcn', [m '/Planta'], 'Numerator', '{_vec(G['num'])}', 'Denominator', '{_vec(G['den'])}');
add_block('simulink/Sinks/To Workspace', [m '/Salida'], 'VariableName', 'y', 'SaveFormat', 'Timeseries');
add_line(m, 'Entrada/1', 'Suma/1'); add_line(m, 'Suma/1', 'PID/1'); add_line(m, 'PID/1', 'Planta/1');
add_line(m, 'Planta/1', 'Salida/1'); add_line(m, 'Planta/1', 'Suma/2');
set_param(m, 'StopTime', '{T}', 'MaxStep', '{T/1000}');
r = sim(m); ts = r.get('y');
dlmwrite('{csv}', [ts.Time ts.Data], 'precision', 10);
save_system(m, '{Path(carpeta) / "orion_lazo.slx"}'); close_system(m, 0);
"""
    if motor == "scilab":
        def pol(v):
            n = len(v) - 1
            return " + ".join(f"({float(x)})*s^{n - i}" for i, x in enumerate(v))
        return f"""s = poly(0, 's');
G = syslin('c', ({pol(G['num'])}) / ({pol(G['den'])}));
N = 100;   // derivada filtrada, igual que en Simulink
C = {kp} + {ki}/s + {kd}*N*s/(s + N);
L = C*G; T = L /. 1;
t = linspace(0, {T}, 1001);
y = {u} * csim('step', t, T);
csvWrite([t' y'], '{csv}', ',', '.', '%.10g');
"""
    if motor == "python":
        return f"""import control, numpy as np
G = control.tf({G['num']}, {G['den']})
s = control.tf('s')
N = 100.0   # derivada filtrada, igual que en Simulink
C = control.tf([{kp}], [1])
if {ki}: C = C + {ki}/s
if {kd}: C = C + {kd}*N*s/(s + N)
T = control.feedback(C*G, 1)
t = np.linspace(0, {T}, 1001)
t, y = control.step_response({u}*T, t)
np.savetxt({csv!r}, np.c_[t, y], delimiter=',')
"""
    if motor == "bdsim":
        return f"""import bdsim, numpy as np, control
s = control.tf('s'); N = 100.0
C = control.tf([{kp}], [1])
if {ki}: C = C + {ki}/s
if {kd}: C = C + {kd}*N*s/(s + N)
C = control.minreal(C, verbose=False)
sim = bdsim.BDSim(animation=False, graphics=False, progress=False)
bd = sim.blockdiagram()
entrada = bd.STEP(T=0, off=0, on={u})
suma = bd.SUM('+-')
pid = bd.LTI_SISO(list(np.ravel(C.num[0][0])), list(np.ravel(C.den[0][0])))
planta = bd.LTI_SISO({G['num']}, {G['den']})
bd.connect(entrada, suma[0]); bd.connect(suma, pid); bd.connect(pid, planta); bd.connect(planta, suma[1])
bd.compile(report=False)
r = sim.run(bd, T={T}, dt={T}/1000, watch=[planta])
t = np.asarray(r.t).ravel(); y = np.asarray(r.y0).ravel()
np.savetxt({csv!r}, np.c_[t, y], delimiter=',')
"""
    raise ValueError(f"motor desconocido: {motor}")


def _correr(motor, script, carpeta, segundos=600):
    carpeta = Path(carpeta)
    if motor in ("matlab", "simulink"):
        m = matlab_bin()
        if not m:
            return False, "MATLAB no está instalado (o venció tu licencia): elige Octave, Scilab o Python."
        f = carpeta / "orion_lab_run.m"; f.write_text(script)
        cmd = [m, "-batch", f"cd('{carpeta}'); orion_lab_run"]
    elif motor == "octave":
        f = carpeta / "orion_lab_run.m"; f.write_text(script)
        cmd = [shutil.which("octave-cli") or "octave", "--no-gui", "--quiet", str(f)]
    elif motor == "scilab":
        f = carpeta / "orion_lab_run.sce"; f.write_text(script + "\nexit();\n")
        cmd = [shutil.which("scilab-cli") or "scilab", "-nwni", "-quit", "-f", str(f)]
    else:
        f = carpeta / "orion_lab_run.py"; f.write_text(script)
        cmd = [_python(), str(f)]
    try:
        p = subprocess.run(cmd, cwd=carpeta, capture_output=True, text=True, timeout=segundos)
    except subprocess.TimeoutExpired:
        return False, f"se demoró más de {segundos} s"
    salida = (p.stdout + p.stderr)[-3000:]
    return p.returncode == 0, salida


def metricas(t, y, ref):
    final = y[-1]
    pico = max(y)
    sob = max(0.0, (pico - final) / abs(final) * 100) if final else 0.0
    def cruza(f):
        return next((ti for ti, yi in zip(t, y) if yi >= f * final), None) if final > 0 else None
    t10, t90 = cruza(0.1), cruza(0.9)
    banda = 0.02 * abs(final)
    ts = next((t[i] for i in range(len(t)) if all(abs(v - final) <= banda for v in y[i:])), None)
    return {"valor_final": round(final, 4), "error_estacionario": round(ref - final, 4), "sobrepaso_pct": round(sob, 2),
            "tiempo_subida_s": round(t90 - t10, 4) if t10 is not None and t90 is not None else None,
            "tiempo_establecimiento_s": round(ts, 4) if ts is not None else None}


def _grafico(t, y, ref, titulo, png):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return None
    plt.figure(figsize=(7, 3.6), facecolor="#0e0f11")
    ax = plt.gca(); ax.set_facecolor("#0e0f11")
    ax.plot(t, y, color="#ff2438", lw=2, label="salida")
    ax.axhline(ref, color="#ffd400", ls="--", lw=1, label="referencia")
    for s in ax.spines.values(): s.set_color("#555")
    ax.tick_params(colors="#ccc"); ax.set_xlabel("tiempo [s]", color="#ccc"); ax.set_title(titulo, color="#eee", fontsize=10)
    ax.legend(facecolor="#0e0f11", labelcolor="#ccc", edgecolor="#333")
    plt.tight_layout(); plt.savefig(png, dpi=110); plt.close()
    return str(png)


def simular(modelo, motor=None):
    """Simula. Sin motor no hace nada: devuelve la pregunta (regla: siempre preguntar)."""
    if not motor:
        return pregunta(modelo)
    if motor not in NOMBRES:
        return {"ok": False, "error": f"motor desconocido «{motor}»", **pregunta(modelo)}
    listo = {d["motor"]: d for d in disponibles()}[motor]
    if not listo["listo"]:
        return {"ok": False, "error": f"{NOMBRES[motor]} no está listo: {listo['detalle']}", **pregunta(modelo)}
    modelo = str(Path(modelo).expanduser())
    ext = Path(modelo).suffix.lower()
    if ext != ".json":
        if motor not in POR_EXTENSION.get(ext, []):
            return {"ok": False, "error": f"un archivo {ext} no se corre con {NOMBRES[motor]}", **pregunta(modelo)}
        carpeta = SALIDA / Path(modelo).stem / motor; carpeta.mkdir(parents=True, exist_ok=True)
        if ext in (".m",):
            script = Path(modelo).read_text()
        elif ext in (".slx", ".mdl"):
            script = f"r = sim('{modelo}'); disp(r);"
        elif ext in (".zcos", ".xcos"):
            script = f"loadXcosLibs(); importXcosDiagram('{modelo}'); xcos_simulate(scs_m, 4);"
        elif ext in (".sce", ".sci"):
            script = Path(modelo).read_text()
        else:
            script = Path(modelo).read_text()
        ok, salida = _correr(motor, script, carpeta)
        return {"ok": ok, "motor": motor, "carpeta": str(carpeta), "salida": salida}
    s = leer_sistema(modelo)
    carpeta = SALIDA / s["nombre"] / motor; carpeta.mkdir(parents=True, exist_ok=True)
    ok, salida = _correr(motor, codigo(s, motor, carpeta), carpeta)
    csv = carpeta / "respuesta.csv"
    if not ok or not csv.exists():
        return {"ok": False, "motor": motor, "error": "la simulación falló", "salida": salida}
    t, y = [], []
    for linea in csv.read_text().split("\n"):
        p = [x for x in linea.replace(";", ",").split(",") if x.strip()]
        if len(p) >= 2:
            t.append(float(p[0])); y.append(float(p[1]))
    ref = float(s["entrada"].get("valor", 1))
    m = metricas(t, y, ref)
    png = _grafico(t, y, ref, f"{s['nombre']} · {NOMBRES[motor]}", carpeta / "respuesta.png")
    (carpeta / "resumen.json").write_text(json.dumps({"motor": motor, **m}, ensure_ascii=False, indent=1))
    return {"ok": True, "motor": motor, "nombre": NOMBRES[motor], "metricas": m, "csv": str(csv), "grafico": png, "carpeta": str(carpeta)}


def comparar(nombre):
    """Junta los resultados de un mismo modelo en distintos motores (para ver si MATLAB y el libre coinciden)."""
    base = SALIDA / nombre
    filas = [json.loads(f.read_text()) for f in sorted(base.glob("*/resumen.json"))]
    return {"ok": True, "modelo": nombre, "motores": filas}
