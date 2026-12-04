"""Counted reversible transport of unchanged settlement sources into the V3 host."""
import hashlib
import json
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASE = ROOT / "products/settlement"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def identity():
    frozen = json.loads((ROOT / "docs/development/settlement-v3/original-source.json").read_bytes())
    for name, expected in frozen["bindings_lf"].items():
        assert digest((BASE / name).read_bytes().replace(b"\r\n", b"\n")) == expected, name
    paths = [BASE / name for name in frozen["bindings_lf"]]
    paths += [HERE / name for name in ("Cargo.toml", "Cargo.lock", "build.rs", "generate.py", "src/lib.rs", "src/main.rs", "src/ecology.rs")]
    bindings = {p.relative_to(ROOT).as_posix(): digest(p.read_bytes().replace(b"\r\n", b"\n")) for p in sorted(paths)}
    return digest(json.dumps(bindings, sort_keys=True, separators=(",", ":")).encode()), bindings


def generate(out):
    changes = []
    for module in ("model", "runtime", "storage", "observer"):
        original = (BASE / "src" / (module + ".rs")).read_text(encoding="utf-8").replace("\r\n", "\n")
        text = original
        edits = []
        def change(old, new):
            nonlocal text
            assert text.count(old) == 1, (module, old)
            text = text.replace(old, new)
            edits.append((old, new))
        if module == "model":
            change('"eldoria-settlement-rules/v1"', '"eldoria-settlement-renewal-rules/v1"')
            change("pub enum RecordKind {", "pub enum RecordKind {\n    Renewal { event: crate::ecology::Event },")
            change("pub struct State {", "pub struct State {\n    pub environment: crate::ecology::Environment,")
        elif module == "runtime":
            change("state: State {", "state: State {\n                environment: crate::ecology::Environment::new(crate::ecology::Mode::Finite, config.population),")
            change("state.tick += 1;", "state.tick += 1;\n        crate::ecology::advance(&mut state);")
            change("let state = &saved.state;", "let state = &saved.state;\n    crate::ecology::validate(saved)?;")
            change("if total != state.initial_food {", "if total != state.initial_food + state.environment.produced_total() {")
            change("#[cfg(test)]\nmod tests;", '#[cfg(test)]\n#[path = ' + json.dumps((BASE / "src/runtime/tests.rs").as_posix()) + ']\nmod tests;\n#[cfg(test)]\n#[path = ' + json.dumps((HERE / "src/privacy_tests.rs").as_posix()) + ']\nmod privacy_tests;')
        elif module == "storage":
            change('"eldoria-settlement-checkpoint/v1"', '"eldoria-settlement-renewal-checkpoint/v1"')
        else:
            change("pub struct FoodBalance {", "pub struct FoodBalance {\n    pub produced: u64,")
            change("let food_balance = FoodBalance {", "let food_balance = FoodBalance {\n        produced: state.environment.produced_total(),")
            change("pub struct Snapshot {", "pub struct Snapshot {\n    pub environment: crate::ecology::Environment,")
            change("    Snapshot {", "    Snapshot {\n        environment: state.environment.clone(),")
        reverse = text
        for old, new in reversed(edits):
            assert reverse.count(new) == 1
            reverse = reverse.replace(new, old)
        assert reverse == original
        (out / (module + ".rs")).write_text(text, encoding="utf-8", newline="\n")
        changes.append({"module": module, "substitutions": len(edits), "reverse_exact": True, "base_lf_sha256": digest(original.encode()), "generated_lf_sha256": digest(text.encode())})
    host = []
    for module in ("model", "policy", "runtime", "storage", "observer"):
        path = BASE / "src/policy.rs" if module == "policy" else out / (module + ".rs")
        host.append('#[path = ' + json.dumps(path.as_posix()) + '] pub mod ' + module + ';')
    (out / "host.rs").write_text("\n".join(host), encoding="utf-8")
    source, bindings = identity()
    (out / "transport.json").write_text(json.dumps({"runtime": source, "bindings": bindings, "transports": changes}, indent=2), encoding="utf-8")
    print(source)


if __name__ == "__main__":
    generate(Path(os.environ["OUT_DIR"]).resolve())
