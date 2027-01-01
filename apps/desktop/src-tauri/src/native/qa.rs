//! Debug-only driver. Fixed synthetic input, unique output under ignored QA data.
//! Never accept a path or a script from the WebView.
use std::{
    path::PathBuf,
    sync::{
        atomic::{AtomicUsize, Ordering},
        OnceLock,
    },
};

#[cfg(not(debug_assertions))]
compile_error!("native-qa is restricted to debug builds");

static OUTPUT: OnceLock<PathBuf> = OnceLock::new();
static OPENS: AtomicUsize = AtomicUsize::new(0);
static SAVES: AtomicUsize = AtomicUsize::new(0);

pub fn choose(suggestion: Option<&str>) -> Option<PathBuf> {
    let root = PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .join("../../..")
        .canonicalize()
        .ok()?;
    if let Some(name) = suggestion {
        eprintln!("native-qa dialog suggestion: {name}");
        match SAVES.fetch_add(1, Ordering::Relaxed) {
            0 if name == "Épreuve QA.PDF" => return None,
            1 if name == "Épreuve QA.PDF" => (),
            3 => return None,
            n @ (2 | 4) => {
                let folder = OUTPUT
                    .get()?
                    .parent()?
                    .join(if n == 2 { "edited" } else { "radio" });
                std::fs::create_dir(&folder).ok()?;
                return Some(folder.join("copy.pdf"));
            }
            5 => return Some(OUTPUT.get()?.with_file_name("merged.pdf")),
            _ => return None,
        }
        let dir = root.join("data/output/MIG-MVP-002");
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
        match OPENS.fetch_add(1, Ordering::Relaxed) {
            0 => Some(root.join("experiments/migration-native/MIG-MVP-002/fixtures/complex.pdf")),
            1 => OUTPUT.get().cloned(),
            2 => Some(root.join("experiments/migration-native/MIG-003/fixtures/gref-a.pdf")),
            3 => OUTPUT.get().cloned(),
            4 => Some(OUTPUT.get()?.parent()?.join("edited/copy.pdf")),
            5 => Some(root.join("experiments/migration-native/MIG-MVP-003/fixtures/radio.pdf")),
            6 => Some(OUTPUT.get()?.parent()?.join("radio/copy.pdf")),
            7 => Some(root.join("apps/web/e2e/fixtures/conversion-simple-text.pdf")),
            8 => {
                Some(root.join(
                    "experiments/migration-native/MIG-003/fixtures/signature-placeholder.pdf",
                ))
            }
            9 => Some(root.join("apps/web/e2e/fixtures/pdf-links-layout.pdf")),
            _ => None,
        }
    }
}

pub(super) fn converted(format: &str, ext: &str) -> Option<PathBuf> {
    if !matches!(format, "txt" | "html" | "docx" | "png" | "jpeg" | "visual") {
        return None;
    }
    Some(
        OUTPUT
            .get()?
            .with_file_name(format!("converted-{format}.{ext}")),
    )
}

#[derive(serde::Deserialize)]
pub struct QaDiagnostic {
    name: String,
    expected: String,
    obtained: String,
    code: String,
}

#[tauri::command]
pub fn native_qa_result(
    app: tauri::AppHandle,
    window: tauri::WebviewWindow,
    step: u32,
    success: bool,
    timings: Vec<(u32, u32)>,
    diagnostic: QaDiagnostic,
) {
    if let Some(output) = OUTPUT.get().filter(|p| {
        success
            && step == 15
            && p.is_file()
            && [
                "converted-docx.docx",
                "converted-visual.docx",
                "converted-txt.txt",
                "converted-html.html",
                "converted-png.zip",
                "converted-jpeg.jpg",
                "merged.pdf",
            ]
            .iter()
            .all(|name| p.with_file_name(name).is_file())
            && p.with_file_name("radio").join("copy.pdf").is_file()
            && p.with_file_name("edited").join("copy.pdf").is_file()
    }) {
        eprintln!("native-qa dialog steps (step, ms) {timings:?}");
        // Exercise the same close request and WebView ACL as the title bar.
        // The launcher requires both the Destroyed event and a clean exit.
        window.on_window_event(move |event| {
            if matches!(event, tauri::WindowEvent::Destroyed) {
                eprintln!("native-qa PASS step={step} output={}", output.display());
            }
        });
        if window.close().is_ok() {
            return;
        }
    }
    // Bound and sanitize diagnostic values before writing to the local log.
    let safe = |value: &str| {
        value
            .chars()
            .filter(|c| c.is_ascii_alphanumeric() || " -_".contains(*c))
            .take(80)
            .collect::<String>()
    };
    if success {
        eprintln!("native-qa FAIL step={step} name=finalization expected=outputs and close obtained=incomplete code=FINALIZATION");
    } else {
        eprintln!(
            "native-qa FAIL step={step} name={} expected={} obtained={} code={}",
            safe(&diagnostic.name),
            safe(&diagnostic.expected),
            safe(&diagnostic.obtained),
            safe(&diagnostic.code)
        );
    }
    app.exit(1);
}
