# Aprendizaje: el módulo de Machine Learning de Neo Orión

Una herramienta para aprender cualquier área con Machine Learning, ya sea voz, audio, imagen, video, lenguaje,
control automático, robótica, androides, ingeniería, medicina (solo estudio) o ciencia. Para cada área guarda un
**procedimiento de pensamiento** y una biblioteca de lecciones y ejemplos.

**Quién la educa:** cualquiera de las IAs de Davis.
- Modelos locales de Ollama.
- Claude, Gemini, ChatGPT/Codex u OpenCode, por su vía oficial y con su cuenta.

**Cómo se controla:** lo que escribe una IA queda **sin validar** hasta que otras dos IAs estén de acuerdo
(consenso) y Davis lo apruebe.

Detalle completo, con el curso base y los resultados medidos: `docs/ml/CURSO.md`.

## Uso
```bash
sh orion/modulos/aprendizaje/instalar.sh     # Instala en ~/.orion/modulos/aprendizaje
orion-ml maestros                            # IAs disponibles para educar
orion-ml curso gradiente                     # Lección del curso base
orion-ml experimentos                        # Corre los 8 experimentos y guarda la evidencia
```

**En PyCharm:**
1. Abre la carpeta `orion/modulos/aprendizaje`.
2. Elige como intérprete un venv con `numpy matplotlib torch pytest`.
3. Corre cualquier `ejemplos/0X_*.py`. Los resultados quedan en `docs/ml/evidencia/`.
4. Las pruebas se corren con pytest sobre `pruebas/`.

**Por MCP:** `ml_dominios`, `ml_maestros`, `ml_curso`, `ml_elegir`, `ml_educar`, `ml_destilar`, `ml_consultar`,
`ml_especialista`, `ml_modelos`.

**Carpeta de trabajo:** `~/Orion/ml/`, con `conocimiento/`, `modelos/`, `especialistas/` y `lora/`. Se puede
cambiar con la variable `ORION_ML`.

Cada línea de código lleva su comentario (regla de todo el sistema).
