//! Debug-only driver. Fixed synthetic input, unique output under ignored QA data.
//! Never accept a path or a script from the WebView.
use std::{path::PathBuf, sync::OnceLock};

#[cfg(not(debug_assertions))]
compile_error!("native-qa is restricted to debug builds");

static OUTPUT: OnceLock<PathBuf> = OnceLock::new();

pub fn choose(save: bool) -> Option<PathBuf> {
    let root = PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .join("../../..")
        .canonicalize()
        .ok()?;
    if save {
        let dir = root.join("data/output/MIG-MVP-001");
        std::fs::create_dir_all(&dir).ok()?;
        if dir.canonicalize().ok()? != dir {
            return None;
        }
        let path = tempfile::Builder::new()
            .prefix("desktop-")
            .tempdir_in(dir)
            .ok()?
            .keep()
            .join("copy.pdf");
        OUTPUT.set(path.clone()).ok()?;
        Some(path)
    } else {
        Some(OUTPUT.get().cloned().unwrap_or_else(|| {
            root.join("experiments/migration-native/MIG-003/fixtures/geometry.pdf")
        }))
    }
}

#[tauri::command]
pub fn native_qa_result(app: tauri::AppHandle, step: u32, success: bool) {
    if success && OUTPUT.get().is_some_and(|p| p.is_file()) {
        eprintln!(
            "native-qa PASS step={step} output={}",
            OUTPUT.get().unwrap().display()
        );
        app.exit(0);
    } else {
        eprintln!("native-qa FAIL step={step}");
        app.exit(1);
    }
}
