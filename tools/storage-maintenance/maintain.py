"""Opt-in Windows storage maintenance. Audit by default; never remove world data."""

import argparse
import collections
import contextlib
import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys


SCHEMA = "eldoria-storage-maintenance/v1"
CATEGORIES = ("incremental", "compilation", "verified-logs")
REPORT = "target/storage-cleanup"
PROTECTED = {"src", "experiments", "reinforcement", "docs", "research", "tests",
             "examples", ".git"}
SUFFIXES = {".d", ".rlib", ".rmeta", ".exe", ".pdb", ".dll", ".exp", ".lib", ".o"}


def run(root, *args):
    return subprocess.check_output(args, cwd=root, text=True, encoding="utf-8").strip()


def root_path(value):
    root = Path(value).resolve(strict=True)
    if Path(run(root, "git", "rev-parse", "--show-toplevel")).resolve() != root:
        raise ValueError("Specify the actual repository root")
    if not all((root / p).exists() for p in ("AGENTS.md", "Cargo.toml", "experiments", "docs")):
        raise ValueError("Not an Eldoria workspace")
    return root


def safe_path(root, relative):
    rel = Path(relative)
    if rel.is_absolute() or not rel.parts or any(x in ("..", ".git") for x in rel.parts):
        raise ValueError(f"Unsafe relative path: {relative}")
    path = root / rel
    if not path.resolve().is_relative_to(root) or path.resolve() == root:
        raise ValueError(f"Outside workspace: {relative}")
    current = root
    for part in rel.parts:
        current /= part
        if current.is_symlink() or current.is_junction():
            raise ValueError(f"Reparse point: {current}")
        if current.exists() and current.lstat().st_file_attributes & 0x400:
            raise ValueError(f"Reparse point: {current}")
    return path


def identity(path):
    s = path.lstat()
    if not stat.S_ISREG(s.st_mode) or getattr(s, "st_file_attributes", 0) & 0x400:
        raise ValueError(f"Not an ordinary file: {path}")
    return [s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns, s.st_nlink]


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def scan(root):
    files, dirs, links = {}, [], []
    pending = [root]
    while pending:
        base = pending.pop()
        rel = base.relative_to(root).as_posix()
        dirs.append(rel)
        if rel == REPORT:
            continue
        with os.scandir(base) as entries:
            for entry in entries:
                p = base / entry.name
                s = entry.stat(follow_symlinks=False)
                if getattr(s, "st_file_attributes", 0) & 0x400 or entry.is_symlink():
                    links.append(p.relative_to(root).as_posix())
                elif entry.is_dir(follow_symlinks=False):
                    pending.append(p)
                elif stat.S_ISREG(s.st_mode):
                    # Windows DirEntry.stat omits file index/link-count fields;
                    # lstat is required for trustworthy hardlink accounting.
                    files[p.relative_to(root).as_posix()] = identity(p)
                else:
                    raise ValueError(f"Unexpected file type: {p}")
    return files, dirs, links


def processes(root):
    """Fail closed for compiler/interpreter activity, including relative commands.

    Ignore only this maintenance process and its launcher ancestors. No processes
    are stopped. Unreadable potential development processes block all deletion.
    """
    if os.name != "nt":
        raise RuntimeError("Apply requires Windows process inspection")
    script = ("Get-CimInstance Win32_Process -ErrorAction Stop | "
              "Select-Object ProcessId,ParentProcessId,Name,ExecutablePath,CommandLine | "
              "ConvertTo-Json -Compress")
    rows = json.loads(run(root, "powershell", "-NoProfile", "-NonInteractive", "-Command", script))
    parents = {r["ProcessId"]: r["ParentProcessId"] for r in rows}
    own = set()
    pid = os.getpid()
    while pid and pid not in own:
        own.add(pid)
        pid = parents.get(pid)
    blockers = []
    for row in rows:
        if row["ProcessId"] in own:
            continue
        name = row["Name"].lower()
        cmd = row.get("CommandLine") or ""
        exe = row.get("ExecutablePath") or ""
        # Codex's system service has no repository execution role.
        relevant = (re.search(r"cargo|rustc|rust-analyzer|python|workbench|settlement|persistent.*world|material.*experience", name)
                    or str(root).lower() in (cmd + exe).lower()
                    or re.search(r"(?:cargo|rustc)(?:\.exe)?\s+(?:build|run|test|check|clippy|bench)", cmd))
        if relevant:
            blockers.append(row)
    return {"inspected_processes": len(rows), "blockers": blockers,
            "policy": "Global refusal for development processes; no termination; launcher ancestors excluded"}


def profile_valid(root, profile):
    p = safe_path(root, profile)
    # Only target profiles, never similarly named directories in source/evidence.
    parts = p.relative_to(root).parts
    if parts[0] in PROTECTED or "target" not in parts or p.name not in ("debug", "release"):
        return False
    if parts[0] != "target" and not (parts[0] in ("tools", "prototypes", "products")
                                          and len(parts) == 4 and parts[2] == "target"):
        return False
    if not ((p / ".cargo-lock").is_file() and (p / ".fingerprint").is_dir()
            and (p.parent / ".rustc_info.json").is_file()):
        return False
    info = json.loads((p.parent / ".rustc_info.json").read_text(encoding="utf-8"))
    if "rustc_fingerprint" not in info:
        return False
    for f in (p / ".fingerprint").glob("*/*.json"):
        data = json.loads(f.read_text(encoding="utf-8"))
        if {"rustc", "target", "profile", "deps", "local"} <= data.keys():
            return True
    return False


def classify_candidate(root, relative, files, tracked):
    """Return evidence only for whole compiler-owned subtrees of known profiles."""
    p = safe_path(root, relative)
    if p.name == "logs" and relative.startswith("target/development-runs/"):
        return classify_logs(root, relative, files, tracked)
    kind = "incremental" if p.name == "incremental" else "compilation"
    if p.name not in ("incremental", "deps", "examples") or not profile_valid(root, p.parent.relative_to(root)):
        return None
    members = {k: v for k, v in files.items() if k.startswith(relative + "/")}
    if not members or any(k in tracked for k in members):
        return None
    if kind == "incremental":
        for k in members:
            tail = Path(k).relative_to(relative)
            if len(tail.parts) not in (2, 3) or not re.fullmatch(r"[a-zA-Z0-9_]+-[a-z0-9]+", tail.parts[0]):
                return None
            if len(tail.parts) == 2:
                if not re.fullmatch(r"s-[a-z0-9]+-[a-z0-9]+\.lock", tail.name):
                    return None
            elif (not re.fullmatch(r"s-[a-z0-9]+-[a-z0-9]+-[a-z0-9]+", tail.parts[1])
                  or not (re.fullmatch(r"[a-z0-9]+\.o", tail.name)
                          or tail.name in {"dep-graph.bin", "query-cache.bin", "work-products.bin", "metadata.rmeta"})):
                return None
        reason = "Cargo markers + Rust fingerprint JSON + exact rustc incremental layout and file allowlist"
    else:
        dep_names = {Path(k).stem for k in members if k.endswith(".d")}
        if not dep_names:
            return None
        for k in members:
            f = Path(k)
            if f.parent.as_posix() != relative or f.suffix not in SUFFIXES:
                return None
            stem = f.stem.removeprefix("lib")
            if f.suffix in (".exp", ".lib"):
                stem = stem.removesuffix(".dll")
            if f.suffix == ".o":
                stem = f.name.split(".", 1)[0]
                if not f.name.endswith(".rcgu.o"):
                    return None
            if stem not in dep_names and f.stem not in dep_names:
                return None
            if f.suffix == ".d":
                data = (root / k).read_text(encoding="utf-8")
                if ".rs" not in data or ": " not in data:
                    return None
        reason = "Cargo markers + Rust fingerprint JSON + flat compiler artifact allowlist + matching Rust .d dependencies"
    return {"category": kind, "reason": reason,
            "regeneration": "Preserved Cargo.toml/Cargo.lock and Rust .d source references; cargo build/test --locked with this profile's original --manifest-path and --target-dir. Keep 026 v1/C1 targets disjoint."}


def classify_logs(root, relative, files, tracked):
    """Only wrapper-owned successful logs with two matching preserved receipts.

    No arbitrary simulation files or worlds may be registered through this path.
    """
    members = {k: v for k, v in files.items() if k.startswith(relative + "/")}
    if set(Path(k).name for k in members) != {"stdout.log", "stderr.log"}:
        return None
    if any(Path(k).parent.as_posix() != relative or k in tracked or v[-1] != 1 for k, v in members.items()):
        return None
    for registry in (root / REPORT / "verified-runs").glob("*.json"):
        record = json.loads(registry.read_text(encoding="utf-8"))
        if record.get("log_directory") != relative:
            continue
        receipt = safe_path(root, record["receipt_path"])
        if digest(receipt) != record["receipt_sha256"]:
            return None
        original = json.loads(receipt.read_text(encoding="utf-8"))
        if any(original.get(k) != record.get(k) for k in original):
            return None
        if record.get("schema") != "eldoria-development-run/v1" or record.get("exit_code") != 0 or record.get("classification") != "DISPOSABLE TEST OUTPUT":
            return None
        if record.get("plan", {}).get("action") not in ("build", "check"):
            return None  # never classify independent validation/test logs away
        for k in members:
            f = root / k
            if record["files"].get(f.name) != {"bytes": f.stat().st_size, "sha256": digest(f)}:
                return None
        return {"category": "verified-logs", "reason": "Successful source-stable wrapper command; exact stdout/stderr hashes bound by matching local and retained registry receipts",
                "regeneration": f"Command recorded in preserved {record['receipt_path']}; logs are operational output, not scientific acceptance evidence"}
    return None


def group_name(relative, candidates):
    for c in candidates:
        if relative.startswith(c + "/"):
            return c
    parts = Path(relative).parts
    if parts[0] == "target":
        return "/".join(parts[:2]) if len(parts) > 2 else "target/[root files]"
    if parts[0] in ("tools", "prototypes", "products"):
        return "/".join(parts[:2])
    return parts[0] if len(parts) > 1 else "[root files]"


def write_json(path, data):
    # Exclusive creation: reports and receipts are never silently overwritten.
    with path.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, indent=2)
        f.write("\n")


def audit(root, output=None, cache=None):
    files, dirs, links = scan(root)
    tracked = set(run(root, "git", "ls-files").splitlines())
    activity = processes(root)
    candidates = {}
    for d in dirs:
        if Path(d).name in ("incremental", "deps", "examples", "logs") and "target" in Path(d).parts:
            evidence = classify_candidate(root, d, files, tracked)
            if evidence and not any(x == d or x.startswith(d + "/") for x in links):
                candidates[d] = evidence
    # Rust incremental compilation hardlinks object files between sessions.
    # Every alias must be accounted for inside this workspace. Aliases outside
    # eligible subtrees are preserved byte-for-byte; their expected link-count
    # changes are recorded and checked. Never follow an unseen external alias.
    all_aliases = collections.Counter(tuple(v[:2]) for v in files.values())
    while True:
        owners = {k: c for c in candidates for k in files if k.startswith(c + "/")}
        rejected = {c for k, c in owners.items() if all_aliases[tuple(files[k][:2])] != files[k][-1]}
        if not rejected:
            break
        for c in rejected:
            del candidates[c]
    groups = {}
    for k, ident in files.items():
        g = group_name(k, candidates)
        if g not in groups:
            c = candidates.get(g)
            classification = ("DISPOSABLE TEST OUTPUT" if c["category"] == "verified-logs" else "REBUILDABLE") if c else "PRESERVE"
            reason = c["reason"] if c else "Source, evidence, saved state, observations or conservative preservation outside eligible compiler subtrees"
            if not c and k.startswith("target/"):
                classification = "UNKNOWN"
                reason = "Not independently proven disposable; may contain unique research output, receipts or saved worlds"
                if re.search(r"world|session|process|recovery|workbench-runs|notebook|observer-.*smoke", g):
                    classification = "PRESERVE"
                    reason = "World/session/observation or process evidence retained in full, including referenced receipt data"
            if c and activity["blockers"]:
                classification = "ACTIVE"
                reason = "Conservative global development-process blocker"
            absolute = root if g == "[root files]" else root / "target" if g == "target/[root files]" else root / g
            groups[g] = {"absolute_path": str(absolute), "relative_path": g,
                         "bytes": 0, "file_count": 0, "classification": classification,
                         "reason": reason, "category": c["category"] if c else None,
                         "source_or_regeneration_reference": c["regeneration"] if c else "Preserved in place; see docs/architecture-map.md and continuation-checkpoint.md",
                         "tracked_files": 0, "process_using_directory": "possible" if activity["blockers"] else "none detected",
                         "unique_data_may_be_present": not bool(c),
                         "proposed_action": "delete exact audited files" if c and not activity["blockers"] else "preserve",
                         "risk": "low" if c else "unassessed; preserve"}
        groups[g]["bytes"] += ident[2]
        groups[g]["file_count"] += 1
        groups[g]["tracked_files"] += k in tracked
    totals = collections.Counter()
    for g in groups.values():
        totals[g["classification"]] += g["bytes"]
    for name in ("REBUILDABLE", "DISPOSABLE TEST OUTPUT", "PRESERVE", "ACTIVE", "UNKNOWN"):
        totals[name] += 0
    data = {"schema": SCHEMA, "root": str(root), "revision": run(root, "git", "rev-parse", "HEAD"),
            "git_status": run(root, "git", "status", "--short"),
            "created_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "disk_free_bytes": shutil.disk_usage(root).free,
            "total_bytes": sum(v[2] for v in files.values()), "file_count": len(files),
            "classification_bytes": dict(totals), "maximum_safe_recovery_bytes": totals["REBUILDABLE"] + totals["DISPOSABLE TEST OUTPUT"],
            "process_inspection": activity, "reparse_points_preserved": links,
            "excluded": REPORT + " (maintenance reports only; no deletion eligibility)",
            "nested_targets": [d for d in dirs if Path(d).name == "target"],
            "largest_files": sorted(([v[2], k] for k, v in files.items()), reverse=True)[:30],
            "groups": sorted(groups.values(), key=lambda g: -g["bytes"]),
            "candidates": [{"relative_path": c, **e,
                            "files": {k: v for k, v in files.items() if k.startswith(c + "/")}}
                           for c, e in candidates.items() if not activity["blockers"]]}
    eligible_links = collections.Counter(tuple(v[:2]) for c in data["candidates"] for v in c["files"].values())
    unique = {tuple(v[:2]): v[2] for c in data["candidates"] for v in c["files"].values() if eligible_links[tuple(v[:2])] == v[-1]}
    data["unique_candidate_file_bytes"] = sum(unique.values())
    candidate_ids = set(eligible_links)
    data["preserved_hardlink_aliases"] = [k for k, v in files.items() if tuple(v[:2]) in candidate_ids and k not in owners]
    if output:
        output = safe_path(root, output)
        if output.parent != root / REPORT:
            raise ValueError("Reports must be directly under target/storage-cleanup")
        output.parent.mkdir(parents=True, exist_ok=True)
        print("Hashing preserved files for post-cleanup integrity checks...", flush=True)
        eligible = {k for c in data["candidates"] for k in c["files"]}
        previous = cache.get("preserved", {}) if cache else {}
        data["hash_cache_policy"] = "Reuse pinned earlier audit hash only when complete file identity is unchanged; apply verifies identities before each batch and fresh content hashes after deletion"
        data["preserved"] = {k: {"identity": v, "sha256": previous[k]["sha256"] if k in previous and previous[k]["identity"] == v else digest(root / k)} for k, v in files.items()
                             if k not in eligible and not k.startswith(".git/")}
        write_json(output, data)
        lines = ["# Storage cleanup dry run", "", f"Revision: `{data['revision']}`",
                 f"Measured logical bytes: {data['total_bytes']:,}; files: {len(files):,}.",
                 f"Maximum safe recovery: {data['maximum_safe_recovery_bytes']:,} bytes.",
                 "Only compiler subtrees are eligible. No experimental output is disposable.",
                 "", "| Exact group | Bytes | Files | Class | Action |", "|---|---:|---:|---|---|"]
        lines += [f"| `{g['relative_path']}` | {g['bytes']} | {g['file_count']} | {g['classification']} | {g['proposed_action']} |" for g in data["groups"]]
        with output.with_suffix(".md").open("x", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
        print("Manifest SHA256:", digest(output), flush=True)
    return data


def verify_preserved(root, manifest, removed_aliases=None):
    removed_aliases = removed_aliases or {}
    hashed = {}
    for k, expected in manifest["preserved"].items():
        p = safe_path(root, k)
        adjusted = expected["identity"].copy()
        adjusted[-1] -= removed_aliases.get(tuple(adjusted[:2]), 0)
        if identity(p) != adjusted:
            raise ValueError(f"Preserved file changed: {k}")
        key = tuple(adjusted[:5])
        if key not in hashed:
            hashed[key] = digest(p)
        if hashed[key] != expected["sha256"]:
            raise ValueError(f"Preserved content changed: {k}")


@contextlib.contextmanager
def cargo_locks(root, candidates):
    import msvcrt
    handles = []
    try:
        for rel in sorted({str(Path(c["relative_path"]).parent / ".cargo-lock") for c in candidates if c["category"] != "verified-logs"}):
            f = safe_path(root, rel).open("r+b")
            handles.append(f)
            # Windows Cargo uses a whole-file exclusive lock. Locking byte zero
            # conflicts with that lock; no file data is changed or truncated.
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        yield
    finally:
        for f in handles:
            f.close()


def apply(root, manifest_path, expected_hash, categories):
    manifest_path = safe_path(root, manifest_path)
    if manifest_path.parent != root / REPORT or digest(manifest_path) != expected_hash:
        raise ValueError("Wrong manifest location or SHA256")
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    if data["schema"] != SCHEMA or data["root"] != str(root) or data["revision"] != run(root, "git", "rev-parse", "HEAD"):
        raise ValueError("Wrong schema, workspace or revision")
    if not data.get("preserved") or not manifest_path.with_suffix(".md").exists():
        raise ValueError("Complete JSON and readable dry run required")
    if run(root, "git", "status", "--short") != data["git_status"]:
        raise ValueError("Git status changed since audit")
    selected = [c for c in data["candidates"] if c["category"] in categories]
    if not selected:
        raise ValueError("No eligible candidates in selected categories")
    # Validate the entire selection before the first mutation. Never trust a
    # hand-edited classification or a directory name from the manifest.
    current, _, links = scan(root)
    tracked = set(run(root, "git", "ls-files").splitlines())
    for c in selected:
        rel = c["relative_path"]
        if any(x == rel or x.startswith(rel + "/") for x in links):
            raise ValueError("Reparse point inside candidate")
        evidence = classify_candidate(root, rel, current, tracked)
        if not evidence or evidence != {k: c[k] for k in evidence}:
            raise ValueError(f"Not eligible: {rel}")
        actual = {k: v for k, v in current.items() if k.startswith(rel + "/")}
        if actual != c["files"]:
            raise ValueError(f"Candidate changed: {rel}")
    for k, expected in data["preserved"].items():
        if identity(root / k) != expected["identity"]:
            raise ValueError(f"Preserved file changed since audit: {k}")
    receipt_path = manifest_path.with_name(manifest_path.stem + "-deletions.jsonl")
    # Exclusive receipt prevents accidental repeat/resume against a stale audit.
    with receipt_path.open("x", encoding="utf-8") as log, contextlib.ExitStack() as locks:
        locks.enter_context(cargo_locks(root, selected))
        def record(row):
            log.write(json.dumps(row) + "\n")
            log.flush()
            os.fsync(log.fileno())
        record({"manifest_sha256": expected_hash, "categories": sorted(categories),
                "free_bytes_before": shutil.disk_usage(root).free})
        removed = count = 0
        removed_aliases = collections.Counter()
        ordered = sorted(selected, key=lambda c: c["category"] != "incremental")
        for index, c in enumerate(ordered):
            if processes(root)["blockers"]:
                raise ValueError("Development activity detected; stopping")
            rel = c["relative_path"]
            p = safe_path(root, rel)
            for k, expected in c["files"].items():
                file = safe_path(root, k)
                adjusted = expected.copy()
                adjusted[-1] -= removed_aliases[tuple(expected[:2])]
                if identity(file) != adjusted:
                    raise ValueError(f"File changed immediately before deletion: {k}")
                record({"intent": k, "identity": expected, "bytes": expected[2]})
                file.unlink()  # exact files only; never a recursive/wildcard delete
                removed_aliases[tuple(expected[:2])] += 1
                record({"removed": k, "bytes": expected[2]})
                removed += expected[2]
                count += 1
            for base, ds, fs in os.walk(p, topdown=False, followlinks=False):
                safe_path(root, str(Path(base).relative_to(root))).rmdir()
            print(f"Removed {rel}; cumulative {removed:,} logical bytes", flush=True)
            record({"subtree_complete": rel})
            # One deletion batch per category, not one expensive whole-workspace
            # integrity pass per tiny compiler directory.
            if index + 1 < len(ordered) and ordered[index + 1]["category"] == c["category"]:
                continue
            if run(root, "git", "status", "--short") != data["git_status"]:
                raise ValueError("Unexpected Git change after batch")
            for name in ("src", "experiments", "docs", "examples", "tests", "Cargo.toml", "Cargo.lock", "AGENTS.md", ".git"):
                if not (root / name).exists():
                    raise ValueError(f"Protected path missing: {name}")
            # Check identity of every preserved file after each batch; full hashes
            # in the audit and after all batches provide byte verification.
            for k, expected in data["preserved"].items():
                adjusted = expected["identity"].copy()
                adjusted[-1] -= removed_aliases[tuple(adjusted[:2])]
                if identity(root / k) != adjusted:
                    raise ValueError(f"Preserved file changed after batch: {k}")
            activity = processes(root)
            if activity["blockers"]:
                raise ValueError("Development activity after batch; stopping")
            record({"batch_complete": c["category"], "protected_identities_unchanged": True,
                    "git_status_unchanged": True, "process_blockers": 0})
        # Windows byte locks also block reads from another handle in this same
        # process. Deletion is finished: release locks before hashing retained
        # .cargo-lock files. The receipt remains open throughout verification.
        locks.close()
        verify_preserved(root, data, removed_aliases)
        final, _, _ = scan(root)
        result = {"complete": True, "removed_bytes": removed, "removed_files": count,
                  "remaining_measured_bytes": sum(v[2] for v in final.values()),
                  "free_bytes_after": shutil.disk_usage(root).free,
                  "preserved_files_sha256_verified": len(data["preserved"]),
                  "git_status": run(root, "git", "status", "--short")}
        record(result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=str(Path(__file__).resolve().parents[2]))
    parser.add_argument("--output", help="Write a complete dry-run JSON and Markdown report inside target/storage-cleanup")
    parser.add_argument("--apply", action="store_true", help="Explicitly delete only an unchanged audited plan")
    parser.add_argument("--manifest")
    parser.add_argument("--manifest-sha256")
    parser.add_argument("--category", action="append", choices=CATEGORIES)
    parser.add_argument("--reuse-audit", help="Optional previous complete audit for unchanged-file hashes only")
    parser.add_argument("--reuse-sha256", help="Required SHA256 pin for --reuse-audit")
    args = parser.parse_args()
    root = root_path(args.root)
    if args.apply:
        if not (args.manifest and args.manifest_sha256 and args.category) or args.output or args.reuse_audit or args.reuse_sha256:
            parser.error("Apply requires --manifest, --manifest-sha256 and --category; no --output")
        result = apply(root, args.manifest, args.manifest_sha256, set(args.category))
    else:
        if args.manifest or args.manifest_sha256 or args.category:
            parser.error("Cleanup options require explicit --apply")
        cache = None
        if args.reuse_audit:
            p = safe_path(root, args.reuse_audit)
            if p.parent != root / REPORT or digest(p) != args.reuse_sha256:
                raise ValueError("Previous audit location or SHA256 differs")
            cache = json.loads(p.read_text(encoding="utf-8"))
            if cache["schema"] != SCHEMA or cache["root"] != str(root) or cache["revision"] != run(root, "git", "rev-parse", "HEAD"):
                raise ValueError("Previous audit schema/root/revision differs")
        elif args.reuse_sha256:
            parser.error("--reuse-sha256 requires --reuse-audit")
        data = audit(root, args.output, cache)
        result = {k: data[k] for k in ("revision", "total_bytes", "file_count", "classification_bytes", "maximum_safe_recovery_bytes", "process_inspection")}
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
