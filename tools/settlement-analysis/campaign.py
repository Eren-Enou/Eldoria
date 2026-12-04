"""Bounded, no-overwrite headless execution of the unchanged settlement CLI."""
import argparse
import ctypes
import gzip
import hashlib
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import time

ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "products/settlement"
BIN = ROOT / "target/settlement/release" / ("eldoria-settlement.exe" if os.name == "nt" else "eldoria-settlement")
SOURCE_PATHS = ["build.rs", "Cargo.toml", "Cargo.lock"] + ["src/" + p + ".rs" for p in ("lib", "model", "policy", "runtime", "storage", "observer", "main")]


def canonical(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def source():
    h = hashlib.sha256()
    bindings = {}
    for name in SOURCE_PATHS:
        data = (PACKAGE / name).read_bytes().replace(b"\r\n", b"\n")
        h.update(name.encode() + b"\0" + struct.pack("<Q", len(data)) + data)
        bindings[name] = sha(data)
    return {"runtime": h.hexdigest(), "bindings_lf": bindings}


def write_new(path, value):
    with Path(path).open("x", encoding="utf-8", newline="\n") as f:
        json.dump(value, f, indent=2)
        f.write("\n")


def budget(path, maximum):
    size = sum(p.stat().st_size for p in path.rglob("*") if p.is_file())
    assert size <= maximum, f"scratch budget exceeded: {size}; evidence retained"
    assert shutil.disk_usage(path).free >= 15 * 1024**3, "free space below15GiB; evidence retained"
    return size


def invoke(args, directory, label):
    # stdout/stderr go to files so a full pipe cannot deadlock the sampler.
    before = time.perf_counter()
    peak = None
    class Counters(ctypes.Structure):
        _fields_ = [("cb", ctypes.c_ulong), ("faults", ctypes.c_ulong)] + [(name, ctypes.c_size_t) for name in ("peak", "working", "paged_peak", "paged", "nonpaged_peak", "nonpaged", "pagefile", "pagefile_peak")]
    with (directory / (label + ".stdout.json")).open("xb") as out, (directory / (label + ".stderr.log")).open("xb") as err:
        p = subprocess.Popen([str(BIN), *map(str, args)], stdout=out, stderr=err, cwd=ROOT)
        while p.poll() is None:
            if os.name == "nt":
                c = Counters()
                c.cb = ctypes.sizeof(c)
                if ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(int(p._handle)), ctypes.byref(c), c.cb):
                    peak = max(peak or 0, c.peak)
            time.sleep(0.005)
    receipt = {"args": list(map(str, args)), "exit": p.returncode, "seconds": time.perf_counter() - before,
               "sampled_peak_working_set_bytes": peak,
               "memory_limit": "Windows process peak sampled while alive; very short process may be missed; includes live state, history, validation and serialization"}
    write_new(directory / (label + ".cost.json"), receipt)
    assert p.returncode == 0, f"native failed: {label}; stderr/prefix preserved"
    return receipt


def checkpoint(path, runtime):
    data = Path(path).read_bytes()
    assert len(data) <= 256 * 1024**2
    value = json.loads(data)
    assert value["schema"] == "eldoria-settlement-checkpoint/v1"
    assert value["rules"] == "eldoria-settlement-rules/v1" and value["runtime"] == runtime
    assert value["checksum"] == sha(canonical([value[k] for k in ("schema", "rules", "runtime", "payload")])), "checkpoint checksum"
    return value, data


def run_world(config, scratch, retained, runtime, maximum):
    directory = scratch / config["id"]
    directory.mkdir()
    initial, middle, final = [directory / (s + ".json") for s in ("initial", "middle", "final")]
    h = config["horizon"]
    split = config["split"]
    calls = [invoke(["init", initial, "--population", config["population"], "--seed", config["seed"], "--horizon", h], directory, "init")]
    calls.append(invoke(["run", initial, "--ticks", split, "--out", middle], directory, "middle"))
    calls.append(invoke(["resume", middle, "--ticks", h - split, "--out", final], directory, "resumed"))
    for label in ("uninterrupted", "repeat"):
        output = directory / (label + ".json")
        calls.append(invoke(["run", initial, "--ticks", h, "--out", output], directory, label))
        assert output.read_bytes() == final.read_bytes(), f"nonexact {config['id']} {label}"
        budget(scratch, maximum)
    v, data = checkpoint(final, runtime)
    first, _ = checkpoint(initial, runtime)
    assert v["payload"]["state"]["config"] == {k: config[k] for k in ("seed", "population", "horizon")}
    assert v["payload"]["state"]["tick"] == h
    saved = {}
    for label, path in (("initial", initial), ("middle", middle), ("final", final)):
        _, raw = checkpoint(path, runtime)
        dest = retained / (config["id"] + "-" + label + ".json.gz")
        with dest.open("xb") as f:
            with gzip.GzipFile(filename="", mode="wb", fileobj=f, mtime=0) as z:
                z.write(raw)
        assert gzip.decompress(dest.read_bytes()) == raw
        saved[label] = {"file": dest.name, "raw_sha256": sha(raw), "gzip_sha256": sha(dest.read_bytes()), "raw_bytes": len(raw), "gzip_bytes": dest.stat().st_size}
    s = v["payload"]["state"]
    return {"config": config, "runtime": runtime, "rules": v["rules"], "initial_food": s["initial_food"],
            "initial_characters": first["payload"]["characters"], "terminal_characters": v["payload"]["characters"],
            "terminal_places": s["places"], "consumed": s["consumed"], "records": len(s["history"]),
            "exact_repeat": True, "exact_resume": True, "checkpoints": saved, "calls": calls}


def execute(manifest_path, output, scratch):
    manifest = json.loads(manifest_path.read_bytes())
    frozen = source()
    assert manifest["runtime"] == frozen["runtime"]
    assert len({c["id"] for c in manifest["worlds"]}) == len(manifest["worlds"])
    for c in manifest["worlds"]:
        assert c["population"] in (8, 12) and 8 <= c["horizon"] <= 4096 and c["population"] * c["horizon"] <= 32768
        assert 0 < c["split"] < c["horizon"]
    output.mkdir(); scratch.mkdir()
    write_new(output / "source.json", frozen)
    write_new(output / "manifest.json", manifest)
    results = []
    try:
        for c in manifest["worlds"]:
            budget(scratch, manifest["scratch_budget_bytes"])
            build_bytes = sum(p.stat().st_size for p in BIN.parent.parent.rglob("*") if p.is_file())
            assert build_bytes <= manifest.get("build_budget_bytes", 8 * 1024**3), "stable product build cache exceeds budget; preserved"
            results.append(run_world(c, scratch, output, frozen["runtime"], manifest["scratch_budget_bytes"]))
            write_new(output / (c["id"] + "-receipt.json"), results[-1])
            assert sum(p.stat().st_size for p in output.iterdir() if p.is_file()) <= manifest["retained_budget_bytes"]
            assert source() == frozen
            print(c["id"], "PASS", results[-1]["records"], flush=True)
        write_new(output / "receipt.json", {"schema": "settlement-v2-execution/v1", "manifest_sha256": sha(manifest_path.read_bytes()), "binary_sha256": sha(BIN.read_bytes()), "runtime": frozen["runtime"], "worlds": results, "scratch_bytes": budget(scratch, manifest["scratch_budget_bytes"]), "source_unchanged": source() == frozen})
    except Exception as e:
        write_new(output / "FAILED.json", {"error": repr(e), "completed": len(results), "prefix_preserved": True})
        raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--scratch", type=Path, required=True)
    a = parser.parse_args()
    execute(a.manifest, a.output, a.scratch)
