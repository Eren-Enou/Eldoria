# Settlement V4 headless research workflow

Gate A diagnosis is read-only over sealed V3 histories. The frozen Gate B and
analysis contract specify the single mechanism, exact matrix, coverage and chain
interpretation. No GUI or desktop control. Original versions remain unchanged.

After native/readers qualification and published source-freeze.json:

```powershell
python -B tools/settlement-discovery/v4_campaign.py Fixed --output docs/development/settlement-v4/campaign --scratch target/settlement-v4/campaign
# Commit/push all Fixed evidence, fixed-receipt.json and qualification.json.
# Proceed only if all registered requirements are true; otherwise publish NO-GO.
python -B tools/settlement-discovery-review/qualification_review.py docs/development/settlement-v4/campaign --output docs/development/settlement-v4/campaign/strict-review.json
# Publish strict review results as well; both gates must pass.
python -B tools/settlement-discovery-review/run_treatment.py
python -B tools/settlement-discovery/v4_report.py docs/development/settlement-v4/campaign --output docs/development/settlement-v4/findings.json
python -B tools/settlement-discovery/v4_life.py
python -B tools/settlement-discovery/v4_delivery.py
```

New campaign paths must be under those declared budget trees. Fixed output/scratch
directories must be fresh; Investigate continues only the exact fully validated,
published Fixed campaign, never a failed prefix. Every world has a fresh Python
worker; native execution finishes before loading large Python history heaps.
All output originals and failed logs remain. Native replay writes no duplicate
world export. Scratch8GiB, evidence1GiB, shared cache8GiB, minimum free20GiB.

Independent v4_reader.py reconstructs full physical/cognitive execution through
checked V3/V2 transport and its separately implemented integer credit. It checks
all owned views, lawful observations, candidate terms/ties, authoritative admissions,
food/input ledgers and complete state. v4_causal.py separates changed scores,
journeys, arrival observations, later receipt/dependency probes, gathers and meals.
Observer probes never update actors. v4_index.py has distinct schema/prefix/world
keys including policy; indices never become simulation inputs. Full verification
is required before trusting a copied/changed index. Actor pages exclude foreign
private decisions and global conversion records.

Development-only fixtures live under target/settlement-v4/preflight-v1: six64-tick
and two1024-tick worlds. They are not main2048 treatment or qualification substitutes.
Run reader tests with `python -B -m unittest discover -s tools/settlement-discovery -p test_v4_reader.py`.
Source freeze includes these helpers/tests; do not edit them while a main campaign
is active. Report post-outcome corrections separately without retuning the scorer.

After validated work, optional storage reporting/dry run is documented in
docs/development/storage-maintenance.md. No automatic cleanup, evidence removal,
scientific regeneration, old-save migration or per-world compilation root.

The independent pre-treatment strict review corrects the broad original
high_opportunity_cost counter, which can include an already-winning boosted trip.
Use run_treatment.py for treatment entry; it enforces publication and exact input
bindings for both original and strict gates. The27-binding runtime/reader/driver
freeze stays exact; the review has separate published source bindings. See
docs/development/settlement-v4/qualification-review-plan.md.
