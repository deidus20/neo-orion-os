# Neo Orión: instrucciones para Claude

- Responde en español de Chile, claro y paso a paso.
- **Regla de comentarios (todo el sistema):** se aplica en cualquier lenguaje y cualquier carpeta. Cada bloque
  de código lleva un título como comentario, y cada línea ejecutable su comentario corto en español, con unidades
  y alineado en columna. Ejemplo:

  ```matlab
  % Calcular el error de posición del robot

  referencia = 0.65;          % Posición deseada en metros
  medicion = 0.50;            % Posición actual en metros
  error = referencia-medicion; % Distancia que falta recorrer

  Kp = 2;                     % Ganancia proporcional de ejemplo
  u = Kp*error;               % Acción proporcional de control
  ```

  Detalle por lenguaje en `docs/REGLA_CODIGO.md`. Antes de cerrar un trabajo, el código nuevo o tocado
  debe pasar `python3 herramientas/revisar-comentarios.py <archivos>` sin avisos.
- Ningún secreto (claves, tokens) va a ningún repo.
- **Cuando la persona cuente una idea o un tema nuevo**, antes de responder busca lo que ya tiene guardado con la
  herramienta MCP `dossier` (`accion: coincidencias`, `texto`: la idea). Si aparecen videos de su dossier, módulos
  del sistema o programas que tocan el tema, nómbralos y explícale por qué le sirven de base. Si no hay nada, dilo.
- Módulos con instrucciones propias: `orion/modulos/acg/CLAUDE.md`.
