"""Independent ledger, corruption, privacy, pagination and notebook regressions."""
import copy
import contextlib
import gzip
import json
from pathlib import Path
import shutil
import sqlite3
import tempfile
import unittest

from analysis import reconstruct, load_gzip, variant
from campaign import ROOT, checkpoint, source
import history_index as index


class AnalysisTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p = ROOT / "docs/development/settlement-v2/baseline"
        cls.initial = load_gzip(p / "A8-initial.json.gz")
        cls.final = load_gzip(p / "A8-final.json.gz")
        cls.temp = tempfile.TemporaryDirectory()
        cls.db = Path(cls.temp.name) / "history.sqlite"
        index.build(cls.final, cls.db)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_complete_independent_physics_cognition_and_directed_relationships(self):
        before = copy.deepcopy(self.final)
        result = reconstruct(self.initial, self.final)
        self.assertEqual(before, self.final)
        self.assertEqual(result["food_balance"], {"initial": 97, "consumed": 97, "sources": 0, "owned": 0})
        self.assertEqual(result["first"]["source_exhaustion"], 372)
        self.assertEqual(len(result["individuals"]), 8)
        self.assertEqual(len(result["directed_relationships"]), 56)
        self.assertGreater(result["memory_evictions"], 0)
        self.assertTrue(index.verify(self.final, self.db)["canonical_history_exact"])

    def test_ledger_faults(self):
        for fault in ("identity", "missing", "duplicate", "reordered", "cause", "foreign", "trust", "resource", "term", "runtime", "random"):
            with self.subTest(fault=fault):
                final = copy.deepcopy(self.final)
                records = final["payload"]["state"]["history"]
                decisions = [r for r in records if variant(r["kind"])[0] == "Decision"]
                if fault == "identity":
                    decisions[0]["actor"] = 99999
                elif fault == "missing":
                    records.pop(1)
                elif fault == "duplicate":
                    records.insert(2, copy.deepcopy(records[1]))
                elif fault == "reordered":
                    records[1], records[2] = records[2], records[1]
                elif fault == "cause":
                    records[3]["cause"] = len(records)
                elif fault == "foreign":
                    decisions[0]["kind"]["Decision"]["view"]["people"][0]["food"] = 100
                elif fault == "trust":
                    final["payload"]["characters"][0]["relationships"][0]["trust"] += 1
                elif fault == "resource":
                    next(r for r in records if variant(r["kind"])[0] == "Finished")["kind"]["Finished"]["units"] += 1
                elif fault == "term":
                    decisions[0]["kind"]["Decision"]["choice"]["candidates"][0]["score"] += 1
                elif fault == "runtime":
                    final["runtime"] = "wrong"
                elif fault == "random":
                    final["payload"]["state"]["random"]["state"] ^= 1
                with self.assertRaises((AssertionError, KeyError)):
                    reconstruct(self.initial, final)

    def test_corrupt_checkpoint_and_pending_refused(self):
        with tempfile.TemporaryDirectory() as temporary:
            p = Path(temporary) / "bad.json.gz"
            v = copy.deepcopy(self.final)
            v["payload"]["state"]["tick"] += 1
            p.write_bytes(gzip.compress(json.dumps(v).encode()))
            with self.assertRaises(AssertionError):
                load_gzip(p)
            with self.assertRaises(AssertionError):
                index.page(Path(str(self.db) + ".pending"))
            with self.assertRaises(AssertionError):
                index.build(self.final, self.db)

    def test_activity_includes_commitments_carried_across_window_boundary(self):
        result = reconstruct(self.initial, self.final, window=1)
        carried = {i for r in self.final["payload"]["state"]["history"]
                   if variant(r["kind"])[0] == "Started"
                   for j in [r["kind"]["Started"]["commitment"]]
                   if j["start"] < 2 < j["due"] for i in j["participants"]}
        self.assertTrue(carried)
        self.assertTrue(carried <= set(result["windows"][2]["active"]))

    def test_optional_opportunity_projection_is_inert_and_distinguishes_stock(self):
        samples = []
        plain = reconstruct(self.initial, self.final)
        projected = reconstruct(self.initial, self.final, opportunity_samples=samples)
        self.assertEqual(plain, projected)
        self.assertEqual(len(samples), 513)
        self.assertGreater(samples[0]["source_food"], 0)
        self.assertEqual(samples[0]["source_food"], sum(samples[0]["source_food_by_place"].values()))
        self.assertTrue(samples[0]["free_actors_at_positive_gather_site"])
        self.assertEqual(samples[-1]["source_food"], 0)
        self.assertEqual(len(samples[-1]["free_actors"]), 8)
        self.assertFalse(samples[-1]["free_actors_at_positive_gather_site"])

    def test_index_pages_all_events_exactly_once_and_private_filter(self):
        ids = []
        after = -1
        while True:
            page = index.page(self.db, after, 1000)
            if not page["rows"]:
                break
            ids += [r["record"]["id"] for r in page["rows"]]
            after = page["next_after"]
        self.assertEqual(ids, list(range(len(self.final["payload"]["state"]["history"]))))
        actor_page = index.page(self.db, limit=1000, actor=1001)
        self.assertTrue(all(r["record"]["actor"] == 1001 for r in actor_page["rows"] if variant(r["record"]["kind"])[0] == "Decision"))
        with self.assertRaises(AssertionError):
            index.page(self.db, limit=1001)

    def test_index_faults_and_wrong_notebook_binding(self):
        commands = ["delete from events where id=1", "update events set id=999999 where id=1", "update events set cause=999999 where id=2", "update events set prefix='wrong' where id=0", "update metadata set value='wrong' where key='world'", "update metadata set value='wrong' where key='runtime'", "update events set body=X'0001' where id=3", "insert into subjects values('99999',0)"]
        for command in commands:
            with self.subTest(command=command), tempfile.TemporaryDirectory() as temporary:
                path = Path(temporary) / "broken.sqlite"
                shutil.copyfile(self.db, path)
                with contextlib.closing(sqlite3.connect(path)) as db:
                    db.execute(command)
                    db.commit()
                with self.assertRaises(Exception):
                    index.verify(self.final, path)


if __name__ == "__main__":
    unittest.main()
