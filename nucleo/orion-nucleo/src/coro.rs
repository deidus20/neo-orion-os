//! CORO: varias IAs como una sola. Junta la IA local (Ollama) y las IA en la nube por API (con las claves de la
//! persona) detrás de una sola entrada, la misma para el chat del HUD, la voz, el MCP y cualquier programa que hable
//! «OpenAI» (`http://127.0.0.1:7700/v1`, modelo `orion`).
//!
//! Modos:
//! - `una`: la primera disponible del orden, y si falla, la siguiente.
//! - `enrutar` (por defecto): según la tarea (código, razonar, rápido, general) elige la mejor disponible para eso.
//! - `consenso`: le pregunta a varias a la vez y una IA «juez» junta lo mejor en una sola respuesta. Se pide también
//!   diciendo «pregúntale a todas…».
//!
//! Claves: nunca pasan por el chat. La persona las deja en `~/.orion/claves/<proveedor>` (permiso 600), por ejemplo
//! `install -m 600 /dev/stdin ~/.orion/claves/claude`, o en la variable `ORION_CLAVE_<PROVEEDOR>`.
//! Privacidad: la memoria personal solo va a la IA local, salvo que se active `memoria_a_la_nube`; `solo_local`
//! apaga la nube por completo.

use serde_json::{json, Value};
use std::path::PathBuf;
use std::time::Duration;

pub struct Proveedor {
    pub id: &'static str,
    pub nombre: &'static str,
    pub base: &'static str,
    /// true = API propia de Anthropic; false = compatible con OpenAI.
    pub anthropic: bool,
    /// Palabras para elegir modelo de su lista, en orden de preferencia (el primero que calce).
    pub prefiere: &'static [&'static str],
}

pub const PROVEEDORES: &[Proveedor] = &[
    Proveedor { id: "claude", nombre: "Claude (Anthropic)", base: "https://api.anthropic.com/v1", anthropic: true, prefiere: &["sonnet", "opus", "haiku"] },
    Proveedor { id: "openai", nombre: "OpenAI", base: "https://api.openai.com/v1", anthropic: false, prefiere: &["gpt-5", "gpt-4.1", "gpt-4o"] },
    Proveedor { id: "gemini", nombre: "Gemini (Google)", base: "https://generativelanguage.googleapis.com/v1beta/openai", anthropic: false, prefiere: &["gemini-2.5-pro", "gemini-2.5-flash", "gemini"] },
    Proveedor { id: "grok", nombre: "Grok (xAI)", base: "https://api.x.ai/v1", anthropic: false, prefiere: &["grok-4", "grok-3", "grok"] },
    Proveedor { id: "mistral", nombre: "Mistral", base: "https://api.mistral.ai/v1", anthropic: false, prefiere: &["mistral-large-latest", "mistral-medium-latest", "mistral-small-latest"] },
    Proveedor { id: "deepseek", nombre: "DeepSeek", base: "https://api.deepseek.com/v1", anthropic: false, prefiere: &["deepseek-chat", "deepseek"] },
    Proveedor { id: "qwen", nombre: "Qwen (Alibaba)", base: "https://dashscope-intl.aliyuncs.com/compatible-mode/v1", anthropic: false, prefiere: &["qwen-plus", "qwen-max", "qwen"] },
    Proveedor { id: "kimi", nombre: "Kimi (Moonshot)", base: "https://api.moonshot.ai/v1", anthropic: false, prefiere: &["kimi-k2", "kimi", "moonshot"] },
    Proveedor { id: "glm", nombre: "GLM (Z.ai)", base: "https://api.z.ai/api/paas/v4", anthropic: false, prefiere: &["glm-4.6", "glm-4.5", "glm"] },
    Proveedor { id: "minimax", nombre: "MiniMax", base: "https://api.minimax.io/v1", anthropic: false, prefiere: &["MiniMax-M2", "MiniMax"] },
    Proveedor { id: "cohere", nombre: "Cohere", base: "https://api.cohere.ai/compatibility/v1", anthropic: false, prefiere: &["command-a", "command-r-plus", "command"] },
    Proveedor { id: "perplexity", nombre: "Perplexity", base: "https://api.perplexity.ai", anthropic: false, prefiere: &["sonar-pro", "sonar"] },
    Proveedor { id: "nvidia", nombre: "NVIDIA NIM", base: "https://integrate.api.nvidia.com/v1", anthropic: false, prefiere: &["llama-3.3-70b", "llama"] },
    Proveedor { id: "groq", nombre: "Groq", base: "https://api.groq.com/openai/v1", anthropic: false, prefiere: &["llama-3.3-70b", "llama"] },
    Proveedor { id: "together", nombre: "Together", base: "https://api.together.xyz/v1", anthropic: false, prefiere: &["Llama-3.3-70B", "llama"] },
    Proveedor { id: "hf", nombre: "Hugging Face", base: "https://router.huggingface.co/v1", anthropic: false, prefiere: &["Llama-3.3-70B", "llama"] },
    Proveedor { id: "openrouter", nombre: "OpenRouter", base: "https://openrouter.ai/api/v1", anthropic: false, prefiere: &["openrouter/auto"] },
];

const TAREAS: &[&str] = &["codigo", "razonar", "rapido", "general"];

fn casa() -> PathBuf {
    crate::util::casa()
}

fn archivo_config() -> PathBuf {
    std::env::var_os("ORION_CORO").map(PathBuf::from).unwrap_or_else(|| casa().join(".orion/ia-coro.json"))
}

pub fn proveedor(id: &str) -> Option<&'static Proveedor> {
    PROVEEDORES.iter().find(|p| p.id == id)
}

/// La clave de un proveedor (archivo o variable de entorno). Nunca se muestra ni se devuelve.
fn clave(id: &str) -> Option<String> {
    let env = format!("ORION_CLAVE_{}", id.to_uppercase());
    std::env::var(&env).ok().filter(|s| !s.trim().is_empty())
        .or_else(|| std::fs::read_to_string(casa().join(".orion/claves").join(id)).ok())
        .map(|s| s.trim().to_string()).filter(|s| !s.is_empty())
}

fn base(p: &Proveedor) -> String {
    std::env::var(format!("ORION_CORO_BASE_{}", p.id.to_uppercase())).unwrap_or_else(|_| p.base.to_string())
}

pub fn config() -> Value {
    let mut c = json!({
        "modo": "enrutar",
        "orden": ["local", "claude", "openai", "gemini", "deepseek", "mistral", "qwen", "grok", "openrouter", "groq"],
        "rutas": {
            "codigo": ["claude", "openai", "deepseek", "qwen", "local"],
            "razonar": ["claude", "openai", "gemini", "deepseek", "local"],
            "rapido": ["local", "groq", "gemini", "openai"],
            "general": ["local", "claude", "openai", "gemini", "deepseek", "mistral"]
        },
        "consenso": {"miembros": [], "juez": "", "maximo": 3},
        "modelos": {},
        "memoria_a_la_nube": false,
        "solo_local": false
    });
    if let Some(propia) = std::fs::read_to_string(archivo_config()).ok().and_then(|t| serde_json::from_str::<Value>(&t).ok()) {
        for (k, v) in propia.as_object().into_iter().flatten() {
            if k == "rutas" || k == "consenso" || k == "modelos" {
                for (k2, v2) in v.as_object().into_iter().flatten() {
                    c[k][k2] = v2.clone();
                }
            } else {
                c[k] = v.clone();
            }
        }
    }
    c
}

fn guardar_config(cambios: &Value) -> Result<(), String> {
    let f = archivo_config();
    let mut propia: Value = std::fs::read_to_string(&f).ok().and_then(|t| serde_json::from_str(&t).ok()).unwrap_or_else(|| json!({}));
    for (k, v) in cambios.as_object().into_iter().flatten() {
        if k == "rutas" || k == "consenso" || k == "modelos" {
            for (k2, v2) in v.as_object().into_iter().flatten() {
                propia[k][k2] = v2.clone();
            }
        } else {
            propia[k] = v.clone();
        }
    }
    if let Some(d) = f.parent() {
        std::fs::create_dir_all(d).map_err(|e| e.to_string())?;
    }
    std::fs::write(&f, serde_json::to_string_pretty(&propia).unwrap_or_default()).map_err(|e| e.to_string())
}

/// Qué IA hay de verdad: la local si Ollama tiene modelos; cada nube si tiene su clave (y no está en «solo local»).
pub fn disponibles(c: &Value) -> Vec<String> {
    let mut v = Vec::new();
    if !crate::ia::modelos_locales().is_empty() {
        v.push("local".to_string());
    }
    if c["solo_local"] != true {
        v.extend(PROVEEDORES.iter().filter(|p| clave(p.id).is_some()).map(|p| p.id.to_string()));
    }
    v
}

pub fn clasificar(texto: &str) -> &'static str {
    let t = texto.to_lowercase();
    let tiene = |ps: &[&str]| ps.iter().any(|p| t.contains(p));
    if t.contains("```") || tiene(&["código", "codigo", "programa ", "función", "funcion", "script", "rust", "python", "javascript", "compila", "bug", "depura", "regex", "sql"]) {
        "codigo"
    } else if t.chars().count() > 400 || tiene(&["analiza", "compara", "diseña", "disena", "calcula", "demuestra", "por qué", "por que", "planifica", "estrategia", "evalúa", "evalua"]) {
        "razonar"
    } else if t.chars().count() <= 80 {
        "rapido"
    } else {
        "general"
    }
}

/// Lista de candidatas en orden para una tarea, solo las disponibles; nunca vacía si hay alguna.
pub fn candidatas(c: &Value, tarea: &str, disp: &[String]) -> Vec<String> {
    let lista = |v: &Value| -> Vec<String> { v.as_array().into_iter().flatten().filter_map(|x| x.as_str().map(String::from)).collect() };
    let mut orden = if c["modo"] == "una" { lista(&c["orden"]) } else { lista(&c["rutas"][tarea]) };
    for x in lista(&c["orden"]).into_iter().chain(disp.iter().cloned()) {
        if !orden.contains(&x) {
            orden.push(x);
        }
    }
    orden.into_iter().filter(|x| disp.contains(x)).collect()
}

fn agente(s: u64) -> ureq::Agent {
    ureq::AgentBuilder::new().timeout(Duration::from_secs(s)).build()
}

/// Elige el modelo de un proveedor: el configurado, o el primero de su lista que calce con sus preferencias.
pub fn elegir_modelo(p: &Proveedor, ids: &[String]) -> Option<String> {
    p.prefiere.iter().find_map(|pref| ids.iter().find(|i| i.to_lowercase().contains(&pref.to_lowercase())).cloned())
        .or_else(|| ids.first().cloned())
        .map(|m| m.trim_start_matches("models/").to_string())
}

fn modelo_de(p: &Proveedor, c: &Value, k: &str) -> String {
    if let Some(m) = c["modelos"][p.id].as_str().filter(|m| !m.is_empty()) {
        return m.to_string();
    }
    let mut r = agente(15).get(&format!("{}/models", base(p)));
    r = if p.anthropic { r.set("x-api-key", k).set("anthropic-version", "2023-06-01") } else { r.set("Authorization", &format!("Bearer {k}")) };
    let ids: Vec<String> = r.call().ok().and_then(|r| r.into_json::<Value>().ok())
        .map(|v| v["data"].as_array().or(v["models"].as_array()).into_iter().flatten()
            .filter_map(|m| m["id"].as_str().or(m["name"].as_str()).map(String::from)).collect())
        .unwrap_or_default();
    let m = elegir_modelo(p, &ids).unwrap_or_else(|| p.prefiere[0].to_string());
    if !ids.is_empty() {
        let _ = guardar_config(&json!({"modelos": {p.id: m}})); // se recuerda para no preguntar cada vez
    }
    m
}

/// Una sola IA: devuelve (texto, modelo).
pub fn llamar(via: &str, msgs: &[Value], c: &Value) -> Result<(String, String), String> {
    let (via, modelo_pedido) = via.split_once('/').map(|(a, b)| (a, Some(b.to_string()))).unwrap_or((via, None));
    if via == "local" {
        let disp = crate::ia::modelos_locales();
        let pref: Vec<String> = crate::ia::instalacion()["ia"]["locales"].as_array().into_iter().flatten().filter_map(|x| x.as_str().map(String::from)).collect();
        let modelo = modelo_pedido.or_else(|| crate::ia::elegir(&pref, &disp)).ok_or("no hay IA local descargada")?;
        let r = agente(180).post(&format!("{}/api/chat", crate::ia::ollama()))
            .send_json(json!({"model": modelo, "messages": msgs, "stream": false, "think": false, "options": {"num_ctx": 8192}}))
            .map_err(|e| e.to_string())?.into_json::<Value>().map_err(|e| e.to_string())?;
        return Ok((crate::ia::quitar_pensamiento(r["message"]["content"].as_str().unwrap_or("")), format!("local/{modelo}")));
    }
    let p = proveedor(via).ok_or(format!("no conozco la IA «{via}»"))?;
    let k = clave(p.id).ok_or(format!("falta la clave de {}: guárdala en ~/.orion/claves/{}", p.nombre, p.id))?;
    let modelo = modelo_pedido.unwrap_or_else(|| modelo_de(p, c, &k));
    let r = if p.anthropic {
        let sistema: String = msgs.iter().filter(|m| m["role"] == "system").filter_map(|m| m["content"].as_str()).collect::<Vec<_>>().join("\n\n");
        let resto: Vec<Value> = msgs.iter().filter(|m| m["role"] != "system").cloned().collect();
        agente(180).post(&format!("{}/messages", base(p))).set("x-api-key", &k).set("anthropic-version", "2023-06-01")
            .send_json(json!({"model": modelo, "max_tokens": 4096, "system": sistema, "messages": resto}))
    } else {
        agente(180).post(&format!("{}/chat/completions", base(p))).set("Authorization", &format!("Bearer {k}"))
            .send_json(json!({"model": modelo, "messages": msgs}))
    };
    let v: Value = match r {
        Ok(r) => r.into_json().map_err(|e| e.to_string())?,
        Err(ureq::Error::Status(code, r)) => {
            let cuerpo = r.into_string().unwrap_or_default();
            if code == 404 || cuerpo.contains("model") {
                let _ = guardar_config(&json!({"modelos": {p.id: ""}})); // el modelo guardado ya no existe: se vuelve a elegir
            }
            return Err(format!("{} respondió {code}: {}", p.nombre, cuerpo.chars().take(200).collect::<String>()));
        }
        Err(e) => return Err(e.to_string()),
    };
    let texto = if p.anthropic {
        v["content"].as_array().into_iter().flatten().filter_map(|b| b["text"].as_str()).collect::<Vec<_>>().join("")
    } else {
        v["choices"][0]["message"]["content"].as_str().unwrap_or("").to_string()
    };
    if texto.trim().is_empty() {
        return Err(format!("{} devolvió una respuesta vacía", p.nombre));
    }
    Ok((crate::ia::quitar_pensamiento(&texto), format!("{}/{modelo}", p.id)))
}

/// Mensajes para una IA: el contexto privado (memoria) solo va a la local, salvo que se permita.
fn para(via: &str, msgs: &[Value], privado: &str, c: &Value) -> Vec<Value> {
    let mut m = msgs.to_vec();
    if !privado.is_empty() && (via.starts_with("local") || c["memoria_a_la_nube"] == true) {
        match m.iter_mut().find(|x| x["role"] == "system") {
            Some(s) => s["content"] = json!(format!("{}\n\n{privado}", s["content"].as_str().unwrap_or(""))),
            None => m.insert(0, json!({"role": "system", "content": privado})),
        }
    }
    m
}

pub fn pide_consenso(texto: &str) -> bool {
    let t = texto.to_lowercase();
    ["pregúntale a todas", "preguntale a todas", "pregunta a todas", "todas las ia", "en consenso", "consenso de ia"].iter().any(|p| t.contains(p))
}

/// La entrada única. `via` fija una IA («claude», «openai/gpt-…», «local/qwen3:8b»); `modo` cambia el de la config.
pub fn responder(msgs: &[Value], privado: &str, modo: Option<&str>, via: Option<&str>) -> Value {
    let c = config();
    let disp = disponibles(&c);
    let ultimo = msgs.iter().rev().find(|m| m["role"] == "user").and_then(|m| m["content"].as_str()).unwrap_or("");
    if disp.is_empty() && via.is_none() {
        return json!({"ok": false, "sin_ia": true, "texto": "No hay ninguna IA lista: ni local descargada ni clave de una en la nube. Conéctame a internet para bajar la local, o guarda una clave en ~/.orion/claves/<proveedor>."});
    }
    if let Some(v) = via.filter(|v| !v.is_empty() && *v != "orion" && *v != "auto") {
        return match llamar(v, &para(v, msgs, privado, &c), &c) {
            Ok((t, m)) => json!({"ok": true, "texto": t, "modelo": m, "modo": "directo"}),
            Err(e) => json!({"ok": false, "error": true, "texto": format!("No respondió {v}: {e}")}),
        };
    }
    let modo = modo.map(String::from).unwrap_or_else(|| if pide_consenso(ultimo) { "consenso".into() } else { c["modo"].as_str().unwrap_or("enrutar").into() });
    let tarea = clasificar(ultimo);
    if modo == "consenso" && disp.len() >= 2 {
        return consenso(msgs, privado, &c, &disp, tarea);
    }
    let mut errores = Vec::new();
    for v in candidatas(&c, tarea, &disp) {
        match llamar(&v, &para(&v, msgs, privado, &c), &c) {
            Ok((t, m)) => return json!({"ok": true, "texto": t, "modelo": m, "modo": modo, "tarea": tarea, "fallaron": errores}),
            Err(e) => errores.push(json!({"via": v, "error": e})),
        }
    }
    json!({"ok": false, "error": true, "texto": "Ninguna IA respondió.", "fallaron": errores})
}

fn consenso(msgs: &[Value], privado: &str, c: &Value, disp: &[String], tarea: &str) -> Value {
    let max = c["consenso"]["maximo"].as_u64().unwrap_or(3).clamp(2, 6) as usize;
    let elegidos: Vec<String> = c["consenso"]["miembros"].as_array().into_iter().flatten().filter_map(|x| x.as_str().map(String::from)).filter(|x| disp.contains(x)).collect();
    let miembros: Vec<String> = if elegidos.len() >= 2 { elegidos } else { candidatas(c, tarea, disp) }.into_iter().take(max).collect();
    // Todas a la vez.
    let respuestas: Vec<(String, Result<(String, String), String>)> = std::thread::scope(|s| {
        let hilos: Vec<_> = miembros.iter().map(|v| {
            let m = para(v, msgs, privado, c);
            (v.clone(), s.spawn(move || llamar(v, &m, c)))
        }).collect();
        hilos.into_iter().map(|(v, h)| (v, h.join().unwrap_or_else(|_| Err("se cayó".into())))).collect()
    });
    let buenas: Vec<(String, String)> = respuestas.iter().filter_map(|(_, r)| r.as_ref().ok().cloned()).map(|(t, m)| (m, t)).collect();
    let fallaron: Vec<Value> = respuestas.iter().filter_map(|(v, r)| r.as_ref().err().map(|e| json!({"via": v, "error": e}))).collect();
    if buenas.is_empty() {
        return json!({"ok": false, "error": true, "texto": "Ninguna IA del consenso respondió.", "fallaron": fallaron});
    }
    if buenas.len() == 1 {
        return json!({"ok": true, "texto": buenas[0].1, "modelo": buenas[0].0, "modo": "consenso", "miembros": [buenas[0].0], "fallaron": fallaron});
    }
    let pregunta = msgs.iter().rev().find(|m| m["role"] == "user").and_then(|m| m["content"].as_str()).unwrap_or("");
    let mut juntar = format!("Varias IAs respondieron la misma pregunta. Escribe UNA sola respuesta final, en español de Chile, con lo mejor de cada una: \
        quédate con lo correcto, corrige lo que esté mal, y si discrepan en algo importante dilo en una línea. No menciones a las IAs salvo en esa línea.\n\nPREGUNTA:\n{pregunta}\n");
    for (i, (m, t)) in buenas.iter().enumerate() {
        juntar += &format!("\n--- RESPUESTA {} ({m}) ---\n{t}\n", i + 1);
    }
    let juez_pref = c["consenso"]["juez"].as_str().filter(|j| disp.iter().any(|d| d == j)).map(String::from);
    let jueces: Vec<String> = juez_pref.into_iter().chain(["claude", "openai", "gemini", "deepseek", "local"].iter().map(|s| s.to_string()))
        .chain(disp.iter().cloned()).filter(|j| disp.contains(j)).collect();
    let miembros_ok: Vec<&String> = buenas.iter().map(|(m, _)| m).collect();
    for j in jueces {
        if let Ok((t, mj)) = llamar(&j, &[json!({"role": "user", "content": juntar})], c) {
            return json!({"ok": true, "texto": t, "modelo": mj, "modo": "consenso", "juez": mj, "miembros": miembros_ok, "fallaron": fallaron});
        }
    }
    json!({"ok": true, "texto": buenas[0].1, "modelo": buenas[0].0, "modo": "consenso", "miembros": miembros_ok, "nota": "el juez no respondió: va la primera respuesta", "fallaron": fallaron})
}

/// Clave local de la API compatible con OpenAI (para que otros programas usen el coro). Se crea la primera vez.
pub fn clave_local() -> String {
    let f = casa().join(".orion/claves/orion-api");
    if let Some(k) = std::fs::read_to_string(&f).ok().map(|s| s.trim().to_string()).filter(|s| s.len() >= 32) {
        return k;
    }
    let mut b = [0u8; 24];
    use std::io::Read;
    let _ = std::fs::File::open("/dev/urandom").and_then(|mut r| r.read_exact(&mut b));
    let k = format!("orion-{}", b.iter().map(|x| format!("{x:02x}")).collect::<String>());
    if let Some(d) = f.parent() {
        let _ = std::fs::create_dir_all(d);
    }
    let _ = std::fs::write(&f, &k);
    #[cfg(unix)]
    {
        use std::os::unix::fs::PermissionsExt;
        let _ = std::fs::set_permissions(&f, std::fs::Permissions::from_mode(0o600));
    }
    k
}

/// Estado para el HUD y el MCP: qué hay, qué falta y cómo agregar más (sin mostrar ninguna clave).
pub fn estado() -> Value {
    let c = config();
    let disp = disponibles(&c);
    let nubes: Vec<Value> = PROVEEDORES.iter().map(|p| json!({
        "id": p.id, "nombre": p.nombre, "lista": disp.iter().any(|d| d == p.id), "modelo": c["modelos"][p.id],
        "agregar": format!("install -m 600 /dev/stdin ~/.orion/claves/{}   # pega la clave y Ctrl-D", p.id)
    })).collect();
    json!({"ok": true, "modo": c["modo"], "disponibles": disp, "local": crate::ia::modelos_locales(), "nube": nubes,
           "memoria_a_la_nube": c["memoria_a_la_nube"], "solo_local": c["solo_local"], "rutas": c["rutas"], "consenso": c["consenso"],
           "api": {"url": "http://127.0.0.1:7700/v1", "modelos": ["orion", "orion-consenso", "orion-una"], "clave": "orion-nucleo ia clave"}})
}

/// Acciones del HUD y del MCP. Las claves NO se aceptan aquí: van a archivo, nunca por el chat.
pub fn accion(d: &Value) -> Value {
    match d["que"].as_str().unwrap_or("estado") {
        "preguntar" => {
            let texto = d["texto"].as_str().unwrap_or("");
            responder(&[json!({"role": "user", "content": texto})], "", d["modo"].as_str(), d["via"].as_str())
        }
        "configurar" => {
            let mut cambios = serde_json::Map::new();
            for (k, v) in d["cambios"].as_object().into_iter().flatten() {
                match k.as_str() {
                    "modo" if ["una", "enrutar", "consenso"].contains(&v.as_str().unwrap_or("")) => { cambios.insert(k.clone(), v.clone()); }
                    "memoria_a_la_nube" | "solo_local" if v.is_boolean() => { cambios.insert(k.clone(), v.clone()); }
                    "orden" if v.is_array() => { cambios.insert(k.clone(), v.clone()); }
                    "rutas" if v.as_object().is_some_and(|o| o.keys().all(|t| TAREAS.contains(&t.as_str()))) => { cambios.insert(k.clone(), v.clone()); }
                    "consenso" | "modelos" if v.is_object() => { cambios.insert(k.clone(), v.clone()); }
                    _ => return json!({"ok": false, "error": format!("«{k}» no se puede cambiar así. Las claves se guardan en ~/.orion/claves/<proveedor>, nunca por el chat.")}),
                }
            }
            match guardar_config(&Value::Object(cambios)) {
                Ok(()) => estado(),
                Err(e) => json!({"ok": false, "error": e}),
            }
        }
        _ => estado(),
    }
}

#[cfg(test)]
mod pruebas {
    use super::*;

    #[test]
    fn clasifica_y_elige() {
        assert_eq!(clasificar("hola"), "rapido");
        assert_eq!(clasificar("arregla este código en rust que no compila"), "codigo");
        assert_eq!(clasificar("compara las dos opciones de motor y dime cuál conviene para el brazo con su par y su costo"), "razonar");
        let p = proveedor("openai").unwrap();
        let ids = vec!["whisper-1".to_string(), "gpt-4o".to_string(), "gpt-5-mini".to_string()];
        assert_eq!(elegir_modelo(p, &ids).as_deref(), Some("gpt-5-mini"));
        assert_eq!(elegir_modelo(proveedor("gemini").unwrap(), &["models/gemini-2.5-flash".into()]).as_deref(), Some("gemini-2.5-flash"));
        let c = json!({"modo": "enrutar", "orden": ["local", "claude"], "rutas": {"codigo": ["claude", "local"]}});
        assert_eq!(candidatas(&c, "codigo", &["local".into(), "claude".into()]), vec!["claude", "local"]);
        assert_eq!(candidatas(&c, "codigo", &["local".into()]), vec!["local"]);
        assert!(pide_consenso("Pregúntale a todas cuál es mejor"));
    }

    #[test]
    fn coro_con_nubes_de_prueba() {
        // Dos «nubes» falsas en este equipo (una OpenAI y una Anthropic) y un consenso entre ellas.
        let srv = tiny_http::Server::http("127.0.0.1:0").unwrap();
        let puerto = srv.server_addr().to_ip().unwrap().port();
        std::thread::spawn(move || {
            for mut r in srv.incoming_requests() {
                let mut cuerpo = String::new();
                let _ = r.as_reader().read_to_string(&mut cuerpo);
                let url = r.url().to_string();
                let v: Value = serde_json::from_str(&cuerpo).unwrap_or_default();
                let juez = cuerpo.contains("Varias IAs respondieron");
                assert!(!cuerpo.contains("memoria privada"), "la memoria no debe ir a la nube");
                let resp = if url.ends_with("/models") {
                    json!({"data": [{"id": "gpt-5-mini"}, {"id": "claude-sonnet-x"}]})
                } else if url.contains("/messages") {
                    assert!(v["system"].is_string());
                    json!({"content": [{"type": "text", "text": if juez { "FINAL juntada" } else { "respuesta A" }}]})
                } else {
                    json!({"choices": [{"message": {"content": if juez { "FINAL juntada" } else { "respuesta B" }}}]})
                };
                let _ = r.respond(tiny_http::Response::from_string(resp.to_string()));
            }
        });
        use std::io::Read;
        let dir = std::env::temp_dir().join(format!("orion-coro-{}", std::process::id()));
        std::env::set_var("ORION_CORO", dir.join("coro.json"));
        std::env::set_var("OLLAMA_HOST", "http://127.0.0.1:9"); // sin IA local
        for (id, base) in [("CLAUDE", "a"), ("OPENAI", "b")] {
            std::env::set_var(format!("ORION_CLAVE_{id}"), "prueba");
            std::env::set_var(format!("ORION_CORO_BASE_{id}"), format!("http://127.0.0.1:{puerto}/{base}"));
        }
        let msgs = [json!({"role": "system", "content": "Eres Orión"}), json!({"role": "user", "content": "hola"})];
        let r = responder(&msgs, "memoria privada", None, None);
        assert_eq!(r["ok"], true, "{r}");
        assert!(r["modelo"].as_str().unwrap().starts_with("claude/") || r["modelo"].as_str().unwrap().starts_with("openai/"));
        let r = responder(&[json!({"role": "user", "content": "pregúntale a todas: ¿qué motor uso?"})], "", None, None);
        assert_eq!(r["modo"], "consenso", "{r}");
        assert_eq!(r["texto"], "FINAL juntada");
        assert_eq!(r["miembros"].as_array().unwrap().len(), 2);
        let r = responder(&msgs, "", None, Some("openai"));
        assert_eq!(r["texto"], "respuesta B");
        // Configurar no acepta claves.
        assert_eq!(accion(&json!({"que": "configurar", "cambios": {"clave": "sk-123"}}))["ok"], false);
        assert_eq!(accion(&json!({"que": "configurar", "cambios": {"modo": "una"}}))["modo"], "una");
        for id in ["CLAUDE", "OPENAI"] {
            std::env::remove_var(format!("ORION_CLAVE_{id}"));
            std::env::remove_var(format!("ORION_CORO_BASE_{id}"));
        }
        std::env::remove_var("ORION_CORO");
        std::env::remove_var("OLLAMA_HOST");
        let _ = std::fs::remove_dir_all(dir);
    }
}
