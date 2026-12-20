//! Experimental profile. No legacy commands, URL, shell plugin or child process.
mod publication;
use crate::native_open_payload::OpenPayload;
use pdf_core::{Document, Error, MAX_BYTES, MAX_PAGES};
use serde::Deserialize;
use serde_json::{json, Value};
use std::{
    collections::HashMap,
    fs::File,
    io::Read,
    path::PathBuf,
    sync::{Arc, Mutex},
};
use tauri::{ipc::Response, Manager, State, WebviewWindow};

type Result<T> = std::result::Result<T, &'static str>;
#[derive(Default)]
struct Session {
    next: u64,
    sources: HashMap<String, Vec<u8>>,
    uncertain: bool,
}
type Store = Arc<Mutex<Session>>;

fn caller(window: &WebviewWindow) -> Result<()> {
    let url = window.url().map_err(|_| "PermissionDenied")?;
    if window.label() != "main"
        || !matches!(
            (url.scheme(), url.host_str()),
            ("tauri", Some("localhost")) | ("http" | "https", Some("tauri.localhost"))
        )
    {
        return Err("PermissionDenied");
    }
    Ok(())
}

#[tauri::command]
fn native_status(window: WebviewWindow) -> Result<Value> {
    caller(&window)?;
    Ok(
        json!({"ipc":{"major":1,"minor":0},"profile":"native","engineBuild":"rust-flat-v1","capabilities":["compose"]}),
    )
}

fn code(error: Error) -> &'static str {
    match error {
        Error::Invalid => "InvalidPdf",
        Error::Protected => "PermissionDenied",
        Error::Unsupported | Error::InvalidPlan => "Unsupported",
        Error::Limit => "ResourceLimit",
        Error::Integrity => "IntegrityFailed",
    }
}

fn read_pdf(path: &std::path::Path) -> Result<Vec<u8>> {
    if !path.symlink_metadata().is_ok_and(|m| m.is_file()) {
        return Err("Io");
    }
    let mut bytes = Vec::new();
    File::open(path)
        .map_err(|_| "Io")?
        .take(MAX_BYTES as u64 + 1)
        .read_to_end(&mut bytes)
        .map_err(|_| "Io")?;
    if bytes.len() > MAX_BYTES {
        return Err("ResourceLimit");
    }
    Ok(bytes)
}

fn choose(save: bool) -> Option<PathBuf> {
    let dialog = rfd::FileDialog::new().add_filter("PDF", &["pdf", "PDF"]);
    if save {
        dialog
            .set_title("Enregistrer une nouvelle copie")
            .set_file_name("copie.pdf")
            .save_file()
    } else {
        dialog.set_title("Ouvrir un PDF simple").pick_file()
    }
}

// One job and at most one incoming replacement. Never drop the displayed source
// before PDF.js validates the new document.
#[tauri::command]
async fn native_open(window: WebviewWindow, state: State<'_, Store>) -> Result<Response> {
    caller(&window)?;
    let store = state.inner().clone();
    tauri::async_runtime::spawn_blocking(move || {
        let mut session = store.try_lock().map_err(|_| "Conflict")?;
        if session.sources.len() >= 2 {
            return Err("ResourceLimit");
        }
        let path = choose(false).ok_or("Cancelled")?;
        let bytes = read_pdf(&path)?;
        Document::open(&bytes).map_err(code)?;
        session.next += 1;
        let id = format!("source-{}", session.next);
        let mut payload = OpenPayload::default();
        payload.push_file(
            id.clone(),
            path.file_name().ok_or("Io")?.to_string_lossy().into_owned(),
            bytes.clone(),
        );
        let frame = payload.encode().map_err(|_| "ResourceLimit")?;
        session.sources.insert(id, bytes);
        Ok(Response::new(frame))
    })
    .await
    .map_err(|_| "EngineUnavailable")?
}

#[tauri::command]
fn native_release(window: WebviewWindow, state: State<'_, Store>, id: String) -> Result<()> {
    caller(&window)?;
    state
        .try_lock()
        .map_err(|_| "Conflict")?
        .sources
        .remove(&id);
    Ok(())
}

#[tauri::command]
fn native_info(window: WebviewWindow, state: State<'_, Store>, id: String) -> Result<Vec<usize>> {
    caller(&window)?;
    let session = state.try_lock().map_err(|_| "Conflict")?;
    Ok(Document::open(session.sources.get(&id).ok_or("Conflict")?)
        .map_err(code)?
        .rotations())
}

// Strict subset of MIG-005 ComposeInput. Unrecognized edits, passwords, options,
// assets and secondary effects must fail admission, including on an untrusted IPC call.
#[derive(Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
struct ComposeInput {
    plan: Plan,
    plan_version: u8,
    plan_revision: u64,
    occurrences: Vec<Occurrence>,
}
#[derive(Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
struct Plan {
    schema_version: u8,
    pages: Vec<Page>,
    export_options: (),
    save_to_output_dir: bool,
}
#[derive(Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
struct Page {
    source_document_id: String,
    source_page_index: usize,
    rotation: usize,
}
#[derive(Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
struct Occurrence {
    occurrence_id: String,
    source_id: String,
    source_page_index: usize,
    rotation_delta: usize,
    required_capabilities: Vec<String>,
}

impl ComposeInput {
    fn parse(raw: &str) -> Result<Self> {
        if raw.len() > 256 * 1024 {
            return Err("ResourceLimit");
        }
        let request: Self = serde_json::from_str(raw).map_err(|_| "Unsupported")?;
        let plan = &request.plan;
        let () = plan.export_options;
        if request.plan_version != 2
            || plan.schema_version != 2
            || plan.save_to_output_dir
            || request.plan_revision > 9_007_199_254_740_991
            || !(1..=MAX_PAGES).contains(&plan.pages.len())
            || plan.pages.len() != request.occurrences.len()
        {
            return Err("ProtocolError");
        }
        for (page, occ) in plan.pages.iter().zip(&request.occurrences) {
            if page.source_document_id != plan.pages[0].source_document_id
                || occ.source_id != page.source_document_id
                || occ.source_page_index != page.source_page_index
                || occ.rotation_delta != page.rotation
                || occ.occurrence_id != format!("p{}", page.source_page_index)
                || !occ.required_capabilities.is_empty()
            {
                return Err("Unsupported");
            }
        }
        Ok(request)
    }
}

#[tauri::command]
async fn native_compose(
    window: WebviewWindow,
    state: State<'_, Store>,
    ipc: [u8; 2],
    input: String,
) -> Result<Value> {
    caller(&window)?;
    if ipc != [1, 0] {
        return Err("ProtocolError");
    }
    let request = ComposeInput::parse(&input)?;
    let store = state.inner().clone();
    tauri::async_runtime::spawn_blocking(move || {
        let mut session = store.try_lock().map_err(|_| "Conflict")?;
        if session.uncertain {
            return Err("CommitUnknown");
        }
        let pages = &request.plan.pages;
        let source = session
            .sources
            .get(&pages[0].source_document_id)
            .ok_or("Conflict")?;
        let plan: Vec<_> = pages
            .iter()
            .map(|p| (p.source_page_index, p.rotation))
            .collect();
        let bytes = Document::open(source)
            .and_then(|d| d.compose(&plan))
            .map_err(code)?;
        let dest = choose(true).ok_or("Cancelled")?;
        session.next += 1;
        session.uncertain = true;
        let result = publication::publish(&dest, &bytes, request.plan_revision, session.next);
        session.uncertain = matches!(result, Err("CommitUnknown"));
        result
    })
    .await
    .map_err(|_| "CommitUnknown")?
}

pub fn run() {
    tauri::Builder::default()
        .manage(Store::default())
        .invoke_handler(tauri::generate_handler![
            native_status,
            native_open,
            native_info,
            native_release,
            native_compose
        ])
        .setup(|app| {
            app.get_webview_window("main")
                .ok_or("missing main window")?
                .show()?;
            Ok(())
        })
        .run(tauri::generate_context!())
        .expect("native desktop startup failed");
}
