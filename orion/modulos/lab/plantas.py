"""Plantas virtuales para programar PLC sin máquina real: cinta transportadora, estanque y brazo.

Cada planta es un esclavo Modbus TCP (la planta tiene sensores y actuadores; el PLC es el maestro que lee y escribe):
OpenPLC la agrega como «Slave device», y un Siemens S7-1200/1500 en PLCSIM Advanced le habla con MB_CLIENT.
La física corre a 20 Hz y el estado queda en ~/Orion/lab/plantas/<planta>.json para verlo en el HUD.

Mapa (direcciones Modbus desde 0):
  entradas discretas (sensores → PLC) · bobinas (PLC → actuadores) · registros de entrada (medidas) · registros de
  retención (consignas analógicas del PLC). La tabla de cada planta está en MAPAS.
"""
import asyncio, json, math, os, random, time
from pathlib import Path

ESTADO = Path(os.environ.get("ORION_LAB_DIR", Path.home() / "Orion/lab")) / "plantas"

MAPAS = {
    "cinta": {
        "descripcion": "Cinta transportadora con cajas que llegan solas, sensor al inicio, sensor en el empujador y empujador que las saca a la rampa.",
        "entradas": ["sensor_entrada", "sensor_empujador", "empujador_afuera", "parada_emergencia_ok"],
        "bobinas": ["motor_cinta", "empujador", "luz_verde", "luz_roja"],
        "reg_entrada": ["cajas_rampa", "cajas_perdidas", "velocidad_mm_s"],
        "reg_retencion": ["velocidad_pct"],
    },
    "estanque": {
        "descripcion": "Estanque de 1000 L con bomba de llenado, válvula de salida proporcional y consumo variable.",
        "entradas": ["nivel_bajo", "nivel_alto", "rebalse", "bomba_termico_ok"],
        "bobinas": ["bomba", "valvula_vaciado", "alarma"],
        "reg_entrada": ["nivel_mm", "caudal_entrada_lmin", "caudal_salida_lmin"],
        "reg_retencion": ["apertura_valvula_pct"],
    },
    "brazo": {
        "descripcion": "Brazo de 3 ejes (base, hombro, codo) con pinza: va a la consigna con velocidad limitada; sensor de pieza en la pinza.",
        "entradas": ["en_posicion", "pieza_en_pinza", "pieza_en_mesa", "falla"],
        "bobinas": ["habilitar", "cerrar_pinza"],
        "reg_entrada": ["q1_decigrados", "q2_decigrados", "q3_decigrados", "piezas_entregadas"],
        "reg_retencion": ["q1_consigna", "q2_consigna", "q3_consigna", "velocidad_pct"],
    },
}


class Planta:
    def __init__(self, nombre):
        self.nombre, self.mapa = nombre, MAPAS[nombre]
        self.di = {k: False for k in self.mapa["entradas"]}
        self.co = {k: False for k in self.mapa["bobinas"]}
        self.ir = {k: 0 for k in self.mapa["reg_entrada"]}
        self.hr = {k: 0 for k in self.mapa["reg_retencion"]}
        self.t = 0.0
        if nombre == "cinta":
            self.hr["velocidad_pct"] = 100
            self.cajas, self.prox, self.emp = [], 1.0, 0.0
            self.di["parada_emergencia_ok"] = True
        if nombre == "estanque":
            self.nivel, self.di["bomba_termico_ok"] = 300.0, True
        if nombre == "brazo":
            self.q, self.pieza_mesa, self.en_pinza, self.reponer = [0.0, 0.0, 0.0], True, False, 0.0
            self.hr["velocidad_pct"] = 50

    def paso(self, dt):
        self.t += dt
        getattr(self, "_" + self.nombre)(dt)

    def _cinta(self, dt):
        L, X_SENSOR, X_EMP = 2000.0, 150.0, 1400.0
        v = 300.0 * max(0, min(100, self.hr["velocidad_pct"])) / 100 if self.co["motor_cinta"] else 0.0
        self.prox -= dt
        if self.prox <= 0:
            if not any(x < 120 for x in self.cajas):
                self.cajas.append(0.0)
            self.prox = random.uniform(2.5, 5.0)
        self.cajas = [x + v * dt for x in self.cajas]
        # empujador: tarda 0,6 s en salir
        self.emp = min(1.0, self.emp + dt / 0.6) if self.co["empujador"] else max(0.0, self.emp - dt / 0.6)
        self.di["empujador_afuera"] = self.emp >= 0.99
        quedan = []
        for x in self.cajas:
            if abs(x - X_EMP) < 60 and self.emp > 0.8:
                self.ir["cajas_rampa"] += 1
            elif x > L:
                self.ir["cajas_perdidas"] += 1
            else:
                quedan.append(x)
        self.cajas = quedan
        self.di["sensor_entrada"] = any(abs(x - X_SENSOR) < 50 for x in self.cajas)
        self.di["sensor_empujador"] = any(abs(x - X_EMP) < 50 for x in self.cajas)
        self.ir["velocidad_mm_s"] = int(v)

    def _estanque(self, dt):
        AREA_L_MM = 1.0          # 1000 L en 1000 mm
        qin = 120.0 if self.co["bomba"] and self.di["bomba_termico_ok"] else 0.0
        ap = max(0, min(100, self.hr["apertura_valvula_pct"])) / 100 if self.co["valvula_vaciado"] else 0.0
        consumo = 20 + 15 * math.sin(self.t / 20)
        qout = 160.0 * ap * math.sqrt(max(self.nivel, 0) / 1000) + consumo * (self.nivel > 5)
        self.nivel = max(0.0, min(1050.0, self.nivel + (qin - qout) / 60 * dt / AREA_L_MM))
        self.di["nivel_bajo"] = self.nivel > 200
        self.di["nivel_alto"] = self.nivel > 850
        self.di["rebalse"] = self.nivel >= 1000
        self.ir.update(nivel_mm=int(self.nivel), caudal_entrada_lmin=int(qin), caudal_salida_lmin=int(qout))

    def _brazo(self, dt):
        lim = [(-1800, 1800), (-900, 900), (-1350, 1350)]
        vmax = 900.0 * max(1, min(100, self.hr["velocidad_pct"])) / 100   # décimas de grado por segundo
        def firmado(v):
            return v - 65536 if v > 32767 else v
        listo = True
        for i in range(3):
            obj = max(lim[i][0], min(lim[i][1], firmado(self.hr[f"q{i + 1}_consigna"])))
            if self.co["habilitar"]:
                d = obj - self.q[i]
                self.q[i] += max(-vmax * dt, min(vmax * dt, d))
            listo &= abs(obj - self.q[i]) < 5
            self.ir[f"q{i + 1}_decigrados"] = int(round(self.q[i])) & 0xFFFF
        self.di["en_posicion"] = listo and self.co["habilitar"]
        # la mesa está en (base 0°, hombro -45°, codo 90°) ± 3°
        en_mesa = abs(self.q[0]) < 30 and abs(self.q[1] + 450) < 30 and abs(self.q[2] - 900) < 30
        if self.co["cerrar_pinza"] and en_mesa and self.pieza_mesa:
            self.pieza_mesa, self.en_pinza = False, True
        if not self.co["cerrar_pinza"] and self.en_pinza:
            self.en_pinza = False
            if en_mesa:
                self.pieza_mesa = True
            elif abs(self.q[0] - 900) < 30:            # caja de salida a 90° de base: llega otra pieza a la mesa
                self.ir["piezas_entregadas"] += 1
                self.reponer = 2.0
            else:                                      # la soltó en el aire: se cae, se avisa y llega otra
                self.di["falla"] = True
                self.reponer = 3.0
        if self.co["cerrar_pinza"] and self.en_pinza:
            self.di["falla"] = False
        if self.reponer > 0:
            self.reponer -= dt
            if self.reponer <= 0:
                self.pieza_mesa = True
        self.di["pieza_en_pinza"], self.di["pieza_en_mesa"] = self.en_pinza, self.pieza_mesa

    def vista(self):
        v = {"planta": self.nombre, "t": round(self.t, 2), "entradas": self.di, "bobinas": self.co, "medidas": self.ir, "consignas": self.hr}
        if self.nombre == "cinta":
            v["cajas_mm"] = [round(x) for x in self.cajas]
            v["empujador"] = round(self.emp, 2)
        return v


class Memoria:
    """Las cuatro tablas Modbus de la planta (direcciones desde 0)."""
    def __init__(self, n=64):
        self.tablas = {"co": [0] * n, "di": [0] * n, "hr": [0] * n, "ir": [0] * n}


async def _atender(lector, escritor, mem):
    """Esclavo Modbus TCP mínimo y sin dependencias: funciones 1, 2, 3, 4, 5, 6, 15 y 16."""
    import struct
    try:
        while True:
            cab = await lector.readexactly(7)
            tid, pid, largo, unidad = struct.unpack(">HHHB", cab)
            pdu = await lector.readexactly(largo - 1)
            fc = pdu[0]
            def error(code):
                return bytes([fc | 0x80, code])
            try:
                if fc in (1, 2, 3, 4):
                    ini, cant = struct.unpack(">HH", pdu[1:5])
                    t = mem.tablas[{1: "co", 2: "di", 3: "hr", 4: "ir"}[fc]]
                    if cant < 1 or ini + cant > len(t):
                        r = error(2)
                    elif fc in (1, 2):
                        bits = t[ini:ini + cant]
                        datos = bytes(sum((1 << i) for i, b in enumerate(bits[k:k + 8]) if b) for k in range(0, cant, 8))
                        r = bytes([fc, len(datos)]) + datos
                    else:
                        datos = b"".join(struct.pack(">H", v & 0xFFFF) for v in t[ini:ini + cant])
                        r = bytes([fc, len(datos)]) + datos
                elif fc == 5:
                    dir_, val = struct.unpack(">HH", pdu[1:5])
                    mem.tablas["co"][dir_] = 1 if val == 0xFF00 else 0
                    r = pdu[:5]
                elif fc == 6:
                    dir_, val = struct.unpack(">HH", pdu[1:5])
                    mem.tablas["hr"][dir_] = val
                    r = pdu[:5]
                elif fc == 15:
                    ini, cant, nb = struct.unpack(">HHB", pdu[1:6])
                    for i in range(cant):
                        mem.tablas["co"][ini + i] = (pdu[6 + i // 8] >> (i % 8)) & 1
                    r = pdu[:5]
                elif fc == 16:
                    ini, cant, nb = struct.unpack(">HHB", pdu[1:6])
                    for i in range(cant):
                        mem.tablas["hr"][ini + i] = struct.unpack(">H", pdu[6 + 2 * i:8 + 2 * i])[0]
                    r = pdu[:5]
                else:
                    r = error(1)
            except (IndexError, struct.error):
                r = error(2)
            escritor.write(struct.pack(">HHHB", tid, 0, len(r) + 1, unidad) + r)
            await escritor.drain()
    except (asyncio.IncompleteReadError, ConnectionError):
        pass
    finally:
        escritor.close()


async def servir(nombre, puerto=5020, host="0.0.0.0", hz=20.0, segundos=None):
    p = Planta(nombre)
    mem = Memoria()
    for i, k in enumerate(p.mapa["reg_retencion"]):        # valores iniciales de las consignas
        mem.tablas["hr"][i] = p.hr[k]
    srv = await asyncio.start_server(lambda r, w: _atender(r, w, mem), host, puerto)
    ESTADO.mkdir(parents=True, exist_ok=True)
    f = ESTADO / f"{nombre}.json"
    inicio, dt = time.monotonic(), 1.0 / hz
    try:
        while segundos is None or time.monotonic() - inicio < segundos:
            for i, k in enumerate(p.mapa["bobinas"]):          # el PLC escribe bobinas y consignas
                p.co[k] = bool(mem.tablas["co"][i])
            for i, k in enumerate(p.mapa["reg_retencion"]):
                p.hr[k] = int(mem.tablas["hr"][i])
            p.paso(dt)
            for i, k in enumerate(p.mapa["entradas"]):
                mem.tablas["di"][i] = int(p.di[k])
            for i, k in enumerate(p.mapa["reg_entrada"]):
                mem.tablas["ir"][i] = int(p.ir[k]) & 0xFFFF
            f.write_text(json.dumps({**p.vista(), "puerto": puerto}, ensure_ascii=False))
            await asyncio.sleep(dt)
    finally:
        srv.close()
        await srv.wait_closed()


def mapa_texto(nombre):
    m = MAPAS[nombre]
    filas = [f"{nombre.upper()} · {m['descripcion']}"]
    for t, k, pref_op, pref_s7 in [("Entradas discretas (sensores, función 02)", "entradas", "%IX100.", "MB_CLIENT MB_MODE 0, 1xxxx"),
                                     ("Bobinas (actuadores, función 05/15)", "bobinas", "%QX100.", "MB_MODE 1, 0xxxx"),
                                     ("Registros de entrada (medidas, función 04)", "reg_entrada", "%IW100", "MB_MODE 0, 3xxxx"),
                                     ("Registros de retención (consignas, función 06/16)", "reg_retencion", "%QW100", "MB_MODE 1, 4xxxx")]:
        filas.append(f"\n{t}:")
        for i, n in enumerate(m[k]):
            op = f"{pref_op}{i}" if pref_op.endswith(".") else f"{pref_op}+{i}"
            filas.append(f"  {i:>2}  {n:<26} OpenPLC {op}")
    return "\n".join(filas)


if __name__ == "__main__":
    import sys
    nombre = sys.argv[1] if len(sys.argv) > 1 else "cinta"
    puerto = int(sys.argv[2]) if len(sys.argv) > 2 else 5020
    print(mapa_texto(nombre)); print(f"\nPlanta «{nombre}» escuchando Modbus TCP en el puerto {puerto} (Ctrl-C para parar).")
    asyncio.run(servir(nombre, puerto))
