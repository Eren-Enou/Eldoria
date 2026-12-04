# Settlement V2 acceptance and developer handoff

## Delivered observational system

The existing Rust/Bevy settlement is unchanged. V2 adds headless bounded campaign
execution, independent physics/cognition/local-policy reconstruction, life and
directed relationship summaries, temporal constraints, measured storage profiles
and a versioned derived history index. It adds no behavior, renewal, population
cap, Experiment028, research adoption or GUI work. Existing product v1 saves and
external notebook identities remain exact; the protected foundation is unchanged.

Gate A: original8/12 seed42 horizon512 baselines reproduce exact original bytes,
repeat and reopened continuation. Gate B:12 prospectively published worlds at
512/2048 ticks,36 terminal native executions including repeats/resumes, all exact.
Gates C/D/E: independent full ledger and local choice reconstruction, chronological
individual and ordered-pair traces, actual score/receipt links and resource/valuation/
information/scheduling witnesses. Negative and repetitive outcomes remain retained.
Gate F: measured full-history checkpoint costs, then immutable derived SQLite
indexing without live-state migration. Gate G/H: documented headless CLI, source/
config/seed bindings, bounded storage, original evidence preservation and optional
maintenance only. Gate I/J preservation checks are tracked below and in the final
machine-readable verification receipt.

## Tests and evidence

- Product formatting and locked all-target Clippy with denied warnings pass.
- Original product12 domain/continuation tests plus2 real CLI tests pass.
- Headless inclusion of unchanged observer host/projection/notebook modules runs
  all9 original observer/notebook tests plus1 new full-anchor/inert-query check:
  10 pass. No desktop app or automation is launched.
- New Python6 tests pass, including11 ledger faults and8 index/binding faults,
  corruption, pagination, input immutability and privacy checks. Scratch tests do
  not mutate scientific originals. Complete canonical index verification passes
  for every registered world. Every derived analysis repeats exactly.
  A cross-window regression includes commitments begun in a previous window;
  all12 published analyses match the corrected active-window definition exactly.
- All6889 actual Rust observer anchors match the independently built Python index.
- Four native30-record queries match indexed pages exactly and change no index.
- Existing original/long native runs validate checkpoints and exact continuation;
  independent ledger reconstructs physical state, resources, cognition, trust,
  observations, local scoring, commitments and saved RNG at terminal time.
  The final [custody recheck](settlement-v2/custody-verification.json) additionally
  checks actual admission resources/timing/participants and per-person summary
  balances against all14 original/registered worlds, with identical derived bytes.
- Root/protected001-026/027 completion results are recorded when their required
  read-only gates finish; they are not inferred from successful product execution.

[Execution receipt](settlement-v2/campaign/receipt.json),
[analysis/index costs](settlement-v2/analysis-v2/receipt.json),
[benchmark](settlement-v2/storage-benchmark.json),
[query costs](settlement-v2/query-costs.json),
[life/network data](settlement-v2/life-network-summary.json).
All timings are operational samples outside deterministic history. Source snapshots,
compressed original initial/middle/final saves and raw/gzip hashes are retained.
Raw duplicates, profiler saves and development failures remain in ignored task
directories. No evidence is removed to improve disk statistics.

## Development failures and qualifications

The first independent12-person reader failed an incoming-invitation assertion:
it retained offers after refusal before the ordinary-decision phase. Matching the
actual reply/ordinary phase lifetime corrected the reader; both baselines and all
12 campaign worlds then pass. No native outcome or law changed.

Initial derived-index publication attempted Windows fsync on a read-only file
handle and failed before publication. Its partial analysis/pending index is retained;
`analysis/FAILED.json` marks it invalid. The accepted separate attempt is analysis-v2.
The fix flushes its own writable pending file. Initial adversarial tests also left
SQLite connections open, preventing Windows scratch cleanup; explicit close fixed
the harness. A final test-import ordering formatting failure was corrected, then
formatting/Clippy/headless data-contract tests pass. Logs preserve all failures.

Indices are derived caches and must be verified against retained originals before
trusting a copied or changed file. They improve bounded query work, not execution
state memory or live checkpoint size. Full ingestion still loads one finite world.
No old schema migration, hostile-tamper authentication, power-loss durability,
always-on service, performance confidence interval or large-population scalability
is claimed. Local score contributions are not counterfactual executed histories.

## Findings and one next decision

All worlds exhaust finite supply, but requests/refusals continue; trust changes
and enters later local scores, sometimes after episode eviction, without ensuring
productive choices. Per-person hunger burdens and assistance differ despite equal
terminal hunger. No narratives or motives are fabricated. The dominant material
constraint is physical supply, not an absence of social activity.

Recommend one separately registered product study of finite, physically accounted
renewal; this milestone implements none. See [ranked constraints and required
evidence](settlement-v2-bottlenecks.md). [Observation](settlement-v2-observation.md),
[relationships](settlement-v2-relationships.md) and [storage](settlement-v2-storage.md)
give the findings and limitations. The [CLI guide](../../tools/settlement-analysis/README.md)
and [checkpoint](settlement-v2/checkpoint.md) identify exact next steps.

## Publication

Starting HEAD f2b591c29c61fa6b318d53e60ed68b1ff34e88ad. Gate A/matrix published at
e06e524 before the main campaign. Final commits, validation custody and remote
verification are recorded at completion. No force-push or historical evidence
regeneration is permitted.
