"""curso.py — Lecciones base del módulo, desglosadas del video «Machine Learning Explained in 27 Minutes» (Codist, 25-11-2026), escritas en español con fórmula, ejemplo a mano y experimento que la comprueba."""   # qué es

# Lecciones (procedencia: resumen propio del video; cada una se verifica con un experimento de ejemplos/)

FUENTE = "Codist, «Machine Learning Explained in 27 Minutes», YouTube w073xC1JBos (25-11-2026). Desglose propio en español."   # cita

LECCIONES = [                                                  # lista ordenada como el video
    {"id": "L01", "minuto": "00:00", "titulo": "Qué es aprender de datos", "palabras": "machine learning aprender ejemplos reglas definicion",   # identificación
     "idea": "En vez de escribir a mano una regla para cada caso, se le dan ejemplos al computador y él ajusta una función que generaliza a casos nuevos.",   # idea
     "formulas": ["ŷ = f(x; θ): la salida predicha depende de la entrada x y de parámetros θ que se aprenden"],   # fórmulas
     "pasos": ["Reunir ejemplos (x, y)", "Elegir una familia de funciones f", "Ajustar θ para que ŷ se parezca a y", "Probar con ejemplos que no vio"],   # pasos
     "ejemplo": "Reglas a mano para detectar correo basura fallan con trucos nuevos; con 10 000 correos etiquetados el modelo aprende qué palabras pesan.",   # ejemplo
     "errores": ["Creer que el modelo «entiende»: solo encontró una función que calza con los datos"], "verificacion": "ejemplos/02_clasificacion.py"},   # errores y prueba
    {"id": "L02", "minuto": "00:49", "titulo": "IA, Machine Learning y Deep Learning", "palabras": "inteligencia artificial deep learning aprendizaje profundo subconjunto",   # identificación
     "idea": "IA es todo lo que parece inteligente (incluye reglas escritas). ML es la parte que aprende de datos. Deep Learning es la parte de ML que usa redes neuronales grandes y necesita muchos datos.",   # idea
     "formulas": ["Deep Learning ⊂ ML ⊂ IA"], "pasos": ["Si unas reglas o una fórmula bastan, no hace falta ML", "Con pocos datos, ML clásico; con muchísimos, Deep Learning"],   # pasos
     "ejemplo": "Un PID es IA en sentido amplio pero no aprende; su ganancia ajustada con datos sí es ML.", "errores": ["Usar una red profunda con 200 datos"], "verificacion": "ejemplos/04_redes.py"},   # resto
    {"id": "L03", "minuto": "01:37", "titulo": "Conjunto de datos: muestras y características", "palabras": "dataset muestras filas caracteristicas columnas features etiqueta",   # identificación
     "idea": "Cada fila es una muestra y cada columna una característica medible que ayuda a predecir. La columna que se quiere predecir es la etiqueta.",   # idea
     "formulas": ["X ∈ ℝ^(n×d): n muestras, d características", "y ∈ ℝ^n: etiquetas"], "pasos": ["Anotar la unidad de cada columna", "Quitar columnas que no se conocerán al momento de predecir"],   # pasos
     "ejemplo": "Motor: corriente (A), temperatura (°C), vibración (mm/s) → etiqueta «falla / normal». n = 1000, d = 3.", "errores": ["Usar como característica algo que sale del futuro (fuga de datos)"], "verificacion": "ejemplos/02_clasificacion.py"},   # resto
    {"id": "L04", "minuto": "02:06", "titulo": "Limpieza de datos", "palabras": "limpieza datos sucios atipicos outliers errores",   # identificación
     "idea": "Los datos reales traen errores, vacíos y valores imposibles. Se corrigen o se quitan antes de entrenar, porque el modelo aprende también la basura.",   # idea
     "formulas": ["Regla de Tukey: atípico si x < Q1 − k·IQR o x > Q3 + k·IQR, con IQR = Q3 − Q1"], "pasos": ["Buscar vacíos (NaN)", "Buscar valores fuera de rango físico", "Decidir: corregir, quitar o marcar"],   # pasos
     "ejemplo": "Q1 = 10 A, Q3 = 14 A → IQR = 4 A; con k = 3 la valla alta es 14 + 12 = 26 A: un 260 A (coma corrida) se quita.", "errores": ["Quitar atípicos que eran justamente las fallas que se quería detectar"], "verificacion": "pruebas/test_ml.py::test_limpiar"},   # resto
    {"id": "L05", "minuto": "02:33", "titulo": "Todo se pasa a números", "palabras": "representacion numerica pixeles rgb one hot codificacion texto",   # identificación
     "idea": "El computador solo opera números: una imagen es una grilla de píxeles con valores RGB, una categoría es un vector one-hot y un texto se parte en tokens.",   # idea
     "formulas": ["one-hot(k) = vector de ceros con un 1 en la posición k", "píxel normalizado = valor/255"], "pasos": ["Elegir la representación según el tipo de dato", "Escalar las columnas: z = (x − μ)/σ"],   # pasos
     "ejemplo": "Fases R, S, T → R = [1,0,0], S = [0,1,0], T = [0,0,1]. Si se usara R = 1, S = 2, T = 3, el modelo creería que T «es mayor» que R.", "errores": ["Numerar categorías como si tuvieran orden"], "verificacion": "pruebas/test_ml.py::test_one_hot_y_tfidf"},   # resto
    {"id": "L06", "minuto": "02:57", "titulo": "Modelo y regresión lineal", "palabras": "modelo funcion parametros pesos sesgo regresion lineal",   # identificación
     "idea": "Un modelo es una función con perillas (parámetros). En la regresión lineal la salida es una suma ponderada de las entradas más un sesgo.",   # idea
     "formulas": ["ŷ = w₁x₁ + w₂x₂ + … + b = w·x + b"], "pasos": ["Empezar siempre con este modelo como línea base", "Leer cada peso como una sensibilidad (unidad de y por unidad de x)"],   # pasos
     "ejemplo": "Consumo (kW) = 0,8·(personas) + 0,05·(°C sobre 24) + 1,2. Con 3 personas y 30 °C: 2,4 + 0,3 + 1,2 = 3,9 kW.", "errores": ["Olvidar el sesgo b"], "verificacion": "ejemplos/01_regresion_descenso.py"},   # resto
    {"id": "L07", "minuto": "03:41", "titulo": "Función de pérdida", "palabras": "perdida loss error cuadratico medio mse costo",   # identificación
     "idea": "La pérdida mide qué tan lejos están las predicciones de los valores reales. Entrenar es bajar ese número.",   # idea
     "formulas": ["ECM = (1/n)·Σ(yᵢ − ŷᵢ)²", "RMSE = √ECM (mismas unidades que y)"], "pasos": ["Regresión: ECM", "Clasificación: entropía cruzada"],   # pasos
     "ejemplo": "y = [3, 5], ŷ = [2, 7] → errores −1 y 2 → ECM = (1 + 4)/2 = 2,5 → RMSE = 1,58.", "errores": ["Comparar RMSE de variables con unidades distintas"], "verificacion": "pruebas/test_ml.py::test_metricas_a_mano"},   # resto
    {"id": "L08", "minuto": "05:54", "titulo": "Descenso de gradiente", "palabras": "descenso gradiente derivada tasa aprendizaje learning rate",   # identificación
     "idea": "El gradiente dice hacia dónde sube la pérdida; se mueve cada parámetro un poco en sentido contrario y se repite.",   # idea
     "formulas": ["θ ← θ − η·∂L/∂θ (η = tasa de aprendizaje)", "Para ECM: ∂L/∂w = (2/n)·Xᵀ(ŷ − y)"], "pasos": ["Partir de θ = 0", "Calcular el gradiente", "Dar un paso η", "Repetir hasta que la pérdida no baje"],   # pasos
     "ejemplo": "L(w) = (w − 3)²: ∂L/∂w = 2(w − 3). Con w = 0 y η = 0,1: w = 0 − 0,1·(−6) = 0,6; después 1,08; 1,46… → 3.", "errores": ["η muy grande: la pérdida oscila o explota", "η muy chico: no llega nunca"], "verificacion": "ejemplos/01_regresion_descenso.py"},   # resto
    {"id": "L09", "minuto": "06:36", "titulo": "Mínimos locales y descenso estocástico (SGD)", "palabras": "minimo local estocastico sgd mini lote batch",   # identificación
     "idea": "En vez de calcular el gradiente con todos los datos, se usa un mini-lote al azar: cada paso es más barato y el ruido ayuda a salir de mínimos locales.",   # idea
     "formulas": ["gradiente aproximado con un lote B: (1/|B|)·Σ_{i∈B} ∇Lᵢ"], "pasos": ["Mezclar los datos en cada época", "Lotes de 32 a 512"],   # pasos
     "ejemplo": "Con 60 000 muestras y lotes de 64 hay ~938 pasos por época en vez de 1.", "errores": ["No mezclar: el modelo aprende el orden"], "verificacion": "ejemplos/01_regresion_descenso.py"},   # resto
    {"id": "L10", "minuto": "07:44", "titulo": "Supervisado y no supervisado", "palabras": "supervisado no supervisado etiquetas clasificacion regresion",   # identificación
     "idea": "Supervisado: hay respuestas conocidas (etiquetas). No supervisado: no las hay y se buscan estructuras, como grupos.",   # idea
     "formulas": ["Supervisado: aprender f con pares (x, y)", "No supervisado: solo x"], "pasos": ["Salida número → regresión", "Salida categoría → clasificación", "Sin salida → agrupar o reducir"],   # pasos
     "ejemplo": "Predecir kWh mañana (regresión); decir si un motor falla (clasificación); agrupar perfiles de consumo sin etiqueta (k-medias).", "errores": ["Llamar «supervisado» a algo etiquetado por otra IA sin revisión"], "verificacion": "ejemplos/03_no_supervisado.py"},   # resto
    {"id": "L11", "minuto": "07:44", "titulo": "Regresión logística y entropía cruzada", "palabras": "logistica sigmoide softmax probabilidad entropia cruzada",   # identificación
     "idea": "La salida lineal se aplasta entre 0 y 1 para leerla como probabilidad; se entrena con entropía cruzada, que castiga fuerte estar seguro y equivocado.",   # idea
     "formulas": ["σ(z) = 1/(1 + e^(−z))", "L = −(1/n)·Σ ln p(clase correcta)"], "pasos": ["Calcular z = w·x + b", "p = σ(z)", "Clase 1 si p > 0,5 (o el umbral que convenga)"],   # pasos
     "ejemplo": "z = 2 → σ = 0,88. Si era la clase correcta, pérdida = −ln 0,88 = 0,13; si no, −ln 0,12 = 2,1.", "errores": ["Usar 0,5 de umbral cuando perder una falla es grave"], "verificacion": "ejemplos/02_clasificacion.py"},   # resto
    {"id": "L12", "minuto": "07:44", "titulo": "Precisión, exhaustividad (recall) y F1", "palabras": "precision recall exhaustividad f1 desbalance metricas",   # identificación
     "idea": "Precisión: de lo que marqué como positivo, cuánto lo era. Recall: de lo positivo, cuánto encontré. F1 las combina y sirve cuando las clases están desbalanceadas.",   # idea
     "formulas": ["P = VP/(VP + FP)", "R = VP/(VP + FN)", "F1 = 2PR/(P + R)"], "pasos": ["Mirar la matriz de confusión", "Elegir qué error es más caro"],   # pasos
     "ejemplo": "100 motores, 10 fallan. El modelo marca 8, de los cuales 6 fallan: P = 6/8 = 0,75, R = 6/10 = 0,6, F1 = 0,67. Decir «nunca falla» da 90 % de exactitud y F1 = 0.", "errores": ["Reportar solo exactitud con clases desbalanceadas"], "verificacion": "pruebas/test_ml.py::test_metricas_a_mano"},   # resto
    {"id": "L13", "minuto": "10:02", "titulo": "k vecinos más cercanos", "palabras": "knn vecinos cercanos distancia",   # identificación
     "idea": "Para un caso nuevo se buscan los k ejemplos más parecidos y se vota. No tiene entrenamiento: guarda los datos.",   # idea
     "formulas": ["d(a, b) = √Σ(aⱼ − bⱼ)²", "clase = la más repetida entre los k vecinos"], "pasos": ["Escalar las columnas (si no, manda la de unidades grandes)", "Probar varios k"],   # pasos
     "ejemplo": "k = 3: vecinos «falla, normal, falla» → falla.", "errores": ["Lento con millones de datos", "Sin escalar"], "verificacion": "ejemplos/02_clasificacion.py"},   # resto
    {"id": "L14", "minuto": "10:02", "titulo": "Árboles de decisión", "palabras": "arbol decision gini corte preguntas",   # identificación
     "idea": "Preguntas de sí o no que parten los datos en grupos cada vez más puros. Se lee como un manual de diagnóstico.",   # idea
     "formulas": ["Gini = 1 − Σ pₖ²", "se elige el corte que más baja el Gini ponderado"], "pasos": ["Limitar la profundidad", "Exigir un mínimo de muestras por hoja"],   # pasos
     "ejemplo": "Grupo con 5 fallas y 5 normales: Gini = 1 − 0,25 − 0,25 = 0,5. Si un corte deja 5|0 y 0|5, ambos Gini = 0.", "errores": ["Árbol sin límite: memoriza (sobreajuste)"], "verificacion": "ejemplos/02_clasificacion.py"},   # resto
    {"id": "L15", "minuto": "10:23", "titulo": "Sobreajuste y subajuste", "palabras": "sobreajuste overfitting subajuste underfitting generalizar validacion",   # identificación
     "idea": "Sobreajuste: memoriza el entrenamiento y falla con datos nuevos. Subajuste: es tan simple que falla en ambos. Se detecta comparando entrenamiento con validación.",   # idea
     "formulas": ["brecha = puntaje_entrenamiento − puntaje_validación"], "pasos": ["Separar validación desde el inicio", "Si la brecha crece: simplificar, regularizar o más datos", "Si ambos son malos: modelo más capaz o mejores características"],   # pasos
     "ejemplo": "Árbol de profundidad 20: 100 % en entrenamiento y 78 % en validación → sobreajuste.", "errores": ["Ajustar hiperparámetros mirando la prueba final"], "verificacion": "ejemplos/02_clasificacion.py"},   # resto
    {"id": "L16", "minuto": "11:35", "titulo": "Ensambles: bosque aleatorio y boosting", "palabras": "bosque aleatorio random forest boosting gradiente ensamble",   # identificación
     "idea": "Bosque: muchos árboles distintos en paralelo votan, y el error de uno se compensa con otro. Boosting: árboles en serie, cada uno corrige lo que el anterior hizo mal.",   # idea
     "formulas": ["Bosque: ŷ = voto de T árboles con muestras y columnas al azar", "Boosting: F_m(x) = F_(m−1)(x) + η·h_m(x), h_m aprende el residuo"], "pasos": ["Bosque casi no se ajusta", "Boosting: tasa η chica y vigilar el sobreajuste"],   # pasos
     "ejemplo": "Si F₀ = 10 y el valor real es 13, el primer árbol aprende +3; con η = 0,1 la predicción pasa a 10,3.", "errores": ["Boosting con η grande y muchos árboles"], "verificacion": "ejemplos/02_clasificacion.py"},   # resto
    {"id": "L17", "minuto": "11:58", "titulo": "Agrupar (k-medias) y reducir dimensiones (PCA)", "palabras": "kmedias kmeans clustering pca componentes principales dimension",   # identificación
     "idea": "k-medias reparte los puntos en k grupos alrededor de centros. PCA busca las pocas direcciones que guardan casi toda la variación.",   # idea
     "formulas": ["k-medias: minimizar Σ‖xᵢ − c_grupo(i)‖²", "PCA: ejes = vectores singulares de X centrada; varianza explicada = sᵢ²/Σs²"], "pasos": ["Asignar cada punto al centro más cercano", "Mover cada centro al promedio de su grupo", "Repetir hasta que no cambie"],   # pasos
     "ejemplo": "Puntos 1, 2, 9, 10 con k = 2, centros 1 y 10 → grupos {1, 2} y {9, 10} → centros 1,5 y 9,5 → ya no cambia.", "errores": ["Elegir k sin mirar la inercia"], "verificacion": "ejemplos/03_no_supervisado.py"},   # resto
    {"id": "L18", "minuto": "13:06", "titulo": "Redes neuronales y activación", "palabras": "red neuronal neurona activacion relu capa oculta aproximacion universal",   # identificación
     "idea": "Cada neurona suma entradas con pesos y aplica una función no lineal (como ReLU). Apilando capas, la red puede aproximar casi cualquier función.",   # idea
     "formulas": ["a = f(W·x + b)", "ReLU(z) = max(0, z)"], "pasos": ["Sin activación no lineal, muchas capas equivalen a una sola lineal"],   # pasos
     "ejemplo": "x = [1, −2], w = [0,5; 0,5], b = 0 → z = −0,5 → ReLU = 0 (la neurona no se activa).", "errores": ["Redes enormes con pocos datos"], "verificacion": "ejemplos/04_redes.py"},   # resto
    {"id": "L19", "minuto": "14:42", "titulo": "Retropropagación, gradientes que se desvanecen y GPU", "palabras": "retropropagacion backpropagation gradiente desvanece explota gpu normalizacion residual",   # identificación
     "idea": "La regla de la cadena calcula el gradiente de cada peso de atrás hacia adelante. En redes profundas los gradientes pueden achicarse o crecer sin control; se usan normalización, conexiones residuales y regularización. La GPU hace en paralelo las multiplicaciones de matrices.",   # idea
     "formulas": ["∂L/∂W₁ = ∂L/∂a₂ · ∂a₂/∂a₁ · ∂a₁/∂W₁"], "pasos": ["Medir la norma del gradiente por capa", "Si se desvanece con sigmoide, probar ReLU o conexiones residuales"],   # pasos
     "ejemplo": "La derivada de la sigmoide vale como máximo 0,25: con 10 capas, 0,25¹⁰ ≈ 1·10⁻⁶.", "errores": ["Culpar a los datos cuando el problema es la arquitectura"], "verificacion": "ejemplos/04_redes.py"},   # resto
    {"id": "L20", "minuto": "16:53", "titulo": "Redes convolucionales (CNN)", "palabras": "cnn convolucional filtro imagen vision bordes",   # identificación
     "idea": "Un filtro chico se desliza por la imagen buscando el mismo patrón en todas partes; las primeras capas ven bordes, las siguientes formas y las últimas objetos. Usa muchos menos pesos que una red densa.",   # idea
     "formulas": ["salida(i, j) = Σ filtro(m, n)·imagen(i + m, j + n)"], "pasos": ["Conv 3×3 → ReLU → reducir (pooling)", "Repetir y terminar en una capa densa"],   # pasos
     "ejemplo": "Imagen 16×16 a capa densa de 64: 16 384 pesos. Filtro 3×3 con 8 salidas: 72 pesos.", "errores": ["Pocas imágenes y ningún aumento de datos"], "verificacion": "ejemplos/04_redes.py"},   # resto
    {"id": "L21", "minuto": "17:44", "titulo": "Tokens, embeddings y redes recurrentes", "palabras": "token embedding vector significado rnn recurrente secuencia texto",   # identificación
     "idea": "El texto se corta en tokens y cada token se vuelve un vector (embedding) donde lo parecido queda cerca. Las redes recurrentes leen en orden pero olvidan el contexto lejano.",   # idea
     "formulas": ["similitud coseno = a·b/(‖a‖‖b‖)"], "pasos": ["Base rápida: TF-IDF", "Mejor: embeddings de un modelo local"],   # pasos
     "ejemplo": "«motor» y «máquina» quedan cerca; «motor» y «galleta», lejos.", "errores": ["Comparar textos por palabras exactas cuando importa el significado"], "verificacion": "ejemplos/07_lenguaje.py"},   # resto
    {"id": "L22", "minuto": "19:26", "titulo": "Atención y transformers", "palabras": "atencion attention transformer multi cabeza contexto",   # identificación
     "idea": "Cada token decide cuánto mirar a cada otro token del texto, así entiende el contexto completo. Varias cabezas de atención miran relaciones distintas a la vez.",   # idea
     "formulas": ["Atención(Q, K, V) = softmax(QKᵀ/√d)·V"], "pasos": ["Los LLM son transformers muy grandes"],   # pasos
     "ejemplo": "En «el motor del ventilador se quemó», «se quemó» atiende sobre todo a «motor».", "errores": ["Pensar que más contexto siempre ayuda: también cuesta memoria"], "verificacion": "ejemplos/07_lenguaje.py"},   # resto
    {"id": "L23", "minuto": "20:57", "titulo": "LLM: pre-entrenamiento, instrucciones, RLHF y razonamiento", "palabras": "llm preentrenamiento instruction tuning rlhf recompensa razonamiento cadena pensamiento",   # identificación
     "idea": "Primero se entrena prediciendo el siguiente token en muchísimo texto. Después se ajusta con ejemplos de conversación. Con RLHF, personas eligen la mejor de dos respuestas, un modelo de recompensa aprende ese gusto y el LLM se entrena para maximizarlo. Los modelos de razonamiento escriben pasos largos y se premian si la respuesta final es correcta.",   # idea
     "formulas": ["pre-entrenamiento: minimizar −ln p(siguiente token | anteriores)"], "pasos": ["En este módulo: el procedimiento de pensamiento de cada área es la «cadena de pasos» que se le exige al maestro"],   # pasos
     "ejemplo": "Respuesta A y B a «¿qué protección lleva un circuito de enchufes?»: la persona elige A; esa preferencia entrena la recompensa.", "errores": ["Creer que el LLM verifica lo que dice"], "verificacion": "ejemplos/08_educar.py"},   # resto
    {"id": "L24", "minuto": "24:50", "titulo": "Generar imágenes: GAN y difusión", "palabras": "gan difusion generar imagen ruido denoising",   # identificación
     "idea": "GAN: un generador inventa y un discriminador intenta descubrirlo. Difusión (lo actual): se ensucia una imagen con ruido hasta que es estática y la red aprende a limpiarla paso a paso, guiada por el texto.",   # idea
     "formulas": ["x_t = √ᾱ_t·x₀ + √(1 − ᾱ_t)·ε, la red aprende a predecir ε"], "pasos": ["Se usa un modelo pre-entrenado; entrenar uno desde cero exige muchísimas GPU"],   # pasos
     "ejemplo": "Con ᾱ = 0,5, la imagen ruidosa es 0,71·original + 0,71·ruido.", "errores": ["Usar imágenes o estilos de terceros sin derechos"], "verificacion": "(conceptual: no se entrena aquí)"},   # resto
    {"id": "L25", "minuto": "25:40", "titulo": "Audio y voz con tokens", "palabras": "audio voz tokens habla sintesis tts",   # identificación
     "idea": "El audio se comprime en una secuencia corta de tokens de audio; un transformer predice el siguiente token a partir del texto y un decodificador los vuelve sonido.",   # idea
     "formulas": ["1 s a 16 kHz = 16 000 muestras → ~50–75 tokens"], "pasos": ["Para clasificar sonidos basta un espectrograma", "Para hablar se parte de un TTS pre-entrenado"],   # pasos
     "ejemplo": "Zumbido de transformador: pico en 100 Hz (el doble de 50 Hz).", "errores": ["Clonar la voz de alguien sin permiso"], "verificacion": "ejemplos/05_audio.py"},   # resto
    {"id": "L26", "minuto": "26:22", "titulo": "Memoria, cuantización, LoRA, RAG y agentes", "palabras": "memoria cuantizacion lora rag vectorial agentes herramientas",   # identificación
     "idea": "Un modelo de 70 mil millones de parámetros ocupa ~140 GB en 16 bits. Cuantizar guarda los pesos con menos bits. LoRA congela el modelo y entrena unas matrices chicas agregadas. RAG busca documentos (como vectores) y se los da al modelo. Un agente decide qué herramienta usar.",   # idea
     "formulas": ["memoria ≈ parámetros × bytes por peso (16 bits = 2 B; 4 bits = 0,5 B)", "LoRA: W' = W + B·A, con B (d×r), A (r×d), r ≪ d"], "pasos": ["En este equipo: modelos cuantizados en Ollama", "Educar con RAG primero; LoRA cuando haya GPU y datos revisados"],   # pasos
     "ejemplo": "8 mil millones de parámetros en 4 bits ≈ 8·10⁹·0,5 B = 4 GB. LoRA con d = 4096 y r = 8: 2·4096·8 = 65 536 pesos en vez de 16,8 millones.", "errores": ["Ajustar con LoRA datos que nadie revisó"], "verificacion": "ejemplos/08_educar.py"},   # resto
]                                                              # fin de las lecciones


def buscar(tema):                                              # lección más parecida a un tema (por palabras en común)
    from .datos import tokens                                  # separar palabras
    q = set(tokens(tema))                                      # palabras del tema
    return max(LECCIONES, key=lambda l: len(q & set(tokens(l["palabras"] + " " + l["titulo"]))))   # la que comparte más palabras
