# Settlement V3: finite conversion and recurring material opportunity

Prospective physical design, before implementation. Authorization: user attachment
16aeefd8; starting HEAD51401b0b457366814738f1824f6d27bc98c85dc0, clean worktree.
This is separate product physics, not Experiment028 or adoption of research027.
No character scoring, consent, cognition, traits, scheduling or sensing law changes.

## Physical audit and modeled boundary

V1/V2 initialize source food at7n in Bramble Grove and4n in Old Orchard, plus
0..2 owned units per person. Gathering moves1 source unit to one person; joint
gathering moves2 to two people; transfers move existing owned food. Eating moves
one owned food into the cumulative consumed sink and relieves hunger. No later
material enters the boundary. Food does not spoil or regenerate. All of this
remains the selectable original control and is independently reproducible.

V3 adds a minimal abstract conversion at the same two productive sites:

**1 nonedible biomass unit +1 water unit +1 stored energy credit ->
1 harvestable edible biomass unit +1 spent-water unit +1 spent-energy credit.**

One biomass unit is one food-equivalent matter unit; water and energy have separate
ledgers and must not be added to biomass as if dimensions were interchangeable.
The process produces edible food, not new total biomass. Initial substrate/water/
energy are explicit finite stocks endowed at initialization. No external matter,
water or energy enters after initialization. Consumed food is a cumulative sink
outside the modeled edible inventory; no excreted nutrient recycling is modeled.
Energy credits are a declared bounded abstraction, not biochemical realism.

This is **finite conversion-backed renewal of harvestable stocks**, not a closed
ecological cycle or proof of indefinite sustainability. Environmental input
recovery is exactly zero. Inputs can be exhausted; inputs do not recover merely
because actors wait, eat or travel. No free periodic food increment exists.

## Fixed physical transition

Capacity is the original initial edible stock:7n at Grove,4n at Orchard. Town has
no conversion. Each productive site has at most one conversion in flight. At the
start of a tick, after incrementing the shared clock and before ordinary work
completion, pressure, sensing or decisions:

1. A conversion due now completes: its reserved biomass becomes one edible source
   food unit, the in-flight commitment clears and cumulative production increases.
2. A new conversion may start if current source food is below capacity, biomass,
   water and energy are each positive, no conversion is pending, and tick+12 is
   within the existing configured horizon. Debit all three inputs at start; water
   and energy immediately enter their spent ledgers; one biomass is in flight.
3. Sites execute in ascending place-ID order. A completion and next start at one
   site precede the other site's events. No new RNG draw or actor reservation.

Duration is exactly12 physical ticks, not a report period or seed-dependent rate.
A completed food unit can be contested by ordinary gathering due at that boundary.
Starting before ordinary harvest means capacity freed by harvest is noticed next
tick. Future capacity is reserved by the single pending conversion; actors cannot
deposit food into a source, so in-flight source capacity cannot be stolen by a
different producer. All starts finish by the horizon. Pending work survives saves.
Competition at harvesting remains the existing completion-time stock check; no
food is promised to an individual or automatically distributed.

Each start/completion gets a typed global history record, actor=None. Completion
links to its actual start record. Observer records are consequences of physics,
not a trigger for it. No repeated blocked-tick record is required; the independent
checker derives whether production should occur at every boundary, including nulls.

Minimal additional state: explicit mode plus two site cells containing remaining
biomass/water/energy, cumulative started/produced counts and optional pending
{start,due,start_record}. Initial pools and capacities derive from mode/population
under the published rule. Spent water/energy equal cumulative starts. No new actor
memory, learned value, observation channel or controller input is added.

## Six explicit V3 profiles

| Profile | Biomass/site | Water/site | Energy/site | Meaning |
|---|---:|---:|---:|---|
| Finite |0|0|0|No new stateful production, exact V1 execution control|
| Renewable |32n|32n|32n|Finite stocked conversion, potential recurring opportunity|
| Limited |2n|2n|2n|Early exhaustion of all conversion inputs|
| Exhausted |0|32n|32n|No biomass despite other inputs|
| NoEnergy |32n|32n|0|Negative prerequisite control|
| NoWater |32n|0|32n|Negative prerequisite control|

All retain identical initial edible food, actor traits and population within a
matched seed. Rate is one completed unit/site per12 ticks when prerequisites and
space permit; it is not scaled with population. Thus comparing populations is not
a pure density intervention. The rate and budgets are fixed before outcomes and
will not be tuned to secure adequate nutrition or cooperation.

## Accounting and locality

For each site: started=produced+pending_count; biomass_remaining+started=initial
biomass; water_remaining+started=initial water; energy_remaining+started=initial
energy. Global source food+owned food+consumed=original_initial_food+produced.
Equivalently, source+owned+consumed+remaining nonedible biomass+in-flight biomass
equals original edible+nonedible biomass. All quantities nonnegative, source food
at or below capacity. Native prefix validation and a separately implemented Python
ledger must establish the whole chain, not merely a terminal equation.

Actors still observe only harvestable local stock on original legitimate glances
and work receipts. Remote stocks, conversion mode/pools, pending production and
future availability remain hidden. An old zero stock belief can cause a missed
renewed opportunity until lawful sensing; observer analysis cannot repair it.

Food units are fungible. Production, harvesting and consumption totals are exact;
attributing a particular eaten unit to old versus produced food is not justified.
Unused produced food is reported with explicit bounds: globally at least
max(0,produced-consumed) and at most min(produced,source+owned) unconsumed new units.
Unharvested-new-food bounds use produced, extraction and remaining source stock.
No origin tag or favored allocation is secretly introduced into actor inventory.

## Architecture and history preservation

Leave products/settlement and its v1 schema/runtime byte-exact. Add the sibling
products/settlement-renewal with a unique package/executable, explicit rules and
checkpoint schema, and source-bound runtime identity. Reuse original policy by
path unchanged; generate model/runtime/storage/observer with a small counted,
reversible transport plus the new environmental phase. Publish every substitution
and guard base-source hashes. Original admission/resolution code stays exact.
The V3 Finite projection removes only its environmental field/identity envelope
and must equal original v1 state/history for all matching reference cases.

Old checkpoints load only through original code or an explicitly named legacy
verification command; never automatically under V3. V3 modes are init-only choices.
Old event IDs/notebook keys are unchanged because old worlds are unchanged. New
worlds have distinct schema/rules/runtime/world keys and additional global IDs.
Reuse V2 query/index code through explicit schema adapters, excluding global ecology
records from actor views. Never attach an old notebook to a new-physics world.

## Prospective campaign, gates and budgets

The exact JSON matrix is docs/development/settlement-v3/matrix.json:8/12 people,
seeds1/7/42,horizon2048; six original nonrenewable V2 references plus36 new V3
worlds (six profiles per pair),42 matched histories total. No seed screening.
Original references are immutable path/hash bindings, not duplicated evidence.
Each new world gets a fresh-process exact replay and midpoint1025 save/reopen
continuation. Replays compare in memory without another full temporary export.
Initial/middle/final canonical originals are retained compressed with raw hashes.

Publish this design/matrix before implementation. Before main treatment publish
the exact native/reader source freeze and passing compatibility/accounting/locality/
corruption tests. Preserve failures; a changed law requires prospective amendment,
not retuning after treatment. Validation fixtures and pure ecology unit cases are
development checks, disclosed separately from registered main-campaign outcomes.

Measure128-tick windows, exact per-source production/harvest/input/pending/stock,
individual boundary hunger sums and ownership, meals, work/idle time, contention,
travel, requests/refusals, joint work and directed trust. Preserve harms/nulls.
Use the V2 absence/high-hunger64-tick and identical-action8-choice definitions.
Renewed stock while a local eligible free actor retains zero/unknown stock is an
information discrepancy; a known legal gathering candidate losing is a valuation
observation, not automatically a mistake. Late production/opportunity must be
distinguished from actual discovery, execution and distributional benefit.

Budget:8GiB task scratch,1GiB retained evidence,8GiB stable product build cache,
free disk>=20GiB. Estimate3..5GiB raw scratch,100..300MiB retained compressed.
Build both product packages in existing target/settlement with distinct names;
no target per world/profile/replay. Preserve required026 isolated targets. Stop
with a truthful retained prefix on excess. No automatic cleanup or deletion of
old saves, scientific originals or unknown directories. Read-only disk report and
optional existing compiler-cache dry run remain separate.

Protected001-027 sources/fixtures are unchanged. Reuse the fresh passing full
preservation suites at51401b0 with fresh source/custody guards at identical relevant
revisions; do not repeat an hour of unchanged archival suites without a reason.
Run all new-package formatting/locked Clippy/tests, original-policy/control parity,
independent full accounting/locality/continuation and adversarial tests. A relevant
legacy source/fixture change invalidates reuse and requires its affected full gate.
