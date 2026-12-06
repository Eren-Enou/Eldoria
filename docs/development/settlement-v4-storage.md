# Settlement V4: declared storage, reuse and retained growth

Before main execution, the design registered8GiB task scratch under
target/settlement-v4,1GiB retained evidence under docs/development/settlement-v4,
8GiB shared product compilation cache and at least20GiB free disk. The driver
enforces the declared output trees and checks aggregate sizes before/after each
world; limits include Gate A, development fixtures, logs and failed prefixes.
They never authorize deletion. Final receipts record actual measured totals.

Measured task cost after the campaign and derived reports is approximately3.67GB
scratch,153MB retained evidence and2.58GB shared product cache. All declared limits
pass. Actual native calls and final checkpoint/index sizes remain in each world
receipt; final verification records exact task totals and timing distributions.
Some12-person treatment checkpoints are about71MB, compared with about66MB for
their controls. Those larger histories are measured, not a storage-engine improvement.

The pre-publication read-only census at
target/storage-cleanup/settlement-v4-usage-final.json measures66,895,841,380 logical
repository bytes (62.30GiB), excluding Git internals, with115,741,753,344 free bytes.
It classifies19,268,918,560 bytes preserved,31,611,208,996 unknown,16,015,711,662
rebuildable,2162 disposable test output and0 active. Repository45GiB and unknown15GiB
warnings fire. These are logical classifications, not recoverable physical space
or an observed cleanup gain. The census predates the small post hoc audit/closure
publication bytes; exact task totals in final verification include later artifacts.

All native builds reuse target/settlement. The new Cargo package/binary has a
distinct name; no compilation runs per world, seed, policy, pause or replay.
The lifecycle workflow settlement-discovery uses the same explicit target. Its
six regression tests pass, including repeated identical target plans, warning
configuration, preserved failed runs and disjoint026-v1/026-c1 generated-host roots.
Old product/research caches remain in place.

Each main world retains deterministic compressed initial/middle/final source bytes,
raw/gzip hashes, full independently checked compressed analysis and causal chains,
native command-cost receipts and an indexed observer database. Fresh replay
compares in memory without exporting another world copy. New Fixed evidence is
retained even though its projected payload duplicates an original V3 history;
that is the required prospective compatibility/coverage gate. Old V3 references
are hash/path bindings and are not copied into new authoritative originals.

Every world runs in a new Python worker. Native execution/replay finishes before
large histories are decoded for Python analysis; the worker exits before the next
world, releasing retained heaps. This preserves the V3 operational lesson without
claiming a streaming reader or explaining the unresolved old process failure.
The remaining whole-world decode/reconstruction/index memory cost is real.

Checkpoint storage is unchanged in architecture: full current state and history,
with the new version/policy field. The inherited256MiB limit and actor/horizon
limits remain. Actor episode/site-belief caps do not bound cumulative objective
history. More true histories, full save generations, chain reports and indices
continue to grow across campaigns; the finite task budget is not a global cap or
a claim that the repository can never again grow past its warning threshold.

The read-only usage report and optional dry run remain the existing maintenance
front door. After a validated experiment:

```powershell
python -B tools/storage-maintenance/lifecycle.py report
python -B tools/storage-maintenance/maintain.py --output target/storage-cleanup/NEW-dry-run.json
```

No deletion occurs. Inspectable plans preserve scientific originals, saved worlds,
human notes, failed prefixes, active artifacts and unknown directories. Only the
existing explicit hash-pinned apply workflow can execute a separately approved
eligible plan. This study performs no cleanup or automatic deletion scheduling.
