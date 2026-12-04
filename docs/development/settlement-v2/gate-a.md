# Gate A: unchanged-source baseline and prospective campaign

Authorization: attachment31e824cb, Settlement V2 observational engineering.
Starting HEAD f2b591c29c61fa6b318d53e60ed68b1ff34e88ad, clean worktree.
No product runtime, research source or scientific evidence is modified.

Source ownership is unchanged: model/policy/runtime own laws, storage owns the
v1 complete-state envelope, observer owns copied projections. The native observer
already has incremental in-memory actor/category/cause/prefix indices, but they
are not a durable headless query service. Notebook world and prefix identities
are external observer annotations, never cognition.

Actual limits: population1..128, horizon8..4096, population*horizon<=32768;
8/12 are the accepted populations. Hunger rises3 every4 ticks, caps100 and has
no mortality. Sources start at11 units/person plus initially owned food and never
renew. Characters retain16 episodes,8 dated site beliefs and32 directed relations
with FIFO insertion; episode eviction does not delete trust. Three places only.
Policy uses local inventory/hunger/traits, dated own beliefs, public co-presence,
received invitations and retained trust/cooldown episodes. No observer query enters
those inputs. Travel can remain a candidate under stale/unknown beliefs; whether
it continues after depletion must be measured, not assumed.

State.history is a growing Vec<Record>. Every checkpoint clones/serializes history
and all live state, and save/load validates every record and re-evaluates all local
choices. The v1 envelope is limited to256MiB. History pages cap1000 records but the
CLI first loads and validates the whole save; snapshot outcome counting scans the
whole history. Repeated immutable generations duplicate the executed prefix.
Bounded character memories therefore do not bound history, memory or save cost.

[Baseline manifest](baseline-manifest.json) fixes seed42,8/12 people,horizon512,
pause64. Both native original runs pass exact pause/reopen continuation, a separate
uninterrupted run and another exact repeat. Their record counts6889/10872 match
the original product report. Initial/final state, config, initial resource totals,
raw/compressed checkpoint hashes, native source/rules identities and per-call
costs are retained in [baseline receipt](baseline/receipt.json). Compressed initial,
middle and terminal saves preserve authoritative bytes. Raw working copies and
all process stdout/stderr/costs remain in target/settlement-v2/baseline.

Source runtime80a54fc216ef8417d9564da77bc8dc2d82a7b199ac3ee784db5b3070c023237a
is independently reconstructed using build.rs's named LF-normalized inputs.
Release build passes using the existing stable target/settlement. No history
infrastructure was changed before this gate. Gate A is PASS for these cases;
larger-population acceptance is not inferred.

## Prospective Gate B matrix and thresholds

[Exact campaign](campaign-manifest.json):8/12 people x seeds1/7/42 x horizons512/2048,
12 worlds; each has exact repeat and separately reopened midpoint+1 continuation.
Seeds are fixed conventional examples before main-campaign outcomes, without
interesting-history selection. No initialization traits are changed afterwards.
All use original product init/run/resume, no interventions and no raised caps.
Horizon2048 remains below32768 actor-ticks at both populations. Different horizons
are distinct configurations because remaining time is a policy input; do not assume
the short history is an exact prefix of the long one near its endpoint.

Use consecutive128-tick windows, plus first/middle/last thirds for descriptive
comparison. Sustained absence means64 elapsed ticks since initialization/last
meal or transfer, separately labeled. Per actor prolonged high hunger means>=90
for64 consecutive ticks. Repetition means8 consecutive identical selected action
values for one actor, not8 ticks or eight independent trials. Repeated refusals
and travel are descriptive, not proof of social dysfunction. Source exhaustion is
objective total source food0, distinct from individual retained observations;
all food exhausted additionally requires owned food0. No actionable opportunity
means only Wait is nonnegative among recorded candidates at a decision; it is not
a claim that hidden alternatives exist. Classification can be multiple or unresolved.

Budget before launching:4GiB task scratch (preserve prefixes on failure),1GiB
retained evidence,8GiB stable build cache, free disk>=15GiB. Estimated final raw
histories450MiB; repeated/resumed raw outputs can approach1.5GiB. Stream one world
at a time and compress accepted originals; do not delete raw copies automatically.
Budget violations stop rather than truncate/omit worlds. Controls are exact repeats,
resume splits, inert read-only inspection and independent corruption tests; no
behavioral treatment. Native source and config identities are checked throughout.

Publish this gate/matrix before executing the main campaign. Freeze simulation
laws and matrix; analysis improvements may evolve with explicit checks against
authoritative originals. Post hoc findings must be labeled. The preferred first
storage improvement is a separately versioned derived index if measured useful,
preserving all v1 saves/notebook identities; no risky live-state migration is needed
to make bounded history queries efficient. Main outcomes are not yet known here.
