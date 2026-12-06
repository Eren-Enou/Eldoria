# Development artifact storage and optional maintenance

This workflow is headless, opt-in and separate from simulation execution. It never
automatically deletes files or schedules deletion. Scientific protection, saved
worlds, human notes and active work take precedence over storage targets.

## Local cleanup record â€” November 30, 2026

The actual Windows workspace is `C:\Users\Aaron\Eldoria`, repository
`Eren-Enou/Eldoria`, starting revision `ca47a576a97022a64a942a4409dba743d9119d2a`.
Git was clean. The initial read-only inventory measured **84,070,504,441 logical
bytes / 78.30 GiB**, 106,207 files, including Git metadata. Its largest roots were
`target/` 68,885,343,199 bytes, `tools/` 7,696,602,840, `prototypes/` 6,846,266,530
and `experiments/` 433,616,233. There were no enumeration errors or reparse points.
These are measured local Windows files, not an isolated cloud checkout.

Largest initial directories included `target/debug` 14,105,594,194 bytes,
`tools/workbench/target` 7,314,800,971, `target/recovery-validation` 5,196,024,461,
`prototypes/persistent-world/target` 3,942,142,920, `target/material-experience`
3,481,882,604 and `target/material-preparation` 3,264,418,911.

The completed cleanup removed **46,556,863,569 logical bytes in 53,219 files**,
across 62 exact compiler subtrees. Observed free disk space increased by
**42,338,119,680 bytes (42.34 GB)** through retained-content verification. After
two controlled rebuild checks, the observed increase was **42,295,193,600 bytes
(42.30 GB)**. These free-space deltas can include unrelated Windows disk activity;
they are distinct from the exact file-removal byte count. No research output or
saved world was deleted.

The final measured inventory was **37,704,887,622 logical bytes**, plus about
92.42 MB of maintenance reports: **37.80 GB / 35.20 GiB** locally retained. Report
and commit metadata added afterward are small additional bytes. The exact plans
and append-only file deletion records remain locally under `target/storage-cleanup/`,
outside all deletion targets. The [compact validation receipt](storage-maintenance-validation.json)
preserves counts, exact directory totals, code/log hashes and validation scope.

The first audit was refreshed after refining compiler hardlink accounting and
finishing the maintenance source. No deletion used that stale first plan. The
executed final manifest SHA256 is
`61e8fbb54b6763244fe727bdf3205d31d5fc0e47d5b7fb64288658c6f0545b87`.

## Why storage accumulated

Several independent Rust packages built both debug and release profiles, sometimes
in both their nested default target and an explicit research/acceptance target.
`tools/workbench/target` and the two persistent prototype targets alone occupied
14,160,069,500 logical bytes. Debug object libraries, examples and incremental
sessions dominate many profiles. Rust also hardlinks object files between sessions:
directory-size sums count aliases repeatedly and overstate recoverable disk space.

The workbench already uses stable `target/{runner}` paths in
`tools/workbench/src/execution.rs::arguments`. `examples/support/validate027.py`
already builds in `target/material-experience` and owns a scoped temporary replay
directory. These existing conventions should be reused, not replaced with fresh
Cargo roots for every run.

`examples/support/validate_persistent_delayed_work.py` requires a new output
directory and intentionally retains complete worlds, recovery branches, corruption
fixtures and receipts. The old persistent C1 campaign alone is 2,905,688,783 bytes;
its committed process receipt names that directory and hashes files inside it.
Recovery, material and workbench campaigns also retain unique world state. This
cleanup does not treat campaign completion as sufficient grounds to delete worlds.
Large ignored `.jsonl` histories and validation logs remain valuable unless their
particular provenance and retention requirements are established.

## Read-only reporting and warnings

Run from the repository root:

```powershell
python -B tools/storage-maintenance/lifecycle.py report
python -B tools/storage-maintenance/lifecycle.py report --json-output target/storage-cleanup/usage-NEW.json
python -B tools/storage-maintenance/maintain.py
```

The first command reports usage, largest groups, nested targets, classifications,
process blockers and warnings without writing files. JSON output is opt-in and
refuses to overwrite an existing report. Sizes are logical bytes; actual free-space
changes are reported separately after cleanup.

Thresholds are configurable in `tools/storage-maintenance/lifecycle.json`, or a
repository-local configuration passed with `--config`: repository 45 GiB, eligible
compiler output 20 GiB, unknown target content 15 GiB, retained wrapper runs 2 GiB,
and minimum free disk 15 GiB. Warnings are advisory. They never authorize deletion.

## Stable headless build and validation entry point

```powershell
# Plan only: no build, writes or cleanup.
python -B tools/storage-maintenance/lifecycle.py plan --workflow observer --action check --profile debug
# Explicitly run with stable Cargo targets and a retained execution receipt.
python -B tools/storage-maintenance/lifecycle.py run --workflow observer --action check --profile debug
python -B tools/storage-maintenance/lifecycle.py run --workflow 027 --action validate
python -B tools/storage-maintenance/lifecycle.py run --workflow 026-isolated --action validate
python -B tools/storage-maintenance/lifecycle.py run --workflow foundation --action validate
```

These are wrappers over existing commands; frozen validators, sources, scientific
outcomes and source locks are unchanged. Full validation remains expensive and
must only be run when appropriate to the task. The wrapper does not substitute a
cached receipt for required validation. Logs stream to the run's `logs/` directory;
inspect them if the command fails. A failed or interrupted run remains preserved.

| Workflow | Reused Cargo target |
|---|---|
| root, archive/foundation validation | `target` |
| 026-v1 | `target/026-v1-isolated` |
| 026-c1 | `target/026-c1-isolated` |
| 026-isolated validation | Both preceding roots, always disjoint |
| 027 | `target/material-experience` |
| continuous / activity / material | `target/continuous-world`, `target/activity-valuation`, `target/material-preparation-observer2` |
| persistent026 | `target/persistent-delayed-work-world` |
| persistent / persistent-material | Their existing nested prototype `target` |
| workbench / portable | Their existing nested tool `target` |
| settlement / observer | `target/settlement`, `target/settlement-observer` |
| settlement-renewal | `target/settlement` (distinct package/binary, no per-world target) |
| settlement-discovery | `target/settlement` (distinct V4 package/binary, Fixed-first research gate) |

The complete executable map is `lifecycle.py::PACKAGES` / `VALIDATIONS`. Build,
check and test use `--locked -j 1`, explicit manifests and targets. Debug and release
share a host's target root but have separate profiles. Child validators retain
their explicit targets. An inherited `CARGO_TARGET_DIR` is replaced with the root
target for root-package children, never used to merge the 026 hosts.

**Never merge the 026 v1/C1 targets**, even when their generated Cargo host names
match. The source-preserving I1 transport in `verify026_c1_isolated.py` changes
exactly three counted paths and reverses them exactly. Its older shared-target
commands are historical evidence, not a cache-reuse recommendation. Do not edit
their frozen text, share those two roots, or copy one host binary into the other.

The optional `persistent026-process` validation workflow uses a fresh `worlds/`
directory inside its run attempt; first build `persistent026` in release mode.
That campaign can be large and is **PRESERVE**, including after successful exit.
It is not run as part of storage maintenance.

## Explicit lifecycle and optional cleanup after validation

Python 3.12 or later on Windows is required for the file/junction checks. Wrapper runs live in
`target/development-runs/{action}-{workflow}/{source-and-command-key}/attempt-NNNN`.
The key binds the revision, tracked/untracked source hashes, Git status and command;
attempts preserve separate successful and failed execution records. Target roots
never include the attempt, timestamp, source revision or process ID.

Successful build/check exit plus unchanged source hashes/revision/status classifies
only the wrapper's own `stdout.log` and `stderr.log` as **DISPOSABLE TEST OUTPUT**. Their exact
sizes and hashes are recorded in a local receipt and a second retained registry
under `target/storage-cleanup/verified-runs`. This is operational verification, not
scientific acceptance. Actual evidence and worlds remain separately preserved.
Test and scientific validation logs are always **PRESERVE**, even after success.
Failure, interruption, altered logs or mismatched receipts prevent eligibility.

After an appropriate validation has passed, maintenance is an optional separate step:

```powershell
python -B tools/storage-maintenance/maintain.py --output target/storage-cleanup/plan-NEW.json
# Review plan-NEW.json and plan-NEW.md. Copy the printed manifest SHA256.
python -B tools/storage-maintenance/maintain.py --apply --manifest target/storage-cleanup/plan-NEW.json --manifest-sha256 PRINTED_SHA256 --category incremental --category compilation --category verified-logs
```

The default is always dry run. Choose only the categories desired. No wildcard
deletion, automatic retention timer or normal-runtime cleanup exists. Run a fresh
audit after source changes, builds or previous cleanup; reports and receipts use
exclusive creation and are never overwritten. Optional `--reuse-audit` plus its
`--reuse-sha256` pin can reuse earlier hashes only for identical complete file
identities. Deletion still freshly checks identities, and retained contents are
hashed after cleanup.

The deletion plan permits only:

- **REBUILDABLE:** exact `incremental`, `deps` or `examples` subtrees with Cargo lock
  markers, compiler metadata, parsed Rust fingerprint JSON, strict file/layout
  allowlists and matching Rust dependency files. Tracked files disqualify a subtree.
- **DISPOSABLE TEST OUTPUT:** successful wrapper-owned build/check log directories with both
  matching preserved receipts. Arbitrary output registration is unsupported.
- **PRESERVE / ACTIVE / UNKNOWN:** never eligible for deletion.

All hardlink aliases must be accounted for inside the workspace. Retained aliases
are preserved byte-for-byte; only their explicitly expected link counts may change.
Space is not claimed for a deleted alias whose data is still linked elsewhere.
Reparse points, changed identities/sizes, changed Git status/revision, altered
receipts and incomplete enumeration cause refusal. No data inside `experiments`,
source directories or Git metadata is eligible. `tools/` and `prototypes/` are
never recursively removed.

Before each compiler subtree, process inspection refuses development activity;
Cargo profile locks are held during deletion. Known compiler/interpreter processes,
repository executable paths/commands and unreadable potential development processes
block cleanup globally. No process is stopped. Ancestors launching this maintenance
command are excluded. This is conservative process/lock inspection, not a claim of
perfect system-wide handle visibility; avoid starting development during cleanup.

Deletion uses exact checked files, with durable intent/result records. Each category
batch verifies Git status, protected path existence and every retained file identity;
fresh retained SHA256 checks follow all batches. Stop on any unexpected result.
The reports directory itself is excluded from the cleanup audit's identity/hash
inventory to avoid hashing reports into themselves. The lifecycle usage report
counts its bytes as PRESERVE and includes them in repository warning thresholds.

## Expected retained usage and unavoidable growth

Compiler caches are reusable working storage, not frozen scientific evidence.
They regenerate from preserved manifests/lockfiles, Rust sources and dependencies:
use the wrapper plan for the owning package, original target and profile. Some
incremental rebuilds become full recompiles after cleanup. External Cargo registry
and toolchain caches are not touched. Availability of those dependencies/toolchain
is required for an offline rebuild; deletion is not a claim that the repository
alone vendors every dependency.

Retained evidence, receipts and real world histories have no automatic size cap.
Objective observer histories, complete checkpoints, corruption fixtures and new
world sessions grow with the actual work. Failed campaign logs remain until a
separate evidence review. Small wrapper attempt receipts also accumulate; their
2 GiB warning calls attention to growth without automatically deleting records.
There is no guarantee of a fixed repository size after arbitrary new experiments.

Use stable host targets rather than per-test Cargo roots, avoid duplicate ad hoc
debug/release builds, review warning reports after validated work, and optionally
remove verified caches/logs. Keep saved worlds and human notebooks in clearly
owned persistent locations. Do not configure a global target that collapses
mandatory source-isolated hosts. Do not regenerate original archives to save space.

## Verification and limitations

Safety regressions: `python -B tools/storage-maintenance/test_maintain.py`.
Lifecycle/reuse regressions: `python -B tools/storage-maintenance/test_lifecycle.py`.
The latter repeats identical development/validation plans, exercises repeated
wrapper execution and checks stable targets, 026 isolation, configurable warnings,
successful-log registration, changed-log refusal and failed-run preservation.

This maintenance change does not alter Rust simulation behavior, defaults, policy,
persistence schemas, scientific evidence or source locks. Full scientific campaigns
and benchmarks are inappropriate merely to validate file cleanup; unchanged-source
validation receipts and fresh source/custody identities remain authoritative within
their recorded scopes. Detailed execution results and skipped checks follow below.

## Completed cleanup classification and exact removals

The final dry run included the newly added maintenance sources and guide, totaling
84,070,565,910 logical bytes. Categories were non-overlapping:

| Classification | Logical bytes |
|---|---:|
| REBUILDABLE | 46,556,863,569 |
| DISPOSABLE TEST OUTPUT | 0 |
| PRESERVE | 18,514,586,308 |
| ACTIVE | 0 |
| UNKNOWN | 18,999,116,033 |

PRESERVE includes sources, scientific evidence, saved worlds and conservative holds;
it does not mean every retained byte is a protected scientific artifact. Unique
eligible file data was 42,344,294,483 bytes after accounting for hardlinks. There
were 87 retained aliases whose expected link counts changed without changing bytes.
No experimental data was classified disposable. Both category batches passed
Git/status, protected-path, retained-identity and process checks.

| Exact compiler subtree removed | Logical bytes removed |
|---|---:|
| `prototypes/persistent-material-world/target/debug/deps` | 947,373,162 |
| `prototypes/persistent-world/target/debug/deps` | 801,094,890 |
| `prototypes/persistent-world/target/debug/examples` | 4,278 |
| `prototypes/persistent-world/target/release/deps` | 1,000,949,158 |
| `prototypes/persistent-world/target/release/examples` | 35,227,210 |
| `target/026-c1-isolated/release/deps` | 269,316,971 |
| `target/026-v1-isolated/release/deps` | 266,985,995 |
| `target/activity-valuation/debug/deps` | 730,925,030 |
| `target/activity-valuation/debug/incremental` | 668,630,917 |
| `target/activity-valuation/release/deps` | 316,204,745 |
| `target/continuous-world/debug/deps` | 821,619,416 |
| `target/continuous-world/debug/examples` | 77,862,991 |
| `target/continuous-world/debug/incremental` | 1,365,127,834 |
| `target/continuous-world/release/deps` | 300,241,543 |
| `target/continuous-world/release/examples` | 4,386,007 |
| `target/debug/deps` | 2,824,304,551 |
| `target/debug/examples` | 5,276,772,672 |
| `target/debug/incremental` | 5,906,619,030 |
| `target/delayed-work-valuation/release/deps` | 348,193,725 |
| `target/diagnostic025-build/release/deps` | 264,404,815 |
| `target/material-experience/debug/deps` | 918,470,711 |
| `target/material-experience/debug/incremental` | 2,031,964,589 |
| `target/material-experience/release/deps` | 269,878,739 |
| `target/material-preparation-observer2/debug/deps` | 912,955,777 |
| `target/material-preparation-observer2/debug/incremental` | 974,849,763 |
| `target/material-preparation-observer2/release/deps` | 337,373,966 |
| `target/material-preparation/debug/deps` | 918,547,934 |
| `target/material-preparation/debug/incremental` | 1,864,859,962 |
| `target/material-preparation/release/deps` | 268,232,021 |
| `target/persistent-delayed-work-world/debug/deps` | 153,549,172 |
| `target/persistent-delayed-work-world/debug/incremental` | 410,780,307 |
| `target/persistent-delayed-work-world/release/deps` | 357,233,842 |
| `target/persistent-static/release/deps` | 921,052,079 |
| `target/phase2-foundation/release/deps` | 233,193,423 |
| `target/phase2-foundation/release/examples` | 10,193,453 |
| `target/portable-engine/release/deps` | 290,471,851 |
| `target/portable-static/release/deps` | 773,394,995 |
| `target/release/deps` | 245,696,773 |
| `target/release/examples` | 305,063,599 |
| `target/settlement-observer/debug/deps` | 1,634,367,753 |
| `target/settlement-observer/debug/examples` | 100,305,885 |
| `target/settlement-observer/debug/incremental` | 401,894,032 |
| `target/settlement-observer/release/deps` | 593,507,495 |
| `target/settlement-observer/release/examples` | 4,109,533 |
| `target/settlement/debug/deps` | 455,302,510 |
| `target/settlement/debug/incremental` | 317,560,556 |
| `target/settlement/release/deps` | 217,956,918 |
| `target/workbench-core-acceptance/debug/deps` | 166,016,146 |
| `target/workbench-core-acceptance/debug/incremental` | 210,187,485 |
| `target/workbench-v2-cli/release/deps` | 58,417,264 |
| `target/workbench-v2-cli/release/examples` | 2,472,186 |
| `target/workbench-v2-final/release/deps` | 460,081,978 |
| `target/workbench-v2-tests/debug/deps` | 176,173,799 |
| `target/workbench-v2-tests/debug/examples` | 15,394,042 |
| `target/workbench-v2-tests/debug/incremental` | 231,944,990 |
| `tools/portable-runner/target/debug/deps` | 152,756,272 |
| `tools/portable-runner/target/debug/incremental` | 141,863,047 |
| `tools/workbench/target/debug/deps` | 2,636,199,585 |
| `tools/workbench/target/debug/examples` | 33,766,114 |
| `tools/workbench/target/debug/incremental` | 2,878,961,839 |
| `tools/workbench/target/release/deps` | 1,222,976,277 |
| `tools/workbench/target/release/examples` | 20,639,967 |

The root debug dependency/incremental paths were subsequently regenerated by the
controlled Cargo checks. Their new files are not additional deletions. The report
then identified 191,176,481 bytes of eligible compiler caches and 2,162 bytes of
verified operational build/check logs; they were deliberately left in place.

## Remaining storage, preserved ambiguity and final checks

Largest remaining measured groups include:

| Group | Logical bytes |
|---|---:|
| `target/recovery-validation` | 5,196,024,461 |
| `target/[root files]` | 3,558,804,214 |
| `target/persistent-C1-process-1793063934049789100` | 2,905,688,783 |
| `target/workbench-runs` | 2,108,041,860 |
| `prototypes/persistent-world` | 2,105,297,005 |
| `prototypes/persistent-material-world` | 1,955,846,295 |
| `target/material-process-1792996500690` | 1,641,866,363 |
| `target/experiment019-final` | 1,127,070,598 |
| `target/persistent-world-validation` | 980,891,577 |
| `target/experiment018-final` | 954,476,626 |
| `target/experiment018-corrected` | 954,476,626 |
| `target/program020-initial` | 951,840,088 |

`target/[root files]` is an aggregate of files directly in `target/`, not a real
directory. The complete `target/recovery-validation`, persistent C1 campaign,
`target/workbench-runs`, material process campaigns and human notebook/smoke sessions
remain intact. `material-experience` and `settlement-observer` were touched only
inside the exact verified compiler subtrees listed above. Source, manifests,
registration/source locks, raw original archives and validation receipts remain.

18,999,119,667 bytes remain UNKNOWN in the final inventory, chiefly historical
raw output/log groups whose unique evidence status was not individually established.
Large older experiment outputs, root JSONL histories and unclassified cache contents
were preserved rather than inferred disposable. The configured unknown-content
warning fired at 17.69 GiB against a 15 GiB threshold; it does not grant deletion.
The measured retained baseline is about 35.2 GiB logical, with no cap on legitimate
future worlds/evidence. About 191 MB of eligible cache was regenerated by the checks.

Validation performed at baseline `ca47a576` plus the added maintenance code:

- Maintenance suite: exit 0, 13 tests, 12 passed and one symlink-privilege skip.
  Actual Windows junction refusal, retained hardlink bytes, stale/tampered plan
  refusal and end-to-end lock-release cleanup regression pass.
- Lifecycle suite: exit 0, six tests; stable targets, repeated execution, warnings,
  changed-log refusal, failed-run and successful scientific-log preservation pass.
- Real `cargo check --locked -j 1 --manifest-path Cargo.toml --target-dir target`
  twice: exit 0 both times; reported 1m28s then 0.19s. All 25 Cargo roots unchanged,
  no new target roots. These are two functional observations, not a benchmark claim.
- `cargo fmt --check` and `git diff --check`: exit 0. No Rust source changed.
- Fresh 001–026 custody/source identity: exit 0, 495 portable/512 raw originals,
  93 custody bindings, inherited checks and three layout corruptions rejected.
- Fresh 027 registration/source identity: exit 0, runtime source digest
  `39cb0afcbd4c3dadbbac3c655687f82f77426b43060e5eea852b3301cf5c9c66`.
- Frozen 026 I1 counted three-path reverse projection: exit 0; no source edits.
- Complete retained-content verification: exit 0 for 48,926 files after deletion;
  expected hardlink-count changes accounted for. No active process was stopped.

One tooling failure is preserved: the original apply command exited 1 **after all
deletions and both identity batches**, because its final hashing attempted to read
a Cargo lock it still held. No content mismatch was reported. Locks were released
when that process exited; independent full retained-content verification then passed.
The delivered tool releases locks before that hash pass. Its new real Windows
end-to-end regression passes. `apply.log`, the complete file-level deletion journal
and `recovered-final-verification.*` remain under `target/storage-cleanup/`; their
hashes are in the compact validation receipt. No failed evidence was overwritten.

Full Clippy, Rust test suites, throughput benchmarks and historical scientific
archive/replay campaigns were not rerun: no Rust/scientific source changed, and
this cleanup request explicitly calls for lightweight checks rather than recreating
large scientific campaigns. Fresh identities and retained-byte checks supplement,
but do not claim to repeat, the unchanged [full026 foundation receipt](experiment-026-full-foundation-validation.json),
[027 verification](../../experiments/027/verification.json) and
[latest observer validation](settlement-observer-notebook-validation.json).

Git began clean; only the new maintenance tool/tests/config/guide/receipt and its
architecture-map pointer are part of delivery. Final commit/push identity and clean
status are reported in the chat. Original source and scientific history are intact.
