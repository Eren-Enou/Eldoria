# Settlement V2 headless observation

Run from repository root. Python uses only the standard library. The Rust product
and its rules remain unchanged. All writes require fresh filenames/directories;
failures preserve their prefix. No command deletes research or saved worlds.

Build the existing product into its stable cache:

```powershell
cargo build --release --locked -j 1 --manifest-path products/settlement/Cargo.toml --target-dir target/settlement
```

The [published manifest](../../docs/development/settlement-v2/campaign-manifest.json)
was committed at e06e524 before main execution. To reproduce it, choose fresh paths:

```powershell
New-Item -ItemType Directory target/settlement-v2-reproduction
python -B tools/settlement-analysis/campaign.py docs/development/settlement-v2/campaign-manifest.json --output target/settlement-v2-reproduction/evidence --scratch target/settlement-v2-reproduction/scratch
python -B tools/settlement-analysis/observe.py analyze target/settlement-v2-reproduction/evidence --output target/settlement-v2-reproduction/analysis --indices target/settlement-v2-reproduction/indices
```

Do not reinterpret a reproduction as a new scientific matrix. Changing a matrix
requires prospective publication. Configuration caps and minimum free disk remain
enforced. The published campaign retained authoritative compressed initial/middle/
final saves; all raw outputs and failed development prefixes remain preserved.
Use one task root as above: the analysis checks the index directory's parent against
the4GiB scratch allowance, including sibling scratch files/indices. Do not point it
at the shared target root containing unrelated retained work.

The accepted derived analysis is `docs/development/settlement-v2/analysis-v2/`.
The earlier `analysis/FAILED.json` identifies an invalid index-publication attempt,
not a simulation failure. Index files live in `target/settlement-v2/indices-v2/` and
can be regenerated from committed saves without simulating. For independent rebuild
use `observe.py analyze` with that evidence directory and two fresh output paths.

```powershell
python -B tools/settlement-analysis/observe.py life docs/development/settlement-v2/analysis-v2/P8-S42-H2048-analysis.json.gz --actor 1120
python -B tools/settlement-analysis/observe.py relationships docs/development/settlement-v2/analysis-v2/P8-S42-H2048-analysis.json.gz --actor 1120
python -B tools/settlement-analysis/observe.py constraints docs/development/settlement-v2/analysis-v2/P8-S42-H2048-analysis.json.gz
python -B tools/settlement-analysis/observe.py windows docs/development/settlement-v2/analysis-v2/P8-S42-H2048-analysis.json.gz
python -B tools/settlement-analysis/observe.py verify-index docs/development/settlement-v2/campaign/P8-S42-H2048-final.json.gz target/settlement-v2/indices-v2/P8-S42-H2048.sqlite
python -B tools/settlement-analysis/observe.py page target/settlement-v2/indices-v2/P8-S42-H2048.sqlite --after 5594 --limit 1 --actor 1120
python -B tools/settlement-analysis/observe.py page target/settlement-v2/indices-v2/P8-S42-H2048.sqlite --cause 5374 --limit 30
```

`life` includes chronological event/decision IDs, initial/terminal state, eviction
receipts and measured needs/commitments. Event pages expose actual recorded local
inputs and outcomes. The compact [life/network summary](../../docs/development/settlement-v2/life-network-summary.json)
adds per-person event counts and first/last category anchors, directed invitation,
transfer and joint-work edges and early/middle/late counts. It is reproducible with
`summarize.py EVIDENCE ANALYSIS --output NEW.json`.
The separate `opportunities.py EVIDENCE ANALYSIS --output NEW.json.gz` supplements
these data with post hoc per-boundary positive-source gathering opportunities,
individual meal-gap markers and completed trips without retained destination-stock
beliefs. It rechecks every accepted analysis unchanged; committed workers and
resource absence remain different observations.

These are explicit observer research projections. An actor-filtered page includes
that actor's own private decision, never a foreign private decision. Involved-event
history is not claimed to be current retained cognition. Current legitimate local
state is available through original native `inspect SAVE --actor ID`; a historical
decision's `view` is its captured local state. Never fill missing knowledge from
the objective resource timeline or feed derived output to a controller.

The SQLite v1 index is derived, immutable after publication, and not an execution
checkpoint. Record IDs/order and original notebook world/prefix hashes are retained.
`verify-index` scans and validates it against authoritative history. Run it before
trusting a copied/changed index. Pages then use bounded keyset reads, not a full
checkpoint load/hash scan. Checksums are corruption detection, not authentication.
Crash `.pending` files are refused and retained; no automatic recovery/migration.

Profiling uses the unchanged original benchmark by default. To retain the extended
measurements, make a fresh directory and set `SETTLEMENT_V2_BENCH_DIR` before
`cargo bench --locked -j 1 --manifest-path products/settlement/Cargo.toml --target-dir target/settlement --bench settlement`.
This selects horizon2048 at128/512/1024/2048 ticks and retains every sample save.
It measures advancement, encode+validation, restore+validation, publication and
file load. Windows native runner samples process peak working set separately;
this includes history/copies/serialization and is not isolated simulation memory.

`profile_analysis.py INITIAL.json.gz FINAL.json.gz --index NEW.sqlite --output NEW.json`
measures one separate observer process at decode/reconstruction/index stages on
Windows. It reports RSS/peak, not an isolated component heap, and retains its index.

```powershell
python -B -m unittest discover -s tools/settlement-analysis -p test_analysis.py
python -B tools/settlement-analysis/verify_delivery.py --output target/settlement-v2-fresh-custody.json
python -B tools/storage-maintenance/lifecycle.py report --json-output target/storage-cleanup/settlement-v2-usage.json
```

Optional maintenance uses the existing dry-run-first workflow. Unique saves,
scientific evidence, test failures, active builds and unknowns remain preserved.
No per-world Cargo target is created;026 v1/C1 build boundaries remain separate.
