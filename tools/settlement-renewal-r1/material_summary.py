"""Post-run descriptive balances/availability from already verified, sealed analyses."""
import gzip
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run


def summarize():
    run.r1_guard()
    folder = run.DOC/"campaign-r1"
    receipt = json.loads((folder/"receipt.json").read_bytes())
    life = json.loads((run.DOC/"life-network.json").read_bytes())
    output = []
    for w in receipt["worlds"]:
        cid = w["config"]["id"]; n = w["config"]["population"]; horizon = w["config"]["horizon"]
        data = gzip.decompress((folder/(cid+"-analysis.json.gz")).read_bytes())
        assert run.sha(data) == w["analysis_raw_sha256"]
        a = json.loads(data); del data
        world = life["worlds"][cid]; counts = world["world_counts"]; b = a["food_balance"]
        extracted = counts.get("gathered", 0) + 2*counts.get("gathered_together", 0)
        assert 11*n+b["produced"]-extracted == b["sources"]
        assert b["initial"]+b["produced"] == b["sources"]+b["owned"]+b["consumed"]
        produced = [e for e in a["ecology"]["events"] if e["phase"] == "Produced"]
        boundaries = a["ecology"]["boundaries"]
        positive = [b["tick"] for b in boundaries if b["source_food"] > 0]
        people = world["individuals"]
        output.append({"id": cid, "extracted_units": extracted, "initial_source_units": 11*n,
            "unharvested_produced_bounds": [max(0, b["produced"]-extracted), min(b["produced"], b["sources"])],
            "first_production": produced[0]["tick"] if produced else None,
            "last_production": produced[-1]["tick"] if produced else None,
            "last_positive_source_end_boundary": max(positive) if positive else None,
            "permanent_source_exhaustion_boundary": max(positive)+1 if positive and max(positive)<horizon else None,
            "late_free_actor_positive_site_samples": sum(bool(b["free_actors_at_positive_gather_site"]) for b in boundaries if b["tick"]>=1536),
            "first_64_tick_absences": a["first"], "directed_relationship_pairs": len(a["directed_relationships"]),
            "per_actor": {i: {"meals": p["counts"].get("ate", 0), "gathered_units": p["counts"].get("gathered", 0)+p["counts"].get("gathered_together", 0),
                "food_given": p["counts"].get("food_given", 0), "food_received": p["counts"].get("food_received", 0),
                "committed_boundary_samples": p["busy_ticks"], "free_boundary_samples": horizon+1-p["busy_ticks"],
                "first_64_high_hunger_boundary": p["high_hunger_first64"], "last_meal": p["last"].get("ate")}
                for i,p in people.items()}})
    return {"schema": "settlement-v3-material-summary/v1", "scope": "post-run descriptive presentation; no new treatment or inferential threshold",
        "definitions": "End-boundary stock omits instantaneous within-boundary production/harvest. Permanent exhaustion means the observed suffix through this finite horizon only. Free boundary samples are not willingness, discovery or guaranteed admissions. Food remains fungible; bounds do not identify particular consumed units.", "worlds": output}


if __name__ == "__main__": run.write_new(run.DOC/"material-summary.json", summarize())
