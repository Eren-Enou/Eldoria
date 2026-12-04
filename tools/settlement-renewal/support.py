"""Shared source identities and exact, read-only V3 envelopes."""
import gzip
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/settlement-analysis"))
from campaign import canonical, sha, write_new

spec = importlib.util.spec_from_file_location("renewal_generator", ROOT / "products/settlement-renewal/generate.py")
generator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(generator)


def runtime():
    return generator.identity()[0]


def load(path):
    path = Path(path)
    raw = gzip.decompress(path.read_bytes()) if path.suffix == ".gz" else path.read_bytes()
    assert len(raw) <= 256 * 1024**2
    v = json.loads(raw)
    assert set(v) == {"schema", "rules", "runtime", "checksum", "payload"}
    assert v["schema"] == "eldoria-settlement-renewal-checkpoint/v1" and v["rules"] == "eldoria-settlement-renewal-rules/v1"
    assert v["runtime"] == runtime()
    assert v["checksum"] == sha(canonical([v[k] for k in ("schema", "rules", "runtime", "payload")]))
    return v


def v2_text(name):
    name = "tools/settlement-analysis/" + name
    expected = json.loads((ROOT / "docs/development/settlement-v2/artifact-manifest.json").read_bytes())["files"][name]
    text = (ROOT / name).read_bytes().replace(b"\r\n", b"\n")
    assert sha(text) == expected["sha256"], "V2 source drift: " + name
    return text.decode()


def replace_once(text, old, new, edits):
    assert text.count(old) == 1, old
    edits.append((old, new))
    return text.replace(old, new)


def reverse_check(original, changed, edits):
    for old, new in reversed(edits):
        assert changed.count(new) == 1
        changed = changed.replace(new, old)
    assert original == changed


def freeze_snapshot():
    files = list((ROOT / "products/settlement-renewal").rglob("*.rs"))
    files += [ROOT / "products/settlement-renewal" / p for p in ["Cargo.toml", "Cargo.lock", "generate.py"]]
    files += list(Path(__file__).parent.glob("*.py"))
    files += [ROOT / p for p in ["docs/development/settlement-v3-design.md", "docs/development/settlement-v3/matrix.json", "docs/development/settlement-v3/original-source.json", "tools/settlement-analysis/analysis.py", "tools/settlement-analysis/history_index.py", "tools/settlement-analysis/campaign.py"]]
    return {"schema": "settlement-v3-runtime-readers/v1", "runtime": runtime(), "bindings_lf": {p.relative_to(ROOT).as_posix(): sha(p.read_bytes().replace(b"\r\n", b"\n")) for p in sorted(set(files))}}
