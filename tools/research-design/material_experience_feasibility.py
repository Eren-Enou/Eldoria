"""Read frozen027 only; arithmetic diagnostics and proposed configurations, no simulator.

This program cannot execute a world, change a policy or register a new experiment.
Outputs are optional, exclusive-create design artifacts. No Cargo process is spawned.
"""

import argparse
import collections
import copy
import gzip
import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
ACTIONS = ["Wait", "Consume", "Invite", "Acquire", "Prepare"]
SOURCE_FILES = [
    "experiments/027/specification.md", "experiments/027/results.md",
    "experiments/027/source-freeze.json", "experiments/027/archive-manifest.json",
    "experiments/027/null-mechanism.json", "experiments/027/registered-matrix.json",
    "prototypes/material-experience/src/experience.rs",
    "prototypes/material-experience/generate_host.py",
    "prototypes/material-preparation/src/model.rs",
    "prototypes/material-preparation/src/coordinator.rs",
    "prototypes/delayed-work-valuation/src/model.rs",
    "prototypes/delayed-work-valuation-c1/generate_host.py",
    "prototypes/continuous-world/src/model.rs",
]


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def retain(cells, now):
    assert len(cells) <= 2
    assert all(set(c) == {"owner", "received", "success"} and c["received"] <= now for c in cells)
    return [copy.deepcopy(c) for c in cells if now < c["received"] + 24]


def signal(cells, owner, tick, success):
    assert 0 <= owner < 4 and type(success) is bool
    assert all(c["owner"] == owner for c in cells)
    live = retain(cells, tick)
    evicted = live.pop(0) if len(live) == 2 else None
    live.append({"owner": owner, "received": tick, "success": success})
    return live, evicted


def adjustment(cells):
    expected = 50 if not cells else 100 * sum(c["success"] for c in cells) // len(cells)
    # All possible cap2 values are 0/50/100, so truncation is exact here.
    return (expected - 50) // 5


def eligible(inp):
    own = inp["legacy"]["own"]
    now, end = inp["legacy"]["now"], inp["legacy"]["end"]
    raw = inp["raw_retained"]
    assert raw is None or inp["retained"] is None
    if raw is None:
        return False
    o = raw["observation"]
    duration = o["extraction_ticks"] + o["preparation_ticks"]
    return (own["food"] == 0 and own["hunger"] > 0
            and any(p["id"] == own["id"] and p["available"] for p in inp["legacy"]["people"])
            and raw["owner"] == own["id"] and o["id"] == 0 and o["observed_at"] <= now
            and max(0, o["stock"] - raw["own_takes"]) >= 2 and o["accessible"]
            and o["extraction_ticks"] > 0 and o["preparation_ticks"] > 0
            and (o["input_units"], o["edible_units"], o["waste_units"]) == (2, 1, 1)
            and 0 < duration <= 33 and now + duration <= end)


def normalized_body(body):
    result = copy.deepcopy(body)
    selections = [c["candidates"] for b in result["history"]["boundaries"] for c in b["choices"]]
    selections += [v["selection"]["terms"] for v in result["valuations"]]
    for terms in selections:
        assert [t["action"] for t in terms] == ACTIONS
        for field in ("base_score", "final_score"):
            del terms[4][field]
    return result


def audit_world(trial):
    assert trial["config"]["mode"] == "Experience"
    body = trial["body"]
    counts = collections.Counter()
    gaps = collections.Counter()
    stocks = collections.Counter()
    witnesses = {}
    timeline = []
    raw = trial["config"]["world"]["preparation"]["raw_initial"]
    for operation in body["material"]["operations"]:
        assert operation["raw_before"] == raw
        if operation["outcome"] == "Extracted":
            assert raw >= 2 and operation["raw_after"] == raw - 2
        else:
            assert operation["raw_after"] == raw
        assert 0 <= operation["raw_after"] <= raw
        raw = operation["raw_after"]
    assert raw == body["material"]["final_raw"]
    for memory in body["material"]["memories"]:
        if memory["kind"] in ("Taken", "Insufficient"):
            operation = body["material"]["operations"][memory["physical"]]
            assert operation["owner"] == memory["owner"] and operation["tick"] == memory["tick"]
            success = memory["kind"] == "Taken"
            assert operation["outcome"] == ("Extracted" if success else "Insufficient")
            if not success:
                assert operation["raw_after"] < 2
                assert memory["after"]["observation"]["stock"] == operation["raw_after"]
                stocks[operation["raw_after"]] += 1
            timeline.append((memory["tick"], 0, memory["id"], memory))
    for bi, boundary in enumerate(body["history"]["boundaries"]):
        for ci, choice in enumerate(boundary["choices"]):
            timeline.append((choice["input"]["legacy"]["now"], 1, (bi, ci), choice))
    cells = [[] for _ in range(4)]
    failed = set()
    receipts = []
    decisions = []
    for now, kind, ref, row in sorted(timeline, key=lambda x: (x[0], x[1], x[2])):
        owner = row["owner"] if kind == 0 else row["input"]["legacy"]["own"]["id"]
        before = copy.deepcopy(cells[owner])
        live = retain(before, now)
        counts["access_expirations"] += len(before) - len(live)
        if kind == 0:
            success = row["kind"] == "Taken"
            prior = adjustment(live)
            live, evicted = signal(live, owner, now, success)
            if not success:
                failed.add(owner)
            counts["Taken" if success else "Insufficient"] += 1
            counts["capacity_evictions"] += evicted is not None
            counts["expectation_changes"] += prior != adjustment(live)
            receipts.append({"memory": ref, "signal": live[-1], "before": before,
                             "after": copy.deepcopy(live), "evicted": evicted})
        else:
            terms = row["candidates"]
            assert [t["action"] for t in terms] == ACTIONS
            assert bool(terms[4]["eligible"]) == eligible(row["input"])
            available = terms[4]["eligible"]
            counts["choices"] += 1
            counts["choices_after_own_failure"] += owner in failed
            counts["eligible_after_own_failure"] += owner in failed and available
            if owner in failed:
                assert not available, "A post-failure eligible decision contradicts the structural premise"
            delta = adjustment(live) if available else 0
            expectation = 50 if not live else 100 * sum(c["success"] for c in live) // len(live)
            decisions.append({"boundary": ref[0], "choice": ref[1], "before": before,
                              "retained": copy.deepcopy(live), "expected": expectation, "adjustment": delta})
            if available:
                counts["eligible"] += 1
                counts["eligible_with_feedback"] += bool(live)
                counts["eligible_with_failure_cell"] += any(not c["success"] for c in live)
                inp = row["input"]
                o = inp["raw_retained"]["observation"]
                duration = o["extraction_ticks"] + o["preparation_ticks"]
                hunger = inp["legacy"]["own"]["hunger"]
                fixed = min(100, hunger + 5 * (duration // 4)) - duration
                assert terms[4]["final_score"] == fixed + delta
                other = max(terms[:4], key=lambda t: t["final_score"])
                gap = fixed - other["final_score"]
                gaps[("retained" if live else "empty", gap)] += 1
                counts["margin_in_positive_flip_band"] += -9 <= gap <= 0
                assert not live or all(c["success"] for c in live)
                if live:
                    assert trial["config"]["world"]["preparation"]["raw_initial"] >= 4
                    assert o["preparation_ticks"] < 24
                    counts["changed_scores"] += delta != 0
                    counts["already_winning"] += fixed > other["final_score"]
                    counts["still_losing"] += fixed <= other["final_score"]
                    witness = {"source025": trial["config"]["source025"], "boundary": ref[0],
                               "choice": ref[1], "owner": owner, "tick": now, "hunger": hunger,
                               "duration": duration, "fixed_prepare": fixed,
                               "other_action": other["action"], "other_score": other["final_score"],
                               "gap": gap, "cells": copy.deepcopy(live)}
                    witnesses.setdefault("still_losing" if gap <= 0 else "already_winning", witness)
            elif live and row["input"]["raw_retained"] is None:
                counts["feedback_without_raw_knowledge"] += 1
            assert row["selected"] == max(terms, key=lambda t: t["final_score"])["action"]
        cells[owner] = live
    end = body["history"]["end"]
    final = [retain(c, end) for c in cells]
    counts["terminal_expirations"] += sum(map(len, cells)) - sum(map(len, final))
    assert receipts == trial["learning"]["receipts"]
    assert decisions == trial["learning"]["decisions"]
    assert final == trial["learning"]["cells"]
    return counts, gaps, stocks, witnesses


def proposed_catalog(root=ROOT):
    original = json.loads((root / "experiments/027/registered-matrix.json").read_bytes())
    rows = []
    patterns = [("all0", [0, 0, 0, 0]), ("all2", [2, 2, 2, 2]),
                ("all4", [4, 4, 4, 4]), ("split4", [0, 0, 4, 4])]
    for source in (1, 21):
        for order in ("Ascending", "Descending", "Rotating"):
            for extract, prepare in ((2, 4), (4, 8), (8, 24)):
                for stock in (0, 2, 3, 4, 8, 16):
                    for label, offsets in patterns:
                        config = copy.deepcopy(original[2 * source]["world"])
                        assert config["world"]["horizon"] == 96
                        config["family"], config["pair"] = "prospective_design_only", None
                        config["world"]["order"] = order
                        config["world"]["role"] = "candidate_not_run"
                        setting = config["preparation"]
                        setting["raw_initial"] = stock
                        setting["extraction_ticks"], setting["preparation_ticks"] = extract, prepare
                        setting["observation"] = {"period": 8, "raw_offsets": offsets,
                                                  "ready_offsets": [None] * 4}
                        qualification = ("excluded_long_phase" if prepare == 24 else
                                         "excluded_initial_raw_below4" if stock < 4 else
                                         "requires_native_fixed_qualification")
                        rows.append({"id": f"C{len(rows):03d}", "ancestor027_source025": source,
                                     "observation_pattern": label,
                                     "analytical_qualification": qualification, "config": config})
    assert len(rows) == 432
    return {"schema": "material-experience-design-candidates/v1", "status": "PROPOSED; NONE EXECUTED",
            "mechanism": "027 unchanged cap2/TTL24/adjustment+-10; C1 ProjectedNeed",
            "population": 4, "nominal_horizon": 96, "maximum_charged_drain": 33,
            "rows": rows}


def proposed_controls(root=ROOT):
    original = json.loads((root / "experiments/027/registered-matrix.json").read_bytes())
    candidates = proposed_catalog(root)["rows"]
    rows = []
    def add(label, config, purpose):
        rows.append({"id": f"K{len(rows):02d}", "label": label,
                     "config": copy.deepcopy(config), "purpose": purpose})
    add("archived_already_winning", original[2]["world"], "Preserve original source1 score-only success witness")
    add("archived_far_losing", original[42]["world"], "Preserve original source21 losing39-point margin")
    add("long_phase_expiry", candidates[64]["config"], "D32/preparation24 cannot carry own feedback to next available choice")
    unknown = copy.deepcopy(candidates[16]["config"])
    unknown["preparation"]["observation"] = {"period": 8, "raw_offsets": [None] * 4, "ready_offsets": [0] * 4}
    add("raw_unknown", unknown, "Feedback/observer history cannot provide missing raw knowledge")
    inaccessible = copy.deepcopy(candidates[16]["config"])
    inaccessible["preparation"]["access_enabled"] = False
    add("no_access", inaccessible, "Experience cannot manufacture legal access")
    add("known_zero", candidates[0]["config"], "Known zero remains distinct from raw unknown; no fake failed attempt")
    report = copy.deepcopy(candidates[16]["config"])
    report["world"]["period"] = 7
    add("report_period7", report, "Observer report cadence placebo only")
    report["world"]["period"] = 11
    add("report_period11", report, "Match K06 except report cadence")
    add("odd_depletion", candidates[8]["config"], "Raw3 permits at most one success and leaves stock1; failure refreshes own knowledge")
    return {"schema": "material-experience-design-controls/v1", "status": "PROPOSED; NONE EXECUTED",
            "arms_for_each": ["Fixed", "Experience"], "rows": rows}


def audit(root=ROOT):
    archive = root / "experiments/027/trials.jsonl.gz"
    manifest = json.loads((root / "experiments/027/archive-manifest.json").read_bytes())
    archive_hash = sha(archive)
    assert archive_hash == manifest["gzip_sha256"]
    counts, gaps, stocks = collections.Counter(), collections.Counter(), collections.Counter()
    witnesses = {}
    pairs = 0
    with gzip.open(archive, "rt", encoding="utf-8") as stream:
        while line := stream.readline():
            fixed, experience = json.loads(line), json.loads(stream.readline())
            assert (fixed["config"]["mode"], experience["config"]["mode"]) == ("Fixed", "Experience")
            assert fixed["config"]["source025"] == experience["config"]["source025"] == pairs
            assert normalized_body(fixed["body"]) == normalized_body(experience["body"])
            c, g, s, w = audit_world(experience)
            counts.update(c)
            gaps.update(g)
            stocks.update(s)
            for key, value in w.items():
                witnesses.setdefault(key, value)
            pairs += 1
    assert pairs == 50
    expected = json.loads((root / "experiments/027/null-mechanism.json").read_bytes())
    assert counts["Taken"] == 83 and counts["Insufficient"] == 46
    assert counts["eligible_with_feedback"] == expected["counts"]["eligible_retained_sites"] == 58
    assert counts["already_winning"] == 56 and counts["still_losing"] == 2
    assert counts["eligible_after_own_failure"] == counts["margin_in_positive_flip_band"] == 0
    assert counts["access_expirations"] == 114 and counts["terminal_expirations"] == 8
    assert counts["capacity_evictions"] == 7
    return {"schema": "material-experience-design-audit/v1", "scope": "Frozen027 reconstruction only; no new worlds or treatment",
            "archive_sha256": archive_hash, "source_sha256": {p: sha(root / p) for p in SOURCE_FILES},
            "original_pairs": pairs, "normalized_inherited_bodies_equal": pairs,
            "counts": dict(sorted(counts.items())), "failure_reading_stocks": {str(k): v for k, v in sorted(stocks.items())},
            "eligible_margin_histogram": [{"feedback": tag, "fixed_prepare_minus_other": gap, "sites": n}
                                          for (tag, gap), n in sorted(gaps.items())],
            "witnesses": witnesses,
            "structural_findings": ["Failure reveals globally nonrenewable stock<2; later own eligible Prepare impossible",
                                    "24-tick preparation phase exhausts exclusive TTL24 before owner is available",
                                    "Any reachable eligible retained feedback is success-only; adjustment is +10",
                                    "Positive selection flip requires integer margin -9..0; no original site has it"],
            "recommendation": "NO-GO treatment now: no verified natural flip-band witness; failure-caution endpoint structurally unavailable",
            "proposed_candidate_count": len(proposed_catalog(root)["rows"]),
            "proposed_control_count": len(proposed_controls(root)["rows"]),
            "proposed_native_qualification_count": sum(row["analytical_qualification"] == "requires_native_fixed_qualification"
                                                        for row in proposed_catalog(root)["rows"])}


def exclusive_json(root, relative, data):
    p = root / relative
    resolved = p.resolve()
    allowed = root / "docs/development/material-experience-next-study"
    if not resolved.is_relative_to(allowed.resolve()) or any(parent.is_symlink() or parent.is_junction() for parent in p.parents):
        raise ValueError("Design outputs must stay in the new documentation directory")
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, indent=2)
        f.write("\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output")
    parser.add_argument("--proposal-output")
    parser.add_argument("--controls-output")
    parser.add_argument("--check-analysis", help="Compare a previously published deterministic diagnostic")
    parser.add_argument("--check-proposal", help="Check the exact proposed catalog without running it")
    parser.add_argument("--check-controls", help="Check the exact proposed controls without running them")
    args = parser.parse_args()
    result = audit()
    if args.check_analysis:
        assert json.loads((ROOT / args.check_analysis).read_bytes()) == result
    if args.check_proposal:
        assert json.loads((ROOT / args.check_proposal).read_bytes()) == proposed_catalog()
    if args.check_controls:
        assert json.loads((ROOT / args.check_controls).read_bytes()) == proposed_controls()
    if args.output:
        exclusive_json(ROOT, args.output, result)
    if args.proposal_output:
        exclusive_json(ROOT, args.proposal_output, proposed_catalog())
    if args.controls_output:
        exclusive_json(ROOT, args.controls_output, proposed_controls())
    print(json.dumps({k: result[k] for k in ("scope", "original_pairs", "counts", "recommendation", "proposed_candidate_count")}, indent=2))


if __name__ == "__main__":
    main()
