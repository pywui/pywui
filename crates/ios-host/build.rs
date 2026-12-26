fn main() {
    for arg in [
        "-Wl,-install_name,@rpath/PywuiHost.framework/PywuiHost",
        "-Wl,-rpath,@executable_path/Frameworks",
    ] {
        println!("cargo:rustc-cdylib-link-arg={arg}");
    }
    tauri_build::build()
}
