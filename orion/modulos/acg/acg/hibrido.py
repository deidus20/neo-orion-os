"""hibrido.py — F5: control híbrido (capítulos 02, 13, 38 y 39). PID de Bajo Control + física + supervisor M0–M4 + tres señales r, p, y."""   # qué es

# Preparar las herramientas

import math                                                    # isfinite
import random                                                  # ruido del sensor (repetible con semilla)
import sys                                                     # rutas de importación
from pathlib import Path                                       # rutas

import numpy as np                                             # vectores
import mujoco                                                  # motor físico

from . import brazo                                            # modelo, IK y trayectoria de F4
from .contratos import ControlSample                           # contrato de la muestra con las tres señales (F1)

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "lab"))   # el laboratorio de control vive al lado (orion/modulos/lab)
from bajo_control import PID                                   # el PID existente (mi_pid.py de la Biblia «Bajo Control»)  # noqa: E402

MODOS = {"M0": "clásico (PID + física)", "M1": "neuronal — pendiente de F6", "M2": "cooperativo (base + residual neuronal) — pendiente de F6",   # capítulo 13
         "M3": "recuperación", "M4": "protección"}             # nombres de los modos


class PIDFiltrado(PID):                                        # el mismo PID, con derivada filtrada (capítulo 13: «D = filtro(...)»)
    def __init__(self, Kp, Ki, Kd, u_min, u_max, Tf=0.01):     # Tf: constante del filtro derivativo (s), como pid(Kp,Ki,Kd,Tf) en MATLAB
        super().__init__(Kp, Ki, Kd, u_min, u_max, True)       # PID de Bajo Control con anti-windup (clamping)
        self.Tf = Tf                                           # constante del filtro (s)
        self.derivada_f = 0.0                                  # derivada filtrada (parte en cero)

    def calcular(self, referencia, medicion, dt):              # una vuelta: igual que mi_pid.py, pero con la D filtrada
        error = referencia - medicion                          # cuánto falta (rad)
        integral_nueva = self.integral + error * dt            # HUECO 1: acumula el error (rad·s)
        derivada = (error - self.error_anterior) / dt          # HUECO 2: cambio del error (rad/s)
        self.derivada_f += dt / (self.Tf + dt) * (derivada - self.derivada_f)   # filtro de primer orden: frena el ruido
        u = self.Kp * error + self.Ki * integral_nueva + self.Kd * self.derivada_f   # HUECO 3: suma de las tres acciones (N·m)
        u_saturada = min(max(u, self.u_min), self.u_max)       # el motor no da más que su torque máximo
        if u_saturada == u:                                    # anti-windup: integra solo si no saturó
            self.integral = integral_nueva                     # guarda la integral
        self.error_anterior = error                            # recuerda el error
        self.saturado = u_saturada != u                        # para el registro (fracción de saturación)
        return u_saturada                                      # torque aplicado (N·m)


class Lazo:                                                    # el lazo completo: plan p(t), medición y(t), objetivo r, supervisor
    def __init__(self, escena, Kp=(400, 600, 400, 60, 60, 20), Ki=(300, 400, 300, 40, 40, 10), Kd=(40, 60, 40, 4, 4, 1),   # ganancias por eje (N·m/rad, N·m/(rad·s), N·m·s/rad)
                 fisica=True, ruido_rad=0.0, semilla=1, duracion_s=4.0):   # compensación física, ruido del sensor (rad) y duración del plan
        self.escena = escena                                   # escena F3 con el bloque elegido
        self.m, self.d = brazo.cargar(escena, "torque")        # MuJoCo con motores de torque
        self.dt = self.m.opt.timestep                          # paso físico (2 ms)
        self.ts = 0.002                                        # muestreo del PID (s), igual al paso
        sel = escena.seleccion                                 # bloque elegido
        p, n = np.array(sel["punto_w"]), np.array(sel["normal_w"])   # punto y normal (m)
        self.r = p + 0.006 * n                                 # r: objetivo deseado = punta tocando el bloque (m)
        m2, d2 = brazo.cargar(escena, "posicion")              # copia solo para cinemática inversa
        q_pre, _ = brazo.ik(m2, d2, p + 0.05 * n, -n)          # pose previa (5 cm afuera)
        q_toq, self.ik = brazo.ik(m2, d2, self.r, -n, q0=q_pre)   # pose de contacto
        pasos = int(duracion_s / self.dt)                      # puntos del plan
        self.plan = np.vstack([brazo.min_jerk(brazo.HOME, q_pre, pasos * 2 // 3), brazo.min_jerk(q_pre, q_toq, pasos // 3)])   # p(t) en articulaciones
        self.k_previo = pasos * 2 // 3                         # índice del plan donde empieza la aproximación final
        self.k_plan = 0.0                                      # avance sobre el plan (índice, puede detenerse en M3/M4)
        self.pids = [PIDFiltrado(Kp[i], Ki[i], Kd[i], -80, 80) for i in range(6)]   # un PID por eje, torque ±80 N·m
        self.fisica = fisica                                   # u_física = gravedad + Coriolis del modelo (la física valida y ayuda)
        self.ruido = ruido_rad                                 # ruido del encoder (rad)
        self.azar = random.Random(semilla)                     # ruido repetible
        self.modo, self.desde = "M0", 0.0                      # modo del supervisor y desde cuándo
        self.p_fija = None                                     # en M4: pose congelada
        self.perturbacion = None                               # fuerza externa activa (N) y hasta cuándo
        self.masa_extra = 0.0                                  # carga añadida en la herramienta (kg)
        self.registro, self.eventos = [], []                   # muestras y cambios de modo
        mujoco.mj_resetData(self.m, self.d)                    # estado inicial
        self.d.qpos[:6] = brazo.HOME                           # parte en reposo
        mujoco.mj_forward(self.m, self.d)                      # recalcula
        self._fk = (m2, d2)                                    # modelo auxiliar para p(t) cartesiano
        self._nominal = brazo.cargar(escena, "posicion")       # modelo NOMINAL para la compensación física (no se entera de cargas nuevas)

    # Supervisor (capítulo 13): transiciones con histéresis y sin salto

    def pedir_modo(self, modo):                                # una persona (o la IA) pide un modo
        if modo in ("M1", "M2"):                               # dependen de redes neuronales
            self._evento(f"{modo} rechazado: {MODOS[modo]}")   # no se simula falsamente
            return False                                       # sigue en el modo actual
        if modo == "M0" and self.modo == "M4":                 # salir de protección es un rearme explícito
            self.p_fija = None                                 # suelta la pose congelada
            for c in self.pids:                                # transferencia sin salto: los integradores siguen
                c.error_anterior = 0.0                         # evita un salto de derivada
        self._cambiar(modo, "pedido manual")                   # aplica
        return True                                            # aceptado

    def _cambiar(self, modo, motivo):                          # cambia de modo y lo anota
        if modo != self.modo:                                  # solo si cambia
            self._evento(f"{self.modo} → {modo}: {motivo}")    # registro con motivo
            self.modo, self.desde = modo, self.d.time          # nuevo modo y desde cuándo

    def _evento(self, texto):                                  # anota un evento del supervisor
        self.eventos.append((round(self.d.time, 3), texto))    # tiempo (s) y texto

    def perturbar(self, fuerza_n=(0, 0, -40), duracion_s=0.3):   # empuja la herramienta (N) durante un tiempo (s)
        self.perturbacion = (np.array(fuerza_n, float), self.d.time + duracion_s)   # fuerza y fin
        self._evento(f"perturbación {list(fuerza_n)} N por {duracion_s} s")   # registro

    def cargar_masa(self, kg):                                 # agrega carga en la herramienta (kg)
        b = mujoco.mj_name2id(self.m, mujoco.mjtObj.mjOBJ_BODY, "herramienta")   # cuerpo de la herramienta
        self.m.body_mass[b] = 0.15 + kg                        # masa original 0,15 kg + carga
        self.masa_extra = kg                                   # se recuerda
        self._evento(f"carga {kg} kg en la herramienta")       # registro

    # Un paso del lazo

    def paso(self):                                            # avanza 2 ms: medir → supervisar → controlar → aplicar
        m, d = self.m, self.d                                  # atajos
        medicion = d.qpos[:6] + (np.array([self.azar.gauss(0, self.ruido) for _ in range(6)]) if self.ruido else 0.0)   # encoders (rad)
        k = min(int(self.k_plan), len(self.plan) - 1)          # punto actual del plan
        q_plan = self.p_fija if self.p_fija is not None else self.plan[k]   # p(t) articular (en M4, la pose congelada)
        y_w, _ = brazo.punta(m, d)                             # y: posición medida de la punta (m)
        brazo.poner(*self._fk, q_plan)                         # cinemática directa del plan
        p_w, _ = brazo.punta(*self._fk)                        # p: posición planificada de la punta (m)
        e_seg = float(np.linalg.norm(p_w - y_w))               # error de seguimiento |p − y| (m)
        choques = brazo.contactos(m, d, permitir_taza=True)    # choques no permitidos
        # Supervisor: reglas con histéresis (umbrales distintos para entrar y salir)
        if self.modo != "M4" and (e_seg > 0.10 or choques):    # error grande o choque → protección
            self._cambiar("M4", "choque" if choques else f"error {e_seg:.3f} m > 0,10 m")   # entra a M4
            self.p_fija = d.qpos[:6].copy()                    # congela donde está (sin salto)
        elif self.modo == "M0" and e_seg > 0.02:               # se despega del plan → recuperación
            self._cambiar("M3", f"error {e_seg:.3f} m > 0,02 m")   # entra a M3
        elif self.modo == "M3" and e_seg < 0.005 and d.time - self.desde > 0.1:   # volvió (5 mm por 0,1 s)
            self._cambiar("M0", f"error {e_seg:.4f} m < 0,005 m")   # vuelve a M0
        elif self.modo == "M3" and d.time - self.desde > 2.0:  # la recuperación no funcionó en 2 s
            self._cambiar("M4", f"recuperación fallida: error {e_seg:.3f} m después de 2 s")   # protección
            self.p_fija = d.qpos[:6].copy()                    # congela donde está
        if self.modo == "M0":                                  # clásico: el plan avanza
            self.k_plan += 1                                   # un punto por paso
        elif self.modo == "M3":                                # recuperación: el plan espera al brazo
            self.k_plan += 0.0                                 # pausa el avance hasta recuperar
        # Control por eje: PID de Bajo Control + compensación física
        u = np.array([self.pids[i].calcular(q_plan[i], medicion[i], self.ts) for i in range(6)])   # u_pid (N·m)
        if self.fisica:                                        # la física ayuda: compensa gravedad y Coriolis del modelo nominal
            mn, dn = self._nominal                             # modelo nominal (masas de diseño)
            dn.qpos[:6], dn.qvel[:6] = medicion, d.qvel[:6]    # con el estado medido
            mujoco.mj_forward(mn, dn)                          # calcula sus fuerzas
            u = u + dn.qfrc_bias[:6]                           # u = u_pid + u_física (N·m); una carga no modelada la corrige la integral
        u = np.clip(u, -80, 80)                                # límite del motor (N·m)
        d.ctrl[:6] = u                                         # aplica el torque
        d.xfrc_applied[:] = 0                                  # sin fuerzas externas…
        if self.perturbacion and d.time < self.perturbacion[1]:   # …salvo la perturbación activa
            b = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, "herramienta")   # cuerpo empujado
            d.xfrc_applied[b, :3] = self.perturbacion[0]       # fuerza (N) sobre la herramienta
        mujoco.mj_step(m, d)                                   # avanza la física 2 ms
        s = ControlSample(id=f"cs-{len(self.registro)}", timestamp_s=d.time, frame="W", r=float(np.linalg.norm(self.r - y_w)),   # contrato F1
                          p=float(np.linalg.norm(p_w - y_w)), y=0.0, u=float(np.abs(u).max()), unidad="m",   # (distancias, ver muestra())
                          saturado=any(c.saturado for c in self.pids), supervisor=self.modo).validar()   # validada
        self.registro.append({"t": round(d.time, 4), "r": self.r.round(5).tolist(), "p": p_w.round(5).tolist(), "y": y_w.round(5).tolist(),   # tres señales (m)
                              "q_plan": np.round(q_plan, 5).tolist(), "q": d.qpos[:6].round(5).tolist(), "u": u.round(3).tolist(),   # articulaciones y torques
                              "e_seg": round(e_seg, 5), "e_obj": round(float(np.linalg.norm(self.r - y_w)), 5),   # errores
                              "saturado": s.saturado, "modo": self.modo, "final": k >= self.k_previo})   # saturación, modo y tramo final
        return self.registro[-1]                               # la muestra

    def correr(self, segundos):                                # avanza varios pasos
        for _ in range(int(segundos / self.dt)):               # cada 2 ms
            self.paso()                                        # un paso
        return self.registro[-1]                               # la última muestra

    def metricas(self, desde_s=0.0):                           # CTRL-01: RMS, Mp, ts, saturación, error final
        R = [x for x in self.registro if x["t"] >= desde_s]    # tramo a evaluar
        e = np.array([x["e_seg"] for x in R])                  # error de seguimiento (m)
        e_obj = np.array([x["e_obj"] for x in R])              # distancia al objetivo (m)
        y = np.array([x["y"] for x in R])                      # trayectoria medida (m)
        n = np.array(self.escena.seleccion["normal_w"])        # normal de la superficie
        final = np.array([x["final"] for x in R])              # muestras del tramo final (previo → contacto)
        avance = (y[final] - self.r) @ -n if final.any() else np.zeros(1)   # cuánto pasa la punta más allá del objetivo, hacia la superficie (m)
        recorrido = 0.05 - 0.006                               # recorrido del tramo final (m): de 5 cm afuera a tocar
        dentro = np.where(e_obj > 0.002)[0]                    # instantes fuera de la banda de 2 mm
        ts = R[dentro[-1] + 1]["t"] if len(dentro) and dentro[-1] + 1 < len(R) else (R[0]["t"] if not len(dentro) else None)   # establecimiento (s)
        return {"rms_seguimiento_m": round(float(np.sqrt((e ** 2).mean())), 5), "max_seguimiento_m": round(float(e.max()), 5),   # seguimiento
                "Mp_pct": round(max(0.0, float(avance.max())) / recorrido * 100, 3),   # sobreimpulso hacia adentro de la superficie (% del recorrido)
                "ts_2mm_s": ts, "error_final_m": round(float(e_obj[-1]), 5),   # establecimiento y error final
                "saturacion_pct": round(100 * float(np.mean([x["saturado"] for x in R])), 2),   # fracción del tiempo saturado
                "modos": sorted({x["modo"] for x in R})}       # modos por los que pasó
