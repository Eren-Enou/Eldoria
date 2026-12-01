"""Diagnostics and component counterexamples only; never executes a simulation."""

import copy
import gzip
import json
import collections
import unittest

import material_experience_feasibility as f


class DesignTests(unittest.TestCase):
    def test_integer_flip_bands_and_old_first_ties(self):
        for p in range(-32, 111):
            for q in range(0, 121):
                self.assertEqual(p <= q < p + 10, -9 <= p - q <= 0)
                self.assertEqual(p - 10 <= q < p, 1 <= p - q <= 10)
        self.assertFalse(33 + 10 > 43)
        self.assertTrue(43 + 10 > 43)

    def test_exact_expiry_and_fifo_no_refresh(self):
        cells, _ = f.signal([], 0, 0, True)
        self.assertEqual(f.retain(cells, 23), cells)
        self.assertEqual(f.retain(cells, 24), [])
        cells, _ = f.signal(cells, 0, 1, True)
        after, evicted = f.signal(cells, 0, 2, False)
        self.assertEqual(evicted["received"], 0)
        self.assertEqual([c["received"] for c in after], [1, 2])
        self.assertEqual(f.adjustment(after), 0)
        self.assertEqual(f.adjustment([after[-1]]), -10)

    def test_private_future_and_foreign_cells_rejected(self):
        for cells in ([{"owner": 0, "received": 3, "success": True}],
                      [{"owner": 0, "received": 0, "success": True, "stock": 8}]):
            with self.assertRaises(AssertionError):
                f.retain(cells, 2)
        with self.assertRaises(AssertionError):
            f.signal([{"owner": 1, "received": 0, "success": True}], 0, 1, True)

    def test_long_preparation_cannot_overlap_retained_feedback(self):
        for receipt_tick in range(100):
            for decision_tick in range(receipt_tick + 24, receipt_tick + 60):
                self.assertEqual(f.retain([{"owner": 0, "received": receipt_tick, "success": True}], decision_tick), [])

    def test_failure_stock_stays_below_admission_threshold(self):
        # Exhaust the finite allowed stock domain algebraically; no native world.
        for stock in range(17):
            remaining = stock
            while remaining >= 2:
                remaining -= 2
            self.assertIn(remaining, (0, 1))
            for own_takes in range(17):
                self.assertLess(max(0, remaining - own_takes), 2)

    def test_catalog_is_exact_bounded_and_deterministic(self):
        a, b = f.proposed_catalog(), f.proposed_catalog()
        self.assertEqual(a, b)
        self.assertEqual(len(a["rows"]), 432)
        self.assertEqual(len({json.dumps(row["config"], sort_keys=True) for row in a["rows"]}), 432)
        for row in a["rows"]:
            c = row["config"]
            self.assertEqual(c["world"]["horizon"], 96)
            self.assertEqual(c["world"]["seed"], 42)
            self.assertEqual(c["world"]["capacity"], 2)
            self.assertEqual(c["valuation"], "Baseline")
            self.assertEqual(c["preparation"]["source_id"], 0)
            self.assertLessEqual(c["preparation"]["raw_initial"], 16)
        self.assertEqual(a["rows"][16]["config"]["preparation"]["raw_initial"], 8)
        self.assertEqual(a["rows"][64]["config"]["preparation"]["preparation_ticks"], 24)
        self.assertEqual(collections.Counter(row["analytical_qualification"] for row in a["rows"]),
                         {"excluded_long_phase": 144, "excluded_initial_raw_below4": 144,
                          "requires_native_fixed_qualification": 144})

    def test_controls_exact_and_report_pair_changes_only_period(self):
        rows = f.proposed_controls()["rows"]
        self.assertEqual(len(rows), 9)
        a, b = copy.deepcopy(rows[6]["config"]), copy.deepcopy(rows[7]["config"])
        self.assertEqual(a["world"].pop("period"), 7)
        self.assertEqual(b["world"].pop("period"), 11)
        self.assertEqual(a, b)
        self.assertEqual(rows[3]["config"]["preparation"]["observation"]["raw_offsets"], [None] * 4)
        self.assertFalse(rows[4]["config"]["preparation"]["access_enabled"])
        self.assertEqual(rows[5]["config"]["preparation"]["raw_initial"], 0)
        self.assertEqual(rows[8]["config"]["preparation"]["raw_initial"], 3)

    def test_complete_archive_diagnostic_survives_json_round_trip(self):
        result = f.audit()
        self.assertEqual(json.loads(json.dumps(result)), result)

    @classmethod
    def setUpClass(cls):
        with gzip.open(f.ROOT / "experiments/027/trials.jsonl.gz", "rt", encoding="utf-8") as stream:
            cls.original = next(t for line in stream if (t := json.loads(line))["config"]["mode"] == "Experience" and t["config"]["source025"] == 1)

    def test_archived_witness_reconstructs(self):
        counts, _, _, _ = f.audit_world(self.original)
        self.assertGreater(counts["Taken"], 0)
        self.assertGreater(counts["Insufficient"], 0)
        self.assertEqual(counts["eligible_after_own_failure"], 0)

    def test_receipt_substitution_rejected(self):
        t = copy.deepcopy(self.original)
        t["learning"]["receipts"][0]["signal"]["success"] = False
        with self.assertRaises(AssertionError):
            f.audit_world(t)

    def test_changed_eligibility_rejected(self):
        t = copy.deepcopy(self.original)
        term = next(c["candidates"][4] for b in t["body"]["history"]["boundaries"] for c in b["choices"] if c["candidates"][4]["eligible"])
        term["eligible"] = False
        with self.assertRaises(AssertionError):
            f.audit_world(t)

    def test_replenishment_rejected(self):
        t = copy.deepcopy(self.original)
        t["body"]["material"]["operations"][0]["raw_after"] += 1
        with self.assertRaises(AssertionError):
            f.audit_world(t)

    def test_body_comparison_does_not_hide_execution_or_effort(self):
        a = f.normalized_body(self.original["body"])
        b = copy.deepcopy(self.original["body"])
        b["history"]["boundaries"][0]["choices"][0]["candidates"][4]["work_effort"] += 1
        self.assertNotEqual(a, f.normalized_body(b))


if __name__ == "__main__":
    unittest.main()
