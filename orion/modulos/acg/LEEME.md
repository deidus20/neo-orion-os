# ACG: mundo matemático selectivo

Implementa la **Biblia ACG** (edición 0.3, en `docs/acg/`) dentro de Neo Orión. El documento original es el
PDF; `BIBLIA_ACG.md` es una copia para buscar.

| Comando | Qué hace |
|---|---|
| `orion-acg laboratorio [etapa]` | Etapas 1–7 de la Biblia: `distancia`, `swe_min`, `eventos`, `mut`, `parche`, `control_pi`, `ondas`, `simulacion_mujoco` |
| `orion-acg pruebas` | Pruebas del capítulo 26 (pytest) |
| `orion-acg tres-salas` | Experimento F2 con medición real (CPU, RAM, latencia). Guarda CSV, JSON y PNG en `~/Orion/acg/evidencia` |
| `orion-acg proyecto` | Copia todo a `~/Orion/acg` y lo abre en PyCharm |
| `orion-acg biblia` | Abre el PDF |

La IA lo usa por MCP. Las herramientas son `acg_resolver_objetivo` (MUT), `acg_inspeccionar_superficie`,
`acg_laboratorio`, `acg_swe_tres_salas` y `acg_validar`. Ninguna toca motores.

**Dependencias:** las del venv del laboratorio (numpy, scipy, matplotlib, control, mujoco y pytest). La etapa 5
necesita MATLAB, o GNU Octave con `pkg load control`. Octave no trae `stepinfo`.

Cada línea de código lleva su comentario (norma ACG-DOC-01).
