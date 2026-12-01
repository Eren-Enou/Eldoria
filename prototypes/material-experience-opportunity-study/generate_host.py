"""Invoke original027 generation unchanged; zero substitutions, one new module."""
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "tools/research-design"))
import qualification_custody as custody

out = Path(sys.argv[1]).resolve()
subprocess.run([sys.executable, "-B", str(ROOT / "prototypes/material-experience/generate_host.py"), str(out)], check=True)
source = custody.snapshot()
stamp = out / "qualification_stamp.rs"
stamp.write_text('pub const SOURCE_ID: &str = ' + json.dumps(source["source_id"]) + ';\n'
                 + 'pub const CATALOG_SHA256: &str = ' + json.dumps(custody.file_hash(ROOT / custody.CATALOG, "lf")) + ';\n', encoding="utf-8")
(out / "qualification_generation_audit.json").write_text(json.dumps({
    "original_generator": "prototypes/material-experience/generate_host.py",
    "original_output_substitutions": 0, "original_output_appends": 0,
    "outer_library": "new src/lib.rs includes original generated lib_host.rs and new qualification module",
    "source_id": source["source_id"]}, indent=2) + "\n", encoding="utf-8")
