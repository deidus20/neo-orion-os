"""elegir.py — Guía para escoger el algoritmo según el problema (resumen práctico del curso: tipo de datos, etiquetas, cantidad e interpretabilidad)."""   # qué es

# Reglas de elección (en orden: la primera que calza manda)

def recomendar(datos="tabla", etiquetas=True, salida="categoria", muestras=1000, explicable=False, secuencia=False):   # devuelve candidatos con su razón
    """datos: tabla | texto | imagen | audio | video | senal | robot. salida: categoria | numero | grupos | menos_columnas | generar | accion."""   # parámetros
    r = []                                                     # recomendaciones (algoritmo, razón)
    if salida == "generar":                                    # crear contenido nuevo
        r += [("transformer (siguiente token)", "texto y audio: se predice el siguiente token; el audio se comprime primero en tokens de audio"),   # lenguaje y voz
              ("difusión", "imágenes: se aprende a quitar ruido paso a paso, guiado por el texto"),   # imágenes
              ("ajuste fino con LoRA sobre un modelo local", "adaptar una IA ya entrenada sin reentrenarla entera")]   # adaptar
        return r                                               # listo
    if salida == "accion" or datos == "robot":                 # decidir qué hacer (control, robótica, androides)
        r += [("control clásico + red residual acotada", "la física y el PID hacen lo que saben; la red corrige lo que el modelo no explica (ACG F6)"),   # híbrido
              ("imitación (clonación + DAgger)", "aprende de un experto (persona o controlador) y corrige sus propios errores"),   # imitación
              ("aprendizaje por refuerzo (PPO/SAC) en simulación", "cuando no hay experto: prueba y error con recompensa, siempre en MuJoCo antes del hardware")]   # refuerzo
        return r                                               # listo
    if not etiquetas:                                          # sin respuestas conocidas → no supervisado
        if salida == "menos_columnas":                         # reducir dimensiones
            r.append(("PCA", "guarda la mayor varianza con menos columnas; úsalo antes de otro algoritmo o para graficar"))   # PCA
        else:                                                  # agrupar
            r += [("k-medias", "grupos compactos; hay que elegir k (mira la inercia)"), ("PCA + k-medias", "si hay muchas columnas")]   # clustering
        return r                                               # listo
    if datos in ("imagen", "video"):                           # imágenes o cuadros de video
        r += [("red convolucional (CNN)", "filtros que se deslizan: bordes → formas → objetos, con muchos menos pesos que una red densa"),   # CNN
              ("modelo pre-entrenado + ajuste fino (YOLO, etc.)", "con pocos datos propios, parte de una red que ya sabe ver")]   # transferencia
        if datos == "video":                                   # además el tiempo
            r.append(("CNN por cuadro + modelo de secuencia (transformer)", "el video es una secuencia de imágenes"))   # tiempo
        return r                                               # listo
    if datos == "texto":                                       # lenguaje
        r += [("TF-IDF + regresión logística", "línea base rápida y explicable para clasificar textos"),   # base
              ("embeddings + clasificador", "vectores que capturan significado; las palabras parecidas quedan cerca"),   # embeddings
              ("transformer (atención)", "entiende contexto largo; hoy se usa un LLM local y se adapta con LoRA o RAG")]   # transformer
        return r                                               # listo
    if datos == "audio":                                       # voz y sonido
        r += [("espectrograma + bosque o regresión logística", "pocas características (energía por banda) y explicable"),   # clásico
              ("espectrograma + CNN", "el espectrograma es una imagen de frecuencia contra tiempo"),   # CNN
              ("modelo de voz pre-entrenado (Whisper para entender, Piper u otro TTS para hablar)", "voz real necesita miles de horas: se parte de uno ya entrenado")]   # pre-entrenado
        return r                                               # listo
    if datos == "senal" and secuencia:                         # señales de planta en el tiempo
        r += [("ARX por mínimos cuadrados (regresión lineal)", "identifica la planta: y[k] = a·y[k−1] + b·u[k−1]; da la función de transferencia"),   # identificación
              ("red recurrente o transformer", "si la dinámica es muy no lineal y hay muchos datos")]   # secuencia
        return r                                               # listo
    if salida == "numero":                                     # regresión en tabla
        r.append(("regresión lineal", "primera opción: explicable (cada peso es una sensibilidad) y rápida"))   # base
        if not explicable:                                     # se acepta caja negra
            r += [("boosting por gradiente", "suele dar la mejor precisión en tablas; vigila el sobreajuste"), ("bosque aleatorio", "robusto, casi sin ajustar")]   # árboles
    else:                                                      # clasificación en tabla
        r.append(("regresión logística", "línea base explicable, entrega probabilidades"))   # base
        r.append(("árbol de decisión", "reglas sí/no que una persona puede leer; limita su profundidad"))   # explicable
        if not explicable:                                     # caja negra aceptada
            r += [("boosting por gradiente", "suele ganar en tablas"), ("bosque aleatorio", "estable y difícil de sobreajustar")]   # ensambles
        if muestras < 5000:                                    # pocos datos
            r.append(("k vecinos", "sin entrenamiento; funciona si las columnas están escaladas"))   # kNN
    if muestras > 50000 and not explicable:                    # muchísimos datos
        r.append(("red neuronal (MLP)", "con muchos datos aprende combinaciones que los árboles no ven"))   # red
    return r                                                   # lista
