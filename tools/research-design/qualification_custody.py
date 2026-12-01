"""Source/publication guard for the unnumbered Fixed-only qualification program."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
DOC = "docs/development/material-experience-qualification"
CATALOG = "docs/development/material-experience-next-study/proposed-candidates.json"
PACKAGE = "prototypes/material-experience-opportunity-study"
OWN = [f"{PACKAGE}/{p}" for p in ("Cargo.toml", "Cargo.lock", "build.rs", "generate_host.py", "src/lib.rs", "src/main.rs", "src/qualification.rs")]
OWN += [f"tools/research-design/{p}" for p in ("qualification_custody.py", "qualification_reader.py", "qualification_campaign.py", "test_qualification_reader.py")]
OWN += ["tools/research-design/material_experience_feasibility.py", f"{DOC}/plan.md", CATALOG,
        "docs/development/material-experience-next-study/proposed-controls.json",
        "docs/development/material-experience-next-study/proposed-preregistration.md"]

def file_hash(path, mode="lf"):
    data = path.read_bytes()
    return hashlib.sha256(data.replace(b"\r\n", b"\n") if mode == "lf" else data).hexdigest()

def snapshot():
    names = set(OWN)
    for name in ("experiments/027/registration-bindings.json", "experiments/027/source-freeze.json"):
        names.add(name)
        names.update(json.loads((ROOT / name).read_bytes()))
    names.update(p.relative_to(ROOT).as_posix() for p in (ROOT / "examples/support").glob("*.py"))
    bindings = {}
    for name in sorted(names):
        mode = "raw" if Path(name).suffix in (".gz", ".zip", ".png", ".cbor") else "lf"
        bindings[name] = {"mode": mode, "sha256": file_hash(ROOT / name, mode)}
    source = hashlib.sha256(json.dumps(bindings, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return {"schema": "material-experience-qualification-freeze/v1", "source_id": source, "bindings": bindings}

def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)

def check_published(source):
    freeze = json.loads((ROOT / DOC / "runtime-freeze.json").read_bytes())
    assert freeze == snapshot() and source == freeze["source_id"], "runtime/source drift"
    activation_path = f"{DOC}/activation.json"
    a = json.loads((ROOT / activation_path).read_bytes())
    assert a["scope"] == "FixedQualificationOnly" and a["source_id"] == source
    assert (ROOT / activation_path).read_bytes().replace(b"\r\n", b"\n") == git("show", "HEAD:" + activation_path).replace(b"\r\n", b"\n"), "unpublished activation"
    rev = a["runtime_revision"]
    assert git("show", rev + ":" + DOC + "/runtime-freeze.json").replace(b"\r\n", b"\n") == (ROOT / DOC / "runtime-freeze.json").read_bytes().replace(b"\r\n", b"\n")
    subprocess.run(["git", "merge-base", "--is-ancestor", rev, "origin/main"], cwd=ROOT, check=True)
    subprocess.run(["git", "merge-base", "--is-ancestor", a["scope_revision"], rev], cwd=ROOT, check=True)
    assert a["compatibility_027"] == 100 and a["compatibility_c1"] == 100 and a["compatibility_fixed_c1"] == 50
    return a

if __name__ == "__main__":
    if sys.argv[1] == "snapshot":
        print(json.dumps(snapshot(), indent=2))
    elif sys.argv[1] == "check-published":
        check_published(sys.argv[2])
        print("Published Fixed-only qualification/source guard PASS", file=sys.stderr)
    else:
        raise SystemExit("snapshot | check-published SOURCE-ID")
