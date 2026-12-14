"""redes.py — Redes neuronales con PyTorch: perceptrón multicapa (MLP) y red convolucional (CNN), con retropropagación y curvas de aprendizaje."""   # qué es

# Preparar las herramientas

import time                                                    # medir tiempos

import numpy as np                                             # vectores


def torch_disponible():                                        # ¿está PyTorch instalado?
    try:                                                       # intenta
        import torch                                           # noqa: F401  # biblioteca de redes
        return True                                            # sí
    except ImportError:                                        # no
        return False                                           # no


# 1) Construir la red

def mlp(entradas, ocultas, salidas, activacion="relu"):        # capas totalmente conectadas: y = W₂·f(W₁·x + b₁) + b₂ …
    import torch.nn as nn                                      # capas de PyTorch
    f = {"relu": nn.ReLU, "tanh": nn.Tanh, "sigmoide": nn.Sigmoid}[activacion]   # función de activación (no lineal)
    capas, n = [], entradas                                    # lista de capas y ancho actual
    for h in ocultas:                                          # cada capa oculta
        capas += [nn.Linear(n, h), f()]; n = h                 # lineal + activación
    capas.append(nn.Linear(n, salidas))                        # capa de salida (puntajes)
    return nn.Sequential(*capas)                               # red completa


def cnn(canales, alto, ancho, salidas, filtros=(8, 16)):       # filtros que se deslizan por la imagen: bordes → formas → objetos
    import torch.nn as nn                                      # capas de PyTorch
    capas, c, h, w = [], canales, alto, ancho                  # lista y tamaño actual
    for f in filtros:                                          # cada bloque convolucional
        capas += [nn.Conv2d(c, f, 3, padding=1), nn.ReLU(), nn.MaxPool2d(2)]   # filtro 3×3, activación y reducción a la mitad
        c, h, w = f, h // 2, w // 2                            # nuevo tamaño
    capas += [nn.Flatten(), nn.Linear(c * h * w, salidas)]     # aplanar y clasificar
    return nn.Sequential(*capas)                               # red completa


def parametros(red):                                           # cuántos números ajustables tiene la red
    return int(sum(p.numel() for p in red.parameters()))       # suma


# 2) Entrenar: pérdida → retropropagación → paso del optimizador

def entrenar(red, X, y, Xv=None, yv=None, clasificacion=True, epocas=30, lote=64, lr=1e-3, semilla=0, l2=0.0):   # devuelve red e historia
    import torch                                               # PyTorch
    torch.manual_seed(semilla)                                 # repetible
    disp = "cuda" if torch.cuda.is_available() else "cpu"      # GPU si hay (cálculo en paralelo)
    red = red.to(disp)                                         # red al dispositivo
    tX = torch.tensor(X, dtype=torch.float32, device=disp)     # entradas
    ty = torch.tensor(y, dtype=torch.long if clasificacion else torch.float32, device=disp)   # etiquetas
    perdida = torch.nn.CrossEntropyLoss() if clasificacion else torch.nn.MSELoss()   # entropía cruzada o error cuadrático
    opt = torch.optim.Adam(red.parameters(), lr=lr, weight_decay=l2)   # optimizador Adam (descenso de gradiente con inercia adaptativa)
    hist = {"perdida": [], "val": [], "segundos": 0.0, "dispositivo": disp}   # historia
    t0 = time.time()                                           # reloj
    for _ in range(epocas):                                    # cada época
        red.train()                                            # modo entrenamiento
        orden = torch.randperm(len(tX), device=disp)           # mezcla
        total = 0.0                                            # pérdida acumulada
        for i in range(0, len(tX), lote):                      # mini-lotes
            j = orden[i:i + lote]                              # filas
            opt.zero_grad()                                    # borra gradientes anteriores
            salida = red(tX[j])                                # paso hacia adelante
            L = perdida(salida if clasificacion else salida.squeeze(-1), ty[j])   # pérdida del lote
            L.backward()                                       # retropropagación: gradiente de cada peso por la regla de la cadena
            opt.step()                                         # actualiza los pesos
            total += L.item() * len(j)                         # acumula (valor sin gradiente)
        hist["perdida"].append(total / len(tX))                # pérdida media de la época
        if Xv is not None:                                     # validación
            hist["val"].append(evaluar(red, Xv, yv, clasificacion))   # puntaje en datos no vistos
    hist["segundos"] = round(time.time() - t0, 2)              # tiempo total (s)
    return red, hist                                           # red entrenada e historia


def predecir(red, X, clasificacion=True):                      # salida de la red para X
    import torch                                               # PyTorch
    red.eval()                                                 # modo evaluación
    disp = next(red.parameters()).device                       # dónde está la red
    with torch.no_grad():                                      # sin gradientes (más rápido)
        out = red(torch.tensor(X, dtype=torch.float32, device=disp)).cpu().numpy()   # salida
    return out.argmax(axis=1) if clasificacion else out.squeeze(-1)   # clase o valor


def evaluar(red, X, y, clasificacion=True):                    # exactitud (clasificación) o −RMSE (regresión): mayor es mejor
    p = predecir(red, X, clasificacion)                        # predicción
    return float(np.mean(p == y)) if clasificacion else -float(np.sqrt(np.mean((p - y) ** 2)))   # puntaje


def gradientes_por_capa(red, X, y, clasificacion=True):        # tamaño del gradiente en cada capa (para ver si se desvanece o explota)
    import torch                                               # PyTorch
    red.train(); red.zero_grad()                               # limpia
    disp = next(red.parameters()).device                       # dispositivo
    salida = red(torch.tensor(X, dtype=torch.float32, device=disp))   # adelante
    obj = torch.tensor(y, dtype=torch.long if clasificacion else torch.float32, device=disp)   # etiquetas
    L = torch.nn.functional.cross_entropy(salida, obj) if clasificacion else torch.nn.functional.mse_loss(salida.squeeze(-1), obj)   # pérdida
    L.backward()                                               # gradientes
    return [round(float(m.weight.grad.norm()), 6) for m in red if hasattr(m, "weight") and m.weight.grad is not None]   # norma por capa
