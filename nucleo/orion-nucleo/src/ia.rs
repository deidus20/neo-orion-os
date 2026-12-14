//! Conversación: IA local (Ollama) y, por el CORO, también las de la nube; con la identidad del instalador y la memoria como contexto.

use serde_json::{json, Value};
use std::time::Duration;

pub fn ollama() -> String {
    std::env::var("OLLAMA_HOST").unwrap_or_else(|_| "http://127.0.0.1:11434".into())
}

fn agente(segundos: u64) -> ureq::Agent {
    ureq::AgentBuilder::new().timeout(Duration::from_secs(segundos)).build()
}

pub fn modelos_locales() -> Vec<String> {
    agente(2)
        .get(&format!("{}/api/tags", ollama()))
        .call()
        .ok()
        .and_then(|r| r.into_json::<Value>().ok())
        .and_then(|v| v["models"].as_array().map(|m| m.iter().filter_map(|x| x["name"].as_str().map(String::from)).collect()))
        .unwrap_or_default()
}

pub fn instalacion() -> Value {
    std::fs::read_to_string("/etc/orion/instalacion.json").ok().and_then(|s| serde_json::from_str(&s).ok()).unwrap_or_else(|| json!({}))
}

/// Elige el modelo: el preferido en la instalación si está descargado; si no, el primero disponible.
pub fn elegir(preferidos: &[String], disponibles: &[String]) -> Option<String> {
    preferidos.iter().find(|m| disponibles.contains(m) || disponibles.contains(&format!("{m}:latest"))).cloned().or_else(|| disponibles.first().cloned())
}

pub fn quitar_pensamiento(t: &str) -> String {
    regex::Regex::new(r"(?s)<think>.*?</think>").unwrap().replace_all(t, "").trim().to_string()
}

/// Chat del HUD y de la voz: pasa por el CORO (IA local y las de la nube como una sola; ver coro.rs).
/// La memoria personal va como contexto privado: solo la ve la IA local, salvo que la persona lo permita.
pub fn charlar(texto: &str, historial: &[Value]) -> Value {
    let inst = instalacion();
    let nombre = inst["identidad"]["nombre"].as_str().unwrap_or("Neo Orión");
    let sistema = format!(
        "Eres {nombre}, el asistente de voz de Neo Orión OS, un Linux que se maneja hablando. Responde en español de Chile, corto y claro (2–4 frases), \
         porque se lee en un HUD y se dice en voz alta. Si te piden una acción física o irreversible, explica que necesita la confirmación de la persona. \
         Si escribes código, cada bloque lleva un título como comentario y CADA línea su comentario corto en español con unidades \
         (regla del sistema, docs/REGLA_CODIGO.md), en cualquier lenguaje."
    );
    let mut privado = String::new();
    if let Ok(m) = crate::memoria::Memoria::abrir(None) {
        let ctx = m.contexto(texto, 1500);
        let _ = m.diario(texto, "chat");
        if !ctx.is_empty() {
            privado = format!("Notas de la memoria que pueden servir:\n{ctx}");
        }
    }
    let mut msgs = vec![json!({"role": "system", "content": sistema})];
    msgs.extend(historial.iter().rev().take(8).rev().cloned());
    msgs.push(json!({"role": "user", "content": texto}));
    crate::coro::responder(&msgs, &privado, None, None)
}

#[cfg(test)]
mod pruebas {
    use super::*;
    #[test]
    fn elige_modelo_y_limpia() {
        let d = vec!["qwen3:8b".to_string(), "gemma3:4b".to_string()];
        assert_eq!(elegir(&["gemma3:4b".into()], &d).as_deref(), Some("gemma3:4b"));
        assert_eq!(elegir(&["llama".into()], &d).as_deref(), Some("qwen3:8b"));
        assert_eq!(elegir(&[], &[]), None);
        assert_eq!(quitar_pensamiento("<think>hmm\nx</think> Hola."), "Hola.");
    }
}
