//! 3D por procesador para la terminal: vectores, giros, cámara en órbita y el cuerpo de Emily (diseño original).
//! El cuerpo se arma con elipsoides muestreados como puntos con normal; cada punto se proyecta a una celda.

// Vectores y matrices de 3 × 3

pub type V3 = [f32; 3];                                              // Vector x, y, z en metros

pub fn suma(a: V3, b: V3) -> V3 { [a[0] + b[0], a[1] + b[1], a[2] + b[2]] } // a + b
pub fn resta(a: V3, b: V3) -> V3 { [a[0] - b[0], a[1] - b[1], a[2] - b[2]] } // a − b
pub fn escala(a: V3, k: f32) -> V3 { [a[0] * k, a[1] * k, a[2] * k] } // a × k
pub fn punto(a: V3, b: V3) -> f32 { a[0] * b[0] + a[1] * b[1] + a[2] * b[2] } // Producto punto
pub fn cruz(a: V3, b: V3) -> V3 { [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]] } // Producto cruz
pub fn unitario(a: V3) -> V3 { let n = punto(a, a).sqrt().max(1e-6); escala(a, 1.0 / n) } // Vector de largo 1

#[derive(Clone, Copy)]                                               // Se copia libremente
pub struct M3(pub [[f32; 3]; 3]);                                    // Matriz de giro por filas

impl M3 {                                                            // Funciones de la matriz
    pub fn x(a: f32) -> M3 { let (s, c) = a.sin_cos(); M3([[1.0, 0.0, 0.0], [0.0, c, -s], [0.0, s, c]]) } // Giro en x de a rad
    pub fn y(a: f32) -> M3 { let (s, c) = a.sin_cos(); M3([[c, 0.0, s], [0.0, 1.0, 0.0], [-s, 0.0, c]]) } // Giro en y de a rad
    pub fn z(a: f32) -> M3 { let (s, c) = a.sin_cos(); M3([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]]) } // Giro en z de a rad
    pub fn euler(r: V3) -> M3 { M3::x(r[0]).por(&M3::y(r[1])).por(&M3::z(r[2])) } // Orden X·Y·Z (igual que three.js)
    pub fn por(&self, b: &M3) -> M3 {                                // Producto de matrices
        let mut m = [[0.0; 3]; 3];                                   // Resultado
        for i in 0..3 { for j in 0..3 { m[i][j] = (0..3).map(|k| self.0[i][k] * b.0[k][j]).sum(); } } // Fila por columna
        M3(m)                                                        // Devuelve la matriz
    }                                                                // Fin de por
    pub fn aplica(&self, v: V3) -> V3 {                              // Gira un vector
        [punto(self.0[0], v), punto(self.0[1], v), punto(self.0[2], v)] // Cada fila por el vector
    }                                                                // Fin de aplica
}                                                                    // Fin de impl M3

// Cámara en órbita alrededor de un centro

pub struct Camara {                                                  // Cámara que gira alrededor de un punto
    pub az: f32,                                                     // Ángulo horizontal en rad
    pub el: f32,                                                     // Elevación en rad
    pub dist: f32,                                                   // Distancia al centro en metros
    pub centro: V3,                                                  // Punto que mira en metros
    pub fov: f32,                                                    // Campo de visión vertical en rad
}                                                                    // Fin de Camara

pub struct Vista {                                                   // Cámara lista para proyectar un cuadro
    pub pos: V3,                                                     // Posición de la cámara en metros
    der: V3, arr: V3, fre: V3,                                       // Ejes derecha, arriba y frente
    f: f32, cx: f32, cy: f32,                                        // Escala y centro de la pantalla en celdas
}                                                                    // Fin de Vista

impl Camara {                                                        // Funciones de la cámara
    pub fn vista(&self, ancho: usize, alto: usize) -> Vista {        // Prepara la proyección para un tamaño de pantalla
        let pos = suma(self.centro, [self.dist * self.az.sin() * self.el.cos(), self.dist * self.el.sin(), self.dist * self.az.cos() * self.el.cos()]); // Posición en la esfera
        let fre = unitario(resta(self.centro, pos));                 // Hacia dónde mira
        let der = unitario(cruz(fre, [0.0, 1.0, 0.0]));              // Derecha de la cámara
        let arr = cruz(der, fre);                                    // Arriba de la cámara
        let f = alto as f32 * 0.5 / (self.fov * 0.5).tan();          // Celdas por unidad a distancia 1
        Vista { pos, der, arr, fre, f, cx: ancho as f32 * 0.5, cy: alto as f32 * 0.5 } // Vista lista
    }                                                                // Fin de vista
}                                                                    // Fin de impl Camara

impl Vista {                                                         // Funciones de la vista
    pub fn proyectar(&self, p: V3) -> Option<(i32, i32, f32)> {      // Punto 3D → columna, fila y distancia
        let d = resta(p, self.pos);                                  // Vector desde la cámara
        let z = punto(d, self.fre);                                  // Distancia hacia adelante en metros
        if z < 0.05 { return None; }                                 // Detrás de la cámara
        let x = self.cx + punto(d, self.der) / z * self.f * 2.0;     // Columna (las celdas son el doble de altas que anchas)
        let y = self.cy - punto(d, self.arr) / z * self.f;           // Fila
        Some((x.round() as i32, y.round() as i32, z))                // Celda y distancia
    }                                                                // Fin de proyectar
    pub fn hacia_camara(&self, p: V3) -> V3 { unitario(resta(self.pos, p)) } // Dirección del punto a la cámara
    pub fn rayo(&self, x: f32, y: f32) -> V3 {                       // Dirección del rayo que pasa por la celda (x, y)
        unitario(suma(self.fre, suma(escala(self.der, (x - self.cx) / (self.f * 2.0)), escala(self.arr, -(y - self.cy) / self.f)))) // Frente + desvío horizontal + desvío vertical
    }                                                                // Fin de rayo
}                                                                    // Fin de impl Vista

// Cuerpo de Emily: 16 articulaciones y 14 piezas

pub struct Articulacion {                                            // Una articulación del esqueleto
    pub nombre: &'static str,                                        // Nombre visible
    pub padre: Option<usize>,                                        // Articulación de la que cuelga
    pub off: V3,                                                     // Posición respecto al padre en metros
    pub rot: V3,                                                     // Ángulos actuales en rad
}                                                                    // Fin de Articulacion

pub struct Pieza {                                                   // Una pieza del cuerpo (elipsoide)
    pub art: usize,                                                  // Articulación que la mueve
    pub puntos: Vec<(V3, V3)>,                                       // Puntos de la superficie y sus normales, en metros
    pub rasgo: bool,                                                 // true = pelo (color propio)
}                                                                    // Fin de Pieza

pub struct Cuerpo {                                                  // Esqueleto más piezas
    pub arts: Vec<Articulacion>,                                     // Articulaciones
    pub piezas: Vec<Pieza>,                                          // Piezas
    pub pos: V3,                                                     // Posición en el suelo en metros
    pub yaw: f32,                                                    // Giro del cuerpo en rad
}                                                                    // Fin de Cuerpo

fn elipsoide(centro: V3, r: V3, densidad: f32) -> Vec<(V3, V3)> {   // Puntos repartidos en la superficie de un elipsoide
    let area = 4.0 * std::f32::consts::PI * ((r[0] * r[1]).powf(1.6) + (r[0] * r[2]).powf(1.6) + (r[1] * r[2]).powf(1.6) / 3.0).powf(1.0 / 1.6); // Área aproximada en m²
    let n = ((area * densidad) as usize).clamp(40, 3000);            // Cantidad de puntos según el área
    let oro = std::f32::consts::PI * (3.0 - 5f32.sqrt());            // Ángulo áureo en rad (reparto parejo)
    (0..n).map(|i| {                                                 // Recorre cada punto (espiral de Fibonacci)
        let y = 1.0 - 2.0 * (i as f32 + 0.5) / n as f32;             // Altura en la esfera unitaria
        let rr = (1.0 - y * y).sqrt();                               // Radio a esa altura
        let a = oro * i as f32;                                      // Ángulo alrededor del eje en rad
        let u = [a.cos() * rr, y, a.sin() * rr];                     // Punto en la esfera unitaria
        let p = [centro[0] + u[0] * r[0], centro[1] + u[1] * r[1], centro[2] + u[2] * r[2]]; // Punto en el elipsoide
        let nrm = unitario([u[0] / r[0], u[1] / r[1], u[2] / r[2]]); // Normal del elipsoide
        (p, nrm)                                                     // Punto con su normal
    }).collect()                                                     // Lista de puntos
}                                                                    // Fin de elipsoide

impl Cuerpo {                                                        // Funciones del cuerpo
    pub fn nuevo() -> Self {                                         // Arma a Emily (1,75 m)
        let a = |nombre, padre, off| Articulacion { nombre, padre, off, rot: [0.0; 3] }; // Atajo para crear articulaciones
        let arts = vec![                                             // Esqueleto
            a("cadera", None, [0.0, 1.03, 0.0]),                     // 0 cadera a 1,03 m (flota 5 cm)
            a("columna", Some(0), [0.0, 0.06, 0.0]),                 // 1 columna
            a("cuello", Some(1), [0.0, 0.44, 0.0]),                  // 2 cuello
            a("cabeza", Some(2), [0.0, 0.11, 0.0]),                  // 3 cabeza
            a("hombro izq", Some(1), [0.175, 0.41, 0.0]),            // 4 hombro izquierdo
            a("codo izq", Some(4), [0.0, -0.28, 0.0]),               // 5 codo izquierdo
            a("muñeca izq", Some(5), [0.0, -0.245, 0.0]),            // 6 muñeca izquierda
            a("hombro der", Some(1), [-0.175, 0.41, 0.0]),           // 7 hombro derecho
            a("codo der", Some(7), [0.0, -0.28, 0.0]),               // 8 codo derecho
            a("muñeca der", Some(8), [0.0, -0.245, 0.0]),            // 9 muñeca derecha
            a("cadera izq", Some(0), [0.088, -0.07, 0.0]),           // 10 cadera izquierda
            a("rodilla izq", Some(10), [0.0, -0.45, 0.0]),           // 11 rodilla izquierda
            a("tobillo izq", Some(11), [0.0, -0.42, 0.0]),           // 12 tobillo izquierdo
            a("cadera der", Some(0), [-0.088, -0.07, 0.0]),          // 13 cadera derecha
            a("rodilla der", Some(13), [0.0, -0.45, 0.0]),           // 14 rodilla derecha
            a("tobillo der", Some(14), [0.0, -0.42, 0.0]),           // 15 tobillo derecho
        ];                                                           // Fin del esqueleto
        let d = 3600.0;                                              // Puntos por m² de superficie
        let p = |art, c, r, rasgo| Pieza { art, puntos: elipsoide(c, r, d), rasgo }; // Atajo para crear piezas
        let mut piezas = vec![                                       // Piezas del cuerpo
            p(0, [0.0, -0.02, 0.0], [0.155, 0.1, 0.105], false),     // Pelvis
            p(1, [0.0, 0.1, 0.0], [0.118, 0.11, 0.082], false),      // Cintura
            p(1, [0.0, 0.3, 0.0], [0.165, 0.14, 0.095], false),      // Pecho y hombros
            p(2, [0.0, 0.05, 0.0], [0.04, 0.065, 0.04], false),      // Cuello
            p(3, [0.0, 0.095, 0.0], [0.085, 0.11, 0.096], false),    // Cabeza
            p(3, [0.0, 0.13, -0.025], [0.094, 0.1, 0.1], true),      // Pelo (casco)
            p(3, [0.0, 0.0, -0.12], [0.032, 0.17, 0.032], true),     // Cola de pelo
        ];                                                           // Fin del tronco
        for (h, c, m, ca, ro, t) in [(4, 5, 6, 10, 11, 12), (7, 8, 9, 13, 14, 15)] { // Brazos y piernas de cada lado
            piezas.push(p(h, [0.0, -0.14, 0.0], [0.046, 0.155, 0.046], false)); // Brazo
            piezas.push(p(c, [0.0, -0.12, 0.0], [0.036, 0.135, 0.036], false)); // Antebrazo
            piezas.push(p(m, [0.0, -0.07, 0.0], [0.025, 0.075, 0.042], false)); // Mano
            piezas.push(p(ca, [0.0, -0.22, 0.0], [0.072, 0.245, 0.072], false)); // Muslo
            piezas.push(p(ro, [0.0, -0.21, 0.0], [0.05, 0.225, 0.05], false)); // Pantorrilla
            piezas.push(p(t, [0.0, -0.03, 0.05], [0.04, 0.032, 0.105], false)); // Pie
        }                                                            // Fin de los dos lados
        Cuerpo { arts, piezas, pos: [0.0; 3], yaw: 0.0 }             // Cuerpo listo
    }                                                                // Fin de nuevo

    pub fn mundo(&self) -> Vec<(M3, V3)> {                           // Giro y posición en el mundo de cada articulación
        let raiz = M3::y(self.yaw);                                  // Giro del cuerpo completo
        let mut m: Vec<(M3, V3)> = Vec::with_capacity(self.arts.len()); // Resultado
        for a in &self.arts {                                        // Recorre en orden (el padre siempre va antes)
            let (rp, pp) = match a.padre { Some(i) => m[i], None => (raiz, self.pos) }; // Giro y posición del padre
            let pos = suma(pp, rp.aplica(a.off));                    // Posición de la articulación
            m.push((rp.por(&M3::euler(a.rot)), pos));                // Giro acumulado y posición
        }                                                            // Fin del recorrido
        m                                                            // Devuelve todo
    }                                                                // Fin de mundo
}                                                                    // Fin de impl Cuerpo
