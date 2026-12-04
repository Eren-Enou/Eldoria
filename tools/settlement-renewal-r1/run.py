"""R1 process-isolated execution of the unchanged, published V3 matrix."""
import argparse
import gzip
import json
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/settlement-renewal"))
from support import canonical, sha, load, write_new
from run_campaign import guard, invoke, archive, DOC
from reader import verify
from index_adapter import adapter

HERE = Path(__file__).resolve().parent
FREEZE = DOC / "r1-freeze.json"


def snapshot():
    paths = [HERE / "run.py", HERE / "qualify.py", DOC / "operational-r1.md", DOC / "runtime-freeze.json", DOC / "matrix.json"]
    return {"schema": "settlement-v3-operational-r1/v1", "bindings_lf": {
        p.relative_to(ROOT).as_posix(): sha(p.read_bytes().replace(b"\r\n", b"\n")) for p in paths}}


def r1_guard():
    frozen = guard()
    assert json.loads(FREEZE.read_bytes()) == snapshot(), "R1 source drift"
    assert subprocess.check_output(["git", "show", "HEAD:" + FREEZE.relative_to(ROOT).as_posix()], cwd=ROOT).replace(b"\r\n", b"\n") == FREEZE.read_bytes().replace(b"\r\n", b"\n")
    return frozen


def budget():
    def size(path):
        return sum(p.stat().st_size for p in path.rglob("*") if p.is_file())
    values = {"scratch_bytes": size(ROOT / "target/settlement-v3"),
              "retained_bytes": size(DOC), "build_bytes": size(ROOT / "target/settlement")}
    assert values["scratch_bytes"] <= 8*1024**3 and values["retained_bytes"] <= 1024**3 and values["build_bytes"] <= 8*1024**3, values
    assert shutil.disk_usage(ROOT).free >= 20*1024**3
    return values


def reference(ref, folder):
    folder.mkdir()
    raw = gzip.decompress((ROOT/ref["checkpoints"]["final"]["file"]).read_bytes())
    assert sha(raw) == ref["checkpoints"]["final"]["raw_sha256"]
    invoke(["legacy-replay", "-"], folder, "replay", data=raw)
    old = json.loads(raw)
    write_new(folder/"reference.json", {"payload_sha256": sha(canonical(old["payload"])), "original_raw_sha256": sha(raw)})


def world(row, output, scratch, expected, qualification=False):
    frozen = guard() if qualification else r1_guard()
    folder = scratch/row["id"]
    folder.mkdir()
    files = {label: folder/(label+".json") for label in ["initial", "middle", "final"]}
    calls = []; archives = {}
    commands = [
        ("initial", ["init", files["initial"], "--environment", row["environment"], "--population", row["population"], "--seed", row["seed"], "--horizon", row["horizon"]]),
        ("middle", ["run", files["initial"], "--ticks", row["split"], "--out", files["middle"]]),
        ("final", ["resume", files["middle"], "--ticks", row["horizon"]-row["split"], "--out", files["final"]])]
    for label, args in commands:
        calls.append(invoke(args, folder, label))
        archives[label] = archive(files[label], output, row["id"]+"-"+label+".json.gz")
    calls.append(invoke(["replay", files["final"]], folder, "exact-fresh-replay"))
    first = load(files["initial"])
    verify(first, load(files["middle"]))
    final = load(files["final"])
    assert final["payload"]["state"]["environment"]["mode"] == row["environment"]
    result = verify(first, final)
    raw_analysis = canonical(result)
    assert canonical(verify(first, final)) == raw_analysis
    if row["environment"] in ["Finite", "Exhausted", "NoEnergy", "NoWater"]:
        projected = dict(final["payload"])
        projected["state"] = dict(projected["state"])
        del projected["state"]["environment"]
        assert sha(canonical(projected)) == expected, "nonproducing history/state drift"
        del projected
    data_path = output/(row["id"]+"-analysis.json.gz")
    with data_path.open("xb") as f:
        with gzip.GzipFile(filename="", fileobj=f, mode="wb", mtime=0) as z:
            z.write(raw_analysis)
    idx = adapter(); db = scratch/"indices"/(row["id"]+".sqlite")
    idx.build(final, db); indexed = idx.verify(final, db)
    page = idx.page(db, actor=1001, limit=1000)
    assert all("Renewal" not in r["record"]["kind"] for r in page["rows"])
    receipt = {"config": row, "runtime": frozen["runtime"], "archives": archives,
               "analysis_raw_sha256": sha(raw_analysis), "analysis_gzip_sha256": sha(data_path.read_bytes()),
               "exact_fresh_replay": True, "exact_resume": True, "independent_middle_final": True,
               "independent_repeat": True, "index": indexed, "index_bytes": db.stat().st_size,
               "index_sha256": sha(db.read_bytes()), "calls": calls, "process_isolated": True}
    write_new(output/(row["id"]+"-receipt.json"), receipt)
    print(row["id"], "PASS produced", result["ecology"]["produced"], flush=True)


def child(args, folder, label):
    with (folder/(label+"-worker.stdout.log")).open("xb") as out, (folder/(label+"-worker.stderr.log")).open("xb") as err:
        p = subprocess.run([sys.executable, "-B", str(HERE/"run.py"), *map(str, args)], stdout=out, stderr=err)
    assert p.returncode == 0, (label, p.returncode, "worker logs preserved; no resume")
    print((folder/(label+"-worker.stdout.log")).read_text(encoding="utf-8").strip(), flush=True)


def main(output, scratch):
    frozen = r1_guard(); matrix = json.loads((DOC/"matrix.json").read_bytes())
    assert len(matrix["worlds"]) == 36 and len({r["id"] for r in matrix["worlds"]}) == 36
    budget(); output.mkdir(); scratch.mkdir(); (scratch/"indices").mkdir()
    receipts = []; controls = 0; expected = {}
    write_new(output/"registration.json", {"runtime": frozen["runtime"], "freeze_sha256": sha((DOC/"runtime-freeze.json").read_bytes()),
              "r1_freeze_sha256": sha(FREEZE.read_bytes()), "matrix_sha256": sha((DOC/"matrix.json").read_bytes()),
              "source_revision": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()})
    try:
        for i, ref in enumerate(matrix["original_references"]):
            child(["reference", "--index", i, "--scratch", scratch], scratch, "legacy-"+ref["id"])
            expected[(ref["config"]["population"], ref["config"]["seed"])] = json.loads((scratch/("legacy-"+ref["id"])/"reference.json").read_bytes())["payload_sha256"]
        for row in sorted(matrix["worlds"], key=lambda r: 0 if r["environment"] == "Finite" else 1):
            r1_guard(); budget()
            if row["environment"] != "Finite": assert controls == 6
            child(["world", "--id", row["id"], "--output", output, "--scratch", scratch,
                   "--expected", expected[(row["population"], row["seed"])]], scratch, row["id"])
            receipts.append(json.loads((output/(row["id"]+"-receipt.json")).read_bytes()))
            if row["environment"] == "Finite": controls += 1
            budget()
        assert len(receipts) == 36 and controls == 6 and r1_guard() == frozen
        write_new(output/"receipt.json", {"schema": "settlement-v3-campaign/v1", "source": frozen,
                  "operational_r1": snapshot(), "legacy_replay_references": 6, "finite_gate": 6,
                  "worlds": receipts, "budgets": budget(), "source_unchanged": True})
    except Exception as e:
        write_new(output/"FAILED.json", {"error": repr(e), "completed": len(receipts), "all_prefixes_preserved": True, "implicit_resume": False})
        raise


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation", choices=["campaign", "world", "reference", "snapshot", "fixture"])
    p.add_argument("--output", type=Path); p.add_argument("--scratch", type=Path)
    p.add_argument("--index", type=int); p.add_argument("--id"); p.add_argument("--expected")
    a = p.parse_args()
    if a.operation == "snapshot": print(json.dumps(snapshot(), indent=2))
    elif a.operation == "campaign": main(a.output.resolve(), a.scratch.resolve())
    elif a.operation == "reference":
        r1_guard(); r = json.loads((DOC/"matrix.json").read_bytes())["original_references"][a.index]
        reference(r, a.scratch/("legacy-"+r["id"]))
    elif a.operation == "fixture":
        assert a.id in ["Finite", "Renewable", "Limited", "Exhausted", "NoEnergy", "NoWater"]
        old = load(ROOT/"target/settlement-v3/preflight-v3"/(a.id+"-initial.json"))
        cfg = old["payload"]["state"]["config"]
        row = {"id": a.id, "population": cfg["population"], "seed": cfg["seed"], "horizon": 64, "split": 9, "environment": a.id}
        assert cfg["horizon"] == 64
        world(row, a.output, a.scratch, a.expected, qualification=True)
    else:
        r = next(r for r in json.loads((DOC/"matrix.json").read_bytes())["worlds"] if r["id"] == a.id)
        world(r, a.output, a.scratch, a.expected)
