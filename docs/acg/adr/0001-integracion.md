# ADR 0001: cómo se integra ACG en Neo Orión (F0)

**Fecha:** 01-12-2026. **Estado:** aceptada (puede revisarse).

## Contexto (inventario real del repo, sin suposiciones)

| Pieza | Qué es en Neo Orión |
|---|---|
| SO | Distro basada en Ubuntu/Debian, armada con `build.sh` y `stages/`. Ediciones full, lite, patata y test |
| Núcleo | `orion-nucleo` en Rust: servidor HUD, MCP nativo, voz, IA (CORO), secciones. Tiene 167 pruebas |
| Módulos | `orion/modulos/<id>`, declarados en `config/modulos.json` como servidores MCP por stdio |
| Python científico | venv del laboratorio (`/opt/orion/lab-venv` o `~/.orion/venvs/lab`): numpy, scipy, control y MuJoCo |
| Reloj | Linux (`CLOCK_MONOTONIC` desde Python con `time.monotonic`). ACG usa reloj virtual en simulación |
| IPC | MCP JSON-RPC por stdio y API HTTP local del núcleo (`/api/accion/*`), con bandeja del HUD |
| Almacenamiento | `~/Orion/…` (datos de la persona) y `~/.orion/…` (estado) |
| Hardware | Sin hardware de robot conectado. Raspberry/ESP32 en planes, sin perfil validado |

## Decisión

ACG entra como **módulo de espacio de usuario**: `orion/modulos/acg`. Incluye:

- un paquete Python (`acg/`) organizado como monolito modular;
- el servidor MCP `servidor.py`, en modo solo lectura y simulación;
- la consola `orion-acg`;
- una pestaña ACG en Secciones → Robótica.

No modifica el kernel ni el núcleo Rust. Corre siempre en `simulation_only`.

## Adaptadores del capítulo 21

| Contrato | Hoy |
|---|---|
| `monotonic_time()` | `RelojVirtual` en simulación. `time.monotonic` cuando haya Runtime |
| `publish_event()` | `ColaEventos` en memoria. Pendiente: publicar en la bandeja del HUD |
| `persist_snapshot()` | Pendiente: JSON versionado en `~/Orion/acg/snapshots` |
| `read_sensor_batch()`, `apply_validated_command()`, `emergency_stop()` | **No existen** a propósito. Llegan en F11 y F12 con autorización humana |

## Riesgos

- Que Python no alcance los lazos de 100–1000 Hz. Eso irá en Runtime Rust o en un microcontrolador, nunca en
  la IA ni en la red.
- Que la medición de RAM con tracemalloc cubra solo Python y numpy, no MuJoCo en C. Al llegar a F4 se medirá RSS.
- Que las cifras de la nube no valgan para la Steam Deck. Hay que repetirlas allá.

## Consecuencias

La lógica se valida en Python y con pruebas. Cuando los contratos estén estables, se porta lo crítico a Rust
dentro de `orion-nucleo` o de un Runtime aparte.
