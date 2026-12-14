"""escena.py — F3: representación matemática del entorno (capítulos 07, 08, 09 y 37). Tres salas, mesa, taza, MUT, burbuja y anclas."""   # qué es

# Preparar las herramientas

import math                                                    # pi y funciones básicas
import numpy as np                                             # vectores y matrices

from . import mut                                              # MUT, parches S(u,v), normales y color por distancia
from . import swe                                              # el mundo selectivo (eje central)
from .contratos import SurfacePatch, ActionRequest             # contratos de parche y de orden

# Colores por banda de distancia (capítulo 08), en RGB 0–1

RGB = {"rojo": (1.0, 0.15, 0.15), "naranja": (1.0, 0.55, 0.1), "amarillo": (1.0, 0.9, 0.15), "verde": (0.2, 0.9, 0.3),   # cerca
       "turquesa": (0.1, 0.85, 0.8), "azul": (0.25, 0.45, 1.0), "violeta": (0.65, 0.35, 1.0)}   # lejos


class Superficie:                                              # un parche S(u,v) pegado a una pieza del mundo
    def __init__(self, id, objeto, forma, prm, dominio, nu=6, nv=6):   # identidad, forma, parámetros y subdivisiones
        self.id, self.objeto = id, objeto                      # nombre del parche y objeto dueño (marco object:<id>)
        self.forma, self.prm = forma, dict(prm)                # plano / cilindro / esfera y sus parámetros
        self.dominio = list(dominio)                           # umin, umax, vmin, vmax
        self.nu, self.nv = nu, nv                              # bloques en u y en v (subdivisión base)
        SurfacePatch(id=id, objeto_id=objeto, forma=forma, parametros={k: v for k, v in prm.items() if k == "R"},   # valida contra el contrato F1
                     dominio=self.dominio, frame=f"object:{objeto}").validar()   # (forma, radio y dominio acotado)

    def subdivisiones(self, cerca=False):                      # más bloques donde hay curvatura o un objetivo
        k1, k2 = mut.curvaturas(self.forma, self.prm)          # curvaturas principales (1/m)
        extra = 1 + min(3, int(max(k1, k2) / 10))              # 1/m altas → más bloques (máximo ×4)
        f = 2 if cerca else 1                                  # el parche seleccionado se subdivide al doble
        return self.nu * extra * f, self.nv * extra * f        # bloques en u y en v

    def local(self, u, v):                                     # punto en el marco del objeto
        return mut.S(self.forma, self.prm, u, v)               # S(u, v)


class Escena:                                                  # el entorno completo, con el SWE como eje
    def __init__(self):                                        # arma las tres salas
        self.mundo = swe.Mundo(entrada_m=2.0, salida_m=2.5, residencia_s=0.3, ttl_purga_s=20.0)   # SWE (capítulo 04)
        self.maquina = np.array([1.5, 2.5, 0.0])               # centro de la máquina en el piso (m)
        self.yaw = 0.0                                         # orientación de la máquina (grados, X adelante)
        self.altura_mut = 0.6                                  # altura del origen MUT sobre el piso (m)
        self.poses = {}                                        # pose de cada objeto: posición (m) y giro (grados)
        self.superficies = []                                  # todos los parches
        self.seleccion = None                                  # bloque elegido (objeto, parche, ρ, α)
        self.camara_w = None                                   # F7: centro de la cámara real que percibió la escena (m); None = cámara virtual de F3
        self.percibidos = set()                                # F7: objetos cuya geometría viene de la cámara (observada/estimada)
        self.imaginados = set()                                # F8: objetos hipotéticos (geometría imaginada)
        self.reconstrucciones = {}                             # cuántas veces se reconstruyó cada zona
        self.estado_zona = {}                                  # nivel de memoria de cada sala
        for i, sala in enumerate("ABC"):                       # tres salas de 5×5 m en fila
            x0 = 5.0 * i                                       # borde izquierdo de la sala (m)
            self.mundo.agregar_region(sala, (x0, 0, 0, x0 + 5, 5, 2.5), [c for c in "ABC" if abs("ABC".index(c) - i) == 1])   # sala y sus vecinas
            self._pose(f"piso_{sala}", (x0, 0, 0))             # el piso de la sala
            self.superficies.append(Superficie(f"piso_{sala}", f"piso_{sala}", "plano", {"o": (0, 0, 0), "a": (1, 0, 0), "b": (0, 1, 0)}, [0, 5, 0, 5], 10, 10))   # plano 5×5 m
            self._pose(f"muro_{sala}", (x0, 5, 0))             # muro del fondo de la sala
            self.superficies.append(Superficie(f"muro_{sala}", f"muro_{sala}", "plano", {"o": (0, 0, 0), "a": (1, 0, 0), "b": (0, 0, 1)}, [0, 5, 0, 2.5], 10, 5))   # plano vertical 5×2,5 m
            self.estado_zona[sala] = "S1_anclado"              # todas parten solo indexadas
            self.reconstrucciones[sala] = 0                    # sin reconstrucciones todavía
        self._objeto("mesa", "A", (2.5, 2.5, 0.75), 0.45)      # mesa: tablero a 0,75 m de altura
        self.superficies.append(Superficie("mesa_top", "mesa", "plano", {"o": (-0.5, -0.3, 0), "a": (1, 0, 0), "b": (0, 1, 0)}, [0, 1.0, 0, 0.6], 8, 5))   # tablero 1,0×0,6 m
        self._objeto("taza", "A", (2.40, 2.40, 0.75), 0.06)    # taza sobre la mesa
        self.superficies.append(Superficie("taza_lado", "taza", "cilindro", {"R": 0.04}, [0.0, 2 * math.pi, 0.0, 0.10], 8, 3))   # cilindro R = 0,04 m, alto 0,10 m; u = π mira hacia la máquina (−x)
        self._objeto("pelota", "A", (2.75, 2.60, 0.81), 0.06)  # esfera sobre la mesa
        self.superficies.append(Superficie("pelota_sup", "pelota", "esfera", {"R": 0.06}, [-math.pi, math.pi, 0.15, math.pi - 0.15], 8, 6))   # esfera R = 0,06 m (sin polos)
        self._objeto("caja", "B", (7.5, 1.5, 0.0), 0.3)        # caja en la sala B
        self.superficies.append(Superficie("caja_frente", "caja", "plano", {"o": (-0.2, -0.2, 0), "a": (1, 0, 0), "b": (0, 0, 1)}, [0, 0.4, 0, 0.4], 4, 4))   # cara frontal 0,4×0,4 m
        self._objeto("lavadora", "C", (12.5, 4.4, 0.0), 0.35)  # máquina con un ciclo en curso (sala C)
        self.superficies.append(Superficie("lavadora_frente", "lavadora", "plano", {"o": (-0.3, -0.3, 0), "a": (1, 0, 0), "b": (0, 0, 1)}, [0, 0.6, 0, 0.85], 4, 5))   # frente 0,6×0,85 m
        self.mundo.eventos.programar("EVT-LAV", "expected_completion", {"duracion_s": 90}, 90, 150, "C", "lavadora")   # ancla temporal fuera de la zona activa
        self.actualizar()                                      # primer ciclo del SWE

    # Utilidades internas

    def _pose(self, id, pos, giro=0.0):                        # guarda la pose de una pieza
        self.poses[id] = {"pos": np.asarray(pos, float), "giro": float(giro)}   # posición (m) y giro en Z (grados)

    def _objeto(self, id, sala, pos, radio):                   # objeto del SWE + su pose
        self._pose(id, pos)                                    # pose para dibujar sus parches
        self.mundo.agregar(swe.Objeto(id, sala, pos, radio=radio, puntos=200, semilla=hash(id) % 1000))   # objeto del mundo selectivo

    def T_objeto(self, id):                                    # matriz 4×4 marco objeto → mundo
        p = self.poses[id]                                     # su pose
        return mut.T(mut.rot_z(p["giro"]), p["pos"])           # rotación en Z + traslación

    def origen_mut(self):                                      # centro de la máquina, a la altura MUT (m)
        return self.maquina + np.array([0, 0, self.altura_mut])   # c_W del capítulo 08

    # Acciones del usuario

    def mover_maquina(self, x, y, yaw=None):                   # desplaza la máquina (m) y opcionalmente la gira (grados)
        self.maquina = np.array([float(x), float(y), 0.0])     # nueva posición en el piso
        if yaw is not None:                                    # si viene orientación
            self.yaw = float(yaw)                              # la guarda
        return self.actualizar()                               # el SWE reacciona

    def mover_objeto(self, id, x, y, z=None):                  # mueve un objeto (la malla lo acompaña)
        p = self.poses[id]["pos"]                              # pose actual
        self.poses[id]["pos"] = np.array([float(x), float(y), p[2] if z is None else float(z)])   # nueva posición
        self.mundo.objetos[id].pos = self.poses[id]["pos"].copy()   # el SWE recuerda la nueva posición
        self.mundo.objetos[id].primitiva = {"centro": self.poses[id]["pos"].copy(), "radio": self.mundo.objetos[id].radio}   # forma compacta en el lugar nuevo
        return self.actualizar()                               # recalcula

    def avanzar(self, dt):                                     # avanza el reloj virtual (s)
        self.mundo.reloj.avanzar(dt)                           # suma tiempo
        return self.actualizar()                               # revisa eventos y niveles

    def actualizar(self):                                      # un ciclo del SWE + estado de las zonas
        self.mundo.actualizar(self.maquina)                    # niveles S0–S4 de cada objeto
        sala = self.mundo.region_de(self.maquina)              # sala donde está la máquina
        vistos = {o.id: self.poses[o.id]["pos"] for o in self.mundo.objetos.values() if o.region == sala and o.estado == "S4_activo"}   # lo que ve la cámara VIRTUAL (pose verdadera de la simulación; F7 traerá la cámara real)
        self.mundo.observar(vistos)                            # confirma lo visto y detecta lo que se movió (SWE-02)
        for z, r in self.mundo.regiones.items():               # cada sala
            antes = self.estado_zona[z]                        # nivel anterior
            if z == sala:                                      # la sala ocupada
                nuevo = "S4_activo"                            # detalle completo
            elif self.mundo.reloj.t - r.ultima_observacion_s <= self.mundo.ttl_purga_s and r.ultima_observacion_s >= 0:   # vista hace poco
                nuevo = "S2_comprimido"                        # forma reducida
            elif r.ultima_observacion_s >= 0:                  # vista hace mucho
                nuevo = "S0_purgado"                           # sin geometría
            else:                                              # nunca vista
                nuevo = "S1_anclado"                           # solo índice
            if nuevo == "S4_activo" and antes in ("S0_purgado", "S2_comprimido"):   # vuelve a activarse
                self.reconstrucciones[z] += 1                  # reconstrucción contada (coste de despertar)
            self.estado_zona[z] = nuevo                        # guarda
        return self                                            # permite encadenar

    def seleccionar(self, objeto, parche, rho, alfa, uc=None, vc=None, Ru=None, Rv=None):   # elige un bloque y su coordenada radial interna
        s = next(x for x in self.superficies if x.id == parche and x.objeto == objeto)   # el parche pedido
        d = s.dominio                                          # su dominio
        uc = (d[0] + d[1]) / 2 if uc is None else uc           # centro u del círculo local (por defecto el centro)
        vc = (d[2] + d[3]) / 2 if vc is None else vc           # centro v
        Ru = (d[1] - d[0]) / (2 * s.subdivisiones(True)[0]) * 2 if Ru is None else Ru   # semiancho: dos bloques finos
        Rv = (d[3] - d[2]) / (2 * s.subdivisiones(True)[1]) * 2 if Rv is None else Rv   # semialto
        loc = mut.punto_en_parche(s.forma, s.prm, uc, vc, Ru, Rv, rho, alfa, dominio=d)   # punto, normal y curvatura locales
        T = self.T_objeto(objeto)                              # marco objeto → mundo
        p_w = mut.aplicar(T, loc["punto"])                     # punto en el mundo (m)
        n_w = T[:3, :3] @ loc["normal"]                        # normal en el mundo (solo rota)
        c = self.origen_mut()                                  # origen MUT
        r_, th, ph = mut.xyz_a_radial(mut.rot_z(-self.yaw) @ (p_w - c))   # el punto en coordenadas MUT de la máquina
        self.seleccion = {"objeto": objeto, "parche": parche, "rho": rho, "alfa": alfa, "uc": uc, "vc": vc, "Ru": Ru, "Rv": Rv,   # lo elegido
                          "u": loc["u"], "v": loc["v"], "punto_w": p_w.tolist(), "normal_w": n_w.tolist(),   # coordenadas locales y mundo
                          "curvaturas": list(loc["curvaturas"]), "distancia_m": float(np.linalg.norm(p_w - c)),   # curvatura y distancia
                          "mut": {"r": r_, "theta": th, "phi": ph, "sector": mut.sector(th)}}   # dirección corporal
        self.seleccion["orden"] = ActionRequest(id="sel", request_id=f"sel-{objeto}-{parche}", action="A02", effector="ARM_R",   # orden estructurada (F1)
                                                body_region=self.seleccion["mut"]["sector"], object_id=objeto, surface_id=parche,   # …
                                                rho=rho, angle_deg=alfa, frame=f"object:{objeto}").validar().a_dict()   # siempre simulation_only
        if self.mundo.objetos.get(objeto):                     # si es un objeto del SWE
            self.mundo.objetos[objeto].objetivo = True         # pasa a ser objetivo: se mantiene activo
            self.actualizar()                                  # el SWE lo sube a S4
        return self.seleccion                                  # devuelve todo

    # Geometría para dibujar

    def lineas(self, s, nivel):                                # aristas del parche, en el mundo, con color por distancia
        cerca = self.seleccion is not None and self.seleccion["parche"] == s.id   # ¿es el parche elegido?
        nu, nv = s.subdivisiones(cerca)                        # bloques
        if nivel != "S4_activo":                               # zona u objeto no activo
            nu, nv = 1, 1                                      # solo el contorno (forma comprimida)
        d = s.dominio                                          # dominio
        T = self.T_objeto(s.objeto)                            # marco objeto → mundo
        c = self.origen_mut()                                  # origen de distancias
        muestras = 12 if s.forma != "plano" else 6             # puntos por arista (las curvas necesitan más)
        polilineas = []                                        # resultado
        for i in range(nu + 1):                                # líneas de u constante
            u = d[0] + (d[1] - d[0]) * i / nu                  # valor de u
            polilineas.append([mut.aplicar(T, s.local(u, d[2] + (d[3] - d[2]) * k / muestras)) for k in range(muestras + 1)])   # recorre v
        for j in range(nv + 1):                                # líneas de v constante
            v = d[2] + (d[3] - d[2]) * j / nv                  # valor de v
            polilineas.append([mut.aplicar(T, s.local(d[0] + (d[1] - d[0]) * k / (muestras * 2), v)) for k in range(muestras * 2 + 1)])   # recorre u
        salida = []                                            # polilíneas con color por vértice
        for pl in polilineas:                                  # cada arista
            dist = [float(np.linalg.norm(p - c)) for p in pl]  # D(p) = ||p_W − c_W|| (m)
            salida.append({"p": [[round(float(x), 4) for x in p] for p in pl], "d": [round(x, 3) for x in dist],   # puntos y distancias
                           "c": [RGB[mut.color_distancia(x)] for x in dist], "proc": self.procedencia(s, pl[len(pl) // 2])})   # color y procedencia
        return salida                                          # devuelve las aristas

    def normal_w(self, s, p):                                  # normal hacia afuera de la superficie s en el punto p (mundo)
        T = self.T_objeto(s.objeto)                            # marco del objeto
        if s.forma == "plano":                                 # plano: a × b
            n = T[:3, :3] @ np.cross(s.prm["a"], s.prm["b"])   # rotada al mundo
        elif s.forma == "cilindro":                            # cilindro: radial horizontal
            n = np.r_[(p - T[:3, 3])[:2], 0.0]                 # desde el eje
        else:                                                  # esfera: desde el centro
            n = p - T[:3, 3]                                   # radial
        return n / (np.linalg.norm(n) or 1.0)                  # unitaria

    def procedencia(self, s, p):                               # observada · estimada · recordada · imaginada (F7/F8)
        if s.objeto in self.imaginados:                        # hipótesis de la imaginación (F8)
            return "imaginada"                                 # nunca se confunde con lo visto
        if self.camara_w is not None:                          # hay una percepción con cámara real (F7)
            if s.objeto in self.percibidos:                    # el objeto salió de la imagen
                ve = float(np.dot(self.normal_w(s, p), self.camara_w - p)) > 0   # la cara mira a la cámara
                return "observada" if ve else "estimada"       # vista directa o completada por el modelo (cilindro, esfera)
            return "recordada"                                 # viene de la memoria del SWE, no de esta imagen
        o = self.mundo.objetos.get(s.objeto)                   # F3: cámara virtual
        vista = o.confirmado if o else self.estado_zona.get(s.objeto.split("_")[-1]) == "S4_activo"   # confirmado o sala activa
        return "observada" if vista else "recordada"           # lo demás es memoria

    def aplicar_percepcion(self, res):                         # F7: la escena (creencia) toma lo que estimó la cámara, no la verdad del simulador
        self.camara_w = np.asarray(res["pose"]["centro_w"], float)   # centro óptico estimado (m)
        self.percibidos.add("mesa")                            # el plano de la mesa sale de los marcadores vistos (observado)
        vistos = {}                                            # para el SWE
        if res.get("taza"):                                    # se vio la taza
            t = res["taza"]; self.poses["taza"]["pos"] = np.array(t["centro_base"])   # centro de la base estimado (m)
            sup = next(x for x in self.superficies if x.id == "taza_lado")   # su parche
            sup.prm["R"] = float(t["R"])                       # radio estimado (m)
            if t.get("alto"):                                  # alto estimado
                sup.dominio[3] = float(t["alto"])              # v máximo = alto (m)
            self.percibidos.add("taza"); vistos["taza"] = self.poses["taza"]["pos"]   # marcado
        if res.get("pelota"):                                  # se vio la pelota
            b = res["pelota"]; self.poses["pelota"]["pos"] = np.array(b["centro"])   # centro estimado (m)
            next(x for x in self.superficies if x.id == "pelota_sup").prm["R"] = float(b["R"])   # radio estimado
            self.percibidos.add("pelota"); vistos["pelota"] = self.poses["pelota"]["pos"]   # marcado
        for k, v in vistos.items():                            # el SWE recuerda la posición percibida
            self.mundo.objetos[k].primitiva = {"centro": np.array(v), "radio": self.mundo.objetos[k].radio}   # forma compacta en el lugar visto
        self.mundo.observar(vistos)                            # SWE-02: compara con la memoria y confirma
        if self.seleccion:                                     # si había un bloque elegido, se recalcula sobre la geometría percibida
            q = self.seleccion; self.seleccionar(q["objeto"], q["parche"], q["rho"], q["alfa"])   # mismo ρ, α
        return self                                            # permite encadenar

    def radial(self):                                          # anillos ρ y rayos α del círculo local, sobre la superficie
        if not self.seleccion:                                 # nada elegido
            return []                                          # sin dibujo
        s = next(x for x in self.superficies if x.id == self.seleccion["parche"])   # el parche
        T, q = self.T_objeto(s.objeto), self.seleccion         # marco y selección
        out = []                                               # polilíneas
        for rho in (0.25, 0.5, 0.75, 1.0):                     # anillos
            out.append([mut.aplicar(T, s.local(q["uc"] + rho * q["Ru"] * math.cos(a), q["vc"] + rho * q["Rv"] * math.sin(a))).round(4).tolist()   # u, v del anillo
                        for a in np.linspace(0, 2 * math.pi, 33)])   # 32 tramos
        for alfa in range(0, 360, 30):                         # rayos cada 30°
            a = math.radians(alfa)                             # a radianes
            out.append([mut.aplicar(T, s.local(q["uc"] + r * q["Ru"] * math.cos(a), q["vc"] + r * q["Rv"] * math.sin(a))).round(4).tolist()   # u, v del rayo
                        for r in np.linspace(0, 1, 6)])        # del centro al borde
        return out                                             # anillos y rayos

    def geometria_mut(self):                                   # anillos y sectores A–L alrededor de la máquina
        c = self.origen_mut()                                  # centro MUT
        R = mut.rot_z(self.yaw)                                # giro de la máquina
        anillos = [[(c + R @ np.array([r * math.cos(t), r * math.sin(t), 0])).round(3).tolist() for t in np.linspace(0, 2 * math.pi, 49)] for r in (0.5, 1.0, 1.5, 2.0)]   # anillos de 0,5 a 2 m
        sectores = []                                          # rayos con su letra
        for letra, th in mut.SECTORES.items():                 # A = 0° … L = 330°
            dirc = R @ mut.radial_a_xyz(1.0, th, 0)            # dirección del sector en el mundo
            sectores.append({"letra": letra, "theta": th, "desde": c.round(3).tolist(), "hasta": (c + 2.2 * dirc).round(3).tolist()})   # rayo de 2,2 m
        return {"centro": c.round(3).tolist(), "yaw": self.yaw, "anillos": anillos, "sectores": sectores}   # todo el MUT

    def exportar(self):                                        # estado completo para ACG Studio (mismo estado, no una copia ficticia)
        nivel_obj = {o.id: o.estado for o in self.mundo.objetos.values()}   # nivel de cada objeto
        mallas = []                                            # aristas por parche
        for s in self.superficies:                             # cada parche
            zona = s.objeto.split("_")[-1] if s.objeto.startswith(("piso_", "muro_")) else self.mundo.objetos[s.objeto].region   # su sala
            nivel = nivel_obj.get(s.objeto) or self.estado_zona[zona]   # nivel del objeto, o el de la sala para piso y muros
            if self.estado_zona[zona] == "S0_purgado" and s.objeto not in nivel_obj:   # sala purgada: sin geometría de piso y muros
                continue                                       # no se dibuja (se liberó)
            mallas.append({"id": s.id, "objeto": s.objeto, "forma": s.forma, "nivel": nivel, "zona": zona,   # identidad
                           "confirmado": bool(self.mundo.objetos[s.objeto].confirmado) if s.objeto in self.mundo.objetos else nivel == "S4_activo",   # línea discontinua si no
                           "lineas": self.lineas(s, nivel)})   # aristas coloreadas
        anclas = [{"id": a.id, "objeto": a.object_id, "zona": a.region_id, "estado": a.status,   # anclas temporales
                   "restante_s": round(self.mundo.eventos.estimar(a.id), 2), "pos": self.poses[a.object_id]["pos"].tolist()}   # tiempo que falta y dónde
                  for a, _ in self.mundo.eventos.anclas.values()]   # todas
        objetos = [{"id": o.id, "zona": o.region, "nivel": o.estado, "pos": o.pos.round(3).tolist(), "radio": o.radio,   # memoria espacial
                    "confirmado": o.confirmado, "reconstrucciones": o.reconstrucciones,   # observación y coste
                    "malla_puntos": 0 if o.malla is None else int(len(o.malla))} for o in self.mundo.objetos.values()]   # memoria ocupada
        return {"t": round(self.mundo.reloj.t, 3), "maquina": self.maquina.tolist(), "yaw": self.yaw,   # tiempo y máquina
                "burbuja": {"entrada_m": self.mundo.entrada_m, "salida_m": self.mundo.salida_m},   # radios del SWE
                "zonas": {z: {"nivel": n, "caja": self.mundo.regiones[z].caja_m, "reconstrucciones": self.reconstrucciones[z]} for z, n in self.estado_zona.items()},   # salas
                "mallas": mallas, "radial": self.radial(), "mut": self.geometria_mut(), "anclas": anclas,   # geometría
                "objetos": objetos, "seleccion": self.seleccion,   # memoria y bloque elegido
                "camara": None if self.camara_w is None else self.camara_w.round(4).tolist(),   # F7: desde dónde se percibió
                "imaginados": sorted(self.imaginados),         # F8: objetos hipotéticos
                "registro": [list(r) for r in self.mundo.registro[-30:]]}   # últimos cambios de nivel con motivo
