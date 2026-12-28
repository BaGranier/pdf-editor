use serde::Serialize;
mod desktop_open;
mod file_dialog;
#[cfg(target_os = "linux")]
mod linux_backend;
mod native_open_payload;
mod window_geometry;
#[cfg(windows)]
mod windows_job;
#[cfg(windows)]
mod windows_temp;
use std::fs::{self, File, OpenOptions};
use std::io::{Read, Write};
#[cfg(not(target_os = "linux"))]
use std::net::TcpListener;
use std::net::{Ipv4Addr, SocketAddr, TcpStream};
#[cfg(windows)]
use std::os::windows::process::CommandExt;
use std::path::{Path, PathBuf};
#[cfg(any(debug_assertions, target_os = "linux"))]
use std::process::Child;
#[cfg(all(any(debug_assertions, windows), not(target_os = "linux")))]
use std::process::Command as StdCommand;
#[cfg(all(debug_assertions, not(target_os = "linux")))]
use std::process::Stdio;
use std::sync::{
    atomic::{AtomicBool, AtomicU64, Ordering},
    Mutex,
};
use std::thread;
use std::time::{Duration, Instant};
use tauri::ipc::Response;
use tauri::{AppHandle, Manager, State, WebviewWindow};
#[cfg(all(not(debug_assertions), not(target_os = "linux")))]
use tauri_plugin_shell::process::{CommandChild, CommandEvent};
use tauri_plugin_shell::ShellExt;

const BACKEND_HOST: &str = "127.0.0.1";
#[cfg(all(not(debug_assertions), not(target_os = "linux")))]
const BACKEND_SIDECAR_NAME: &str = "pdf-engine";
const STARTUP_TIMEOUT: Duration = Duration::from_secs(20);
const HEALTH_RETRY_DELAY: Duration = Duration::from_millis(100);

struct NativePdfFile {
    document_id: String,
    file_name: String,
    bytes: Vec<u8>,
}

#[derive(Clone, Serialize)]
#[serde(rename_all = "camelCase")]
struct NativePdfSave {
    document_id: String,
    file_name: String,
}

/// Paths selected by the user or supplied by the operating system stay in the
/// trusted process. The WebView only gets an opaque identifier, which prevents
/// its JavaScript context from becoming a general-purpose filesystem API.
struct DesktopFileStore {
    paths: Mutex<std::collections::HashMap<String, PathBuf>>,
    next_id: AtomicU64,
}

impl DesktopFileStore {
    fn new() -> Self {
        Self {
            paths: Mutex::new(std::collections::HashMap::new()),
            next_id: AtomicU64::new(1),
        }
    }

    fn register(&self, path: PathBuf) -> Result<String, String> {
        // Save As and native Open must share the same absolute path identity.
        let path = path.canonicalize().map_err(|error| error.to_string())?;
        let mut paths = self
            .paths
            .lock()
            .map_err(|_| "Le stockage des fichiers Desktop est indisponible.".to_owned())?;
        if let Some((id, _)) = paths
            .iter()
            .find(|(_, existing)| desktop_open::same_path(existing, &path))
        {
            return Ok(id.clone());
        }
        let id = format!(
            "desktop-pdf-{}-{}",
            std::process::id(),
            self.next_id.fetch_add(1, Ordering::Relaxed)
        );
        paths.insert(id.clone(), path);
        Ok(id)
    }

    fn ensure_copy_destination(&self, path: &Path) -> Result<(), String> {
        let destination = path.canonicalize().unwrap_or_else(|_| path.to_path_buf());
        let paths = self
            .paths
            .lock()
            .map_err(|_| "Le stockage des fichiers Desktop est indisponible.".to_owned())?;
        if paths.values().any(|source| {
            let source = source.canonicalize().unwrap_or_else(|_| source.clone());
            desktop_open::same_path(&source, &destination)
        }) {
            return Err("Le biffage doit être enregistré dans une nouvelle copie. Choisissez un autre fichier ; le source reste inchangé.".to_owned());
        }
        Ok(())
    }

    fn path_for(&self, document_id: &str) -> Result<PathBuf, String> {
        self.paths
            .lock()
            .map_err(|_| "Le stockage des fichiers Desktop est indisponible.".to_owned())?
            .get(document_id)
            .cloned()
            .ok_or_else(|| "La destination Desktop de ce document n'est plus disponible. Utilisez Enregistrer sous….".to_owned())
    }
}

struct DesktopOpenQueue(Mutex<desktop_open::OpenQueue>);

fn is_pdf_path(path: &Path) -> bool {
    path.extension()
        .and_then(|extension| extension.to_str())
        .is_some_and(|extension| extension.eq_ignore_ascii_case("pdf"))
}

fn validated_pdf_path(path: PathBuf) -> Result<PathBuf, String> {
    let supported = path
        .extension()
        .and_then(|ext| ext.to_str())
        .is_some_and(|ext| {
            ["pdf", "png", "jpg", "jpeg", "webp"]
                .iter()
                .any(|allowed| ext.eq_ignore_ascii_case(allowed))
        });
    if !supported {
        return Err("Choisissez un PDF, PNG, JPEG ou WebP statique.".to_owned());
    }
    let metadata = fs::metadata(&path)
        .map_err(|error| format!("Impossible d'accéder au fichier PDF: {error}"))?;
    if !metadata.is_file() {
        return Err("Le chemin choisi ne désigne pas un fichier PDF.".to_owned());
    }
    path.canonicalize()
        .map_err(|error| format!("Impossible de résoudre le fichier PDF: {error}"))
}

fn read_native_pdf(path: PathBuf, files: &DesktopFileStore) -> Result<NativePdfFile, String> {
    let path = validated_pdf_path(path)?;
    let file_name = path
        .file_name()
        .and_then(|name| name.to_str())
        .filter(|name| !name.is_empty())
        .ok_or_else(|| "Le fichier PDF doit avoir un nom valide.".to_owned())?
        .to_owned();
    if !is_pdf_path(&path)
        && fs::metadata(&path)
            .map_err(|error| error.to_string())?
            .len()
            > 32 * 1024 * 1024
    {
        return Err("Image trop volumineuse (32 Mio maximum).".to_owned());
    }
    let bytes =
        fs::read(&path).map_err(|error| format!("Impossible de lire le fichier PDF: {error}"))?;
    if bytes.is_empty() {
        return Err("Le fichier PDF est vide.".to_owned());
    }
    Ok(NativePdfFile {
        document_id: files.register(path)?,
        file_name,
        bytes,
    })
}

fn pdf_save_path(path: PathBuf) -> PathBuf {
    if is_pdf_path(&path) {
        path
    } else {
        path.with_extension("pdf")
    }
}

/// Write beside the destination then rename it. On Linux, `rename` replaces
/// the existing target atomically, so an export failure leaves the old PDF
/// intact.
fn write_pdf_atomically(path: &Path, content: &[u8]) -> Result<(), String> {
    if content.is_empty() {
        return Err("Le PDF à enregistrer est vide.".to_owned());
    }
    let parent = path
        .parent()
        .filter(|parent| parent.is_dir())
        .ok_or_else(|| "Le répertoire de destination n'est pas disponible.".to_owned())?;
    let file_name = path
        .file_name()
        .and_then(|name| name.to_str())
        .filter(|name| !name.is_empty())
        .ok_or_else(|| "Le nom de destination est invalide.".to_owned())?;
    let temporary = parent.join(format!(
        ".{file_name}.pdf-studio-{}-{}.tmp",
        std::process::id(),
        std::time::SystemTime::now()
            .duration_since(std::time::UNIX_EPOCH)
            .unwrap_or_default()
            .as_nanos()
    ));
    let mut temporary_file = OpenOptions::new()
        .create_new(true)
        .write(true)
        .open(&temporary)
        .map_err(|error| format!("Impossible de préparer l'enregistrement: {error}"))?;
    let result = (|| {
        temporary_file
            .write_all(content)
            .map_err(|error| format!("Impossible d'écrire le PDF: {error}"))?;
        temporary_file
            .sync_all()
            .map_err(|error| format!("Impossible de finaliser le PDF: {error}"))?;
        fs::rename(&temporary, path)
            .map_err(|error| format!("Impossible de remplacer le fichier PDF: {error}"))?;
        Ok(())
    })();
    if result.is_err() {
        let _ = fs::remove_file(&temporary);
    }
    result
}

fn verify_written_pdf(path: &Path, content: &[u8]) -> std::io::Result<()> {
    let mut file = File::open(path)?;
    let mut buffer = [0; 8192];
    for expected in content.chunks(buffer.len()) {
        let actual = &mut buffer[..expected.len()];
        file.read_exact(actual)?;
        if actual != expected {
            return Err(std::io::ErrorKind::InvalidData.into());
        }
    }
    if file.read(&mut buffer[..1])? != 0 {
        return Err(std::io::ErrorKind::InvalidData.into());
    }
    Ok(())
}

#[derive(Clone, Serialize)]
#[serde(rename_all = "camelCase")]
struct BackendStatus {
    state: &'static str,
    base_url: Option<String>,
    #[serde(skip_serializing_if = "Option::is_none")]
    token: Option<String>,
    log_path: String,
    message: Option<String>,
}

impl BackendStatus {
    fn starting(log_path: &Path) -> Self {
        Self {
            state: "starting",
            base_url: None,
            token: None,
            log_path: log_path.to_string_lossy().into_owned(),
            message: None,
        }
    }

    fn ready(base_url: String, token: Option<String>, log_path: &Path) -> Self {
        Self {
            state: "ready",
            base_url: Some(base_url),
            token,
            log_path: log_path.to_string_lossy().into_owned(),
            message: None,
        }
    }

    fn error(message: impl Into<String>, log_path: &Path) -> Self {
        Self {
            state: "error",
            base_url: None,
            token: None,
            log_path: log_path.to_string_lossy().into_owned(),
            message: Some(message.into()),
        }
    }
}

#[derive(Clone)]
struct BackendPaths {
    data: PathBuf,
    logs: PathBuf,
    temp: PathBuf,
    cache: PathBuf,
}

impl BackendPaths {
    fn create(&self) -> Result<(), String> {
        #[cfg(windows)]
        if let Some(root) = self.temp.parent() {
            windows_temp::cleanup(root);
        }
        for path in [&self.data, &self.logs, &self.temp, &self.cache] {
            #[cfg(target_os = "linux")]
            let created = linux_backend::create_private_dir(path);
            #[cfg(not(target_os = "linux"))]
            let created = fs::create_dir_all(path);
            created.map_err(|error| {
                format!("Impossible de créer un répertoire applicatif: {error}")
            })?;
        }
        Ok(())
    }

    fn log_file(&self) -> PathBuf {
        self.logs.join("pdf-engine.log")
    }

    fn arguments(&self, port: u16) -> Vec<String> {
        #[cfg(target_os = "linux")]
        let work_dir = self.temp.join("work");
        #[cfg(not(target_os = "linux"))]
        let work_dir = &self.temp;
        vec![
            "--host".into(),
            BACKEND_HOST.into(),
            "--port".into(),
            port.to_string(),
            "--data-dir".into(),
            self.data.to_string_lossy().into_owned(),
            "--log-dir".into(),
            self.logs.to_string_lossy().into_owned(),
            "--temp-dir".into(),
            work_dir.to_string_lossy().into_owned(),
            "--cache-dir".into(),
            self.cache.to_string_lossy().into_owned(),
        ]
    }
}

enum ManagedBackendChild {
    #[cfg(target_os = "linux")]
    Linux(Child),
    #[cfg(all(not(debug_assertions), not(target_os = "linux")))]
    Sidecar(CommandChild),
    #[cfg(all(debug_assertions, not(target_os = "linux")))]
    Development(Child),
}

impl ManagedBackendChild {
    fn kill(self) {
        #[cfg(windows)]
        {
            let pid = match &self {
                #[cfg(all(not(debug_assertions), not(target_os = "linux")))]
                Self::Sidecar(child) => child.pid(),
                #[cfg(debug_assertions)]
                Self::Development(child) => child.id(),
            };
            // uv and PyInstaller onefile own another Python process.
            // Terminate the tree before deleting temporary files.
            match StdCommand::new("taskkill")
                .args(["/PID", &pid.to_string(), "/T", "/F"])
                .creation_flags(0x08000000) // CREATE_NO_WINDOW
                .output()
            {
                Ok(output) if !output.status.success() => eprintln!(
                    "BACKEND_STOP_ERROR pid={pid} {}",
                    String::from_utf8_lossy(&output.stderr)
                ),
                Err(error) => eprintln!("BACKEND_STOP_ERROR pid={pid} {error}"),
                _ => {}
            }
        }
        match self {
            #[cfg(target_os = "linux")]
            Self::Linux(child) => linux_backend::stop(child),
            #[cfg(all(not(debug_assertions), not(target_os = "linux")))]
            Self::Sidecar(child) => {
                let _ = child.kill();
            }
            #[cfg(all(debug_assertions, not(target_os = "linux")))]
            Self::Development(mut child) => {
                let _ = child.kill();
                let _ = child.wait();
            }
        }
    }
}

struct BackendRuntime {
    child: Mutex<Option<ManagedBackendChild>>,
    #[cfg(windows)]
    job: Mutex<Option<windows_job::BackendJob>>,
    status: Mutex<BackendStatus>,
    lifecycle: Mutex<()>,
    exiting: AtomicBool,
    paths: BackendPaths,
}

impl BackendRuntime {
    fn new(paths: BackendPaths) -> Self {
        let log_path = paths.log_file();
        Self {
            child: Mutex::new(None),
            #[cfg(windows)]
            job: Mutex::new(None),
            status: Mutex::new(BackendStatus::starting(&log_path)),
            lifecycle: Mutex::new(()),
            exiting: AtomicBool::new(false),
            paths,
        }
    }

    fn set_status(&self, status: BackendStatus) {
        if status.state == "error" {
            append_log(
                &self.paths.log_file(),
                &format!(
                    "BACKEND_START_ERROR {}",
                    status.message.as_deref().unwrap_or("unknown")
                ),
            );
        }
        if let Ok(mut current) = self.status.lock() {
            *current = status;
        }
    }

    fn status(&self) -> BackendStatus {
        let status = self
            .status
            .lock()
            .map(|status| status.clone())
            .unwrap_or_else(|_| {
                BackendStatus::error(
                    "L'état du moteur PDF local est indisponible.",
                    &self.paths.log_file(),
                )
            });
        if status.state == "ready"
            && status
                .base_url
                .as_deref()
                .and_then(port_from_base_url)
                .is_none_or(|port| !health_is_ready(port, status.token.as_deref()))
        {
            return BackendStatus::error(
                "Le moteur PDF local ne répond plus. Relancez-le pour continuer.",
                &self.paths.log_file(),
            );
        }
        status
    }

    fn stop(&self) {
        if let Ok(mut child_slot) = self.child.lock() {
            if let Some(child) = child_slot.take() {
                child.kill();
            }
        }
        #[cfg(windows)]
        if let Ok(mut job) = self.job.lock() {
            // Closing the job also covers descendants left by an exited parent.
            job.take();
        }
        let _ = fs::remove_dir_all(&self.paths.temp);
    }
}

fn append_log(log_path: &Path, message: &str) {
    if let Ok(mut file) = OpenOptions::new().create(true).append(true).open(log_path) {
        let _ = writeln!(file, "{message}");
    }
}

#[cfg(not(target_os = "linux"))]
fn choose_local_port() -> Result<u16, String> {
    let listener = TcpListener::bind((Ipv4Addr::LOCALHOST, 0))
        .map_err(|error| format!("Impossible de réserver un port local: {error}"))?;
    listener
        .local_addr()
        .map(|address| address.port())
        .map_err(|error| format!("Impossible de lire le port local: {error}"))
}

fn health_is_ready(port: u16, token: Option<&str>) -> bool {
    let address = SocketAddr::from((Ipv4Addr::LOCALHOST, port));
    let Ok(mut stream) = TcpStream::connect_timeout(&address, Duration::from_millis(300)) else {
        return false;
    };
    let _ = stream.set_read_timeout(Some(Duration::from_millis(500)));
    let mut request =
        String::from("GET /health HTTP/1.1\r\nHost: 127.0.0.1\r\nConnection: close\r\n");
    if let Some(token) = token {
        request.push_str(&format!("Authorization: Bearer {token}\r\n"));
    }
    request.push_str("\r\n");
    if stream.write_all(request.as_bytes()).is_err() {
        return false;
    }
    let mut response = String::new();
    stream.read_to_string(&mut response).is_ok()
        && response.starts_with("HTTP/1.1 200")
        && response.contains("\"status\":\"ok\"")
}

fn port_from_base_url(base_url: &str) -> Option<u16> {
    base_url
        .rsplit_once(':')
        .and_then(|(_, port)| port.parse::<u16>().ok())
}

fn wait_for_health(runtime: &BackendRuntime, port: u16, token: Option<&str>) -> Option<u16> {
    #[cfg(target_os = "linux")]
    let readiness_file = runtime.paths.temp.join(".ready");
    let deadline = Instant::now() + STARTUP_TIMEOUT;
    while Instant::now() < deadline && !runtime.exiting.load(Ordering::Acquire) {
        let candidate = if port != 0 {
            Some(port)
        } else {
            #[cfg(target_os = "linux")]
            {
                fs::read_to_string(&readiness_file)
                    .ok()
                    .and_then(|value| value.parse::<u16>().ok())
            }
            #[cfg(not(target_os = "linux"))]
            None
        };
        if let Some(port) = candidate {
            if health_is_ready(port, token) {
                return Some(port);
            }
        }
        thread::sleep(HEALTH_RETRY_DELAY);
    }
    None
}

#[cfg(all(not(debug_assertions), not(target_os = "linux")))]
fn spawn_sidecar(
    app: &AppHandle,
    arguments: &[String],
    log_path: &Path,
) -> Result<ManagedBackendChild, String> {
    let command = app
        .shell()
        .sidecar(BACKEND_SIDECAR_NAME)
        .map_err(|error| format!("Sidecar indisponible: {error}"))?
        .args(arguments);
    let (mut receiver, child) = command
        .spawn()
        .map_err(|error| format!("Impossible de lancer le sidecar: {error}"))?;
    let event_log_path = log_path.to_path_buf();
    tauri::async_runtime::spawn(async move {
        while let Some(event) = receiver.recv().await {
            match event {
                CommandEvent::Stdout(bytes) => {
                    append_log(&event_log_path, &String::from_utf8_lossy(&bytes));
                }
                CommandEvent::Stderr(bytes) => {
                    append_log(&event_log_path, &String::from_utf8_lossy(&bytes));
                }
                CommandEvent::Error(error) => append_log(&event_log_path, &error),
                CommandEvent::Terminated(payload) => append_log(
                    &event_log_path,
                    &format!("Backend sidecar terminated: {payload:?}"),
                ),
                _ => {}
            }
        }
    });
    Ok(ManagedBackendChild::Sidecar(child))
}

#[cfg(all(debug_assertions, not(target_os = "linux")))]
fn spawn_development_backend(
    arguments: &[String],
    log_path: &Path,
) -> Result<ManagedBackendChild, String> {
    let backend_dir =
        PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../../../services/pdf-engine");
    let stdout_log = File::options()
        .create(true)
        .append(true)
        .open(log_path)
        .map_err(|error| format!("Impossible d'ouvrir le journal backend: {error}"))?;
    let stderr_log = stdout_log
        .try_clone()
        .map_err(|error| format!("Impossible de dupliquer le journal backend: {error}"))?;
    let mut command = StdCommand::new("uv");
    #[cfg(windows)]
    command.creation_flags(0x08000000); // CREATE_NO_WINDOW
    let child = command
        .arg("run")
        .arg("python")
        .arg("-m")
        .arg("app.desktop_server")
        .args(arguments)
        .current_dir(backend_dir)
        .stdin(Stdio::null())
        .stdout(Stdio::from(stdout_log))
        .stderr(Stdio::from(stderr_log))
        .spawn()
        .map_err(|error| {
            format!("Impossible de lancer le backend Python de développement: {error}")
        })?;
    Ok(ManagedBackendChild::Development(child))
}

fn launch_backend(_app: &AppHandle, runtime: &BackendRuntime) -> BackendStatus {
    let log_path = runtime.paths.log_file();
    if runtime.exiting.load(Ordering::Acquire) {
        return BackendStatus::starting(&log_path);
    }
    if let Err(error) = runtime.paths.create() {
        return BackendStatus::error(error, &log_path);
    }
    append_log(&log_path, "Starting desktop PDF engine");

    #[cfg(target_os = "linux")]
    let (port, token) = match linux_backend::session_token() {
        Ok(token) => (0, Some(token)),
        Err(error) => return BackendStatus::error(error.to_string(), &log_path),
    };
    #[cfg(not(target_os = "linux"))]
    let token = None;
    #[cfg(not(target_os = "linux"))]
    let port = match choose_local_port() {
        Ok(port) => port,
        Err(error) => return BackendStatus::error(error, &log_path),
    };
    let arguments = runtime.paths.arguments(port);
    #[cfg(target_os = "linux")]
    let child = linux_backend::spawn(
        &arguments,
        &runtime.paths.temp,
        &log_path,
        token.as_deref().expect("Linux session token"),
    )
    .map(ManagedBackendChild::Linux)
    .map_err(|error| format!("Impossible de lancer le moteur PDF local: {error}"));
    #[cfg(all(debug_assertions, not(target_os = "linux")))]
    let child = spawn_development_backend(&arguments, &log_path);
    #[cfg(all(not(debug_assertions), not(target_os = "linux")))]
    let child = spawn_sidecar(_app, &arguments, &log_path);

    let child = match child {
        Ok(child) => child,
        Err(error) => return BackendStatus::error(error, &log_path),
    };

    #[cfg(windows)]
    {
        let pid = match &child {
            #[cfg(all(not(debug_assertions), not(target_os = "linux")))]
            ManagedBackendChild::Sidecar(child) => child.pid(),
            #[cfg(debug_assertions)]
            ManagedBackendChild::Development(child) => child.id(),
        };
        match windows_job::BackendJob::attach(pid) {
            Ok(job) => {
                if let Ok(mut slot) = runtime.job.lock() {
                    *slot = Some(job);
                } else {
                    child.kill();
                    return BackendStatus::error(
                        "Impossible de protéger le processus backend.",
                        &log_path,
                    );
                }
            }
            Err(error) => {
                child.kill();
                return BackendStatus::error(
                    format!("Impossible de protéger le processus backend Windows: {error}"),
                    &log_path,
                );
            }
        }
    }
    if let Ok(mut child_slot) = runtime.child.lock() {
        *child_slot = Some(child);
    } else {
        child.kill();
        return BackendStatus::error("Impossible de mémoriser le processus backend.", &log_path);
    }

    if let Some(port) = wait_for_health(runtime, port, token.as_deref()) {
        BackendStatus::ready(format!("http://{BACKEND_HOST}:{port}"), token, &log_path)
    } else {
        runtime.stop();
        append_log(&log_path, "Backend health check timed out");
        BackendStatus::error(
            "Impossible de démarrer le moteur PDF local dans le délai prévu.",
            &log_path,
        )
    }
}

fn backend_paths(app: &AppHandle) -> Result<BackendPaths, String> {
    #[cfg(debug_assertions)]
    if let Some(root) = std::env::var_os("PDF_STUDIO_QA_DATA_ROOT") {
        // Native QA must not share backend state with an installed candidate.
        let root = PathBuf::from(root)
            .canonicalize()
            .map_err(|error| error.to_string())?;
        let output = PathBuf::from(env!("CARGO_MANIFEST_DIR"))
            .join("../../../data/output")
            .canonicalize()
            .map_err(|error| error.to_string())?;
        if !root.starts_with(output) {
            return Err("QA data must stay under repository data/output".into());
        }
        return Ok(BackendPaths {
            data: root.join("data"),
            logs: root.join("logs"),
            cache: root.join("cache"),
            temp: root.join(format!("temp/backend-{}", std::process::id())),
        });
    }
    let resolver = app.path();
    let data = resolver
        .app_local_data_dir()
        .map_err(|error| format!("Répertoire de données indisponible: {error}"))?;
    let logs = resolver
        .app_log_dir()
        .map_err(|error| format!("Répertoire de logs indisponible: {error}"))?;
    let cache = resolver
        .app_cache_dir()
        .map_err(|error| format!("Répertoire de cache indisponible: {error}"))?;
    #[cfg(target_os = "linux")]
    let temp = cache.join(format!("temp/backend-{}", std::process::id()));
    #[cfg(not(target_os = "linux"))]
    let temp = resolver
        .temp_dir()
        .map_err(|error| format!("Répertoire temporaire indisponible: {error}"))?
        .join("com.local.pdfstudio")
        .join(format!("backend-{}", std::process::id()));
    Ok(BackendPaths {
        data,
        logs,
        temp,
        cache,
    })
}

#[tauri::command]
fn get_backend_status(runtime: State<'_, BackendRuntime>) -> BackendStatus {
    runtime.status()
}

#[tauri::command]
async fn open_pdf(window: WebviewWindow, locale: Option<String>) -> Result<Response, String> {
    let (title, filter, buttons) = if locale.as_deref() == Some("en") {
        ("Open a PDF or image", "PDF and images", ("Cancel", "Open"))
    } else {
        (
            "Ouvrir un PDF ou une image",
            "PDF et images",
            ("Annuler", "Ouvrir"),
        )
    };
    tauri::async_runtime::spawn_blocking(move || {
        let selected = file_dialog::pick(
            &window,
            title,
            filter,
            &[
                "pdf", "PDF", "png", "PNG", "jpg", "JPG", "jpeg", "JPEG", "webp", "WEBP",
            ],
            None,
            buttons,
        )
        .map_err(|_| "Le sélecteur de fichiers est indisponible.")?;
        let mut payload = native_open_payload::OpenPayload::default();
        if let Some(path) = selected {
            let file = read_native_pdf(path, &window.state::<DesktopFileStore>())?;
            payload.push_file(file.document_id, file.file_name, file.bytes);
        }
        payload.encode().map(Response::new)
    })
    .await
    .map_err(|_| "L’ouverture du fichier a échoué.".to_owned())?
}

// A raw body avoids expanding every PDF byte into a JSON array on the WebView thread.
fn raw_pdf_body(body: &tauri::ipc::InvokeBody) -> Result<&[u8], String> {
    match body {
        tauri::ipc::InvokeBody::Raw(bytes) if bytes.len() > 25 * 1024 * 1024 =>
            Err("Ce document dépasse la taille validée pour la version Preview (25 Mio). Le fichier source n’a pas été modifié.".to_owned()),
        tauri::ipc::InvokeBody::Raw(bytes) if bytes.starts_with(b"%PDF-") => Ok(bytes),
        _ => Err("Le document à enregistrer doit être un PDF binaire valide.".to_owned()),
    }
}

#[tauri::command]
fn save_pdf(
    request: tauri::ipc::Request<'_>,
    files: State<'_, DesktopFileStore>,
) -> Result<NativePdfSave, String> {
    let content = raw_pdf_body(request.body())?;
    let document_id = request
        .headers()
        .get("x-document-id")
        .and_then(|value| value.to_str().ok())
        .ok_or("Destination PDF absente.")?
        .to_owned();
    let path = files.path_for(&document_id)?;
    write_pdf_atomically(&path, content)?;
    let file_name = path
        .file_name()
        .and_then(|name| name.to_str())
        .filter(|name| !name.is_empty())
        .ok_or_else(|| "Le nom de destination est invalide.".to_owned())?
        .to_owned();
    Ok(NativePdfSave {
        document_id,
        file_name,
    })
}

#[tauri::command]
async fn save_pdf_as(
    window: WebviewWindow,
    request: tauri::ipc::Request<'_>,
) -> Result<Option<NativePdfSave>, String> {
    let content = raw_pdf_body(request.body())?.to_vec();
    let suggested_name = request
        .headers()
        .get("x-pdf-name")
        .and_then(|value| value.to_str().ok())
        .ok_or("Nom PDF absent.")?;
    let suggested_name = percent_encoding::percent_decode_str(suggested_name)
        .decode_utf8()
        .map_err(|_| "Nom PDF invalide.")?;
    let suggested_name = pdf_save_path(PathBuf::from(suggested_name.as_ref()))
        .file_name()
        .and_then(|name| name.to_str())
        .filter(|name| !name.is_empty())
        .ok_or_else(|| "Le nom proposé est invalide.".to_owned())?
        .to_owned();
    let flag = |header| {
        request
            .headers()
            .get(header)
            .and_then(|value| value.to_str().ok())
            == Some("true")
    };
    let preserve = flag("x-preserve-open-sources");
    let verify = flag("x-verify-written-copy");
    let (title, buttons) = if request
        .headers()
        .get("x-ui-locale")
        .and_then(|value| value.to_str().ok())
        == Some("en")
    {
        ("Save PDF as", ("Cancel", "Save"))
    } else {
        ("Enregistrer le PDF sous", ("Annuler", "Enregistrer"))
    };
    tauri::async_runtime::spawn_blocking(move || {
        let selected_path = file_dialog::pick(
            &window,
            title,
            "PDF",
            &["pdf", "PDF"],
            Some(&suggested_name),
            buttons,
        )
        .map_err(|_| "Le sélecteur de destination est indisponible.")?;
        let Some(selected_path) = selected_path else {
            return Ok(None);
        };
        let files = window.state::<DesktopFileStore>();
        let path = pdf_save_path(selected_path);
        if preserve {
            files.ensure_copy_destination(&path)?;
        }
        write_pdf_atomically(&path, &content)?;
        if verify {
            verify_written_pdf(&path, &content).map_err(|error| {
                eprintln!("pdf_copy_verification_failed kind={:?}", error.kind());
                "La copie écrite n’a pas pu être vérifiée.".to_owned()
            })?;
        }
        let file_name = path
            .file_name()
            .and_then(|name| name.to_str())
            .filter(|name| !name.is_empty())
            .ok_or_else(|| "Le nom de destination est invalide.".to_owned())?
            .to_owned();
        Ok(Some(NativePdfSave {
            document_id: files.register(path)?,
            file_name,
        }))
    })
    .await
    .map_err(|_| "L’enregistrement du PDF a échoué.".to_owned())?
}

#[tauri::command]
fn get_startup_pdfs(
    startup_paths: State<'_, DesktopOpenQueue>,
    files: State<'_, DesktopFileStore>,
) -> Result<Response, String> {
    let paths = startup_paths
        .0
        .lock()
        .map_err(|_| "Les fichiers de démarrage Desktop sont indisponibles.".to_owned())?
        .take();
    let mut batch = native_open_payload::OpenPayload::default();
    for path in paths {
        match read_native_pdf(path, &files) {
            Ok(file) => batch.push_file(file.document_id, file.file_name, file.bytes),
            Err(error) => batch.errors.push(error),
        }
    }
    batch.encode().map(Response::new)
}

#[tauri::command]
async fn restart_backend(app: AppHandle) -> BackendStatus {
    let fallback_log_path = app
        .path()
        .app_log_dir()
        .unwrap_or_else(|_| PathBuf::new())
        .join("pdf-engine.log");
    tauri::async_runtime::spawn_blocking(move || {
        let runtime = app.state::<BackendRuntime>();
        let _lifecycle = runtime.lifecycle.lock().expect("backend lifecycle");
        runtime.stop();
        runtime.set_status(BackendStatus::starting(&runtime.paths.log_file()));
        let status = launch_backend(&app, &runtime);
        runtime.set_status(status.clone());
        status
    })
    .await
    .unwrap_or_else(|error| {
        BackendStatus::error(
            format!("La relance du moteur PDF local a échoué: {error}"),
            &fallback_log_path,
        )
    })
}

#[tauri::command]
#[allow(deprecated)]
fn open_pdf_web_link(app: AppHandle, url: String) -> Result<(), String> {
    let parsed = tauri::Url::parse(&url).map_err(|_| "URL web invalide.".to_string())?;
    if url.len() > 4096
        || !matches!(parsed.scheme(), "http" | "https")
        || !parsed.has_host()
        || !parsed.username().is_empty()
        || parsed.password().is_some()
        || url
            .chars()
            .any(|character| character.is_ascii_control() || matches!(character, ' ' | '\\'))
    {
        return Err("Seules les URL HTTP et HTTPS sont autorisées.".into());
    }
    app.shell()
        .open(parsed.to_string(), None)
        .map_err(|error| error.to_string())
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    let mut open_queue = desktop_open::OpenQueue::default();
    open_queue.extend(desktop_open::pdf_arguments(
        std::env::args_os(),
        &std::env::current_dir().unwrap_or_default(),
    ));
    let app = tauri::Builder::default()
        .manage(DesktopOpenQueue(Mutex::new(open_queue)))
        .manage(DesktopFileStore::new())
        // Must be the first plugin: secondary invocations exit before backend setup.
        .plugin(tauri_plugin_single_instance::init(|app, args, cwd| {
            if let Ok(mut queue) = app.state::<DesktopOpenQueue>().0.lock() {
                queue.extend(desktop_open::pdf_arguments(args, Path::new(&cwd)));
            }
            if let Some(window) = app.get_webview_window("main") {
                let _ = window.unminimize();
                let _ = window.show();
                let _ = window.set_focus();
            }
        }))
        .plugin(tauri_plugin_shell::init())
        .invoke_handler(tauri::generate_handler![
            get_backend_status,
            restart_backend,
            open_pdf,
            save_pdf,
            save_pdf_as,
            get_startup_pdfs,
            open_pdf_web_link
        ])
        .on_page_load(|webview, payload| {
            eprintln!(
                "TAURI_WEBVIEW_URL label={} event={:?} url={}",
                webview.label(),
                payload.event(),
                payload.url()
            );
        })
        .setup(|app| {
            if let Some(window) = app.get_webview_window("main") {
                window_geometry::fit_window(&window, true)?;
                window.show()?;
                let observed_window = window.clone();
                let previous_monitor =
                    std::sync::Arc::new(Mutex::new(window_geometry::monitor_key(&window)));
                let pending = std::sync::Arc::new(std::sync::atomic::AtomicBool::new(false));
                window.on_window_event(move |event| {
                    if matches!(
                        event,
                        tauri::WindowEvent::Moved(_)
                            | tauri::WindowEvent::ScaleFactorChanged { .. }
                    ) {
                        if pending.swap(true, Ordering::Relaxed) {
                            return;
                        }
                        let window = observed_window.clone();
                        let previous_monitor = previous_monitor.clone();
                        let pending = pending.clone();
                        // Queries dispatch to the event loop. Never block it
                        // from inside a native window event callback.
                        thread::spawn(move || {
                            thread::sleep(Duration::from_millis(120));
                            let key = window_geometry::monitor_key(&window);
                            let changed = previous_monitor
                                .lock()
                                .map(|mut previous| {
                                    let changed = *previous != key;
                                    *previous = key;
                                    changed
                                })
                                .unwrap_or(false);
                            if changed {
                                if let Err(error) = window_geometry::fit_window(&window, false) {
                                    eprintln!("TAURI_WINDOW_GEOMETRY_ERROR {error}");
                                }
                            }
                            pending.store(false, Ordering::Relaxed);
                        });
                    }
                });
            }
            let paths = backend_paths(app.handle()).map_err(std::io::Error::other)?;
            app.manage(BackendRuntime::new(paths));
            #[cfg(debug_assertions)]
            if std::env::var_os("PDF_STUDIO_OPEN_DEVTOOLS").is_some() {
                if let Some(main_window) = app.get_webview_window("main") {
                    main_window.open_devtools();
                }
            }
            let app_handle = app.handle().clone();
            thread::spawn(move || {
                let runtime = app_handle.state::<BackendRuntime>();
                let _lifecycle = runtime.lifecycle.lock().expect("backend lifecycle");
                let status = launch_backend(&app_handle, &runtime);
                runtime.set_status(status);
            });
            Ok(())
        })
        .build(tauri::generate_context!())
        .expect("error while building PDF Studio Local");

    app.run(|app_handle, event| {
        if matches!(
            event,
            tauri::RunEvent::ExitRequested { .. } | tauri::RunEvent::Exit
        ) {
            let runtime = app_handle.state::<BackendRuntime>();
            runtime.exiting.store(true, Ordering::Release);
            let _lifecycle = runtime.lifecycle.lock().expect("backend lifecycle");
            runtime.stop();
        }
    });
}

#[cfg(test)]
mod tests {
    use super::{
        is_pdf_path, pdf_save_path, port_from_base_url, verify_written_pdf, write_pdf_atomically,
    };
    use std::fs;
    use std::path::PathBuf;

    #[test]
    fn already_registered_native_path_reuses_identity_after_normalization() {
        let files = super::DesktopFileStore::new();
        let fixtures = PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../../web/e2e/fixtures");
        let first = files
            .register(fixtures.join("pdf-small-1-page.pdf"))
            .unwrap();
        let repeated = files
            .register(fixtures.join("../fixtures/pdf-small-1-page.pdf"))
            .unwrap();
        assert_eq!(first, repeated);
        #[cfg(windows)]
        assert_eq!(
            first,
            files
                .register(fixtures.join("PDF-SMALL-1-PAGE.PDF"))
                .unwrap()
        );
    }

    #[test]
    fn raw_save_requires_pdf_bytes_and_enforces_preview_budget() {
        use tauri::ipc::InvokeBody;
        assert_eq!(
            super::raw_pdf_body(&InvokeBody::Raw(b"%PDF-1.7".to_vec())).unwrap(),
            b"%PDF-1.7"
        );
        assert!(super::raw_pdf_body(&InvokeBody::Raw(b"invalid".to_vec())).is_err());
        assert!(
            super::raw_pdf_body(&InvokeBody::Raw(vec![0; 25 * 1024 * 1024 + 1]))
                .unwrap_err()
                .contains("25 Mio")
        );
        assert_eq!(
            percent_encoding::percent_decode_str("%C3%A9t%C3%A9.pdf")
                .decode_utf8()
                .unwrap(),
            "été.pdf"
        );
    }

    fn temporary_directory() -> PathBuf {
        let path = std::env::temp_dir().join(format!(
            "pdf-studio-local-test-{}-{}",
            std::process::id(),
            std::time::SystemTime::now()
                .duration_since(std::time::UNIX_EPOCH)
                .unwrap_or_default()
                .as_nanos()
        ));
        fs::create_dir(&path).expect("temporary directory");
        path
    }

    #[test]
    fn redacted_copy_refuses_registered_sources_and_path_aliases() {
        let directory = temporary_directory();
        let source = directory.join("source.pdf");
        fs::write(&source, b"synthetic source").unwrap();
        let files = super::DesktopFileStore::new();
        files.register(source.clone()).unwrap();
        assert!(files.ensure_copy_destination(&source).is_err());
        assert!(files
            .ensure_copy_destination(&directory.join(".").join("source.pdf"))
            .is_err());
        assert!(files
            .ensure_copy_destination(&directory.join("copy.pdf"))
            .is_ok());
        assert_eq!(fs::read(&source).unwrap(), b"synthetic source");
        fs::remove_dir_all(directory).unwrap();
    }

    #[test]
    fn accepts_pdf_extensions_case_insensitively() {
        assert!(is_pdf_path(PathBuf::from("contract.PDF").as_path()));
        assert!(!is_pdf_path(PathBuf::from("contract.txt").as_path()));
        assert_eq!(
            pdf_save_path(PathBuf::from("contract")),
            PathBuf::from("contract.pdf")
        );
    }

    #[test]
    fn extracts_only_a_valid_port_from_a_backend_url() {
        assert_eq!(port_from_base_url("http://127.0.0.1:43127"), Some(43127));
        assert_eq!(port_from_base_url("http://127.0.0.1:not-a-port"), None);
    }

    #[test]
    fn atomic_write_replaces_only_after_a_complete_new_file_exists() {
        let directory = temporary_directory();
        let destination = directory.join("contract.pdf");
        fs::write(&destination, b"old pdf").expect("initial PDF");

        assert!(write_pdf_atomically(&destination, b"").is_err());
        assert_eq!(
            fs::read(&destination).expect("initial PDF remains"),
            b"old pdf"
        );

        write_pdf_atomically(&destination, b"new pdf").expect("atomic replacement");
        verify_written_pdf(&destination, b"new pdf").expect("copy verified from disk");
        assert!(verify_written_pdf(&destination, b"old pdf").is_err());
        assert!(verify_written_pdf(&destination, b"new").is_err());
        assert!(verify_written_pdf(&destination, b"new pdf\n").is_err());
        assert_eq!(fs::read(&destination).expect("replaced PDF"), b"new pdf");
        fs::remove_dir_all(directory).expect("temporary directory cleanup");
    }

    #[cfg(windows)]
    #[test]
    fn windows_save_preserves_readonly_and_locked_unicode_pdf() {
        use std::os::windows::fs::OpenOptionsExt;
        let directory = temporary_directory();
        let destination = directory.join("contrat été avec espaces.pdf");
        fs::write(&destination, b"original pdf").unwrap();
        let mut permissions = fs::metadata(&destination).unwrap().permissions();
        permissions.set_readonly(true);
        fs::set_permissions(&destination, permissions.clone()).unwrap();
        assert!(write_pdf_atomically(&destination, b"replacement").is_err());
        assert_eq!(fs::read(&destination).unwrap(), b"original pdf");
        assert_eq!(fs::read_dir(&directory).unwrap().count(), 1);
        permissions.set_readonly(false);
        fs::set_permissions(&destination, permissions).unwrap();
        let lock = fs::OpenOptions::new()
            .read(true)
            .share_mode(0)
            .open(&destination)
            .unwrap();
        assert!(write_pdf_atomically(&destination, b"replacement").is_err());
        assert_eq!(fs::read_dir(&directory).unwrap().count(), 1);
        drop(lock);
        write_pdf_atomically(&destination, b"replacement").unwrap();
        assert_eq!(fs::read(&destination).unwrap(), b"replacement");
        fs::remove_dir_all(directory).unwrap();
    }

    #[cfg(windows)]
    #[test]
    fn windows_long_unicode_path_and_disappearing_destination() {
        let root = temporary_directory();
        let mut directory = root.canonicalize().unwrap();
        for _ in 0..9 {
            directory = directory.join("synthetic-long-directory-with-spaces");
        }
        fs::create_dir_all(&directory).unwrap();
        let path = directory.join("contrat été.multiple.points.PDF");
        assert!(path.as_os_str().len() > 260);
        write_pdf_atomically(&path, b"synthetic pdf").unwrap();
        let files = super::DesktopFileStore::new();
        let opened = super::read_native_pdf(path.clone(), &files).unwrap();
        assert_eq!(opened.file_name, "contrat été.multiple.points.PDF");
        fs::remove_file(&path).unwrap();
        // A missing file in an existing directory is recreated by Save.
        write_pdf_atomically(&path, b"recreated pdf").unwrap();
        assert_eq!(fs::read(&path).unwrap(), b"recreated pdf");
        fs::remove_file(&path).unwrap();
        fs::remove_dir(&directory).unwrap();
        assert!(write_pdf_atomically(&path, b"missing directory").is_err());
        fs::remove_dir_all(root).unwrap();
    }
}
