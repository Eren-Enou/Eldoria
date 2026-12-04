"""Six small development worlds; byte identity to prior fixtures, fresh worker each."""
import gzip
import json
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run


def main():
    folder = run.ROOT/"target/settlement-v3/r1-qualification"
    folder.mkdir(); output = folder/"archives"; output.mkdir()
    scratch = folder/"scratch"; scratch.mkdir(); (scratch/"indices").mkdir()
    prior = run.ROOT/"target/settlement-v3/preflight-v3"
    finite = run.load(prior/"Finite-final.json")
    projected = dict(finite["payload"]); projected["state"] = dict(projected["state"])
    del projected["state"]["environment"]
    expected = run.sha(run.canonical(projected))
    rows = []
    for mode in ["Finite", "Renewable", "Limited", "Exhausted", "NoEnergy", "NoWater"]:
        run.child(["fixture", "--id", mode, "--output", output, "--scratch", scratch, "--expected", expected], scratch, mode)
        receipt = json.loads((output/(mode+"-receipt.json")).read_bytes())
        for label, archive in receipt["archives"].items():
            assert archive["raw_sha256"] == run.sha((prior/(mode+"-"+label+".json")).read_bytes())
        assert gzip.decompress((output/(mode+"-analysis.json.gz")).read_bytes()) == run.canonical(json.loads((prior/(mode+"-analysis.json")).read_bytes()))
        rows.append({"mode": mode, "raw_checkpoints_exact": 3, "analysis_exact": True, "worker_exit": 0})
    run.write_new(run.DOC/"r1-qualification.json", {"schema": "settlement-v3-operational-r1-qualification/v1", "fixtures": rows,
                  "original_source_guard": run.guard(), "budgets": run.budget(), "no_main_r1_worlds_yet": True})


if __name__ == "__main__": main()
