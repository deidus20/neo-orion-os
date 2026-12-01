# Evidencia ACG (capítulos 26 y 42)

Todo se ejecutó el 01-12-2026 en el entorno de desarrollo en la nube (Linux x86_64, Python 3.13, numpy 2.5,
MuJoCo del venv del laboratorio). **No es la Steam Deck ni un robot.** Los datos de entrada son sintéticos.

## Laboratorio didáctico

| Archivo | Biblia (esperado) | Medido aquí |
|---|---|---|
| `distancia.py` | 5,0 m | `Distancia (m): 5.0` ✔ |
| `swe_min.py` | taza comprimido · maquina predictivo · mesa activo | igual ✔ |
| `eventos.py` | (0, 120, pendiente) (119, 1, pendiente) (120, 0, verificar) | igual ✔ |
| `mut.py` | X = 0,5437 · Y = −0,3139 · Z = 0,1682 m | 0,5437355974 · −0,3139258935 · 0,1682323793 ✔ |
| `parche.py` | (0,03990; 0,00280; 0,06212) m · k = 25 | (0,0399020400; 0,0027977139; 0,0621243557) · 25,0 ✔ |
| `control_pi.py` | salida ≈ 1, error < 0,01 | 0,9999990586 · error 9,41e−7 ✔ |
| `ondas.py` | PNG hipotético | PNG generado (Agg) ✔ (curvas ilustrativas, no medición) |
| `control_acg.m` | pendiente en la Biblia | **Octave 8 + control:** `ess = 0.3333`; polos −22,143 · −0,7721 · −0,5849. Octave no tiene `stepinfo`; con python-control: Mp 0,11 %, ts 4,06 s. MATLAB real: pendiente |
| `simulacion_mujoco.py` | pendiente en la Biblia (sin MuJoCo) | **`Altura final (m): 0.04963281815741972`**: la esfera de 0,05 m queda apoyada con ≈ 0,37 mm de penetración numérica ✔ |

## F2: tres salas (`tres_salas.json`, `tres_salas_traza.csv`, `tres_salas.png`)

El escenario tiene 120 objetos de 2000 puntos repartidos en 3 salas. Se simulan 1500 pasos de 0,01 s, con
semilla 7. El robot va de A a C y vuelve a A. En la sala A hay un evento remoto, y uno de sus objetos se mueve
mientras el robot está en C.

| Métrica | Todo activo | SWE selectivo |
|---|---|---|
| CPU (s) | 34,20 | **9,59** |
| RAM pico Python (MB) | 12,4 | **3,5** |
| Latencia p50 / p95 / p99 (ms) | 23,4 / 32,4 / 35,5 | **6,3 / 9,6 / 10,9** |
| Puntos de física por paso | 240 000 | 51 913 |
| Reconstrucciones de malla | 121 | 190 (costo de despertar) |
| Evento remoto | due (pide verificar) | due (pide verificar) |
| Objeto movido detectado al volver | sí | sí |

La física de este experimento es de ejemplo: gravedad, piso y distancia al robot, sin MuJoCo. La ventaja
medida depende de cuántos objetos quedan dentro de la burbuja. SWE paga más reconstrucciones a cambio de
calcular menos puntos por paso.
