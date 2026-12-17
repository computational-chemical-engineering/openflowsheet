# LINE07 VR: merge card (sent to hub as DECISION-REQUEST 2026-12-14)

Card id: `ofs-line07-vr-merge`. Sent after CI 49165151416 (ci, wp/VR e841c340) succeeded on every leg and codex's
VR-MERGE-1 reply (`no technical objection to presenting option A at 4a2b8d6b`).

## Facts for the card

- Tested head e841c340; merge candidate 4a2b8d6b (manifest `evidence/VR/e841c340.../manifest.json` status `tested`, its
  harvest rows, HARVEST_SIZE (123, 1312, 186), support matrix; no production change after the tested SHA).
- CI 49165151416: ubuntu 23738, arm 23708, macOS 20467, Windows 20260, default-install 20100 passed, 0 failed each;
  mypy 507 files; identity success; codehealth red (informational; debt 322.80 -> 342.40).
- Delta from main's merge base 692a7385: 19 commits, 8 src files (+425 -20): V-1 specification rows
  (`verify/specification_check.py`), V-2 replay outcome (`run/replay*`, `run/manifest.py`), V-3 phase-report
  reconciliation (`verify/v2_certificate.py`). ADR amendments signed on `ofs-line07-vr-amendments` (A).
- `git merge-tree` main wp/VR: clean; main changed only docs since the base.
- Follow-ups carried: review items 3 (one dormancy helper) and 4 (route-level derived coverage and its guard, before
  that route is enabled, W3-WO13); the codehealth debt.

## Action texts (verbatim)

A: "Merge wp/VR at 4a2b8d6b into main with a merge commit; on main run scripts/corpus_identity.py --check (F0),
tests/test_t08_w2_support_envelope.py, tests/test_m07a_harvest.py, tests/test_f1_builtin_identity.py and
scripts/registry_builtin.py --check; push main once only if all pass (stop on any drift); then delete the vr worktree."

B: "Do not merge now; nothing is pushed."
