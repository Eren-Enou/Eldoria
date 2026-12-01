use std::{env, process::Command};
fn main() {
    for path in [
        "src",
        "build.rs",
        "generate_host.py",
        "Cargo.toml",
        "Cargo.lock",
        "../../tools/research-design",
        "../../examples/support",
        "../../src",
        "../../experiments/027",
        "../../prototypes/material-experience",
        "../../docs/development/material-experience-next-study",
        "../../docs/development/material-experience-qualification/plan.md",
    ] {
        println!("cargo:rerun-if-changed={path}");
    }
    assert!(
        Command::new("python")
            .args(["-B", "generate_host.py", &env::var("OUT_DIR").unwrap()])
            .status()
            .unwrap()
            .success()
    );
}
