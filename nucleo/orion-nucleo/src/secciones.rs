//! Secciones del HUD: bloques ordenados (Juegos, Robótica, Automatización, Ingeniería…). Cada bloque abre una
//! pantalla con sus sub-secciones arriba y abajo todo lo que se puede apretar. Los datos vienen de
//! `config/secciones.json`. La IA navega igual que una persona: abre el bloque, elige la pestaña y aprieta el ítem
//! (acción «mostrar», que el HUD anima paso a paso).

use crate::util::{casa, existe_programa, sin_tilde};
use serde_json::{json, Value};
use std::path::PathBuf;
use std::sync::LazyLock;

static DATOS: LazyLock<Value> = LazyLock::new(|| serde_json::from_str(include_str!("../../../config/secciones.json")).expect("secciones.json"));

fn python_lab() -> String {
    [casa().join(".orion/venvs/lab/bin/python"), PathBuf::from("/opt/orion/lab-venv/bin/python")]
        .into_iter().find(|p| p.exists()).map(|p| p.to_string_lossy().into_owned()).unwrap_or_else(|| "python3".into())
}

fn carpeta_lab() -> String {
    [casa().join(".orion/modulos/lab"), PathBuf::from("/opt/orion/modulos/lab"), PathBuf::from(concat!(env!("CARGO_MANIFEST_DIR"), "/../../orion/modulos/lab"))]
        .into_iter().find(|p| p.exists()).map(|p| p.to_string_lossy().into_owned()).unwrap_or_default()
}

fn terminal() -> Vec<String> {
    for (t, a) in [("foot", ""), ("kitty", ""), ("alacritty", "-e"), ("gnome-terminal", "--"), ("konsole", "-e"), ("xterm", "-e"), ("x-terminal-emulator", "-e")] {
        if existe_programa(t) {
            return [t, a].iter().filter(|s| !s.is_empty()).map(|s| s.to_string()).collect();
        }
    }
    vec![]
}

fn expandir(s: &str) -> String {
    s.replace("{labpy}", &python_lab()).replace("{lab}", &carpeta_lab()).replace("{casa}", &casa().to_string_lossy())
}

/// ¿Está en este equipo? binario en el PATH, «py:modulo» en el Python del laboratorio, ruta, o «siempre».
pub fn instalado(det: &str) -> bool {
    if det.is_empty() || det == "siempre" {
        return true;
    }
    // varias formas de estar instalado (snap, flatpak de sistema o de usuario): basta una
    if det.contains('|') {
        return det.split('|').any(instalado);
    }
    if let Some(m) = det.strip_prefix("py:") {
        let py = PathBuf::from(python_lab());
        let lib = py.parent().and_then(|b| b.parent()).map(|v| v.join("lib"));
        // un paquete (carpeta) o un módulo de un solo archivo (m.py, m.cpython-312-….so)
        return lib.and_then(|l| std::fs::read_dir(l).ok()).into_iter().flatten().flatten().any(|d| {
            let sp = d.path().join("site-packages");
            sp.join(m).is_dir() || std::fs::read_dir(&sp).into_iter().flatten().flatten()
                .any(|f| f.file_name().to_str().is_some_and(|n| n == format!("{m}.py") || (n.starts_with(&format!("{m}.")) && n.ends_with(".so"))))
        });
    }
    if det.contains('/') {
        return PathBuf::from(expandir(det)).exists();
    }
    existe_programa(det)
}

fn con_estado(item: &Value) -> Value {
    let mut x = item.clone();
    x["instalado"] = json!(instalado(item["detectar"].as_str().unwrap_or("siempre")));
    x["icono_bloques"] = json!(crate::iconos::propio(item["id"].as_str().unwrap_or("")).unwrap_or_else(|| crate::iconos::categoria(item["icono"].as_str().unwrap_or("app"))));
    x
}

pub fn listar() -> Value {
    let secs: Vec<Value> = DATOS["secciones"].as_array().into_iter().flatten().map(|s| {
        let mut s = s.clone();
        let mut total = 0;
        let mut listos = 0;
        if let Some(subs) = s["subs"].as_array_mut() {
            for sub in subs {
                if let Some(items) = sub["items"].as_array_mut() {
                    for it in items.iter_mut() {
                        *it = con_estado(it);
                        total += 1;
                        listos += it["instalado"].as_bool().unwrap_or(false) as usize;
                    }
                }
            }
        }
        s["icono_bloques"] = json!(crate::iconos::categoria(s["icono"].as_str().unwrap_or("app")));
        s["total"] = json!(total);
        s["listos"] = json!(listos);
        s
    }).collect();
    json!({"ok": true, "secciones": secs})
}

/// Busca por id o por nombre (sin tildes): sección, sub-sección o ítem. Devuelve (sección, sub, ítem).
pub fn buscar(q: &str) -> Option<(Value, Option<Value>, Option<Value>)> {
    let q = sin_tilde(q.trim());
    if q.is_empty() {
        return None;
    }
    let calza = |v: &Value| v["id"].as_str().is_some_and(|i| sin_tilde(i) == q) || v["nombre"].as_str().is_some_and(|n| sin_tilde(n) == q);
    let secs = DATOS["secciones"].as_array()?;
    // 1) ítem exacto, 2) sub-sección, 3) sección, 4) ítem que contenga la palabra
    for s in secs {
        for sub in s["subs"].as_array().into_iter().flatten() {
            for it in sub["items"].as_array().into_iter().flatten() {
                if calza(it) {
                    return Some((s.clone(), Some(sub.clone()), Some(it.clone())));
                }
            }
        }
    }
    for s in secs {
        for sub in s["subs"].as_array().into_iter().flatten() {
            if calza(sub) {
                return Some((s.clone(), Some(sub.clone()), None));
            }
        }
    }
    for s in secs {
        if calza(s) {
            return Some((s.clone(), None, None));
        }
    }
    for s in secs {
        for sub in s["subs"].as_array().into_iter().flatten() {
            for it in sub["items"].as_array().into_iter().flatten() {
                if it["nombre"].as_str().is_some_and(|n| sin_tilde(n).contains(&q)) {
                    return Some((s.clone(), Some(sub.clone()), Some(it.clone())));
                }
            }
        }
    }
    None
}

/// Abre un ítem (solo los de la lista: nada arbitrario).
pub fn abrir(id: &str) -> Value {
    let Some((_, _, Some(it))) = buscar(id) else {
        return json!({"ok": false, "error": format!("no hay «{id}» en las secciones")});
    };
    let nombre = it["nombre"].as_str().unwrap_or(id).to_string();
    if !instalado(it["detectar"].as_str().unwrap_or("siempre")) {
        return json!({"ok": false, "error": format!("{nombre} no está instalado"), "instalar": it["instalar"], "item": it["id"]});
    }
    let a = &it["abrir"];
    if let Some(app) = a["app"].as_str() {
        return crate::iconos::abrir(app);
    }
    if let Some(h) = a["hud"].as_str() {
        return json!({"ok": true, "abierta": nombre, "hud": h});
    }
    if let Some(p) = a["panel"].as_str() {
        return json!({"ok": true, "abierta": nombre, "panel": p});
    }
    let mut cmd: Vec<String> = if let Some(w) = a["web"].as_str() {
        vec!["xdg-open".into(), w.into()]
    } else if let Some(c) = a["comando"].as_str() {
        let c = expandir(c);
        match c.strip_prefix("{terminal} ") {
            Some(resto) => {
                let t = terminal();
                if t.is_empty() {
                    return json!({"ok": false, "error": "no encontré una terminal para abrirlo"});
                }
                t.into_iter().chain(shlex::split(resto).unwrap_or_default()).collect()
            }
            None => shlex::split(&c).unwrap_or_default(),
        }
    } else {
        vec![]
    };
    if cmd.is_empty() {
        return json!({"ok": false, "error": "sin forma de abrirlo"});
    }
    let p = cmd.remove(0);
    match std::process::Command::new(&p).args(&cmd).current_dir(casa()).stdout(std::process::Stdio::null()).stderr(std::process::Stdio::null()).spawn() {
        Ok(_) => json!({"ok": true, "abierta": nombre}),
        Err(e) => json!({"ok": false, "error": format!("no se pudo abrir {nombre}: {e}")}),
    }
}

/// Pide al HUD que navegue como una persona: abre la sección, la pestaña y (si se pide) aprieta el ítem.
pub fn mostrar(q: &str, apretar: bool) -> Value {
    let Some((s, sub, it)) = buscar(q) else {
        return json!({"ok": false, "error": format!("no encontré «{q}» en las secciones"), "secciones": DATOS["secciones"].as_array().into_iter().flatten().map(|s| s["nombre"].clone()).collect::<Vec<_>>()});
    };
    let orden = json!({"seccion": s["id"], "sub": sub.as_ref().map(|x| x["id"].clone()), "item": it.as_ref().map(|x| x["id"].clone()), "apretar": apretar && it.is_some()});
    let dir = casa().join(".orion/hud/inbox");
    let _ = std::fs::create_dir_all(&dir);
    let id = format!("{}-seccion", chrono::Local::now().format("%H%M%S%3f"));
    match std::fs::write(dir.join(format!("{id}.json")), json!({"id": id, "tipo": "seccion", "titulo": s["nombre"], "datos": orden}).to_string()) {
        Ok(_) => json!({"ok": true, "navega": orden, "seccion": s["nombre"], "sub": sub.map(|x| x["nombre"].clone()), "item": it.map(|x| x["nombre"].clone())}),
        Err(e) => json!({"ok": false, "error": e.to_string()}),
    }
}

/// Mensajes pendientes para el HUD (paneles de la IA y navegación); se entregan una vez.
pub fn bandeja() -> Value {
    let dir = casa().join(".orion/hud/inbox");
    let mut v: Vec<(String, Value)> = std::fs::read_dir(&dir).into_iter().flatten().flatten()
        .filter_map(|e| {
            let p = e.path();
            let j: Value = serde_json::from_str(&std::fs::read_to_string(&p).ok()?).ok()?;
            let _ = std::fs::remove_file(&p);
            Some((e.file_name().to_string_lossy().into_owned(), j))
        }).collect();
    v.sort_by(|a, b| a.0.cmp(&b.0));
    json!({"ok": true, "mensajes": v.into_iter().map(|x| x.1).collect::<Vec<_>>()})
}

pub fn accion(d: &Value) -> Value {
    let t = |k: &str| d[k].as_str().unwrap_or("").to_string();
    match d["accion"].as_str().unwrap_or("listar") {
        "abrir" => abrir(&t("id")),
        "mostrar" => mostrar(&if t("q").is_empty() { t("id") } else { t("q") }, d["apretar"] == true),
        "buscar" => match buscar(&t("q")) {
            Some((s, sub, it)) => json!({"ok": true, "seccion": s["id"], "sub": sub.map(|x| x["id"].clone()), "item": it.map(|x| con_estado(&x))}),
            None => json!({"ok": false}),
        },
        _ => listar(),
    }
}

#[cfg(test)]
mod pruebas {
    use super::*;

    #[test]
    fn secciones_completas_y_navegables() {
        let l = listar();
        let secs = l["secciones"].as_array().unwrap();
        assert!(secs.len() >= 6);
        let mut ids = std::collections::BTreeSet::new();
        for s in secs {
            assert!(crate::iconos::categorias().contains(&s["icono"].as_str().unwrap()), "{}", s["id"]);
            for sub in s["subs"].as_array().unwrap() {
                for it in sub["items"].as_array().unwrap() {
                    let id = it["id"].as_str().unwrap();
                    assert!(ids.insert(id.to_string()), "id repetido: {id}");
                    assert!(it["abrir"].is_object() && it["que_hace"].as_str().unwrap().len() > 8, "{id}");
                    assert!(crate::iconos::categorias().contains(&it["icono"].as_str().unwrap()), "{id}");
                    if let Some(app) = it["abrir"]["app"].as_str() {
                        assert!(crate::iconos::conocidas().iter().any(|a| a["id"] == app), "app desconocida {app}");
                    }
                }
            }
        }
        // Buscar como lo diría una persona.
        assert_eq!(buscar("robótica").unwrap().0["id"], "robotica");
        assert_eq!(buscar("simulaciones").unwrap().1.unwrap()["id"], "simulaciones");
        let (s, sub, it) = buscar("mujoco").unwrap();
        assert_eq!((s["id"].as_str(), sub.unwrap()["id"].as_str(), it.unwrap()["id"].as_str()), (Some("robotica"), Some("simulaciones"), Some("mujoco")));
        assert_eq!(buscar("cloud gaming").unwrap().1.unwrap()["id"], "nube");
        assert!(buscar("nada-que-ver").is_none());
        // Navegar deja la orden en la bandeja del HUD y se entrega una sola vez.
        let d = tempfile::tempdir().unwrap();
        std::env::set_var("HOME", d.path());
        assert_eq!(mostrar("mujoco", true)["navega"]["apretar"], true);
        let b = bandeja();
        assert_eq!(b["mensajes"][0]["tipo"], "seccion");
        assert_eq!(b["mensajes"][0]["datos"]["item"], "mujoco");
        assert_eq!(bandeja()["mensajes"].as_array().unwrap().len(), 0);
        assert_eq!(abrir("no-existe")["ok"], false);
    }
}
