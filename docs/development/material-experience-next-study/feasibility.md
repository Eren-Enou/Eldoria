# Next material-experience study: feasibility and design gate

**Decision: NO-GO for treatment on present evidence; natural opportunity qualification
is required before any future activation. Failure-driven caution is structurally
unidentifiable under the unchanged laws.**
Design-only review at baseline `5852e21949279f6734f200b697fd5a139933710f`.
No next experiment is numbered, registered, implemented or executed. Protected
001–026 and the original unadopted/unprotected027 result remain unchanged.

The research question is: under what lawful, finite conditions can an individual's
retained experience change a later voluntary choice, and what consequences follow?
The requested failure, misleading-feedback, forgetting, cost and null coverage is
retained in the proposal. The unchanged learner is retained in full; its reachable
inputs limit what a future positive result could establish.

## Evidence and reproducible read-only review

The [original027 result](../../../experiments/027/results.md) and
[final report](../experiment-027-final-report.md) establish a score-only null.
The new [deterministic diagnostic](analysis.json) was independently reconstructed
from the original compressed100-world archive, without importing a simulator,
policy or original review implementation. Its [reader](../../../tools/research-design/material_experience_feasibility.py)
uses only the Python standard library. It cannot run a world. Source and archive
SHA256 values are in that diagnostic; it checks the original gzip manifest.

```powershell
python -B tools/research-design/material_experience_feasibility.py --check-analysis docs/development/material-experience-next-study/analysis.json
python -B tools/research-design/test_material_experience_feasibility.py
```

The reader rebuilds own receipts, retention, FIFO, exact scores, old-first ties and
Prepare eligibility from captured local inputs. It checks the raw-stock operation
chain, failure readings and the existing learning audit. It compares all50 entire
inherited bodies after removing only the two permitted Prepare score fields from
choices and valuation records. It does not remove masks, selected actions, effort,
execution, state, memory, accounting or consent. This is complementary diagnostic
coverage, not a substitute for the full inherited independent physical/cognitive reader.

| Observation across50 Experience worlds | Count |
|---|---:|
| Captured ordinary choices |7,819|
| Own Taken / Insufficient receipts |83 /46|
| Eligible Prepare decisions |133|
| Eligible decisions with retained feedback |58|
| Already winning / still losing at those58 sites |56 /2|
| Changed scores / changed executed histories |58 /0|
| Eligible sites in positive flip band, with or without feedback |0|
| Choices after an actor's own first failure |1,209|
| Eligible Prepare choices after own failure |0|
| Failure readings at stock0 / stock1 |45 /1|
| Retained feedback without raw knowledge |64|
| FIFO evictions / access expirations / terminal expirations |7 /114 /8|

These are repeated known fixtures, including reporting controls and parameter
sensitivities. Decisions, actors and worlds are not independent statistical samples.
The original complete-state learning audits differ; only the inherited bodies
are equal after removing the registered score representation.

## Structural barrier1: failure closes later eligibility

This is a deduction from the frozen laws, supported by the archived counts above;
the counts alone would not establish impossibility in other configurations.

1. `preparation::extract` in [model.rs](../../../prototypes/material-preparation/src/model.rs)
   succeeds only at raw stock>=2 and subtracts2. An Insufficient result leaves
   stock0 or1. `convert` never returns raw to the source.
2. The sole runtime write to source stock in
   [coordinator.rs](../../../prototypes/material-preparation/src/coordinator.rs)
   is `s.raw = raw_after` following extraction. Initialization occurs once. No
   replenishment, other source, rewind, migration or stock-reset action exists.
3. Every Insufficient dispatch immediately calls `material_sense25`, replacing
   that owner's raw record with a fresh direct reading of the depleted stock.
   Learning receives the failure through the same live-delivery hook.
4. The owner's future record is that record, a later reading of the same stock,
   or no raw record after overwrite. Own debit cannot increase its upper bound.
   There is no archive-based recovery of an older, larger reading.
5. `preparation::rank` requires a retained raw upper bound>=2. Neither the learner
   nor a score bonus changes this eligibility mask.

Therefore, after an actor's own failure, it cannot subsequently have eligible
Prepare in the same lawful finite world. Any proposed witness contradicting this
chain is a source/reader defect or a changed premise, not evidence of useful caution.
This applies to uninterrupted research worlds; proper save/reopen would preserve
the depleted stock and own knowledge, not rewind them. No persistence work is authorized.

At any reachable eligible decision, every retained outcome cell is consequently
a success. The unchanged frequency heuristic then supplies exactly+10, or0 when
empty. Its negative/mixed expectations exist in memory but cannot affect eligible
Prepare. The tested behavior cannot identify the benefit of estimating failure
frequency, retaining two cells, or learning a general success probability.

## Structural barrier2: long preparation consumes the whole memory lifetime

The inherited recipe8+24=32 delivers its extraction receipt at start+8 and keeps
the actor reserved through start+32. The earliest next available ordinary choice
is thus at least receipt+24. The unchanged learner requires `now < received+24`.
Its feedback has expired before that choice. Failure still spends the entire
reservation. A record inspected while the owner is busy is not a later voluntary
decision. This is a useful structural null/control, not a reason to lengthen TTL.

## Exact condition for a choice change

Let `P=min(100,H+5*floor(D/4))-D` be the unchanged C1 Prepare score and `Q` the
largest score among Wait,Consume,Invite,Acquire on the **same** captured input.
Prepare is last in the strict first-maximum ordering. With eligible retained
success, a new selection is possible exactly when:

`P <= Q < P+10`, equivalently integer margin `P-Q` in[-9,0].

At margin-10 the new score ties and still loses. At margin0 it changes an old
tie into a strict win. With a hypothetical negative adjustment the analogous
loss band would be[1,10], but no natural eligible failure-bearing site is lawful
under the frozen source law. Component examples are not world evidence.

All133 archived eligible sites fall outside[-9,0]. Of the58 feedback-bearing
sites,56 already win by3–33 points, and two lose by39. This explains the null
without blaming rounding, ties or missing update delivery.

## Structural barrier3: too little initial stock for own repeat eligibility

Initial raw stock<4 cannot support this study's positive-feedback predicate.
With stock0/1 there is no success. With stock2/3, any owned raw observation is
at most that initial stock; after a successful own extraction its own debit2
leaves upper bound<=1. A later direct reading cannot raise it because actual
stock is now<=1. Overwrite supplies no raw record, and missing Taken delivery
does not fabricate a cell. Initial cells are empty. Thus a later eligible
Prepare cannot carry that actor's own success from this source. This is a
stock/knowledge constraint, not an assumption that actors must try the work.

## Candidate situations and what is actually established

| Candidate | Necessary local situation | Status |
|---|---|---|
| Success changes choice | Owned live success, age<24, free actor, food0, hunger>0, lawful raw record>=2, short recipe, competing score in the flip band | Algebraically admissible; not observed in the original archive; natural reachability in proposed configurations is unproved |
| Failure changes later choice | Same eligibility plus a retained own failure | Impossible under unchanged single-source depletion/sensing laws |
| Stale success causes costly work | Legitimate old successful extraction, still-retained raw upper bound, rivals have since depleted actual stock | Lawful; original source1 shows success followed by a full-cost failed attempt, but the learner did not cause that attempt |
| Feedback survives lost raw knowledge | Retained success but ready overwrite removes raw tag | Observed64 sites; score must remain ineligible, never recover the source from memory |
| Forgetting removes a potential score effect | Receipt reaches exclusive age24 before a later decision | Observed expiry; D32 makes it structural. Behavioral effect still needs a lawful close competitor |

For example, at an eligible local input with D6 and Q43, H35–44 would make
P34–43 and a retained success could change the ranking. The archived source21
losing witness instead has H5, P4 and Q43. **Changing its hunger in a copied input
does not establish a reachable world or justify a scripted hunger intervention.**
No such modified world was run. Public availability, hunger, work and feedback
must arise from the unchanged voluntary rules in any future qualification.

## Bounded configuration proposal, not a completed feasibility campaign

The [proposed preregistration](proposed-preregistration.md) and exact
[432-row candidate catalog](proposed-candidates.json) vary only existing finite
configuration parameters. There are two existing cases, three orders, three
already supported recipes, six already supported stocks and four legal fixed
observation patterns. Four actors, horizon96, drain<=33, seed42 and all laws remain
fixed. No fixture, selection or outcome in that catalog has been simulated.

There are [nine exact proposed control configurations](proposed-controls.json).
The future selection rule is prospective and deterministic, using only baseline
opportunity predicates, not favorable later hunger/production. The catalog includes
genuine nulls and the long-phase obstruction. Rotating-order candidates are screened
sensitivities, not a held-out external sample. The catalog explicitly marks144
D32 configurations and144 other stock<4 configurations as analytically excluded
from positive qualification. The remaining144 require native Fixed-only
qualification if separately authorized. All432 statuses must be published;
analytical exclusions are not claimed as executed nulls.

Original027's driver rejects arbitrary configurations by registered-matrix equality.
Do not bypass that check or run this catalog through a patched027 binary. Any future
host needs a separate authorization, source identity, schema and prospectively
published exact matrix. This task does not supply such a host or run its qualification.

## Recommendation and alternatives requiring a new decision

**NO-GO for treatment now.** There is no demonstrated naturally reachable
receipt-bearing choice-sensitive site in the evidence presently available.
Later eligible failure coverage cannot fill this gap under the unchanged laws.
This is not a proof that all positive-feedback effects are impossible. The goal's
success-or-failure condition does not require both signs to change behavior;
the failure finding instead sets an explicit limit on the study's interpretation.

The design work is complete; the failure finding is not an unresolved search task.
A successful component test cannot replace native opportunity qualification.
The proposal specifies the complete future gates rather than pretending the study
is ready to execute or choosing fixtures after favorable treatment results.

Separately authorized qualification of the published candidate space could establish
whether success can naturally occupy a choice-sensitive site, with the failure
barrier and other restrictions disclosed. This continues the original question;
it does not establish the utility of signed frequency learning or failure caution.
Actually testing caution would require a separately reviewed premise change
such as a failure that does not reveal permanent source exhaustion or a different
valuation target. Those would change physics, cognition or study scope and are not
authorized here. Do not add renewal, sources, forced messages, restored knowledge,
larger populations/horizons, stronger bonuses or longer memory to evade this gate.

No adoption, protection extension,027 retuning,028, GUI, canon or new default follows.
See [verification and completion audit](verification.md) for actual checks, logs,
limitations, code/source hashes and the requirement-by-requirement completion evidence.
