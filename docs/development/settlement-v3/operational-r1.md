# Prospective operational amendment R1

The initial campaign at65e7c96 is invalid as a complete matrix. Thirty worlds
completed their gates; the P12-S7-NoWater midpoint-to-final native call returned1
with zero stdout/stderr bytes and no final checkpoint. FAILED.json, all completed
worlds and the failed prefix remain under campaign/ and target/settlement-v3/campaign/.
Its midpoint subsequently passed read-only native inspection; no failed world was
resumed. The cause is unresolved. The original runner can retain large Python
history heaps while launching the next native process; memory pressure is a
plausible operational concern, not an established cause of the silent exit.

R1 changes execution orchestration only. The native runtime remains
0a2ad5c010d95a674af7377606c2e62d38a3c9d5eb11f9c4ef47333ce9cc6459.
The original22 runtime/reader/design/matrix bindings remain byte exact, including
the initial runner. No physical law, policy, population, seed, split, horizon,
control requirement, acceptance rule or analysis changes.

tools/settlement-renewal-r1/run.py executes each complete world in a fresh Python
worker. Native init/run/resume/replay finish before that worker decodes histories
for analysis. Worker exit releases its complete analysis heap before the next
world starts. The parent retains small receipts only. Original-reference payload
hashes and exact native legacy replays are computed in separate reference workers.
Nonproducing controls shallow-project away only environment and compare canonical
payload hashes, avoiding simultaneous old-history/deep-copy allocations. All
independent middle/final reconstruction, repeated analysis, full index verification,
actor query isolation and archives remain mandatory. Failures stop without resume.

Before main R1 execution: exercise six64-tick development fixtures with the new
worker, compare every raw checkpoint/analysis hash to the existing preflight-v3
fixtures, verify source guards and publish this amendment, runner and R1 bindings.
These fixtures use the pre-existing development configurations, not treatment2048.

After publication rerun ALL36 registered worlds from fresh initial state under
campaign-r1/ and target/settlement-v3/campaign-r1/. All six Finite controls must
pass before any productive profile. The old30 do not substitute for new runs;
compare their completed checkpoint hashes afterward and disclose any discrepancy.
Keep the invalid campaign as historical evidence. No scientific retuning follows.

Budgets remain scratch8GiB, retained1GiB, stable product cache8GiB, minimum free20GiB.
R1 strengthens accounting to include the entire target/settlement-v3 scratch tree
and entire settlement-v3 retained directory, including failed and development
prefixes. Before R1 these total about2.95GB scratch; the new full campaign is
expected to add about3.5GB. There is no automatic deletion or per-world build root.
