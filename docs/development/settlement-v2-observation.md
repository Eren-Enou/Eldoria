# Settlement V2: long-horizon autonomous observation

The unchanged product ran a prospectively published12-world matrix:8/12 people,
seeds1/7/42, horizons512/2048. Every world has an uninterrupted native run, exact
repeat and exact midpoint+1 save/reopen continuation. No traits, resources,
observations, scores, consent or actions were injected after initialization.
The initial source was f2b591c; [Gate A](settlement-v2/gate-a.md) and exact
[matrix](settlement-v2/campaign-manifest.json) were published at e06e524 before
main execution. Product runtime identity is
80a54fc216ef8417d9564da77bc8dc2d82a7b199ac3ee784db5b3070c023237a.

The working model remains three connected places, finite gathering, timed travel,
eating, independent requests/offers/joint gathering and directed bounded trust/
memory. Legal caps remain128 people,4096 ticks,32768 actor-ticks,256MiB saves;
acceptance here covers only8/12 people through2048 ticks. There is no renewable
economy, death, planner, LLM, institution, generation system or policy adoption.

| Population / seed | Records512 /2048 | Source exhaustion | All food exhausted | Meals | Solo / joint completions | Transfers | Completed travel |
|---|---:|---:|---:|---:|---:|---:|---:|
|8 /1|7127 /36303|340|454|94|58 /15|15|13|
|8 /7|6850 /36018|400|489|97|70 /9|19|13|
|8 /42|6889 /36044|372|500|97|64 /12|26|13|
|12 /1|11474 /68300|336|454|142|96 /18|47|20|
|12 /7|11341 /68105|356|449|144|94 /19|56|20|
|12 /42|10872 /67742|366|489|145|110 /11|41|20|

Material counts match across these two horizons in the observed cases. They are
distinct configurations: remaining time is a policy input, so no general prefix
equivalence is asserted near endpoints. Joint completions yield two food, solo
completions one; transfers move existing food. Native outcomes and independent
ledger reconstruction agree with initial/consumed/terminal resource accounting.
No history is dropped for being repetitive or unremarkable.

At2048 every actor has zero food and hunger100. From tick1536 through the terminal
boundary, the six long
worlds contain509/509/510 and1377/1367/1397 refusal records respectively, and zero
meals, transfers or completed travel. Continued social activity does not imply
productive activity, improved welfare or social development. These are finite-stock
worlds continuing after their physical supply has been consumed.

Consecutive128-tick windows retain selected versus started/completed work, failures,
refusals, committed actor-ticks, active versus idle actors and objective resource/
inventory/hunger/location samples. A separate summary assigns exact time thirds.
For8/seed42, the early third has all97 meals,26 transfers and13 journeys; the middle
and late thirds have no such completions but681 and679 invitation/refusal cycles.
Thresholds64 ticks for absence/high hunger and8 consecutive identical selected
actions were fixed prospectively; an early64-tick transfer gap does not imply
permanent absence or social inactivity. Windows and exact event IDs remain in
[accepted analyses](settlement-v2/analysis-v2/receipt.json).

Every character has initial traits/circumstances, terminal state, needs/commitment
measurements, chronological event and local-decision IDs, memory-eviction receipts,
and category first/last anchors. For8/seed42/h2048,1001 ate13 meals and completed9
joint works;1052 ate12 and completed12;1120 ate11 and no joint works. Their given/
received food counts are3/4,3/2 and3/4. These differences are actual histories,
not success labels or claims that one initial trait independently caused them.
All end hungry; individual hunger sums differ even though terminal hunger agrees.
The `hunger_area` field is explicitly the discrete sum of end-of-boundary hunger
samples for ticks0..H inclusive, not a separately integrated continuous-time measure.

[Life/network summaries](settlement-v2/life-network-summary.json) and the
[headless workflow](../../tools/settlement-analysis/README.md) make the other
individuals equally inspectable. Historical inputs remain distinct from objective
conditions and actual outcomes. No jealousy, loyalty, resentment or emotional
character arcs are inferred from trust values. See [relationships](settlement-v2-relationships.md),
[bottlenecks](settlement-v2-bottlenecks.md), [storage](settlement-v2-storage.md)
and [acceptance](settlement-v2-acceptance.md).

The [supplemental opportunity audit](settlement-v2/opportunity-audit.json.gz) is
explicitly post hoc descriptive analysis of the same12 worlds. It records the
first lack of an immediate free actor at a positive-stock gathering site, exact
source-by-source depletion times (with initially empty sites labeled separately),
individual64-tick meal gaps, completed trips made without a retained destination-stock belief,
and decisions where a known Gather candidate loses. For8/seed42, the first immediate
opportunity absence is tick4 while source exhaustion is372; committed workers are
not the same as resource starvation. Individual first64-tick meal gaps span469..564,
even though world-level meals continue until500. All8 actors complete at least one
trip without prior destination-stock belief;17 recorded decisions choose something
other than an available known Gather. Those choices include legitimate alternatives
and are not automatically failures. Every marker has original decision/outcome IDs.
