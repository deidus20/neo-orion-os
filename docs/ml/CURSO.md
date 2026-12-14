# Machine Learning en Neo Orión: curso base y módulo «aprendizaje»

**Fuente del curso:** Codist, *Machine Learning Explained in 27 Minutes*, YouTube `w073xC1JBos`, publicado el
25-11-2026. Desde la nube de Claude YouTube está bloqueado, así que el desglose se hizo a partir del resumen por
capítulos de videohighlight.com (generado por IA, con advertencia de posibles errores) y se reescribió en español
con fórmulas, ejemplos a mano y un experimento propio por lección. Cuando el complemento de transcripciones esté
activo, se contrasta cada lección con la transcripción completa (pendiente).

## Qué es el módulo

`orion/modulos/aprendizaje/` es la herramienta de Machine Learning de Neo Orión:

| Pieza | Archivo | Para qué |
|---|---|---|
| Datos | `ml/datos.py` | Conjunto (muestras × características), limpieza (Tukey), división estratificada, escalado, one-hot, TF-IDF, espectrograma, regresores ARX |
| Algoritmos | `ml/algoritmos.py` | Regresión lineal (ecuación normal, gradiente, SGD), logística (softmax), k vecinos, árbol (Gini), bosque, boosting, k-medias, PCA. Escritos a mano en NumPy para que se vea cada fórmula |
| Redes | `ml/redes.py` | MLP y CNN con PyTorch, retropropagación, gradiente por capa, GPU si hay |
| Métricas | `ml/metricas.py` | RMSE, MAE, R², precisión, recall, F1, matriz de confusión, diagnóstico de sobreajuste |
| Elegir | `ml/elegir.py` | Qué algoritmo usar según los datos (tabla, texto, imagen, audio, video, señal, robot) |
| Dominios | `ml/dominios.py` | Voz, audio, imagen, video, lenguaje, control, robótica, androides, ingeniería, medicina, ciencia: datos, algoritmos, métricas, **reglas de seguridad** y **procedimiento de pensamiento** |
| Maestros | `ml/maestros.py` | Las IAs que educan: Ollama local (`ollama:<modelo>`), claude, gemini, codex, opencode (con la cuenta de Davis) y «reglas» (no es IA) |
| Educar | `ml/educar.py` | Lecciones, ejemplos, revisión cruzada, aprobación humana, destilar a un modelo propio, especialista de Ollama, exportar para LoRA, consultar con RAG |
| Registro | `ml/registro.py` | Cada modelo con su tarjeta: datos (huella), métricas, procedencia, versión |
| MCP | `servidor.py` | 9 herramientas `ml_*` para cualquier IA del sistema |
| Consola | `orion-ml` | Lo mismo desde la terminal |

## Cómo se educa (el ciclo)

```
maestro (IA) ──► lección / ejemplos ──► sin_validar
                                         │ revisan ≥ 2 IAs distintas, ninguna en contra
                                         ▼
                                      consenso ──► Davis aprueba ──► validada ──► especialista Ollama / LoRA
                                         │                                  └──► prueba honesta del alumno destilado
                                         └──► Davis rechaza ──► rechazada (se guarda: también es conocimiento)
```

- **Nada que escriba una IA entra como verdad.** Sale como JSON, se valida su forma y queda «sin_validar».
- **Consenso** exige dos IAs reales distintas; «reglas» no cuenta y nadie se revisa a sí mismo.
- **Solo una persona valida.** El especialista de Ollama y los datos LoRA usan solo lo validado.
- **El alumno destilado** se prueba solo con ejemplos aprobados por una persona; si no hay, lo avisa.
- **Medicina:** apoyo educativo, nunca diagnóstico; cada respuesta lleva el aviso.

Ejemplo de uso desde la terminal:

```bash
orion-ml maestros                                    # Qué IAs hay en este equipo
orion-ml leccion control "sintonía PID por Ziegler-Nichols" ollama:qwen3:8b   # Una IA local escribe la lección
orion-ml revisar control L-control-001 ollama:gemma3:12b claude                # Otras dos la revisan
orion-ml aprobar control L-control-001               # Davis la valida
orion-ml especialista control qwen3:8b               # Receta del especialista
ollama create orion-control -f ~/Orion/ml/especialistas/control/Modelfile     # Se crea en Ollama
orion-ml consultar control "¿cómo sintonizo un PI para un estanque?" ollama:orion-control   # Se usa
```

## Resultados medidos (evidencia en `docs/ml/evidencia/`)

| Experimento | Qué muestra | Resultado |
|---|---|---|
| `01_regresion_descenso` | Consumo de una casa: ecuación normal frente a descenso de gradiente | Pesos 0,804 kW/persona y 0,056 kW/°C (reales 0,8 y 0,05). η = 0,01 no llega en 60 épocas; η = 0,1 llega en 25; η = 0,5 en 2; η = 1,05 **diverge**. SGD (lote 16) alcanza el óptimo en 30 épocas y el gradiente completo no |
| `02_clasificacion` | Fallas de motor (15 % de fallas) con 5 algoritmos | F1 en validación: logística 0,889 · bosque 0,886 · k vecinos 0,879 · boosting 0,856 · árbol 0,801. Árbol sin límite: 100 % en entrenamiento y 91,7 % en validación (**sobreajuste**). Bajar el umbral a 0,15 sube el recall de fallas de 0,76 a 0,91. Decir «nunca falla» da 85 % de exactitud |
| `03_no_supervisado` | 300 perfiles de carga de 24 h sin etiqueta | El codo de la inercia marca k = 3 y los grupos calzan 100 % con el tipo real. PCA: 2 componentes = 98,8 % de la variación |
| `04_redes` | Figuras de 16×16 | Logística 69,0 % · MLP 88,9 % (20 868 pesos) · **CNN 97,2 % (2 276 pesos)**. Con 8 capas sigmoide, el gradiente que llega a la 1ª capa es 3,8·10⁻⁷ del de la última; con ReLU, 8,3·10⁻³ |
| `05_audio` | Motor por sonido (normal, desbalance, rodamiento, zumbido de 100 Hz) | Energía por banda relativa: logística 89,3 %, bosque 86,9 %. Lo que más se confunde es «normal» |
| `06_control` | Identificar K·e^(−θs)/(τs+1) | ARX por mínimos cuadrados: K = 1,996 y τ = 4,965 s (reales 2 y 5). Regla del 63,2 %: K = 2,0 y τ = 5,1 s. Validación con otra entrada: RMSE 0,059 °C con ruido de sensor de 0,05 °C |
| `07_lenguaje` | 900 órdenes de trabajo (eléctrica, mecánica, climatización, sanitaria) | 100 %, **porque las órdenes son de plantilla**: con órdenes reales bajará. Clasifica bien frases nuevas («el aire acondicionado gotea» → climatización). Límite: TF-IDF no sabe que «aire acondicionado» ≈ «split» |
| `08_educar` | El ciclo completo con el maestro «reglas» | Lección sin_validar → revisión (reglas no cuenta) → validada por una decisión **marcada como demo**; alumno destilado con aviso de «sin prueba humana»; Modelfile y LoRA generados; memoria de los modelos del catálogo (8 B en 4 bits ≈ 4 GB) |

## Pendiente de verificación local (no se inventa)
- Correr el ciclo con maestros reales (Ollama y las IAs de Davis): aquí no hay Ollama ni sesiones iniciadas.
- `ollama create orion-<dominio>` con el Modelfile generado.
- LoRA con GPU (Unsloth o PEFT) sobre el JSONL exportado.
- Contrastar las lecciones con la transcripción completa del video cuando esté el complemento.

## Las 26 lecciones (en el orden del video)

### L01 · Qué es aprender de datos (min 00:00)

En vez de escribir a mano una regla para cada caso, se le dan ejemplos al computador y él ajusta una función que generaliza a casos nuevos.

**Fórmulas:** `ŷ = f(x; θ): la salida predicha depende de la entrada x y de parámetros θ que se aprenden`

**Pasos:**
1. Reunir ejemplos (x, y)
2. Elegir una familia de funciones f
3. Ajustar θ para que ŷ se parezca a y
4. Probar con ejemplos que no vio

**Ejemplo a mano:** Reglas a mano para detectar correo basura fallan con trucos nuevos; con 10 000 correos etiquetados el modelo aprende qué palabras pesan.

**Errores típicos:** Creer que el modelo «entiende»: solo encontró una función que calza con los datos

**Se comprueba en:** `ejemplos/02_clasificacion.py`

### L02 · IA, Machine Learning y Deep Learning (min 00:49)

IA es todo lo que parece inteligente (incluye reglas escritas). ML es la parte que aprende de datos. Deep Learning es la parte de ML que usa redes neuronales grandes y necesita muchos datos.

**Fórmulas:** `Deep Learning ⊂ ML ⊂ IA`

**Pasos:**
1. Si unas reglas o una fórmula bastan, no hace falta ML
2. Con pocos datos, ML clásico; con muchísimos, Deep Learning

**Ejemplo a mano:** Un PID es IA en sentido amplio pero no aprende; su ganancia ajustada con datos sí es ML.

**Errores típicos:** Usar una red profunda con 200 datos

**Se comprueba en:** `ejemplos/04_redes.py`

### L03 · Conjunto de datos: muestras y características (min 01:37)

Cada fila es una muestra y cada columna una característica medible que ayuda a predecir. La columna que se quiere predecir es la etiqueta.

**Fórmulas:** `X ∈ ℝ^(n×d): n muestras, d características` · `y ∈ ℝ^n: etiquetas`

**Pasos:**
1. Anotar la unidad de cada columna
2. Quitar columnas que no se conocerán al momento de predecir

**Ejemplo a mano:** Motor: corriente (A), temperatura (°C), vibración (mm/s) → etiqueta «falla / normal». n = 1000, d = 3.

**Errores típicos:** Usar como característica algo que sale del futuro (fuga de datos)

**Se comprueba en:** `ejemplos/02_clasificacion.py`

### L04 · Limpieza de datos (min 02:06)

Los datos reales traen errores, vacíos y valores imposibles. Se corrigen o se quitan antes de entrenar, porque el modelo aprende también la basura.

**Fórmulas:** `Regla de Tukey: atípico si x < Q1 − k·IQR o x > Q3 + k·IQR, con IQR = Q3 − Q1`

**Pasos:**
1. Buscar vacíos (NaN)
2. Buscar valores fuera de rango físico
3. Decidir: corregir, quitar o marcar

**Ejemplo a mano:** Q1 = 10 A, Q3 = 14 A → IQR = 4 A; con k = 3 la valla alta es 14 + 12 = 26 A: un 260 A (coma corrida) se quita.

**Errores típicos:** Quitar atípicos que eran justamente las fallas que se quería detectar

**Se comprueba en:** `pruebas/test_ml.py::test_limpiar`

### L05 · Todo se pasa a números (min 02:33)

El computador solo opera números: una imagen es una grilla de píxeles con valores RGB, una categoría es un vector one-hot y un texto se parte en tokens.

**Fórmulas:** `one-hot(k) = vector de ceros con un 1 en la posición k` · `píxel normalizado = valor/255`

**Pasos:**
1. Elegir la representación según el tipo de dato
2. Escalar las columnas: z = (x − μ)/σ

**Ejemplo a mano:** Fases R, S, T → R = [1,0,0], S = [0,1,0], T = [0,0,1]. Si se usara R = 1, S = 2, T = 3, el modelo creería que T «es mayor» que R.

**Errores típicos:** Numerar categorías como si tuvieran orden

**Se comprueba en:** `pruebas/test_ml.py::test_one_hot_y_tfidf`

### L06 · Modelo y regresión lineal (min 02:57)

Un modelo es una función con perillas (parámetros). En la regresión lineal la salida es una suma ponderada de las entradas más un sesgo.

**Fórmulas:** `ŷ = w₁x₁ + w₂x₂ + … + b = w·x + b`

**Pasos:**
1. Empezar siempre con este modelo como línea base
2. Leer cada peso como una sensibilidad (unidad de y por unidad de x)

**Ejemplo a mano:** Consumo (kW) = 0,8·(personas) + 0,05·(°C sobre 24) + 1,2. Con 3 personas y 30 °C: 2,4 + 0,3 + 1,2 = 3,9 kW.

**Errores típicos:** Olvidar el sesgo b

**Se comprueba en:** `ejemplos/01_regresion_descenso.py`

### L07 · Función de pérdida (min 03:41)

La pérdida mide qué tan lejos están las predicciones de los valores reales. Entrenar es bajar ese número.

**Fórmulas:** `ECM = (1/n)·Σ(yᵢ − ŷᵢ)²` · `RMSE = √ECM (mismas unidades que y)`

**Pasos:**
1. Regresión: ECM
2. Clasificación: entropía cruzada

**Ejemplo a mano:** y = [3, 5], ŷ = [2, 7] → errores −1 y 2 → ECM = (1 + 4)/2 = 2,5 → RMSE = 1,58.

**Errores típicos:** Comparar RMSE de variables con unidades distintas

**Se comprueba en:** `pruebas/test_ml.py::test_metricas_a_mano`

### L08 · Descenso de gradiente (min 05:54)

El gradiente dice hacia dónde sube la pérdida; se mueve cada parámetro un poco en sentido contrario y se repite.

**Fórmulas:** `θ ← θ − η·∂L/∂θ (η = tasa de aprendizaje)` · `Para ECM: ∂L/∂w = (2/n)·Xᵀ(ŷ − y)`

**Pasos:**
1. Partir de θ = 0
2. Calcular el gradiente
3. Dar un paso η
4. Repetir hasta que la pérdida no baje

**Ejemplo a mano:** L(w) = (w − 3)²: ∂L/∂w = 2(w − 3). Con w = 0 y η = 0,1: w = 0 − 0,1·(−6) = 0,6; después 1,08; 1,46… → 3.

**Errores típicos:** η muy grande: la pérdida oscila o explota; η muy chico: no llega nunca

**Se comprueba en:** `ejemplos/01_regresion_descenso.py`

### L09 · Mínimos locales y descenso estocástico (SGD) (min 06:36)

En vez de calcular el gradiente con todos los datos, se usa un mini-lote al azar: cada paso es más barato y el ruido ayuda a salir de mínimos locales.

**Fórmulas:** `gradiente aproximado con un lote B: (1/|B|)·Σ_{i∈B} ∇Lᵢ`

**Pasos:**
1. Mezclar los datos en cada época
2. Lotes de 32 a 512

**Ejemplo a mano:** Con 60 000 muestras y lotes de 64 hay ~938 pasos por época en vez de 1.

**Errores típicos:** No mezclar: el modelo aprende el orden

**Se comprueba en:** `ejemplos/01_regresion_descenso.py`

### L10 · Supervisado y no supervisado (min 07:44)

Supervisado: hay respuestas conocidas (etiquetas). No supervisado: no las hay y se buscan estructuras, como grupos.

**Fórmulas:** `Supervisado: aprender f con pares (x, y)` · `No supervisado: solo x`

**Pasos:**
1. Salida número → regresión
2. Salida categoría → clasificación
3. Sin salida → agrupar o reducir

**Ejemplo a mano:** Predecir kWh mañana (regresión); decir si un motor falla (clasificación); agrupar perfiles de consumo sin etiqueta (k-medias).

**Errores típicos:** Llamar «supervisado» a algo etiquetado por otra IA sin revisión

**Se comprueba en:** `ejemplos/03_no_supervisado.py`

### L11 · Regresión logística y entropía cruzada (min 07:44)

La salida lineal se aplasta entre 0 y 1 para leerla como probabilidad; se entrena con entropía cruzada, que castiga fuerte estar seguro y equivocado.

**Fórmulas:** `σ(z) = 1/(1 + e^(−z))` · `L = −(1/n)·Σ ln p(clase correcta)`

**Pasos:**
1. Calcular z = w·x + b
2. p = σ(z)
3. Clase 1 si p > 0,5 (o el umbral que convenga)

**Ejemplo a mano:** z = 2 → σ = 0,88. Si era la clase correcta, pérdida = −ln 0,88 = 0,13; si no, −ln 0,12 = 2,1.

**Errores típicos:** Usar 0,5 de umbral cuando perder una falla es grave

**Se comprueba en:** `ejemplos/02_clasificacion.py`

### L12 · Precisión, exhaustividad (recall) y F1 (min 07:44)

Precisión: de lo que marqué como positivo, cuánto lo era. Recall: de lo positivo, cuánto encontré. F1 las combina y sirve cuando las clases están desbalanceadas.

**Fórmulas:** `P = VP/(VP + FP)` · `R = VP/(VP + FN)` · `F1 = 2PR/(P + R)`

**Pasos:**
1. Mirar la matriz de confusión
2. Elegir qué error es más caro

**Ejemplo a mano:** 100 motores, 10 fallan. El modelo marca 8, de los cuales 6 fallan: P = 6/8 = 0,75, R = 6/10 = 0,6, F1 = 0,67. Decir «nunca falla» da 90 % de exactitud y F1 = 0.

**Errores típicos:** Reportar solo exactitud con clases desbalanceadas

**Se comprueba en:** `pruebas/test_ml.py::test_metricas_a_mano`

### L13 · k vecinos más cercanos (min 10:02)

Para un caso nuevo se buscan los k ejemplos más parecidos y se vota. No tiene entrenamiento: guarda los datos.

**Fórmulas:** `d(a, b) = √Σ(aⱼ − bⱼ)²` · `clase = la más repetida entre los k vecinos`

**Pasos:**
1. Escalar las columnas (si no, manda la de unidades grandes)
2. Probar varios k

**Ejemplo a mano:** k = 3: vecinos «falla, normal, falla» → falla.

**Errores típicos:** Lento con millones de datos; Sin escalar

**Se comprueba en:** `ejemplos/02_clasificacion.py`

### L14 · Árboles de decisión (min 10:02)

Preguntas de sí o no que parten los datos en grupos cada vez más puros. Se lee como un manual de diagnóstico.

**Fórmulas:** `Gini = 1 − Σ pₖ²` · `se elige el corte que más baja el Gini ponderado`

**Pasos:**
1. Limitar la profundidad
2. Exigir un mínimo de muestras por hoja

**Ejemplo a mano:** Grupo con 5 fallas y 5 normales: Gini = 1 − 0,25 − 0,25 = 0,5. Si un corte deja 5|0 y 0|5, ambos Gini = 0.

**Errores típicos:** Árbol sin límite: memoriza (sobreajuste)

**Se comprueba en:** `ejemplos/02_clasificacion.py`

### L15 · Sobreajuste y subajuste (min 10:23)

Sobreajuste: memoriza el entrenamiento y falla con datos nuevos. Subajuste: es tan simple que falla en ambos. Se detecta comparando entrenamiento con validación.

**Fórmulas:** `brecha = puntaje_entrenamiento − puntaje_validación`

**Pasos:**
1. Separar validación desde el inicio
2. Si la brecha crece: simplificar, regularizar o más datos
3. Si ambos son malos: modelo más capaz o mejores características

**Ejemplo a mano:** Árbol de profundidad 20: 100 % en entrenamiento y 78 % en validación → sobreajuste.

**Errores típicos:** Ajustar hiperparámetros mirando la prueba final

**Se comprueba en:** `ejemplos/02_clasificacion.py`

### L16 · Ensambles: bosque aleatorio y boosting (min 11:35)

Bosque: muchos árboles distintos en paralelo votan, y el error de uno se compensa con otro. Boosting: árboles en serie, cada uno corrige lo que el anterior hizo mal.

**Fórmulas:** `Bosque: ŷ = voto de T árboles con muestras y columnas al azar` · `Boosting: F_m(x) = F_(m−1)(x) + η·h_m(x), h_m aprende el residuo`

**Pasos:**
1. Bosque casi no se ajusta
2. Boosting: tasa η chica y vigilar el sobreajuste

**Ejemplo a mano:** Si F₀ = 10 y el valor real es 13, el primer árbol aprende +3; con η = 0,1 la predicción pasa a 10,3.

**Errores típicos:** Boosting con η grande y muchos árboles

**Se comprueba en:** `ejemplos/02_clasificacion.py`

### L17 · Agrupar (k-medias) y reducir dimensiones (PCA) (min 11:58)

k-medias reparte los puntos en k grupos alrededor de centros. PCA busca las pocas direcciones que guardan casi toda la variación.

**Fórmulas:** `k-medias: minimizar Σ‖xᵢ − c_grupo(i)‖²` · `PCA: ejes = vectores singulares de X centrada; varianza explicada = sᵢ²/Σs²`

**Pasos:**
1. Asignar cada punto al centro más cercano
2. Mover cada centro al promedio de su grupo
3. Repetir hasta que no cambie

**Ejemplo a mano:** Puntos 1, 2, 9, 10 con k = 2, centros 1 y 10 → grupos {1, 2} y {9, 10} → centros 1,5 y 9,5 → ya no cambia.

**Errores típicos:** Elegir k sin mirar la inercia

**Se comprueba en:** `ejemplos/03_no_supervisado.py`

### L18 · Redes neuronales y activación (min 13:06)

Cada neurona suma entradas con pesos y aplica una función no lineal (como ReLU). Apilando capas, la red puede aproximar casi cualquier función.

**Fórmulas:** `a = f(W·x + b)` · `ReLU(z) = max(0, z)`

**Pasos:**
1. Sin activación no lineal, muchas capas equivalen a una sola lineal

**Ejemplo a mano:** x = [1, −2], w = [0,5; 0,5], b = 0 → z = −0,5 → ReLU = 0 (la neurona no se activa).

**Errores típicos:** Redes enormes con pocos datos

**Se comprueba en:** `ejemplos/04_redes.py`

### L19 · Retropropagación, gradientes que se desvanecen y GPU (min 14:42)

La regla de la cadena calcula el gradiente de cada peso de atrás hacia adelante. En redes profundas los gradientes pueden achicarse o crecer sin control; se usan normalización, conexiones residuales y regularización. La GPU hace en paralelo las multiplicaciones de matrices.

**Fórmulas:** `∂L/∂W₁ = ∂L/∂a₂ · ∂a₂/∂a₁ · ∂a₁/∂W₁`

**Pasos:**
1. Medir la norma del gradiente por capa
2. Si se desvanece con sigmoide, probar ReLU o conexiones residuales

**Ejemplo a mano:** La derivada de la sigmoide vale como máximo 0,25: con 10 capas, 0,25¹⁰ ≈ 1·10⁻⁶.

**Errores típicos:** Culpar a los datos cuando el problema es la arquitectura

**Se comprueba en:** `ejemplos/04_redes.py`

### L20 · Redes convolucionales (CNN) (min 16:53)

Un filtro chico se desliza por la imagen buscando el mismo patrón en todas partes; las primeras capas ven bordes, las siguientes formas y las últimas objetos. Usa muchos menos pesos que una red densa.

**Fórmulas:** `salida(i, j) = Σ filtro(m, n)·imagen(i + m, j + n)`

**Pasos:**
1. Conv 3×3 → ReLU → reducir (pooling)
2. Repetir y terminar en una capa densa

**Ejemplo a mano:** Imagen 16×16 a capa densa de 64: 16 384 pesos. Filtro 3×3 con 8 salidas: 72 pesos.

**Errores típicos:** Pocas imágenes y ningún aumento de datos

**Se comprueba en:** `ejemplos/04_redes.py`

### L21 · Tokens, embeddings y redes recurrentes (min 17:44)

El texto se corta en tokens y cada token se vuelve un vector (embedding) donde lo parecido queda cerca. Las redes recurrentes leen en orden pero olvidan el contexto lejano.

**Fórmulas:** `similitud coseno = a·b/(‖a‖‖b‖)`

**Pasos:**
1. Base rápida: TF-IDF
2. Mejor: embeddings de un modelo local

**Ejemplo a mano:** «motor» y «máquina» quedan cerca; «motor» y «galleta», lejos.

**Errores típicos:** Comparar textos por palabras exactas cuando importa el significado

**Se comprueba en:** `ejemplos/07_lenguaje.py`

### L22 · Atención y transformers (min 19:26)

Cada token decide cuánto mirar a cada otro token del texto, así entiende el contexto completo. Varias cabezas de atención miran relaciones distintas a la vez.

**Fórmulas:** `Atención(Q, K, V) = softmax(QKᵀ/√d)·V`

**Pasos:**
1. Los LLM son transformers muy grandes

**Ejemplo a mano:** En «el motor del ventilador se quemó», «se quemó» atiende sobre todo a «motor».

**Errores típicos:** Pensar que más contexto siempre ayuda: también cuesta memoria

**Se comprueba en:** `ejemplos/07_lenguaje.py`

### L23 · LLM: pre-entrenamiento, instrucciones, RLHF y razonamiento (min 20:57)

Primero se entrena prediciendo el siguiente token en muchísimo texto. Después se ajusta con ejemplos de conversación. Con RLHF, personas eligen la mejor de dos respuestas, un modelo de recompensa aprende ese gusto y el LLM se entrena para maximizarlo. Los modelos de razonamiento escriben pasos largos y se premian si la respuesta final es correcta.

**Fórmulas:** `pre-entrenamiento: minimizar −ln p(siguiente token | anteriores)`

**Pasos:**
1. En este módulo: el procedimiento de pensamiento de cada área es la «cadena de pasos» que se le exige al maestro

**Ejemplo a mano:** Respuesta A y B a «¿qué protección lleva un circuito de enchufes?»: la persona elige A; esa preferencia entrena la recompensa.

**Errores típicos:** Creer que el LLM verifica lo que dice

**Se comprueba en:** `ejemplos/08_educar.py`

### L24 · Generar imágenes: GAN y difusión (min 24:50)

GAN: un generador inventa y un discriminador intenta descubrirlo. Difusión (lo actual): se ensucia una imagen con ruido hasta que es estática y la red aprende a limpiarla paso a paso, guiada por el texto.

**Fórmulas:** `x_t = √ᾱ_t·x₀ + √(1 − ᾱ_t)·ε, la red aprende a predecir ε`

**Pasos:**
1. Se usa un modelo pre-entrenado; entrenar uno desde cero exige muchísimas GPU

**Ejemplo a mano:** Con ᾱ = 0,5, la imagen ruidosa es 0,71·original + 0,71·ruido.

**Errores típicos:** Usar imágenes o estilos de terceros sin derechos

**Se comprueba en:** `(conceptual: no se entrena aquí)`

### L25 · Audio y voz con tokens (min 25:40)

El audio se comprime en una secuencia corta de tokens de audio; un transformer predice el siguiente token a partir del texto y un decodificador los vuelve sonido.

**Fórmulas:** `1 s a 16 kHz = 16 000 muestras → ~50–75 tokens`

**Pasos:**
1. Para clasificar sonidos basta un espectrograma
2. Para hablar se parte de un TTS pre-entrenado

**Ejemplo a mano:** Zumbido de transformador: pico en 100 Hz (el doble de 50 Hz).

**Errores típicos:** Clonar la voz de alguien sin permiso

**Se comprueba en:** `ejemplos/05_audio.py`

### L26 · Memoria, cuantización, LoRA, RAG y agentes (min 26:22)

Un modelo de 70 mil millones de parámetros ocupa ~140 GB en 16 bits. Cuantizar guarda los pesos con menos bits. LoRA congela el modelo y entrena unas matrices chicas agregadas. RAG busca documentos (como vectores) y se los da al modelo. Un agente decide qué herramienta usar.

**Fórmulas:** `memoria ≈ parámetros × bytes por peso (16 bits = 2 B; 4 bits = 0,5 B)` · `LoRA: W' = W + B·A, con B (d×r), A (r×d), r ≪ d`

**Pasos:**
1. En este equipo: modelos cuantizados en Ollama
2. Educar con RAG primero; LoRA cuando haya GPU y datos revisados

**Ejemplo a mano:** 8 mil millones de parámetros en 4 bits ≈ 8·10⁹·0,5 B = 4 GB. LoRA con d = 4096 y r = 8: 2·4096·8 = 65 536 pesos en vez de 16,8 millones.

**Errores típicos:** Ajustar con LoRA datos que nadie revisó

**Se comprueba en:** `ejemplos/08_educar.py`
