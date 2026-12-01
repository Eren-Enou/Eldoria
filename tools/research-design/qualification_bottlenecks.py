"""Post hoc, read-only diagnostics of the completed Fixed qualification archive.

No simulation, Cargo invocation, treatment, catalog edits or acceptance changes.
The optional JSON output is exclusive-create. All input evidence hashes are checked.
"""
import argparse
import collections
import gzip
import hashlib
import json
from pathlib import Path

import material_experience_feasibility as local
import qualification_custody as custody


def digest(data):
    return hashlib.sha256(data).hexdigest()


def diagnose(trial):
    body = trial["body"]
    timeline = [(m["tick"], 0, m["id"], m)
                for m in body["material"]["memories"]
                if m["kind"] in ("Taken", "Insufficient")]
    timeline += [(c["input"]["legacy"]["now"], 1, (bi, ci), c)
                 for bi, b in enumerate(body["history"]["boundaries"])
                 for ci, c in enumerate(b["choices"])]
    cells = [[] for _ in range(4)]
    counts, gaps, competitors = (collections.Counter() for _ in range(3))
    nearest = None
    nearest_losing = None
    sites = []
    for now, kind, ref, row in sorted(timeline, key=lambda e: (e[0], e[1], e[2])):
        owner = row["owner"] if kind == 0 else row["input"]["legacy"]["own"]["id"]
        cells[owner] = local.retain(cells[owner], now)
        if kind == 0:
            cells[owner], _ = local.signal(cells[owner], owner, now, row["kind"] == "Taken")
            continue
        counts["choices"] += 1
        inp, terms = row["input"], row["candidates"]
        assert [t["action"] for t in terms] == local.ACTIONS
        assert local.eligible(inp) == terms[4]["eligible"]
        if not terms[4]["eligible"]:
            continue
        counts["eligible"] += 1
        if not cells[owner]:
            counts["eligible_without_live_feedback"] += 1
            continue
        assert all(c["success"] for c in cells[owner])
        counts["eligible_with_success_feedback"] += 1
        p = terms[4]["final_score"]
        other = max(terms[:4], key=lambda t: t["final_score"])
        gap = p - other["final_score"]
        gaps[gap] += 1
        competitors[other["action"]] += 1
        bucket = "already_ahead" if gap > 0 else "flip_band" if gap >= -9 else "too_far_behind"
        counts[bucket] += 1
        distance = 0 if -9 <= gap <= 0 else -9 - gap if gap < -9 else gap
        witness = {"boundary": ref[0], "choice": ref[1], "owner": owner, "tick": now,
                   "P": p, "Q": other["final_score"], "gap": gap,
                   "competitor": other["action"], "selected": row["selected"],
                   "hunger": inp["legacy"]["own"]["hunger"],
                   "live_success_ages": [now - c["received"] for c in cells[owner]],
                   "distance_from_flip_band": distance}
        if nearest is None or (distance, ref) < (nearest["distance_from_flip_band"], (nearest["boundary"], nearest["choice"])):
            nearest = witness
        if gap <= 0 and (nearest_losing is None or (distance, ref) < (nearest_losing["distance_from_flip_band"], (nearest_losing["boundary"], nearest_losing["choice"]))):
            nearest_losing = witness
        if bucket == "flip_band":
            assert row["selected"] != "Prepare" and p + 10 > other["final_score"]
            sites.append(witness)
    assert counts["eligible"] == counts["eligible_without_live_feedback"] + counts["eligible_with_success_feedback"]
    assert counts["eligible_with_success_feedback"] == sum(gaps.values())
    return {"counts": dict(sorted(counts.items())),
            "success_gap_histogram": {str(k): v for k, v in sorted(gaps.items())},
            "success_competitors": dict(sorted(competitors.items())),
            "nearest_observed_site": nearest,
            "nearest_nonwinning_site": nearest_losing, "sites": sites}


def audit():
    doc = custody.ROOT / custody.DOC
    freeze = json.loads((doc / "runtime-freeze.json").read_bytes())
    assert freeze == custody.snapshot(), "frozen qualification source drift"
    manifest = json.loads((doc / "evidence-manifest.json").read_bytes())
    for name, entry in manifest["files"].items():
        data = (doc / "evidence" / name).read_bytes()
        assert len(data) == entry["bytes"] and digest(data) == entry["sha256"], name
    statuses = json.loads((doc / "evidence/statuses.json").read_bytes())
    assert len(statuses) == len({r["candidate"] for r in statuses}) == 432
    worlds, groups = {}, {}
    for status in statuses:
        if not status["native_executed"]:
            continue
        cid = status["candidate"]
        raw = gzip.decompress((doc / "evidence" / (cid + ".jsonl.gz")).read_bytes())
        assert digest(raw) == status["raw_sha256"]
        trial = json.loads(raw)
        assert trial["mode"] == "Fixed" and trial["source"] == freeze["source_id"]
        result = diagnose(trial)
        accepted = json.loads((doc / "evidence" / (cid + "-analysis.json")).read_bytes())
        for key in ("choices", "eligible", "eligible_with_success_feedback"):
            assert result["counts"].get(key, 0) == accepted["counts"].get(key, 0)
        assert [(s["boundary"], s["choice"]) for s in result["sites"]] == [(s["boundary"], s["choice"]) for s in accepted["qualifying_sites"]]
        world = trial["candidate"]["config"]["world"]
        group = world["case"] + "/" + world["order"]
        result["stratum"] = group
        worlds[cid] = result
        g = groups.setdefault(group, {"worlds": 0, "counts": collections.Counter(),
                                      "success_gap_histogram": collections.Counter(),
                                      "success_competitors": collections.Counter()})
        g["worlds"] += 1
        for key in ("counts", "success_gap_histogram", "success_competitors"):
            g[key].update(result[key])
    assert len(worlds) == 144 and len(groups) == 6
    for g in groups.values():
        for key in ("counts", "success_gap_histogram", "success_competitors"):
            g[key] = dict(sorted(g[key].items()))
    return {"schema": "qualification-posthoc-bottlenecks/v1",
            "scope": "post hoc descriptive diagnostics; no new native worlds or acceptance amendment",
            "source": freeze["source_id"],
            "input_manifest_sha256": digest((doc / "evidence-manifest.json").read_bytes()),
            "diagnostic_script_lf_sha256": digest(Path(__file__).read_bytes().replace(b"\r\n", b"\n")),
            "strata": groups, "worlds": worlds}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = audit()
    if args.output:
        with args.output.open("x", encoding="utf-8", newline="\n") as stream:
            json.dump(result, stream, indent=2)
            stream.write("\n")
    print(json.dumps(result["strata"], indent=2))
