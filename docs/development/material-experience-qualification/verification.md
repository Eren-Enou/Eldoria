# Qualification verification and custody

The [runtime freeze](runtime-freeze.json), [A1 acceptance](compatibility.json) and
[activation](activation.json) were committed and pushed before candidate execution.
Runtime and reader source remain exact after the completed campaign. The native
binary SHA256 remains `8e56811f13ca60dce8ac1b3ad2430acae6d2da6309f072d26e5c491adea70a0e`.

- New isolated host: formatting and all-target Clippy pass;17 Rust tests pass,
  including the five unchanged original learner integration tests.
- Reader: four tests pass, rejecting16 scratch faults. Evidence immutability,
  JSON roundtrip and native-failure prefix retention checks pass.
- Publication gate rejects excluded C000, unknown C999, unpublished C016 and an
  extra Experience argument, with nonzero exit and no candidate output.
- Compatibility:100 original027 and100 originalC1 exact byte replays;50 original
  Fixed/C1 body matches. These are historical compatibility worlds, not new treatment.
- Qualification:144 original Fixed worlds plus144 exact repeats, both independently
  reconstructed; complete432 statuses and deterministic selection pass. No failure
  prefix or partial campaign was accepted. [Campaign receipt](evidence/receipt.json).
- Complete reader checks use frozen026 independent state/physics/cognition readers,
  C1 response-context checks and the complementary025 physical reader. New native
  Fixed learning must remain empty, with zero adjustment and expected50.
- Fresh post-run001–026 custody:495 portable artifacts,512 raw originals and93
  additional source/review/evidence bindings pass; original027 identity and I1
  counted path projection/reverse checks pass. Source freeze and binary match.
- The unchanged root formatting/Clippy/217 tests and full read-only001–024 archive
  replay validation at658bfa9 are reused with fresh custody guards. The root source
  and fixtures did not change; this task freshly tests the new host and old-host parity.

All723 campaign files were copied byte for byte into `evidence/`; no recompression
or regeneration occurred. [Manifest](evidence-manifest.json) binds each copied file
by SHA256 and length. Per-row histories, independent analyses, native/replay call
receipts and costs are retained. A post-run closure checks raw/compressed hashes,
analysis identity, unique coverage and selection against the published catalogs.
No scientific history, persistent world or unknown output was deleted.

Development failures before publication are preserved in ignored task logs: an
unsupported outer-driver stderr API caused a build failure; a coverage closure
initially counted12 tests before the original five integration tests were included.
Both were corrected before any candidate ran and the complete checks then passed.
A provisional progress message incorrectly inferred no qualifiers from a tail of
null rows; the full ledger established seven and the message was corrected. No
campaign data or selection rule changed.

Detailed local logs remain under `target/material-experience-qualification/`,
including `custody-postrun.log`, build/test/compatibility logs and campaign-A2.
The read-only usage report is
`target/storage-cleanup/material-experience-qualification-usage.json`.
These local operational records accompany the published acceptance and scientific
receipts; they are not replacements for the committed histories.

The [final closure](closure.json) verifies all723 stored file hashes,144 raw/gzip
history bindings,432 unique statuses,288 call receipts, earliest-site/minimum-ID
selection and exact source/binary/legacy archives. Metadata for13680 saved-world
files remains unchanged. The read-only report measured40.83GB logical repository
usage and193.26GB free disk before final documentation publication. Its unknown
category warning (17.83GiB above15GiB) is informational; all unknown content stays
preserved. No cleanup was performed by this qualification task.
