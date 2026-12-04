# Settlement V3: retained cost and optional maintenance

The published budgets are8GiB task scratch,1GiB retained evidence,8GiB stable
product compilation cache and20GiB minimum free disk. Operational R1 counts the
entire target/settlement-v3 tree and retained settlement-v3 directory, including
the failed campaign and development fixtures. Budgets never authorize deletion.

The pre-publication measurement is about6.63GB task scratch (including the entire
invalid first campaign),248MB retained evidence and1.92GB shared product cache.
Exact task totals are recorded in settlement-v3/verification.json; small closure
documents and manifests add publication bytes afterward. All task budgets pass.

The read-only census target/storage-cleanup/settlement-v3-usage-final.json measures
62,328,241,178 logical repository bytes (58.05GiB), excluding Git internals, with
122,864,418,816 free bytes. It classifies15,447,171,977 bytes rebuildable,27,853,383,203
unknown,19,027,683,836 preserved,2162 disposable test output and0 active. These are
logical classifications, not an observed recoverable free-space gain. Repository
45GiB and unknown15GiB warnings fire. Unknown research/world content remains
preserved. The census predates small final report/closure publication bytes.

All product builds reuse target/settlement. The original and renewal packages have
distinct package/binary names; no Cargo build runs per world, seed or checkpoint.
The lifecycle front door now maps settlement-renewal to the same stable root.
Its six regression tests pass, including identical repeated plans/execution target
reuse and mandatory disjoint026 v1/C1 caches. Existing research caches stay separate.

Each registered world retains initial/midpoint/final source bytes in deterministic
gzip archives, raw/gzip hashes, independently checked compressed analysis and a
small receipt. Native fresh-process replay compares in memory without exporting
another full checkpoint. The failed original campaign remains explicitly invalid
and retained alongside the complete rerun; it is not quietly replaced or pruned.
The registered six original V2 references are path/hash bindings, not copied worlds.

Raw run/reopen checkpoints and derived SQLite indices remain under task scratch.
They are measured rather than hidden. Indices are rebuildable observer projections,
but are not automatically classified as disposable by this milestone. Unique worlds,
scientific archives, failure prefixes, human notebooks and unknown directories stay
preserved. The complete-state save still embeds history; no storage migration,
journal redesign, notebook rebinding or arbitrary-horizon scaling claim is made.

Additional campaigns grow retained storage. Full objective decision snapshots and
per-actor observations are unbounded across real histories despite bounded actor
memory. Native validation and Python reconstruction/index ingestion read a bounded
complete world; indexed paging is bounded, ingestion is not streaming. The inherited
256MiB checkpoint read limit remains. R1 exits the Python worker after each world
to release history heaps before the next native run; this does not remove the
single-world memory cost or establish the cause of the initial silent process exit.

After a validated experiment, maintenance is an optional documented step:

```powershell
python -B tools/storage-maintenance/lifecycle.py report
python -B tools/storage-maintenance/maintain.py --output target/storage-cleanup/NEW-dry-run.json
```

The report is read-only. The second command writes an inspectable dry-run plan,
without deleting anything. Existing configurable warning thresholds remain advisory;
unknown content is preserved. Actual deletion requires the separate explicit,
hash-pinned maintenance operation and all of its process/integrity checks. This
milestone performs no cleanup and creates no automatic deletion schedule.
