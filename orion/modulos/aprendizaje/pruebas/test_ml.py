"""test_ml.py — Pruebas del módulo de aprendizaje: cálculos a mano de las lecciones, algoritmos, ciclo de educar y protecciones."""   # qué es

# Preparar las herramientas

import json                                                    # mensajes del servidor
import subprocess                                              # probar el servidor MCP
import sys                                                     # rutas
from pathlib import Path                                       # rutas

import numpy as np                                             # números
import pytest                                                  # pruebas

AQUI = Path(__file__).resolve().parents[1]                     # carpeta del módulo
sys.path.insert(0, str(AQUI))                                  # deja importar «ml»
from ml import algoritmos as A, curso, datos as D, dominios, elegir, maestros, metricas as M   # piezas


@pytest.fixture                                                # cada prueba con su propia carpeta de trabajo
def base(tmp_path, monkeypatch):                               # ~/Orion/ml de prueba
    from ml import registro                                    # registro
    monkeypatch.setattr(registro, "BASE", tmp_path)            # no toca la carpeta de Davis
    return tmp_path                                            # ruta


# Lecciones: los ejemplos a mano del curso se cumplen

def test_metricas_a_mano():                                    # L07 y L12
    assert abs(M.rmse([3, 5], [2, 7]) - np.sqrt(2.5)) < 1e-12  # ECM 2,5 → RMSE 1,58
    y = np.r_[np.ones(10), np.zeros(90)].astype(int)           # 10 fallas de 100
    p = np.r_[np.ones(6), np.zeros(4), np.ones(2), np.zeros(88)].astype(int)   # marca 8, acierta 6
    r = M.reporte(y, p, ["normal", "falla"])["por_clase"]["falla"]   # métricas de la falla
    assert (r["precision"], r["recall"], round(r["f1"], 2)) == (0.75, 0.6, 0.67)   # como en la lección
    assert M.reporte(y, np.zeros(100, int), ["normal", "falla"])["por_clase"]["falla"]["f1"] == 0   # «nunca falla»: 90 % de exactitud y F1 = 0


def test_limpiar():                                            # L04: la coma corrida se va
    c = D.Conjunto(np.array([[10.0], [11], [12], [13], [14], [12], [260]]), np.zeros(7))   # un 260 A
    limpio, quitadas = D.limpiar(c)                            # Tukey k = 3
    assert quitadas == 1 and limpio.X.max() == 14              # se fue solo el 260


def test_one_hot_y_tfidf():                                    # L05 y L21
    assert D.one_hot([0, 2], 3).tolist() == [[1, 0, 0], [0, 0, 1]]   # R y T
    v = D.TfIdf().ajustar(["motor no parte", "motor vibra", "split gotea"])   # vocabulario
    a, b, c = v.transformar(["motor no parte", "motor vibra", "split gotea"])   # vectores
    assert a @ b > 0 and a @ c == 0                            # comparten «motor»; nada con «split»


def test_descenso_a_mano_y_regresion():                        # L08 y L06
    w = 0.0                                                    # parte de cero
    for _ in range(2):                                         # dos pasos
        w -= 0.1 * 2 * (w - 3)                                 # w ← w − η·2(w − 3)
    assert abs(w - 1.08) < 1e-12                               # 0,6 → 1,08
    rng = np.random.default_rng(0); X = rng.normal(size=(200, 2)); y = X @ [2, -1] + 3   # datos exactos
    for metodo in ("normal", "gd"):                            # ecuación normal y descenso
        m = A.RegresionLineal(metodo, lr=0.1, epocas=300).ajustar(X, y)   # entrena
        assert np.allclose(m.w, [2, -1], atol=1e-3) and abs(m.b - 3) < 1e-3   # encuentra los pesos


def test_clasificadores_y_no_supervisado():                    # L11–L17
    rng = np.random.default_rng(1); X = rng.normal(size=(400, 2)); y = (X[:, 0] * X[:, 1] > 0).astype(int)   # XOR: no lineal
    lin = np.mean(A.RegresionLogistica().ajustar(X, y).predecir(X) == y)   # una recta no puede
    arb = np.mean(A.Arbol(4).ajustar(X, y).predecir(X) == y)   # un árbol sí
    assert lin < 0.7 and arb > 0.9                             # la diferencia que enseña el curso
    assert np.mean(A.Bosque(20, 6).ajustar(X, y).predecir(X) == y) > 0.9   # bosque
    assert np.mean(A.Boosting(60, 3, 0.2, regresion=False).ajustar(X, y).predecir(X) == y) > 0.9   # boosting
    assert np.mean(A.KVecinos(5).ajustar(X, y).predecir(X) == y) > 0.9   # vecinos
    km = A.KMedias(2).ajustar(np.array([[1.0], [2], [9], [10]]))   # ejemplo a mano de L17
    assert sorted(km.C[:, 0].tolist()) == [1.5, 9.5]           # centros 1,5 y 9,5
    pca = A.PCA(1).ajustar(np.c_[np.arange(10.0), 2 * np.arange(10.0)])   # puntos sobre una recta
    assert pca.varianza_explicada[0] > 0.999                   # 1 componente basta


def test_diagnostico():                                        # L15
    assert M.diagnostico(1.0, 0.78).startswith("sobreajuste")  # árbol que memoriza
    assert M.diagnostico(0.6, 0.6).startswith("subajuste")     # demasiado simple
    assert M.diagnostico(0.93, 0.92).startswith("equilibrado") # bien


def test_elegir():                                             # guía de elección
    assert elegir.recomendar("imagen")[0][0].startswith("red convolucional")   # imágenes → CNN
    assert elegir.recomendar("tabla", etiquetas=False)[0][0] == "k-medias"     # sin etiquetas → agrupar
    assert "ARX" in elegir.recomendar("senal", secuencia=True)[0][0]   # señales → identificación
    assert "residual" in elegir.recomendar("robot")[0][0]      # robots → control + red residual


def test_curso_completo():                                     # 26 lecciones con todos sus campos
    assert len(curso.LECCIONES) == 26 and len({l["id"] for l in curso.LECCIONES}) == 26   # sin repetir
    for l in curso.LECCIONES:                                  # cada una
        assert all(l[k] for k in ("titulo", "idea", "formulas", "pasos", "ejemplo", "errores", "verificacion"))   # completa
    assert curso.buscar("tasa de aprendizaje gradiente")["id"] == "L08"   # búsqueda


# Maestros y ciclo de educar

def test_salida_de_ia_no_confiable():                          # JSON con basura alrededor y campos validados
    assert maestros.extraer_json('Claro:\n```json\n{"a": 1}\n```') == {"a": 1}   # saca el bloque
    with pytest.raises(ValueError):                            # falta un campo
        maestros.validar({"titulo": "x"}, {"titulo": str, "idea": str})   # rechazado
    assert "reglas" in maestros.disponibles()                  # siempre hay un maestro sin IA


class MaestroFalso(maestros.Maestro):                          # IA simulada para probar el consenso (no es una IA real)
    def __init__(self, nombre, acuerdo=True):                  # nombre y opinión fija
        self.nombre, self.acuerdo = nombre, acuerdo            # guarda

    def texto(self, instruccion, sistema=""):                  # responde siempre lo mismo
        return json.dumps({"acuerdo": self.acuerdo, "observaciones": "ok" if self.acuerdo else "error de unidades"})   # revisión


def test_ciclo_educar(base):                                   # lección → revisión → consenso → humano
    from ml import educar as E                                 # ciclo
    L = E.ensenar_leccion("control", "descenso de gradiente")  # la escribe «reglas»
    assert L["estado"] == "sin_validar"                        # nada entra validado
    assert E.revisar("control", L["id"], ["reglas"])["estado"] == "sin_validar"   # «reglas» no cuenta como IA
    x = E.revisar("control", L["id"], [MaestroFalso("ia1"), MaestroFalso("ia2")])   # dos IAs de acuerdo
    assert x["estado"] == "consenso"                           # sube a consenso, no a validada
    L2 = E.ensenar_leccion("control", "pid")                   # otra lección
    assert E.revisar("control", L2["id"], [MaestroFalso("ia1"), MaestroFalso("ia2", False)])["estado"] == "sin_validar"   # una objeción la frena
    assert E.decidir("control", L["id"], True, "Davis")["estado"] == "validada"   # solo una persona valida
    assert E.especialista("control")["lecciones"] == 1         # el especialista usa solo lo validado
    with pytest.raises(ValueError):                            # dominio inventado
        E.leer("astrologia")                                   # rechazado


def test_ejemplos_y_destilar(base):                            # ejemplos inventados o repetidos se descartan; el alumno avisa si no hay prueba humana
    from ml import educar as E                                 # ciclo
    pl = {"preventiva": ["limpiar filtros", "revisar bornes", "medir aislación"], "correctiva": ["no parte el motor", "salta el disyuntor", "gotea el split"]}   # frases
    assert E.generar_ejemplos("ingenieria", "orden", ["preventiva", "correctiva"], plantillas=pl)["agregados"] == 6   # seis nuevos
    assert E.generar_ejemplos("ingenieria", "orden", ["preventiva", "correctiva"], plantillas=pl)["descartados"] == 6   # repetidos
    assert E.generar_ejemplos("ingenieria", "orden", ["preventiva"], plantillas=pl)["descartados"] == 6   # etiqueta no pedida
    d = E.destilar("ingenieria", "orden")                      # alumno
    assert "aviso" in d["metricas"]                            # sin prueba humana lo dice
    assert E.clasificar(d["modelo"], ["no parte el motor"])[0]["etiqueta"] == "correctiva"   # funciona


def test_medicina_lleva_avisos(base):                          # reglas de seguridad del área
    from ml import educar as E                                 # ciclo
    r = E.consultar("medicina", "qué es la presión arterial")  # consulta
    assert any("no diagnóstico" in a for a in r["avisos"])     # siempre con el aviso
    assert "medicina" in dominios.DOMINIOS                     # existe el área


def test_servidor_mcp(base, tmp_path):                         # el servidor responde por stdio
    msgs = [{"jsonrpc": "2.0", "id": 1, "method": "initialize"}, {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},   # saludo y lista
            {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "ml_curso", "arguments": {"tema": "f1 precision recall"}}}]   # una lección
    r = subprocess.run([sys.executable, str(AQUI / "servidor.py")], input="\n".join(json.dumps(m) for m in msgs), capture_output=True, text=True,   # corre
                       env={"ORION_ML": str(tmp_path), "PATH": "/usr/bin:/bin"}, timeout=60)   # carpeta de prueba
    salidas = [json.loads(l) for l in r.stdout.splitlines()]   # respuestas
    assert len(salidas[1]["result"]["tools"]) == 9             # nueve herramientas
    assert json.loads(salidas[2]["result"]["content"][0]["text"])["id"] == "L12"   # lección de F1
