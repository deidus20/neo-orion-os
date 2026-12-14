# ACG: instrucciones para Claude

Lee primero `CONTINUAR.md`, luego la Biblia (`docs/acg/BIBLIA_ACG.md`, original en `Biblia_ACG.pdf`) y `LEEME.md`.

## Reglas de trabajo
- Responde en español de Chile, paso a paso. Davis estudia Control Automático (Duoc UC), no es programador de oficio.
- **Norma ACG-DOC-01 (capítulo 33)**, que es la misma regla de todo el sistema (`docs/REGLA_CODIGO.md`):
  título por bloque y comentario al lado en toda línea ejecutable (`#` Python,
  `%` MATLAB, `//` Rust/C++). JSON no admite comentarios, así que sus campos se explican en una tabla. En
  XML/MJCF se usa `<!-- -->`.
- Usa la nomenclatura de Bajo Control: referencia, medicion, error, integral, derivada, Kp, Ki, Kd, dt, u,
  u_saturada.
- Cada etapa se entrega con su ficha: qué pide, fórmula, preparación, código, montaje, ejecución,
  resultado esperado y medido, evidencia, corrección y defensa.
- **SWE es el eje.** No saltes F2 para ir directo a un humanoide.
- **simulation_only** hasta que una persona autorice hardware. La IA nunca activa motores: `ActionRequest` rechaza
  cualquier otro modo.
- No inventes evidencia. Lo que no se pudo ejecutar se anota como pendiente.
- Secretos fuera del chat y del repo.
- Al cerrar una etapa actualiza `CONTINUAR.md` y anota la decisión en `BITACORA.md`.

## Arquitectura en este repo
Es un monolito modular Python, según el capítulo 03. Los procesos se separan solo cuando haya una razón medida.

- `acg/contratos.py`: F1, los contratos de datos.
- `acg/swe.py`: F2, el mundo selectivo (S0 a S4, burbuja con histéresis, purga real de memoria).
- `acg/eventos.py`: la memoria temporal.
- `acg/mut.py`: MUT, parches y marcos.
- `acg/navegacion.py`: ocupación y A* que no cruza lo desconocido.
- `acg/escena.py`: F3, la escena matemática (mallas, MUT, burbuja, zonas y anclas) sobre el SWE.
- `acg/brazo.py` + `modelos/brazo_acg.xml`: F4, el brazo MuJoCo, la IK y la trayectoria.
- `acg/hibrido.py`: F5, PID de Bajo Control + física + supervisor M0–M4 + tres señales.
- `acg/neuronal.py` + `acg/inteligencia.py`: F6, redes (PyTorch para entrenar, NumPy para correr), residual M2,
  política M1, Scheduler, fuera de distribución y M4 físico (categoría 1 con frenos MJCF).
- `acg/camara_virtual.py` (solo imágenes) + `acg/percepcion.py` (no importa MuJoCo) + `acg/webcam.py`: F7.
- `acg/imaginacion.py` + `acg/ecuaciones.py`: F8. Escribe solo en `experiencias/candidatas/`; nunca en
  `biblioteca/fundamental/` (manifiesto SHA-256).
- `acg/studio.py` + `studio/index.html`: ACG Studio.
- `fases.json`: seguimiento F0–F13, fuente única para CONTINUAR, HUD y Studio.
- `servidor.py`: MCP (solo lectura y simulación).
- `orion-acg`: la consola.
- `laboratorio/`: las etapas 1 a 7 de la Biblia, tal cual.
- `ejemplos/tres_salas.py`: el experimento F2 con medición.
- `pruebas/`: pytest.

La integración con el SO está decidida en `docs/acg/adr/0001-integracion.md`.
