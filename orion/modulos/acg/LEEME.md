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
| `orion-acg studio` | **ACG Studio** (http://127.0.0.1:7810): escena 3D con mallas por distancia, MUT, burbuja, brazo MuJoCo, osciloscopio r-p-y, PID y supervisor, ecuaciones, inspector, memoria, eventos, recursos, registro y fases |

La IA lo usa por MCP. Las herramientas son `acg_resolver_objetivo` (MUT), `acg_inspeccionar_superficie`,
`acg_laboratorio`, `acg_swe_tres_salas` y `acg_validar`. Ninguna toca motores.

**Dependencias:** las del venv del laboratorio (numpy, scipy, matplotlib, control, mujoco y pytest). La etapa 5
necesita MATLAB, o GNU Octave con `pkg load control`. Octave no trae `stepinfo`.

**Fases:** F0–F8 cerradas con evidencia en simulación (fichas del método Bajo Control en `docs/acg/fases/F3.md`
a `F8.md`). F6: `acg/neuronal.py` + `acg/inteligencia.py` (redes, Scheduler, M4 físico). F7: `acg/camara_virtual.py`
+ `acg/percepcion.py` + `acg/webcam.py`. F8: `acg/imaginacion.py`, `biblioteca/fundamental/` (protegida con
manifiesto) y `experiencias/candidatas/`. F6 necesita además `torch` solo para reentrenar; F7 necesita
`opencv-contrib-python`. El seguimiento completo F0–F13 está en `fases.json` y en `CONTINUAR.md`.

Cada línea de código lleva su comentario (norma ACG-DOC-01).
