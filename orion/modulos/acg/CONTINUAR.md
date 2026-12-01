# ACG: continuar aquí

**Estado al 01-12-2026.** Biblia ACG 0.3 integrada a Neo Orión (pública y privada).

## Comprobado (con evidencia en `docs/acg/evidencia/`)
- **F0, auditoría:** ADR 0001. ACG se integra como módulo de usuario: MCP + consola + sección del HUD. No toca
  el núcleo Rust ni el kernel.
- **F1, contratos:** 7 contratos validados (RobotState, Region, SurfacePatch, ObjectState, TemporalAnchor,
  ActionRequest, ControlSample).
- **F2, SWE puro:** tres salas, niveles S0 a S4 con purga real de mallas, histéresis de radio y de tiempo,
  evento remoto y detección de objeto movido al volver. Medido contra la línea base:
  - CPU: 9,6 s contra 34,2 s.
  - RAM pico de Python: 3,5 MB contra 12,4 MB.
  - Latencia p95: 9,6 ms contra 32,4 ms.
  - Costo: 190 reconstrucciones de malla contra 121.
- **Laboratorio 1 a 7** ejecutado. MuJoCo, que en la Biblia figuraba como pendiente, dio una altura final de
  0,04963 m.
- **11 pruebas** pasan: SWE-01/02/03, GEO-01/02, contratos, navegación y prioridad.

## Pendiente
- Etapa 5 en MATLAB/Simulink real. Octave confirmó `ess` = 1/3 y los polos, pero no tiene `stepinfo`.
- Las mismas mediciones en la Steam Deck y en el PC de Davis.
- **F3:** malla de líneas visible (Studio), con cámara virtual que gira.
- **F4:** brazo virtual en MuJoCo hacia un parche de taza (usar el Z1 de referencia).
- **F5:** tres señales r, p, y con PID + saturación + anti-windup + filtro D + supervisor M0 a M4.
- F6 en adelante, según la tabla del capítulo 24.

## Próximo paso exacto
F3: dibujar los parches (plano y cilindro) como aristas coloreadas por distancia, sin relleno, en una escena
virtual. Prueba GEO-01 completa: girar la cámara, mover la taza y comprobar que cambia el color y no la
identidad del parche.
