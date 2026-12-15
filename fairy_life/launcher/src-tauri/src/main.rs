// FairyLife_OS — Tauri native shell
// Spawns Python launcher on start, then opens the Lion Browser webview.
// opt-level = "z" keeps the binary small and startup fast.

#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

use std::process::Command;
use std::sync::OnceLock;
use std::thread;
use std::time::Duration;

static PYTHON_PROC: OnceLock<std::process::Child> = OnceLock::new();

/// Spawn the Python launcher (non-blocking).
/// Returns immediately; the bridge will be ready within ~300ms.
fn spawn_python_backend() {
    let launcher = std::env::current_exe()
        .ok()
        .and_then(|p| p.parent().map(|d| d.join("../../../launcher.py")))
        .unwrap_or_else(|| std::path::PathBuf::from("launcher.py"));

    if let Ok(child) = Command::new("python3")
        .arg(launcher)
        .spawn()
    {
        // Store so we can terminate on exit (best-effort via OnceLock)
        let _ = PYTHON_PROC.set(child);
    }
}

/// Wait for cure-bridge health endpoint to be ready (max 5s).
fn wait_for_bridge(port: u16) {
    let url = format!("http://127.0.0.1:{}/health", port);
    for _ in 0..50 {
        if let Ok(resp) = ureq::get(&url).call() {
            if resp.status() == 200 { return; }
        }
        thread::sleep(Duration::from_millis(100));
    }
}

#[tauri::command]
fn get_mente_state() -> serde_json::Value {
    let url = "http://127.0.0.1:7333/mente";
    match ureq::get(url).call() {
        Ok(resp) => resp.into_json::<serde_json::Value>().unwrap_or_default(),
        Err(_)   => serde_json::json!({ "error": "bridge offline" }),
    }
}

#[tauri::command]
fn get_full_state() -> serde_json::Value {
    let url = "http://127.0.0.1:7333/state";
    match ureq::get(url).call() {
        Ok(resp) => resp.into_json::<serde_json::Value>().unwrap_or_default(),
        Err(_)   => serde_json::json!({ "error": "bridge offline" }),
    }
}

fn main() {
    // Stage 1 — spawn Python services immediately (async, non-blocking)
    spawn_python_backend();

    // Stage 2 — give bridge ~300ms to bind its port before the window opens
    thread::sleep(Duration::from_millis(300));

    // Stage 3 — build Tauri app
    tauri::Builder::default()
        .invoke_handler(tauri::generate_handler![get_mente_state, get_full_state])
        .setup(|_app| {
            // Optional: wait up to 5s for bridge readiness in debug mode
            #[cfg(debug_assertions)]
            wait_for_bridge(7333);
            Ok(())
        })
        .run(tauri::generate_context!())
        .expect("error while running FairyLife OS");
}
