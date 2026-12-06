"""Stable headless build/validation front door; plan by default, never auto-delete."""

import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

import maintain as m


PACKAGES = {
    "root": ("Cargo.toml", "target"),
    "026-v1": ("prototypes/delayed-work-valuation/Cargo.toml", "target/026-v1-isolated"),
    "026-c1": ("prototypes/delayed-work-valuation-c1/Cargo.toml", "target/026-c1-isolated"),
    "027": ("prototypes/material-experience/Cargo.toml", "target/material-experience"),
    "continuous": ("prototypes/continuous-world/Cargo.toml", "target/continuous-world"),
    "activity": ("prototypes/activity-valuation/Cargo.toml", "target/activity-valuation"),
    "material": ("prototypes/material-preparation-observer2/Cargo.toml", "target/material-preparation-observer2"),
    "persistent026": ("prototypes/persistent-delayed-work-world/Cargo.toml", "target/persistent-delayed-work-world"),
    "persistent-material": ("prototypes/persistent-material-world/Cargo.toml", "prototypes/persistent-material-world/target"),
    "persistent": ("prototypes/persistent-world/Cargo.toml", "prototypes/persistent-world/target"),
    "workbench": ("tools/workbench/Cargo.toml", "tools/workbench/target"),
    "portable": ("tools/portable-runner/Cargo.toml", "tools/portable-runner/target"),
    "settlement": ("products/settlement/Cargo.toml", "target/settlement"),
    "settlement-renewal": ("products/settlement-renewal/Cargo.toml", "target/settlement"),
    "settlement-discovery": ("products/settlement-discovery/Cargo.toml", "target/settlement"),
    "observer": ("products/settlement-observer/Cargo.toml", "target/settlement-observer"),
}
VALIDATIONS = {
    "foundation": ["cargo", "run", "--release", "--locked", "-j", "1", "--example", "validate026_foundation"],
    "archive": ["cargo", "run", "--release", "--locked", "-j", "1", "--example", "validate_contract"],
    "026-isolated": [sys.executable, "-B", "examples/support/verify026_c1_isolated.py"],
    "027": [sys.executable, "-B", "examples/support/validate027.py"],
    "persistent026-process": [sys.executable, "-B", "examples/support/validate_persistent_delayed_work.py",
                              "--binary", "target/persistent-delayed-work-world/release/woi-persistent-delayed-work-world.exe",
                              "--output", "{campaign}"],
}


def plan(root, name, action="build", profile="release"):
    if action == "validate":
        command = VALIDATIONS[name].copy()
        targets = ["target/026-v1-isolated", "target/026-c1-isolated"] if name == "026-isolated" else ["target"]
        if name == "027":
            targets = ["target/material-experience"]
        if name == "persistent026-process":
            targets = ["target/persistent-delayed-work-world"]
        if name == "foundation":
            targets += ["target/026-v1-isolated", "target/026-c1-isolated"]
    else:
        manifest, target = PACKAGES[name]
        command = ["cargo", action, "--locked", "-j", "1", "--manifest-path", manifest, "--target-dir", target]
        if profile == "release":
            command.append("--release")
        targets = [target]
    return {"workflow": name, "action": action, "profile": profile, "command": command,
            "target_roots": targets, "environment": {"CARGO_TARGET_DIR": str(root / "target")},
            "isolation": "026 v1/C1 never share targets; existing frozen validators remain unchanged",
            "output_policy": "Only successful wrapper-owned build/check stdout/stderr may be disposable; test/validation logs, worlds, evidence and unknown remain preserved"}


def warnings(data, config, retained_runs=0):
    gib = 1024 ** 3
    values = {"repository": data["total_bytes"],
              "compiler_candidates": data["maximum_safe_recovery_bytes"],
              "unknown": data["classification_bytes"]["UNKNOWN"], "retained_runs": retained_runs}
    messages = [f"{key}: {value / gib:.2f} GiB exceeds {config['warning_gib'][key]} GiB"
                for key, value in values.items() if value > config["warning_gib"][key] * gib]
    if data["disk_free_bytes"] < config["minimum_free_gib"] * gib:
        messages.append("Available disk space is below configured minimum")
    return messages


def report_storage(root):
    """Include maintenance receipts in usage without recursively hashing self."""
    folder = m.safe_path(root, m.REPORT)
    pending = [folder] if folder.exists() else []
    size = count = 0
    while pending:
        with os.scandir(pending.pop()) as entries:
            for entry in entries:
                info = entry.stat(follow_symlinks=False)
                if entry.is_symlink() or getattr(info, "st_file_attributes", 0) & 0x400:
                    continue
                if entry.is_dir(follow_symlinks=False):
                    pending.append(Path(entry.path))
                elif entry.is_file(follow_symlinks=False):
                    size += info.st_size
                    count += 1
    return size, count


def execute(root, spec):
    if m.processes(root)["blockers"]:
        raise ValueError("Other development activity detected")
    # Metadata may grow, but Cargo roots never depend on time, attempt or revision.
    # Keep every failed/partial attempt; successful logs get an explicit receipt.
    source = m.run(root, "git", "rev-parse", "HEAD")
    status = m.run(root, "git", "status", "--short")
    def source_snapshot():
        paths = m.run(root, "git", "ls-files", "--cached", "--others", "--exclude-standard").splitlines()
        return {name: m.digest(m.safe_path(root, name)) for name in paths}
    before_files = source_snapshot()
    key = hashlib.sha256(json.dumps([source, status, before_files, spec], sort_keys=True).encode()).hexdigest()[:20]
    parent = m.safe_path(root, f"target/development-runs/{spec['action']}-{spec['workflow']}/{key}")
    parent.mkdir(parents=True, exist_ok=True)
    number = 1
    while (parent / f"attempt-{number:04}").exists():
        number += 1
    attempt = parent / f"attempt-{number:04}"
    logs = attempt / "logs"
    logs.mkdir(parents=True)
    env = os.environ.copy()
    env.update(spec["environment"])
    # Inherited wrappers call frozen children with their own explicit targets.
    started = datetime.datetime.now(datetime.timezone.utc).isoformat()
    command = [str(attempt / "worlds") if arg == "{campaign}" else arg for arg in spec["command"]]
    with (logs / "stdout.log").open("xb") as stdout, (logs / "stderr.log").open("xb") as stderr:
        result = subprocess.run(command, cwd=root, env=env, stdout=stdout, stderr=stderr, check=False)
    after_source = m.run(root, "git", "rev-parse", "HEAD")
    after_status = m.run(root, "git", "status", "--short")
    verified = result.returncode == 0 and after_source == source and after_status == status and before_files == source_snapshot()
    disposable = verified and spec["action"] in ("build", "check")
    receipt = {"schema": "eldoria-development-run/v1", "plan": spec, "revision": source,
               "source_content_sha256": hashlib.sha256(json.dumps(before_files, sort_keys=True).encode()).hexdigest(),
               "executed_command": command,
               "git_status": status, "started_utc": started, "exit_code": result.returncode,
               "classification": "DISPOSABLE TEST OUTPUT" if disposable else "PRESERVE",
               "verification": "Successful build/check and unchanged source; operational logs only" if disposable else "Test/validation evidence, failure, interruption or source changes; preserve",
               "source_stable_success": verified,
               "log_directory": logs.relative_to(root).as_posix(),
               "files": {p.name: {"bytes": p.stat().st_size, "sha256": m.digest(p)} for p in logs.iterdir()},
               "unique_worlds_deleted": False, "cleanup_is_optional": True}
    if (attempt / "worlds").exists():
        receipt["campaign_output"] = {"path": (attempt / "worlds").relative_to(root).as_posix(),
                                      "classification": "PRESERVE", "reason": "Contains saved-world histories and process evidence; never eligible for generic cleanup"}
    m.write_json(attempt / "receipt.json", receipt)
    if disposable:
        registry = m.safe_path(root, "target/storage-cleanup/verified-runs")
        registry.mkdir(parents=True, exist_ok=True)
        receipt["receipt_path"] = (attempt / "receipt.json").relative_to(root).as_posix()
        receipt["receipt_sha256"] = m.digest(attempt / "receipt.json")
        m.write_json(registry / f"{spec['action']}-{spec['workflow']}-{key}-{number:04}.json", receipt)
    print(json.dumps(receipt, indent=2))
    print("Optional next step: python -B tools/storage-maintenance/maintain.py --output target/storage-cleanup/NEW-audit.json")
    print("No cleanup performed. Saved worlds and outputs created by child validators remain preserved.")
    return result.returncode


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("plan", "run", "report"), nargs="?", default="report")
    parser.add_argument("--workflow", default="root")
    parser.add_argument("--action", choices=("build", "check", "test", "validate"), default="build")
    parser.add_argument("--profile", choices=("debug", "release"), default="release")
    parser.add_argument("--config", default=str(Path(__file__).with_name("lifecycle.json")))
    parser.add_argument("--json-output", help="Optional JSON report under target/storage-cleanup")
    args = parser.parse_args()
    root = m.root_path(Path(__file__).resolve().parents[2])
    if args.operation == "report":
        config_path = m.safe_path(root, str(Path(args.config).resolve().relative_to(root)))
        config = json.loads(config_path.read_text(encoding="utf-8"))
        data = m.audit(root)
        report_bytes, report_count = report_storage(root)
        inventory_bytes = data["total_bytes"]
        data["total_bytes"] += report_bytes
        data["file_count"] += report_count
        data["classification_bytes"]["PRESERVE"] += report_bytes
        runs = root / "target/development-runs"
        run_bytes = sum(p.stat().st_size for p in runs.rglob("*") if p.is_file()) if runs.exists() else 0
        result = {k: data[k] for k in ("total_bytes", "file_count", "classification_bytes", "maximum_safe_recovery_bytes", "disk_free_bytes", "nested_targets", "process_inspection")}
        result["warnings"] = warnings(data, config, run_bytes)
        result["thresholds"] = config
        result["inventory_bytes_excluding_reports"] = inventory_bytes
        result["maintenance_report_bytes"] = report_bytes
        result["largest_groups"] = data["groups"][:20]
        if args.json_output:
            p = m.safe_path(root, args.json_output)
            if p.parent != root / m.REPORT:
                raise ValueError("JSON reports belong under target/storage-cleanup")
            p.parent.mkdir(parents=True, exist_ok=True)
            m.write_json(p, result)
        print(json.dumps(result, indent=2))
        return 0
    choices = VALIDATIONS if args.action == "validate" else PACKAGES
    if args.workflow not in choices:
        parser.error("Workflow must be one of: " + ", ".join(choices))
    spec = plan(root, args.workflow, args.action, args.profile)
    if args.operation == "plan":
        print(json.dumps(spec, indent=2))
        return 0
    return execute(root, spec)


if __name__ == "__main__":
    raise SystemExit(main())
