//! Dossier: la colección propia de videos y referencias de cada persona (tutoriales, proyectos que vio, demos), con
//! foto, resumen corto, programas usados, paso a paso y repos. Vive en `~/.local/share/orion/dossier/dossier.json`
//! (nunca en el repo). Los programas se abren desde una lista cerrada (`config/programas-catalogo.json`): si están
//! instalados se abren en el equipo; si no, su alternativa abierta o su página.
//! «coincidencias» toma una idea y busca lo que ya tienes guardado que la toca, más los módulos del sistema
//! (`config/secciones.json`), y arma una guía corta.
//!
//!   accion: lista | agregar (url, titulo, canal, resumen, programas, pasos, repos, categoria) | borrar (id)
//!         | abrir (programa, probar) | coincidencias (texto) | catalogo

// Preparar las herramientas

use crate::coincidir::{consulta, mejores, minimo, primera_frase, puntaje, texto};   // comparar ideas con textos
use serde_json::{json, Value};                                  // datos JSON
use std::path::PathBuf;                                         // rutas
use std::process::{Command, Stdio};                             // lanzar programas

const CATALOGO: &str = include_str!("../../../config/programas-catalogo.json");   // programas que se pueden abrir
const SECCIONES: &str = include_str!("../../../config/secciones.json");   // módulos del sistema

// Dónde se guarda el dossier de la persona

fn archivo() -> PathBuf {                                       // ruta del dossier
    std::env::var_os("ORION_DOSSIER").map(PathBuf::from)        // las pruebas usan otra
        .unwrap_or_else(|| crate::util::casa().join(".local/share/orion/dossier/dossier.json"))   // carpeta de datos del usuario
}

fn leer() -> Value {                                            // dossier actual (vacío si no existe)
    std::fs::read_to_string(archivo()).ok().and_then(|s| serde_json::from_str(&s).ok()).unwrap_or_else(|| json!({"videos": []}))   // lee o crea
}

fn guardar(d: &Value) -> Result<(), String> {                   // escribe el dossier
    let f = archivo();                                          // ruta
    if let Some(p) = f.parent() { std::fs::create_dir_all(p).map_err(|e| e.to_string())?; }   // crea la carpeta
    std::fs::write(&f, serde_json::to_string_pretty(d).unwrap_or_default()).map_err(|e| e.to_string())   // guarda
}

// Sacar el id de YouTube de un enlace (para la foto)

pub fn id_youtube(url: &str) -> Option<String> {                // watch?v=, youtu.be/, shorts/
    let pos = ["v=", "youtu.be/", "/shorts/"].iter().find_map(|m| url.find(m).map(|i| i + m.len()))?;   // dónde empieza el id
    let id: String = url[pos..].chars().take_while(|c| c.is_ascii_alphanumeric() || *c == '-' || *c == '_').collect();   // letras válidas
    (id.len() == 11).then_some(id)                              // los ids de YouTube miden 11
}

fn lista_texto(v: &Value) -> Vec<String> {                      // lista de textos limpia (máx. 20, 300 letras c/u)
    v.as_array().into_iter().flatten().filter_map(|x| x.as_str()).map(|s| s.chars().take(300).collect()).filter(|s: &String| !s.trim().is_empty()).take(20).collect()   // filtra
}

// Agregar, borrar y listar

fn agregar(d: &Value) -> Value {                                // suma un video al dossier
    let url = texto(&d["url"]);                                 // enlace
    let titulo = texto(&d["titulo"]);                           // título
    if titulo.trim().is_empty() && url.trim().is_empty() {      // sin datos
        return json!({"ok": false, "error": "falta el título o el enlace"});   // aviso
    }
    if !url.is_empty() && !url.starts_with("https://") {        // solo enlaces seguros
        return json!({"ok": false, "error": "el enlace debe empezar con https://"});   // aviso
    }
    let cat: Value = serde_json::from_str(CATALOGO).unwrap_or_default();   // catálogo de programas
    let programas: Vec<String> = lista_texto(&d["programas"]).into_iter().filter(|p| cat["programas"].get(p).is_some()).collect();   // solo del catálogo
    let yt = id_youtube(&url);                                  // id para la foto
    let id = format!("v{}", std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).map(|t| t.as_millis()).unwrap_or(0));   // id único por hora
    let nuevo = json!({"id": id, "titulo": titulo.chars().take(200).collect::<String>(), "canal": texto(&d["canal"]).chars().take(120).collect::<String>(),   // datos básicos
        "url": url, "miniatura": yt.as_ref().map(|y| format!("https://i.ytimg.com/vi/{y}/hqdefault.jpg")), "categoria": texto(&d["categoria"]),   // foto y categoría
        "resumen": texto(&d["resumen"]).chars().take(1500).collect::<String>(), "programas": programas, "pasos": lista_texto(&d["pasos"]), "repos": lista_texto(&d["repos"])});   // contenido
    let mut todo = leer();                                      // dossier actual
    if let Some(v) = todo["videos"].as_array_mut() { v.push(nuevo.clone()); }   // agrega
    match guardar(&todo) {                                      // guarda
        Ok(()) => json!({"ok": true, "video": nuevo}),          // listo
        Err(e) => json!({"ok": false, "error": e}),             // falló
    }
}

fn borrar(id: &str) -> Value {                                  // quita un video
    let mut todo = leer();                                      // dossier actual
    let antes = todo["videos"].as_array().map(|v| v.len()).unwrap_or(0);   // cuántos había
    if let Some(v) = todo["videos"].as_array_mut() { v.retain(|x| x["id"] != id); }   // filtra
    let ahora = todo["videos"].as_array().map(|v| v.len()).unwrap_or(0);   // cuántos quedan
    if antes == ahora { return json!({"ok": false, "error": "no encontré ese video"}); }   // no estaba
    guardar(&todo).map(|_| json!({"ok": true})).unwrap_or_else(|e| json!({"ok": false, "error": e}))   // guarda
}

// Abrir un programa del catálogo (lista cerrada)

fn instalado(cmd: &str) -> bool {                               // true si el ejecutable está en el PATH
    let bin = cmd.split_whitespace().next().unwrap_or("");      // nombre del ejecutable
    !bin.is_empty() && crate::util::existe_programa(bin)        // búsqueda en el PATH
}

fn plan(cat: &Value, id: &str) -> Option<Value> {               // cómo abrir: local, alternativa o web
    let p = cat.get(id)?;                                       // ficha
    let local = p["abrir_local"].as_str().unwrap_or("");        // comando local
    if instalado(local) { return Some(json!({"modo": "local", "programa": p["nombre"], "comando": local})); }   // está instalado
    if let Some(alt) = p["alternativa_abierta"].as_str() {      // tiene alternativa
        let al = cat[alt]["abrir_local"].as_str().unwrap_or("");   // su comando
        if instalado(al) { return Some(json!({"modo": "alternativa_local", "programa": cat[alt]["nombre"], "en_vez_de": p["nombre"], "comando": al})); }   // alternativa instalada
    }
    let url = p["url"].as_str().unwrap_or("");                  // página
    if url.starts_with("https://") || url.starts_with("http://") { return Some(json!({"modo": "web", "programa": p["nombre"], "url": url, "alternativa": p["alternativa_abierta"]})); }   // web
    Some(json!({"modo": "interno", "programa": p["nombre"], "ruta": url, "nota": "módulo de Neo Orión: instálalo desde Secciones"}))   // módulo propio
}

fn abrir(d: &Value) -> Value {                                  // abre o dice cómo
    let cat: Value = serde_json::from_str(CATALOGO).unwrap_or_default();   // catálogo
    let Some(pl) = plan(&cat["programas"], d["programa"].as_str().unwrap_or("")) else {   // fuera de la lista
        return json!({"ok": false, "error": "ese programa no está en el catálogo"});   // rechazo
    };
    if d["probar"] == true { return json!({"ok": true, "plan": pl, "lanzado": false}); }   // solo mostrar
    let mut c = if let Some(cmd) = pl["comando"].as_str() {     // comando del catálogo
        let mut c = Command::new("sh"); c.arg("-c").arg(cmd); c   // el texto viene solo del catálogo
    } else if let Some(url) = pl["url"].as_str() {              // página web
        let mut c = Command::new("xdg-open"); c.arg(url); c     // navegador
    } else {                                                    // nada que lanzar
        return json!({"ok": true, "plan": pl, "lanzado": false}); // solo informa
    };
    match c.stdout(Stdio::null()).stderr(Stdio::null()).spawn() {   // lanza en segundo plano
        Ok(_) => json!({"ok": true, "plan": pl, "lanzado": true}),   // abierto
        Err(e) => json!({"ok": false, "plan": pl, "error": e.to_string()}),   // falló
    }
}

// Coincidencias: lo que ya tienes guardado sobre una idea

pub fn coincidencias(idea: &str) -> Value {                     // busca en el dossier y en los módulos
    let q = consulta(idea);                                     // palabras de la idea
    if q.is_empty() { return json!({"ok": false, "error": "cuéntame la idea con un poco más de detalle"}); }   // vacía
    let min = minimo(&q);                                       // umbral
    let cat: Value = serde_json::from_str(CATALOGO).unwrap_or_default();   // catálogo
    let sec: Value = serde_json::from_str(SECCIONES).unwrap_or_default();   // módulos
    let dos = leer();                                           // dossier de la persona

    let videos = mejores(dos["videos"].as_array().into_iter().flatten().map(|v| {   // cada video guardado
        let progs = v["programas"].as_array().into_iter().flatten().map(|p| texto(&cat["programas"][p.as_str().unwrap_or("")]["nombre"])).collect::<Vec<_>>().join(" ");   // nombres de programas
        let (pts, por) = puntaje(&q, &texto(&v["titulo"]), &format!("{} {} {} {}", texto(&v["resumen"]), texto(&v["pasos"]), progs, texto(&v["canal"])));   // puntaje
        let mut f = v.clone(); f["por"] = json!(por); f["puntos"] = json!(pts); (pts, f)   // ficha con puntaje
    }).collect(), min, 4);                                      // los 4 mejores

    let mut items = Vec::new();                                 // módulos del sistema
    for b in sec["secciones"].as_array().into_iter().flatten() {  // cada bloque
        for s in b["subs"].as_array().into_iter().flatten() {   // cada sub-sección
            for it in s["items"].as_array().into_iter().flatten() {   // cada ítem
                let (pts, por) = puntaje(&q, &texto(&it["nombre"]), &texto(&it["que_hace"]));   // puntaje
                items.push((pts, json!({"id": it["id"], "nombre": it["nombre"], "que_hace": it["que_hace"], "bloque": b["nombre"], "por": por})));   // ficha
            }
        }
    }
    let modulos = mejores(items, min.max(2), 3);                // los 3 mejores módulos

    let programas = mejores(cat["programas"].as_object().into_iter().flatten().map(|(id, p)| {   // programas del catálogo
        let (pts, _) = puntaje(&q, &texto(&p["nombre"]), "");   // solo por nombre
        let extra = videos.iter().filter(|v| v["programas"].as_array().map(|a| a.iter().any(|x| x == id.as_str())).unwrap_or(false)).count() * 2;   // los que usan tus videos
        (pts + extra, json!({"id": id, "nombre": p["nombre"], "licencia": p["licencia"], "alternativa": p["alternativa_abierta"]}))   // ficha
    }).collect(), 2, 5);                                        // hasta 5

    let mut guia = Vec::new();                                  // guía en palabras
    for v in &videos {                                          // tus videos
        guia.push(format!("Tu video «{}»{} toca justo esto: {}", texto(&v["titulo"]), if texto(&v["canal"]).is_empty() { String::new() } else { format!(" ({})", texto(&v["canal"])) }, primera_frase(&texto(&v["resumen"]))));   // por qué sirve
    }
    for m in &modulos {                                         // módulos del sistema
        guia.push(format!("En el sistema ya existe «{}» ({}): {}", texto(&m["nombre"]), texto(&m["bloque"]), primera_frase(&texto(&m["que_hace"]))));   // herramienta
    }
    if let Some(p) = programas.first() {                        // programa principal
        guia.push(format!("Para practicarlo, parte con {}{}.", texto(&p["nombre"]), if p["alternativa"].is_string() { format!(" (o su alternativa abierta: {})", texto(&cat["programas"][texto(&p["alternativa"]).as_str()]["nombre"])) } else { String::new() }));   // base práctica
    }
    if guia.is_empty() { guia.push("No hay nada guardado que trate esto todavía: es tema nuevo. Agrega un video o referencia al dossier y la próxima vez aparece.".into()); }   // aviso honesto
    json!({"ok": true, "idea": idea, "videos": videos, "modulos": modulos, "programas": programas, "guia": guia})   // respuesta
}

// Atender al HUD y al MCP

pub fn accion(d: &Value) -> Value {                             // lista cerrada de acciones
    match d["accion"].as_str().unwrap_or("lista") {             // qué pide
        "agregar" => agregar(d),                                // nuevo video
        "borrar" => borrar(d["id"].as_str().unwrap_or("")),     // quitar
        "abrir" => abrir(d),                                    // programa
        "coincidencias" => coincidencias(d["texto"].as_str().unwrap_or("")),   // idea
        "catalogo" => serde_json::from_str(CATALOGO).unwrap_or_default(),   // programas
        _ => { let v = leer(); json!({"ok": true, "total": v["videos"].as_array().map(|a| a.len()).unwrap_or(0), "videos": v["videos"]}) }   // lista
    }
}

// Pruebas

#[cfg(test)]                                                    // solo al probar
mod pruebas {                                                   // pruebas del dossier
    use super::*;                                               // todo lo de arriba

    #[test]                                                     // prueba
    fn agrega_busca_y_borra() {                                 // ciclo completo en un archivo temporal
        let f = std::env::temp_dir().join(format!("dossier-prueba-{}.json", std::process::id()));   // archivo temporal
        std::env::set_var("ORION_DOSSIER", &f);                  // usar ese archivo
        let r = accion(&json!({"accion": "agregar", "url": "https://www.youtube.com/watch?v=YTeWRJPTpnA", "titulo": "I Built a Robot Dog That Taught Itself to Walk", "resumen": "Cuadrúpedo con ESP32 que aprende a caminar con aprendizaje por refuerzo en MuJoCo.", "programas": ["mujoco", "rm -rf"]}));   // agrega
        assert_eq!(r["ok"], true, "{r}");                        // guardado
        assert_eq!(r["video"]["programas"], json!(["mujoco"]));  // el programa inventado se descarta
        assert!(r["video"]["miniatura"].as_str().unwrap().contains("YTeWRJPTpnA"));   // foto desde el enlace
        let c = coincidencias("quiero un perro robot que aprenda a caminar");   // idea en español
        assert!(texto(&c["guia"]).contains("Robot Dog"), "{c}"); // lo encuentra
        let id = r["video"]["id"].as_str().unwrap().to_string(); // id del video
        assert_eq!(accion(&json!({"accion": "borrar", "id": id}))["ok"], true);   // se borra
        assert_eq!(accion(&json!({"accion": "abrir", "programa": "sh -c x"}))["ok"], false);   // fuera del catálogo
        assert_eq!(accion(&json!({"accion": "agregar", "titulo": "x", "url": "javascript:alert(1)"}))["ok"], false);   // enlace inseguro
        let _ = std::fs::remove_file(f);                         // limpia
    }
}
