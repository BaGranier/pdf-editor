#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

#[cfg(not(feature = "native-mvp"))]
fn main() {
    pdf_studio_local_lib::run();
}

#[cfg(feature = "native-mvp")]
mod native;
#[cfg(feature = "native-mvp")]
mod native_open_payload;
#[cfg(feature = "native-mvp")]
fn main() {
    native::run();
}
