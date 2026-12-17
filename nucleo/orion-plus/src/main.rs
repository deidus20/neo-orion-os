//! Neo Orión Plus: la interfaz de Neo Orión entera en una terminal, dibujada con letras de colores.
//! Pensada para placas Linux de bajo consumo (Raspberry Pi Zero 2 W, Luckfox Pico, Milk-V Duo, Orange Pi Zero) y por SSH.
//! Uso: neo-orion-plus [--256] [--fps 15] [--lidar /dev/ttyUSB0]
//!      neo-orion-plus --guion demo.txt --captura cuadros.jsonl --tam 160x45   (graba una demostración sin terminal)

mod escenas;                                                         // Escenas 3D con letras
mod lienzo;                                                          // Grilla de celdas
mod motor;                                                           // Buffer de escena por celdas (profundidad, luz, niebla)
mod tres;                                                            // Matemática 3D y cuerpo de Emily

use crossterm::event::{self, Event, KeyCode, KeyEventKind, MouseButton, MouseEventKind}; // Teclado y mouse de la terminal
use crossterm::{cursor, execute, terminal};                          // Control de la terminal
use escenas::*;                                                      // Escenas y colores
use lienzo::{Colores, Lienzo};                                       // Lienzo y modo de color
use serde_json::{json, Value};                                       // Datos del núcleo
use std::io::Write;                                                  // Escribir archivos
use std::time::{Duration, Instant};                                  // Medir el tiempo
use motor::{Escena, Tipo, G};                                        // Buffer de escena
use std::collections::HashMap;                                       // Mapa del terreno conocido
use tres::{Camara, Cuerpo, V3};                                      // Cámara, cuerpo y vectores

// Pestañas y eventos

const PESTANAS: [&str; 8] = ["EMILY", "HUMANOIDE", "LIDAR", "TERRENO", "BRAZO", "PROYECTOS", "IDEAS", "SISTEMA"]; // Pestañas de la barra

#[derive(Clone, Debug)]                                              // Se copia y se muestra
enum Ev {                                                            // Evento de teclado, mouse o ventana
    Tecla(KeyCode),                                                  // Tecla apretada
    Clic(i32, i32),                                                  // Clic en columna, fila
    Arrastre(i32, i32),                                              // Mouse arrastrado a columna, fila
    Soltar,                                                          // Botón soltado
    Rueda(i32),                                                      // Rueda: +1 alejar, −1 acercar
    Tam(usize, usize),                                               // Nuevo tamaño de la terminal
}                                                                    // Fin de Ev

// Frases de Emily en la terminal (texto en pantalla; la voz grabada vive en el HUD)

const FRASES: [&str; 6] = [                                          // Lo que dice Emily
    "¡Hola! Soy Emily, ahora en modo terminal: cada letra es un punto de mi cuerpo.", // Saludo
    "Aquí no hay tarjeta de video: el procesador calcula unos 6000 puntos y los convierte en letras.", // Cómo funciona
    "El color me sigue diciendo quién soy: teal en los pies, violeta en la cabeza.", // Color
    "Arrastra con el mouse para girar la cámara, y usa la rueda para acercarte.", // Controles
    "En la pestaña LIDAR el color es la distancia: rojo cerca, azul lejos.", // LiDAR
    "Si nada se mueve, no se manda nada a la pantalla. Así gasto casi nada.", // Consumo
];                                                                   // Fin de las frases

// Estado de la aplicación

struct App {                                                         // Todo lo que cambia mientras corre
    pest: usize,                                                     // Pestaña activa
    ancho: usize, alto: usize,                                       // Tamaño de la terminal en celdas
    t: f32,                                                          // Reloj en segundos
    cam: Camara,                                                     // Cámara de las escenas 3D
    cuerpo: Cuerpo,                                                  // Cuerpo de Emily
    modo: ModoCuerpo,                                                // Holograma, malla o esqueleto
    gesto: Option<(&'static str, f32)>,                              // Gesto en curso y su tiempo en s
    frase: Option<(String, f32)>,                                    // Frase en curso y su tiempo en s
    n_frase: usize,                                                  // Próxima frase
    x: f32, meta_x: Option<f32>, fase: f32, andar: f32, yaw: f32,    // Caminata de Emily (m, rad)
    manual: Vec<[f32; 3]>,                                           // Ángulos puestos a mano en el humanoide (rad)
    sel: Option<usize>,                                              // Articulación elegida en el humanoide
    lidar: Lidar,                                                    // Visor LiDAR
    brazo: Brazo,                                                    // Brazo simulado
    arrastre: Option<(i32, i32, f32, f32)>,                          // Inicio del arrastre: columna, fila, az, el
    entrada: Option<String>,                                         // Texto que se está escribiendo (pestaña IDEAS)
    respuesta: Vec<(String, [u8; 3])>,                               // Líneas de la última búsqueda
    proyectos: Vec<Value>,                                           // Proyectos del registro
    p_sel: usize,                                                    // Proyecto elegido
    aviso: String,                                                   // Texto de la barra inferior
    fps: f32,                                                        // Cuadros por segundo objetivo
    medido: f32,                                                     // Cuadros por segundo reales
    cpu: (f32, u64, Instant),                                        // Uso de CPU propio en %, ticks y momento
    boca: f32,                                                       // Apertura de la boca de 0 a 1
    robot: Cuerpo,                                                   // Máquina con esqueleto y cuerpo de maqueta (TERRENO)
    rob: (f32, f32, f32, f32),                                       // Robot: x (m), z (m), giro (rad), fase de las piernas
    auto: bool,                                                      // Robot en modo automático
    avanza: bool,                                                    // En manual: si camina
    objetos: Vec<motor::Prim>,                                       // Rocas y árboles del terreno
    escaneo: Vec<(V3, f32)>,                                         // Puntos del LiDAR del robot (m) y su distancia (m)
    mapa: HashMap<(i32, i32), (f32, bool)>,                          // Celdas de 0,5 m conocidas: altura (m) y si es obstáculo
    cerca: Option<(f32, f32)>,                                       // Obstáculo más cercano: distancia (m) y rumbo relativo (rad)
}                                                                    // Fin de App

impl App {                                                           // Funciones de la aplicación
    fn nueva(ancho: usize, alto: usize, fps: f32) -> Self {          // Estado inicial
        let mut a = App {                                            // Valores iniciales
            pest: 0, ancho, alto, t: 0.0,                            // Pestaña EMILY, tamaño y reloj
            cam: Camara { az: 0.0, el: 0.08, dist: 2.9, centro: [0.0, 0.92, 0.0], fov: 0.66 }, // Cámara de cuerpo entero
            cuerpo: Cuerpo::nuevo(), modo: ModoCuerpo::Holograma, gesto: None, frase: None, n_frase: 0, // Emily
            x: 0.0, meta_x: None, fase: 0.0, andar: 0.0, yaw: 0.0,  // Caminata
            manual: vec![[0.0; 3]; 16], sel: None,                   // Humanoide
            lidar: Lidar::nuevo(), brazo: Brazo::nuevo(),            // LiDAR y brazo
            arrastre: None, entrada: None, respuesta: Vec::new(),    // Mouse y entrada de texto
            proyectos: proyectos(), p_sel: 0,                        // Registro de proyectos
            aviso: String::from("1-8 o clic: pestañas · arrastrar: girar · rueda: acercar · q: salir"), // Ayuda inicial
            fps, medido: 0.0, cpu: (0.0, ticks_propios(), Instant::now()), boca: 0.0, // Ritmo, consumo y boca
            robot: Cuerpo::nuevo(), rob: (0.0, 0.0, 0.6, 0.0), auto: true, avanza: false, objetos: objetos_terreno(), escaneo: Vec::new(), mapa: HashMap::new(), cerca: None, // Terreno
        };                                                           // Fin de los valores
        a.decir(0);                                                  // Emily saluda al partir
        a.gesto = Some(("saludar", 0.0));                            // Con la mano
        a                                                            // Devuelve el estado
    }                                                                // Fin de nueva

    fn decir(&mut self, i: usize) {                                  // Emily dice una frase de la lista
        self.frase = Some((FRASES[i % FRASES.len()].to_string(), 0.0)); // Frase y tiempo 0
        self.n_frase = i + 1;                                        // La próxima
    }                                                                // Fin de decir

    fn animada(&self) -> bool {                                      // Si la pestaña necesita cuadros seguidos
        match self.pest { 0 | 2 | 3 | 7 => true, 1 => self.gesto.is_some(), 4 => self.brazo.meta_q != self.brazo.q, _ => false } // Emily y LiDAR siempre; el resto solo si algo se mueve
    }                                                                // Fin de animada

    fn area(&self) -> Area { Area { x: 0, y: 2, w: self.ancho, h: self.alto.saturating_sub(4) } } // Zona de dibujo entre las barras

    // Avanzar el tiempo
    fn paso(&mut self, dt: f32) {                                    // Actualiza animaciones dt segundos
        self.t += dt;                                                // Reloj
        if let Some((_, ref mut tt)) = self.frase { *tt += dt; }     // Tiempo de la frase
        if let Some((ref f, tt)) = self.frase { if tt > f.chars().count() as f32 / 22.0 + 2.5 { self.frase = None; } } // La frase se borra 2,5 s después de escribirse
        if let Some(m) = self.meta_x {                               // Caminata hacia una meta
            let d = m - self.x;                                      // Distancia que falta en metros
            if d.abs() < 0.02 { self.meta_x = None; } else {         // Llegó, o sigue
                let v = (0.55f32).min(d.abs() * 2.2) * d.signum();   // Velocidad en m/s
                self.x += v * dt;                                    // Avance en metros
                self.fase += v.abs() * dt * 5.2;                     // Fase de las piernas
                self.yaw += (d.signum() * std::f32::consts::FRAC_PI_2 - self.yaw) * (1.0 - (-7.0 * dt).exp()); // Gira hacia donde camina
            }                                                        // Fin del avance
        } else { self.yaw *= (-3.0 * dt).exp(); }                    // Quieta: vuelve a mirar al frente
        self.andar += ((if self.meta_x.is_some() { 1.0 } else { 0.0 }) - self.andar) * (1.0 - (-6.0 * dt).exp()); // Mezcla de caminata
        reposo(&mut self.cuerpo, self.t);                            // Pose base que respira
        if self.andar > 0.01 { caminar(&mut self.cuerpo, self.fase, self.andar); } // Mezcla la caminata
        let mut giro = 0.0;                                          // Vuelta extra del gesto en rad
        if let Some((g, ref mut tt)) = self.gesto {                  // Gesto en curso
            *tt += dt;                                               // Avanza el gesto
            let u = *tt / duracion(g);                               // Avance de 0 a 1
            giro = gesto(&mut self.cuerpo, g, u.min(1.0));           // Mezcla el gesto
            if u >= 1.0 { self.gesto = None; }                       // Terminó
        }                                                            // Fin del gesto
        if self.pest == 1 { for (a, m) in self.cuerpo.arts.iter_mut().zip(&self.manual) { for k in 0..3 { a.rot[k] += m[k]; } } } // Humanoide: suma los ángulos puestos a mano
        let boca = self.frase.as_ref().map(|(f, tt)| {               // Apertura de la boca según la letra que se está escribiendo
            let i = (*tt * 22.0) as usize;                           // Letra actual (22 letras por segundo)
            match f.chars().nth(i) { Some(c) if "aeiouáéíóú".contains(c) => 0.8, Some(' ') | None => 0.0, _ => 0.3 } // Vocal = boca abierta
        }).unwrap_or(0.0);                                           // Sin frase: boca cerrada
        self.cuerpo.pos = [if self.pest == 0 { self.x } else { 0.0 }, 0.012 * (self.t * 1.2).sin(), 0.0]; // Flota y se desplaza
        self.cuerpo.yaw = if self.pest == 0 { self.yaw + giro } else { giro }; // Dirección del cuerpo
        self.boca = boca;                                            // Guarda la boca para dibujar
        if self.pest == 2 && !self.lidar.real { self.lidar.simular(self.t); } // Nuevo escaneo simulado
        if self.pest == 4 { self.brazo.paso(dt); }                   // Mueve el brazo simulado
        if self.pest == 3 { self.terreno(dt); }                      // Robot en el terreno
    }                                                                // Fin de paso

    fn terreno(&mut self, dt: f32) {                                 // Robot que camina, escanea y arma su mapa
        let (mut x, mut z, mut yaw, mut fase) = self.rob;            // Estado del robot
        let giro_evita = match self.cerca { Some((d, rumbo)) if d < 2.2 && rumbo.abs() < 0.8 => if rumbo > 0.0 { -1.3 } else { 1.3 }, _ => 0.25 }; // Esquiva lo que tiene adelante
        let mueve = self.auto || self.avanza;                        // Si camina
        if self.auto { yaw += giro_evita * dt; }                     // Gira solo en automático
        let v = if mueve { 0.6 } else { 0.0 };                       // Velocidad en m/s
        x += yaw.sin() * v * dt; z += yaw.cos() * v * dt;            // Avance en metros
        x = x.clamp(-16.0, 16.0); z = z.clamp(-16.0, 16.0);          // Dentro del mundo
        if x.abs() >= 16.0 || z.abs() >= 16.0 { yaw += std::f32::consts::PI * 0.5; } // En el borde da media vuelta
        fase += v * dt * 5.2;                                        // Fase de las piernas
        self.rob = (x, z, yaw, fase);                                // Guarda el estado
        reposo(&mut self.robot, self.t);                             // Pose base
        caminar(&mut self.robot, fase, if mueve { 1.0 } else { 0.0 }); // Paso de caminata
        let suelo = motor::altura(x, z);                             // Altura del terreno bajo el robot
        self.robot.pos = [x, suelo - 0.06, z];                       // Pies sobre el suelo
        self.robot.yaw = yaw;                                        // Mira hacia donde camina
        let ojo = [x, suelo + 1.55, z];                              // LiDAR en la cabeza (1,55 m)
        self.escaneo.clear();                                        // Escaneo nuevo
        let mut cerca: Option<(f32, f32)> = None;                    // Obstáculo más cercano
        for capa in 0..12 {                                          // 12 haces de −28° a +5°
            let el = (-28.0 + capa as f32 * 3.0).to_radians();       // Elevación del haz en rad
            for k in 0..150 {                                        // Pasos de 2,4° alrededor
                let az = k as f32 * 2.4f32.to_radians();             // Azimut en rad
                let d = [az.sin() * el.cos(), el.sin(), az.cos() * el.cos()]; // Dirección del haz
                let t_obj = motor::intersectar(ojo, d, &self.objetos, 14.0).map(|g| g.t).unwrap_or(14.0); // Rocas y árboles
                let t = motor::marchar_terreno(ojo, d, t_obj).unwrap_or(t_obj); // El suelo, si está antes
                if t >= 14.0 { continue; }                           // Sin retorno a 14 m
                let p = tres::suma(ojo, tres::escala(d, t));         // Punto tocado
                let sobre = p[1] - motor::altura(p[0], p[2]);        // Altura sobre el suelo
                let obst = sobre > 0.25;                             // Es obstáculo si sobresale 25 cm
                self.mapa.insert(((p[0] * 2.0).floor() as i32, (p[2] * 2.0).floor() as i32), (p[1], obst)); // Anota la celda de 0,5 m
                if obst {                                            // Obstáculo: ¿el más cercano?
                    let dist = ((p[0] - x).powi(2) + (p[2] - z).powi(2)).sqrt(); // Distancia horizontal en metros
                    let rumbo = ((az - yaw + std::f32::consts::PI).rem_euclid(std::f32::consts::TAU)) - std::f32::consts::PI; // Rumbo relativo en rad
                    if cerca.map(|c| dist < c.0).unwrap_or(true) { cerca = Some((dist, rumbo)); } // Guarda el más cercano
                }                                                    // Fin del obstáculo
                self.escaneo.push((p, t));                           // Punto para dibujar
            }                                                        // Fin de los pasos
        }                                                            // Fin de los haces
        self.cerca = cerca;                                          // Guarda el más cercano
    }                                                                // Fin de terreno
}                                                                    // Fin de impl App

// Datos del núcleo de Neo Orión (mismo código que usa el HUD)

fn proyectos() -> Vec<Value> {                                       // Proyectos del registro privado
    #[allow(unreachable_code)]                                       // En la versión privada no se llega aquí
    Vec::new()                                                       // Versión pública: sin registro privado
}                                                                    // Fin de proyectos

fn buscar_idea(texto: &str) -> Vec<(String, [u8; 3])> {              // Busca coincidencias de una idea en lo guardado
    let mut l = vec![(format!("Idea: «{texto}»"), BLANCO)];          // Primera línea: la idea
    let r = orion_nucleo::servidor::accion("dossier", &json!({"accion": "coincidencias", "texto": texto})); // Dossier público
    for v in r["videos"].as_array().into_iter().flatten() { l.push((format!("· Video: {}", v["titulo"].as_str().unwrap_or("")), TEAL)); } // Videos que coinciden
    if l.len() == 1 { l.push(("No encontré nada guardado sobre esto: es terreno nuevo.".into(), GRIS)); } // Sin coincidencias
    l                                                                // Devuelve las líneas
}                                                                    // Fin de buscar_idea

// Consumo propio (para la pestaña SISTEMA)

fn ticks_propios() -> u64 {                                          // Tiempo de CPU usado por este programa, en ticks
    let s = std::fs::read_to_string("/proc/self/stat").unwrap_or_default(); // Estado del proceso
    let campos: Vec<&str> = s.rsplit(')').next().unwrap_or("").split_whitespace().collect(); // Campos después del nombre
    campos.get(11).and_then(|v| v.parse::<u64>().ok()).unwrap_or(0) + campos.get(12).and_then(|v| v.parse::<u64>().ok()).unwrap_or(0) // utime + stime
}                                                                    // Fin de ticks_propios

fn leer(ruta: &str) -> String { std::fs::read_to_string(ruta).unwrap_or_default() } // Lee un archivo del sistema (vacío si no existe)

// Dibujar un cuadro completo

fn dibujar(app: &mut App, l: &mut Lienzo) {                          // Pinta barras y la escena de la pestaña activa
    l.limpiar();                                                     // Cuadro en blanco
    l.fondo(0, 0, app.ancho as i32, 1, [23, 24, 27]);                // Fondo de la barra superior
    let mut x = l.texto(1, 0, "NEO ORIÓN PLUS", ROJO) + 3;           // Nombre del sistema
    for (i, p) in PESTANAS.iter().enumerate() {                      // Pestañas
        let txt = format!(" {} {} ", i + 1, p);                      // Número y nombre
        if i == app.pest { l.fondo(x, 0, txt.chars().count() as i32, 1, [0, 0, 0]); } // Pestaña activa con fondo negro
        x += l.texto(x, 0, &txt, if i == app.pest { ROJO } else { GRIS }) + 1; // Escribe la pestaña
    }                                                                // Fin de las pestañas
    let a = app.area();                                              // Zona de dibujo
    match app.pest {                                                 // Escena según la pestaña
        0 => {                                                       // EMILY
            let v = app.cam.vista(a.w, a.h);                         // Proyección
            let holo = app.modo == ModoCuerpo::Holograma;            // Si es holograma
            let mut e = Escena::nueva(a, [0.04, 0.06, 0.08], 0.03);  // Buffer con niebla azulada
            e.entorno(&v, &sala_emily(app.x), false, &[(app.x, 0.0, 0.5)], if holo { Some((app.x, 0.0)) } else { None }); // Sala, sombra y haz de luz
            cuerpo_g(&mut e, &app.cuerpo, &v, app.modo, app.t, app.boca, false); // Emily
            if holo { particulas(&mut e, &v, app.x, app.t); }        // Partículas del haz
            e.rellenar(); e.volcar(l);                               // Letras al lienzo
            if app.modo == ModoCuerpo::Esqueleto { marcas(l, &app.cuerpo, &v, a, true, true, None); } // Huesos encima
            l.texto(2, 2, &format!("capa: {}   [m] cambiar · [s] saludar · [c] celebrar · [p] pensar · [g] girar · [h] hablar · ←→ caminar", match app.modo { ModoCuerpo::Holograma => "HOLOGRAMA", ModoCuerpo::Malla => "MALLA", ModoCuerpo::Esqueleto => "ESQUELETO" }), BLANCO); // Ayuda
            if let Some((f, tt)) = &app.frase {                      // Globo de texto mientras habla
                let n = ((*tt * 22.0) as usize).min(f.chars().count()); // Letras ya escritas
                let txt: String = f.chars().take(n).collect();       // Texto visible
                let y = a.y + a.h as i32 - 2;                         // Fila del globo
                l.fondo(2, y, app.ancho as i32 - 4, 1, [10, 32, 34]); // Fondo del globo
                l.texto(3, y, &format!("EMILY › {txt}"), TEAL);      // Texto de Emily
            }                                                        // Fin del globo
        }                                                            // Fin de EMILY
        1 => {                                                       // HUMANOIDE
            let v = app.cam.vista(a.w, a.h);                         // Proyección
            let mut e = Escena::nueva(a, [0.05, 0.05, 0.06], 0.03);  // Buffer
            e.entorno(&v, &sala_emily(99.0), false, &[(0.0, 0.0, 0.5)], None); // Sala sin proyector
            cuerpo_g(&mut e, &app.cuerpo, &v, ModoCuerpo::Malla, app.t, 0.0, false); // Cuerpo con luz
            e.rellenar(); e.volcar(l);                               // Letras al lienzo
            marcas(l, &app.cuerpo, &v, a, false, false, app.sel);    // Articulaciones para tocar
            l.texto(2, 2, "clic en una articulación · ↑↓ girar en x · ←→ girar en z · , . girar en y · r: volver · solo simulación", BLANCO); // Ayuda
            if let Some(i) = app.sel {                               // Articulación elegida
                let r = app.cuerpo.arts[i].rot;                      // Ángulos totales en rad
                l.texto(2, 3, &format!("{}: x {:+.0}°  y {:+.0}°  z {:+.0}°", app.cuerpo.arts[i].nombre, r[0].to_degrees(), r[1].to_degrees(), r[2].to_degrees()), AMBAR); // Ángulos en grados
            }                                                        // Fin de la elegida
        }                                                            // Fin de HUMANOIDE
        2 => {                                                       // LIDAR
            let v = app.cam.vista(a.w, a.h);                         // Proyección
            let mut e = Escena::nueva(a, [0.03, 0.03, 0.05], 0.09);  // Mundo oscuro: lo que importa es lo que ve el sensor
            if !app.lidar.real { e.entorno(&v, &sala_lidar(app.t), false, &[], None); } // Sala real (tenue)
            for g in e.g.iter_mut() { g.col = g.col.map(|c| c * 0.7); g.luz *= 0.75; } // Atenúa un poco el mundo
            app.lidar.dibujar(&mut e, &v);                           // Nube de puntos encima
            e.volcar(l);                                             // Letras al lienzo
            l.texto(2, 2, &format!("{} · {} puntos · color por {} [c] · clic en un punto para medirlo", if app.lidar.real { "RPLIDAR real" } else { "sala simulada de 8 × 6 m, LiDAR de 16 haces" }, app.lidar.puntos.len(), if app.lidar.por_altura { "ALTURA" } else { "DISTANCIA" }), BLANCO); // Ayuda
            for (k, (txt, u)) in [("0 m", 0.0), ("2", 0.25), ("4", 0.5), ("6", 0.75), ("8 m", 1.0)].iter().enumerate() { l.texto(2 + k as i32 * 6, 3, txt, if app.lidar.por_altura { GRIS } else { espectro(*u) }); } // Escala de colores
            if let Some(i) = app.lidar.sel { if let Some((p, r)) = app.lidar.puntos.get(i) { l.texto(2, 4, &format!("punto: x {:.2} m · y {:.2} m · z {:.2} m · a {:.2} m del sensor", p[0], p[1], p[2], r), AMBAR); } } // Punto medido
        }                                                            // Fin de LIDAR
        3 => {                                                       // TERRENO: la máquina entiende su entorno
            let (rx, rz, yaw, _) = app.rob;                          // Estado del robot
            let suelo = motor::altura(rx, rz);                       // Altura bajo el robot
            app.cam.centro = [rx, suelo + 0.9, rz];                  // La cámara sigue al robot
            let v = app.cam.vista(a.w, a.h);                         // Proyección
            let mut e = Escena::nueva(a, [0.3, 0.36, 0.45], 0.028);  // Buffer con niebla de atardecer
            e.entorno(&v, &app.objetos, true, &[(rx, rz, 0.6)], None); // Lomas, rocas y árboles con rayos
            cuerpo_g(&mut e, &app.robot, &v, ModoCuerpo::Malla, app.t, 0.0, true); // Robot de maqueta
            for (p, t) in &app.escaneo {                             // Puntos del LiDAR del robot
                if let Some((x, y, z)) = v.proyectar(*p) { e.punto(x, y, G { prof: z - 0.05, n: [0.0, 1.0, 0.0], col: espectro(t / 14.0).map(|c| c as f32 / 255.0), luz: 1.0, id: 0, tipo: Tipo::Punto, fija: '·' }); } // Punto coloreado por distancia
            }                                                        // Fin de los puntos
            e.rellenar(); e.volcar(l);                               // Letras al lienzo
            marcas(l, &app.robot, &v, a, true, false, None);         // Esqueleto del robot encima
            let pend = tres::punto(motor::normal_terreno(rx, rz), [0.0, 1.0, 0.0]).acos().to_degrees(); // Pendiente bajo el robot en grados
            let obst = match app.cerca { Some((d, r)) => format!("obstáculo más cercano {:.1} m {}", d, if r.abs() < 0.4 { "al frente" } else if r > 0.0 { "a la derecha" } else { "a la izquierda" }), None => "sin obstáculos a 14 m".into() }; // Obstáculo
            l.texto(2, 2, &format!("pendiente {:.0}° · altura {:+.2} m · {} · [a] {} · ↑ caminar ←→ girar", pend, suelo, obst, if app.auto { "automático" } else { "manual" }), BLANCO); // Datos del entorno
            let (mw, mh) = (38i32, 17i32);                           // Minimapa de 38 × 17 celdas
            let (mx, my) = (app.ancho as i32 - mw - 2, a.y + 2);     // Esquina superior derecha
            l.fondo(mx - 1, my - 1, mw + 2, mh + 2, [8, 10, 12]);    // Fondo del minimapa
            l.texto(mx, my - 1, &format!(" MAPA · {} celdas de 0,5 m ", app.mapa.len()), AMBAR); // Título
            for yy in 0..mh { for xx in 0..mw {                      // Recorre el minimapa (1 celda = 1 m)
                let (wx, wz) = (rx + (xx - mw / 2) as f32, rz + ((yy - mh / 2) * 2) as f32); // Punto del mundo (las filas valen 2 m)
                let c = ((wx * 2.0).floor() as i32, (wz * 2.0).floor() as i32); // Celda del mapa
                match app.mapa.get(&c) {                             // ¿Se conoce?
                    Some((_, true)) => l.poner(mx + xx, my + yy, '#', [255, 90, 70]), // Obstáculo
                    Some((h, false)) => l.poner(mx + xx, my + yy, if *h > 0.4 { '^' } else if *h < -0.4 { '_' } else { '.' }, espectro(0.35 + h * 0.25)), // Suelo con su altura
                    None => l.poner(mx + xx, my + yy, ' ', GRIS),    // Desconocido
                }                                                    // Fin de la celda
            } }                                                      // Fin del minimapa
            let flecha = ['v', '>', '^', '<'][((yaw / std::f32::consts::FRAC_PI_2).round() as i32).rem_euclid(4) as usize]; // Flecha según el rumbo
            l.poner(mx + mw / 2, my + mh / 2, flecha, AMBAR);        // El robot en el centro del mapa
        }                                                            // Fin de TERRENO
        4 => app.brazo.dibujar(l, a),                                // BRAZO
        5 => {                                                       // PROYECTOS
            if app.proyectos.is_empty() { l.texto(2, 3, "Sin registro de proyectos en esta versión.", GRIS); } // Versión pública
            let ini = app.p_sel.saturating_sub(a.h.saturating_sub(4) / 2); // Primera fila visible
            for (k, p) in app.proyectos.iter().enumerate().skip(ini).take(a.h.saturating_sub(3)) { // Lista con desplazamiento
                let y = a.y + 1 + (k - ini) as i32;                  // Fila en pantalla
                let est = p["estado"].as_str().unwrap_or("");        // Estado del proyecto
                let col = match est { "funciona" | "hecho" => [125, 255, 138], "en-prueba" => [255, 212, 0], _ => GRIS }; // Color del estado
                if k == app.p_sel { l.fondo(1, y, 54, 1, [40, 12, 16]); } // Fila elegida
                l.texto(2, y, &format!("{:<12}", est), col);         // Estado
                l.texto(15, y, &p["nombre"].as_str().unwrap_or("").chars().take(39).collect::<String>(), if k == app.p_sel { BLANCO } else { [180, 182, 186] }); // Nombre
            }                                                        // Fin de la lista
            if let Some(p) = app.proyectos.get(app.p_sel) {          // Detalle del elegido
                let mut y = a.y + 1;                                 // Fila del detalle
                for (tit, campo, col) in [("HECHO", "hecho", TEAL), ("FALTA", "falta", AMBAR)] { // Lo hecho y lo que falta
                    l.texto(58, y, tit, col); y += 1;                // Título
                    for linea in envolver(p[campo].as_str().unwrap_or("—"), app.ancho.saturating_sub(60)) { l.texto(58, y, &linea, BLANCO); y += 1; } // Texto partido en líneas
                    y += 1;                                          // Espacio
                }                                                    // Fin del detalle
            }                                                        // Fin del elegido
        }                                                            // Fin de PROYECTOS
        6 => {                                                       // IDEAS
            l.texto(2, 3, "Cuéntame una idea y busco lo que ya tienes guardado: proyectos, videos, programas.", GRIS); // Explicación
            l.fondo(2, 5, app.ancho as i32 - 4, 1, [20, 21, 24]);    // Fondo del campo de texto
            let txt = app.entrada.clone().unwrap_or_else(|| "[/] escribir una idea…".into()); // Texto del campo
            l.texto(3, 5, &format!("› {txt}{}", if app.entrada.is_some() && (app.t * 2.0) as i32 % 2 == 0 { "_" } else { "" }), if app.entrada.is_some() { BLANCO } else { GRIS }); // Campo con cursor parpadeante
            let mut y = 7;                                           // Fila de la respuesta
            for (linea, col) in app.respuesta.clone() { for parte in envolver(&linea, app.ancho.saturating_sub(6)) { l.texto(3, y, &parte, col); y += 1; } } // Respuesta en líneas
        }                                                            // Fin de IDEAS
        _ => {                                                       // SISTEMA
            let carga = leer("/proc/loadavg");                       // Carga del sistema
            let mem = leer("/proc/meminfo");                         // Memoria del sistema
            let kb = |k: &str| mem.lines().find(|l| l.starts_with(k)).and_then(|l| l.split_whitespace().nth(1)).and_then(|v| v.parse::<f32>().ok()).unwrap_or(0.0); // Valor en kB
            let temp = leer("/sys/class/thermal/thermal_zone0/temp").trim().parse::<f32>().map(|v| format!("{:.1} °C", v / 1000.0)).unwrap_or_else(|_| "sin sensor".into()); // Temperatura del procesador
            let filas = [                                            // Datos a mostrar
                ("Carga (1, 5, 15 min)", carga.split_whitespace().take(3).collect::<Vec<_>>().join("  "), BLANCO), // Carga
                ("Memoria libre", format!("{:.0} de {:.0} MB", kb("MemAvailable:") / 1024.0, kb("MemTotal:") / 1024.0), BLANCO), // Memoria en MB
                ("Temperatura CPU", temp, BLANCO),                   // Temperatura
                ("CPU de Neo Orión Plus", if app.cpu.0.is_nan() { "— (grabación sin terminal: no se mide)".into() } else { format!("{:.1} % de un núcleo", app.cpu.0) }, TEAL), // Consumo propio
                ("Cuadros por segundo", format!("{:.1} reales · {:.0} máximo [f] cambia 15/8", app.medido, app.fps), TEAL), // Ritmo
                ("Celdas enviadas último cuadro", format!("{} de {}", l.enviadas, app.ancho * app.alto), TEAL), // Ahorro de envío
                ("Placas objetivo", "Raspberry Pi Zero 2 W · Luckfox Pico · Milk-V Duo · Orange Pi Zero".into(), GRIS), // Hardware pensado
                ("ESP32", "no corre Linux completo: va como sensor o motor conectado a la placa".into(), GRIS), // Aclaración
            ];                                                       // Fin de los datos
            for (k, (tit, val, col)) in filas.iter().enumerate() { l.texto(3, 4 + k as i32 * 2, tit, GRIS); l.texto(36, 4 + k as i32 * 2, val, *col); } // Tabla de dos columnas
            let barras = if app.cpu.0.is_nan() { 0 } else { (app.cpu.0 / 100.0 * 40.0).round() as usize }; // Largo de la barra de CPU
            l.texto(36, 4 + 3 * 2 + 1, &format!("[{}{}]", "#".repeat(barras.min(40)), ".".repeat(40 - barras.min(40))), TEAL); // Barra de CPU
        }                                                            // Fin de SISTEMA
    }                                                                // Fin de la escena
    let y = app.alto as i32 - 1;                                     // Última fila
    l.fondo(0, y, app.ancho as i32, 1, [23, 24, 27]);                // Fondo de la barra inferior
    l.texto(1, y, &app.aviso.chars().take(app.ancho.saturating_sub(28)).collect::<String>(), GRIS); // Aviso
    let derecha = if app.cpu.0.is_nan() { format!("{:>4.1} fps · grabación", app.medido) } else { format!("{:>4.1} fps · CPU {:>4.1} %", app.medido, app.cpu.0) }; // Ritmo y consumo
    l.texto(app.ancho as i32 - derecha.chars().count() as i32 - 1, y, &derecha, TEAL); // Esquina inferior derecha
}                                                                    // Fin de dibujar

fn envolver(s: &str, ancho: usize) -> Vec<String> {                  // Parte un texto en líneas de un ancho máximo
    let ancho = ancho.max(10);                                       // Mínimo 10 columnas
    let mut v = vec![String::new()];                                 // Líneas
    for p in s.split_whitespace() {                                  // Palabra por palabra
        let ult = v.last_mut().unwrap();                             // Línea actual
        if !ult.is_empty() && ult.chars().count() + 1 + p.chars().count() > ancho { v.push(p.to_string()); } // No cabe: nueva línea
        else { if !ult.is_empty() { ult.push(' '); } ult.push_str(p); } // Cabe: se agrega
    }                                                                // Fin de las palabras
    v                                                                // Devuelve las líneas
}                                                                    // Fin de envolver

// Atender un evento

fn atender(app: &mut App, l: &Lienzo, ev: Ev) -> bool {              // Aplica un evento; devuelve false para salir
    if let Some(ref mut e) = app.entrada {                           // Escribiendo una idea
        match ev {                                                   // Teclas del campo de texto
            Ev::Tecla(KeyCode::Enter) => { let t = e.clone(); app.entrada = None; app.respuesta = buscar_idea(&t); app.aviso = "Búsqueda lista.".into(); } // Busca
            Ev::Tecla(KeyCode::Esc) => app.entrada = None,           // Cancela
            Ev::Tecla(KeyCode::Backspace) => { e.pop(); }            // Borra una letra
            Ev::Tecla(KeyCode::Char(c)) => e.push(c),                // Agrega una letra
            _ => {}                                                  // Lo demás se ignora
        }                                                            // Fin del campo
        return true;                                                 // Sigue corriendo
    }                                                                // Fin de la escritura
    match ev {                                                       // Eventos normales
        Ev::Tam(w, h) => { app.ancho = w; app.alto = h; }            // Cambió el tamaño
        Ev::Tecla(KeyCode::Char('q')) | Ev::Tecla(KeyCode::Esc) => return false, // Salir
        Ev::Tecla(KeyCode::Char(c)) if ('1'..='8').contains(&c) => cambiar(app, c as usize - '1' as usize), // Pestaña por número
        Ev::Tecla(KeyCode::Tab) => cambiar(app, (app.pest + 1) % PESTANAS.len()), // Siguiente pestaña
        Ev::Tecla(KeyCode::Char('f')) => app.fps = if app.fps > 10.0 { 8.0 } else { 15.0 }, // Ahorro de energía
        Ev::Clic(x, y) if y == 0 => {                                // Clic en la barra de pestañas
            let mut cx = 18;                                         // Columna donde empieza la primera pestaña
            for (i, p) in PESTANAS.iter().enumerate() { let w = p.chars().count() as i32 + 4; if x >= cx && x < cx + w { cambiar(app, i); } cx += w + 1; } // Busca la pestaña tocada
        }                                                            // Fin de la barra
        Ev::Rueda(d) => app.cam.dist = (app.cam.dist * if d > 0 { 1.12 } else { 0.89 }).clamp(0.8, 14.0), // Acercar o alejar
        Ev::Arrastre(x, y) => {                                      // Girar la cámara
            if let Some((x0, y0, az, el)) = app.arrastre {           // Si ya empezó el arrastre
                app.cam.az = az - (x - x0) as f32 * 0.035;           // Giro horizontal en rad
                app.cam.el = (el + (y - y0) as f32 * 0.04).clamp(-0.3, 1.3); // Giro vertical en rad
            }                                                        // Fin del arrastre
        }                                                            // Fin de Arrastre
        Ev::Soltar => app.arrastre = None,                           // Fin del arrastre
        Ev::Clic(x, y) => {                                          // Clic en la escena
            app.arrastre = Some((x, y, app.cam.az, app.cam.el));     // Un clic también inicia un arrastre
            let id = l.id_en(x, y);                                  // Objeto bajo el mouse
            match app.pest {                                         // Según la pestaña
                0 if id >= 1000 => { app.gesto = Some(("asentir", 0.0)); app.frase = Some(("¿Me llamaste? Aquí estoy.".into(), 0.0)); } // Clic en Emily
                1 if (1..=16).contains(&id) => { app.sel = Some(id as usize - 1); app.aviso = format!("Elegida: {}", app.cuerpo.arts[id as usize - 1].nombre); } // Elige articulación
                2 if id > 0 => app.lidar.sel = Some(id as usize - 1), // Mide un punto del LiDAR
                4 => {                                               // Nuevo objetivo del brazo
                    let a = app.area();                              // Zona de dibujo
                    let (bx, by) = (a.x + a.w as i32 / 2, a.y + a.h as i32 - 4); // Base del brazo en celdas
                    app.brazo.apuntar((x - bx) as f32 * brazo_m(), (by - y) as f32 * brazo_m() * 2.0); // Celda → metros
                    app.arrastre = None;                             // En el brazo el clic no gira la cámara
                }                                                    // Fin del brazo
                5 => { let i = (y - 3).max(0) as usize + app.p_sel.saturating_sub(app.area().h.saturating_sub(4) / 2); if i < app.proyectos.len() && x < 56 { app.p_sel = i; } } // Elige proyecto
                6 if y == 5 => app.entrada = Some(String::new()),    // Clic en el campo de texto
                _ => {}                                              // Lo demás no hace nada
            }                                                        // Fin de la pestaña
        }                                                            // Fin del clic
        Ev::Tecla(k) => match (app.pest, k) {                        // Teclas de cada pestaña
            (0, KeyCode::Char('m')) => app.modo = match app.modo { ModoCuerpo::Holograma => ModoCuerpo::Malla, ModoCuerpo::Malla => ModoCuerpo::Esqueleto, _ => ModoCuerpo::Holograma }, // Cambia de capa
            (0, KeyCode::Char('s')) => { app.gesto = Some(("saludar", 0.0)); app.decir(0); } // Saluda
            (0, KeyCode::Char('c')) => app.gesto = Some(("celebrar", 0.0)), // Celebra
            (0, KeyCode::Char('p')) => app.gesto = Some(("pensar", 0.0)), // Piensa
            (0, KeyCode::Char('g')) => app.gesto = Some(("girar", 0.0)), // Gira
            (0, KeyCode::Char('h')) => { let n = app.n_frase; app.decir(n); app.gesto = Some(("presentar", 0.0)); } // Habla
            (0, KeyCode::Left) => app.meta_x = Some((app.meta_x.unwrap_or(app.x) - 0.6).max(-1.8)), // Camina a la izquierda
            (0, KeyCode::Right) => app.meta_x = Some((app.meta_x.unwrap_or(app.x) + 0.6).min(1.8)), // Camina a la derecha
            (1, KeyCode::Char('r')) => { app.manual = vec![[0.0; 3]; 16]; app.sel = None; } // Vuelve a la pose base
            (1, k) => if let Some(i) = app.sel {                     // Gira la articulación elegida
                let (eje, d) = match k { KeyCode::Up => (0, -0.12), KeyCode::Down => (0, 0.12), KeyCode::Left => (2, 0.12), KeyCode::Right => (2, -0.12), KeyCode::Char(',') => (1, -0.12), KeyCode::Char('.') => (1, 0.12), _ => (3, 0.0) }; // Eje y paso de 0,12 rad (7°)
                if eje < 3 { app.manual[i][eje] = (app.manual[i][eje] + d).clamp(-2.6, 2.6); } // Aplica con límite de ±149°
            },                                                       // Fin del humanoide
            (2, KeyCode::Char('c')) => app.lidar.por_altura = !app.lidar.por_altura, // Cambia el color del LiDAR
            (3, KeyCode::Char('a')) => app.auto = !app.auto,          // Automático o manual
            (3, KeyCode::Up) => { app.auto = false; app.avanza = !app.avanza; } // Caminar o parar
            (3, KeyCode::Left) => { app.auto = false; app.rob.2 -= 0.35; } // Girar a la izquierda (0,35 rad)
            (3, KeyCode::Right) => { app.auto = false; app.rob.2 += 0.35; } // Girar a la derecha
            (5, KeyCode::Up) => app.p_sel = app.p_sel.saturating_sub(1), // Proyecto anterior
            (5, KeyCode::Down) => app.p_sel = (app.p_sel + 1).min(app.proyectos.len().saturating_sub(1)), // Proyecto siguiente
            (6, KeyCode::Char('/')) | (6, KeyCode::Enter) => app.entrada = Some(String::new()), // Empieza a escribir
            _ => {}                                                  // Lo demás no hace nada
        },                                                           // Fin de las teclas
    }                                                                // Fin de los eventos
    true                                                             // Sigue corriendo
}                                                                    // Fin de atender

fn brazo_m() -> f32 { escenas::M_POR_COL }                            // Metros por columna del brazo

fn cambiar(app: &mut App, i: usize) {                                // Cambia de pestaña y ajusta la cámara
    app.pest = i;                                                    // Nueva pestaña
    app.cam = match i {                                              // Cámara de cada escena
        2 => Camara { az: 0.6, el: 0.55, dist: 9.5, centro: [0.0, 0.6, 0.0], fov: 0.7 }, // Vista alta de la sala
        3 => Camara { az: 2.6, el: 0.32, dist: 7.5, centro: [0.0, 1.0, 0.0], fov: 0.8 }, // Detrás y arriba del robot
        _ => Camara { az: if i == 1 { 0.35 } else { 0.0 }, el: 0.08, dist: 2.9, centro: [0.0, 0.92, 0.0], fov: 0.66 }, // Cuerpo entero
    };                                                               // Fin de las cámaras
    app.aviso = match i {                                            // Ayuda de la pestaña
        0 => "Emily: guía holográfica · m cambia la capa (holograma, malla, esqueleto)", // Ayuda de EMILY
        1 => "Humanoide: elige una articulación con el mouse y gírala con las flechas", // Ayuda de HUMANOIDE
        2 => "LiDAR: arrastra para girar la sala · c cambia el color · clic mide un punto", // Ayuda de LIDAR
        3 => "Terreno: la máquina escanea, se ubica y arma su mapa · a automático/manual", // Ayuda de TERRENO
        4 => "Brazo: haz clic donde quieras que llegue la punta", // Ayuda de BRAZO
        5 => "Proyectos: ↑↓ para recorrer tu registro", // Ayuda de PROYECTOS
        6 => "Ideas: / para escribir, Enter para buscar coincidencias", // Ayuda de IDEAS
        _ => "Sistema: consumo real de este programa", // Ayuda de SISTEMA
    }.into();                                                        // Texto de la ayuda
}                                                                    // Fin de cambiar

// Modo terminal (uso normal)

fn terminal_real(fps: f32, colores: Colores, lidar: Option<String>) -> std::io::Result<()> { // Corre en la terminal con teclado y mouse
    let mut salida = std::io::stdout();                              // Pantalla
    terminal::enable_raw_mode()?;                                    // Teclas sin esperar Enter
    execute!(salida, terminal::EnterAlternateScreen, cursor::Hide, event::EnableMouseCapture)?; // Pantalla aparte, sin cursor, con mouse
    let (w, h) = terminal::size()?;                                  // Tamaño de la terminal
    let mut app = App::nueva(w as usize, h as usize, fps);           // Estado inicial
    let mut l = Lienzo::nuevo(w as usize, h as usize, colores);      // Lienzo del mismo tamaño
    let real = lidar.map(|puerto| {                                  // Lector de un LiDAR real, si se pidió
        let datos = std::sync::Arc::new(std::sync::Mutex::new((Vec::new(), Vec::new()))); // Último escaneo compartido
        let d2 = datos.clone();                                      // Copia para el hilo
        std::thread::spawn(move || { let _ = orion_nucleo::lidar::leer_rplidar(&puerto, usize::MAX, |e| { *d2.lock().unwrap() = (e.angulos.clone(), e.distancias.clone()); }); }); // Solo lee el sensor (no mueve nada)
        datos                                                        // Devuelve el acceso compartido
    });                                                              // Fin del lector
    let mut previo = Instant::now();                                 // Momento del cuadro anterior
    let mut cuadros = 0u32;                                          // Cuadros desde la última medición
    let mut medicion = Instant::now();                               // Inicio de la medición de fps y CPU
    let mut sucio = true;                                            // Si hay que redibujar
    'bucle: loop {                                                   // Bucle principal
        let espera = if app.animada() { Duration::from_secs_f32(1.0 / app.fps) } else { Duration::from_millis(500) }; // Quieta: despierta 2 veces por segundo
        let limite = previo + espera;                                // Momento del próximo cuadro
        while let Some(resto) = limite.checked_duration_since(Instant::now()) { // Mientras quede tiempo
            if !event::poll(resto)? { break; }                       // Nada pasó: toca dibujar
            let ev = match event::read()? {                          // Traduce el evento
                Event::Key(k) if k.kind == KeyEventKind::Press => Some(Ev::Tecla(k.code)), // Tecla
                Event::Mouse(m) => match m.kind {                    // Mouse
                    MouseEventKind::Down(MouseButton::Left) => Some(Ev::Clic(m.column as i32, m.row as i32)), // Clic
                    MouseEventKind::Drag(MouseButton::Left) => Some(Ev::Arrastre(m.column as i32, m.row as i32)), // Arrastre
                    MouseEventKind::Up(_) => Some(Ev::Soltar),       // Soltar
                    MouseEventKind::ScrollDown => Some(Ev::Rueda(1)), // Rueda hacia abajo
                    MouseEventKind::ScrollUp => Some(Ev::Rueda(-1)), // Rueda hacia arriba
                    _ => None,                                       // Movimiento sin botón: nada
                },                                                   // Fin del mouse
                Event::Resize(w, h) => Some(Ev::Tam(w as usize, h as usize)), // Cambio de tamaño
                _ => None,                                           // Otros eventos
            };                                                       // Fin de la traducción
            if let Some(ev) = ev {                                   // Si hubo evento útil
                if let Ev::Tam(w, h) = ev { l = Lienzo::nuevo(w, h, colores); } // Nuevo lienzo al cambiar el tamaño
                if !atender(&mut app, &l, ev) { break 'bucle; }      // Atiende o sale
                sucio = true;                                        // Hay que redibujar
            }                                                        // Fin del evento
        }                                                            // Fin de la espera
        let ahora = Instant::now();                                  // Momento actual
        let dt = (ahora - previo).as_secs_f32();                     // Segundos desde el cuadro anterior
        previo = ahora;                                              // Recuerda el momento
        if let Some(d) = &real { let (a, m) = d.lock().unwrap().clone(); if !a.is_empty() { app.lidar.cargar_2d(&a, &m); } } // Escaneo real más reciente
        if app.animada() || sucio {                                  // Solo dibuja si algo cambia
            app.paso(dt);                                            // Avanza animaciones
            dibujar(&mut app, &mut l);                               // Arma el cuadro
            l.volcar(&mut salida)?;                                  // Envía solo lo que cambió
            cuadros += 1;                                            // Cuenta el cuadro
            sucio = false;                                           // Ya está dibujado
        }                                                            // Fin del dibujo
        if medicion.elapsed().as_secs_f32() >= 1.0 {                 // Una vez por segundo
            let s = medicion.elapsed().as_secs_f32();                // Segundos medidos
            app.medido = cuadros as f32 / s;                         // Cuadros por segundo reales
            let t = ticks_propios();                                 // Ticks de CPU usados
            app.cpu = ((t - app.cpu.1) as f32 / 100.0 / s * 100.0, t, Instant::now()); // % de un núcleo (100 ticks por segundo)
            cuadros = 0;                                             // Reinicia la cuenta
            medicion = Instant::now();                               // Reinicia el reloj
            if app.pest == 7 { sucio = true; }                       // SISTEMA se actualiza cada segundo
        }                                                            // Fin de la medición
    }                                                                // Fin del bucle
    execute!(salida, event::DisableMouseCapture, cursor::Show, terminal::LeaveAlternateScreen)?; // Deja la terminal como estaba
    terminal::disable_raw_mode()                                     // Teclas normales
}                                                                    // Fin de terminal_real

// Modo guion: reproduce eventos escritos y graba los cuadros (para videos de demostración)

fn tecla(n: &str) -> KeyCode {                                       // Nombre de tecla → código
    match n { "arriba" => KeyCode::Up, "abajo" => KeyCode::Down, "izq" => KeyCode::Left, "der" => KeyCode::Right, "enter" => KeyCode::Enter, "esc" => KeyCode::Esc, "tab" => KeyCode::Tab, "borrar" => KeyCode::Backspace, s => KeyCode::Char(s.chars().next().unwrap_or(' ')) } // Nombres en español
}                                                                    // Fin de tecla

fn guion(ruta: &str, captura: &str, w: usize, h: usize, fps: f32) -> std::io::Result<()> { // Corre un guion y graba un cuadro JSON por paso
    let mut eventos: Vec<(f32, Ev)> = Vec::new();                    // Eventos con su segundo
    let mut fin = 0.0f32;                                            // Segundo final
    for linea in std::fs::read_to_string(ruta)?.lines() {            // Lee el guion línea por línea
        let p: Vec<&str> = linea.split_whitespace().collect();       // Palabras de la línea
        if p.len() < 2 || p[0].starts_with('#') { continue; }        // Vacía o comentario
        let t: f32 = p[0].parse().unwrap_or(0.0);                    // Segundo del evento
        let n = |i: usize| p.get(i).and_then(|v| v.parse::<i32>().ok()).unwrap_or(0); // Número en la posición i
        match p[1] {                                                 // Tipo de evento
            "tecla" => eventos.push((t, Ev::Tecla(tecla(p.get(2).copied().unwrap_or(" "))))), // Una tecla
            "texto" => for (k, c) in linea.splitn(3, ' ').nth(2).unwrap_or("").chars().enumerate() { eventos.push((t + k as f32 * 0.06, Ev::Tecla(KeyCode::Char(c)))); }, // Escribe letra por letra cada 0,06 s
            "clic" => { eventos.push((t, Ev::Clic(n(2), n(3)))); eventos.push((t + 0.1, Ev::Soltar)); } // Clic y soltar
            "arrastre" => {                                          // Arrastre suave de un punto a otro
                let dur = p.get(6).and_then(|v| v.parse::<f32>().ok()).unwrap_or(1.0); // Duración en s
                eventos.push((t, Ev::Clic(n(2), n(3))));             // Aprieta
                for k in 1..=20 { let u = k as f32 / 20.0; eventos.push((t + u * dur, Ev::Arrastre(n(2) + ((n(4) - n(2)) as f32 * u) as i32, n(3) + ((n(5) - n(3)) as f32 * u) as i32))); } // 20 pasos
                eventos.push((t + dur + 0.05, Ev::Soltar));          // Suelta
            }                                                        // Fin del arrastre
            "rueda" => eventos.push((t, Ev::Rueda(n(2)))),           // Rueda
            "fin" => fin = t,                                        // Fin del guion
            _ => {}                                                  // Desconocido
        }                                                            // Fin del tipo
    }                                                                // Fin de las líneas
    eventos.sort_by(|a, b| a.0.partial_cmp(&b.0).unwrap());          // Ordena por tiempo
    let mut app = App::nueva(w, h, fps);                             // Estado inicial
    let mut l = Lienzo::nuevo(w, h, Colores::Reales);                // Lienzo del tamaño pedido
    let mut archivo = std::io::BufWriter::new(std::fs::File::create(captura)?); // Archivo de cuadros
    let dt = 1.0 / fps;                                              // Paso fijo en segundos
    let mut k = 0;                                                   // Próximo evento
    let mut t = 0.0;                                                 // Reloj del guion
    while t <= fin {                                                 // Hasta el final
        while k < eventos.len() && eventos[k].0 <= t { let e = eventos[k].1.clone(); if !atender(&mut app, &l, e) { break; } k += 1; } // Eventos que ya tocan
        app.paso(dt);                                                // Avanza animaciones
        app.medido = fps;                                            // Ritmo fijo de la grabación
        app.cpu.0 = f32::NAN;                                        // Sin terminal no se mide la CPU (se muestra «—»)
        dibujar(&mut app, &mut l);                                   // Arma el cuadro
        let mut nada = Vec::new();                                   // Salida descartada
        l.volcar(&mut nada)?;                                        // Cuenta las celdas que se habrían enviado
        writeln!(archivo, "{}", l.a_json(t))?;                       // Graba el cuadro
        t += dt;                                                     // Siguiente paso
    }                                                                // Fin del guion
    Ok(())                                                           // Listo
}                                                                    // Fin de guion

// Punto de entrada

fn main() {                                                          // Lee opciones y arranca
    let args: Vec<String> = std::env::args().collect();              // Argumentos de la línea de comandos
    let opcion = |n: &str| args.iter().position(|a| a == n).and_then(|i| args.get(i + 1)).cloned(); // Valor de una opción
    let fps = opcion("--fps").and_then(|v| v.parse().ok()).unwrap_or(15.0f32).clamp(2.0, 30.0); // Cuadros por segundo (2 a 30)
    if let Some(g) = opcion("--guion") {                             // Modo grabación
        let (w, h) = opcion("--tam").and_then(|v| v.split_once('x').map(|(a, b)| (a.parse().unwrap_or(160), b.parse().unwrap_or(45)))).unwrap_or((160, 45)); // Tamaño en celdas
        let cap = opcion("--captura").unwrap_or_else(|| "cuadros.jsonl".into()); // Archivo de salida
        if let Err(e) = guion(&g, &cap, w, h, fps) { eprintln!("error: {e}"); std::process::exit(1); } // Corre y avisa errores
        return;                                                      // Termina
    }                                                                // Fin del modo grabación
    let reales = std::env::var("COLORTERM").map(|v| v.contains("truecolor") || v.contains("24bit")).unwrap_or(false); // ¿La terminal tiene color real?
    let colores = if args.iter().any(|a| a == "--256") || !reales { Colores::De256 } else { Colores::Reales }; // Modo de color
    if let Err(e) = terminal_real(fps, colores, opcion("--lidar")) { let _ = terminal::disable_raw_mode(); eprintln!("error: {e}"); std::process::exit(1); } // Corre y avisa errores
}                                                                    // Fin de main
