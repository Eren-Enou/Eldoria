# Settlement V2: measured history cost and safe derived indexing

## Measurement before redesign

The original product v1 checkpoint embeds objective history plus complete live
state. The unchanged source is measured at8/12 people, seed42, horizon2048, with
fresh worlds advanced to128/512/1024/2048. All eight measurement saves are retained
in target/settlement-v2/profile. Their costs are in [raw benchmark receipt](settlement-v2/storage-benchmark.json).
These are one sample per point on Windows, not confidence intervals or a broad
performance claim. Advancement includes scheduler setup; root validation sometimes
ran concurrently. Timing stays outside deterministic scientific records.
Measured toolchain: Windows x86_64, rustc1.99.0, Python3.12.6, SQLite3.45.3.

| People / tick | Records | Checkpoint MB | Advance ms | Encode+validate ms | File load+restore ms |
|---|---:|---:|---:|---:|---:|
|8 /128|1605|1.39|4.65|10.40|14.10|
|8 /512|6925|7.51|21.35|77.74|72.83|
|8 /1024|16643|17.66|46.84|149.10|173.66|
|8 /2048|36044|38.19|106.01|340.46|367.32|
|12 /128|2423|2.28|6.61|19.12|24.75|
|12 /512|10928|12.15|33.48|102.75|119.58|
|12 /1024|29912|29.88|84.75|255.79|279.50|
|12 /2048|67742|65.57|174.91|558.93|646.88|

MB is decimal. Original horizon512 endpoint histories differ near the stop from
the tick512 prefixes of horizon2048 worlds; do not mix their record counts.
At the2048 endpoint, seed42 averages17.60/33.08 records per elapsed tick for8/12
people, and18641/32008 canonical historical bytes per tick respectively. These
whole-run averages are not constant-rate forecasts: activity mix and retained
decision-input sizes change over time. Window data measures that change directly.

Seed42 terminal live-payload serialized sizes excluding history are14174/22492
bytes versus38.19/65.57MB complete saves. These serialized sizes distinguish data
ownership, not separately instrumented heap/RSS. Windows sampled process peaks in
long native runs are roughly177..180MB for8 and244..245MB for12, including history,
checkpoint copies, validation and serialization. Short-lived sampling may miss a
peak; isolated ECS memory and observer-index heap were not measured. Python index
build/reconstruction also loads one bounded full world; ingestion is not streaming.

A separate12-person/seed42/h2048 Python sample measured about20.5MB process RSS
at startup,382.6MB after checkpoint decoding and396.3MB after index verification,
with579.4MB process peak. The peak occurs during gzip/JSON decoding and temporary
copies, not steady indexed paging. See [observer memory sample](settlement-v2/observer-memory.json).
Allocator retention and overlapping objects prevent subtracting stage RSS to infer
an isolated index heap. This sample qualifies, rather than removes, the ingestion
memory limitation. The Windows pointer-width setup initially failed before reading
any world; the corrected sample is retained and the failure log preserved.

## Implemented improvement: immutable derived index, no save migration

A versioned SQLite observation index stores each completed canonical Record once
as a compressed body with stable ID, tick, cause, category, involved-actor indices
and the unchanged notebook prefix. It is a derived read-only query artifact, never
a loadable world or policy input. No live-state/checkpoint redesign was justified
at this stage: replacing all embedded references would risk continuation and
notebooks. The measured full-prefix load cost supports independent indexing now.

For seed42,8/12 terminal indices occupy21.50/39.66MB against38.19/65.57MB raw
checkpoints. Gzipped authoritative saves are smaller than either; the index's
benefit is bounded query work, not replacing evidence. All12 indices verify every
record body/order, row metadata, participants, checkpoint binding, source identity
and prefix chain against original history. Missing, duplicate, reordered, wrong-
subject/cause/prefix/runtime and corrupt bodies are rejected. Actor IDs are stored
as text to preserve u64 identity without SQLite signed-integer truncation.

Thirty-row keyset queries open read-only immutable SQLite and decompress only
requested records, capped1000. For seed42 long8/12 histories, five warm query opens
have median about1.20/1.30ms; the native CLI's same30 records take about615/838ms
including process startup and whole-save load/validation. These are operational
workflow observations, not isolated equal-process algorithm speedups. All four
short/long comparison pages exactly match original native events. See
[query receipt](settlement-v2/query-costs.json) and [index costs](settlement-v2/analysis-v2/receipt.json).

Full index verification is explicit before trusting a copied/changed index; pages
do not scan/hash the whole database every time. Index files/receipts are corruption
detection, not authentication against hostile writers. The accepted database hashes
are published in the analysis receipt. Rebuilding indices is deterministic in
canonical contents; SQLite byte-layout identity across versions is not promised.

Publication commits SQLite and fsyncs a writable fresh pending file, then hard-links
to a new destination without overwrite. Crash leftovers are refused/preserved;
there is no automatic recovery/promotion. This requires hard-link support. No
power-loss/directory-durability guarantee is claimed. All original record IDs,
v1 checkpoint bytes, runtime identity and notebook bindings remain unchanged. The
actual unchanged Rust observer exports6889 anchors and all match the Python index.
No old notebook, checkpoint schema or saved world was migrated or deleted.

## Budgets and retained growth

The published budgets are4GiB task scratch,1GiB retained evidence,8GiB stable product
cache and15GiB minimum free disk. Measured pre-publication task scratch is about
1.80GB, product build cache1.11GB and retained deliverables about33MB; final custody
and usage receipts record exact totals after checks. Raw duplicates, profiling saves,
failed derived prefixes and validation logs remain preserved rather than automatically
deleted.026 v1/C1 targets stay disjoint; all new product builds reuse target/settlement.
No target per world/seed/query/retry is created.
The8GiB build allowance applies to the stable new product build at target/settlement;
existing root/research validation caches are separately measured in final disk
reporting. The fresh root cargo test rebuild alone leaves about11.44GB in its
existing target/debug root. That is a real retained validation cost, not hidden
scientific data or a reason to clean an active cache. No new research target is
created to evade an isolation boundary or hide this retained growth.

The final read-only census measured54537901652 logical repository bytes (50.79GiB),
with131553349632 bytes free. ACTIVE was0;14721606794 bytes were classified rebuildable,
while unknown content remained preserved. Repository45GiB and unknown15GiB warning
thresholds fired (unknown19.68GiB). This is a measured retained footprint after full
legacy verification, not an enforced global cap or a promise that arbitrary future
histories cannot grow. The new product cache and task/evidence budgets pass; final
exact local totals are in the verification receipt. No cleanup was executed.
The full census is target/storage-cleanup/settlement-v2-usage-final.json; it excludes
Git internals and predates the small final closure-manifest publication.

Additional real histories, full v1 save generations and objective decision snapshots
grow without bound across repeated campaigns. Bounded actor cognition does not bound
that cost. The derived index remains optional/rebuildable; original saves and research
evidence stay authoritative. Future separated execution-state/journal storage must
prospectively version checkpoint/journal linkage, crash recovery and notebook bindings
and compare full canonical history plus exact continuation. This milestone hands
off that design rather than claiming a safe live-state migration already exists.
Use [maintenance](storage-maintenance.md) read-only reporting and a separate optional
dry run. V2 performs no cleanup or automatic scientific-output classification.
