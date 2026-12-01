# ACG: bitácora de decisiones

| Fecha | Decisión | Motivo | Alternativa | Consecuencia |
|---|---|---|---|---|
| 01-12-2026 | ACG entra como módulo de usuario Python (`orion/modulos/acg`) con MCP, consola y sección del HUD | Capítulos 03 y 21: monolito modular primero y no tocar el kernel. Neo Orión ya tiene un patrón de módulos MCP | Escribirlo directo en el núcleo Rust | Se valida en Python. Rust llega después, con contratos ya probados |
| 01-12-2026 | ACG es público y privado (lo pidió Davis) | Es útil para cualquiera; no contiene datos personales | Dejarlo solo en la parte privada | Va fuera de la carpeta privada. La Biblia PDF va en `docs/acg/` |
| 01-12-2026 | Se reutiliza el venv del laboratorio (numpy, scipy, control, MuJoCo) | Ya viene en toda edición con escritorio | Crear un venv aparte | Una sola instalación. pytest se agregó al venv |
| 01-12-2026 | `ActionRequest` solo acepta `simulation_only` | Capítulos 10 y 24: la IA no habilita hardware | Un permiso configurable | Habilitar hardware requiere otro contrato con autorización humana (F12) |
| 01-12-2026 | La purga borra de verdad la malla (numpy) y se mide con tracemalloc | Capítulo 04: «la purga debe liberar recursos reales» | Solo cambiar la etiqueta | El costo de despertar queda medido como reconstrucciones |
| 01-12-2026 | Un objeto purgado se rearma desde índice + posición y queda «sin confirmar» | Error real encontrado en la prueba de tres salas | Prohibir la activación desde S0 | Memoria ≠ observación, igual que en SWE-02 |
