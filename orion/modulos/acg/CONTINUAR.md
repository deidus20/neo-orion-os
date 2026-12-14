# ACG: continuar aquí

**Estado al 2026-12-04.** F0 a F8 están cerradas con evidencia en simulación (F6 redes + Scheduler + M4 físico, F7 cámara RGB, F8 imaginación). Quedan verificaciones locales pendientes (webcam, Steam Deck/PC, energía RAPL). F12 (hardware) está
**bloqueada** hasta que Davis la autorice expresamente.

Las fases se mantienen en `fases.json`, que es la fuente única: de ahí leen este archivo, el HUD (ventana ACG) y
ACG Studio. Si una fase cambia, se cambia `fases.json` y se regenera esta tabla.

## Fases F0–F13 (Biblia ACG, capítulo 24)

| Fase | Capítulos | Depende de | Requisitos | Estado | Evidencia | Falta |
|---|---|---|---|---|---|---|
| **F0** Auditoría del SO e integración | 21, 24, 27, 28 | — | Inventario real del repo (núcleo, módulos, reloj, IPC, almacenamiento); ADR de integración sin cambiar el kernel; Archivos de memoria para Claude | **cerrada** | docs/acg/adr/0001-integracion.md; orion/modulos/acg/CLAUDE.md | — |
| **F1** Contratos de datos | 3, 23 | F0 | RobotState, Region, SurfacePatch, ObjectState, TemporalAnchor, ActionRequest, ControlSample; schema_version, id, marco, tiempo, unidades, procedencia; Entrada de IA tratada como no confiable; JSON Schema | **cerrada** | orion/modulos/acg/acg/contratos.py; orion/modulos/acg/esquemas/; pruebas: test_contratos_rechazan_lo_invalido | — |
| **F2** SWE puro: tres zonas, compresión, purga, evento remoto | 4, 5, 6, 11, 25, 26 | F1 | Niveles S0–S4 con purga real; Histéresis de radio y tiempo; Evento remoto (scheduled/due/verified/expired/failed/cancelled); Retorno: memoria ≠ observación; Navegación que no cruza lo desconocido; Comparación contra todo activo (CPU, RAM, latencia) | **cerrada** | docs/acg/evidencia/tres_salas.json; docs/acg/evidencia/tres_salas.png; docs/acg/evidencia/tres_salas_traza.csv; pruebas: SWE-01, SWE-02, SWE-03, navegación, prioridad | Repetir tres-salas en la Steam Deck / PC de Davis |
| **F3** Spatial / MUT: mallas, sectores y selector radial | 7, 8, 9, 37 | F2 | Mallas adheridas a piso, muros, mesas y objetos; Bloques que siguen la curvatura real; Aristas coloreadas por distancia sin relleno; Coordenadas radiales internas, ángulos y subdivisiones; MUT alrededor del centro de la máquina; Anclas independientes de la cámara; Burbujas de procesamiento selectivo; Activación, compresión, purga y reconstrucción de zonas; Anclas temporales fuera de la zona activa; Escena navegable (girar cámara, desplazarse) | **cerrada** | docs/acg/fases/F3.md; docs/acg/evidencia/f3_f4_f5.json; docs/acg/evidencia/studio-f3-taza-mut.png; docs/acg/evidencia/studio-f3-salas.png; pruebas: test_f3.py (6) | Cámara real (F7): hoy la observación es una cámara virtual con la pose verdadera |
| **F4** MuJoCo: brazo virtual hacia un bloque de la taza | 12, 14, 37, 41 | F3 | Brazo en MJCF con masas, límites y colisiones; Seleccionar bloque y coordenada radial interna; Cinemática inversa con Jacobiano (posición y orientación); Trayectoria suave hasta el punto; Distancia, orientación, curvatura, límites articulares y colisiones | **cerrada** | docs/acg/fases/F4.md; docs/acg/evidencia/f3_f4_f5.json; pruebas: test_f4.py (6) | Repetir en el equipo de Davis |
| **F5** Control híbrido: PID + supervisor + tres señales | 2, 13, 33, 38, 39 | F4 | PID existente (Bajo Control) integrado; Tres señales r, p, y con la misma unidad y reloj; Supervisor M0–M4 con histéresis y transferencia sin salto; Saturación, anti-windup y filtro derivativo; Perturbaciones y recuperación medida; M1 y M2 (neuronales) marcados pendientes de F6 | **cerrada** | docs/acg/fases/F5.md; docs/acg/evidencia/f5_senales.png; docs/acg/evidencia/studio-f5-senales.png; docs/acg/evidencia/f3_f4_f5.json; pruebas: test_f5.py (5) | Ganancias sin optimizar (ajuste ZN por eje pendiente) |
| **F6** Redes neuronales, control residual, Scheduler y M4 físico | 13, 14 | F5 | Redes reales entrenadas en MuJoCo (residual en conjunto ×3 y política M1 por DAgger; PPO/SAC candidatos); Residual acotado u = u_M0 + α·clip(Δu_NN, ±20 N·m) y política β, con transferencia progresiva sin salto; Scheduler: la red solo se evalúa si la innovación del modelo nominal lo exige; Detección fuera de distribución (z-score) y duda del conjunto → autoridad a la matemática; Comparar matemático, neuronal e híbrido con iguales perturbaciones (CTRL-02); Aleatorizar masa, amortiguación, ruido y empujones; Medir CPU, RAM, latencia, precisión, recuperación y energía; M4 físicamente viable (IEC 60204-1 categoría 1: parar, retirarse, frenar, sin torque); Exportar política compacta tras pruebas de paridad | **cerrada** | docs/acg/fases/F6.md; docs/acg/evidencia/f6_entrenamiento.json; docs/acg/evidencia/f6_entrenamiento.png; docs/acg/evidencia/f6_comparacion.json; docs/acg/evidencia/f6_comparacion.png; docs/acg/evidencia/f6_m4.json; pruebas: test_f6.py (7) | Energía de CPU (RAPL) y latencias en la Steam Deck/PC: pendiente de verificación local; PPO/SAC no usados (se eligió DAgger); Aleatorización de latencia de comunicación |
| **F7** Cámara RGB: percepción monocular y procedencia | 7, 8 | F3 | Calibrar la cámara con patrón (OpenCV); Pose de cámara con marcadores ArUco (solvePnP); Retroproyección al plano de la mesa y marcos W, C; Segmentación (color; YOLO candidato); Procedencia observada / estimada / recordada / imaginada por línea de malla; La percepción no usa las coordenadas del simulador; Medir error métrico contra referencia; Profundidad monocular con incertidumbre (Depth Anything V2) | **cerrada** | docs/acg/fases/F7.md; docs/acg/evidencia/f7_percepcion.json; docs/acg/evidencia/f7_camara.png; docs/acg/evidencia/f7_procedencia.png; pruebas: test_f7.py (5) | Webcam real: pendiente de verificación local (python -m acg.webcam); Depth Anything V2 y YOLO: pendientes locales (descarga bloqueada aquí) |
| **F8** Imaginación matemática y storyboard | 17 | F4, F5 | Detectar novedad y buscar habilidades comparables; Protocolos con dibujos vectoriales (Bézier, SVG), funciones matemáticas y secuencias 3D; N candidatos con presupuesto; Simular con física y control F6; viabilidad física; Seleccionar o abstenerse; Storyboard 2D/3D inspeccionable; Guardar resultados negativos; Experiencias candidatas sin sobrescribir la biblioteca fundamental (manifiesto SHA-256) | **cerrada** | docs/acg/fases/F8.md; docs/acg/evidencia/f8_imaginacion.json; docs/acg/evidencia/f8/; orion/modulos/acg/experiencias/candidatas/; pruebas: test_f8.py (8) | IK sin evasión de obstáculos; Nada probado en hardware (F12 bloqueada) |
| **F9** Mind, Behavior y Expression: personalidad e idle | 16 | F5 | Perfiles exportables (rasgos −1..+1 / 0..1); Idle seguro con máquina de estados o árbol; Biblioteca expresiva vectorial; A = Φ(H, P, B, E) sin tocar la seguridad | **pendiente** | — | — |
| **F10** Artist, Canvas y Blueprint | 18 | F4, F5 | Lienzo vectorial (Bézier, splines, polígonos); Orden de trazos → trayectoria del brazo; Dibujo verificado por cámara o medición (ART-01); Blueprint para planos con normas versionadas | **pendiente** | — | ART-01 |
| **F11** Runtime y adaptadores del SO | 14, 15, 21, 22 | F5 | Contrato get_capabilities, read_sensor_batch, monotonic_time, publish_event, persist_snapshot, apply_validated_command, emergency_stop, health; Adaptador común de simulación (load_scene, reset, step, read_state, apply_control, clone_snapshot, close); Scheduler con presupuestos y cadencias; Núcleo Rust protegido y portable; Pruebas de fallo SAFE-01 y recursos PERF-01 | **pendiente** | — | SAFE-01; PERF-01 en el equipo real |
| **F12** Hardware: banco de servos y ensayo supervisado | 12, 20, 21, 24, 26 | F11 | Catálogo de actuadores con datos medidos; Límites independientes y parada segura; Ensayo gradual y supervisado | **bloqueada** — Requiere autorización expresa de Davis | — | — |
| **F13** Discovery, Collective y Orchestrator | 15, 19, 20 | F12 | Experiencias imaginadas → simuladas → probadas → validadas → neutras → rechazadas; Habilidad neutra revalidada en otro cuerpo (LEARN-01); Orquestador agnóstico de proveedor: perfiles, motores, paquete de robot con manifest y hash; Bibliotecas de conocimiento con procedencia y versión | **pendiente** | — | LEARN-01 |

## Capacidades de la Biblia y dónde quedan (para que nada se olvide)

| Capacidad | Capítulos | Fase | Estado |
|---|---|---|---|
| Tres señales r, p, y; criterio de término | 02 | F5 | ✔ |
| Componentes y dependencias (monolito modular) | 03 | F0/F1 | ✔ |
| SWE: niveles S0–S4, ciclo, política de salida | 04 | F2 / F3 | ✔ |
| Burbujas, prioridad P = Σ wᵢ·valorᵢ, histéresis, cadencias | 05 | F2 / F11 (presupuestos y cadencias del Scheduler) | parcial |
| Memoria temporal y anclas | 06 | F2 / F3 | ✔ |
| Percepción monocular: calibración, profundidad, YOLO, marcos | 07 | F7 | ✔ calibración, ArUco, retroproyección y procedencia; webcam real, Depth Anything V2 y YOLO pendientes locales |
| Surface Mesh por distancia | 08 | F3 | ✔ |
| MUT, sectores, círculo local | 09 | F3 | ✔ |
| Lenguaje de acciones A00–A09 y herramientas (read_world…) | 10 | F1 / F3 (MCP) / F11 | parcial |
| Navegación y reconstrucción al regresar | 11 | F2 / F3 | ✔ básico (A* sobre grilla) |
| Physics/Body/Sense: dinámica, Jacobiano, jerk, propiedades medidas | 12 | F4 / F5 | ✔ en simulación |
| Control híbrido PID + NN + física, modos M0–M4 | 13 | F5 / F6 | ✔ en simulación (M1, M2 con redes reales; M4 físico) |
| Laboratorio de simulación y entrenamiento | 14 | F4–F6 / F11 (adaptador común) | ✔ entrenamiento en MuJoCo; adaptador común F11 pendiente |
| Conocimiento numérico, bibliotecas, núcleo Rust | 15 | F11 / F13 | pendiente |
| Mind, Behavior, Expression | 16 | F9 | pendiente |
| Imagination y Storyboard | 17 | F8 | ✔ en simulación |
| Artist, Canvas, Blueprint | 18 | F10 | pendiente |
| Discovery y Collective | 19 | F13 | pendiente |
| Orchestrator y paquete de robot | 20 | F13 | pendiente |
| Integración con el SO (adaptadores, inicio seguro) | 21 | F0 / F11 | parcial (ADR) |
| ACG Studio (12 ventanas + F6, F7, F8) | 22 | F3–F8 | ✔ |
| Contratos de datos | 23 | F1 | ✔ |
| Pruebas SWE/GEO/CTRL/SAFE/ART/LEARN/PERF | 26 | por fase | SWE, GEO, CTRL-01 y CTRL-02 ✔ (simulación); SAFE-01, ART-01, LEARN-01 y PERF-01 en el equipo real pendientes |
| Memoria para Claude y prompts | 27, 28 | F0 | ✔ |
| Entorno oficial (PyCharm, MATLAB, MuJoCo) y receta doméstica | 31, 32 | todas | ✔ (repetir en la Steam Deck) |
| Norma ACG-DOC-01 y fichas por etapa | 33, 43 | todas | ✔ (fichas en `docs/acg/fases/`) |
| Laboratorio etapas 1–7 | 34–40 | F0–F5 | ✔ |

## ACG Studio (`orion-acg studio`, o en el HUD: «ACG» → ABRIR ACG STUDIO)
Ventanas: simulación 3D, mallas, MUT, osciloscopio r-p-y, editor de ecuaciones, PID, inspector, memoria
espacial, eventos, CPU/RAM, registro de errores y evidencias, y seguimiento de fases. Además **F6 IA**, **F7 CÁMARA** y **F8 IMAGINAR**, cada una con
inspección, configuración, simulación y resultados.

## Próximo paso exacto
**1. Verificaciones locales pendientes (las hace Davis; no se inventan):**
- Repetir `pytest pruebas -q` y `ejemplos/f6_comparar.py` en la Steam Deck y en el PC. Medir la energía de CPU con
  RAPL (procedimiento en `docs/acg/fases/F6.md`, sección 9).
- Webcam real: `python -m acg.webcam imprimir` → `calibrar` → percibir la taza y medir el error con una cinta
  (`docs/acg/fases/F7.md`, sección 6).
- Opcional: Depth Anything V2 y YOLO (`F7.md`, sección 9).

**2. F9 (capítulo 16), Mind, Behavior y Expression:** perfiles de personalidad exportables, idle seguro con máquina
de estados y biblioteca expresiva vectorial (reutiliza los generadores de F8). La regla es A = Φ(H, P, B, E) sin
tocar la seguridad: el supervisor F6 manda siempre.

F12 sigue **bloqueada**. Ningún motor real se activa sin la autorización expresa de Davis.
