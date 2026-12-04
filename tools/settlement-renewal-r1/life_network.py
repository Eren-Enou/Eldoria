"""Post-run V2 life/network presentation reuse, explicit V3 transport and balances."""
import json
from pathlib import Path
import sys
import types

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run
from support import v2_text, replace_once, reverse_check


def summarize():
    run.r1_guard()
    original = v2_text("summarize.py"); text = original; edits = []
    changes = [
        ("from analysis import load_gzip, variant", "from analysis import variant\nfrom support import load as load_gzip"),
        ('cid = world["id"]', 'cid = world["config"]["id"]'),
        ('"settlement-v2-life-network-summary/v1"', '"settlement-v3-life-network-summary/v1"'),
        ('source()["runtime"]', repr(run.guard()["runtime"]))]
    for old, new in changes:
        text = replace_once(text, old, new, edits)
    reverse_check(original, text, edits)
    module = types.ModuleType("settlement_v3_life_summary")
    exec(compile(text, "<checked-v2-life-summary-transport>", "exec"), module.__dict__)
    folder = run.DOC/"campaign-r1"
    result = module.summarize(folder, folder)
    checked = 0
    for world in result["worlds"].values():
        people = world["individuals"]
        assert sum(p["counts"].get("food_given", 0) for p in people.values()) == sum(p["counts"].get("food_received", 0) for p in people.values())
        for p in people.values():
            c = p["counts"]
            assert p["initial"]["food"] + c.get("gathered", 0) + c.get("gathered_together", 0) + c.get("food_received", 0) - c.get("food_given", 0) - c.get("ate", 0) == p["terminal"]["food"]
            checked += 1
    result["presentation_transport"] = {"substitutions": len(edits), "reverse_exact": True,
        "original_lf_sha256": run.sha(original.encode()), "per_actor_balances_checked": checked,
        "scope": "post-run descriptive presentation; frozen independent reconstruction unchanged"}
    return result


if __name__ == "__main__":
    run.write_new(run.DOC/"life-network.json", summarize())
