# Headless Settlement V3 workflow

See docs/development/settlement-v3-design.md and the exact matrix/source freeze.
The runtime and reader are independently implemented; the reader reuses the V2
full physical/cognitive/local-policy ledger with five counted reversible additions.
The index adapter has a new schema/prefix/world key including environment mode.
V2 implementation/evidence remains untouched. Old notes are not moved to new worlds.

From repository root, after building the host and publishing the freeze:

```powershell
python -B tools/settlement-renewal-r1/run.py campaign --output docs/development/settlement-v3/NEW-CAMPAIGN --scratch target/settlement-v3/NEW-SCRATCH
python -B tools/settlement-renewal/report.py docs/development/settlement-v3/NEW-CAMPAIGN --output docs/development/settlement-v3/NEW-FINDINGS.json
```

Output and scratch directories must be new, under docs/development/settlement-v3
and target/settlement-v3 respectively. R1's aggregate budget monitor counts those
supported trees; arbitrary output paths elsewhere are not covered. Reproductions
reuse the same stable target/settlement cache; no per-world Cargo target. The driver
checks published source,36 exact configurations, six archived original references,
budget limits, all six finite control projections before other profiles, fresh-
process native replay, reopened continuation, independent middle/final ledgers,
repeated analysis, full canonical index verification and actor-page filtering.
Raw original initial/middle/final worlds are retained compressed. Fresh replay
does not create duplicate checkpoint exports. No cleanup is performed.

The original runner and incomplete campaign remain frozen historical evidence.
Use the prospectively published process-isolated R1 runner for a complete matrix;
see docs/development/settlement-v3/operational-r1.md. Aggregate budgets include
failed prefixes. A completed subset never substitutes for the full36-world gate.

Every analysis has initial/terminal individuals, event/decision IDs, memory eviction,
directed encounters/trust changes and actual later score terms from V2. `ecology`
adds actual start/production records, finite input/pending ledgers and every boundary's
objective source stocks/opportunities. These are observer reports, not actor memory.
Food is fungible; produced-unit consumption attribution is bounded, not invented.

For queries in Python from this tool directory:

```python
from index_adapter import adapter
index = adapter()
index.page("PATH.sqlite", after=0, limit=30)          # observer history
index.page("PATH.sqlite", after=0, limit=30, actor=1001)
```

Actor pages exclude global renewal records and foreign private decision inputs.
Verify a copied/changed index using `index.verify(support.load("FINAL.json.gz"), path)`
before trusting it. No database is a simulation save. Main index files are derived
and regenerable, but current maintenance does not automatically delete them.

`python -B -m unittest discover -s tools/settlement-renewal -p test_reader.py`
uses the development fixtures under target/settlement-v3/preflight-v3. Those tests
reject duplicated food, negative/undeclared inputs, impossible/early production,
wrong capacity, missing/duplicate/reordered events, broken causes/pending work,
foreign information, future observations, changed scores, mode/runtime drift and
wrong index/notebook world bindings. Fixtures are not registered treatment data.

Budget:8GiB task scratch,1GiB retained,8GiB stable product cache,free20GiB minimum.
On any source/native/reader/budget failure, retain and label the prefix; no implicit
resume or outcome-driven correction. Use existing storage-maintenance read-only
reporting/optional dry run after validated work. Never clean active caches or unique
worlds/scientific evidence to satisfy a budget.
