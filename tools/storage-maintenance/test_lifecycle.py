"""Stable target roots, isolation, warning and completion-classification tests."""

import contextlib
import io
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import lifecycle as life


class LifecycleTests(unittest.TestCase):
    def test_repeated_workflows_reuse_targets(self):
        root = Path(__file__).resolve().parents[2]
        for action, names in (("check", life.PACKAGES), ("validate", life.VALIDATIONS)):
            for name in names:
                first = life.plan(root, name, action)
                second = life.plan(root, name, action)
                self.assertEqual(first, second)
                self.assertFalse(any("attempt" in t for t in first["target_roots"]))
        self.assertNotEqual(life.PACKAGES["026-v1"][1], life.PACKAGES["026-c1"][1])

    def test_frozen026_validator_keeps_both_isolated_targets(self):
        root = Path(__file__).resolve().parents[2]
        plan = life.plan(root, "026-isolated", "validate")
        self.assertEqual(plan["target_roots"], ["target/026-v1-isolated", "target/026-c1-isolated"])
        self.assertTrue(plan["command"][-1].endswith("verify026_c1_isolated.py"))

    def test_warning_thresholds_configurable(self):
        data = {"total_bytes": 10, "maximum_safe_recovery_bytes": 5,
                "classification_bytes": {"UNKNOWN": 1}, "disk_free_bytes": 100}
        config = {"warning_gib": dict.fromkeys(("repository", "compiler_candidates", "unknown", "retained_runs"), 0), "minimum_free_gib": 1}
        self.assertEqual(len(life.warnings(data, config, 1)), 5)
        config = {"warning_gib": dict.fromkeys(config["warning_gib"], 100), "minimum_free_gib": 0}
        self.assertEqual(life.warnings(data, config, 1), [])

    def test_maintenance_receipts_count_toward_reported_usage(self):
        repo = Path(__file__).resolve().parents[2]
        parent = repo / "target/storage-cleanup/tests"
        parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=parent) as tmp:
            root = Path(tmp).resolve()
            reports = root / life.m.REPORT
            reports.mkdir(parents=True)
            (reports / "receipt.json").write_bytes(b"{}")
            (reports / "archive.log").write_bytes(b"saved log")
            self.assertEqual(life.report_storage(root), (11, 2))

    def test_repeat_execution_and_failed_runs_preserved(self):
        repo = Path(__file__).resolve().parents[2]
        parent = repo / "target/storage-cleanup/tests"
        parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=parent) as tmp:
            root = Path(tmp).resolve()
            spec = life.plan(root, "root", "check", "debug")
            commands = []

            def child(command, **kwargs):
                commands.append((command, kwargs["env"]["CARGO_TARGET_DIR"]))
                kwargs["stdout"].write(b"checked")
                return subprocess.CompletedProcess(command, 0 if len(commands) < 3 else 1)

            def git(root, *args):
                return "revision" if args[-1] == "HEAD" else ""

            with patch.object(life.m, "processes", return_value={"blockers": []}), patch.object(life.m, "run", side_effect=git), patch.object(life.subprocess, "run", side_effect=child), contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(life.execute(root, spec), 0)
                self.assertEqual(life.execute(root, spec), 0)
                self.assertEqual(life.execute(root, spec), 1)
            self.assertEqual(commands[0], commands[1])
            self.assertEqual(commands[1], commands[2])
            self.assertEqual(len(list((root / "target/development-runs/check-root").iterdir())), 1)
            registry = list((root / "target/storage-cleanup/verified-runs").glob("*.json"))
            self.assertEqual(len(registry), 2)
            registered = json.loads(registry[0].read_text())
            files, _, _ = life.m.scan(root)
            eligible = life.m.classify_logs(root, registered["log_directory"], files, set())
            self.assertEqual(eligible["category"], "verified-logs")
            (root / registered["log_directory"] / "stdout.log").write_bytes(b"modified")
            self.assertIsNone(life.m.classify_logs(root, registered["log_directory"], files, set()))
            receipts = sorted((root / "target/development-runs").rglob("receipt.json"))
            self.assertEqual(json.loads(receipts[-1].read_text())["classification"], "PRESERVE")
            failed = json.loads(receipts[-1].read_text())
            self.assertIsNone(life.m.classify_logs(root, failed["log_directory"], files, set()))

    def test_successful_scientific_validation_log_is_preserved(self):
        repo = Path(__file__).resolve().parents[2]
        parent = repo / "target/storage-cleanup/tests"
        parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=parent) as tmp:
            root = Path(tmp).resolve()
            spec = life.plan(root, "027", "validate")
            def git(root, *args):
                return "revision" if args[-1] == "HEAD" else ""
            with patch.object(life.m, "processes", return_value={"blockers": []}), patch.object(life.m, "run", side_effect=git), patch.object(life.subprocess, "run", return_value=subprocess.CompletedProcess(spec["command"], 0)), contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(life.execute(root, spec), 0)
            receipt = json.loads(next((root / "target/development-runs").rglob("receipt.json")).read_text())
            self.assertEqual(receipt["classification"], "PRESERVE")
            self.assertTrue(receipt["source_stable_success"])
            self.assertFalse((root / "target/storage-cleanup/verified-runs").exists())


if __name__ == "__main__":
    unittest.main()
