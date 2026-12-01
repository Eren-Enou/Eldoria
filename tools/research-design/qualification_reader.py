"""Independent Fixed-body reconstruction and observer-only027 opportunity audit."""
import collections
import hashlib
import json
from pathlib import Path
import sys

import material_experience_feasibility as local
import qualification_custody as custody
sys.path.insert(0, str(custody.ROOT / "examples/support"))
import review026_c1
import review025_findings

def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode()

def catalog():
    value = json.loads((custody.ROOT / custody.CATALOG).read_bytes())
    assert value == local.proposed_catalog(), "published candidate catalog drift"
    return {r["id"]: r for r in value["rows"]}

def inspect_body(body, candidate_id):
    # Entire inherited physical/cognitive/consent/selection reconstruction. This
    # independent Python implementation does not import native simulation code.
    metrics = review026_c1.complete_reader("ProjectedNeed")(body)
    extensions = review026_c1.response_context(body)
    physical = review025_findings.physical(body)
    states = [[] for _ in range(4)]
    failed = set()
    counts = collections.Counter()
    sites = []
    timeline = []
    decisions = []
    for m in body["material"]["memories"]:
        if m["kind"] in ("Taken", "Insufficient"):
            timeline.append((m["tick"], 0, m["id"], m))
    for bi, b in enumerate(body["history"]["boundaries"]):
        for ci, choice in enumerate(b["choices"]):
            timeline.append((choice["input"]["legacy"]["now"], 1, (bi, ci), choice))
    for now, kind, ref, row in sorted(timeline, key=lambda e: (e[0], e[1], e[2])):
        owner = row["owner"] if kind == 0 else row["input"]["legacy"]["own"]["id"]
        states[owner] = [r for r in states[owner] if now < r["cell"]["received"] + 24]
        if kind == 0:
            op = body["material"]["operations"][row["physical"]]
            success = row["kind"] == "Taken"
            assert op["owner"] == owner and op["tick"] == now
            assert op["outcome"] == ("Extracted" if success else "Insufficient")
            if not success:
                assert row["after"]["observation"]["stock"] < 2
                failed.add(owner)
            if len(states[owner]) == 2:
                states[owner].pop(0)
            states[owner].append({"cell": {"owner": owner, "received": now, "success": success},
                                  "memory": ref, "physical": row["physical"]})
            counts[row["kind"]] += 1
            continue
        bi, ci = ref
        inp, terms = row["input"], row["candidates"]
        assert [t["action"] for t in terms] == local.ACTIONS
        p = terms[4]
        assert bool(p["eligible"]) == local.eligible(inp)
        assert row["selected"] == max(terms, key=lambda t: t["final_score"])["action"]
        cells = [r["cell"] for r in states[owner]]
        assert cells == local.retain(cells, now)
        counts["choices"] += 1
        counts["post_own_failure_choices"] += owner in failed
        if owner in failed:
            assert not p["eligible"]
        decisions.append({"boundary": bi, "choice": ci, "before": [], "retained": [],
                          "expected": 50, "adjustment": 0})
        if not p["eligible"]:
            continue
        counts["eligible"] += 1
        o = inp["raw_retained"]["observation"]
        duration = o["extraction_ticks"] + o["preparation_ticks"]
        hunger = inp["legacy"]["own"]["hunger"]
        score = min(100, hunger + 5 * (duration // 4)) - duration
        assert p["final_score"] == score and p["base_score"] == score + duration
        q = max(terms[:4], key=lambda t: t["final_score"])
        gap = score - q["final_score"]
        if cells:
            assert all(c["success"] for c in cells)
            counts["eligible_with_success_feedback"] += 1
        if cells and duration in (6, 12) and -9 <= gap <= 0:
            assert row["selected"] != "Prepare" and score + 10 > q["final_score"]
            sites.append({"candidate": candidate_id, "boundary": bi, "choice": ci,
                          "owner": owner, "tick": now, "duration": duration, "hunger": hunger,
                          "input_sha256": hashlib.sha256(canonical(inp)).hexdigest(),
                          "retained_receipts": states[owner].copy(),
                          "P": score, "Q": q["final_score"], "other_action": q["action"],
                          "gap": gap, "fixed_selected": row["selected"],
                          "hypothetical_prepare": score + 10,
                          "interpretation": "Hypothetical along Fixed history; only earliest site can anchor common prefix"})
    sites.sort(key=lambda r: (r["boundary"], r["choice"]))
    return {"candidate": candidate_id, "counts": dict(sorted(counts.items())),
            "qualifying_sites": sites, "first_site": sites[0] if sites else None,
            "complete_independent_metrics": metrics, "C1_response_extensions": len(extensions),
            "hunger_area": physical["area"], "ordinary_hunger_area": physical["pre"],
            "_expected_fixed_decisions": decisions}

def verify(trial, source):
    assert set(trial) == {"schema", "source", "catalog_sha256", "candidate", "mode", "body", "learning"}
    assert trial["schema"] == "material-experience-qualification/v1"
    assert trial["source"] == source, "source substitution"
    assert trial["mode"] == "Fixed", "new Experience worlds are not authorized"
    assert trial["catalog_sha256"] == custody.file_hash(custody.ROOT / custody.CATALOG)
    row = trial["candidate"]
    assert row == catalog()[row["id"]], "candidate substitution"
    assert row["analytical_qualification"] == "requires_native_fixed_qualification"
    assert trial["body"]["config"] == row["config"]
    learning = trial["learning"]
    assert set(learning) == {"mode", "cells", "receipts", "decisions"}
    assert learning["mode"] == "Fixed" and learning["cells"] == [[], [], [], []] and learning["receipts"] == []
    result = inspect_body(trial["body"], row["id"])
    assert learning["decisions"] == result.pop("_expected_fixed_decisions"), "active or corrupted native learning"
    result["stratum"] = [row["config"]["world"]["case"], row["config"]["world"]["order"]]
    result["qualified"] = bool(result["qualifying_sites"])
    return result

def select(results):
    expected = [r for r in catalog().values() if r["analytical_qualification"] == "requires_native_fixed_qualification"]
    assert len(results) == 144 and set(results) == {r["id"] for r in expected}, "incomplete qualification campaign"
    selected, missing = {}, []
    for case in ("scarcity", "inquiry_conflict"):
        for order in ("Ascending", "Descending", "Rotating"):
            rows = sorted((r for r in results.values() if r["stratum"] == [case, order] and r["qualified"]), key=lambda r: int(r["candidate"][1:]))
            key = case + "/" + order
            if rows:
                selected[key] = rows[0]["first_site"]
            else:
                missing.append(key)
    return {"scope": "Fixed-only qualification; no executed Experience effect", "selected": selected,
            "missing_strata": missing, "recommendation": "GO to propose matrix; treatment still gated" if not missing else "NO-GO; do not expand or retune"}
