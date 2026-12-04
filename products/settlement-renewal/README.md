# Settlement V3 finite renewal host

This sibling reuses the original settlement's unchanged policy/admission/resolution
through a counted source transport, adding only versioned finite conversion physics.
Original products/settlement and its v1 saves remain unchanged and selectable.
No GUI, policy adoption, Experiment028 or automatic old-save migration.

```powershell
cargo build --release --locked -j 1 --manifest-path products/settlement-renewal/Cargo.toml --target-dir target/settlement
target/settlement/release/eldoria-settlement-renewal.exe init NEW.json --environment Renewable --population 8 --seed 42 --horizon 2048
target/settlement/release/eldoria-settlement-renewal.exe run NEW.json --ticks 1025 --out MIDDLE.json
target/settlement/release/eldoria-settlement-renewal.exe resume MIDDLE.json --ticks 1023 --out FINAL.json
target/settlement/release/eldoria-settlement-renewal.exe replay FINAL.json
```

The storage front door also provides the identical stable build recipe:
`python -B tools/storage-maintenance/lifecycle.py plan --workflow settlement-renewal --action build`.
Use `run` instead of `plan` to execute with retained wrapper logs. It never cleans
worlds or evidence. Identical development workflows reuse target/settlement.

All parent directories must exist and filenames must be fresh. `Finite`, `Renewable`,
`Limited`, `Exhausted`, `NoEnergy`, `NoWater` are explicit init-only profiles. Full
physical design and input budgets: docs/development/settlement-v3-design.md.
`replay` starts a fresh native world and compares exact checkpoint bytes without
writing another full export. `legacy-replay OLD.json` or explicit stdin `-` only
validates an original checkpoint through the original engine; it never converts it.
Original finite operation remains the existing eldoria-settlement executable.

The rules and checkpoint namespaces are eldoria-settlement-renewal-rules/v1 and
eldoria-settlement-renewal-checkpoint/v1. Runtime identity binds the original core
sources plus this host/generator/ecology. Every substitution reverses exactly;
transport.json in the build OUT_DIR records counts/hashes. Original source drift
is rejected. The generated source is not edited in place.

Actors receive the unchanged OwnedView, not environmental input pools or pending
conversion. Additional global records shift opaque receipt IDs across different
histories. A fixed-state full-view twin verifies environmental noninterference;
the actual controller also ignores receipt numbers. Do not normalize scientific
history IDs or claim full views across different histories are byte-identical.

The source freeze/registered matrix govern scientific runs through
tools/settlement-renewal-r1/run.py campaign. Use that workflow after publication,
not ad hoc seed searches or outcome-driven changes. Validation fixtures are labeled
separately. Failed fixtures and prefixes remain under target/settlement-v3.

The initial campaign is invalid as a complete matrix and retained. Operational R1
repeats all36 worlds with identical native laws/readers and a fresh Python worker
per world. See docs/development/settlement-v3/operational-r1.md. Worker exit releases
analysis memory before the next world; it never resumes a failed prefix.
