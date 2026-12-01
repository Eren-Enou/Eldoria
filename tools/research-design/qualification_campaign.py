"""Prospectively gated compatibility and Fixed-only qualification runner."""
import argparse
import copy
import gzip
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import time

import qualification_custody as c
import qualification_reader as reader
FAILURE_ROOT = None

def sha(data):
    return hashlib.sha256(data).hexdigest()

def write(path, data):
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(data, stream, indent=2)
        stream.write("\n")

def compressed(path, raw):
    with path.open("xb") as stream:
        with gzip.GzipFile(filename="", fileobj=stream, mode="wb", mtime=0) as output:
            output.write(raw)
    assert gzip.decompress(path.read_bytes()) == raw

def preserve_native_failure(command, stdout, stderr, reason):
    assert FAILURE_ROOT is not None
    parent = FAILURE_ROOT / ("native-failure-" + str(time.time_ns()))
    parent.mkdir()
    compressed(parent / "stdout.jsonl.gz", stdout)
    (parent / "stderr.log").write_bytes(stderr)
    write(parent / "failure.json", {"command": command, "reason": reason, "raw_sha256": sha(stdout)})

def prepare_output(path):
    path = path.resolve()
    parent = c.ROOT / "target/material-experience-qualification"
    assert path.is_relative_to(parent) and path != parent and not path.exists()
    assert all(not p.is_symlink() and not p.is_junction() for p in path.parents)
    path.mkdir(parents=True)
    return path

def native(binary, command, config=None):
    started = time.monotonic()
    p = subprocess.run([str(binary), *command], input=reader.canonical(config) if config is not None else None,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=c.ROOT, check=False)
    if p.returncode != 0 or len(p.stdout) > 64 * 1024**2:
        reason = ["native/budget failure", p.returncode, len(p.stdout)]
        preserve_native_failure(command, p.stdout, p.stderr, reason)
        raise AssertionError((command, reason, p.stderr.decode(errors="replace")))
    return p.stdout, {"command": command, "seconds": time.monotonic() - started, "bytes": len(p.stdout),
                      "stderr": p.stderr.decode(errors="replace")}

def compatibility(binary, output):
    counts = {}
    fixed = {}
    calls = []
    for archive, command, expected in [("experiments/027/trials.jsonl.gz", "legacy027", 100),
                                       ("experiments/026/continuation-c1/trials.jsonl.gz", "legacy-c1", 100)]:
        n = 0
        with gzip.open(c.ROOT / archive, "rb") as old:
            for line in old:
                trial = json.loads(line)
                cfg = trial["config"] if command == "legacy027" else trial["trial"]["config"]
                raw, call = native(binary, [command], cfg)
                if raw != line:
                    compressed(output / f"{command}-{n}-MISMATCH.jsonl.gz", raw)
                    raise AssertionError((command, n, "native byte mismatch; actual preserved"))
                calls.append(call)
                with (output / "compatibility-calls.jsonl").open("a", encoding="utf-8") as log:
                    log.write(json.dumps(call) + "\n")
                if command == "legacy027" and cfg["mode"] == "Fixed":
                    fixed[cfg["source025"]] = sha(reader.canonical(trial["body"]))
                if command == "legacy-c1" and cfg["mode"] == "ProjectedNeed":
                    body = copy.deepcopy(trial["trial"]["body"])
                    body["schema"] = "experiment-025-trial/v1"
                    body["history"]["schema"] = "experiment-025-physical-history/v1"
                    assert sha(reader.canonical(body)) == fixed[cfg["source025"]]
                n += 1
                if n % 10 == 0:
                    print(command, n, "exact", flush=True)
        assert n == expected
        counts[command] = n
    write(output / "compatibility.json", {"027_exact": counts["legacy027"], "C1_exact": counts["legacy-c1"],
                                          "Fixed_C1_exact": len(fixed), "source_id": c.snapshot()["source_id"],
                                          "new_candidate_worlds": 0})
    write(output / "compatibility-cost.json", calls)

def qualify(binary, output):
    source = subprocess.check_output([str(binary), "identity"], cwd=c.ROOT, text=True).strip()
    c.check_published(source)
    # Publication is checked locally for every native row; check advertised remote
    # ancestry once before the campaign. No network information enters any actor.
    advertised = c.git("ls-remote", "origin", "refs/heads/main").decode().split()[0]
    subprocess.run(["git", "merge-base", "--is-ancestor", c.check_published(source)["runtime_revision"], advertised], cwd=c.ROOT, check=True)
    statuses, results, costs = [], {}, []
    for row in reader.catalog().values():
        if row["analytical_qualification"] != "requires_native_fixed_qualification":
            statuses.append({"candidate": row["id"], "status": row["analytical_qualification"], "native_executed": False})
            continue
        assert shutil.disk_usage(c.ROOT).free >= 15 * 1024**3, "minimum free space gate"
        assert sum(p.stat().st_size for p in output.rglob("*") if p.is_file()) <= 512 * 1024**2, "retained evidence budget"
        raw, call = native(binary, ["qualify", row["id"]])
        path = output / (row["id"] + ".jsonl.gz")
        # Keep first native bytes before any reader/analysis can fail.
        compressed(path, raw)
        write(output / (row["id"] + "-native-call.json"), call)
        trial = json.loads(raw)
        analysis = reader.verify(trial, source)
        repeated, replay_call = native(binary, ["qualify", row["id"]])
        write(output / (row["id"] + "-replay-call.json"), replay_call)
        if raw != repeated:
            compressed(output / (row["id"] + "-REPLAY-MISMATCH.jsonl.gz"), repeated)
            raise AssertionError((row["id"], "exact replay failure; both preserved"))
        assert reader.verify(json.loads(repeated), source) == analysis
        write(output / (row["id"] + "-analysis.json"), analysis)
        results[row["id"]] = analysis
        statuses.append({"candidate": row["id"], "status": "qualified" if analysis["qualified"] else "no_qualifying_site",
                         "native_executed": True, "raw_sha256": sha(raw), "gzip_sha256": sha(path.read_bytes()),
                         "raw_bytes": len(raw), "exact_replay": True, "independent_verified": True})
        costs.extend([call, replay_call])
        write(output / (row["id"] + "-cost.json"), [call, replay_call])
        print(row["id"], "qualified" if analysis["qualified"] else "null", len(results), flush=True)
    assert len(statuses) == 432 and len(results) == 144
    selection = reader.select(results)
    write(output / "statuses.json", statuses)
    write(output / "selection.json", selection)
    write(output / "receipt.json", {"source": source, "native_fixed": 144, "native_replay": 144,
                                   "analytic_exclusions": 288, "all_statuses": 432,
                                   "independent": 144, "new_experience_worlds": 0,
                                   "selection": selection, "source_unchanged": c.snapshot()["source_id"] == source})
    print(json.dumps(selection, indent=2))

def main():
    global FAILURE_ROOT
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("stage", choices=("compatibility", "qualify"))
    p.add_argument("--binary", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    output = prepare_output(args.output)
    FAILURE_ROOT = output
    try:
        (compatibility if args.stage == "compatibility" else qualify)(args.binary.resolve(strict=True), output)
    except BaseException as error:
        write(output / "FAILED.json", {"stage": args.stage, "error": repr(error), "accepted": False,
                                      "policy": "Preserve prefix; no implicit resume or selection"})
        raise

if __name__ == "__main__":
    main()
