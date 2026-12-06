# Settlement V4: local investigative travel

Separate opt-in successor; original V1/V3 products and saves remain unchanged.
Read docs/development/settlement-v4-design.md and the registered matrix before any
research execution. No028, research adoption, new ecology, free sensing or planner.

```powershell
cargo build --release --locked -j 1 --manifest-path products/settlement-discovery/Cargo.toml --target-dir target/settlement
target/settlement/release/eldoria-settlement-discovery.exe init NEW.json --policy Investigate --environment Renewable --population 8 --seed 1 --horizon 2048
target/settlement/release/eldoria-settlement-discovery.exe run NEW.json --ticks 1025 --out MIDDLE.json
target/settlement/release/eldoria-settlement-discovery.exe resume MIDDLE.json --ticks 1023 --out FINAL.json
target/settlement/release/eldoria-settlement-discovery.exe replay FINAL.json
```

Parent directories must exist and all output filenames must be fresh. Both policy
(Fixed/Investigate) and environment are explicit init-only choices. Resume accepts
neither as an override. New loader rejects old save schemas. The unique rules,
runtime and checkpoint bind policy state and unchanged environmental laws; no
automatic migration or notebook rebinding. Explicit legacy-replay uses V1 only.

The production controller receives only original OwnedView. Investigate changes
existing ordinary Travel candidates by the exact registered bounded term; incoming
consent and all other scores remain original. Original routes, two-tick travel,
busy reservations and arrival observations are authoritative. Unknown is absent
retained information, never recovery from observer history.

generate.py composes counted reverse-exact V3 source seams; ecology and original
utility policy are compiled unchanged by path. build identity checks parent source
bindings. Developer builds reuse target/settlement, including through lifecycle.py
workflow settlement-discovery.026 generated hosts retain their disjoint targets.

Registered execution is tools/settlement-discovery/v4_campaign.py: run Fixed first,
publish its full qualification, then Investigate only on GO. No implicit recovery
of failed prefixes or treatment before published source. See the tool README.
