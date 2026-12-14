"""inteligencia.py — F6: inteligencia híbrida (capítulos 05, 13 y 14). PID + física + redes neuronales con autoridad progresiva, Scheduler y M4 físico."""   # qué es

# Preparar las herramientas

import math                                                    # isfinite
import time                                                    # medir latencia y CPU
import random                                                  # ruido repetible

import numpy as np                                             # vectores
import mujoco                                                  # motor físico

from . import brazo                                            # cinemática, contactos y trayectorias (F4)
from .hibrido import Lazo, MODOS                               # el lazo de F5 se conserva y se extiende

MODOS6 = dict(MODOS, M1="neuronal (la red manda, con autoridad β progresiva)", M2="cooperativo: u = u_M0 + α·Δu_red (residual acotado)")   # en F6 sí existen
GEOM_BRAZO = {"g_brazo", "g_antebrazo", "g_muneca1", "g_muneca2", "g_vastago", "punta"}   # piezas del brazo (para medir fuerzas de contacto)


class Planificador:                                            # Scheduler de cómputo neuronal (capítulo 05): la red solo se evalúa si hace falta
    """Necesidad = ‖innovación‖ = ‖u_aplicado − τ_nominal(q, q̇, q̈)‖: torque que el modelo matemático NO explica (N·m).   # fórmula
    Si el modelo nominal + PID explican lo medido, la red no se evalúa (se ahorra CPU). Histéresis: entra con 2 N·m, sale con 1 N·m por 0,2 s."""   # regla
    def __init__(self, entrar=2.0, salir=1.0, sostener_s=0.2):  # umbrales (N·m) y tiempo (s)
        self.entrar, self.salir, self.sostener = entrar, salir, sostener_s   # parámetros
        self.activo, self.bajo_desde = False, None             # estado y desde cuándo está bajo el umbral
        self.evaluaciones, self.omitidas = 0, 0                # contadores de uso

    def decidir(self, necesidad, t, forzar=False):             # ¿se evalúa la red en este paso?
        if forzar:                                             # M1: la red manda siempre
            self.activo = True                                 # activa
        elif not self.activo and necesidad > self.entrar:      # aparece torque no explicado
            self.activo, self.bajo_desde = True, None          # se activa
        elif self.activo and necesidad < self.salir:           # vuelve a explicarse
            self.bajo_desde = t if self.bajo_desde is None else self.bajo_desde   # empieza a contar
            if t - self.bajo_desde > self.sostener:            # bajo el umbral el tiempo pedido
                self.activo = False                            # se apaga
        elif self.activo:                                      # sigue alto
            self.bajo_desde = None                             # reinicia la cuenta
        if self.activo:                                        # cuenta el uso
            self.evaluaciones += 1                             # evaluó
        else:                                                  # no evaluó
            self.omitidas += 1                                 # ahorro
        return self.activo                                     # decisión


class LazoInteligente(Lazo):                                   # el lazo de F5 con los modos neuronales reales, Scheduler y M4 físico
    def __init__(self, escena, modo="M0", red_m1=None, conjunto_m2=None, planificar=True, delta_max=20.0,   # modo pedido, redes, Scheduler y límite del residual (N·m)
                 carga_kg=0.0, amortiguacion_x=1.0, supervisar=True, etiquetar=False, freno_nm=60.0, **kw):   # «dominio» (lo que no sabe el modelo), supervisor, etiquetas y freno
        super().__init__(escena, **kw)                         # arma el lazo de F5 (modelo verdadero, nominal, plan y PID)
        self.modo_base = "M0"                                  # modo de operación normal pedido (M0, M1 o M2)
        self.red_m1, self.conjunto_m2 = red_m1, conjunto_m2    # política neuronal y residual (pueden faltar)
        self.planificador = Planificador() if planificar else None   # Scheduler (None = la red se evalúa siempre)
        self.delta_max = delta_max                             # |Δu_red| ≤ 20 N·m: residual acotado (la red no puede mandar cualquier cosa)
        self.supervisar, self.etiquetar = supervisar, etiquetar   # supervisor activo y si se guardan etiquetas de entrenamiento
        self.alfa, self.beta = 0.0, 0.0                        # autoridad del residual (M2) y de la política (M1), 0–1
        self.delta = np.zeros(6)                               # último residual de la red (N·m)
        self.duda = 0.0                                        # desacuerdo del conjunto (N·m)
        self.u_prev = np.zeros(6)                              # torque aplicado en el paso anterior (N·m)
        self.qd_prev = np.zeros(6)                             # velocidad anterior (para la aceleración)
        self.qdd_f = np.zeros(6)                               # aceleración filtrada (rad/s²)
        self.innov_f = np.zeros(6)                             # innovación filtrada (N·m)
        self.datos = []                                        # etiquetas (obs, u_experto, Δu_verdad) si etiquetar
        self.latencias = []                                    # tiempo de cómputo del control por paso (s)
        self.energia_mec, self.energia_cu = 0.0, 0.0           # ∫|u·q̇|dt (J) y ∫u²dt (N²·m²·s, proxy de pérdidas en el cobre)
        self.cpu0 = time.process_time()                        # CPU al partir
        self.freno_nm = freno_nm                               # torque de retención del freno de cada eje (N·m), dato de catálogo
        self.m4 = None                                         # estado de la parada de protección (M4 físico)
        self.fuera_desde, self.avisado_fuera = None, False     # detección de «fuera de lo entrenado» (situación nueva para la red)
        self.entradas_m3 = []                                  # instantes de entrada a M3 (para detectar oscilación del supervisor)
        self.permitidos = ()                                   # contactos extra permitidos por la tarea (F8)
        self._verdad = (self.m, mujoco.MjData(self.m))         # copia del modelo verdadero (solo para etiquetas: información privilegiada)
        if carga_kg:                                           # carga que el modelo nominal no conoce
            self.cargar_masa(carga_kg)                         # se agrega
        if amortiguacion_x != 1.0:                             # amortiguación distinta a la de diseño
            self.m.dof_damping[:6] *= amortiguacion_x          # el modelo verdadero cambia; el nominal no
        if modo != "M0":                                       # modo inicial pedido
            self.pedir_modo(modo)                              # se valida como cualquier pedido

    # Supervisor ampliado

    def pedir_modo(self, modo):                                # M0, M1, M2 (normal), o rearme desde M4
        if modo == "M1" and self.red_m1 is None:               # sin política entrenada
            self._evento("M1 rechazado: no hay política neuronal cargada"); return False   # no se finge
        if modo == "M2" and self.conjunto_m2 is None:          # sin residual entrenado
            self._evento("M2 rechazado: no hay red residual cargada"); return False   # no se finge
        if self.modo == "M4" and modo in ("M0", "M1", "M2"):   # rearme después de una protección
            self._rearmar()                                    # suelta el freno y replanifica sin salto
        if modo in ("M0", "M1", "M2"):                         # modos de operación normal
            self.modo_base = modo                              # queda como modo pedido
        self._cambiar(modo, "pedido manual")                   # aplica
        return True                                            # aceptado

    def _frenos(self, activos):                                # aplica o suelta los frenos de retención (igualdades del MJCF)
        for i in range(6):                                     # cada eje
            eq = mujoco.mj_name2id(self.m, mujoco.mjtObj.mjOBJ_EQUALITY, f"freno_j{i + 1}")   # su freno
            self.m.eq_data[eq][0] = self.d.qpos[i]             # bloquea en el ángulo actual (rad)
            self.d.eq_active[eq] = 1 if activos else 0         # activa o suelta

    def _rearmar(self):                                        # salir de M4 sin saltos
        self._frenos(False)                                    # suelta el freno
        q = self.d.qpos[:6].copy()                             # pose actual (rad)
        self.plan = brazo.min_jerk(q, self.plan[-1], 1000)     # nuevo plan desde donde está hasta el final (2 s)
        self.k_plan, self.k_previo = 0.0, 0                    # empieza el plan nuevo
        self.p_fija, self.m4 = None, None                      # sin pose congelada ni parada
        for c in self.pids:                                    # integradores y derivadas
            c.integral, c.error_anterior, c.derivada_f = 0.0, 0.0, 0.0   # sin saltos acumulados
        self._evento("rearme: freno suelto y plan nuevo desde la pose actual")   # registro

    # Medidas auxiliares

    def _fuerza_contacto(self):                                # fuerza total de contacto sobre el brazo (N)
        m, d = self.m, self.d                                  # atajos
        total, f6 = 0.0, np.zeros(6)                           # suma y vector de fuerza
        for i in range(d.ncon):                                # cada contacto
            c = d.contact[i]                                   # contacto
            n1 = mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_GEOM, c.geom1)   # geometría 1
            n2 = mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_GEOM, c.geom2)   # geometría 2
            if {n1, n2} & GEOM_BRAZO:                          # toca el brazo
                mujoco.mj_contactForce(m, d, i, f6)            # fuerza en el marco del contacto
                total += abs(f6[0])                            # componente normal (N)
        return total                                           # suma (N)

    def _nominal_inverso(self, q, qd, qdd):                    # τ = M_nom(q)·q̈ + sesgos_nom − pasivas_nom (N·m)
        mn, dn = self._nominal                                 # modelo nominal
        dn.qpos[:6], dn.qvel[:6], dn.qacc[:6] = q, qd, qdd     # estado y aceleración medidos
        mujoco.mj_inverse(mn, dn)                              # dinámica inversa de MuJoCo
        return dn.qfrc_inverse[:6].copy()                      # torque que el modelo nominal predice

    def _sesgo(self, modelo, q, qd):                           # gravedad + Coriolis − amortiguación de un modelo (N·m)
        m, d = modelo                                          # modelo y datos
        d.qpos[:6], d.qvel[:6] = q, qd                         # estado
        mujoco.mj_forward(m, d)                                # fuerzas
        return d.qfrc_bias[:6] - d.qfrc_passive[:6]            # lo que hay que compensar

    def observacion(self, q, qd, q_plan, qd_plan):             # entrada de las redes (36 números)
        e = q_plan - q                                         # error articular (rad)
        ed = qd_plan - qd                                      # error de velocidad (rad/s)
        integral = np.array([c.integral for c in self.pids])   # integral del error (rad·s)
        return np.concatenate([q, qd, e, ed, integral, self.innov_f])   # q, q̇, e, ė, ∫e e innovación filtrada

    # Un paso del lazo con inteligencia híbrida

    def paso(self):                                            # 2 ms: medir → supervisar → planificar cómputo → controlar → aplicar
        m, d = self.m, self.d                                  # atajos
        t_ini = time.perf_counter()                            # inicio del cómputo de control (latencia)
        q = d.qpos[:6] + (np.array([self.azar.gauss(0, self.ruido) for _ in range(6)]) if self.ruido else 0.0)   # encoders (rad)
        qd = d.qvel[:6].copy()                                 # velocidades (rad/s)
        self.qdd_f += 0.2 * ((qd - self.qd_prev) / self.dt - self.qdd_f)   # aceleración por diferencia, filtrada (rad/s²)
        self.qd_prev = qd                                      # recuerda
        k = min(int(self.k_plan), len(self.plan) - 1)          # punto del plan
        q_plan = self.p_fija if self.p_fija is not None else self.plan[k]   # referencia articular p(t)
        qd_plan = np.zeros(6) if self.p_fija is not None or k + 1 >= len(self.plan) else (self.plan[k + 1] - self.plan[k]) / self.dt   # velocidad planificada
        y_w, _ = brazo.punta(m, d)                             # y: punta medida (m)
        brazo.poner(*self._fk, q_plan); p_w, _ = brazo.punta(*self._fk)   # p: punta planificada (m)
        e_seg = float(np.linalg.norm(p_w - y_w))               # |p − y| (m)
        innov = self.u_prev - self._nominal_inverso(q, qd, self.qdd_f)   # torque que el modelo nominal no explica (N·m)
        self.innov_f += 0.1 * (innov - self.innov_f)           # filtro de primer orden (~20 ms)
        necesidad = float(np.abs(self.innov_f).max())          # mayor torque sin explicar (N·m)
        choques = brazo.contactos(m, d, permitir_taza=True, permitidos=self.permitidos)   # choques no permitidos

        # Supervisor (capítulo 13), con histéresis
        if self.supervisar and self.modo != "M4":              # protección
            if e_seg > 0.10 or choques:                        # error grande o choque
                self._entrar_m4("choque" if choques else f"error {e_seg:.3f} m > 0,10 m")   # parada controlada
            elif self.modo in ("M0", "M1", "M2") and e_seg > 0.02:   # se despega del plan
                self.entradas_m3 = [t for t in self.entradas_m3 if d.time - t < 3.0] + [d.time]   # entradas a M3 en los últimos 3 s
                if len(self.entradas_m3) > 3:                  # entra y sale una y otra vez: el problema no se resuelve
                    self._entrar_m4(f"supervisor oscilando: {len(self.entradas_m3)} entradas a M3 en 3 s")   # protección
                else:                                          # primera(s) vez(ces)
                    self._cambiar("M3", f"error {e_seg:.3f} m > 0,02 m")   # recuperación
            elif self.modo == "M3" and e_seg < 0.005 and d.time - self.desde > 0.1:   # volvió
                self._cambiar(self.modo_base, f"error {e_seg:.4f} m < 0,005 m")   # vuelve al modo pedido
            elif self.modo == "M3" and d.time - self.desde > 2.0:   # no se recupera
                self._entrar_m4(f"recuperación fallida: {e_seg:.3f} m después de 2 s")   # protección
        if self.modo in ("M0", "M1", "M2"):                    # operación normal: el plan avanza
            self.k_plan += 1                                   # un punto por paso

        # Control matemático (siempre se calcula: es la base y el respaldo)
        u_pid = np.array([self.pids[i].calcular(q_plan[i], q[i], self.ts) for i in range(6)])   # PID de Bajo Control (N·m)
        u_m0 = u_pid + self._sesgo(self._nominal, q, qd)       # + compensación física nominal (N·m)
        obs = self.observacion(q, qd, q_plan, qd_plan)         # entrada de las redes
        evaluo = False                                         # si la red se evaluó en este paso

        # Autoridad neuronal y Scheduler
        objetivo_alfa = objetivo_beta = 0.0                    # autoridad deseada (0 = solo matemática)
        if (self.modo == "M2" or (self.modo == "M3" and self.modo_base == "M2")) and self.conjunto_m2 is not None:   # cooperativo (también durante la recuperación: el residual es justo lo que corrige)
            usar = self.planificador.decidir(necesidad, d.time) if self.planificador else True   # ¿hace falta la red?
            if usar:                                           # sí
                self.delta, self.duda = self.conjunto_m2(obs); evaluo = True   # residual y duda (N·m)
                r0 = self.conjunto_m2.redes[0]                 # normalización del entrenamiento
                z = float(np.abs((self.innov_f - r0.x_media[30:36]) / r0.x_desv[30:36]).max())   # qué tan lejos está la innovación de lo entrenado (desviaciones σ)
                self.fuera_desde = (self.fuera_desde or d.time) if z > 3.0 else None   # desde cuándo está fuera
                fuera = self.fuera_desde is not None and d.time - self.fuera_desde > 0.2   # fuera de distribución por más de 0,2 s
                if fuera and not self.avisado_fuera:           # primera vez
                    self._evento(f"red fuera de lo entrenado (z = {z:.1f} σ > 3): autoridad → 0, manda la matemática"); self.avisado_fuera = True   # registro
                objetivo_alfa = 1.0 if (self.duda < 3.0 and not fuera) else 0.0   # sin autoridad si las redes discrepan o la situación es nueva
        elif self.modo == "M1" and self.red_m1 is not None:    # neuronal
            if self.planificador:                              # la política manda: se evalúa siempre
                self.planificador.decidir(necesidad, d.time, forzar=True)   # (se cuenta igual)
            u_red = self.red_m1(obs); evaluo = True            # torque propuesto por la política (N·m)
            fuera = bool(np.any(np.abs(u_red) > 79))           # propone saturar: fuera de lo aprendido
            objetivo_beta = 0.0 if fuera else 1.0              # autoridad de la política
        rapido = 5.0 * self.dt                                 # baja la autoridad en 0,2 s
        lento = 4.0 * self.dt                                  # la sube en 0,25 s (transferencia progresiva, más lenta que la bajada)
        self.alfa = min(objetivo_alfa, self.alfa + lento) if objetivo_alfa > self.alfa else max(objetivo_alfa, self.alfa - rapido)   # α hacia su objetivo
        self.beta = min(objetivo_beta, self.beta + lento) if objetivo_beta > self.beta else max(objetivo_beta, self.beta - rapido)   # β hacia su objetivo
        if self.modo == "M4":                                  # en protección la red no tiene autoridad
            self.alfa = self.beta = 0.0                        # solo la ley de parada
        elif self.modo == "M3":                                # en recuperación la política (M1) cede el mando a la matemática
            self.beta = 0.0                                    # el residual acotado (M2) puede seguir si no hay duda

        # Ley de control según el modo
        if self.modo == "M4":                                  # parada de protección física
            u = self._ley_m4(q, qd)                            # ver _ley_m4
        elif self.modo == "M1" and self.red_m1 is not None:    # política neuronal con autoridad β
            u = (1 - self.beta) * u_m0 + self.beta * u_red     # mezcla continua: sin saltos
        else:                                                  # M0, M2 y M3
            u = u_m0 + self.alfa * np.clip(self.delta, -self.delta_max, self.delta_max)   # residual acotado
        u = np.clip(u, -80, 80)                                # límite del motor (N·m)
        self.latencias.append(time.perf_counter() - t_ini)     # latencia del control (s)

        if self.etiquetar:                                     # etiquetas para entrenar (solo en simulación: usan el modelo verdadero)
            sesgo_v = self._sesgo(self._verdad, q, qd)          # gravedad + Coriolis − amortiguación verdaderas (N·m)
            u_experto = np.clip(u_pid + sesgo_v, -80, 80)       # experto privilegiado: PID + física verdadera
            self.datos.append((obs, u_experto, sesgo_v - self._sesgo(self._nominal, q, qd)))   # (entrada, torque experto, residual verdadero)

        d.ctrl[:6] = u                                         # aplica el torque
        d.xfrc_applied[:] = 0                                  # sin fuerzas externas…
        if self.perturbacion and d.time < self.perturbacion[1]:   # …salvo el empujón activo
            b = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, "herramienta")   # herramienta
            d.xfrc_applied[b, :3] = self.perturbacion[0]       # fuerza (N)
        mujoco.mj_step(m, d)                                   # avanza la física
        self.u_prev = u                                        # recuerda el torque aplicado
        self.energia_mec += float(np.abs(u * d.qvel[:6]).sum()) * self.dt   # trabajo mecánico de los motores (J)
        self.energia_cu += float((u ** 2).sum()) * self.dt     # ∫u²dt: proporcional a las pérdidas I²R de los motores
        f_c = self._fuerza_contacto()                          # fuerza de contacto sobre el brazo (N)
        if self.m4 is not None:                                # registro de la parada
            self.m4["pico_torque"] = max(self.m4["pico_torque"], float(np.abs(u).max()))   # mayor torque (N·m)
            self.m4["pico_fuerza"] = max(self.m4["pico_fuerza"], f_c)   # mayor fuerza de contacto (N)
            self.m4["fuerza_final"] = f_c                      # fuerza actual (N)
        self.registro.append({"t": round(d.time, 4), "r": self.r.round(5).tolist(), "p": p_w.round(5).tolist(), "y": y_w.round(5).tolist(),   # tres señales (m)
                              "q_plan": np.round(q_plan, 5).tolist(), "q": d.qpos[:6].round(5).tolist(), "u": u.round(3).tolist(),   # articulaciones y torque
                              "e_seg": round(e_seg, 5), "e_obj": round(float(np.linalg.norm(self.r - y_w)), 5),   # errores (m)
                              "saturado": bool(np.any(np.abs(u) >= 79.99)), "modo": self.modo, "final": k >= self.k_previo,   # saturación, modo, tramo
                              "alfa": round(self.alfa, 3), "beta": round(self.beta, 3), "red": evaluo, "necesidad": round(necesidad, 3),   # autoridad y Scheduler
                              "duda": round(self.duda, 3), "f_contacto": round(f_c, 2)})   # duda (N·m) y contacto (N)
        return self.registro[-1]                               # la muestra

    # M4 físico: parada categoría 1 (IEC 60204-1): detener con control, retirarse del contacto, frenar y quitar torque

    def _entrar_m4(self, motivo):                              # inicia la parada de protección
        self._cambiar("M4", motivo)                            # registro
        self.p_fija = self.d.qpos[:6].copy()                   # referencia = donde está (sin salto)
        self.m4 = {"fase": "parada", "t0": self.d.time, "pico_torque": 0.0, "pico_fuerza": self._fuerza_contacto(),   # fase y mediciones
                   "fuerza_final": 0.0, "t_detencion": None, "retiro_m": 0.0, "margen_freno": None, "viable": None}   # resultado
        self._contacto_dir = self._normal_contacto()           # hacia dónde retirarse si hay contacto

    def _normal_contacto(self):                                # dirección para alejarse del contacto (m, mundo)
        m, d = self.m, self.d                                  # atajos
        for i in range(d.ncon):                                # cada contacto
            c = d.contact[i]                                   # contacto
            n1 = mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_GEOM, c.geom1); n2 = mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_GEOM, c.geom2)   # nombres
            if {n1, n2} & GEOM_BRAZO and not {n1, n2} == {"punta", "taza"}:   # contacto no permitido
                n = np.array(c.frame[:3])                      # normal de geom1 → geom2
                g = c.geom1 if n1 in GEOM_BRAZO else c.geom2   # la pieza del brazo que toca
                return (-n if n1 in GEOM_BRAZO else n, np.array(c.pos), int(m.geom_bodyid[g]))   # dirección lejos del obstáculo, punto y cuerpo que toca
        return None                                            # sin contacto

    def _ley_m4(self, q, qd):                                  # torque durante la parada (N·m)
        s, d = self.m4, self.d                                 # estado y datos
        g = self._sesgo(self._nominal, q, np.zeros(6))         # gravedad del modelo nominal (N·m)
        if s["fase"] == "parada":                              # 1) detener: solo amortiguación + gravedad (sin rigidez que empuje)
            u = g - 25.0 * qd                                  # freno eléctrico suave: −B·q̇ (B = 25 N·m·s/rad)
            if np.abs(qd).max() < 0.02 or d.time - s["t0"] > 0.5:   # detenido o se acabó el tiempo
                s["t_detencion"] = round(d.time - s["t0"], 3)  # tiempo de detención (s)
                s["fase"] = "retiro" if self._contacto_dir is not None else "freno"   # siguiente fase
                s["t1"] = d.time                               # inicio de la fase siguiente
                if self._contacto_dir is not None:             # se prepara el retiro
                    direc, punto, cuerpo = self._contacto_dir  # dónde y hacia dónde
                    jp = np.zeros((3, self.m.nv)); mujoco.mj_jac(self.m, d, jp, None, punto, cuerpo)   # Jacobiano del PUNTO que toca (no de la punta)
                    dq = np.linalg.pinv(jp[:, :6]) @ (0.02 * direc)   # Δq para alejar ese punto 2 cm (pseudo-inversa de Moore-Penrose)
                    s["q_retiro"] = q + dq                     # pose de retiro
            return u                                           # torque
        if s["fase"] == "retiro":                              # 2) retirarse 2 cm con rigidez baja (cede si algo empuja)
            avance = min(1.0, (d.time - s["t1"]) / 0.5)        # 0 → 1 en 0,5 s
            q_ref = self.p_fija + avance * (s["q_retiro"] - self.p_fija)   # referencia suave
            u = g + 60.0 * (q_ref - q) - 15.0 * qd             # PD blando + gravedad
            if avance >= 1.0 and np.abs(qd).max() < 0.02:      # llegó y quedó quieto
                y, _ = brazo.punta(self.m, d)                  # punta
                s["retiro_m"] = 0.02                           # retiro pedido (m)
                s["fase"], s["t1"] = "freno", d.time           # siguiente fase
            return u                                           # torque
        # 3) freno: el freno mecánico retiene y el motor queda sin torque (como un robot real en parada categoría 1)
        if s["margen_freno"] is None:                          # al entrar a la fase de freno
            g_real = np.abs(self._sesgo(self._verdad, q, np.zeros(6)))   # torque de gravedad real que el freno debe sostener (N·m)
            s["margen_freno"] = (self.freno_nm - g_real).round(2).tolist()   # margen por eje (N·m)
            s["viable"] = bool(np.all(g_real < self.freno_nm)) # el freno alcanza en todos los ejes
            if s["viable"]:                                    # alcanza
                self._frenos(True)                             # se aplican los frenos (bloqueo rígido del eje)
            else:                                              # no alcanza: categoría 2 (queda energizado sosteniendo)
                self._evento("freno insuficiente: queda sostenido con gravedad (categoría 2)")   # registro
        if s["viable"]:                                        # frenado
            s["torque_freno"] = max(s.get("torque_freno", 0.0), float(np.abs(self.d.qfrc_constraint[:6]).max()))   # torque que soportan los frenos (N·m), medido
        return np.zeros(6) if s["viable"] else g               # sin torque (frenado) o sosteniendo la gravedad

    # Resultados de F6

    def recursos(self):                                        # CPU, latencia y energía medidas
        lat = np.array(self.latencias) * 1e6 if self.latencias else np.zeros(1)   # latencias (µs)
        p = self.planificador                                  # Scheduler
        return {"cpu_s": round(time.process_time() - self.cpu0, 3),   # CPU total de esta corrida (s)
                "latencia_us_p50": round(float(np.percentile(lat, 50)), 1), "latencia_us_p95": round(float(np.percentile(lat, 95)), 1),   # latencias
                "latencia_us_p99": round(float(np.percentile(lat, 99)), 1),   # p99
                "red_evaluaciones": p.evaluaciones if p else sum(1 for x in self.registro if x["red"]),   # veces que se evaluó la red
                "red_omitidas": p.omitidas if p else 0,         # veces que no hizo falta
                "energia_mec_J": round(self.energia_mec, 3), "energia_cu_N2m2s": round(self.energia_cu, 1)}   # energía simulada de los motores

    def recuperacion(self, desde_s, banda_m=0.005):            # tiempo hasta volver a |p − y| < banda y quedarse ahí (s)
        R = [x for x in self.registro if x["t"] >= desde_s]    # tramo
        fuera = [i for i, x in enumerate(R) if x["e_seg"] > banda_m]   # instantes fuera de la banda
        if not fuera:                                          # nunca salió
            return 0.0                                         # nada que recuperar
        if any(x["modo"] == "M4" for x in R):                  # terminó en protección: no hubo recuperación
            return None                                        # (la pose congelada no cuenta como recuperar)
        return round(R[fuera[-1] + 1]["t"] - desde_s, 3) if fuera[-1] + 1 < len(R) else None   # None = no volvió
