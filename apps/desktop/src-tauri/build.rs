use std::env;
use std::fs;
use std::path::PathBuf;

fn main() {
    if env::var_os("CARGO_FEATURE_NATIVE_MVP").is_some() {
        println!("cargo:rerun-if-changed=tauri.native.conf.json");
        println!("cargo:rerun-if-changed=../../web/build/native");
        println!("cargo:rerun-if-env-changed=TAURI_CONFIG");
        let profile = fs::read_to_string("tauri.native.conf.json").expect("native profile");
        assert!(env::var("TAURI_CONFIG").is_ok_and(|value| value.trim() == profile.trim()),
            "native-mvp requires its embedded web bundle and configuration. Run npm run native:build");
    }
    // Source checks/dev use tauri.conf.json and need no generated package files.
    // Release uses tauri.package.conf.json and a real health-checked sidecar.
    let target = env::var("TARGET").expect("Cargo TARGET is required");
    let extension = if target.contains("windows") {
        ".exe"
    } else {
        ""
    };
    let sidecar = PathBuf::from("binaries").join(format!("pdf-engine-{target}{extension}"));
    if env::var("PROFILE").as_deref() == Ok("release")
        && env::var_os("CARGO_FEATURE_NATIVE_MVP").is_none()
        && fs::metadata(&sidecar)
            .map(|metadata| metadata.len())
            .unwrap_or(0)
            == 0
    {
        panic!("release build requires a real backend sidecar; run npm run desktop:build");
    }
    tauri_build::build()
}
