# Lenguaje visual de Neo Orión (reglas para toda interfaz que cree la IA)

La IA lee este archivo antes de generar cualquier panel, vista de lentes, app o pantalla de robot.

## Principio
Nada es fijo en pantalla. Mientras escucha: fondo vacío + indicador de voz mínimo.
Cada interfaz aparece solo cuando se pide y desaparece cuando ya no sirve.

## Color
| token | valor | uso |
|---|---|---|
| fondo | #101113 + grilla de puntos #25272b cada 22 px | siempre |
| panel | #17181b, borde #2a2c30, esquinas cortadas a 45° | contenedores |
| lima | #cdf564 | dato activo, líneas de radar, botón principal |
| rojo | #ff4a2a | alerta, personas en radar, cambios, bloqueos |
| blanco | #e6e8ea | obstáculos, texto principal |
| gris | #8b8e94 | etiquetas secundarias |

## Tipografía
- Etiquetas y títulos: pixel (Silkscreen), MAYÚSCULAS, espaciado amplio.
- Números y datos: monoespaciada (JetBrains Mono). **Los datos críticos siempre legibles**
  (ángulos, tensiones, distancias): la estética nunca tapa un número.

## Componentes
- **Radar arco**: círculos tangentes a la base + guías en V a ±45° y 0°, regla inferior con 4 marcas.
- **Radar de esquina**: círculo con barrido cónico, campo de visión punteado.
  Rojo = personas · lima = aliados/robots · blanco = obstáculos.
- **Alineación**: filas `ALGN 01…` con barra que se llena por pasos (`steps()`), luego bloque lima con ✓ pixelado.
- **Acceso**: 8 bloques tipo tablero que se encienden; blanco → lima al validar.
- **Etiqueta de objetivo**: recuadro lima + rótulo pegado (`ESTRUCTURA · 248 m`).
- **Mira**: cruces `+` en las 4 esquinas del marco.
- **Animación**: aparición en 4–6 pasos (scaleY + brillo), nunca transiciones suaves largas.

## Actualización 2026: Graphic Realism de Marathon (temporadas y modo PvE «Symbiosis»)

Bungie llama al estilo del Marathon de 2026 «Graphic Realism» o «graphic retro futurism»: lenguaje de diseño
simplificado, afirmaciones fuertes de color y tipografía, pocos materiales, y detalles que vienen de la técnica
digital (tramado o *dithering*, celosías). Su interfaz recibió críticas por recargada («fontslop»), así que de ahí
tomamos el **ritmo y los flujos**, no el desorden. Nunca copiamos logos, letras ni imágenes del juego.

| Pieza | Cómo se usa en Neo Orión | Dónde (marathon.js) |
|---|---|---|
| **Contrato / briefing** | Toda instrucción paso a paso entra como lista de objetivos numerados (01, 02…), uno tras otro, con su texto que se decodifica y un bloque de estado a la derecha (PENDIENTE → LISTO, o VIDEO / MÓDULO / PROGRAMA). | `MX.briefing(caja, objetivos, {titulo, etiqueta})` → `marcar(i)` |
| **Bloque de color** | Rótulo corto en mayúsculas sobre color sólido para categorías o avisos («color statement»). Un solo color fuerte por pantalla más el neutro. | `MX.bloque(texto, color)` |
| **Cinta** | Franja diagonal de dos colores sobre la cabecera de un panel de trabajo o peligro. | `.mx-cinta` |
| **Tramado** | Fondo de puntos 1 px a 7 % de blanco en paneles grandes: textura sin distraer. | `.mx-tramado` |
| **Celosía** | Líneas diagonales cruzadas muy tenues para zonas vacías o de carga. | `.mx-celosia` |

Reglas que siguen mandando sobre la estética: los datos críticos siempre legibles, una idea por fila, nada de
texto decorativo que tape información, y `prefers-reduced-motion` apaga las animaciones.
Primer uso: el panel **DOSSIER** del HUD (videos propios + «tengo una idea»).

## Graphic Realism · Neo Orión (capa `hud/realismo.css`, activa por defecto)

Definición que usamos (de lo que dijo Bungie y de quienes analizaron su arte): dos lados que conviven.
1. **Gráfico**: lenguaje de diseño simplificado y «deconstruido», diseño gráfico fuerte, afirmaciones de color y pocos
   materiales; formas geométricas limpias, composiciones fuertes, acentos intensos y espacio negativo a propósito;
   rótulos, marcas, patrones y jerarquía para dar legibilidad y escala.
2. **Realista**: proporciones y escala reales, función implícita, todo «creíble como un producto». Influencias citadas:
   Wipeout / The Designers Republic, Mirror's Edge, Ghost in the Shell, Aeon Flux, diseño de producto, F1 y MotoGP.

Cómo se traduce aquí (sin copiar letras, logos ni imágenes del juego; sus letras son comerciales):

| Pieza | Regla |
|---|---|
| Materiales | Tres y nada más: negro (fondo y paneles), **papel** `#ecebe4` para un dato destacado (`.gr-papel`) y **un** acento (el color de IDENTIDAD). |
| Títulos | Letra de cartel ancha y pesada en MAYÚSCULAS: Archivo variable (OFL) a 105–125 % de ancho, peso 800–900. |
| Acento | Una frase en serif cursiva (Instrument Serif, OFL) cuando algo merece tono humano (`.gr-serif`). Máximo una por pantalla. |
| Datos | Mono (JetBrains Mono). Etiquetas técnicas chicas, grises y espaciadas; el dato, grande y blanco. Cifras clave en `.gr-cifra`. |
| Panel | Barra de acento de 4 px a la izquierda, rótulo como bloque de color sólido, regla fina bajo la cabecera con una marca corta de acento, y código de producto a la derecha (`N.º 03 · DOSSIER`). |
| Botón | Bloque de color con letra de cartel alineada a la izquierda y flecha `→`; al pasar el mouse se vuelve papel. Los botones chicos no llevan flecha. |
| Instrucciones | Siempre como contrato (`MX.briefing`): objetivos numerados en cifras grandes, uno tras otro, con su estado. |
| Fondo | Tramado o celosía muy tenues; nunca imágenes detrás de datos. |

Para volver al estilo anterior: decir «estilo clásico» (y «estilo realismo» para volver); queda guardado.
