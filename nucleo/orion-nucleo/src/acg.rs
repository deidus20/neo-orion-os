//! acg.rs — Puente del HUD con ACG (Biblia ACG): seguimiento de fases y arranque de ACG Studio. Solo lectura y simulación.   // qué es

// Preparar las herramientas

use serde_json::{json, Value};                                  // JSON
use std::net::{SocketAddr, TcpStream};                          // ver si Studio ya escucha
use std::path::PathBuf;                                         // rutas
use std::time::Duration;                                        // tiempo de espera

const PUERTO: u16 = 7810;                                       // puerto local de ACG Studio

// Buscar la carpeta del módulo ACG (ISO, instalación de usuario o repositorio)

fn carpeta() -> Option<PathBuf> {                               // devuelve la primera carpeta que exista
    [PathBuf::from("/opt/orion/modulos/acg"),                   // ISO
     crate::util::casa().join(".orion/modulos/acg"),            // instalación de usuario
     PathBuf::from(concat!(env!("CARGO_MANIFEST_DIR"), "/../../orion/modulos/acg"))]   // repositorio (desarrollo)
        .into_iter().find(|p| p.join("fases.json").exists())    // la primera con fases.json
}                                                               // fin de carpeta

// Ver si Studio está corriendo

fn studio_activo() -> bool {                                    // true si el puerto responde
    let dir: SocketAddr = ([127, 0, 0, 1], PUERTO).into();      // 127.0.0.1:7810
    TcpStream::connect_timeout(&dir, Duration::from_millis(200)).is_ok()   // intenta conectar 0,2 s
}                                                               // fin de studio_activo

// Acciones que pide el HUD

pub fn accion(d: &Value) -> Value {                             // {accion: "fases" | "studio"}
    let Some(dir) = carpeta() else { return json!({"ok": false, "error": "ACG no está instalado"}) };   // sin módulo
    match d["accion"].as_str().unwrap_or("fases") {             // qué se pide
        "fases" => {                                            // seguimiento F0–F13
            let txt = std::fs::read_to_string(dir.join("fases.json")).unwrap_or_default();   // lee el archivo
            let mut v: Value = serde_json::from_str(&txt).unwrap_or(json!({}));   // lo interpreta
            v["ok"] = json!(true);                              // marca de éxito
            v["studio"] = json!({"activo": studio_activo(), "url": format!("http://127.0.0.1:{PUERTO}/")});   // estado de Studio
            v                                                   // devuelve
        }                                                       // fin de fases
        "studio" => {                                           // abrir ACG Studio
            if !studio_activo() {                               // no está corriendo
                let consola = ["/usr/local/bin/orion-acg".into(), dir.join("orion-acg")].into_iter().find(|p: &PathBuf| p.exists());   // dónde está orion-acg
                let Some(c) = consola else { return json!({"ok": false, "error": "no encontré orion-acg"}) };   // sin consola
                if let Err(e) = std::process::Command::new(c).args(["studio", &PUERTO.to_string()]).stdout(std::process::Stdio::null()).stderr(std::process::Stdio::null()).spawn() {   // lo lanza aparte
                    return json!({"ok": false, "error": format!("no pude iniciar Studio: {e}")});   // error explicado
                }                                               // fin del lanzamiento
                for _ in 0..40 { if studio_activo() { break; } std::thread::sleep(Duration::from_millis(250)); }   // espera hasta 10 s
            }                                                   // fin de si no estaba
            json!({"ok": studio_activo(), "url": format!("http://127.0.0.1:{PUERTO}/")})   // dirección para abrir
        }                                                       // fin de studio
        otra => json!({"ok": false, "error": format!("acción desconocida: {otra}")}),   // otra cosa
    }                                                           // fin del match
}                                                               // fin de accion

#[cfg(test)]                                                    // solo en pruebas
mod pruebas {                                                   // pruebas del puente
    use super::*;                                               // trae lo de arriba
    #[test]                                                     // una prueba
    fn lee_las_fases_del_repositorio() {                        // el HUD recibe F0–F13
        let v = accion(&json!({"accion": "fases"}));            // pide las fases
        assert_eq!(v["ok"], json!(true));                       // encontró el archivo
        let ids: Vec<&str> = v["fases"].as_array().unwrap().iter().map(|f| f["id"].as_str().unwrap()).collect();   // ids
        assert_eq!(ids.len(), 14);                              // de F0 a F13
        assert!(v["fases"].as_array().unwrap().iter().any(|f| f["id"] == "F12" && f["estado"] == "bloqueada"));   // F12 bloqueada
    }                                                           // fin de la prueba
}                                                               // fin de pruebas
