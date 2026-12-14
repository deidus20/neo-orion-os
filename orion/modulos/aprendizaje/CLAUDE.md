# Aprendizaje (ML): instrucciones para Claude

- Responde en español de Chile. Davis estudia Control Automático y no es programador de oficio: explica cada
  función nueva antes de usarla.
- **Regla de comentarios** de todo el sistema (`docs/REGLA_CODIGO.md`). El código nuevo pasa
  `python3 herramientas/revisar-comentarios.py`.
- **Lo que escribe una IA es entrada no confiable.** Va en JSON validado y queda en estado `sin_validar`:
  - Pasa a `consenso` solo si lo revisan dos IAs reales distintas y ninguna se opone.
  - Pasa a `validada` **solo** cuando Davis lo dice explícitamente (`ml_educar` con `accion: decidir`).
  - Nunca apruebes en su nombre.
- **Medicina:** apoyo educativo, no diagnóstico ni tratamiento. Nunca datos de pacientes reales.
- **Voz:** no clonar la voz de una persona real sin su consentimiento escrito.
- **No inventes evidencia.** Lo que necesita Ollama, GPU o las cuentas de Davis queda como pendiente local.
- **Curso base:** `ml/curso.py` (26 lecciones del video de Codist), con experimentos en `ejemplos/` y resultados
  en `docs/ml/CURSO.md`.
