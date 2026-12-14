"""f7_percepcion.py — F7: calibra, percibe con UNA cámara RGB en varias configuraciones, mide el error contra la verdad y prueba el brazo con lo percibido."""   # qué es

# Preparar las herramientas

import json                                                    # guardar resultados
import sys                                                     # rutas y argumentos
import time                                                    # tiempos
from pathlib import Path                                       # rutas

import numpy as np                                             # vectores
import cv2                                                     # dibujar sobre la imagen

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))   # deja importar «acg»
from acg.escena import Escena                                  # escena F3
from acg import camara_virtual as C, percepcion as P, brazo    # cámara virtual, percepción y brazo

SALIDA = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("evidencia")   # carpeta de evidencia
SALIDA.mkdir(parents=True, exist_ok=True)                      # la crea
COLOR = {"observada": (60, 220, 90), "estimada": (255, 220, 40), "recordada": (150, 150, 150), "imaginada": (190, 120, 255)}   # color por procedencia (RGB)


def mapa_de(escena):                                           # mapa de marcadores (especificado al pegarlos: no es percepción de objetos)
    m = escena.poses["mesa"]["pos"]                            # centro de la mesa (m)
    return {i: (m[0] + cx, m[1] + cy, m[2] + 0.001) for i, (cx, cy) in C.MAPA.items()}   # centros en el mundo (m)


def dibujar(img, cree, res, cal):                              # superpone la geometría creída sobre la foto, con su procedencia
    out = img.copy()                                           # copia
    R, t = res["pose"]["R_cw"], res["pose"]["t_cw"]            # pose estimada
    rv, _ = cv2.Rodrigues(R)                                   # a vector de rotación
    for m in cree.exportar()["mallas"]:                        # cada parche
        if m["objeto"] not in ("taza", "pelota", "mesa"):      # solo la mesa y sus objetos
            continue                                           # se salta
        for l in m["lineas"]:                                  # cada arista
            pts, _ = cv2.projectPoints(np.array(l["p"], float), rv, t, cal["K"], cal["dist"])   # a píxeles
            cv2.polylines(out, [pts.reshape(-1, 2).astype(np.int32)], False, COLOR[l["proc"]], 1, cv2.LINE_AA)   # dibuja
    for i, (txt, col) in enumerate(COLOR.items()):             # leyenda
        cv2.putText(out, txt, (10, 20 + 18 * i), cv2.FONT_HERSHEY_SIMPLEX, 0.5, col, 1, cv2.LINE_AA)   # texto
    return out                                                 # imagen anotada


if __name__ == "__main__":                                     # solo al correrlo directo
    t0 = time.time()                                           # reloj
    real = Escena()                                            # mundo verdadero (solo lo ve el simulador)
    cam = C.CamaraVirtual(real)                                # cámara en la cabeza de la máquina
    cal = P.calibrar(cam.fotos_calibracion(30))                # calibración con el ajedrez (30 fotos, como con una webcam)
    V = cam.verdad()                                           # verdad (solo para evaluar)
    info = {"calibracion": {"vistas": cal["vistas"], "rms_px": round(cal["rms_px"], 3), "K": cal["K"].round(2).tolist(), "K_real": np.round(V["K"], 2).tolist(),   # calibración
                            "dist": cal["dist"].ravel().round(4).tolist()}, "casos": []}   # distorsión
    rng = np.random.default_rng(7)                             # configuraciones repetibles
    for caso in range(6):                                      # 6 configuraciones distintas
        real = Escena()                                        # mundo nuevo
        if caso:                                               # el primero es el de la Biblia; los demás al azar
            real.mover_objeto("taza", 2.5 + rng.uniform(-0.35, 0.25), 2.5 + rng.uniform(-0.2, 0.2))   # taza en otro lugar de la mesa
            real.mover_objeto("pelota", 2.5 + rng.uniform(-0.3, 0.35), 2.5 + rng.uniform(-0.2, 0.2))  # pelota en otro lugar
            real.mover_maquina(1.5 + rng.uniform(-0.1, 0.25), 2.5 + rng.uniform(-0.3, 0.3))           # la máquina (y su cámara) en otro lugar
        if np.linalg.norm(real.poses["taza"]["pos"][:2] - real.poses["pelota"]["pos"][:2]) < 0.15:   # demasiado juntas (una tapa a la otra)
            real.mover_objeto("pelota", real.poses["pelota"]["pos"][0] + 0.2, real.poses["pelota"]["pos"][1])   # se separan
        cam = C.CamaraVirtual(real)                            # cámara (la calibración es la misma: misma cámara)
        img = cam.foto(semilla=caso)                           # foto con ruido de sensor
        z_mesa = real.poses["mesa"]["pos"][2]                  # altura de la mesa: del mapa de marcadores (especificado)
        res = P.percibir(img, cal, mapa_de(real), C.MARCA_M, z_mesa)   # percepción: entra solo la imagen
        V = cam.verdad()                                       # verdad para evaluar
        t, b = res["taza"], res["pelota"]                      # estimaciones
        fila = {"caso": caso, "marcadores": res["pose"]["marcadores"], "reproy_px": round(res["pose"]["reproy_px"], 3),   # pose de cámara
                "err_camara_mm": round(1000 * float(np.linalg.norm(res["pose"]["centro_w"] - V["cam_pos"])), 1)}   # error de pose
        if t:                                                  # taza vista
            fila.update(err_taza_mm=round(1000 * float(np.linalg.norm(np.array(t["centro_base"]) - V["taza_centro_base"])), 1),   # centro
                        err_R_mm=round(1000 * (t["R"] - V["taza_R"]), 1), err_alto_mm=round(1000 * (t["alto"] - V["taza_alto"]), 1) if t["alto"] else None)   # radio y alto
        if b:                                                  # pelota vista
            fila.update(err_pelota_mm=round(1000 * float(np.linalg.norm(np.array(b["centro"]) - V["pelota_centro"])), 1), err_Rp_mm=round(1000 * (b["R"] - V["pelota_R"]), 1))   # pelota
        cree = Escena(); cree.mover_maquina(*real.maquina[:2])  # creencia de la máquina (parte con la memoria por defecto)
        cree.seleccionar("taza", "taza_lado", 0.7, 60); cree.aplicar_percepcion(res)   # bloque y percepción
        r = brazo.aproximar(cree, escena_real=real)            # plan con lo percibido, física con lo verdadero
        fila.update(brazo_ok=r.get("ok"), holgura_real_mm=None if not r.get("ok") else round(1000 * r["holgura_real_m"], 1),   # contacto real
                    choques=None if not r.get("ok") else len(r["choques_dinamicos"]) + len(r["choques_cinematicos"]))   # choques
        real.seleccionar("taza", "taza_lado", 0.7, 60)         # línea base: el mismo plan con la taza VERDADERA (separa errores de percepción de los del planificador F4)
        rb = brazo.aproximar(real)                             # F4 con la verdad
        fila.update(base_ok=rb.get("ok"), base_holgura_mm=None if not rb.get("ok") else round(1000 * rb["holgura_m"], 1),   # holgura con la verdad
                    base_choques=None if not rb.get("ok") else len(rb["choques_dinamicos"]) + len(rb["choques_cinematicos"]))   # choques con la verdad
        info["casos"].append(fila); print(fila, flush=True)    # registro
        if caso == 0:                                          # imágenes del caso de la Biblia
            cv2.imwrite(str(SALIDA / "f7_camara.png"), cv2.cvtColor(img, cv2.COLOR_RGB2BGR))   # foto cruda
            cv2.imwrite(str(SALIDA / "f7_procedencia.png"), cv2.cvtColor(dibujar(img, cree, res, cal), cv2.COLOR_RGB2BGR))   # foto con la geometría creída
    claves = ["err_camara_mm", "err_taza_mm", "err_R_mm", "err_alto_mm", "err_pelota_mm", "err_Rp_mm", "holgura_real_mm"]   # resumen
    info["resumen_max_abs"] = {k: max(abs(c[k]) for c in info["casos"] if c.get(k) is not None) for k in claves}   # peor caso
    info["segundos"] = round(time.time() - t0, 1)              # tiempo
    info["nota"] = "Imágenes de una cámara virtual (MuJoCo) con ruido de sensor. La percepción recibe solo la imagen, la calibración y el mapa de marcadores; la verdad se usa solo para medir el error. Webcam real: pendiente de verificación local."   # alcance
    (SALIDA / "f7_percepcion.json").write_text(json.dumps(info, ensure_ascii=False, indent=1, default=str))   # guarda
    print(info["resumen_max_abs"])                             # resumen
