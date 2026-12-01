"""Custody rejection and causal attribution checks for the post hoc diagnostic."""
import copy
import gzip
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import qualification_bottlenecks as diagnostic


class DiagnosticTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = diagnostic.custody.ROOT / diagnostic.custody.DOC
        cls.trial = json.loads(gzip.decompress((cls.doc / "evidence/C042.jsonl.gz").read_bytes()))

    def test_recorded_first_divergence_and_no_input_mutation(self):
        before = copy.deepcopy(self.trial)
        result = diagnostic.diagnose(self.trial)
        self.assertEqual(self.trial, before)
        self.assertEqual([(s["tick"], s["owner"], s["gap"]) for s in result["sites"]], [(30, 0, -2)])
        self.assertEqual(result["sites"][0]["live_success_ages"], [22, 9])

    def test_foreign_feedback_does_not_create_owned_flip(self):
        trial = copy.deepcopy(self.trial)
        for memory in trial["body"]["material"]["memories"]:
            if memory["kind"] in ("Taken", "Insufficient") and memory["owner"] == 0:
                memory["owner"] = 1
        result = diagnostic.diagnose(trial)
        self.assertFalse(any(s["owner"] == 0 for s in result["sites"]))

    def test_eligibility_corruption_rejected(self):
        trial = copy.deepcopy(self.trial)
        choice = trial["body"]["history"]["boundaries"][0]["choices"][0]
        choice["candidates"][4]["eligible"] = not choice["candidates"][4]["eligible"]
        with self.assertRaises(AssertionError):
            diagnostic.diagnose(trial)

    def test_corrupt_evidence_rejected_before_analysis(self):
        manifest = json.loads((self.doc / "evidence-manifest.json").read_bytes())
        name = next(iter(manifest["files"]))
        with tempfile.TemporaryDirectory() as temporary:
            doc = Path(temporary)
            (doc / "evidence").mkdir()
            (doc / "runtime-freeze.json").write_bytes((self.doc / "runtime-freeze.json").read_bytes())
            (doc / "evidence-manifest.json").write_bytes((self.doc / "evidence-manifest.json").read_bytes())
            (doc / "evidence" / name).write_bytes((self.doc / "evidence" / name).read_bytes() + b" ")
            with patch.object(diagnostic.custody, "DOC", doc):
                with self.assertRaisesRegex(AssertionError, name):
                    diagnostic.audit()


if __name__ == "__main__":
    unittest.main()
