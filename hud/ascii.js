// Modo ASCII de Neo Orión: dibuja las escenas con letras según el brillo y los bordes de cada celda
// Cargar justo después de lib/three.min.js. Uso: ASCII.activar(true) para todo el HUD, o renderer.__ascii = true para uno solo.
// 3D (three.js): filtro en la tarjeta de video. 2D (canvas): capa de letras encima, a 12 cuadros por segundo.

(function () {                                                             // Encierra el módulo
  'use strict';                                                            // Modo estricto de JavaScript

  // Letras que se usan

  const DENSIDAD = ' .\'`^",:;Il!i><~+_-?][}{1)(|\\/tfjrxnuvczXYUJCLQ0OZmwqpdbkhao*#MW&8%B@$'; // Rampa de 70 letras, de vacío a lleno
  const TRAZOS = ' .:!|H' + ' .,/7#' + ' .-=z#' + " `'\\Y#";               // Trazos que siguen la superficie: | / - \ (6 niveles cada uno)
  const BORDES = '|/-\\';                                                 // Bordes: vertical, /, horizontal, \
  const LETRAS = DENSIDAD + TRAZOS + BORDES;                               // Atlas completo (70 + 24 + 4 = 98 letras)
  const CELDA_X = 8, CELDA_Y = 12;                                         // Tamaño de cada celda en píxeles de pantalla

  const ASCII = {activo: false, celda: [CELDA_X, CELDA_Y]};                // Estado público del modo
  try { ASCII.activo = localStorage.getItem('orion-ascii') === '1'; } catch (e) { ASCII.activo = false; } // Recuerda la elección

  // Atlas: una tira con las 14 letras blancas sobre negro

  function atlas(alto) {                                                   // Dibuja la tira de letras
    const lienzo = document.createElement('canvas');                       // Lienzo auxiliar
    const ancho = Math.round(alto * 0.62);                                 // Ancho de cada letra en píxeles
    lienzo.width = ancho * LETRAS.length;                                  // Ancho total de la tira
    lienzo.height = alto;                                                  // Alto de la tira
    const c = lienzo.getContext('2d');                                     // Pincel 2D
    c.fillStyle = '#000';                                                  // Fondo negro
    c.fillRect(0, 0, lienzo.width, alto);                                  // Pinta el fondo
    c.fillStyle = '#fff';                                                  // Letras blancas
    c.font = 'bold ' + Math.round(alto * 0.92) + 'px JetBrains Mono, DejaVu Sans Mono, monospace'; // Letra monoespaciada
    c.textAlign = 'center';                                                // Centrada en su celda
    c.textBaseline = 'middle';                                             // Centrada en alto
    for (let i = 0; i < LETRAS.length; i++) c.fillText(LETRAS[i], (i + 0.5) * ancho, alto * 0.52); // Dibuja cada letra
    return lienzo;                                                         // Devuelve la tira
  }                                                                        // Fin de atlas

  // Filtro 3D: escena → textura → letras

  const FRAG = `                                                           // Programa de letras (GLSL)
    uniform sampler2D tFuente;                                             // Escena ya dibujada
    uniform sampler2D tProf;                                               // Profundidad de la escena
    uniform sampler2D tAtlas;                                              // Tira de letras
    uniform vec2 resolucion;                                               // Tamaño del dibujo en píxeles
    uniform vec2 celda;                                                    // Tamaño de celda en píxeles
    uniform float nLetras;                                                 // Cantidad de letras del atlas
    uniform float ganancia;                                                // Refuerzo de brillo (escenas tenues)
    uniform float cerca;                                                   // Plano cercano de la cámara en metros
    uniform float lejos;                                                   // Plano lejano de la cámara en metros
    vec4 muestra(vec2 p) { return texture2D(tFuente, p) * ganancia; }      // Color reforzado de un punto
    float luz(vec2 p) { return dot(muestra(p).rgb, vec3(0.299, 0.587, 0.114)); } // Brillo de un punto
    float prof(vec2 p) { float z = texture2D(tProf, p).r * 2.0 - 1.0; return min(2.0 * cerca * lejos / (lejos + cerca - z * (lejos - cerca)), 80.0); } // Distancia real en metros
    void main() {                                                          // Programa por píxel
      vec2 c = floor(gl_FragCoord.xy / celda);                             // Celda a la que pertenece el píxel
      vec2 centro = (c + 0.5) * celda / resolucion;                        // Centro de la celda de 0 a 1
      vec2 d = celda / resolucion;                                         // Paso de una celda de 0 a 1
      vec4 col = muestra(centro);                                          // Color del centro de la celda
      col = max(col, muestra(centro + d * vec2(0.25, 0.25)));              // Muestra arriba a la derecha (no se pierden líneas finas)
      col = max(col, muestra(centro + d * vec2(-0.25, 0.25)));             // Muestra arriba a la izquierda
      col = max(col, muestra(centro + d * vec2(0.25, -0.25)));             // Muestra abajo a la derecha
      col = max(col, muestra(centro + d * vec2(-0.25, -0.25)));            // Muestra abajo a la izquierda
      col = min(col, vec4(1.0));                                           // Sin pasarse de blanco
      float L = dot(col.rgb, vec3(0.299, 0.587, 0.114));                   // Brillo de la celda
      float z = prof(centro);                                              // Distancia de la celda en metros
      float zx = (prof(centro + vec2(d.x, 0.0)) - prof(centro - vec2(d.x, 0.0))) / max(z, 0.3); // Cambio relativo de profundidad en horizontal
      float zy = (prof(centro + vec2(0.0, d.y)) - prof(centro - vec2(0.0, d.y))) / max(z, 0.3); // Cambio relativo de profundidad en vertical
      float lx = luz(centro + vec2(d.x, 0.0)) - luz(centro - vec2(d.x, 0.0)); // Cambio de brillo en horizontal
      float ly = luz(centro + vec2(0.0, d.y)) - luz(centro - vec2(0.0, d.y)); // Cambio de brillo en vertical
      float letra;                                                         // Índice de la letra elegida
      if (abs(zx) + abs(zy) > 0.35 || length(vec2(lx, ly)) > 0.32) {       // Borde: salto de profundidad o de brillo
        vec2 g = abs(zx) + abs(zy) > 0.35 ? vec2(zx, zy) : vec2(lx, ly);   // Dirección del cambio
        float a = mod(atan(g.y * 2.0, g.x) + 3.14159, 3.14159);            // Ángulo de 0 a π rad (celdas el doble de altas)
        letra = 94.0 + mod(floor(a / 0.785398 + 0.5), 4.0);                // Letra de borde perpendicular al cambio
      } else if (abs(zx) + abs(zy) > 0.012 && z < 79.0) {                  // Superficie inclinada: trazo que sigue la forma
        float a = mod(atan(zy * 2.0, zx) + 3.14159, 3.14159);              // Dirección en que se aleja la superficie
        float fam = mod(floor(a / 0.785398 + 0.5), 4.0);                   // Familia de trazos (| / - \\)
        letra = 70.0 + fam * 6.0 + floor(clamp(L * 1.3, 0.0, 1.0) * 5.0 + 0.5); // Nivel según la luz
      } else {                                                             // Superficie de frente o fondo
        letra = floor(clamp(L * 1.3, 0.0, 1.0) * 69.0 + 0.5);              // Rampa de 70 letras según la luz
      }                                                                    // Fin de la elección
      vec2 local = fract(gl_FragCoord.xy / celda);                         // Posición dentro de la celda de 0 a 1
      float m = texture2D(tAtlas, vec2((letra + local.x) / nLetras, 1.0 - local.y)).r; // Tinta de la letra en ese punto
      vec3 tinte = col.rgb / max(max(col.r, max(col.g, col.b)), 0.001);    // Color puro de la celda
      vec3 rgb = mix(col.rgb * 1.3, tinte, 0.45) * m;                      // Letra con el color de la escena
      gl_FragColor = vec4(rgb + col.rgb * 0.18, max(m * max(col.a, L), col.a * 0.18)); // Letra más un fondo tenue del mismo color (da volumen)
    }                                                                      // Fin del programa
  `;                                                                       // Fin del texto del filtro

  function preparar(r) {                                                   // Crea lo que el filtro necesita en un dibujante
    const tam = new THREE.Vector2();                                       // Tamaño del dibujo
    r.getDrawingBufferSize(tam);                                           // Se lee del dibujante
    const destino = new THREE.WebGLRenderTarget(tam.x, tam.y);             // Textura donde se dibuja la escena
    destino.depthTexture = new THREE.DepthTexture(tam.x, tam.y);           // Y su profundidad (para bordes y trazos)
    const pr = r.getPixelRatio();                                          // Densidad de píxeles de la pantalla
    const tira = new THREE.CanvasTexture(atlas(Math.round(CELDA_Y * pr))); // Atlas a la escala de la pantalla
    tira.minFilter = THREE.LinearFilter;                                   // Sin mipmaps
    const mat = new THREE.ShaderMaterial({                                 // Material del filtro
      uniforms: {tFuente: {value: destino.texture}, tAtlas: {value: tira}, resolucion: {value: tam.clone()}, celda: {value: new THREE.Vector2(CELDA_X * pr, CELDA_Y * pr)}, nLetras: {value: LETRAS.length}, ganancia: {value: r.__asciiGanancia || 1.0}, tProf: {value: destino.depthTexture}, cerca: {value: 0.1}, lejos: {value: 100}}, // Valores del filtro
      vertexShader: 'void main(){ gl_Position = vec4(position.xy, 0.0, 1.0); }', // Rectángulo que cubre la pantalla
      fragmentShader: FRAG,                                                // Programa de letras
      transparent: true, depthTest: false, depthWrite: false               // Se pinta encima de todo
    });                                                                    // Fin del material
    const escena = new THREE.Scene();                                      // Escena con un solo rectángulo
    escena.add(new THREE.Mesh(new THREE.PlaneGeometry(2, 2), mat));        // Rectángulo de pantalla completa
    return {destino, mat, escena, camara: new THREE.Camera(), tam};        // Todo lo necesario
  }                                                                        // Fin de preparar

  function envolver(r) {                                                   // Cambia el render de un dibujante para que pase por el filtro
    const original = r.render.bind(r);                                     // Render original de three.js
    let f = null;                                                          // Piezas del filtro (se crean al primer uso)
    r.render = function (escena, camara) {                                 // Nuevo render
      if (!(ASCII.activo || r.__ascii) || r.getRenderTarget() !== null) return original(escena, camara); // Sin filtro: igual que siempre
      if (!f) f = preparar(r);                                             // Crea el filtro la primera vez
      const tam = new THREE.Vector2();                                     // Tamaño actual del dibujo
      r.getDrawingBufferSize(tam);                                         // Se lee del dibujante
      if (!tam.equals(f.tam)) { f.destino.setSize(tam.x, tam.y); f.tam.copy(tam); f.mat.uniforms.resolucion.value.copy(tam); } // Ajusta si cambió el tamaño
      f.mat.uniforms.ganancia.value = r.__asciiGanancia || 1.0;            // Refuerzo actual
      if (camara.isPerspectiveCamera) { f.mat.uniforms.cerca.value = camara.near; f.mat.uniforms.lejos.value = camara.far; } // Planos de la cámara para la profundidad real
      r.setRenderTarget(f.destino);                                        // Dibuja la escena en la textura
      original(escena, camara);                                            // Escena normal
      r.setRenderTarget(null);                                             // Vuelve a la pantalla
      const limpiar = r.autoClear;                                         // Guarda la limpieza automática
      r.autoClear = true;                                                  // Limpia antes de las letras
      original(f.escena, f.camara);                                        // Dibuja las letras
      r.autoClear = limpiar;                                               // Restaura la limpieza
    };                                                                     // Fin del nuevo render
    return r;                                                              // Devuelve el mismo dibujante
  }                                                                        // Fin de envolver

  function envolverThree() {                                               // Hace que todo dibujante 3D nuevo pase por el filtro
    if (!window.THREE || !THREE.WebGLRenderer || THREE.WebGLRenderer.__ascii) return; // Sin three.js o ya envuelto
    const Original = THREE.WebGLRenderer;                                  // Constructor original
    const Envuelto = function (p) { return envolver(new Original(p)); };   // Constructor que devuelve un dibujante con filtro
    Envuelto.prototype = Original.prototype;                               // Mantiene instanceof
    Envuelto.__ascii = true;                                               // Marca de ya envuelto
    THREE.WebGLRenderer = Envuelto;                                        // Todos los 3D nuevos pasan por aquí
  }                                                                        // Fin de envolverThree
  envolverThree();                                                         // Si three.js ya está cargado, se envuelve ahora

  // Capa 2D: letras encima de los lienzos 2D visibles

  const tipos = new WeakMap();                                             // Tipo de contexto de cada lienzo
  const getContext = HTMLCanvasElement.prototype.getContext;               // Función original
  HTMLCanvasElement.prototype.getContext = function (tipo) {               // Anota el tipo de cada lienzo
    const c = getContext.apply(this, arguments);                           // Contexto pedido
    if (c && !tipos.has(this)) tipos.set(this, tipo);                      // Se anota la primera vez
    return c;                                                              // Devuelve el contexto
  };                                                                       // Fin de la anotación

  let capa = null, pincel = null, chico = null, pChico = null, reloj = null; // Lienzos de la capa y su temporizador
  function dibujar2D() {                                                   // Redibuja las letras de todos los lienzos 2D
    capa.width = innerWidth; capa.height = innerHeight;                    // Capa del tamaño de la ventana
    pincel.font = 'bold 11px JetBrains Mono, monospace';                   // Letra de 11 px
    pincel.textBaseline = 'top';                                           // Letras desde arriba
    for (const c of document.querySelectorAll('canvas')) {                 // Recorre los lienzos
      if (c === capa || c === chico || tipos.get(c) !== '2d' || c.dataset.asciiNo !== undefined) continue; // Solo 2D ajenos
      const r = c.getBoundingClientRect();                                 // Posición en la ventana
      if (r.width < 40 || r.height < 30 || r.bottom < 0 || r.top > innerHeight || !c.offsetParent) { c.style.opacity = ''; continue; } // Invisible o muy chico
      c.style.opacity = '0';                                               // Esconde el original (se sigue leyendo)
      const cols = Math.floor(r.width / CELDA_X), filas = Math.floor(r.height / CELDA_Y); // Celdas que caben
      chico.width = cols; chico.height = filas;                            // Lienzo reducido, un píxel por celda
      pChico.drawImage(c, 0, 0, cols, filas);                              // Promedia el dibujo en celdas
      const px = pChico.getImageData(0, 0, cols, filas).data;              // Colores de cada celda
      for (let y = 0; y < filas; y++) for (let x = 0; x < cols; x++) {     // Recorre las celdas
        const i = (y * cols + x) * 4;                                      // Posición en el arreglo de colores
        const L = (px[i] * 0.299 + px[i + 1] * 0.587 + px[i + 2] * 0.114) / 255 * (px[i + 3] / 255); // Brillo de 0 a 1
        if (L < 0.04) continue;                                            // Celda oscura: sin letra
        pincel.fillStyle = `rgb(${px[i]},${px[i + 1]},${px[i + 2]})`;      // Color de la celda
        pincel.fillText(DENSIDAD[Math.min(9, Math.round(L * 1.6 * 9))], r.left + x * CELDA_X, r.top + y * CELDA_Y); // Letra según el brillo
      }                                                                    // Fin de las celdas
    }                                                                      // Fin de los lienzos
  }                                                                        // Fin de dibujar2D

  function capa2D(si) {                                                    // Enciende o apaga la capa 2D
    if (si && !capa) {                                                     // Encender
      capa = document.createElement('canvas');                             // Lienzo de la capa
      capa.dataset.asciiNo = '';                                           // No se procesa a sí mismo
      capa.style.cssText = 'position:fixed;inset:0;pointer-events:none;z-index:40;background:transparent!important;border:0;width:100vw;height:100vh'; // Encima, transparente y sin bloquear clics
      document.body.appendChild(capa);                                     // A la página
      pincel = capa.getContext('2d');                                      // Pincel de la capa
      chico = document.createElement('canvas');                            // Lienzo reducido auxiliar
      pChico = chico.getContext('2d', {willReadFrequently: true});         // Pincel que se lee seguido
      reloj = setInterval(dibujar2D, 1000 / 12);                           // 12 cuadros por segundo
    } else if (!si && capa) {                                              // Apagar
      clearInterval(reloj);                                                // Detiene el temporizador
      capa.remove(); capa = null;                                          // Quita la capa
      document.querySelectorAll('canvas').forEach(c => { if (tipos.get(c) === '2d') c.style.opacity = ''; }); // Muestra los originales
    }                                                                      // Fin del caso
  }                                                                        // Fin de capa2D

  // Interruptor general

  ASCII.activar = function (si) {                                          // Enciende o apaga el modo en todo el HUD
    ASCII.activo = !!si;                                                   // Guarda el estado
    try { localStorage.setItem('orion-ascii', si ? '1' : '0'); } catch (e) { /* sin almacenamiento */ } // Recuerda la elección
    document.documentElement.classList.toggle('ascii', ASCII.activo);      // Clase para estilos
    capa2D(ASCII.activo);                                                  // Capa de los lienzos 2D
    return ASCII.activo;                                                   // Devuelve el estado
  };                                                                       // Fin de activar
  ASCII.envolver = envolver;                                               // Para dibujantes creados antes de cargar este archivo
  ASCII.envolverThree = envolverThree;                                     // Para páginas que cargan three.js después
  window.ASCII = ASCII;                                                    // Publica el módulo
  if (ASCII.activo) addEventListener('DOMContentLoaded', () => ASCII.activar(true)); // Si quedó encendido, se enciende al cargar
})();                                                                      // Ejecuta el módulo
