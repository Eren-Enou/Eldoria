# Settlement V4 Gate B: bounded age credit for investigative travel

Prospective, after published Gate A965d516 and before implementation/treatment.
Authorization attachment006e72ee. Single opt-in mechanism: change ordinary Travel
valuation in a separate successor. Original Fixed policy, consent, gathering,
movement, observation, retention, scheduling and all V3 ecology stay unchanged.
This is product research, not028, adoption, new protection or a planner.

## Exact information boundary and integer rule

The policy receives only the unchanged OwnedView: own retained character state,
current tick/remaining horizon, public adjacent routes, public co-present people
and legitimate invitations. Public travel duration is two ticks on every existing
edge. It receives no environmental profile, objective stock, production schedule,
observer archive, other actor's private state or campaign success estimate.

Fixed delegates to the original utility policy exactly. Investigate also delegates
exactly for any incoming invitation, preserving original consent and every reply
score including own_alternative. In an ordinary decision it uses the original
candidate list and modifies only existing Travel candidates. No eligibility or
candidate is added/removed. No nontravel score or gathering behavior changes.

Add the single term `investigation` only if its value is positive. For each existing
Travel(to) candidate, its integer value is zero unless all of these hold:

- own food is0 and hunger>=60;
- at least6 ticks remain (existing travel2, potential gather3, eat1; a scope gate
  for adding value, not a new travel-legality condition or promise these run);
- the current-place retained belief is absent or zero (do not depart a known local
  source merely to obtain new information);
- the destination retained belief is absent or zero.

Then let `buckets=8` if destination information is absent. If its last retained
stock is zero, let `buckets=min(8, floor((tick-observed_at)/64))`, using saturating
nonnegative age. Define

`investigation = max(0, 16*buckets - 4*2)`.

Range0..120. The8-point debit represents the actual two-tick journey at four score
points per occupied tick. It is a heuristic opportunity-cost term, not energy,
food payment, calibrated expected utility or a change to physical work. Observed
positive destinations receive no credit even when stale; their old valuation and
potential error remain. Retained fresh zero gets0; unknown is uncertainty, not a
claim that food exists. Unknown does not mean never visited or authorize recovery
of forgotten observations. No additional memory/cooldown/learning cell is added.

Keep original canonical Action/ID sorting, choose greatest score with first tie
retained. Fixed and Investigate see identical inputs at an identical captured state;
the new term is computed without RNG. No tie or score is adjusted after outcomes.
Every original candidate term is retained byte-for-byte, with at most this one
new term on Travel. The scores do not command motion: authoritative admission,
two-tick reservation, actual arrival and ordinary observation still decide effects.

## Hypothesis and risks

Own old zero can stop permanently dominating travel despite the absence of new
local evidence. Bounded willingness may create voluntary investigations that find
renewed food, stale correct zeros or empty unknown locations. It can waste time,
displace useful contact/work, increase contention or worsen individual hunger.
An invitation can still prevent ordinary investigation, and a high-valued competing
action can still win. This mechanism deliberately does not solve every uncertainty,
consent, exploitation, fairness or exploration-allocation problem.

The maximum120 and64-tick buckets are fixed before implementation or treatment.
Gate A's existing V3 witnesses motivate the scale and scope, not independent
confirmation. No treatment-driven parameter selection, follow-up seed search or
retuning is allowed. An insufficient Fixed gate ends the study as NO-GO.

## Registration, coverage and execution order

settlement-v4/matrix.json registers8/12 people, seeds1/7/42, horizon2048, split1025,
environments Finite/Limited/Renewable, policies Fixed/Investigate:18 matched pairs,
36 new worlds. All18 Fixed worlds execute and pass full compatibility/independent
validation before ANY registered Investigate world. Their complete payloads, after
removing only the new policy mode and identity envelope, must match the18 sealed
V3 references. Fixed source/controller output remains utility/v1.

Before treatment run the frozen qualification on actual new Fixed decisions, not
chosen outcome subsets. Required coverage:

1. Each of18 Fixed worlds has at least one legal ordinary Travel candidate whose
   score changes and at least one selected action that would change to Travel
   under the exact registered rule on that same legitimate OwnedView.
2. Each Renewable stratum has at least one such flipped journey toward actual
   positive stock previously retained as zero (observer-only qualification).
3. Each Finite and Limited stratum has at least one such flip toward actual zero
   whose old-zero belief remains correct; discovery is not guaranteed.
4. Across Fixed worlds, at least one actual unknown-empty adjacent destination,
   positive-bonus Travel losing to a competing choice (high opportunity cost),
   actual depleted gathering, committed actor boundary, decision with food>=goal,
   and completed arrival with an observation but no later Gather during that visit.
   Unknown-empty/enough-food cases may correctly receive zero credit; eligibility
   is reported rather than manufactured. Short remaining-horizon tests additionally
   demonstrate withholding credit when the trip consumes the useful work budget.

All requirements are conjunctions; publish all per-stratum counts and witness IDs.
On failure publish NO-GO, preserve Fixed worlds and do not execute treatment.
No substitute stratum, lowered gate or unregistered repair. Development fixtures
and pure policy tests are separately labelled and cannot substitute for coverage.

All main worlds get fresh-process native replay without duplicate exports,
midpoint save/reopen, independent middle/final reconstruction and exact repeated
analysis, full index verification and actor-page checks. Each world's worker exits
before the next native world runs. Preserve failed prefixes; no implicit resume.

## Source/version and historical preservation

Add products/settlement-discovery as a unique Rust/Bevy package/binary. Keep original
V1 and V3 code/checkpoints untouched. Compose counted, reversible source transport
of the frozen V3 generated host; compile its ecology unchanged by path. The original
utility policy remains unchanged by path. Add only policy selection/state namespace,
explicit new rules/checkpoint/runtime identity and the bounded scorer. Fixed remains
selectable. Mode is init-only metadata, not an actor belief about environment.

No silent old-save loading, mode migration or observer-based belief reconstruction.
Keep V2/V3 indices/notebooks unchanged; new observer index schema/prefix/world keys
include policy identity. Do not redesign save storage or normalize historical IDs.
Publish exact native/readers/driver/source bindings and qualification before main
treatment. Any required correction gets prospective disclosure and new publication;
original source freezes and failed outputs stay intact.

## Causal analysis and independent verification

Separately count changed Travel scores, changed choice versus Fixed on the same
view, admitted Travel, actual arrival, legitimate destination observation, positive
versus empty discovery, later choice using the receipt, actual gather completion,
meal/ownership consequences, hunger, input/food ledgers and displaced work/contact.
An investigative journey is a chosen Travel with positive credit which differs
from Fixed on that same view. A scored journey with unchanged choice is separate.
Each link must carry original decision/job/completion/observation IDs. Absence of
later action is retained; merely arriving or seeing food is not nutritional benefit.
Food remains fungible. A supported gather-to-meal chain is not by itself a matched
counterfactual proof or exact attribution when other inventory/transfers intervene.

Independent Python reconstructs original local state, lawful sensing, candidates,
new term/ties, scheduling and both unchanged ecology and full material/social
history; never trust stored score or native terminal totals alone. Adversarial
fixtures reject future/observer/private/forgotten information, free sensing,
illegal or shortened travel, duplicate food, illegal admission, unregistered terms,
decision order, bad references and schema/mode/runtime drift. Native tests cover
Fixed parity, no hidden-state influence, real trip cost and exact in-flight splits.
Three-place originals do not exercise belief-capacity eviction; synthetic boundary
tests and reader rejection must not be advertised as empirical capacity evidence.

## Budgets and required checks

Use existing target/settlement for the distinct package, never per-world Cargo
roots; preserve026-v1-isolated and026-c1-isolated disjoint. Task scratch8GiB under
target/settlement-v4, retained evidence1GiB under docs/development/settlement-v4,
shared product cache8GiB and free disk>=20GiB. Expect3..6GiB scratch and150..350MiB
compressed evidence plus derived reports, including read-only Gate A. Measure
before/after; stop and preserve on excess. No automatic cleanup of any evidence,
failed campaign, unique world, notebook or unknown directory.

Run new-package fmt, locked all-target Clippy, tests, control parity, independent
faults, replay/continuation and relevant native operational measurements. Protected
research/root/product sources stay exact: reuse full archive/foundation001–026,
027 preservation and root checks passed at51401b0 at unchanged relevant revisions,
with fresh source/custody/I1 guards. A relevant source/fixture change invalidates
reuse and requires its affected full checks. No frozen evidence regeneration.
Update maps and publish all nulls/harms; commit/push coherent passing stages.
