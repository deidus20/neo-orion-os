//! Escenas 3D de Neo Orión Plus dibujadas con letras: Emily, humanoide, LiDAR y brazo.
//! El color dice qué es cada cosa: degradado teal-violeta = Emily, rojo-azul = distancia del LiDAR, verde = suelo.

use crate::lienzo::Lienzo;                                           // Grilla de celdas
use crate::motor::*;                                                 // Buffer de escena y entorno
use crate::tres::*;                                                  // Vectores, cámara y cuerpo

// Colores y letras

pub const TEAL: [u8; 3] = [25, 227, 200];                            // Teal de Emily (pies)
pub const AMBAR: [u8; 3] = [255, 179, 71];                           // Ámbar de selección y acentos
pub const ROJO: [u8; 3] = [255, 36, 56];                             // Rojo Neo Orión
pub const GRIS: [u8; 3] = [139, 142, 148];                           // Gris de textos secundarios
pub const BLANCO: [u8; 3] = [230, 232, 234];                         // Texto principal

pub fn mezcla(a: [u8; 3], b: [u8; 3], t: f32) -> [u8; 3] {          // Color intermedio entre a y b (t de 0 a 1)
    let t = t.clamp(0.0, 1.0);                                       // Limita t
    [0, 1, 2].map(|i| (a[i] as f32 + (b[i] as f32 - a[i] as f32) * t) as u8) // Canal por canal
}                                                                    // Fin de mezcla

pub fn por(c: [u8; 3], k: f32) -> [u8; 3] { c.map(|v| (v as f32 * k).clamp(0.0, 255.0) as u8) } // Aclara u oscurece un color



pub fn espectro(u: f32) -> [u8; 3] {                                 // Rojo (0) → amarillo → verde → cian → azul (1)
    let paradas = [[255, 50, 50], [255, 210, 40], [60, 230, 90], [40, 210, 230], [70, 90, 255]]; // Colores de paso
    let x = u.clamp(0.0, 0.999) * 4.0;                               // Posición entre las paradas
    let i = x as usize;                                              // Tramo
    mezcla(paradas[i], paradas[i + 1], x - i as f32)                 // Interpola dentro del tramo
}                                                                    // Fin de espectro

// Área de la pantalla donde se dibuja una escena

#[derive(Clone, Copy)]                                               // Se copia libremente
pub struct Area { pub x: i32, pub y: i32, pub w: usize, pub h: usize } // Rectángulo en celdas

// Emily y el humanoide

#[derive(Clone, Copy, PartialEq)]                                    // Se copia y se compara
pub enum ModoCuerpo { Holograma, Malla, Esqueleto }                  // Tres capas de la creación

const HUESOS: [(usize, usize); 15] = [(0, 1), (1, 2), (2, 3), (1, 4), (4, 5), (5, 6), (1, 7), (7, 8), (8, 9), (0, 10), (10, 11), (11, 12), (0, 13), (13, 14), (14, 15)]; // Pares de articulaciones unidas

pub fn cuerpo_g(e: &mut Escena, c: &Cuerpo, v: &Vista, modo: ModoCuerpo, t: f32, boca: f32, robot: bool) { // Suma el cuerpo al buffer de escena (con profundidad y luz)
    if modo == ModoCuerpo::Esqueleto { return; }                     // En esqueleto no hay piezas
    let m = c.mundo();                                               // Articulaciones en el mundo
    let sol = unitario(SOL);                                         // Luz principal
    let barrido = (t * 7.0) as i32;                                  // Avance de las líneas de escaneo
    let falla = (t * 0.7).fract() < 0.012;                           // Breve falla del proyector cada ~1,4 s
    for (ip, p) in c.piezas.iter().enumerate() {                     // Recorre las piezas
        let (r, o) = m[p.art];                                       // Giro y posición de su articulación
        for &(q, n) in &p.puntos {                                   // Recorre sus puntos
            let w = suma(o, r.aplica(q));                            // Punto en el mundo en metros
            let nw = r.aplica(n);                                    // Normal en el mundo
            let ndv = punto(nw, v.hacia_camara(w));                  // Cuánto mira a la cámara
            if ndv < -0.05 { continue; }                             // Cara de atrás
            let Some((x, y, z)) = v.proyectar(w) else { continue };  // Celda en pantalla
            let (col, luz) = match (modo, robot) {                   // Color y luz según la capa
                (ModoCuerpo::Holograma, false) => {                  // Holograma de Emily: brilla por sí mismo
                    let i = 0.38 + (1.0 - ndv).powf(1.6) * 0.62;     // Brillo de borde
                    let mut k = 0.55 + i;                            // Fuerza del color
                    if (y + barrido).rem_euclid(4) == 0 { k *= 0.55; } // Línea de escaneo
                    if falla { k *= 0.5; }                           // Falla del proyector
                    let base = if p.rasgo { [0.78, 0.55, 1.0] } else { let u = (w[1] / 1.8).clamp(0.0, 1.0); [0.1 + 0.51 * u, 0.89 - 0.47 * u, 0.78 + 0.22 * u] }; // Teal abajo, violeta arriba
                    (base.map(|v| v * k * 0.8), i)                   // Color y luz
                }                                                    // Fin del holograma
                _ => {                                               // Malla o robot: superficie iluminada
                    let lamb = 0.22 + 0.78 * punto(nw, sol).max(0.0); // Luz difusa
                    let espec = punto(nw, unitario(suma(sol, v.hacia_camara(w)))).max(0.0).powi(24) * 0.5; // Brillo especular
                    let base = if robot { if p.art == 3 || p.rasgo { [0.95, 0.55, 0.2] } else { [0.72, 0.75, 0.8] } } else { [0.68, 0.71, 0.75] }; // Robot gris con cabeza naranja
                    (base.map(|v| v * lamb + espec), lamb + espec)   // Color y luz
                }                                                    // Fin de la superficie
            };                                                       // Fin de la elección
            e.punto(x, y, G { prof: z, n: nw, col, luz, id: 1000 + ip as u32, tipo: Tipo::Cuerpo, fija: '\0' }); // Punto del cuerpo
        }                                                            // Fin de los puntos
    }                                                                // Fin de las piezas
    if robot { return; }                                             // El robot no tiene cara
    let (rc, oc) = m[3];                                             // Giro y posición de la cabeza
    for (q, ch) in [([0.034, 0.1, 0.095], 'o'), ([-0.034, 0.1, 0.095], 'o'), ([0.0, 0.03, 0.088], if boca > 0.55 { 'O' } else if boca > 0.2 { 'o' } else { '-' })] { // Ojos y boca
        let w = suma(oc, rc.aplica(q));                              // Rasgo en el mundo
        if punto(rc.aplica([0.0, 0.0, 1.0]), v.hacia_camara(w)) < 0.15 { continue; } // Solo si la cara mira a la cámara
        if let Some((x, y, z)) = v.proyectar(w) { e.punto(x, y, G { prof: z - 0.06, n: [0.0, 0.0, 1.0], col: [0.92, 1.0, 0.98], luz: 1.0, id: 1003, tipo: Tipo::Cuerpo, fija: ch }); } // Rasgo brillante
    }                                                                // Fin de los rasgos
}                                                                    // Fin de cuerpo_g

pub fn marcas(l: &mut Lienzo, c: &Cuerpo, v: &Vista, a: Area, esqueleto: bool, nombres: bool, sel: Option<usize>) { // Huesos y articulaciones dibujados encima
    let m = c.mundo();                                               // Articulaciones en el mundo
    let pj: Vec<Option<(i32, i32, f32)>> = m.iter().map(|(_, o)| v.proyectar(*o)).collect(); // Articulaciones en pantalla
    if esqueleto {                                                   // Líneas de los huesos
        for (i, j) in HUESOS {                                       // Recorre los huesos
            if let (Some(p), Some(q)) = (pj[i], pj[j]) {             // Si ambos extremos se ven
                let (dx, dy) = ((q.0 - p.0) as f32, (q.1 - p.1) as f32 * 2.0); // Dirección en pantalla
                let ang = dy.atan2(dx).rem_euclid(std::f32::consts::PI); // Ángulo de 0 a π rad
                let ch = ['-', '\\', '|', '/'][((ang / std::f32::consts::FRAC_PI_4).round() as usize) % 4]; // Letra según la inclinación
                l.linea((a.x + p.0, a.y + p.1), (a.x + q.0, a.y + q.1), ch, AMBAR); // Hueso ámbar
            }                                                        // Fin del hueso
        }                                                            // Fin de los huesos
    }                                                                // Fin del esqueleto
    for (i, p) in pj.iter().enumerate() {                            // Recorre las articulaciones
        let Some((x, y, _)) = *p else { continue };                  // Solo las visibles
        let elegida = sel == Some(i);                                // Si es la seleccionada
        let col = if elegida { AMBAR } else { TEAL };                // Ámbar si está elegida
        for (dx, ch) in [(-1, '('), (0, if elegida { '@' } else { 'o' }), (1, ')')] { l.poner(a.x + x + dx, a.y + y, ch, col); if let Some(k) = l.indice_pub(a.x + x + dx, a.y + y) { l.id[k] = 1 + i as u32; } } // Marca de 3 celdas (fácil de tocar)
        if elegida || nombres { l.texto(a.x + x + 2, a.y + y, c.arts[i].nombre, if elegida { AMBAR } else { GRIS }); } // Nombre junto a la marca
    }                                                                // Fin de las articulaciones
}                                                                    // Fin de marcas

pub fn particulas(e: &mut Escena, v: &Vista, x0: f32, t: f32) {      // Partículas que suben por el haz del proyector
    for k in 0..90 {                                                 // 90 partículas
        let fase = (k as f32 * 0.618).fract();                       // Desfase propio de cada una
        let y = ((t * (0.15 + fase * 0.2) + fase) % 1.0) * 1.95;     // Altura que sube y vuelve en metros
        let ang = k as f32 * 2.4;                                    // Ángulo alrededor del eje en rad
        let r = 0.38 * (fase * 7.0).fract().sqrt();                  // Radio en metros
        if let Some((x, yy, z)) = v.proyectar([x0 + r * ang.cos(), y, r * ang.sin()]) { e.punto(x, yy, G { prof: z, n: [0.0, 1.0, 0.0], col: [0.4, 1.0, 0.9], luz: 0.6, id: 0, tipo: Tipo::Punto, fija: '.' }); } // Partícula
    }                                                                // Fin de las partículas
}                                                                    // Fin de particulas

// Escenarios (diseño propio)

const fn mat(color: [f32; 3], patron: Patron, brillo: f32) -> Material { Material { color, patron, brillo } } // Atajo de material

pub fn sala_emily(x0: f32) -> Vec<Prim> {                            // Sala de Emily: piso de baldosas, muro de bloques con ventanas altas
    let mut v = vec![                                                // Formas de la sala
        Prim { forma: Forma::Caja { min: [-7.0, -0.1, -4.0], max: [7.0, 0.0, 6.0] }, mat: mat([0.24, 0.3, 0.32], Patron::Baldosa(0.8), 0.0), id: 2 }, // Piso de 14 × 10 m
        Prim { forma: Forma::Caja { min: [-7.0, 0.0, -4.3], max: [7.0, 4.0, -4.0] }, mat: mat([0.33, 0.3, 0.36], Patron::Ladrillo, 0.0), id: 3 }, // Muro del fondo
        Prim { forma: Forma::Caja { min: [-7.3, 0.0, -4.3], max: [-7.0, 4.0, 6.0] }, mat: mat([0.3, 0.28, 0.33], Patron::Ladrillo, 0.0), id: 3 }, // Muro izquierdo
        Prim { forma: Forma::Caja { min: [7.0, 0.0, -4.3], max: [7.3, 4.0, 6.0] }, mat: mat([0.3, 0.28, 0.33], Patron::Ladrillo, 0.0), id: 3 }, // Muro derecho
        Prim { forma: Forma::Cilindro { cx: x0, cz: 0.0, r: 0.48, y0: -0.1, y1: 0.05 }, mat: mat([0.1, 0.55, 0.5], Patron::Liso, 0.35), id: 4 }, // Proyector con aro de luz
    ];                                                               // Fin de las formas
    for k in [-4.2f32, -1.4, 1.4, 4.2] {                             // Cuatro ventanas altas
        v.push(Prim { forma: Forma::Caja { min: [k - 0.6, 0.6, -4.05], max: [k + 0.6, 3.3, -3.98] }, mat: mat([0.4, 0.58, 0.68], Patron::Ventana, 0.32), id: 5 }); // Ventana con luz fría
    }                                                                // Fin de las ventanas
    v                                                                // Devuelve la sala
}                                                                    // Fin de sala_emily

pub fn sala_lidar(t: f32) -> Vec<Prim> {                             // Sala del LiDAR: 8 × 6 m con columnas, mesa y una persona que camina
    let persona = [2.0 * (t * 0.3).cos(), 1.4 * (t * 0.3).sin()];    // Persona caminando en círculo
    vec![                                                            // Formas de la sala
        Prim { forma: Forma::Caja { min: [-4.0, -0.1, -3.0], max: [4.0, 0.0, 3.0] }, mat: mat([0.3, 0.32, 0.34], Patron::Baldosa(0.5), 0.0), id: 2 }, // Piso
        Prim { forma: Forma::Caja { min: [-4.2, 0.0, -3.2], max: [4.2, 2.6, -3.0] }, mat: mat([0.36, 0.34, 0.4], Patron::Ladrillo, 0.0), id: 3 }, // Muro norte
        Prim { forma: Forma::Caja { min: [-4.2, 0.0, 3.0], max: [4.2, 2.6, 3.2] }, mat: mat([0.36, 0.34, 0.4], Patron::Ladrillo, 0.0), id: 3 }, // Muro sur
        Prim { forma: Forma::Caja { min: [-4.2, 0.0, -3.0], max: [-4.0, 2.6, 3.0] }, mat: mat([0.33, 0.32, 0.38], Patron::Ladrillo, 0.0), id: 3 }, // Muro oeste
        Prim { forma: Forma::Caja { min: [4.0, 0.0, -3.0], max: [4.2, 2.6, 3.0] }, mat: mat([0.33, 0.32, 0.38], Patron::Ladrillo, 0.0), id: 3 }, // Muro este
        Prim { forma: Forma::Cilindro { cx: 1.6, cz: 1.1, r: 0.25, y0: 0.0, y1: 2.6 }, mat: mat([0.55, 0.55, 0.58], Patron::Liso, 0.0), id: 6 }, // Columna 1
        Prim { forma: Forma::Cilindro { cx: -2.2, cz: -1.3, r: 0.25, y0: 0.0, y1: 2.6 }, mat: mat([0.55, 0.55, 0.58], Patron::Liso, 0.0), id: 6 }, // Columna 2
        Prim { forma: Forma::Caja { min: [-1.2, 0.0, 0.9], max: [-0.2, 0.9, 1.7] }, mat: mat([0.6, 0.45, 0.3], Patron::Liso, 0.0), id: 7 }, // Mesa de madera
        Prim { forma: Forma::Cilindro { cx: persona[0], cz: persona[1], r: 0.22, y0: 0.0, y1: 1.45 }, mat: mat([0.75, 0.5, 0.45], Patron::Liso, 0.0), id: 8 }, // Cuerpo de la persona
        Prim { forma: Forma::Esfera { c: [persona[0], 1.58, persona[1]], r: 0.13 }, mat: mat([0.8, 0.6, 0.5], Patron::Liso, 0.0), id: 8 }, // Cabeza de la persona
    ]                                                                // Fin de las formas
}                                                                    // Fin de sala_lidar

pub fn objetos_terreno() -> Vec<Prim> {                              // Rocas y árboles sobre las lomas
    let mut v = Vec::new();                                          // Lista de formas
    let mut s = 12345u32;                                            // Semilla del azar (siempre el mismo mundo)
    let mut azar = || { s ^= s << 13; s ^= s >> 17; s ^= s << 5; (s % 10000) as f32 / 10000.0 }; // Número de 0 a 1
    for k in 0..26 {                                                 // 26 objetos
        let (x, z) = (azar() * 36.0 - 18.0, azar() * 36.0 - 18.0);   // Posición en un área de 36 × 36 m
        if x.abs() < 2.5 && z.abs() < 2.5 { continue; }              // Despeja el centro (donde parte el robot)
        let h = altura(x, z);                                        // Altura del suelo ahí
        if k % 3 == 0 {                                              // Árbol
            v.push(Prim { forma: Forma::Cilindro { cx: x, cz: z, r: 0.14, y0: h - 0.2, y1: h + 1.6 }, mat: mat([0.45, 0.32, 0.2], Patron::Liso, 0.0), id: 20 }); // Tronco de 1,8 m
            v.push(Prim { forma: Forma::Esfera { c: [x, h + 2.1, z], r: 0.8 + azar() * 0.4 }, mat: mat([0.22, 0.55, 0.28], Patron::Pasto, 0.0), id: 21 }); // Copa
        } else {                                                     // Roca
            let r = 0.35 + azar() * 0.6;                             // Radio de 0,35 a 0,95 m
            v.push(Prim { forma: Forma::Esfera { c: [x, h + r * 0.35, z], r }, mat: mat([0.55, 0.52, 0.5], Patron::Liso, 0.0), id: 22 }); // Roca medio enterrada
        }                                                            // Fin del tipo
    }                                                                // Fin de los objetos
    v                                                                // Devuelve la lista
}                                                                    // Fin de objetos_terreno

// Gestos de Emily (mismos ángulos que la versión 3D del HUD)

pub fn reposo(c: &mut Cuerpo, t: f32) {                              // Pose quieta que respira
    let s = |f: f32| (t * f).sin();                                  // Atajo para senos
    let r: [V3; 16] = [                                              // Ángulos de cada articulación en rad
        [0.0, 0.04 * s(0.37), 0.022 * s(0.5)], [0.025 * s(1.35), 0.0, -0.018 * s(0.5)], [0.0; 3], [0.0; 3], // Cadera, columna, cuello, cabeza
        [0.03 * s(0.9), 0.0, 0.13], [-0.14, 0.0, 0.0], [0.0; 3],      // Brazo izquierdo
        [0.03 * s(0.9), 0.0, -0.13], [-0.14, 0.0, 0.0], [0.0; 3],     // Brazo derecho
        [0.0, 0.0, -0.022 * s(0.5)], [0.04, 0.0, 0.0], [0.0; 3],      // Pierna izquierda
        [0.0, 0.0, -0.022 * s(0.5)], [0.04, 0.0, 0.0], [0.0; 3],      // Pierna derecha
    ];                                                               // Fin de los ángulos
    for (a, v) in c.arts.iter_mut().zip(r) { a.rot = v; }            // Aplica la pose
}                                                                    // Fin de reposo

pub fn duracion(g: &str) -> f32 { match g { "saludar" | "reverencia" => 3.0, "pensar" => 3.2, "celebrar" => 2.4, "girar" => 2.6, "asentir" => 1.6, _ => 2.8 } } // Duración de cada gesto en s

pub fn gesto(c: &mut Cuerpo, g: &str, u: f32) -> f32 {               // Mezcla un gesto (u de 0 a 1); devuelve el giro extra en rad
    let dur = duracion(g);                                           // Duración en s
    let s = |x: f32| { let x = x.clamp(0.0, 1.0); x * x * (3.0 - 2.0 * x) }; // Curva suave
    let w = s(u * dur / 0.35) * s((1.0 - u) * dur / 0.35);           // Entra y sale en 0,35 s
    let osc = (u * std::f32::consts::PI * 7.0).sin();                // Oscilación para saludar
    let meta: Vec<(usize, V3)> = match g {                           // Ángulos meta del gesto
        "saludar" => vec![(7, [-0.15, 0.0, -2.45]), (8, [0.0, 0.0, -0.25 + 0.42 * osc]), (3, [0.0, 0.0, 0.1])], // Brazo derecho arriba agitando
        "celebrar" => vec![(4, [0.0, 0.0, 2.55]), (7, [0.0, 0.0, -2.55]), (5, [0.0, 0.0, 0.25 * (u * 18.0).sin()]), (3, [-0.15, 0.0, 0.0])], // Brazos en V
        "pensar" => vec![(7, [-0.6, 0.0, -0.32]), (8, [-2.25, 0.0, 0.0]), (4, [-0.35, 0.0, -0.05]), (5, [-1.35, 0.0, 0.0]), (3, [0.08, 0.18, 0.12])], // Mano al mentón
        "presentar" => vec![(4, [-0.45, 0.0, 0.6]), (5, [-0.7, 0.0, 0.0]), (7, [-0.45, 0.0, -0.6]), (8, [-0.7, 0.0, 0.0])], // Brazos abiertos
        "asentir" => vec![(3, [0.2 * (u * std::f32::consts::PI * 4.0).sin(), 0.0, 0.0])], // Dice que sí
        "reverencia" => vec![(1, [0.5, 0.0, 0.0]), (3, [0.25, 0.0, 0.0]), (4, [-0.25, 0.0, 0.1]), (7, [-0.25, 0.0, -0.1])], // Inclinación de despedida
        "girar" => vec![(4, [0.0, 0.0, 0.45]), (7, [0.0, 0.0, -0.45])], // Brazos abiertos al girar
        _ => vec![],                                                 // Gesto desconocido
    };                                                               // Fin de los gestos
    for (i, m) in meta { let r = &mut c.arts[i].rot; for k in 0..3 { r[k] += (m[k] - r[k]) * w; } } // Mezcla por peso
    if g == "girar" { s(u) * std::f32::consts::TAU } else { 0.0 }    // Vuelta completa solo en girar
}                                                                    // Fin de gesto

pub fn caminar(c: &mut Cuerpo, fase: f32, w: f32) {                  // Mezcla el paso de caminata (w de 0 a 1)
    let s = fase.sin();                                              // Seno de la fase
    let meta = [(10, [-0.42 * s, 0.0, 0.0]), (13, [0.42 * s, 0.0, 0.0]), (11, [0.1 + 0.65 * (fase - 1.3).sin().max(0.0), 0.0, 0.0]), (14, [0.1 + 0.65 * (fase + std::f32::consts::PI - 1.3).sin().max(0.0), 0.0, 0.0]), (4, [0.32 * s, 0.0, 0.12]), (7, [-0.32 * s, 0.0, -0.12])]; // Piernas y brazos alternados
    for (i, m) in meta { let r = &mut c.arts[i].rot; for k in 0..3 { r[k] += (m[k] - r[k]) * w; } } // Mezcla por peso
}                                                                    // Fin de caminar

// LiDAR: sala simulada (o datos reales de un RPLIDAR) vista en 3D con letras

pub struct Lidar {                                                   // Estado del visor LiDAR
    pub puntos: Vec<(V3, f32)>,                                      // Punto en metros y distancia al sensor en metros
    pub por_altura: bool,                                            // Colorear por altura en vez de distancia
    pub sel: Option<usize>,                                          // Punto seleccionado con el mouse
    pub real: bool,                                                  // true si vienen de un sensor real
}                                                                    // Fin de Lidar

const SENSOR: V3 = [0.0, 0.8, 0.0];                                  // Sensor a 0,8 m del suelo

impl Lidar {                                                         // Funciones del LiDAR
    pub fn nuevo() -> Self { Lidar { puntos: Vec::new(), por_altura: false, sel: None, real: false } } // Visor vacío

    pub fn simular(&mut self, t: f32) {                              // Escaneo de 16 capas × 240 pasos (como un LiDAR 3D de 16 haces)
        self.puntos.clear();                                         // Borra el escaneo anterior
        let sala = sala_lidar(t);                                    // Sala en este instante
        for capa in 0..16 {                                          // Capas de −15° a +15°
            let el = (-15.0 + capa as f32 * 2.0).to_radians();      // Elevación del haz en rad
            for k in 0..240 {                                        // Pasos de 1,5° alrededor
                let az = k as f32 * 1.5f32.to_radians();             // Azimut en rad
                let d = [az.cos() * el.cos(), el.sin(), az.sin() * el.cos()]; // Dirección del haz
                let r = intersectar(SENSOR, d, &sala, 12.0).map(|g| g.t).unwrap_or(f32::INFINITY); // Distancia medida en metros (mismo mundo que se dibuja)
                if r < 12.0 { self.puntos.push((suma(SENSOR, escala(d, r)), r)); } // Guarda si hay retorno (alcance 12 m)
            }                                                        // Fin de los pasos
        }                                                            // Fin de las capas
    }                                                                // Fin de simular

    pub fn cargar_2d(&mut self, angulos: &[f64], mm: &[f64]) {       // Escaneo real 2D (RPLIDAR): un anillo a la altura del sensor
        self.puntos.clear();                                         // Borra lo anterior
        for (a, d) in angulos.iter().zip(mm) {                       // Recorre cada medición
            if !(*d > 0.0) { continue; }                             // Sin retorno
            let r = (*d / 1000.0) as f32;                            // Distancia en metros
            self.puntos.push(([r * (*a as f32).cos(), SENSOR[1], -r * (*a as f32).sin()], r)); // Punto en el plano del sensor
        }                                                            // Fin de las mediciones
        self.real = true;                                            // Marca que son datos reales
    }                                                                // Fin de cargar_2d

    pub fn dibujar(&self, e: &mut Escena, v: &Vista) {              // Suma la nube al buffer de escena, delante del mundo
        for (i, (p, r)) in self.puntos.iter().enumerate() {          // Recorre los puntos
            let Some((x, y, z)) = v.proyectar(*p) else { continue };   // Celda en pantalla
            let col = if self.por_altura { if p[1] < 0.03 { [60, 200, 90] } else { espectro(1.0 - p[1] / 2.6) } } else { espectro(r / 8.0) }; // Color por altura o por distancia
            let col = if self.sel == Some(i) { AMBAR } else { col };   // Punto elegido en ámbar
            let ch = if z < 3.0 { '@' } else if z < 5.5 { '*' } else if z < 8.0 { '+' } else { '.' }; // Más cerca = letra más gruesa
            e.punto(x, y, G { prof: z - 0.04, n: [0.0, 1.0, 0.0], col: col.map(|c| c as f32 / 255.0), luz: 1.0, id: 1 + i as u32, tipo: Tipo::Punto, fija: ch }); // Punto delante de la superficie que tocó
        }                                                            // Fin de los puntos
        if let Some((x, y, z)) = v.proyectar(SENSOR) { e.punto(x, y, G { prof: z - 0.2, n: [0.0, 1.0, 0.0], col: [1.0, 0.7, 0.28], luz: 1.0, id: 0, tipo: Tipo::Punto, fija: 'X' }); } // Sensor
    }                                                                // Fin de dibujar
}                                                                    // Fin de impl Lidar

// Brazo de 2 eslabones visto desde arriba (solo simulación)

pub struct Brazo {                                                   // Estado del brazo simulado
    pub q: [f32; 2],                                                 // Ángulos actuales en rad
    pub meta_q: [f32; 2],                                            // Ángulos meta en rad
    pub objetivo: [f32; 2],                                          // Punto pedido en metros
    pub alcanza: bool,                                               // Si el punto está al alcance
}                                                                    // Fin de Brazo

pub const L1: f32 = 0.35;                                            // Largo del primer eslabón en metros
pub const L2: f32 = 0.30;                                            // Largo del segundo eslabón en metros
pub const M_POR_COL: f32 = 0.012;                                    // Metros por columna de la terminal

impl Brazo {                                                         // Funciones del brazo
    pub fn nuevo() -> Self { Brazo { q: [0.6, 0.9], meta_q: [0.6, 0.9], objetivo: [0.3, 0.3], alcanza: true } } // Pose inicial

    pub fn apuntar(&mut self, x: f32, y: f32) {                      // Cinemática inversa hacia (x, y) en metros
        self.objetivo = [x, y];                                      // Guarda el punto
        let d2 = x * x + y * y;                                      // Distancia al cuadrado
        let c2 = (d2 - L1 * L1 - L2 * L2) / (2.0 * L1 * L2);         // Coseno del codo (ley del coseno)
        self.alcanza = c2.abs() <= 1.0;                              // Si el punto está al alcance
        let c2 = c2.clamp(-1.0, 1.0);                                // Limita para estirarse al máximo si no alcanza
        let q2 = c2.acos();                                          // Ángulo del codo en rad (codo arriba)
        let q1 = y.atan2(x) - (L2 * q2.sin()).atan2(L1 + L2 * q2.cos()); // Ángulo del hombro en rad
        self.meta_q = [q1, q2];                                      // Ángulos meta
    }                                                                // Fin de apuntar

    pub fn paso(&mut self, dt: f32) -> bool {                        // Avanza los ángulos a 1,5 rad/s; devuelve si se movió
        let mut movio = false;                                       // Si algo cambió
        for k in 0..2 { let e = self.meta_q[k] - self.q[k]; if e.abs() > 1e-3 { self.q[k] += e.clamp(-1.5 * dt, 1.5 * dt); movio = true; } } // Cada eje hacia su meta
        movio                                                        // Devuelve si se movió
    }                                                                // Fin de paso

    pub fn dibujar(&self, l: &mut Lienzo, a: Area) {                 // Dibuja el brazo visto desde arriba
        let (bx, by) = (a.x + a.w as i32 / 2, a.y + a.h as i32 - 4); // Base abajo al centro
        let celda = |p: [f32; 2]| (bx + (p[0] / M_POR_COL).round() as i32, by - (p[1] / M_POR_COL / 2.0).round() as i32); // Metros → celda
        for k in 0..120 {                                            // Borde del alcance máximo
            let ang = k as f32 / 120.0 * std::f32::consts::PI;       // Media vuelta en rad
            let (x, y) = celda([(L1 + L2) * ang.cos(), (L1 + L2) * ang.sin()]); // Punto del borde
            l.poner(x, y, '.', por(GRIS, 0.6));                      // Borde punteado
        }                                                            // Fin del borde
        let codo = [L1 * self.q[0].cos(), L1 * self.q[0].sin()];     // Codo en metros
        let punta = [codo[0] + L2 * (self.q[0] + self.q[1]).cos(), codo[1] + L2 * (self.q[0] + self.q[1]).sin()]; // Punta en metros
        l.linea(celda([0.0, 0.0]), celda(codo), '#', BLANCO);        // Primer eslabón
        l.linea(celda(codo), celda(punta), '#', [200, 205, 212]);    // Segundo eslabón
        for (p, ch) in [([0.0, 0.0], 'O'), (codo, 'O'), (punta, '@')] { let (x, y) = celda(p); l.poner(x, y, ch, ROJO); } // Articulaciones
        let (x, y) = celda(self.objetivo);                           // Celda del objetivo
        l.poner(x, y, 'x', if self.alcanza { TEAL } else { AMBAR }); // Objetivo (ámbar si no alcanza)
        l.texto(a.x + 2, a.y + 1, &format!("hombro {:6.1}°   codo {:6.1}°   punta ({:.2}, {:.2}) m", self.q[0].to_degrees(), self.q[1].to_degrees(), punta[0], punta[1]), BLANCO); // Ángulos y posición
        l.texto(a.x + 2, a.y + 2, if self.alcanza { "clic = nuevo objetivo · solo simulación, no mueve motores" } else { "fuera de alcance: se estira al máximo · solo simulación" }, GRIS); // Ayuda
    }                                                                // Fin de dibujar
}                                                                    // Fin de impl Brazo

// Pruebas

#[cfg(test)]                                                         // Solo al probar
mod pruebas {                                                        // Pruebas de las escenas
    use super::*;                                                    // Todo lo de arriba

    #[test]                                                          // Prueba
    fn el_brazo_llega_al_objetivo() {                                // La cinemática inversa es correcta
        let mut b = Brazo::nuevo();                                  // Brazo en su pose inicial
        b.apuntar(0.4, 0.25);                                        // Objetivo al alcance (0,47 m)
        for _ in 0..400 { b.paso(0.02); }                            // 8 s de simulación
        let x = L1 * b.q[0].cos() + L2 * (b.q[0] + b.q[1]).cos();    // Punta en x
        let y = L1 * b.q[0].sin() + L2 * (b.q[0] + b.q[1]).sin();    // Punta en y
        assert!((x - 0.4).abs() < 0.005 && (y - 0.25).abs() < 0.005); // Llega con error menor a 5 mm
    }                                                                // Fin de la prueba

    #[test]                                                          // Prueba
    fn el_lidar_ve_la_sala() {                                       // El escaneo simulado devuelve puntos dentro de la sala
        let mut l = Lidar::nuevo();                                  // Visor vacío
        l.simular(0.0);                                              // Un escaneo
        assert!(l.puntos.len() > 3000);                              // Casi todos los haces tienen retorno
        assert!(l.puntos.iter().all(|(p, _)| p[0].abs() <= 4.01 && p[2].abs() <= 3.01)); // Nada fuera de los muros
    }                                                                // Fin de la prueba
}                                                                    // Fin de las pruebas
