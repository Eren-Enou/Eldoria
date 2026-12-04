"""Supplemental post hoc opportunity/life markers over existing verified histories."""
import argparse
import gzip
import json
from pathlib import Path

from analysis import load_gzip, reconstruct, variant
from campaign import canonical, sha, write_new


def inspect(evidence, analyses):
    result = {}
    for world in json.loads((analyses / "receipt.json").read_bytes())["worlds"]:
        cid = world["id"]
        initial = load_gzip(evidence / (cid + "-initial.json.gz"))
        final = load_gzip(evidence / (cid + "-final.json.gz"))
        samples = []
        analyzed = reconstruct(initial, final, opportunity_samples=samples)
        assert canonical(analyzed) == gzip.decompress((analyses / (cid + "-analysis.json.gz")).read_bytes())
        records = final["payload"]["state"]["history"]
        jobs = {}
        markers = {a["id"]: {"first_meal_gap64": None, "last_meal": 0,
                    "first_completed_trip_without_destination_stock_belief": None,
                    "known_gather_loses": []} for a in initial["payload"]["characters"]}
        for r in records:
            kind, v = variant(r["kind"])
            if kind == "Started":
                jobs[v["commitment"]["id"]] = v["commitment"]
            elif kind == "Finished":
                job = jobs[v["commitment"]]
                owner = job["participants"][0]
                if v["outcome"] == "ate":
                    m = markers[owner]
                    # An end-boundary meal clears the gap at that boundary.
                    if r["tick"] - m["last_meal"] > 64 and m["first_meal_gap64"] is None:
                        m["first_meal_gap64"] = m["last_meal"] + 64
                    m["last_meal"] = r["tick"]
                if v["outcome"] == "arrived":
                    view = records[job["cause"]]["kind"]["Decision"]["view"]
                    _, fields = variant(job["work"])
                    if not any(b["place"] == fields["to"] for b in view["own"]["beliefs"]):
                        key = "first_completed_trip_without_destination_stock_belief"
                        markers[owner][key] = markers[owner][key] or {"record": r["id"], "tick": r["tick"], "decision": job["cause"], "to": fields["to"]}
            elif kind == "Decision":
                candidates = v["choice"]["candidates"]
                if any(c["action"] == "Gather" for c in candidates) and v["choice"]["selected"] != "Gather":
                    markers[r["actor"]]["known_gather_loses"].append({"record": r["id"], "tick": r["tick"], "selected": v["choice"]["selected"]})
        for m in markers.values():
            if final["payload"]["state"]["tick"] - m["last_meal"] >= 64 and m["first_meal_gap64"] is None:
                m["first_meal_gap64"] = m["last_meal"] + 64
        unavailable = next((s["tick"] for s in samples if not s["free_actors_at_positive_gather_site"]), None)
        result[cid] = {"config": world["config"], "runtime": final["runtime"], "first_no_immediate_positive_source_gather_opportunity": unavailable,
                       "first_all_sources_exhausted": analyzed["first"]["source_exhaustion"],
                       "initially_empty_sources": [k for k, p in initial["payload"]["state"]["places"].items() if p["food"] == 0],
                       "first_depletion_by_source": {k: next((s["tick"] for s in samples if s["source_food_by_place"][k] == 0), None) for k, p in initial["payload"]["state"]["places"].items() if p["food"] > 0},
                       "individual_markers": markers, "boundary_samples": samples}
        print(cid, "supplemental opportunities PASS", flush=True)
        del initial, final, records, analyzed, jobs
    return {"schema": "settlement-opportunity-audit/v1", "analysis_receipt_sha256": sha((analyses / "receipt.json").read_bytes()),
            "scope": "post hoc descriptive supplement, no new worlds or changed acceptance matrix",
            "definitions": "Samples are after complete recorded boundaries. Opportunity requires a free actor with legal time/place/inventory and positive actual local source stock. Zero-stock attempts can still be legal; opportunity is not guaranteed completion. No free gatherer can mean everybody already works, not resource scarcity. Objective opportunity does not imply actor knowledge or a selected action. Meal gaps include initialization as last-meal0 and clear on an end-boundary meal. Unknown stock travel means destination absent from captured own beliefs before actual started/completed travel.",
            "worlds": result}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("evidence", type=Path); p.add_argument("analyses", type=Path); p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    with a.output.open("xb") as f:
        # Exclusive reservation first; on failure preserve the truthful prefix.
        value = inspect(a.evidence, a.analyses)
        with gzip.GzipFile(filename="", mode="wb", fileobj=f, mtime=0) as stream:
            stream.write(canonical(value))
