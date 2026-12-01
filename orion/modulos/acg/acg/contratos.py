"""contratos.py — F1: los contratos de datos de ACG (capítulo 23). Cada mensaje lleva versión, id, marco, tiempo y unidades."""   # qué es este archivo
from dataclasses import dataclass, field, asdict, fields       # clases de datos simples y su conversión a diccionario
import json                                                    # guardar y leer en texto JSON
import math                                                    # isfinite para revisar números

VERSION = 1                                                    # schema_version de todos los contratos de esta edición
MARCOS = ("W", "B", "C", "E")                                  # mundo, cuerpo, cámara, herramienta (capítulo 07)
ESTADOS_MEMORIA = ("S0_purgado", "S1_anclado", "S2_comprimido", "S3_predictivo", "S4_activo")   # capítulo 04
ESTADOS_EVENTO = ("scheduled", "due", "verified", "expired", "failed", "cancelled")   # capítulo 06 (+ cancelado)
ACCIONES = {"A00": "detener", "A01": "observar", "A02": "aproximar", "A03": "agarrar", "A04": "soltar",   # capítulo 10
            "A05": "levantar", "A06": "desplazar", "A07": "girar", "A08": "inspeccionar", "A09": "simular"}   # lista extensible
MODOS = ("simulation_only", "physical_authorized")             # sin autorización todo queda en simulación


class ErrorContrato(ValueError):                               # error propio: el mensaje no cumple el contrato
    pass                                                       # no agrega nada, solo da nombre al error


def _revisar_marco(marco):                                     # un marco válido es W, B, C, E u "object:<id>"
    if marco in MARCOS or str(marco).startswith("object:"):    # ¿es uno conocido o el de un objeto?
        return marco                                           # sí: lo devuelve tal cual
    raise ErrorContrato(f"marco desconocido: {marco}")         # no: error explicado


def _revisar_numeros(nombre, valores):                         # todos los números deben ser finitos
    for v in valores:                                          # recorre cada número
        if not math.isfinite(float(v)):                        # NaN o infinito no valen
            raise ErrorContrato(f"{nombre} tiene un número no finito: {v}")   # error explicado
    return valores                                             # devuelve los mismos valores


@dataclass                                                     # clase de datos: guarda campos con nombre
class Mensaje:                                                 # campos comunes a todo contrato
    id: str                                                    # identificador persistente (no se recicla)
    frame: str = "W"                                           # marco de referencia de las posiciones
    timestamp_s: float = 0.0                                   # tiempo del reloj (monotónico o simulado), en s
    schema_version: int = VERSION                              # versión del contrato
    procedencia: str = "simulado"                              # medido, especificado, estimado, simulado o desconocido

    def validar(self):                                         # revisa lo común (cada clase agrega lo suyo)
        if self.schema_version != VERSION:                     # versión distinta: hay que migrar antes de usar
            raise ErrorContrato(f"{self.id}: schema_version {self.schema_version} ≠ {VERSION}")   # error explicado
        _revisar_marco(self.frame)                             # marco válido
        _revisar_numeros("timestamp_s", [self.timestamp_s])    # tiempo finito
        if self.procedencia not in ("medido", "especificado", "estimado", "simulado", "desconocido"):   # capítulo 12
            raise ErrorContrato(f"{self.id}: procedencia inválida {self.procedencia}")   # error explicado
        return self                                            # permite encadenar: x.validar().a_json()

    def a_dict(self):                                          # pasa a diccionario simple
        d = asdict(self)                                       # convierte todos los campos
        d["tipo"] = type(self).__name__                        # agrega el nombre del contrato
        return d                                               # listo

    def a_json(self):                                          # pasa a texto JSON
        return json.dumps(self.a_dict(), ensure_ascii=False)   # JSON con tildes legibles

    @classmethod                                               # se llama sobre la clase, no sobre un objeto
    def desde_dict(cls, d):                                    # crea el contrato desde un diccionario (entrada NO confiable)
        nombres = {f.name for f in fields(cls)}                # campos que acepta esta clase
        extra = set(d) - nombres - {"tipo"}                    # campos que sobran
        if extra:                                              # un campo desconocido puede ser un error de escritura
            raise ErrorContrato(f"campos desconocidos: {sorted(extra)}")   # se rechaza en vez de ignorarlo
        return cls(**{k: v for k, v in d.items() if k != "tipo"}).validar()   # crea y valida


@dataclass                                                     # clase de datos
class RobotState(Mensaje):                                     # estado del robot: pose, articulaciones, salud
    pose: list = field(default_factory=lambda: [0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0])   # x, y, z (m) y cuaternión w, x, y, z
    joints_rad: list = field(default_factory=list)             # posiciones articulares (rad o m)
    velocities: list = field(default_factory=list)             # velocidades articulares (rad/s o m/s)
    health: str = "ok"                                         # ok, degradado o falla
    modo: str = "simulation_only"                              # sin autorización nunca hay modo físico

    def validar(self):                                         # revisa este contrato
        super().validar()                                      # primero lo común
        if len(self.pose) != 7:                                # posición + cuaternión
            raise ErrorContrato("pose debe tener 7 números (x, y, z, qw, qx, qy, qz)")   # error explicado
        _revisar_numeros("pose", self.pose + self.joints_rad + self.velocities)   # todo finito
        q = math.sqrt(sum(v * v for v in self.pose[3:]))       # largo del cuaternión
        if abs(q - 1) > 1e-6:                                  # debe ser unitario
            raise ErrorContrato(f"cuaternión no unitario (|q| = {q:.6f})")   # error explicado
        if self.modo not in MODOS:                             # modo conocido
            raise ErrorContrato(f"modo inválido: {self.modo}")   # error explicado
        return self                                            # listo


@dataclass                                                     # clase de datos
class Region(Mensaje):                                         # una sala o zona del mapa (capítulo 11)
    caja_m: list = field(default_factory=lambda: [0.0, 0.0, 0.0, 1.0, 1.0, 1.0])   # caja delimitadora xmin, ymin, zmin, xmax, ymax, zmax (m)
    conexiones: list = field(default_factory=list)             # ids de regiones vecinas (puertas)
    version: int = 0                                           # revisión del mapa de esta región
    ultima_observacion_s: float = -1.0                         # cuándo se vio por última vez (−1 = nunca)
    estado_memoria: str = "S1_anclado"                         # S0…S4
    anclas: list = field(default_factory=list)                 # ids de eventos pendientes que viven aquí

    def validar(self):                                         # revisa este contrato
        super().validar()                                      # lo común
        _revisar_numeros("caja_m", self.caja_m)                # números finitos
        if len(self.caja_m) != 6 or any(self.caja_m[i] >= self.caja_m[i + 3] for i in range(3)):   # mínimo < máximo
            raise ErrorContrato(f"{self.id}: caja inválida {self.caja_m}")   # error explicado
        if self.estado_memoria not in ESTADOS_MEMORIA:         # estado conocido
            raise ErrorContrato(f"{self.id}: estado {self.estado_memoria}")   # error explicado
        return self                                            # listo


@dataclass                                                     # clase de datos
class SurfacePatch(Mensaje):                                   # un parche de superficie S(u, v) (capítulo 08)
    objeto_id: str = ""                                        # a qué objeto pertenece
    forma: str = "plano"                                       # plano, cilindro, esfera o malla
    parametros: dict = field(default_factory=dict)             # radio R (m), vectores a y b, origen o…
    dominio: list = field(default_factory=lambda: [0.0, 1.0, 0.0, 1.0])   # umin, umax, vmin, vmax
    error_ajuste_m: float = 0.0                                # qué tanto se separa de los puntos medidos (m)
    confirmado: bool = False                                   # False = línea discontinua: zona no confirmada

    def validar(self):                                         # revisa este contrato
        super().validar()                                      # lo común
        if self.forma not in ("plano", "cilindro", "esfera", "malla"):   # formas conocidas
            raise ErrorContrato(f"{self.id}: forma {self.forma}")   # error explicado
        if self.dominio[0] >= self.dominio[1] or self.dominio[2] >= self.dominio[3]:   # dominio acotado
            raise ErrorContrato(f"{self.id}: dominio vacío {self.dominio}")   # error explicado
        if self.forma in ("cilindro", "esfera") and float(self.parametros.get("R", 0)) <= 0:   # radio positivo
            raise ErrorContrato(f"{self.id}: radio R debe ser > 0")   # error explicado
        return self                                            # listo


@dataclass                                                     # clase de datos
class ObjectState(Mensaje):                                    # un objeto del mundo
    region_id: str = ""                                        # región donde está
    pos_m: list = field(default_factory=lambda: [0.0, 0.0, 0.0])   # posición (m) en el marco frame
    covarianza_m2: list = field(default_factory=lambda: [0.01, 0.01, 0.01])   # varianza por eje (m²): incertidumbre
    ultima_observacion_s: float = -1.0                         # cuándo se vio (memoria no es observación)
    estado_memoria: str = "S2_comprimido"                      # S0…S4
    riesgo: float = 0.0                                        # 0 = sin riesgo; 1 = inadmisible (restricción dura)

    def validar(self):                                         # revisa este contrato
        super().validar()                                      # lo común
        _revisar_numeros("pos_m", self.pos_m + self.covarianza_m2)   # finitos
        if any(c < 0 for c in self.covarianza_m2):             # una varianza no puede ser negativa
            raise ErrorContrato(f"{self.id}: covarianza negativa")   # error explicado
        if self.estado_memoria not in ESTADOS_MEMORIA:         # estado conocido
            raise ErrorContrato(f"{self.id}: estado {self.estado_memoria}")   # error explicado
        if not 0 <= self.riesgo <= 1:                          # normalizado
            raise ErrorContrato(f"{self.id}: riesgo fuera de 0–1")   # error explicado
        return self                                            # listo


@dataclass                                                     # clase de datos
class TemporalAnchor(Mensaje):                                 # un evento persistente (capítulo 06)
    region_id: str = ""                                        # región del evento
    object_id: str = ""                                        # objeto del evento
    model: str = "expected_completion"                         # qué modelo F predice el evento
    t0_s: float = 0.0                                          # inicio (reloj de la cola)
    due_s: float = 0.0                                         # cuándo revisar
    ttl_s: float = 0.0                                         # cuándo deja de valer la predicción
    mode: str = "on_demand"                                    # on_demand o cadencia
    status: str = "scheduled"                                  # scheduled, due, verified, expired, failed, cancelled
    verification_required: bool = True                         # un temporizador nunca confirma que algo terminó

    def validar(self):                                         # revisa este contrato
        super().validar()                                      # lo común
        if not self.t0_s <= self.due_s <= self.ttl_s:          # orden lógico de los tiempos
            raise ErrorContrato(f"{self.id}: debe cumplirse t0 ≤ due ≤ ttl")   # error explicado
        if self.status not in ESTADOS_EVENTO:                  # estado conocido
            raise ErrorContrato(f"{self.id}: status {self.status}")   # error explicado
        return self                                            # listo


@dataclass                                                     # clase de datos
class ActionRequest(Mensaje):                                  # una orden estructurada (capítulo 10): NO autoriza motores
    request_id: str = ""                                       # repetir el mismo id no repite la acción física
    action: str = "A01"                                        # código de acción
    effector: str = ""                                         # ARM_R, ARM_L, HEAD…
    body_region: str = "A"                                     # sector MUT A–L
    object_id: str = ""                                        # objeto objetivo
    surface_id: str = ""                                       # superficie objetivo
    patch_id: str = ""                                         # parche objetivo
    rho: float = 0.0                                           # radio normalizado dentro del parche (0–1)
    angle_deg: float = 0.0                                     # ángulo dentro del parche (grados)
    map_revision: int = 0                                      # revisión del mapa con que se pidió
    simulate_first: bool = True                                # simular antes de cualquier acción nueva
    mode: str = "simulation_only"                              # la IA no puede pedir modo físico por su cuenta

    def validar(self):                                         # revisa este contrato
        super().validar()                                      # lo común
        if self.action not in ACCIONES:                        # acción conocida
            raise ErrorContrato(f"acción desconocida {self.action}")   # error explicado
        if self.body_region not in "ABCDEFGHIJKL" or len(self.body_region) != 1:   # sector MUT válido
            raise ErrorContrato(f"sector MUT inválido {self.body_region}")   # error explicado
        if not 0 <= self.rho <= 1:                             # radio normalizado
            raise ErrorContrato("rho debe estar entre 0 y 1")  # error explicado
        if self.mode != "simulation_only":                     # una orden de IA nunca habilita hardware
            raise ErrorContrato("solo se aceptan órdenes simulation_only (el modo físico lo autoriza una persona)")   # regla de seguridad
        return self                                            # listo


@dataclass                                                     # clase de datos
class ControlSample(Mensaje):                                  # una muestra del lazo con las tres señales (capítulo 02)
    r: float = 0.0                                             # lo que se desea (objetivo)
    p: float = 0.0                                             # la referencia planificada
    y: float = 0.0                                             # lo que se midió (no una predicción)
    u: float = 0.0                                             # mando aplicado
    unidad: str = "normalizada"                                # misma unidad para r, p e y
    saturado: bool = False                                     # si el mando tocó un límite
    supervisor: str = "M0"                                     # modo del supervisor (M0…M4, capítulo 13)

    @property                                                  # se lee como campo, se calcula
    def error_seguimiento(self):                               # p − y
        return self.p - self.y                                 # lo que corrige el controlador

    @property                                                  # se lee como campo, se calcula
    def desvio_plan(self):                                     # r − p
        return self.r - self.p                                 # si el plan se aparta del objetivo

    def validar(self):                                         # revisa este contrato
        super().validar()                                      # lo común
        _revisar_numeros("señales", [self.r, self.p, self.y, self.u])   # finitos
        if self.supervisor not in ("M0", "M1", "M2", "M3", "M4"):   # modos conocidos
            raise ErrorContrato(f"supervisor {self.supervisor}")   # error explicado
        return self                                            # listo


CONTRATOS = [RobotState, Region, SurfacePatch, ObjectState, TemporalAnchor, ActionRequest, ControlSample]   # todos


def esquema(cls):                                              # JSON Schema de un contrato (para otros lenguajes)
    tipos = {int: "integer", float: "number", str: "string", bool: "boolean", list: "array", dict: "object"}   # equivalencias
    props = {}                                                 # propiedades del esquema
    for f in fields(cls):                                      # recorre los campos
        t = f.type if isinstance(f.type, type) else {"int": int, "float": float, "str": str, "bool": bool, "list": list, "dict": dict}[f.type]   # tipo real
        props[f.name] = {"type": tipos[t]}                     # tipo JSON del campo
    return {"$schema": "https://json-schema.org/draft/2020-12/schema", "title": cls.__name__,   # cabecera del esquema
            "type": "object", "properties": props, "required": ["id", "schema_version"],   # id y versión obligatorios
            "additionalProperties": False}                     # campos desconocidos se rechazan
