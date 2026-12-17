//! Motor de escena por celdas: cada celda guarda profundidad, normal, color y luz (un «G-buffer» de letras).
//! 1) el entorno se calcula con un rayo por celda (piso, muros, ventanas, terreno); 2) los cuerpos se suman como
//! puntos con prueba de profundidad; 3) una pasada final elige la letra: bordes con / \ | - según su dirección y
//! superficies con una rampa de 70 letras según la luz, con niebla por distancia.
//! Esa misma grilla de profundidad es un mapa del espacio: sirve para que una máquina sepa qué la rodea.

use crate::escenas::Area;                                            // Rectángulo de dibujo
use crate::lienzo::Lienzo;                                           // Grilla de celdas de la terminal
use crate::tres::*;                                                  // Vectores y cámara

// Rampa de 70 letras (de vacío a lleno)

const RAMPA: &[u8] = b" .'`^\",:;Il!i><~+_-?][}{1)(|\\/tfjrxnuvczXYUJCLQ0OZmwqpdbkhao*#MW&8%B@$"; // Densidad visual creciente

pub fn letra_rampa(l: f32) -> char {                                 // Letra según luz de 0 a 1
    RAMPA[((l.clamp(0.0, 1.0)) * (RAMPA.len() - 1) as f32).round() as usize] as char // Índice proporcional
}                                                                    // Fin de letra_rampa

// Materiales del entorno

#[derive(Clone, Copy, PartialEq)]                                    // Se copia y se compara
pub enum Patron { Liso, Baldosa(f32), Ladrillo, Ventana, Pasto }     // Dibujo de la superficie

#[derive(Clone, Copy)]                                               // Se copia libremente
pub struct Material { pub color: [f32; 3], pub patron: Patron, pub brillo: f32 } // Color (0 a 1), dibujo y luz propia

// Primitivas del entorno

#[derive(Clone, Copy)]                                               // Se copia libremente
pub enum Forma {                                                     // Formas que intersecta un rayo
    Caja { min: V3, max: V3 },                                       // Caja alineada (piso, muros, mesas), en metros
    Cilindro { cx: f32, cz: f32, r: f32, y0: f32, y1: f32 },         // Cilindro vertical (columnas, troncos, personas)
    Esfera { c: V3, r: f32 },                                        // Esfera (rocas, copas de árboles)
}                                                                    // Fin de Forma

#[derive(Clone, Copy)]                                               // Se copia libremente
pub struct Prim { pub forma: Forma, pub mat: Material, pub id: u32 } // Forma con su material y número de objeto

pub struct Golpe { pub t: f32, pub n: V3, pub mat: Material, pub id: u32 } // Resultado de un rayo: distancia (m), normal, material y objeto

pub fn intersectar(o: V3, d: V3, prims: &[Prim], tmax: f32) -> Option<Golpe> { // Primer objeto que toca el rayo
    let mut mejor: Option<Golpe> = None;                             // Más cercano encontrado
    let mut lim = tmax;                                              // Distancia máxima a considerar en metros
    for p in prims {                                                 // Recorre las formas
        let r = match p.forma {                                      // Intersección según la forma
            Forma::Caja { min, max } => {                            // Método de las placas
                let (mut t0, mut t1, mut eje, mut signo) = (0.0f32, lim, 0usize, 1.0f32); // Intervalo dentro y cara de entrada
                let mut fuera = false;                               // Si el rayo no toca la caja
                for k in 0..3 {                                      // Eje por eje
                    if d[k].abs() < 1e-7 { if o[k] < min[k] || o[k] > max[k] { fuera = true; } continue; } // Paralelo y fuera
                    let (a, b) = ((min[k] - o[k]) / d[k], (max[k] - o[k]) / d[k]); // Cortes con las dos placas
                    let (ent, sal) = if a < b { (a, b) } else { (b, a) }; // Entrada y salida
                    if ent > t0 { t0 = ent; eje = k; signo = if a < b { -1.0 } else { 1.0 }; } // Entrada más tardía (y su cara)
                    t1 = t1.min(sal);                                // Salida más temprana
                }                                                    // Fin de los ejes
                if fuera || t0 > t1 || t0 <= 1e-4 { None } else { let mut n = [0.0; 3]; n[eje] = signo; Some((t0, n)) } // Golpe con normal de la cara
            }                                                        // Fin de Caja
            Forma::Cilindro { cx, cz, r, y0, y1 } => {               // Cilindro vertical
                let (ox, oz) = (o[0] - cx, o[2] - cz);               // Origen relativo al eje
                let a = d[0] * d[0] + d[2] * d[2];                   // Coeficiente cuadrático
                let b = 2.0 * (ox * d[0] + oz * d[2]);               // Coeficiente lineal
                let c = ox * ox + oz * oz - r * r;                   // Coeficiente constante
                let disc = b * b - 4.0 * a * c;                      // Discriminante
                if a < 1e-7 || disc < 0.0 { None } else {           // Sin corte lateral
                    let t = (-b - disc.sqrt()) / (2.0 * a);          // Primer corte en metros
                    let y = o[1] + d[1] * t;                         // Altura del corte
                    if t > 1e-4 && y >= y0 && y <= y1 { Some((t, unitario([ox + d[0] * t, 0.0, oz + d[2] * t]))) } else { None } // Solo dentro de su altura
                }                                                    // Fin del corte
            }                                                        // Fin de Cilindro
            Forma::Esfera { c, r } => {                              // Esfera
                let oc = resta(o, c);                                // Origen relativo al centro
                let b = punto(oc, d);                                // Proyección sobre el rayo
                let disc = b * b - (punto(oc, oc) - r * r);          // Discriminante
                if disc < 0.0 { None } else { let t = -b - disc.sqrt(); if t > 1e-4 { Some((t, unitario(suma(oc, escala(d, t))))) } else { None } } // Primer corte y su normal
            }                                                        // Fin de Esfera
        };                                                           // Fin de la intersección
        if let Some((t, n)) = r { if t < lim { lim = t; mejor = Some(Golpe { t, n, mat: p.mat, id: p.id }); } } // Guarda si es más cercano
    }                                                                // Fin de las formas
    mejor                                                            // Devuelve el más cercano
}                                                                    // Fin de intersectar

// Terreno de alturas (lomas)

pub fn altura(x: f32, z: f32) -> f32 {                               // Altura del terreno en metros
    0.9 * (x * 0.23).sin() * (z * 0.19).cos() + 0.45 * (x * 0.51 + z * 0.37).sin() + 0.18 * (x * 1.3).cos() * (z * 1.1).sin() + 0.06 * (x * 3.1 + z * 2.7).sin() // Suma de ondas
}                                                                    // Fin de altura

pub fn normal_terreno(x: f32, z: f32) -> V3 {                        // Normal del terreno por diferencias
    let e = 0.05;                                                    // Paso en metros
    unitario([altura(x - e, z) - altura(x + e, z), 2.0 * e, altura(x, z - e) - altura(x, z + e)]) // Vector perpendicular a la pendiente
}                                                                    // Fin de normal_terreno

pub fn marchar_terreno(o: V3, d: V3, tmax: f32) -> Option<f32> {     // Avanza por el rayo hasta tocar el terreno
    let mut t = 0.05;                                                // Distancia recorrida en metros
    let mut previo = o[1] - altura(o[0], o[2]);                      // Altura sobre el terreno al partir
    while t < tmax {                                                 // Hasta el alcance máximo
        let p = suma(o, escala(d, t));                               // Punto actual
        let h = p[1] - altura(p[0], p[2]);                           // Altura sobre el terreno
        if h < 0.0 { return Some(t - 0.05 * t.max(1.0) * h / (h - previo)); } // Cruzó el suelo: interpola el punto exacto
        previo = h;                                                  // Recuerda la altura
        t += (0.05 * t.max(1.0)).min(h.max(0.03));                   // Pasos más largos a lo lejos
    }                                                                // Fin del avance
    None                                                             // No tocó el terreno
}                                                                    // Fin de marchar_terreno

// Buffer de la escena

#[derive(Clone, Copy, PartialEq)]                                    // Se copia y se compara
pub enum Tipo { Vacio, Entorno, Cuerpo, Punto }                      // Qué ocupa cada celda

#[derive(Clone, Copy)]                                               // Se copia libremente
pub struct G {                                                       // Datos de una celda
    pub prof: f32,                                                   // Distancia a la cámara en metros
    pub n: V3,                                                       // Normal de la superficie
    pub col: [f32; 3],                                               // Color ya iluminado (0 a 1)
    pub luz: f32,                                                    // Luz de 0 a 1 (elige la letra)
    pub id: u32,                                                     // Objeto (para el mouse)
    pub tipo: Tipo,                                                  // Qué hay
    pub fija: char,                                                  // Letra fija (puntos del LiDAR, rasgos), '\0' = elegir
}                                                                    // Fin de G

pub const VACIA: G = G { prof: f32::INFINITY, n: [0.0, 1.0, 0.0], col: [0.0; 3], luz: 0.0, id: 0, tipo: Tipo::Vacio, fija: '\0' }; // Celda sin nada

pub struct Escena {                                                  // Buffer de una zona de la pantalla
    pub a: Area,                                                     // Zona en la terminal
    pub g: Vec<G>,                                                   // Una entrada por celda
    pub niebla: [f32; 3],                                            // Color de la niebla
    pub densidad: f32,                                               // Densidad de la niebla por metro
}                                                                    // Fin de Escena

pub const SOL: V3 = [0.45, 0.8, 0.4];                                // Dirección de la luz principal (sin normalizar)

impl Escena {                                                        // Funciones del buffer
    pub fn nueva(a: Area, niebla: [f32; 3], densidad: f32) -> Self { Escena { a, g: vec![VACIA; a.w * a.h], niebla, densidad } } // Buffer vacío

    pub fn entorno(&mut self, v: &Vista, prims: &[Prim], terreno: bool, sombras: &[(f32, f32, f32)], haz: Option<(f32, f32)>) { // Un rayo por celda para el entorno
        let sol = unitario(SOL);                                     // Luz principal
        for y in 0..self.a.h {                                       // Filas
            for x in 0..self.a.w {                                   // Columnas
                let d = v.rayo(x as f32, y as f32);                  // Rayo de la celda
                let mut golpe = intersectar(v.pos, d, prims, 60.0);  // Objetos del entorno
                if terreno {                                         // Si hay lomas
                    let tmax = golpe.as_ref().map(|g| g.t).unwrap_or(60.0); // No buscar más allá del objeto
                    if let Some(t) = marchar_terreno(v.pos, d, tmax) { let p = suma(v.pos, escala(d, t)); golpe = Some(Golpe { t, n: normal_terreno(p[0], p[2]), mat: Material { color: [0.36, 0.5, 0.3], patron: Patron::Pasto, brillo: 0.0 }, id: 2 }); } // Toca el suelo
                }                                                    // Fin del terreno
                let celda = &mut self.g[y * self.a.w + x];           // Celda a llenar
                let mut glow = 0.0;                                  // Luz del haz del proyector
                if let Some((bx, bz)) = haz {                        // Haz de luz vertical (volumétrico)
                    let (ox, oz) = (v.pos[0] - bx, v.pos[2] - bz);   // Cámara relativa al eje
                    let a2 = d[0] * d[0] + d[2] * d[2];              // Parte horizontal del rayo
                    let tc = if a2 > 1e-6 { -(ox * d[0] + oz * d[2]) / a2 } else { 0.0 }; // Punto del rayo más cercano al eje
                    let dist = ((ox + d[0] * tc).powi(2) + (oz + d[2] * tc).powi(2)).sqrt(); // Distancia al eje en metros
                    let yc = v.pos[1] + d[1] * tc;                   // Altura en ese punto
                    let antes = golpe.as_ref().map(|g| tc < g.t).unwrap_or(true); // El haz está delante de la pared
                    if dist < 0.45 && yc > 0.0 && yc < 2.2 && tc > 0.0 && antes { glow = 0.32 * (1.0 - dist / 0.45).powf(0.7) * (1.0 - yc / 2.2).powf(1.3); } // Brillo según cercanía y altura
                }                                                    // Fin del haz
                let Some(gp) = golpe else {                          // Nada: cielo o vacío oscuro
                    let k = 1.0 - (y as f32 / self.a.h as f32);      // Más claro arriba
                    *celda = G { col: [0.05 + 0.04 * k, 0.06 + 0.05 * k, 0.09 + 0.08 * k], luz: 0.05 + 0.06 * k + glow, tipo: Tipo::Entorno, prof: 80.0, ..VACIA }; // Fondo con degradado
                    if glow > 0.0 { celda.col = [celda.col[0] + glow * 0.15, celda.col[1] + glow * 0.9, celda.col[2] + glow * 0.8]; } // Haz sobre el fondo
                    continue;                                        // Siguiente celda
                };                                                   // Fin del vacío
                let p = suma(v.pos, escala(d, gp.t));                // Punto tocado en metros
                let lamb = punto(gp.n, sol).max(0.0);                // Luz directa
                let mut sombra = 1.0f32;                             // Sombra de los cuerpos sobre el piso
                for &(sx, sz, r) in sombras { let dd = ((p[0] - sx).powi(2) + (p[2] - sz).powi(2)) / (r * r); if gp.n[1] > 0.7 { sombra *= 1.0 - 0.6 * (-dd).exp(); } } // Mancha de sombra suave
                let mut luz = (0.16 + 0.72 * lamb) * sombra + gp.mat.brillo; // Luz total
                let (u, w) = (p[0], p[2]);                           // Coordenadas para los dibujos
                let mut fija = '\0';                                 // Letra fija del dibujo
                match gp.mat.patron {                                // Dibujo de la superficie
                    Patron::Baldosa(lado) => {                       // Baldosas de «lado» metros
                        let (fu, fw) = ((u / lado).rem_euclid(1.0), (w / lado).rem_euclid(1.0)); // Posición dentro de la baldosa
                        let bu = fu < 0.05 || fu > 0.95; let bw = fw < 0.05 || fw > 0.95; // Cerca de una junta
                        if bu && bw { fija = '+'; } else if bw { fija = '-'; } else if bu { fija = '|'; } else { luz *= 0.92 + 0.08 * ((u * 3.0).sin() * (w * 2.0).cos()); } // Juntas y leve textura
                    }                                                // Fin de baldosa
                    Patron::Ladrillo => {                            // Muro de bloques de 0,6 × 0,25 m
                        let fila = (p[1] / 0.25).floor();            // Fila del bloque
                        let h = (if gp.n[0].abs() > 0.5 { w } else { u } + fila * 0.3) / 0.6; // Posición horizontal desplazada por fila
                        if (p[1] / 0.25).rem_euclid(1.0) < 0.08 { fija = '_'; } else if h.rem_euclid(1.0) < 0.05 { fija = '|'; } // Juntas
                    }                                                // Fin de ladrillo
                    Patron::Ventana => {                             // Ventana con marcos (luz propia)
                        let (fu, fy) = ((u * 2.5).rem_euclid(1.0), (p[1] * 2.5).rem_euclid(1.0)); // Paños de 0,4 m
                        if fu < 0.08 || fy < 0.08 { fija = if fu < 0.08 { '|' } else { '=' }; luz *= 0.45; } // Marcos más oscuros
                    }                                                // Fin de ventana
                    Patron::Pasto => { luz *= 0.85 + 0.25 * ((u * 7.1).sin() * (w * 6.3).cos()).abs(); } // Variación del pasto
                    Patron::Liso => {}                               // Sin dibujo
                }                                                    // Fin del dibujo
                let base = gp.mat.color;                             // Color del material
                let mut col = [base[0] * luz, base[1] * luz, base[2] * luz]; // Color iluminado
                col = [col[0] + glow * 0.15, col[1] + glow * 0.9, col[2] + glow * 0.8]; // Suma el haz del proyector
                *celda = G { prof: gp.t, n: gp.n, col, luz: luz + glow, id: gp.id, tipo: Tipo::Entorno, fija }; // Guarda la celda
            }                                                        // Fin de columnas
        }                                                            // Fin de filas
    }                                                                // Fin de entorno

    pub fn punto(&mut self, x: i32, y: i32, g: G) -> bool {          // Suma un punto con prueba de profundidad
        if x < 0 || y < 0 || x as usize >= self.a.w || y as usize >= self.a.h { return false; } // Fuera de la zona
        let c = &mut self.g[y as usize * self.a.w + x as usize];     // Celda
        if g.prof >= c.prof { return false; }                        // Hay algo más cerca
        *c = g;                                                      // Reemplaza
        true                                                         // Se dibujó
    }                                                                // Fin de punto

    pub fn rellenar(&mut self) {                                     // Tapa huecos de una celda dentro de los cuerpos
        let (w, h) = (self.a.w, self.a.h);                           // Tamaño
        for y in 1..h.saturating_sub(1) { for x in 1..w.saturating_sub(1) { // Celdas interiores
            let i = y * w + x;                                       // Índice
            if self.g[i].tipo == Tipo::Cuerpo { continue; }          // Ya es cuerpo
            for (a, b) in [(i - 1, i + 1), (i - w, i + w)] {         // Vecinos horizontales y verticales
                let (ga, gb) = (self.g[a], self.g[b]);               // Los dos vecinos
                if ga.tipo == Tipo::Cuerpo && gb.tipo == Tipo::Cuerpo && (ga.prof - gb.prof).abs() < 0.15 && ga.prof < self.g[i].prof { // Hueco entre dos puntos del mismo cuerpo
                    let mut m = ga; m.prof = (ga.prof + gb.prof) * 0.5; m.luz = (ga.luz + gb.luz) * 0.5; m.fija = '\0'; self.g[i] = m; break; // Promedio de los vecinos
                }                                                    // Fin del hueco
            }                                                        // Fin de los vecinos
        } }                                                          // Fin de las celdas
    }                                                                // Fin de rellenar

    pub fn volcar(&self, l: &mut Lienzo) {                           // Elige letra y color de cada celda y las pasa al lienzo
        let (w, h) = (self.a.w, self.a.h);                           // Tamaño
        let prof = |x: usize, y: usize| self.g[y * w + x].prof.min(80.0); // Profundidad acotada
        for y in 0..h { for x in 0..w {                              // Recorre las celdas
            let c = self.g[y * w + x];                               // Celda
            let niebla = 1.0 - (-c.prof.min(80.0) * self.densidad).exp(); // Cuánta niebla según la distancia
            let mezcla = |v: f32, n: f32| (v * (1.0 - niebla) + n * niebla).clamp(0.0, 1.0); // Color con niebla
            let col = [mezcla(c.col[0], self.niebla[0]), mezcla(c.col[1], self.niebla[1]), mezcla(c.col[2], self.niebla[2])]; // Color final
            let mut ch = c.fija;                                     // Letra fija si la hay
            let luz = (c.luz * (1.0 - niebla * 0.6) * 0.95).clamp(0.0, 1.0); // Luz que llega a la cámara
            if ch == '\0' && x > 0 && y > 0 && x + 1 < w && y + 1 < h && c.tipo != Tipo::Punto { // Bordes y trazos según la forma
                let (dl, dr, du, dd) = (prof(x - 1, y), prof(x + 1, y), prof(x, y - 1), prof(x, y + 1)); // Vecinos
                let gx = (dr - dl) / c.prof.max(0.3);                // Cambio relativo en horizontal
                let gy = (dd - du) / c.prof.max(0.3);                // Cambio relativo en vertical
                let nv = [self.g[y * w + x + 1].n, self.g[(y + 1) * w + x].n]; // Normales vecinas
                let quiebre = nv.iter().any(|n| punto(*n, c.n) < 0.75); // Esquina (cambio de normal)
                let ang = (gy * 2.0).atan2(gx).rem_euclid(std::f32::consts::PI); // Dirección del cambio (celdas el doble de altas)
                let familia = ((ang / std::f32::consts::FRAC_PI_4).round() as usize) % 4; // 0 = cambia en horizontal … 2 = en vertical
                if gx.abs() + gy.abs() > 0.35 || quiebre {           // Borde marcado: trazo perpendicular al cambio
                    ch = ['|', '/', '-', '\\'][familia];             // Letra del borde
                } else if gx.abs() + gy.abs() > 0.012 && c.tipo == Tipo::Entorno { // Superficie inclinada: trazos que siguen la forma
                    const TRAZOS: [[char; 6]; 4] = [[' ', '.', ':', '!', '|', 'H'], [' ', '.', ',', '/', '7', '#'], [' ', '.', '-', '=', 'z', '#'], [' ', '`', '\'', '\\', 'Y', '#']]; // Familias por dirección, de poca a mucha luz
                    ch = TRAZOS[familia][(luz * 5.0).round() as usize];       // Trazo a lo largo de la superficie (perpendicular al cambio)
                }                                                    // Fin de la elección
            }                                                        // Fin de la búsqueda
            if ch == '\0' { ch = letra_rampa(luz); }                 // Superficie de frente: letra según la luz
            let fg = col.map(|v| (v.powf(0.8) * 255.0 * 1.25).min(255.0) as u8); // Color de la letra (realzado)
            let bg = col.map(|v| (v * 255.0 * 0.22) as u8 + 6);      // Fondo tenue del mismo color (da volumen)
            let (px, py) = (self.a.x + x as i32, self.a.y + y as i32); // Posición en la terminal
            l.poner(px, py, ch, fg);                                 // Letra
            l.fondo(px, py, 1, 1, bg);                               // Fondo
            if let Some(i) = l.indice_pub(px, py) { l.id[i] = c.id; } // Objeto bajo la celda
        } }                                                          // Fin de las celdas
    }                                                                // Fin de volcar
}                                                                    // Fin de impl Escena
