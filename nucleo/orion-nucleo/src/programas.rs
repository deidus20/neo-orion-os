//! Programas que instala la ISO: nombre y qué hace cada uno, en español.
//!
//! Fuente: config/programas.json (se regenera con herramientas/programas_datos.py). Las listas de
//! config/packages/*.list dicen en qué parte del sistema va cada paquete. La prueba de abajo falla si alguien
//! agrega un paquete a la ISO sin su nombre y descripción.

use serde_json::{json, Value};
use std::sync::LazyLock;

static DATOS: LazyLock<Value> = LazyLock::new(|| serde_json::from_str(include_str!("../../../config/programas.json")).expect("programas.json"));

/// (lista, título para la persona, contenido de la lista)
pub const LISTAS: &[(&str, &str, &str)] = &[
    ("base", "Sistema y arranque", include_str!("../../../config/packages/base.list")),
    ("desktop", "Escritorio", include_str!("../../../config/packages/desktop.list")),
    ("herramientas", "Herramientas de Neo Orión", include_str!("../../../config/packages/herramientas.list")),
    ("ai", "Inteligencia artificial", include_str!("../../../config/packages/ai.list")),
    ("dev", "Programación", include_str!("../../../config/packages/dev.list")),
    ("maker", "Electrónica, CAD e impresión 3D", include_str!("../../../config/packages/maker.list")),
    ("simulacion", "Laboratorio de simulación", include_str!("../../../config/packages/simulacion.list")),
    ("robotics", "Robótica (ROS 2)", include_str!("../../../config/packages/robotics.list")),
    ("navegador", "Navegador", include_str!("../../../config/packages/navegador.list")),
    ("gaming", "Juegos y multimedia", include_str!("../../../config/packages/gaming.list")),
    ("kiosko", "Edición patata (kiosko)", include_str!("../../../config/packages/kiosko.list")),
];

/// Paquetes de una lista, igual que pkg_list en lib/common.sh (sin comentarios ni líneas vacías).
pub fn paquetes(texto: &str) -> Vec<&str> {
    texto.lines().map(|l| l.split('#').next().unwrap_or("")).flat_map(str::split_whitespace).collect()
}

fn instalado(p: &str) -> bool {
    std::path::Path::new(&format!("/var/lib/dpkg/info/{p}.list")).exists()
        || std::path::Path::new(&format!("/var/lib/dpkg/info/{p}:amd64.list")).exists()
}

/// Todo el catálogo, agrupado como lo arma la ISO, con `instalado` según este equipo. `solo_instalados` filtra.
pub fn listar(solo_instalados: bool) -> Value {
    let grupos: Vec<Value> = LISTAS.iter().map(|(id, titulo, txt)| {
        let items: Vec<Value> = paquetes(txt).into_iter().filter(|p| !solo_instalados || instalado(p)).map(|p| {
            let d = &DATOS["paquetes"][p];
            json!({"paquete": p, "nombre": d["nombre"].as_str().unwrap_or(p), "que_hace": d["que_hace"].as_str().unwrap_or(""), "instalado": instalado(p)})
        }).collect();
        json!({"id": id, "titulo": titulo, "programas": items})
    }).collect();
    json!({"ok": true, "grupos": grupos})
}

/// «¿Qué es nvtop?»: busca por paquete o por nombre visible.
pub fn buscar(q: &str) -> Value {
    let q = q.trim().to_lowercase();
    let hits: Vec<Value> = DATOS["paquetes"].as_object().into_iter().flatten()
        .filter(|(k, v)| k.contains(&q) || v["nombre"].as_str().unwrap_or("").to_lowercase().contains(&q))
        .map(|(k, v)| json!({"paquete": k, "nombre": v["nombre"], "que_hace": v["que_hace"]})).take(10).collect();
    json!({"ok": true, "resultados": hits})
}

#[cfg(test)]
mod pruebas {
    use super::*;

    #[test]
    fn todo_programa_de_la_iso_tiene_nombre_y_descripcion() {
        let mut faltan = vec![];
        for (lista, _, txt) in LISTAS {
            for p in paquetes(txt) {
                let d = &DATOS["paquetes"][p];
                if d["nombre"].as_str().unwrap_or("").is_empty() || d["que_hace"].as_str().unwrap_or("").len() < 8 {
                    faltan.push(format!("{lista}: {p}"));
                }
            }
        }
        assert!(faltan.is_empty(), "Agrega nombre y descripción en herramientas/programas_datos.py para: {faltan:?}");
    }

    #[test]
    fn las_listas_de_la_iso_estan_todas() {
        let mut en_disco: Vec<String> = std::fs::read_dir(concat!(env!("CARGO_MANIFEST_DIR"), "/../../config/packages")).unwrap()
            .filter_map(|e| e.ok()?.file_name().to_str()?.strip_suffix(".list").map(String::from)).collect();
        en_disco.sort();
        let mut aqui: Vec<String> = LISTAS.iter().map(|l| l.0.to_string()).collect();
        aqui.sort();
        assert_eq!(en_disco, aqui, "hay una lista nueva en config/packages: súmala a LISTAS");
    }

    #[test]
    fn lista_y_busca() {
        assert_eq!(paquetes("# hola\na b # c\n\n  d"), vec!["a", "b", "d"]);
        let r = listar(false);
        assert!(r["grupos"].as_array().unwrap().iter().any(|g| g["programas"].as_array().unwrap().iter().any(|p| p["paquete"] == "nvtop")));
        assert_eq!(buscar("nvtop")["resultados"][0]["nombre"], "nvtop");
        assert!(buscar("kicad")["resultados"][0]["que_hace"].as_str().unwrap().contains("PCB"));
    }
}
