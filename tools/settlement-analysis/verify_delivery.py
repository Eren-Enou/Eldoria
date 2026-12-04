"""Verify committed V2 evidence/analyses and current unchanged product source.

Read-only except an optional fresh verification receipt. No simulator or GUI.
"""
import argparse
import gzip
import json
from pathlib import Path

from analysis import load_gzip, reconstruct
from campaign import ROOT, canonical, sha, source, write_new


def verify(base):
    frozen = source()
    worlds = 0
    prefixes = 0
    for directory in ("baseline", "campaign"):
        folder = base / directory
        assert json.loads((folder / "source.json").read_bytes()) == frozen
        receipt = json.loads((folder / "receipt.json").read_bytes())
        assert receipt["source_unchanged"] and receipt["runtime"] == frozen["runtime"]
        manifest = json.loads((folder / "manifest.json").read_bytes())
        published = base / ("baseline-manifest.json" if directory == "baseline" else "campaign-manifest.json")
        assert manifest == json.loads(published.read_bytes())
        assert receipt["manifest_sha256"] == sha(published.read_bytes())
        assert len(receipt["worlds"]) == len(manifest["worlds"])
        assert {w["config"]["id"] for w in receipt["worlds"]} == {w["id"] for w in manifest["worlds"]}
        for world in receipt["worlds"]:
            assert world["config"] == next(c for c in manifest["worlds"] if c["id"] == world["config"]["id"])
            assert world["exact_repeat"] and world["exact_resume"]
            for entry in world["checkpoints"].values():
                data = (folder / entry["file"]).read_bytes()
                assert sha(data) == entry["gzip_sha256"] and len(data) == entry["gzip_bytes"]
                raw = gzip.decompress(data)
                assert sha(raw) == entry["raw_sha256"] and len(raw) == entry["raw_bytes"]
                load_gzip(folder / entry["file"])
            del raw, data
            cid = world["config"]["id"]
            first = load_gzip(folder / (cid + "-initial.json.gz"))
            middle = load_gzip(folder / (cid + "-middle.json.gz"))
            reconstruct(first, middle)
            del middle
            final = load_gzip(folder / (cid + "-final.json.gz"))
            result = reconstruct(first, final)
            prefixes += 2
            if directory == "campaign":
                analysis = base / "analysis-v2"
                data = (analysis / (cid + "-analysis.json.gz")).read_bytes()
                accepted = json.loads((analysis / "receipt.json").read_bytes())["files"][cid + "-analysis.json.gz"]
                assert sha(data) == accepted["gzip_sha256"]
                assert canonical(result) == gzip.decompress(data), "analysis no longer reconstructs"
            worlds += 1
            print(cid, "custody/independent recheck PASS", flush=True)
            del first, final, result
    summary = json.loads((base / "life-network-summary.json").read_bytes())
    assert summary["runtime"] == frozen["runtime"]
    assert summary["analysis_receipt_sha256"] == sha((base / "analysis-v2/receipt.json").read_bytes())
    for value in summary["worlds"].values():
        individuals = value["individuals"]
        assert len(individuals) == value["config"]["population"]
        assert sum(a["counts"].get("food_given", 0) for a in individuals.values()) == sum(a["counts"].get("food_received", 0) for a in individuals.values())
        for a in individuals.values():
            c = a["counts"]
            assert a["initial"]["food"] + c.get("gathered", 0) + c.get("gathered_together", 0) + c.get("food_received", 0) - c.get("food_given", 0) - c.get("ate", 0) == a["terminal"]["food"]
    return {"schema": "settlement-v2-custody-verification/v1", "worlds": worlds,
            "independently_reconstructed_middle_and_final_prefixes": prefixes,
            "native_campaign_worlds": len(summary["worlds"]), "source": frozen,
            "raw_gzip_and_independent_analysis": True, "per_actor_resource_summary": True,
            "source_unchanged": source() == frozen}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--evidence", type=Path, default=ROOT / "docs/development/settlement-v2")
    p.add_argument("--output", type=Path)
    a = p.parse_args()
    result = verify(a.evidence)
    if a.output:
        write_new(a.output, result)
