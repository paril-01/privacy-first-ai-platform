use std::env;
use std::path::PathBuf;

fn main() {
    // Generate C header file for FFI bindings
    let crate_dir = env::var("CARGO_MANIFEST_DIR").unwrap();
    
    let config = cbindgen::Config {
        language: cbindgen::Language::C,
        style: cbindgen::Style::Both,
        cpp_compat: true,
        ..Default::default()
    };

    cbindgen::generate_with_config(&crate_dir, config)
        .expect("Unable to generate bindings")
        .write_to_file("luminal_ffi.h");

    println!("cargo:rerun-if-changed=src/lib.rs");
}