# F7 build decisions (append-only)

Build-lane choices and measurements of package F7. Authority: ADR 0066 with Amendment 1 (Accepted 2026-12-24) and
`docs/design/F7-refresh.md`. Each `DECISION` is revertible on its own.

## F7-WO1 (kinds, metadata, the map type), 2026-12-24, base 810a7315e

**STOP F7-WO1-A (design lane): a premise of A-1 and of WO1's acceptance does not hold.** They say a v2 structure document
is identical except its `compiler` source. The `data_lock` source and the `unit` sources of the units with a method side
move as well. Cause: the implementation sets of the `composed.*` methods hold `compiled.py` and `registry/descriptor.py`,
both edited here by items 1 and 4. `implementation_sha256` of the method then moves, the data lock lists it, and a unit's
declaration carries it as `sides[].method_set_sha256`. Any edit of `compiled.py` does this. Measured on 17 v2 cases
(8 coverage cases, 9 equivalence cases): 17/17 differ after removing `compiler` alone. With the module source hashes read
from the base tree and everything else as on this branch, 17/17 are equal in every member: structure document, model
version, states, verification and checks. So no computed quantity moved. Proposed: A-1 reads "except the `compiler`
source and the sources that carry a method's `implementation_sha256`".

**STOP F7-WO1-B: one pin outside the registered set moved and is NOT re-taken.** `tests/f6/test_template_run.py`
`BASE_MODEL_VERSION` (FB-04), 8923bbc0 -> b3f97698, same cause as A; the test
`test_a_revision_without_a_template_keeps_its_identity` is red. It passes with the base tree's source hashes. Precedent:
"F6-INTEG3-PIN" re-took it for the same cause. Proposed: re-take it as
`FSR2-4dc08514026c@b3f9769844610828151751899ca5ebbe00e30d2301ccdae724d3ad8bc699384e`. WO2 and WO4 may move it again.

- **DECISION F7-WO1-1.** The moved pins are in one commit after the code (the brief), not in the code's own commit (the
  note). The code commit alone is therefore red on them.
- **DECISION F7-WO1-2.** An empty map is refused by the dataclass and by the cross-field check, both
  `differential_map_invalid(empty)`; the schema has `minItems: 1`. A pair whose `holdup_kind` contradicts its `kind` is a
  plain `ValueError` and a schema error: the note gives no reason name for it.
- **DECISION F7-WO1-3.** Payload members `quantity_kind` and `dimension` admit null. `attribute` has both null (they are
  the held attribute's), `angular_momentum` has no registered quantity kind. Alternative: a new quantity kind, which
  A-3b does not list. **Design-lane question.**
- **DECISION F7-WO1-4.** Built-in `holdup_kind` descriptors are `core` (ADR 0066 D17 lists the kind and its seeds as core).
- **DECISION F7-WO1-5.** `holdup_kind_builtin_only` is raised after the package's schema and id prefix checks; the package
  is quarantined, as for every extension refusal.
- **DECISION F7-WO1-6.** The seeds' payloads are in `scripts/registry_builtin.py`; `SEEDED_HOLDUP_KINDS` stays a literal, so
  the test that compares it with the registered set can fail.
- **DECISION F7-WO1-7.** The served surface moved, which note section 4 expects of WO7 only: the quantity kind enum is in
  `list_models`, the registry kind enum in `list_capabilities` and in a replay report. Registered as link c_22 (label
  `F7-A1`, `without_f7`), as X17's kinds were. It has no register entry yet.
- **FINDING F7-WO1-8 (for WO2).** `check_metadata_document` recomputes the v1 structure digest, so the metadata of a
  v2-compiled problem cannot pass it, and dynamic problems are always v2-compiled. The fixtures here use v1 digests.
- **Moved anchors.** `tests/f6/test_structure_v2.py:312` is line 349 at the base. The others used here hold.

**F7-WO1-PIN.**

| Pin | Old | New | Cause |
| --- | --- | --- | --- |
| `compiler_sha256` | 1d8b9be7 | 2a5ffb57 | edits of `compiled.py`, `units/__init__.py`, `registry/{__init__,descriptor}.py`, `units_v2/manifest.py` (comment) |
| built-in `registry_sha256` | 6dfe5bb2 | a62e0140 | five `holdup_kind` descriptors; methods' module hashes |
| served tool list, D_22 | 01991c15 | becc5077 | four quantity kinds and a sentence; `holdup_kind` |
| nine response snapshots (`SNAPSHOT_F7`) | | | the same; without them each is its earlier value |
| descriptor count | 101 | 106 | the five seeds |

**Acceptance.** v1 metadata documents over F0's 61 runs: 76, 0 differing in bytes. v2: `state_sha256` sets, verification and
checks equal in 17/17; structure documents: STOP A. F0 PASS on M1 to M9.
