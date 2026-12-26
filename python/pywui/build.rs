fn main() {
    // Android: this crate is linked into the host app, whose own build script writes the
    // Gradle settings of the project. Both would write the same files, the last one winning.
    std::env::remove_var("TAURI_ANDROID_PROJECT_PATH");

    // Where `pywui android` keeps libpython for this architecture: a build for
    // several has one `PYO3_CROSS_LIB_DIR`, which cannot hold the library of each.
    let arch = std::env::var("CARGO_CFG_TARGET_ARCH").unwrap_or_default();
    let var = format!("PYWUI_ANDROID_PYTHON_LIB_{arch}");
    println!("cargo::rerun-if-env-changed={var}");
    if let Ok(dir) = std::env::var(&var) {
        println!("cargo::rustc-link-search=native={dir}");
    }

    // `pytauri-next`: the name of the bridge before Pywui 0.10 (`pywui_ipc::init_legacy`)
    let legacy = tauri_build::InlinedPlugin::new()
        .commands(&["pyfunc"])
        .default_permission(tauri_build::DefaultPermissionRule::AllowAllCommands);
    let attributes = tauri_build::Attributes::new().plugin("pytauri-next", legacy);
    tauri_build::try_build(attributes).expect("tauri-build failed")
}
