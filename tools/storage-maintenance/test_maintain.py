"""Safety regressions for the opt-in destructive maintenance boundary."""

import importlib.util
import json
from pathlib import Path
import tempfile
import subprocess
import os
import contextlib
import io
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("maintain", Path(__file__).with_name("maintain.py"))
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class SafetyTests(unittest.TestCase):
    def setUp(self):
        parent = Path(__file__).resolve().parents[2] / m.REPORT / "tests"
        parent.mkdir(parents=True, exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=parent)
        self.root = Path(self.temp.name).resolve()
        self.profile = self.root / "target/demo/debug"
        self.profile.mkdir(parents=True)
        (self.profile / ".cargo-lock").touch()
        (self.profile / ".fingerprint/demo-hash").mkdir(parents=True)
        (self.profile / ".fingerprint/demo-hash/lib-demo.json").write_text(json.dumps(
            {"rustc": 1, "target": 1, "profile": 1, "deps": [], "local": []}))
        (self.profile.parent / ".rustc_info.json").write_text('{"rustc_fingerprint":1}')
        self.inc = self.profile / "incremental/demo-abc/s-abc-def-ghi"
        self.inc.mkdir(parents=True)
        (self.inc / "query-cache.bin").write_bytes(b"cache")

    def tearDown(self):
        self.temp.cleanup()

    def classify(self, rel="target/demo/debug/incremental", tracked=None):
        files, _, _ = m.scan(self.root)
        return m.classify_candidate(self.root, rel, files, tracked or set())

    def test_incremental_requires_layout_and_metadata(self):
        self.assertEqual(self.classify()["category"], "incremental")
        (self.profile / ".cargo-lock").unlink()
        self.assertIsNone(self.classify())

    def test_world_inside_cache_blocks_entire_subtree(self):
        (self.inc / "saved-world.json").write_text("unique")
        self.assertIsNone(self.classify())

    def test_tracked_cache_is_never_disposable(self):
        self.assertIsNone(self.classify(tracked={"target/demo/debug/incremental/demo-abc/s-abc-def-ghi/query-cache.bin"}))

    def test_escape_and_git_metadata_refused(self):
        for rel in ("../elsewhere", ".git/objects", str(self.root), "target/../../elsewhere"):
            with self.assertRaises(ValueError):
                m.safe_path(self.root, rel)

    def test_compilation_needs_matching_rust_dependencies(self):
        deps = self.profile / "deps"
        deps.mkdir()
        (deps / "libdemo-123.rlib").write_bytes(b"archive")
        self.assertIsNone(self.classify("target/demo/debug/deps"))
        (deps / "demo-123.d").write_text("output: src/main.rs")
        self.assertEqual(self.classify("target/demo/debug/deps")["category"], "compilation")
        (deps / "notes.md").write_text("human observation")
        self.assertIsNone(self.classify("target/demo/debug/deps"))

    def test_protected_fake_profile_refused(self):
        self.assertFalse(m.profile_valid(self.root, "experiments/target/debug"))

    def test_link_refused(self):
        link = self.root / "target/link"
        try:
            link.symlink_to(self.profile, target_is_directory=True)
        except OSError:
            self.skipTest("Windows symlink privilege unavailable")
        with self.assertRaises(ValueError):
            m.safe_path(self.root, "target/link/.cargo-lock")
        link.unlink()

    def test_manifest_digest_refused_before_deletion(self):
        p = self.root / m.REPORT / "audit.json"
        p.parent.mkdir(parents=True)
        p.write_text("{}")
        with self.assertRaisesRegex(ValueError, "SHA256"):
            m.apply(self.root, str(p.relative_to(self.root)), "0" * 64, {"incremental"})
        self.assertTrue((self.inc / "query-cache.bin").exists())

    def test_windows_junction_refused(self):
        link = self.root / "target/junction"
        command = ["powershell", "-NoProfile", "-NonInteractive", "-Command",
                   f"New-Item -ItemType Junction -Path '{link}' -Target '{self.profile}' | Out-Null"]
        subprocess.run(command, check=True, capture_output=True)
        try:
            with self.assertRaises(ValueError):
                m.safe_path(self.root, "target/junction/.cargo-lock")
            _, _, links = m.scan(self.root)
            self.assertIn("target/junction", links)
        finally:
            link.rmdir()

    def test_stale_candidate_refused_before_deletion(self):
        files, _, _ = m.scan(self.root)
        c = {"relative_path": "target/demo/debug/incremental", **self.classify(),
             "files": {k: v for k, v in files.items() if "/incremental/" in k}}
        data = {"schema": m.SCHEMA, "root": str(self.root), "revision": "revision",
                "git_status": "status", "preserved": {"placeholder": {}}, "candidates": [c]}
        p = self.root / m.REPORT / "audit.json"
        p.parent.mkdir(parents=True)
        p.write_text(json.dumps(data))
        p.with_suffix(".md").write_text("dry run")
        (self.inc / "query-cache.bin").write_bytes(b"newer cache")
        with patch.object(m, "run", side_effect=["revision", "status", ""]):
            with self.assertRaisesRegex(ValueError, "Candidate changed"):
                m.apply(self.root, str(p.relative_to(self.root)), m.digest(p), {"incremental"})
        self.assertTrue((self.inc / "query-cache.bin").exists())

    def test_preserved_content_hash_detects_change(self):
        p = self.inc / "query-cache.bin"
        expected = {"identity": m.identity(p), "sha256": m.digest(p)}
        expected["sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "Preserved .*changed"):
            m.verify_preserved(self.root, {"preserved": {str(p.relative_to(self.root)): expected}})

    def test_retained_hardlink_bytes_survive_expected_link_change(self):
        cache = self.inc / "query-cache.bin"
        retained = self.root / "retained.data"
        os.link(cache, retained)
        expected = {"identity": m.identity(retained), "sha256": m.digest(retained)}
        key = tuple(expected["identity"][:2])
        cache.unlink()
        m.verify_preserved(self.root, {"preserved": {"retained.data": expected}}, {key: 1})
        self.assertEqual(retained.read_bytes(), b"cache")

    def test_apply_releases_cargo_locks_before_hashing_retained_files(self):
        for name in ("src", "experiments", "docs", "examples", "tests", ".git"):
            (self.root / name).mkdir()
        for name in ("Cargo.toml", "Cargo.lock", "AGENTS.md"):
            (self.root / name).touch()

        def git(root, *args):
            return "revision" if args[-1] == "HEAD" else ""

        with patch.object(m, "run", side_effect=git), patch.object(m, "processes", return_value={"blockers": []}), contextlib.redirect_stdout(io.StringIO()):
            m.audit(self.root, "target/storage-cleanup/plan.json")
            manifest = self.root / "target/storage-cleanup/plan.json"
            result = m.apply(self.root, "target/storage-cleanup/plan.json", m.digest(manifest), {"incremental"})
        self.assertTrue(result["complete"])
        self.assertEqual(result["removed_bytes"], 5)
        self.assertFalse(self.inc.exists())
        self.assertTrue((self.profile / ".cargo-lock").exists())


if __name__ == "__main__":
    unittest.main()
