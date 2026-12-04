"""Read-only closure of source, matrix, archive/index custody and prior prefixes."""
import gzip
import json
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run


def verify():
    frozen = run.r1_guard(); folder = run.DOC/"campaign-r1"
    receipt = json.loads((folder/"receipt.json").read_bytes())
    matrix = json.loads((run.DOC/"matrix.json").read_bytes())
    assert receipt["source"] == frozen and receipt["operational_r1"] == run.snapshot()
    assert len(receipt["worlds"]) == 36 and receipt["finite_gate"] == receipt["legacy_replay_references"] == 6
    assert not (folder/"FAILED.json").exists()
    completed_prior = 0; matched_prior = 0; archives = 0
    for w in receipt["worlds"]:
        cid = w["config"]["id"]
        assert w["config"] == next(r for r in matrix["worlds"] if r["id"] == cid)
        assert w == json.loads((folder/(cid+"-receipt.json")).read_bytes())
        assert all(w[k] for k in ["exact_fresh_replay", "exact_resume", "independent_middle_final", "independent_repeat", "process_isolated"])
        assert len(w["calls"]) == 4 and all(c["exit"] == 0 for c in w["calls"])
        for entry in w["archives"].values():
            data = (folder/entry["file"]).read_bytes(); raw = gzip.decompress(data)
            assert len(data) == entry["gzip_bytes"] and run.sha(data) == entry["gzip_sha256"]
            assert len(raw) == entry["raw_bytes"] and run.sha(raw) == entry["raw_sha256"]
            old = run.DOC/"campaign"/entry["file"]
            if old.exists():
                assert run.sha(gzip.decompress(old.read_bytes())) == entry["raw_sha256"]
                matched_prior += 1
            archives += 1
        prior_receipt = run.DOC/"campaign"/(cid+"-receipt.json")
        if prior_receipt.exists():
            prior = json.loads(prior_receipt.read_bytes())
            assert prior["analysis_raw_sha256"] == w["analysis_raw_sha256"]
            completed_prior += 1
        data = (folder/(cid+"-analysis.json.gz")).read_bytes()
        assert run.sha(data) == w["analysis_gzip_sha256"] and run.sha(gzip.decompress(data)) == w["analysis_raw_sha256"]
        db = run.ROOT/"target/settlement-v3/campaign-r1/indices"/(cid+".sqlite")
        assert db.stat().st_size == w["index_bytes"] and run.sha(db.read_bytes()) == w["index_sha256"]
    assert archives == 108 and completed_prior == 30 and matched_prior == 92
    paths = ["src", "examples", "experiments", "prototypes", "products/settlement", "products/settlement-observer", "tools/settlement-analysis", "Cargo.toml", "Cargo.lock", "AGENTS.md"]
    assert not subprocess.check_output(["git", "diff", matrix["baseline"], "--", *paths], cwd=run.ROOT), "protected/original drift"
    for ref in matrix["original_references"]:
        for entry in ref["checkpoints"].values():
            data = (run.ROOT/entry["file"]).read_bytes()
            assert run.sha(data) == entry["gzip_sha256"] and run.sha(gzip.decompress(data)) == entry["raw_sha256"]
    historical = json.loads((run.ROOT/"target/storage-cleanup/audit-final.json").read_bytes())["preserved"]
    prefixes = ("target/workbench-runs/", "target/recovery-validation/", "target/persistent-C1-process-", "target/material-process-", "target/persistent-world-validation/", "target/persistent-C1-cli-demo-", "target/observer-notebook-smoke/", "target/observer-ui-smoke/", "target/settlement-acceptance-", "target/settlement-probe-")
    preserved = 0
    for name, meta in historical.items():
        if name.startswith(prefixes) or name.endswith(".cbor") or name.endswith("/journal.jsonl") or "/notebooks/" in name:
            s = (run.ROOT/name).stat()
            assert [s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns, s.st_nlink] == meta["identity"], name
            preserved += 1
    assert preserved >= 13680
    return {"schema": "settlement-v3-delivery-custody/v1", "source": frozen, "accepted_worlds": 36,
            "raw_gzip_checkpoint_hashes": archives, "analysis_hashes": 36, "index_hashes": 36,
            "original_reference_checkpoint_hashes": 18, "invalid_prior_complete_worlds_exact": completed_prior,
            "invalid_prior_checkpoint_prefixes_exact": matched_prior, "old_world_notebook_metadata_unchanged": preserved,
            "protected_original_git_diff_empty": True, "budgets": run.budget(), "no_cleanup": True}


if __name__ == "__main__":
    result = verify(); run.write_new(run.DOC/"delivery-custody.json", result)
    print(json.dumps({k:v for k,v in result.items() if k != "source"}, indent=2))
