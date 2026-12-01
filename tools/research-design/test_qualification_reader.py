"""Scratch faults on archived data/observer metadata, never a new native world."""
import copy
import gzip
import json
import unittest

import qualification_custody as c
import qualification_reader as r

def fixture():
    # C016 has exactly source1's physical setup; only observer labels differ.
    # Adapting those labels in memory is reader validation, not native A2 evidence.
    with gzip.open(c.ROOT / "experiments/027/trials.jsonl.gz", "rb") as stream:
        old = next(t for line in stream if (t := json.loads(line))["config"]["mode"] == "Fixed" and t["config"]["source025"] == 1)
    row = r.catalog()["C016"]
    body = copy.deepcopy(old["body"])
    a, b = copy.deepcopy(body["config"]), copy.deepcopy(row["config"])
    for cfg in (a, b):
        cfg.pop("family"); cfg.pop("pair"); cfg["world"].pop("role")
    assert a == b
    body["config"] = copy.deepcopy(row["config"])
    return {"schema": "material-experience-qualification/v1", "source": "unit-source",
            "catalog_sha256": c.file_hash(c.ROOT / c.CATALOG), "candidate": row,
            "mode": "Fixed", "body": body, "learning": old["learning"]}

def first_choice(trial):
    return trial["body"]["history"]["boundaries"][0]["choices"][0]

def faults():
    base = fixture()
    r.verify(base, "unit-source")
    rows = []
    mutations = {
        "source": lambda t: t.update(source="other"),
        "new_Experience": lambda t: t.update(mode="Experience"),
        "catalog": lambda t: t.update(catalog_sha256="0" * 64),
        "configuration": lambda t: t["candidate"]["config"]["preparation"].update(raw_initial=16),
        "ineligible_mask": lambda t: first_choice(t)["candidates"][4].update(eligible=False),
        "score": lambda t: first_choice(t)["candidates"][4].update(final_score=999),
        "selection": lambda t: first_choice(t).update(selected="Wait"),
        "work_cost": lambda t: first_choice(t)["candidates"][4].update(work_effort=0),
        "replenishment": lambda t: t["body"]["material"]["operations"][0].update(raw_after=16),
        "duplicate_receipt": lambda t: t["body"]["material"]["memories"].append(copy.deepcopy(t["body"]["material"]["memories"][0])),
        "private_cell": lambda t: t["learning"]["cells"][0].append({"owner": 0, "received": 0, "success": True, "stock": 8}),
        "future_cell": lambda t: t["learning"]["cells"][0].append({"owner": 0, "received": 9999, "success": True}),
        "foreign_cell": lambda t: t["learning"]["cells"][0].append({"owner": 1, "received": 0, "success": True}),
        "invented_signal": lambda t: t["learning"]["receipts"].append({"signal": True}),
        "active_adjustment": lambda t: t["learning"]["decisions"][0].update(adjustment=10),
    }
    for name, mutate in mutations.items():
        trial = copy.deepcopy(base)
        mutate(trial)
        try:
            r.verify(trial, "unit-source")
        except (AssertionError, KeyError, ValueError, IndexError):
            rows.append(name)
        else:
            raise AssertionError(("accepted scratch fault", name))
    try:
        r.select({})
    except AssertionError:
        rows.append("incomplete_campaign")
    else:
        raise AssertionError("accepted incomplete campaign")
    return rows

class QualificationTests(unittest.TestCase):
    def test_archived_fixture_full_reader(self):
        result = r.verify(fixture(), "unit-source")
        self.assertFalse(result["qualified"])
        self.assertGreater(result["counts"]["Taken"], 0)
    def test_sixteen_faults_rejected(self):
        self.assertEqual(len(faults()), 16)
    def test_prospective_sources_cover_driver_reader_and_catalog(self):
        names = c.snapshot()["bindings"]
        for name in c.OWN:
            self.assertIn(name, names)
    def test_exact_scope(self):
        rows = r.catalog()
        self.assertEqual(len(rows), 432)
        self.assertEqual(sum(x["analytical_qualification"] == "requires_native_fixed_qualification" for x in rows.values()), 144)

if __name__ == "__main__":
    unittest.main()
