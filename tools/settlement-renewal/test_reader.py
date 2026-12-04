import copy
import json
from pathlib import Path
import tempfile
import unittest

from support import ROOT, load, canonical
from reader import verify
from index_adapter import adapter


class AccountingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p = ROOT / "target/settlement-v3/preflight-v3"
        cls.initial = load(p / "Renewable-initial.json")
        cls.final = load(p / "Renewable-final.json")

    def test_full_ledger_is_inert_and_accounted(self):
        before = canonical(self.final)
        result = verify(self.initial, self.final)
        self.assertEqual(before, canonical(self.final))
        self.assertEqual(result["ecology"]["produced"], 8)
        self.assertEqual(result["food_balance"]["initial"] + 8, sum(result["food_balance"][k] for k in ["sources", "owned", "consumed"]))

    def test_adversarial_physics_knowledge_and_save_prefixes(self):
        faults = ["duplicate_food", "negative_biomass", "external_water", "impossible_production", "capacity", "missing", "duplicate_event", "causal", "duration", "pending", "foreign", "future_observation", "score", "runtime", "mode_switch", "order"]
        for fault in faults:
            with self.subTest(fault=fault):
                data = copy.deepcopy(self.final)
                state = data["payload"]["state"]
                rows = state["history"]
                ecology = next(r for r in rows if "Renewal" in r["kind"])
                decision = next(r for r in rows if "Decision" in r["kind"])
                if fault == "duplicate_food": state["places"]["1"]["food"] += 1
                elif fault == "negative_biomass": state["environment"]["sites"]["1"]["biomass"] = -1
                elif fault == "external_water": data["payload"]["state"]["environment"]["sites"]["1"]["water"] += 1
                elif fault == "impossible_production": ecology["kind"]["Renewal"]["event"]["phase"] = "Produced"
                elif fault == "capacity": self_initial = copy.deepcopy(self.initial); self_initial["payload"]["state"]["places"]["1"]["food"] += 1000
                elif fault == "missing": rows.pop(ecology["id"])
                elif fault == "duplicate_event": rows.insert(ecology["id"], copy.deepcopy(ecology))
                elif fault == "causal": ecology["cause"] = ecology["id"]
                elif fault == "duration": ecology["kind"]["Renewal"]["event"]["conversion"]["due"] += 1
                elif fault == "pending": state["environment"]["sites"]["1"]["pending"] = {"start":63,"due":75,"start_record":0}
                elif fault == "foreign": decision["kind"]["Decision"]["view"]["people"][0]["energy"] = 100
                elif fault == "future_observation": next(r for r in rows if "Observation" in r["kind"])["kind"]["Observation"]["belief"]["observed_at"] += 100
                elif fault == "score": decision["kind"]["Decision"]["choice"]["candidates"][0]["score"] += 1
                elif fault == "runtime": data["runtime"] = "old"
                elif fault == "mode_switch": state["environment"]["mode"] = "NoEnergy"
                elif fault == "order": rows[0], rows[1] = rows[1], rows[0]
                with self.assertRaises((AssertionError, KeyError)):
                    verify(self_initial if fault == "capacity" else self.initial, data)

    def test_zero_input_profiles_produce_nothing_and_world_keys_are_distinct(self):
        idx = adapter(); keys = []
        p = ROOT / "target/settlement-v3/preflight-v3"
        for mode in ["Finite", "Exhausted", "NoEnergy", "NoWater"]:
            a, b = load(p/(mode+"-initial.json")), load(p/(mode+"-final.json"))
            result = verify(a,b)
            self.assertEqual(result["ecology"]["produced"],0)
            keys.append(idx.world_key(b))
        self.assertEqual(len(set(keys)),4)

    def test_index_privacy_and_identity_corruption(self):
        import sqlite3
        from contextlib import closing
        idx=adapter()
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"index.sqlite";idx.build(self.final,p);idx.verify(self.final,p)
            page=idx.page(p,limit=1000,actor=1001)
            self.assertTrue(all("Renewal" not in r["record"]["kind"] for r in page["rows"]))
            with closing(sqlite3.connect(p)) as db:
                db.execute("update metadata set value='wrong' where key='world'");db.commit()
            with self.assertRaises(AssertionError):idx.verify(self.final,p)

    def test_paired_report_preserves_null_controls_and_fungible_bounds(self):
        import gzip
        from support import sha, write_new
        from report import summarize
        fixtures=ROOT/"target/settlement-v3/preflight-v3"
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp);worlds=[]
            for mode in ["Finite","Renewable","Limited","Exhausted","NoEnergy","NoWater"]:
                raw=canonical(json.loads((fixtures/(mode+"-analysis.json")).read_bytes()))
                (folder/(mode+"-analysis.json.gz")).write_bytes(gzip.compress(raw))
                (folder/(mode+"-final.json.gz")).write_bytes(gzip.compress((fixtures/(mode+"-final.json")).read_bytes()))
                worlds.append({"config":{"id":mode,"environment":mode,"population":8,"seed":42,"horizon":64},"analysis_raw_sha256":sha(raw),"runtime":self.final["runtime"]})
            write_new(folder/"receipt.json",{"worlds":worlds})
            result=summarize(folder)
            for row in result["rows"]:
                if row["config"]["environment"] in ["Finite","Exhausted","NoEnergy","NoWater"]:
                    self.assertEqual(row["paired_finite"]["hunger_sum_delta"],0)
                self.assertLessEqual(row["unused_new_food_bounds"][0],row["unused_new_food_bounds"][1])


if __name__ == "__main__": unittest.main()
