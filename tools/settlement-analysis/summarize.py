"""Evidence-linked life/network/window summaries; no narrative or motive inference."""
import collections
import gzip
import json
from pathlib import Path

from analysis import load_gzip, variant
from campaign import write_new, source, sha


def summarize(evidence, analyses):
    output = {}
    receipt = json.loads((analyses / "receipt.json").read_bytes())
    for world in receipt["worlds"]:
        cid = world["id"]
        analysis = json.loads(gzip.decompress((analyses / (cid + "-analysis.json.gz")).read_bytes()))
        records = load_gzip(evidence / (cid + "-final.json.gz"))["payload"]["state"]["history"]
        people = {i: {"counts": collections.Counter(), "first": {}, "last": {}, "hunger_area": a["hunger_area"], "busy_ticks": a["busy_ticks"], "high_hunger_first64": a["high_hunger_first64"], "initial": a["initial"], "terminal": a["terminal"], "evictions": len(a["memory_evictions"])} for i, a in analysis["individuals"].items()}
        network = {(a, b): {"from": int(a), "to": int(b), "delivered": [], "food_given": [], "joint_work": []} for a in people for b in people if a != b}
        jobs = {}
        def add(actor, category, record):
            p = people[str(actor)]
            p["counts"][category] += 1
            anchor = {"record": record["id"], "tick": record["tick"]}
            p["first"].setdefault(category, anchor)
            p["last"][category] = anchor
        for record in records:
            kind, v = variant(record["kind"])
            actor = record["actor"]
            if kind == "Started":
                jobs[v["commitment"]["id"]] = v["commitment"]
            elif kind == "Decision":
                add(actor, "selected:" + variant(v["choice"]["selected"])[0], record)
            elif kind in ("Rejected", "Refused"):
                add(actor, kind + ":" + v["reason"], record)
            elif kind == "Finished":
                j = jobs[v["commitment"]]
                work, fields = variant(j["work"])
                for actor in j["participants"]:
                    add(actor, v["outcome"], record)
                anchor = {"record": record["id"], "tick": record["tick"], "cause": record["cause"]}
                if work == "Send":
                    network[str(j["participants"][0]), str(fields["to"])]["delivered"].append({**anchor, "kind": fields["kind"]})
                elif v["outcome"] == "shared_food":
                    network[str(fields["donor"]), str(fields["receiver"])]["food_given"].append(anchor)
                    add(fields["donor"], "food_given", record); add(fields["receiver"], "food_received", record)
                elif v["outcome"] == "gathered_together":
                    a, b = j["participants"]
                    network[str(a), str(b)]["joint_work"].append(anchor)
                    network[str(b), str(a)]["joint_work"].append(anchor)
        for p in people.values():
            p["counts"] = dict(sorted(p["counts"].items()))
        counts = collections.Counter()
        for w in analysis["windows"]:
            counts.update(w["counts"])
        phases = {}
        horizon = world["config"]["horizon"]
        # Event times assign exact thirds, independently of window boundaries.
        for r in records:
            phase = min(2, r["tick"] * 3 // (horizon + 1))
            name = ["early", "middle", "late"][phase]
            c = phases.setdefault(name, collections.Counter())
            kind, value = variant(r["kind"])
            c[kind] += 1
            if kind == "Finished":
                c[value["outcome"]] += 1
        output[cid] = {"config": world["config"], "first": analysis["first"], "world_counts": dict(sorted(counts.items())),
                       "individuals": people, "directed_network": list(network.values()),
                       "thirds": {k: dict(sorted(v.items())) for k, v in phases.items()},
                       "meaning": "descriptive counts and recorded mechanisms; no emotions, communities or counterfactual welfare inferred"}
    return {"schema": "settlement-v2-life-network-summary/v1", "runtime": source()["runtime"],
            "analysis_receipt_sha256": sha((analyses / "receipt.json").read_bytes()), "worlds": output}


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("evidence", type=Path); p.add_argument("analysis", type=Path); p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    write_new(a.output, summarize(a.evidence, a.analysis))
