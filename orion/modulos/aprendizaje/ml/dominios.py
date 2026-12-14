"""dominios.py — Áreas que el módulo puede aprender: qué datos usa cada una, cómo se pasan a números, qué algoritmos sirven, cómo se mide y sus reglas de seguridad."""   # qué es

# Procedimiento general de pensamiento (lo sigue cualquier maestro en cualquier área)

PROCEDIMIENTO_BASE = [                                         # pasos, en orden
    "1. Definir la tarea: qué entra, qué sale, con unidades, y si es clasificar, estimar un número, agrupar, generar o actuar.",   # problema
    "2. Datos: de dónde salen (medidos, simulados, de un maestro o de una persona), cuántos hay y cómo se etiquetan.",   # datos
    "3. Limpiar y pasar a números: atípicos, unidades, escalado; texto en tokens, imagen en píxeles, audio en espectrograma.",   # representación
    "4. Línea base simple primero (regla, regresión lineal o logística) y recién después algo más complejo.",   # base
    "5. Dividir en entrenamiento, validación y prueba; la prueba no se mira hasta el final.",   # división
    "6. Entrenar, mirar la curva de pérdida y comparar entrenamiento con validación (sobreajuste o subajuste).",   # entrenar
    "7. Medir con la métrica correcta (RMSE, F1, recall si perder un caso es grave) y explicar los errores típicos.",   # medir
    "8. Registrar: datos (huella), modelo (versión), métricas, procedencia y límites conocidos.",   # registrar
    "9. Si la respuesta depende de una fórmula o una norma, se calcula con la fórmula y se cita la norma: la IA no inventa números.",   # rigor
]                                                              # fin del procedimiento


# Dominios

DOMINIOS = {                                                   # clave → ficha del dominio
    "voz": {"nombre": "Voz (entender y hablar)", "datos": "audio de voz (WAV 16 kHz) + transcripción", "representacion": "espectrograma / tokens de audio",   # qué es
            "tareas": ["voz → texto", "texto → voz", "quién habla", "comandos"], "algoritmos": ["espectrograma + clasificador (comandos)", "Whisper pre-entrenado (entender)", "Piper u otro TTS pre-entrenado (hablar)", "transformer de tokens de audio"],   # cómo
            "metricas": ["tasa de error de palabras (WER)", "exactitud de comandos"], "seguridad": ["No clonar la voz de una persona real sin su consentimiento escrito."],   # medición y reglas
            "pasos": ["Grabar con el mismo micrófono que se usará", "Normalizar volumen y cortar silencios", "Partir de un modelo pre-entrenado y ajustar con pocos minutos propios"]},   # procedimiento propio
    "audio": {"nombre": "Sonidos y vibraciones", "datos": "audio o acelerómetro", "representacion": "espectrograma y energía por banda", "tareas": ["diagnóstico por sonido de motores", "detección de eventos"],   # qué es
              "algoritmos": ["energía por banda + bosque", "espectrograma + CNN"], "metricas": ["F1", "recall de fallas"], "seguridad": [],   # cómo
              "pasos": ["Anotar velocidad y carga del equipo al grabar", "Buscar picos en múltiplos de la frecuencia de red (50 Hz en Chile) y de giro"]},   # procedimiento
    "imagen": {"nombre": "Imágenes", "datos": "fotos RGB con etiqueta o cajas", "representacion": "píxeles 0–1", "tareas": ["clasificar", "detectar objetos", "segmentar"],   # qué es
               "algoritmos": ["CNN", "YOLO pre-entrenado + ajuste fino"], "metricas": ["exactitud", "mAP (detección)"], "seguridad": ["No usar fotos de personas sin su permiso."],   # cómo
               "pasos": ["Variar luz, ángulo y fondo en los datos", "Aumentar datos (rotar, recortar, brillo)"]},   # procedimiento
    "video": {"nombre": "Video", "datos": "secuencias de cuadros", "representacion": "cuadros como imágenes + tiempo", "tareas": ["reconocer acciones", "seguir objetos"],   # qué es
              "algoritmos": ["CNN por cuadro + secuencia", "detector + seguimiento"], "metricas": ["exactitud por clip"], "seguridad": ["No identificar personas reales."],   # cómo
              "pasos": ["Muestrear cuadros (no hace falta usar los 30 por segundo)"]},   # procedimiento
    "lenguaje": {"nombre": "Lenguaje", "datos": "textos con etiqueta o pares pregunta–respuesta", "representacion": "tokens → embeddings", "tareas": ["clasificar textos", "extraer datos", "responder con documentos (RAG)"],   # qué es
                 "algoritmos": ["TF-IDF + regresión logística", "embeddings", "LLM local + RAG", "LoRA sobre un LLM local"], "metricas": ["F1", "exactitud de respuestas revisadas"], "seguridad": [],   # cómo
                 "pasos": ["Empezar con RAG (no cambia el modelo) antes de ajustar con LoRA"]},   # procedimiento
    "control": {"nombre": "Control automático", "datos": "señales u(t), y(t) con su paso dt", "representacion": "regresores ARX, ventanas de tiempo", "tareas": ["identificar la planta", "sintonizar", "control residual"],   # qué es
                "algoritmos": ["ARX por mínimos cuadrados", "regresión lineal", "red residual acotada (ACG F6)"], "metricas": ["RMSE de la respuesta", "Mp, ts, ess"], "seguridad": ["La red nunca reemplaza la protección: el supervisor manda."],   # cómo
                "pasos": ["Escalón de prueba en lazo abierto", "Identificar K, τ, θ", "Comparar con la regla del 63,2 % de Bajo Control", "Validar con otro escalón"]},   # procedimiento
    "robotica": {"nombre": "Robótica", "datos": "estados (q, q̇), acciones (τ), escena", "representacion": "vectores de estado en el marco del robot", "tareas": ["imitación", "refuerzo", "percepción para agarrar"],   # qué es
                 "algoritmos": ["clonación de comportamiento + DAgger", "PPO/SAC en simulación", "control híbrido"], "metricas": ["error final", "tasa de éxito", "energía"], "seguridad": ["Solo simulación hasta que una persona autorice el hardware."],   # cómo
                 "pasos": ["Entrenar en MuJoCo con aleatorización de dominio", "Medir en un escenario no usado al entrenar"]},   # procedimiento
    "androides": {"nombre": "Androides y expresión", "datos": "poses, expresiones, voz", "representacion": "ángulos articulares + rasgos de personalidad", "tareas": ["gestos", "idle", "expresión facial"],   # qué es
                  "algoritmos": ["imitación de poses", "máquina de estados + red pequeña"], "metricas": ["suavidad (jerk)", "aprobación humana"], "seguridad": ["La expresión nunca toca los límites de seguridad del cuerpo."],   # cómo
                  "pasos": ["Grabar poses de referencia", "Suavizar con min-jerk"]},   # procedimiento
    "ingenieria": {"nombre": "Ingeniería eléctrica", "datos": "mediciones (V, A, kW, °C), planos, normas", "representacion": "tablas con unidades", "tareas": ["predecir consumo", "detectar fallas", "clasificar órdenes de trabajo"],   # qué es
                   "algoritmos": ["regresión", "boosting", "k-medias de perfiles de carga"], "metricas": ["RMSE (kW)", "F1 de fallas"], "seguridad": ["El cálculo normativo (RIC/SEC) se hace con la fórmula y se cita la norma; el modelo solo apoya."],   # cómo
                   "pasos": ["Verificar unidades", "Cruzar con el cálculo a mano"]},   # procedimiento
    "medicina": {"nombre": "Medicina (solo estudio)", "datos": "material académico y casos ficticios o anonimizados", "representacion": "texto", "tareas": ["explicar conceptos", "ordenar casos de estudio"],   # qué es
                 "algoritmos": ["RAG sobre fuentes citadas"], "metricas": ["revisión por una persona con formación en salud"], "seguridad": [   # cómo
                     "Apoyo educativo, no diagnóstico ni indicación de tratamiento.", "Nunca datos de pacientes reales identificables.",   # reglas
                     "Toda respuesta cita su fuente y dice que debe revisarla un profesional."],   # reglas
                 "pasos": ["Citar la fuente de cada afirmación", "Marcar lo que no está en las fuentes como «no verificado»"]},   # procedimiento
    "ciencia": {"nombre": "Ciencias (física, química, matemática)", "datos": "fórmulas, experimentos, mediciones", "representacion": "variables con unidades", "tareas": ["ajustar modelos a datos", "explicar con ejemplos a mano"],   # qué es
                "algoritmos": ["regresión", "PCA", "redes si hay muchos datos"], "metricas": ["RMSE", "R²"], "seguridad": ["Nada que ayude a fabricar armas o sustancias peligrosas."],   # cómo
                "pasos": ["Partir de la ley física conocida y aprender solo lo que falta (residual)"]},   # procedimiento
}                                                              # fin de los dominios


def ficha(clave):                                              # ficha completa con el procedimiento base incluido
    d = DOMINIOS[clave]                                        # dominio
    return {"clave": clave, **d, "procedimiento": PROCEDIMIENTO_BASE + [f"Propio de {d['nombre']}: {p}" for p in d["pasos"]]}   # base + propios
