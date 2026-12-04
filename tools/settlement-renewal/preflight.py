"""Development-only bounded fixtures; not the registered2048-tick treatment data."""
import json
from pathlib import Path
import subprocess

from support import ROOT, runtime, load, write_new, canonical
from reader import verify
from index_adapter import adapter


def run(directory):
    directory.mkdir()
    binary = ROOT / "target/settlement/release/eldoria-settlement-renewal.exe"
    def call(args):
        p = subprocess.run([str(binary), *map(str, args)], capture_output=True)
        assert p.returncode == 0, p.stderr.decode(errors="replace")
        return json.loads(p.stdout) if p.stdout else None
    assert call(["identity"]) == runtime()
    results = []
    for mode in ["Finite", "Renewable", "Limited", "Exhausted", "NoEnergy", "NoWater"]:
        first, middle, final = [directory / (mode + "-" + label + ".json") for label in ("initial", "middle", "final")]
        call(["init", first, "--environment", mode, "--horizon", 64])
        call(["run", first, "--ticks", 9, "--out", middle])
        call(["resume", middle, "--ticks", 55, "--out", final])
        assert call(["replay", final])["exact_replay"]
        initial, terminal = load(first), load(final)
        result = verify(initial, terminal)
        assert canonical(verify(initial, terminal)) == canonical(result)
        db = directory / (mode + ".sqlite")
        idx = adapter(); idx.build(terminal, db); idx.verify(terminal, db)
        actors = idx.page(db, actor=1001, limit=1000)
        assert all("Renewal" not in r["record"]["kind"] for r in actors["rows"])
        results.append({"mode": mode, "produced": result["ecology"]["produced"], "records": result["records"], "world": idx.world_key(terminal)})
        write_new(directory / (mode + "-analysis.json"), result)
        print(mode, "preflight PASS", results[-1]["produced"], flush=True)
    assert len({r["world"] for r in results}) == 6, "environment notebook keys collide"
    write_new(directory / "receipt.json", {"scope": "six development fixtures at64 ticks; not main campaign", "runtime": runtime(), "results": results})


if __name__ == "__main__":
    import sys
    run(Path(sys.argv[1]))
