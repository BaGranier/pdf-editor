//! Experimental profile. No legacy commands, URL, shell plugin or child process.
mod conversion;
mod edits;
mod publication;
#[cfg(feature = "native-qa")]
mod qa;
use crate::native_open_payload::OpenPayload;
use pdf_core::{
    Access, Document, Error, OrganizationRestriction, PageKind, ENGINE_BUILD, MAX_BYTES, MAX_PAGES,
};
use serde::{Deserialize, Serialize};
use serde_json::{json, Value};
use std::{
    collections::HashMap,
    fs::File,
    io::Read,
    sync::{Arc, Mutex},
};
use tauri::{ipc::Response, Manager, State, WebviewWindow};

type Result<T> = std::result::Result<T, &'static str>;
struct Source {
    path: std::path::PathBuf,
    bytes: Vec<u8>,
    revision: u64,
    accepted: Option<Preview>,
    pending: Option<Preview>,
    info: SourceInfo,
}

struct Preview {
    input: String,
    bytes: Vec<u8>,
}

impl Source {
    fn check(&self, request: &ComposeInput, input: &str) -> Result<()> {
        if let Some(error) = self.info.edit_error {
            return Err(error);
        }
        if self.revision != request.plan_revision {
            return Err("Conflict");
        }
        if let Some(copy) = &self.accepted {
            if copy.input != input {
                return Err("Conflict");
            }
        } else if self.revision != 0
            || !request.changes.is_empty()
            || !request.plan.form_locks.is_empty()
            || request
                .occurrences
                .iter()
                .any(|o| o.occurrence_id.contains('-'))
            || request.plan.pages.len() != self.info.rotations.len()
            || request
                .plan
                .pages
                .iter()
                .enumerate()
                .any(|(i, p)| p.source_page_index != i || p.rotation != 0)
        {
            return Err("Conflict");
        }
        Ok(())
    }

    fn prepare(
        &self,
        request: &ComposeInput,
        sources: &HashMap<String, Source>,
    ) -> Result<Vec<u8>> {
        if request.plan_revision != self.revision + 1 {
            return Err("Conflict");
        }
        if let Some(error) = self.info.edit_error {
            return Err(error);
        }
        if !request.plan.form_locks.is_empty() && self.info.form_locked != Some(false) {
            return Err("Unsupported");
        }
        for change in &request.changes {
            change.authorize(&request.occurrences, &self.info.controls)?;
        }
        request.compose(&self.bytes, sources)
    }

    fn accept(&mut self, input: &str) -> Result<()> {
        if !self.pending.as_ref().is_some_and(|p| p.input == input) {
            return Err("Conflict");
        }
        self.accepted = self.pending.take();
        self.revision += 1;
        Ok(())
    }
}

#[derive(Clone, Serialize)]
#[serde(rename_all = "camelCase")]
struct SourceInfo {
    form_locked: Option<bool>,
    rotations: Vec<usize>,
    can_delete: Vec<bool>,
    controls: Vec<Value>,
    can_duplicate: bool,
    duplicable_pages: Vec<bool>,
    importable_pages: Vec<bool>,
    accepts_imports: bool,
    can_reorder: bool,
    can_insert_blank: bool,
    organization_restriction: Option<&'static str>,
    edit_error: Option<&'static str>,
}

#[derive(Default)]
struct Session {
    next: u64,
    sources: HashMap<String, Source>,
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
        json!({"ipc":{"major":1,"minor":1},"profile":"native","engineBuild":ENGINE_BUILD,"capabilities":["compose","annotations","forms","native-text"]}),
    )
}

fn code(error: Error) -> &'static str {
    match error {
        Error::Invalid => "InvalidPdf",
        Error::Protected => "PermissionDenied",
        Error::Unsupported | Error::InvalidPlan => "Unsupported",
        Error::Limit => "ResourceLimit",
        Error::Integrity => "IntegrityFailed",
        Error::Overflow => "TextOverflow",
    }
}

fn read_pdf(path: &std::path::Path) -> Result<Vec<u8>> {
    if !path.symlink_metadata().is_ok_and(|m| m.is_file()) {
        return Err("Io");
    }
    let file = File::open(path).map_err(|_| "Io")?;
    let len = file.metadata().map_err(|_| "Io")?.len();
    if len > MAX_BYTES as u64 {
        return Err("ResourceLimit");
    }
    let mut bytes = Vec::with_capacity(len as usize + 1);
    file.take(MAX_BYTES as u64 + 1)
        .read_to_end(&mut bytes)
        .map_err(|_| "Io")?;
    if bytes.len() > MAX_BYTES {
        return Err("ResourceLimit");
    }
    Ok(bytes)
}

const DEFAULT_COPY_NAME: &str = "copie.pdf";

fn valid_pdf_suggestion(name: &str) -> bool {
    let (Some(stem), Some(suffix)) = (
        name.get(..name.len().saturating_sub(4)),
        name.get(name.len().saturating_sub(4)..),
    ) else {
        return false;
    };
    let device = stem.split('.').next().unwrap_or("").trim_end_matches(' ');
    let device = device.to_ascii_uppercase();
    let numbered_device = device
        .strip_prefix("COM")
        .or_else(|| device.strip_prefix("LPT"))
        .is_some_and(|number| {
            matches!(
                number,
                "1" | "2" | "3" | "4" | "5" | "6" | "7" | "8" | "9" | "¹" | "²" | "³"
            )
        });
    suffix.eq_ignore_ascii_case(".pdf")
        && !stem.trim().is_empty()
        && !stem.starts_with(' ')
        && !stem.ends_with(['.', ' '])
        && name.len() <= 255
        && !name
            .chars()
            .any(|c| c.is_control() || "<>:\"/\\|?*".contains(c))
        && !matches!(
            device.as_str(),
            "CON" | "PRN" | "AUX" | "NUL" | "CONIN$" | "CONOUT$"
        )
        && !numbered_device
}

fn choose(_window: &WebviewWindow, suggestion: Option<&str>) -> Result<std::path::PathBuf> {
    #[cfg(feature = "native-qa")]
    let path = qa::choose(suggestion);
    #[cfg(not(feature = "native-qa"))]
    let path = crate::file_dialog::pick(
        _window,
        if suggestion.is_some() {
            "Enregistrer une nouvelle copie"
        } else {
            "Ouvrir un PDF"
        },
        "PDF",
        &["pdf", "PDF"],
        suggestion,
        (
            "Annuler",
            if suggestion.is_some() {
                "Enregistrer"
            } else {
                "Ouvrir"
            },
        ),
    )?;
    path.ok_or("Cancelled")
}

// A repeated choice reactivates the existing immutable snapshot. The path
// never leaves Rust. Distinct directories may contain the same basename.
#[tauri::command]
async fn native_open(window: WebviewWindow, state: State<'_, Store>) -> Result<Response> {
    caller(&window)?;
    let store = state.inner().clone();
    tauri::async_runtime::spawn_blocking(move || {
        let mut session = store.try_lock().map_err(|_| "Conflict")?;
        let path = choose(&window, None)?;
        if !path.symlink_metadata().is_ok_and(|m| m.is_file()) {
            return Err("Io");
        }
        let path = path.canonicalize().map_err(|_| "Io")?;
        if let Some((id, _)) = session.sources.iter().find(|(_, s)| s.path == path) {
            return Ok(Response::new(json!({"existing":id}).to_string()));
        }
        if session.sources.len() >= 12 {
            return Err("ResourceLimit");
        }
        let bytes = read_pdf(&path)?;
        if session
            .sources
            .values()
            .map(|s| s.bytes.len())
            .sum::<usize>()
            + bytes.len()
            > MAX_BYTES * 2
        {
            return Err("ResourceLimit");
        }
        let document = Document::open_for_viewing(&bytes).map_err(code)?;
        let rotations = document.rotations();
        let mut budget = 256 * 1024usize;
        let info = SourceInfo {
            form_locked: document.form_locked(),
            controls: (0..rotations.len())
                .map(|i| {
                    if budget == 0 {
                        return Value::Null;
                    }
                    let controls = edits::controls(&document, i);
                    if let Some(left) = budget.checked_sub(controls.to_string().len()) {
                        budget = left;
                        controls
                    } else {
                        budget = 0;
                        Value::Null
                    }
                })
                .collect(),
            rotations,
            can_delete: document.can_delete(),
            can_duplicate: document.can_duplicate(),
            importable_pages: document.importable_pages().map_err(code)?,
            accepts_imports: document.accepts_imports().map_err(code)?,
            duplicable_pages: document.duplicable_pages().map_err(code)?,
            can_reorder: document.can_reorder(),
            can_insert_blank: document.can_insert_blank(),
            organization_restriction: document.organization_restriction().map(
                |reason| match reason {
                    OrganizationRestriction::Catalog => "catalog",
                    OrganizationRestriction::PageObjects => "pageObjects",
                    OrganizationRestriction::Labels => "labels",
                    OrganizationRestriction::Destinations => "destinations",
                    OrganizationRestriction::Outlines => "outlines",
                    OrganizationRestriction::Annotations => "annotations",
                },
            ),
            edit_error: match document.access() {
                Access::Organize | Access::Preserve { .. } => None,
                Access::Protected => Some("PermissionDenied"),
                Access::ReadOnly => Some("Unsupported"),
            },
        };
        drop(document);
        session.next += 1;
        let id = format!("source-{}", session.next);
        let mut payload = OpenPayload::default();
        payload.push_file(
            id.clone(),
            path.file_name().ok_or("Io")?.to_string_lossy().into_owned(),
            bytes.clone(),
        );
        let frame = payload.encode().map_err(|_| "ResourceLimit")?;
        session.sources.insert(
            id,
            Source {
                path,
                bytes,
                info,
                revision: 0,
                accepted: None,
                pending: None,
            },
        );
        Ok(Response::new(frame))
    })
    .await
    .map_err(|_| "EngineUnavailable")?
}

#[tauri::command]
async fn native_release(window: WebviewWindow, state: State<'_, Store>, id: String) -> Result<()> {
    caller(&window)?;
    let store = state.inner().clone();
    tauri::async_runtime::spawn_blocking(move || {
        store
            .lock()
            .map_err(|_| "Conflict")?
            .sources
            .remove(&id)
            .ok_or("Conflict")?;
        Ok(())
    })
    .await
    .map_err(|_| "EngineUnavailable")?
}

#[tauri::command]
fn native_info(window: WebviewWindow, state: State<'_, Store>, id: String) -> Result<SourceInfo> {
    caller(&window)?;
    let session = state.try_lock().map_err(|_| "Conflict")?;
    Ok(session.sources.get(&id).ok_or("Conflict")?.info.clone())
}

// Strict subset of MIG-005 ComposeInput. Unrecognized edits, passwords, options,
// assets and secondary effects must fail admission, including on an untrusted IPC call.
#[derive(Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
struct ComposeInput {
    owner_id: Option<String>,
    plan: Plan,
    plan_version: u8,
    plan_revision: u64,
    occurrences: Vec<Occurrence>,
    #[serde(default)]
    changes: Vec<edits::Change>,
}
#[derive(Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
struct FormLock {
    source_document_id: String,
    locked: bool,
}
#[derive(Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
struct Plan {
    #[serde(default)]
    form_locks: Vec<FormLock>,
    schema_version: u8,
    output_name: Option<String>,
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
    fn id(&self) -> &str {
        self.owner_id
            .as_ref()
            .unwrap_or(&self.plan.pages[0].source_document_id)
    }

    fn compose(&self, bytes: &[u8], sources: &HashMap<String, Source>) -> Result<Vec<u8>> {
        let mut plan: Vec<_> = self
            .plan
            .pages
            .iter()
            .zip(&self.occurrences)
            .map(|(p, o)| {
                (
                    p.source_page_index,
                    p.rotation,
                    if o.occurrence_id.contains("-blank") {
                        PageKind::Blank
                    } else if o.occurrence_id.contains("-copy") {
                        PageKind::Copy
                    } else {
                        PageKind::Original
                    },
                )
            })
            .collect();
        let changes = edits::group(&self.occurrences, &self.changes)?;
        let mut doc = Document::open(bytes).map_err(code)?;
        let mut donors = std::collections::BTreeMap::<&str, Vec<usize>>::new();
        let original_count = doc.rotations().len();
        for (i, p) in self.plan.pages.iter().enumerate() {
            if p.source_document_id != self.id() {
                if !changes[i].is_empty() {
                    return Err("Unsupported");
                }
                donors.entry(&p.source_document_id).or_default().push(i);
            } else if p.source_page_index >= original_count {
                return Err("ProtocolError");
            }
        }
        for (id, slots) in donors {
            let donor = sources.get(id).ok_or("Conflict")?;
            if let Some(error) = donor.info.edit_error {
                return Err(error);
            }
            let indices: Vec<_> = slots.iter().map(|&i| plan[i].0).collect();
            let other = Document::open(&donor.bytes).map_err(code)?;
            let imported = doc.import(&other, &indices).map_err(code)?;
            for (i, index) in slots.into_iter().zip(imported) {
                plan[i].0 = index;
            }
        }
        doc.edit_occurrences(&plan, &changes, !self.plan.form_locks.is_empty())
            .map_err(code)
    }

    fn parse(raw: &str) -> Result<Self> {
        if raw.len() > 1024 * 1024 {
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
        if plan
            .output_name
            .as_deref()
            .is_some_and(|name| !valid_pdf_suggestion(name))
        {
            return Err("InvalidFileName");
        }
        if plan.form_locks.len() > 1
            || plan
                .form_locks
                .iter()
                .any(|lock| !lock.locked || lock.source_document_id != request.id())
        {
            return Err("Unsupported");
        }
        if !plan
            .pages
            .iter()
            .any(|p| p.source_document_id == request.id())
        {
            return Err("ProtocolError");
        }
        let mut ids = std::collections::BTreeSet::new();
        for (page, occ) in plan.pages.iter().zip(&request.occurrences) {
            let prefix = format!("p{}", page.source_page_index);
            let suffix = occ
                .occurrence_id
                .strip_prefix(&prefix)
                .ok_or("Unsupported")?;
            if !ids.insert(&occ.occurrence_id)
                || (!suffix.is_empty()
                    && !["-copy", "-blank", "-import"].iter().any(|kind| {
                        suffix.strip_prefix(kind).is_some_and(|s| {
                            !s.is_empty() && s.len() <= 16 && s.bytes().all(|b| b.is_ascii_digit())
                        })
                    }))
            {
                return Err("Unsupported");
            }
            if (page.source_document_id != request.id()) != suffix.starts_with("-import")
                || occ.source_id != page.source_document_id
                || occ.source_page_index != page.source_page_index
                || occ.rotation_delta != page.rotation
                || !occ.required_capabilities.is_empty()
            {
                return Err("Unsupported");
            }
        }
        Ok(request)
    }
}

// Two phases: a failed PDF.js load must never advance the export revision.
#[tauri::command]
async fn native_preview(
    window: WebviewWindow,
    state: State<'_, Store>,
    input: String,
) -> Result<Response> {
    caller(&window)?;
    let request = ComposeInput::parse(&input)?;
    let store = state.inner().clone();
    tauri::async_runtime::spawn_blocking(move || {
        let mut session = store.try_lock().map_err(|_| "Conflict")?;
        // A rejected PDF.js preview is never reusable. The shared workspace
        // serializes exports, so keep only one pending candidate per session.
        for source in session.sources.values_mut() {
            source.pending = None;
        }
        let source = session.sources.get(request.id()).ok_or("Conflict")?;
        let bytes = source.prepare(&request, &session.sources)?;
        session
            .sources
            .get_mut(request.id())
            .ok_or("Conflict")?
            .pending = Some(Preview {
            input,
            bytes: bytes.clone(),
        });
        Ok(Response::new(bytes))
    })
    .await
    .map_err(|_| "EngineUnavailable")?
}

#[tauri::command]
fn native_accept(window: WebviewWindow, state: State<'_, Store>, input: String) -> Result<()> {
    caller(&window)?;
    let request = ComposeInput::parse(&input)?;
    state
        .try_lock()
        .map_err(|_| "Conflict")?
        .sources
        .get_mut(request.id())
        .ok_or("Conflict")?
        .accept(&input)
}

#[tauri::command]
async fn native_compose(
    window: WebviewWindow,
    state: State<'_, Store>,
    ipc: [u8; 2],
    input: String,
) -> Result<Value> {
    caller(&window)?;
    if ipc != [1, 1] {
        return Err("ProtocolError");
    }
    let request = ComposeInput::parse(&input)?;
    let store = state.inner().clone();
    tauri::async_runtime::spawn_blocking(move || {
        let mut session = store.try_lock().map_err(|_| "Conflict")?;
        if session.uncertain {
            return Err("CommitUnknown");
        }
        let source = session.sources.get(request.id()).ok_or("Conflict")?;
        source.check(&request, &input)?;
        // Consume an accepted preview even on cancellation. A subsequent
        // attempt must validate its own revision before publication.
        let accepted = session
            .sources
            .get_mut(request.id())
            .ok_or("Conflict")?
            .accepted
            .take();
        let dest = choose(
            &window,
            Some(
                request
                    .plan
                    .output_name
                    .as_deref()
                    .unwrap_or(DEFAULT_COPY_NAME),
            ),
        )?;
        session.next += 1;
        session.uncertain = true;
        let source = session.sources.get(request.id()).ok_or("Conflict")?;
        // Publish exactly the verified bytes shown by PDF.js.
        let bytes = accepted.as_ref().map_or(&source.bytes, |p| &p.bytes);
        let result = publication::publish(&dest, bytes, request.plan_revision, session.next);
        session.uncertain = matches!(result, Err("CommitUnknown"));
        result
    })
    .await
    .map_err(|_| "CommitUnknown")?
}

pub fn run() {
    if cfg!(debug_assertions) {
        eprintln!("native engine: {ENGINE_BUILD}");
    }
    let builder = tauri::Builder::default().manage(Store::default());
    #[cfg(feature = "native-qa")]
    let builder = builder
        .on_page_load(|view, payload| {
            if matches!(payload.event(), tauri::webview::PageLoadEvent::Finished) {
                view.eval(include_str!("qa.js")).expect("QA injection");
            }
        })
        .invoke_handler(tauri::generate_handler![
            conversion::native_convert,
            native_status,
            native_open,
            native_info,
            native_release,
            native_preview,
            native_accept,
            native_compose,
            qa::native_qa_result
        ]);
    #[cfg(not(feature = "native-qa"))]
    let builder = builder.invoke_handler(tauri::generate_handler![
        conversion::native_convert,
        native_status,
        native_open,
        native_info,
        native_release,
        native_preview,
        native_accept,
        native_compose
    ]);
    builder
        .setup(|app| {
            app.get_webview_window("main")
                .ok_or("missing main window")?
                .show()?;
            Ok(())
        })
        .run(tauri::generate_context!())
        .expect("native desktop startup failed");
}

#[cfg(test)]
mod tests {
    use super::*;
    fn input() -> Value {
        json!({"planVersion":2,"planRevision":1,
            "plan":{"schemaVersion":2,"pages":[{"sourceDocumentId":"s1","sourcePageIndex":0,"rotation":90}],
            "exportOptions":null,"saveToOutputDir":false},
            "occurrences":[{"occurrenceId":"p0","sourceId":"s1","sourcePageIndex":0,"rotationDelta":90,"requiredCapabilities":[]}]})
    }
    #[test]
    fn rejects_extra_edits_and_mismatched_occurrences() {
        assert!(ComposeInput::parse(&input().to_string()).is_ok());
        for (pointer, value) in [
            ("/occurrences/0/sourceId", json!("s2")),
            ("/occurrences/0/rotationDelta", json!(0)),
            (
                "/occurrences/0/requiredCapabilities",
                json!(["imported-widgets"]),
            ),
            ("/plan/saveToOutputDir", json!(true)),
            ("/plan/exportOptions", json!({})),
            ("/planVersion", json!(1)),
        ] {
            let mut body = input();
            *body.pointer_mut(pointer).unwrap() = value;
            assert!(ComposeInput::parse(&body.to_string()).is_err());
        }
        for field in [
            "edits",
            "redactions",
            "signatures",
            "formValues",
            "links",
            "watermarks",
        ] {
            let mut body = input();
            body["plan"][field] = json!([{}]);
            assert!(ComposeInput::parse(&body.to_string()).is_err());
        }
    }

    #[test]
    fn output_name_is_a_portable_dialog_suggestion() {
        for name in ["Dossier été.PDF", "資料 📝.pdf", "a.b.pdf"] {
            let mut body = input();
            body["plan"]["outputName"] = json!(name);
            let request = ComposeInput::parse(&body.to_string()).unwrap();
            assert_eq!(request.plan.output_name.as_deref(), Some(name));
        }
        for name in [
            "",
            ".pdf",
            "x",
            "../x.pdf",
            "c:x.pdf",
            "a\\b.pdf",
            "COM¹.txt.pdf",
            "nul.pdf",
            "CONOUT$.pdf",
            "x .pdf",
            "x..pdf",
            "x\u{0085}.pdf",
        ] {
            let mut body = input();
            body["plan"]["outputName"] = json!(name);
            assert!(
                matches!(
                    ComposeInput::parse(&body.to_string()),
                    Err("InvalidFileName")
                ),
                "{name}"
            );
        }
    }

    #[test]
    fn lock_is_source_bound_and_cannot_clear_flags() {
        let mut body = input();
        let lock = json!({"sourceDocumentId":"s1", "locked":true});
        body["plan"]["formLocks"] = json!([lock]);
        let request = ComposeInput::parse(&body.to_string()).unwrap();
        let bytes = include_bytes!(
            "../../../../../experiments/migration-native/MIG-MVP-003/fixtures/radio.pdf"
        );
        let copy = request.compose(bytes, &HashMap::new()).unwrap();
        assert_eq!(Document::open(&copy).unwrap().form_locked(), Some(true));
        for invalid in [
            json!([lock, lock]),
            json!([{"sourceDocumentId":"s2","locked":true}]),
            json!([{"sourceDocumentId":"s1","locked":false}]),
            json!([{"locked":true}]),
        ] {
            body["plan"]["formLocks"] = invalid;
            assert!(ComposeInput::parse(&body.to_string()).is_err());
        }
    }

    #[test]
    fn revisions_are_exclusive_and_bound_to_the_prepared_plan() {
        let bytes = include_bytes!(
            "../../../../../experiments/migration-native/MIG-MVP-002/fixtures/pages.pdf"
        )
        .to_vec();
        let mut source = Source {
            bytes,
            path: "a.pdf".into(),
            info: SourceInfo {
                form_locked: None,
                rotations: vec![0; 4],
                can_delete: vec![true; 4],
                controls: vec![],
                can_duplicate: true,
                duplicable_pages: vec![true],
                importable_pages: vec![true],
                accepts_imports: true,
                can_reorder: true,
                can_insert_blank: true,
                organization_restriction: None,
                edit_error: None,
            },
            revision: 0,
            accepted: None,
            pending: None,
        };
        let raw = input().to_string();
        let request = ComposeInput::parse(&raw).unwrap();
        assert_eq!(source.check(&request, &raw), Err("Conflict"));
        let preview = source.prepare(&request, &HashMap::new()).unwrap();
        source.pending = Some(Preview {
            input: raw.clone(),
            bytes: preview.clone(),
        });
        assert_eq!(source.accept("other"), Err("Conflict"));
        assert_eq!(source.revision, 0);
        source.accept(&raw).unwrap();
        source.check(&request, &raw).unwrap();
        assert_eq!(source.accepted.as_ref().unwrap().bytes, preview);
        assert_eq!(source.check(&request, "other"), Err("Conflict"));
        assert_eq!(source.prepare(&request, &HashMap::new()), Err("Conflict"));
        assert_eq!(source.accept(&raw), Err("Conflict"));
    }

    #[test]
    fn rejects_foreign_occurrences_and_ambiguous_edits() {
        let mut body = input();
        body["changes"] =
            json!([{"occurrenceId":"p1","edit":{"type":"field","name":"code","value":"QA"}}]);
        let request = ComposeInput::parse(&body.to_string()).unwrap();
        assert_eq!(
            request.changes[0].authorize(&request.occurrences, &[Value::Null]),
            Err("Conflict")
        );
        body["changes"][0]["occurrenceId"] = json!("p0");
        let request = ComposeInput::parse(&body.to_string()).unwrap();
        assert_eq!(
            request.changes[0].authorize(&request.occurrences, &[Value::Null]),
            Err("Unsupported")
        );
        body["changes"][0]["edit"]["action"] = json!("Launch");
        assert!(ComposeInput::parse(&body.to_string()).is_err());
        let mut body = input();
        body["plan"]["pages"] = json!([body["plan"]["pages"][0], body["plan"]["pages"][0]]);
        body["occurrences"] = json!([body["occurrences"][0], body["occurrences"][0]]);
        assert!(ComposeInput::parse(&body.to_string()).is_err());
    }

    #[test]
    fn concurrent_job_fails_fast() {
        let store = Store::default();
        let other = store.clone();
        let _held = store.try_lock().unwrap();
        assert!(std::thread::spawn(move || other.try_lock().is_err())
            .join()
            .unwrap());
    }

    #[test]
    fn new_destinations_only() {
        let dir = tempfile::tempdir().unwrap();
        let path = dir.path().join("file.pdf");
        let bytes = b"synthetic";
        let result = publication::publish(&path, bytes, 4, 1).unwrap();
        assert_eq!(result["primary"]["intent"]["revision"], 4);
        assert_eq!(
            result["primary"]["observedSha256"],
            result["primary"]["intent"]["expectedSha256"]
        );
        assert_eq!(publication::publish(&path, b"other", 5, 2), Err("Conflict"));
        assert_eq!(read_pdf(&path).unwrap(), bytes);
        let link = dir.path().join("alias.pdf");
        std::fs::hard_link(&path, &link).unwrap();
        assert_eq!(publication::publish(&link, b"other", 5, 2), Err("Conflict"));
        #[cfg(unix)]
        {
            let symlink = dir.path().join("symlink.pdf");
            std::os::unix::fs::symlink(&path, &symlink).unwrap();
            assert_eq!(
                publication::publish(&symlink, b"other", 5, 3),
                Err("Conflict")
            );
            std::fs::remove_file(symlink).unwrap();
        }
        #[cfg(windows)]
        assert_eq!(
            publication::publish(&dir.path().join("file.pdf:stream.pdf"), b"other", 5, 3),
            Err("Io")
        );
        assert_eq!(read_pdf(&path).unwrap(), bytes);
        assert_eq!(
            publication::publish(&dir.path().join("absent/file.pdf"), bytes, 5, 3),
            Err("Io")
        );
        assert_eq!(dir.path().read_dir().unwrap().count(), 2);
    }
    #[test]
    fn aborted_stage_leaves_no_copy() {
        let dir = tempfile::tempdir().unwrap();
        let path = dir.path().join("file.pdf");
        let failure = publication::publish_with(&path, b"fixture", 1, 1, |tmp, _| {
            use std::io::Write;
            tmp.write_all(b"partial")?;
            Err(std::io::ErrorKind::Interrupted.into())
        });
        assert_eq!(failure, Err("Io"));
        assert_eq!(dir.path().read_dir().unwrap().count(), 0);
    }
}
