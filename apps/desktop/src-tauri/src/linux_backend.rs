use std::fs::{self, File};
use std::io::{self, Read};
use std::os::unix::{fs::DirBuilderExt, process::CommandExt};
use std::path::Path;
use std::process::{Child, Command, Stdio};
use std::thread;
use std::time::{Duration, Instant};

pub fn create_private_dir(path: &Path) -> io::Result<()> {
    fs::DirBuilder::new()
        .recursive(true)
        .mode(0o700)
        .create(path)
}

pub fn session_token() -> io::Result<String> {
    let mut random = [0_u8; 32];
    File::open("/dev/urandom")?.read_exact(&mut random)?;
    Ok(random.iter().map(|byte| format!("{byte:02x}")).collect())
}

pub fn spawn(arguments: &[String], temp: &Path, log_path: &Path, token: &str) -> io::Result<Child> {
    #[cfg(debug_assertions)]
    let mut command = {
        let mut command = Command::new("uv");
        command.args([
            "run",
            "--locked",
            "--python",
            "3.11",
            "python",
            "-m",
            "app.desktop_server",
        ]);
        command.current_dir(
            Path::new(env!("CARGO_MANIFEST_DIR")).join("../../../services/pdf-engine"),
        );
        command
    };
    #[cfg(not(debug_assertions))]
    let mut command = Command::new(std::env::current_exe()?.with_file_name("pdf-engine"));

    let log = File::options().create(true).append(true).open(log_path)?;
    command
        .process_group(0)
        .args(arguments)
        .env("PDF_ENGINE_DESKTOP_TOKEN", token)
        .env("PDF_ENGINE_DESKTOP_CONTROL_PIPE", "1")
        .env("PDF_ENGINE_DESKTOP_READY_FILE", temp.join(".ready"))
        .env("TMPDIR", temp)
        .stdin(Stdio::piped())
        .stdout(Stdio::from(log.try_clone()?))
        .stderr(Stdio::from(log))
        .spawn()
}

pub fn stop(mut child: Child) {
    let pid = child.id() as libc::pid_t;
    // EOF asks Uvicorn to shut down, allowing PyInstaller's bootloader
    // to reap Python and clean its extraction directory normally.
    drop(child.stdin.take());
    let deadline = Instant::now() + Duration::from_secs(5);
    while Instant::now() < deadline {
        if matches!(child.try_wait(), Ok(Some(_))) {
            return;
        }
        thread::sleep(Duration::from_millis(25));
    }
    // Unresponsive startup or shutdown: this group belongs to the launch.
    unsafe { libc::kill(-pid, libc::SIGKILL) };
    let _ = child.wait();
}
