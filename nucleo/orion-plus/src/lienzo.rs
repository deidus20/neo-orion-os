//! Lienzo de celdas: una letra con color por celda, con profundidad para 3D y envío a la terminal solo de lo que cambió.
//! Esto es lo que hace que Neo Orión Plus gaste poco: un cuadro quieto no manda nada a la pantalla.

use std::io::{self, Write};                                          // Escribir en la terminal

// Una celda de la pantalla

#[derive(Clone, Copy, PartialEq)]                                    // Se copia y se compara para saber si cambió
pub struct Celda {                                                   // Lo que hay en una posición de la terminal
    pub c: char,                                                     // Letra
    pub fg: [u8; 3],                                                 // Color de la letra en RGB
    pub bg: [u8; 3],                                                 // Color de fondo en RGB
}                                                                    // Fin de Celda

pub const FONDO: [u8; 3] = [10, 11, 13];                             // Fondo gris casi negro de Neo Orión
pub const VACIA: Celda = Celda { c: ' ', fg: [200, 200, 200], bg: FONDO }; // Celda en blanco

// Cómo se mandan los colores

#[derive(Clone, Copy, PartialEq)]                                    // Se copia y se compara
pub enum Colores {                                                   // Capacidad de color de la terminal
    Reales,                                                          // 16 millones de colores (COLORTERM=truecolor)
    De256,                                                           // Paleta de 256 colores
}                                                                    // Fin de Colores

fn a256(c: [u8; 3]) -> u8 {                                          // Convierte RGB al color más cercano de 256
    let n = |v: u8| ((v as u16 * 5 + 127) / 255) as u8;              // Nivel de 0 a 5 de cada canal
    16 + 36 * n(c[0]) + 6 * n(c[1]) + n(c[2])                        // Índice del cubo de colores
}                                                                    // Fin de a256

// El lienzo completo

pub struct Lienzo {                                                  // Grilla de celdas con buffers auxiliares
    pub ancho: usize,                                                // Columnas
    pub alto: usize,                                                 // Filas
    pub celdas: Vec<Celda>,                                          // Cuadro que se está dibujando
    pub prof: Vec<f32>,                                              // Distancia a la cámara por celda en metros (3D)
    pub id: Vec<u32>,                                                // Qué objeto ocupa cada celda (para seleccionar con el mouse)
    previo: Vec<Celda>,                                              // Cuadro que ya está en la terminal
    pub colores: Colores,                                            // Capacidad de color
    pub enviadas: usize,                                             // Celdas enviadas en el último cuadro
}                                                                    // Fin de Lienzo

impl Lienzo {                                                        // Funciones del lienzo
    pub fn nuevo(ancho: usize, alto: usize, colores: Colores) -> Self { // Crea un lienzo vacío
        let n = ancho * alto;                                        // Cantidad de celdas
        Lienzo { ancho, alto, celdas: vec![VACIA; n], prof: vec![f32::INFINITY; n], id: vec![0; n], previo: vec![Celda { c: '\0', ..VACIA }; n], colores, enviadas: 0 } // Todo en blanco (previo inválido para forzar el primer envío)
    }                                                                // Fin de nuevo

    pub fn limpiar(&mut self) {                                      // Deja el cuadro en blanco
        self.celdas.fill(VACIA);                                     // Celdas vacías
        self.prof.fill(f32::INFINITY);                               // Sin profundidad
        self.id.fill(0);                                             // Sin objetos
    }                                                                // Fin de limpiar

    fn indice(&self, x: i32, y: i32) -> Option<usize> {              // Posición en el arreglo, si está dentro
        if x < 0 || y < 0 || x as usize >= self.ancho || y as usize >= self.alto { return None; } // Fuera de la pantalla
        Some(y as usize * self.ancho + x as usize)                   // Índice fila por columna
    }                                                                // Fin de indice

    pub fn poner(&mut self, x: i32, y: i32, c: char, fg: [u8; 3]) {  // Escribe una letra sin cambiar el fondo
        if let Some(i) = self.indice(x, y) { self.celdas[i].c = c; self.celdas[i].fg = fg; } // Solo si está dentro
    }                                                                // Fin de poner

    pub fn fondo(&mut self, x: i32, y: i32, w: i32, h: i32, bg: [u8; 3]) { // Pinta el fondo de un rectángulo
        for yy in y..y + h { for xx in x..x + w { if let Some(i) = self.indice(xx, yy) { self.celdas[i].bg = bg; } } } // Celda por celda
    }                                                                // Fin de fondo

    pub fn texto(&mut self, x: i32, y: i32, s: &str, fg: [u8; 3]) -> i32 { // Escribe un texto y devuelve su ancho
        let mut n = 0;                                               // Columnas usadas
        for c in s.chars() { self.poner(x + n, y, c, fg); n += 1; }  // Letra por letra
        n                                                            // Ancho escrito
    }                                                                // Fin de texto

    pub fn linea(&mut self, a: (i32, i32), b: (i32, i32), c: char, fg: [u8; 3]) { // Línea recta entre dos celdas (Bresenham)
        let (mut x, mut y) = a;                                      // Punto actual
        let dx = (b.0 - a.0).abs();                                  // Distancia en x
        let dy = -(b.1 - a.1).abs();                                 // Distancia en y (negativa)
        let sx = if a.0 < b.0 { 1 } else { -1 };                     // Sentido en x
        let sy = if a.1 < b.1 { 1 } else { -1 };                     // Sentido en y
        let mut e = dx + dy;                                         // Error acumulado
        loop {                                                       // Avanza celda por celda
            self.poner(x, y, c, fg);                                 // Pinta la celda
            if x == b.0 && y == b.1 { break; }                       // Llegó al final
            let e2 = 2 * e;                                          // Doble del error
            if e2 >= dy { e += dy; x += sx; }                        // Paso en x
            if e2 <= dx { e += dx; y += sy; }                        // Paso en y
        }                                                            // Fin del recorrido
    }                                                                // Fin de linea

    pub fn indice_pub(&self, x: i32, y: i32) -> Option<usize> { self.indice(x, y) } // Índice de una celda (para el motor de escena)

    pub fn id_en(&self, x: i32, y: i32) -> u32 {                     // Objeto bajo una celda (0 = nada)
        self.indice(x, y).map(|i| self.id[i]).unwrap_or(0)           // Lee el buffer de objetos
    }                                                                // Fin de id_en

    pub fn volcar(&mut self, s: &mut impl Write) -> io::Result<()> { // Manda a la terminal solo las celdas que cambiaron
        let mut buf = String::with_capacity(8192);                   // Texto a enviar de una vez
        let mut ult_fg = None;                                       // Último color de letra enviado
        let mut ult_bg = None;                                       // Último color de fondo enviado
        let mut cursor: Option<usize> = None;                        // Dónde quedó el cursor
        self.enviadas = 0;                                           // Contador de celdas enviadas
        for i in 0..self.celdas.len() {                              // Recorre todas las celdas
            let c = self.celdas[i];                                  // Celda nueva
            if c == self.previo[i] { continue; }                     // Igual que antes: no se manda nada
            if cursor != Some(i) {                                   // Si el cursor no está aquí, se mueve
                buf.push_str(&format!("\x1b[{};{}H", i / self.ancho + 1, i % self.ancho + 1)); // Mover cursor (fila;columna)
            }                                                        // Fin del movimiento
            if ult_fg != Some(c.fg) {                                // Cambió el color de letra
                match self.colores {                                 // Según la terminal
                    Colores::Reales => buf.push_str(&format!("\x1b[38;2;{};{};{}m", c.fg[0], c.fg[1], c.fg[2])), // Color exacto
                    Colores::De256 => buf.push_str(&format!("\x1b[38;5;{}m", a256(c.fg))), // Color aproximado
                }                                                    // Fin del color de letra
                ult_fg = Some(c.fg);                                 // Recuerda el color
            }                                                        // Fin del cambio
            if ult_bg != Some(c.bg) {                                // Cambió el fondo
                match self.colores {                                 // Según la terminal
                    Colores::Reales => buf.push_str(&format!("\x1b[48;2;{};{};{}m", c.bg[0], c.bg[1], c.bg[2])), // Fondo exacto
                    Colores::De256 => buf.push_str(&format!("\x1b[48;5;{}m", a256(c.bg))), // Fondo aproximado
                }                                                    // Fin del fondo
                ult_bg = Some(c.bg);                                 // Recuerda el fondo
            }                                                        // Fin del cambio
            buf.push(c.c);                                           // La letra
            cursor = Some(i + 1);                                    // El cursor avanza una celda
            self.previo[i] = c;                                      // Ahora la terminal muestra esto
            self.enviadas += 1;                                      // Cuenta la celda
        }                                                            // Fin de las celdas
        if !buf.is_empty() { s.write_all(buf.as_bytes())?; s.flush()?; } // Envía todo de una vez
        Ok(())                                                       // Listo
    }                                                                // Fin de volcar

    pub fn a_json(&self, t: f32) -> String {                         // Cuadro como JSON (para grabar videos de demostración)
        let mut filas = Vec::with_capacity(self.alto);               // Texto de cada fila
        let mut colores = Vec::with_capacity(self.alto);             // Tramos de color de cada fila
        for y in 0..self.alto {                                      // Recorre las filas
            let fila = &self.celdas[y * self.ancho..(y + 1) * self.ancho]; // Celdas de la fila
            filas.push(fila.iter().map(|c| c.c).collect::<String>());// Letras de la fila
            let mut tramos: Vec<serde_json::Value> = Vec::new();     // Tramos [largo, letra, fondo]
            let mut i = 0;                                           // Columna actual
            while i < fila.len() {                                   // Agrupa celdas del mismo color
                let mut j = i;                                       // Fin del tramo
                while j < fila.len() && fila[j].fg == fila[i].fg && fila[j].bg == fila[i].bg { j += 1; } // Mismos colores
                let hex = |c: [u8; 3]| format!("{:02x}{:02x}{:02x}", c[0], c[1], c[2]); // Color en hexadecimal
                tramos.push(serde_json::json!([j - i, hex(fila[i].fg), hex(fila[i].bg)])); // Tramo
                i = j;                                               // Sigue con el próximo tramo
            }                                                        // Fin de los tramos
            colores.push(tramos);                                    // Tramos de la fila
        }                                                            // Fin de las filas
        serde_json::json!({"t": t, "filas": filas, "colores": colores}).to_string() // Línea JSON del cuadro
    }                                                                // Fin de a_json
}                                                                    // Fin de impl Lienzo

// Pruebas

#[cfg(test)]                                                         // Solo al probar
mod pruebas {                                                        // Pruebas del lienzo
    use super::*;                                                    // Todo lo de arriba

    #[test]                                                          // Prueba
    fn un_cuadro_igual_no_manda_nada() {                             // El ahorro de envío funciona
        let mut l = Lienzo::nuevo(20, 5, Colores::Reales);           // Lienzo chico
        l.texto(0, 0, "hola", [255, 0, 0]);                          // Escribe algo
        let mut s = Vec::new();                                      // Salida en memoria
        l.volcar(&mut s).unwrap();                                   // Primer envío: todo
        assert_eq!(l.enviadas, 100);                                 // 20 × 5 celdas
        let mut s2 = Vec::new();                                     // Segunda salida
        l.volcar(&mut s2).unwrap();                                  // Mismo cuadro
        assert_eq!(l.enviadas, 0);                                   // No manda nada
        assert!(s2.is_empty());                                      // Ni un byte
    }                                                                // Fin de la prueba
}                                                                    // Fin de las pruebas
