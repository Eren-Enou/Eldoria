fn main() {
    for path in [
        "build.rs",
        "Cargo.toml",
        "Cargo.lock",
        "generate.py",
        "src",
        "../settlement/src",
        "../settlement-renewal",
        "../../docs/development/settlement-v4/parent-source.json",
        "../settlement/build.rs",
        "../settlement/Cargo.toml",
        "../settlement/Cargo.lock",
    ] {
        println!("cargo:rerun-if-changed={path}");
    }
    let result = std::process::Command::new("python")
        .args(["-B", "generate.py"])
        .output()
        .expect("Python3 required for counted source transport");
    assert!(
        result.status.success(),
        "{}",
        String::from_utf8_lossy(&result.stderr)
    );
    println!(
        "cargo:rustc-env=ELDORIA_RUNTIME={}",
        String::from_utf8(result.stdout).unwrap().trim()
    );
}
