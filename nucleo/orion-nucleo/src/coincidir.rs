//! Coincidir: compara una idea escrita por la persona con textos guardados (videos, proyectos, programas) y dice
//! cuánto calzan y por qué. Sin IA ni internet: palabras sin tildes, raíz corta (5 letras) y un diccionario
//! español-inglés pequeño, porque mucho material de referencia está en inglés.
//! Lo usan el dossier público (`dossier.rs`) y cualquier módulo que quiera «buscar lo que ya tengo sobre esto».

// Preparar las herramientas

use serde_json::Value;                                          // datos JSON
use std::collections::BTreeSet;                                 // conjuntos ordenados de palabras

// Palabras que no aportan (artículos, preposiciones, relleno)

const VACIAS: &[&str] = &["que", "los", "las", "una", "uno", "unos", "del", "con", "por", "para", "como", "mas", "pero", "esto", "este", "esta", "eso", "ese", "esa", "hay", "tengo", "quiero", "hacer", "algo", "cosa", "cosas", "puedo", "podria", "seria", "tiene", "tienen", "sus", "son", "the", "and", "for", "with", "from", "that", "this", "you", "your", "how", "what", "into", "sobre", "entre", "cuando", "donde", "mismo", "solo", "muy", "todo", "toda", "todos", "idea", "ideas", "mira", "bueno", "ver", "asi", "sola", "mis", "usar", "uso", "nuevo", "nueva", "algun", "alguna", "otro", "otra"];   // sin tildes

// Diccionario pequeño español ↔ inglés

const SINONIMOS: &[(&str, &str)] = &[                           // (español, inglés), sin tildes
    ("caminar", "walk"), ("perro", "dog"), ("pierna", "leg"), ("brazo", "arm"), ("mano", "hand"), ("ojo", "eye"),   // cuerpo y robots
    ("equilibrio", "balance"), ("dron", "drone"), ("helice", "propeller"), ("cohete", "rocket"), ("casco", "helmet"),   // máquinas
    ("voz", "voice"), ("audifono", "earphone"), ("sonido", "sound"), ("teclado", "keyboard"),   // audio
    ("aprendizaje", "learning"), ("refuerzo", "reinforcement"), ("neuronal", "neural"), ("red", "network"),   // IA
    ("simulacion", "simulation"), ("simulador", "simulator"), ("fisica", "physics"), ("motor", "motor"),   // simulación
    ("mundo", "world"), ("camara", "camera"), ("imagen", "image"), ("video", "video"), ("croma", "green"),   // imagen
    ("turbina", "turbine"), ("vuelo", "flight"), ("estructura", "structure"), ("fluido", "fluid"),   // ingeniería
    ("memoria", "memory"), ("persona", "persona"), ("juego", "game"), ("humanoide", "humanoid"), ("actuador", "actuator"),   // varios
];                                                              // fin del diccionario

// Pasar un texto a palabras comparables

fn sin_tildes(c: char) -> char {                                // á→a, é→e, ñ→n…
    match c {                                                   // tabla corta
        'á' | 'à' | 'ä' => 'a', 'é' | 'è' | 'ë' => 'e', 'í' | 'ì' | 'ï' => 'i',   // vocales a, e, i
        'ó' | 'ò' | 'ö' => 'o', 'ú' | 'ù' | 'ü' => 'u', 'ñ' => 'n', _ => c,   // vocales o, u y ñ
    }                                                           // fin de la tabla
}

pub fn palabras(texto: &str) -> Vec<String> {                   // texto → palabras en minúscula, sin tildes
    texto.to_lowercase().chars().map(sin_tildes).collect::<String>()   // normaliza
        .split(|c: char| !c.is_alphanumeric()).filter(|w| w.len() >= 3 && !VACIAS.contains(w)).map(String::from).collect()   // corta y filtra
}

pub fn raiz(w: &str) -> &str {                                  // raíz corta: «caminando» y «caminar» comparten «camin»
    let n = w.char_indices().nth(5).map(|(i, _)| i).unwrap_or(w.len());   // hasta 5 letras
    &w[..n]                                                     // prefijo
}

pub fn consulta(texto: &str) -> BTreeSet<String> {              // palabras de la idea + su traducción
    let mut q: BTreeSet<String> = palabras(texto).into_iter().collect();   // palabras de la persona
    for (es, en) in SINONIMOS {                                 // cada par del diccionario
        if q.iter().any(|w| raiz(w) == raiz(es)) { q.insert(en.to_string()); }   // si dijo la española, suma la inglesa
        if q.iter().any(|w| raiz(w) == raiz(en)) { q.insert(es.to_string()); }   // y al revés
    }                                                           // fin del diccionario
    q                                                           // consulta lista
}

// Puntaje: 3 por palabra en el título, 1 por palabra en el cuerpo

pub fn puntaje(q: &BTreeSet<String>, titulo: &str, cuerpo: &str) -> (usize, Vec<String>) {   // (puntos, palabras que calzaron)
    let t: BTreeSet<String> = palabras(titulo).iter().map(|w| raiz(w).to_string()).collect();   // raíces del título
    let c: BTreeSet<String> = palabras(cuerpo).iter().map(|w| raiz(w).to_string()).collect();   // raíces del cuerpo
    let mut pts = 0;                                            // puntos acumulados
    let mut por = Vec::new();                                   // palabras que explican el calce
    let mut vistas = BTreeSet::new();                           // para no contar dos veces la misma raíz
    for w in q {                                                // cada palabra de la idea
        let r = raiz(w).to_string();                            // su raíz
        if !vistas.insert(r.clone()) { continue; }              // ya contada (sinónimo igual)
        if t.contains(&r) { pts += 3; por.push(w.clone()); }    // está en el título
        else if c.contains(&r) { pts += 1; por.push(w.clone()); }   // está en el cuerpo
    }                                                           // fin de las palabras
    (pts, por)                                                  // resultado
}

// Ayudas para armar respuestas

pub fn texto(v: &Value) -> String {                             // cualquier valor JSON → texto plano para comparar
    match v {                                                   // según el tipo
        Value::String(s) => s.clone(),                          // texto tal cual
        Value::Array(a) => a.iter().map(texto).collect::<Vec<_>>().join(" "),   // lista: une
        Value::Null => String::new(),                           // vacío
        otro => otro.to_string(),                               // números y demás
    }                                                           // fin
}

pub fn primera_frase(s: &str) -> String {                       // primera oración útil, máximo 200 letras
    let f = s.split(". ").find(|f| !f.starts_with("No se encontr") && !f.starts_with("No se pudo")).unwrap_or(s);   // salta avisos de «no encontrado»
    f.chars().take(200).collect::<String>().trim_end_matches('.').to_string() + "."   // recorta y cierra
}

pub fn mejores(mut v: Vec<(usize, Value)>, minimo: usize, n: usize) -> Vec<Value> {   // ordena y corta
    let tope = v.iter().map(|(p, _)| *p).max().unwrap_or(0);    // el mejor puntaje
    v.retain(|(p, _)| *p >= minimo && *p * 2 >= tope);          // calzan lo suficiente y al menos la mitad que el mejor
    v.sort_by(|a, b| b.0.cmp(&a.0));                            // de mayor a menor
    v.into_iter().take(n).map(|(_, x)| x).collect()             // los n mejores
}

pub fn minimo(q: &BTreeSet<String>) -> usize {                  // con ideas cortas basta una palabra
    if q.len() <= 2 { 1 } else { 2 }                            // umbral
}

// Pruebas

#[cfg(test)]                                                    // solo al probar
mod pruebas {                                                   // pruebas de coincidir
    use super::*;                                               // todo lo de arriba

    #[test]                                                     // prueba
    fn traduce_y_compara_raices() {                             // español contra inglés
        let q = consulta("un perro que aprende a caminar");     // idea en español
        let (p, por) = puntaje(&q, "Robot Dog That Taught Itself to Walk", "");   // título en inglés
        assert!(p >= 6 && por.len() >= 2, "{p} {por:?}");       // calzan perro/dog y caminar/walk
    }
}
