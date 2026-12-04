# LINE07-F4-WO5c (W2): the X08 records profile, `pr_kij` as a parameter set, the v2 run route through `compose_method`

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
**Hard budget 120k context**: at the cap commit what is complete, write in `docs/F4_DECISIONS.md` where you stopped,
end. No push. Report 200 to 300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08-f4c`, branch `wp/X08-F4C` (from `wp/X08`
at its head when you start; the orchestrator merges it back). Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`. Another engineer works at the same
time in `.claude/worktrees/x08` on `phase/`; do not edit `phase/` and do not touch that tree. Note: E-F1-10's
catalogue scan once reported a file from a concurrent worktree; if it fails on a path outside your tree, re-run that
test alone and say so.

## Facts

- F4-WO5b (`docs/F4_DECISIONS.md` § F4-WO5b, :410 on): `methods/native.py`; `compose_method` sends a `NativeMethod`
  to `compose_native`; E-F4-7 met through the callback (0.0460, bar 0.1; delegating 0.8996, bar 1.05). Not done: the
  X08 records profile ("needs a new `pr` mapping in the legacy importer plus `pr_kij` as a parameter set; until then a
  lock with a parameter set is refused `records_not_delegable`"); "the v2-compiled run still calls `compose`
  directly". Its next steps are written in `docs/F4_DECISIONS.md`.
- **The anchor question is already ruled:** registration finding F2's default, accepted by the orchestrator
  (`docs/LINE07_DECISIONS.md` 2026-12-04): a record without formation data takes anchor `ig` with datum 0 on
  ELEMENTAL-ref-v1 (FB-04's precedent; `docs/derivations/X08-decanter-registration.md:41-42`). Implement that; do not
  refuse it as a missing anchor.

Known failing on your base: `tests/test_f8_v2_route.py::test_fr2_f6_model_version_moves_only_by_the_descriptive_members`
(the FR2 compiler pin; the other engineer fixes it as F5-W2a's Task 0). Do not edit that test; report its status.

## Task

1. The `pr` mapping and `pr_kij` parameter set so a lock holds `benchmarks/x08/components.yaml` (W, H, HO, k_ij) and
   composes `cubic.pr-v1` from it, anchor `ig` datum 0.
2. The v2-compiled run route calls `compose_method` (so a native method is reachable from a public run), with every
   existing composed method's result and `self_sha256` unchanged.
3. Q9.A4 / Q9.A7 (`docs/adr/0063-F4-property-methods.md:213-221`): still blocked until F5 discovers phases for a
   single-fluid method (F5-W2a lifts `phase/labels.py:36-45` in parallel). Write the two tests so they run on the
   route, marked with the exact refusal they meet today, and log that they close after the F5-W2a merge. No skip
   that hides a pass condition.

## Acceptance (judged on these alone)

A test that composes `cubic.pr-v1` from the X08 records through a lock and evaluates PR-VLLE's three phases equal to
F4-WO5's direct values bitwise; the route test above; existing composed methods' `self_sha256` unchanged (pr-c1
435cdaa9, wilson 04f53154, iapws95 1b6c459e, coolprop 880f9f1c); `tests/f4`, `tests/f6`, `tests/test_f8_*.py`, `tests/test_f1_*`, the surface suites,
`python scripts/slice_e2e.py` SUMMARY PASS 8/8, `scripts/registry_builtin.py --check`, F0 PASS, ruff clean. Commits
`F4-WO5c: ...`, named paths.

## Report (200 to 300 words)

Commits; the profile and the k_ij storage; the route change; digests moved; Q9 status; F0; slice_e2e.
