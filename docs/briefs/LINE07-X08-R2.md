# LINE07-X08-R2 (W2): Q1.A9 (b) on a formation-enthalpy water store (ruling 2); (c)'s counted xfail retired (ruling 3)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
**Hard budget 150k context**: at the cap commit what is complete, write in `docs/F6_DECISIONS.md` `## X08-R2` where you
stopped, end. No push. Report 200 to 300 words. Read narrowly (`grep -n`, `sed -n`); read by function.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08` (head 3037e132, the X08-R9
result; `git log -1` and state it). Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH
PYTHONPATH=src:.:scripts`. No other agent runs. **Tests and test-only fixtures only**: edits in `tests/f6/` (and
`tests/f4/compose_support.py` only if a helper must be generalised, without changing what its existing callers get).
`src/` is read-only for this order; a needed `src/` change is a STOP (report it). Scratch under
`~/.cache/line07/x08-r2-scratch/` (not `/tmp`).

## What is binding (read these lines only)

- `docs/derivations/F6-X08-batch-rulings.md` (on main, `/home/eajfpeters/Code/OpenFlowsheet/docs/derivations/`)
  §2 lines 108-139 and §3 lines 141-164. The texts 7-4 are the orchestrator's; do not edit ADRs or the sheet.
- `docs/F6_DECISIONS.md` on wp/X08: the E-F6-7 table near line 2018 and the status lines near 2035 and 2063.

## Facts established

- `tests/f6/test_reactivation.py`: `_problem(n)` (line 68) builds FB-04's revision on `stack()` (FB-04's s05 store,
  datum 0). `test_c2_feed_seed_clears_the_floor` (strict xfail, line 172-180) and
  `test_c2_mutation_keeping_the_label_is_refused_out_of_domain` (strict xfail, 307-319) are ruling 2's targets.
  `test_c2_mutation_keeping_the_label_counts` (293) passes on the datum-0 store: since X08-R1 the label-kept mutation
  converges, counted. `FLOOR = 1.3e7` (line 51).
- On the s05 store ĥ_l(300 K) = -2.435e6 J/kg: correct for datum 0 (ruling 2). Expected on a formation store: about
  -1.586e7 J/kg; record the measured value.
- **The formation record already composes in F4's tests**: `tests/f4/compose_support.py:88`
  `water_with_formation(store, offset=0.0)` registers s05's H2O plus l01's `formation` (and its `sources`) in the
  stack's in-memory project store and returns a `composed.iapws95-v1` lock (ADR 0063 Amendment SL-09; used by
  `tests/f4/test_convention.py:591`). Reuse that record (ruling 2: "reuse ... if F4's tests already compose one"); no
  new committed fixture file is then needed. Your job is to get FB-04's revision to resolve H2O to that record's SHA on
  that store (the revision's component reference, or the material built on the formation lock), the anchor composed
  as `ELEMENTAL-ref-v1` without `anchor_defaulted`. Check that before asserting anything.
- `tests/f6/test_reactivation_flash.py:237-247`: strict xfail `test_q1_a9_c_mutation_keeping_the_label_counts_or_is_refused`
  (ruling 3 deletes it). `test_q1_a9_c_mutation_keeping_the_label_fails_the_bitwise_seed` passes and stays.
- X08-R9 battery at 3037e132: 4897 passed, 12 xfailed, 0 failed; slice 8/8; matrix 19/50; F0 PASS.

## Task (one commit per step, `X08-R2: ...`)

1. The formation leg in `tests/f6/test_reactivation.py` (parametrise or a second `_problem` builder; the datum-0 leg
   stays as it is): on the formation store, |ĥ_S1| > 1.3e7 J/kg at the warm opening and bitwise equal to its causal
   evaluation; count 0; warm root `SAME` as cold (≤ 1e-9, signature equal). The label-kept mutation: count ≥ 1 and the
   opening refused out of domain (EVALUATION_ERROR, DomainError text recorded in the log). This removes both strict
   xfails above on that leg (the floor test and the refused-out-of-domain test run on the formation store; the datum-0
   leg keeps the count ≥ 1 mutation and no floor, no domain refusal).
   **If the formation store does not compose** (any `anchor_*` refusal, or `anchor_defaulted`): stop this step, keep
   the strict xfails, record the refusal verbatim as ESCALATION X08-R2-Q1 and go on to step 2.
2. Ruling 3: delete `test_q1_a9_c_mutation_keeping_the_label_counts_or_is_refused`; cite "LINE07-X08 ruling 3" in the
   E-F6-7 table in `docs/F6_DECISIONS.md`. Optional (c-r) only if budget remains after step 3: V -> `std.heater` ->
   sink, label kept at the restart counts ≥ 1 at the `reopen` site; if not built, say why in one line.
3. Log `## X08-R2` in `docs/F6_DECISIONS.md`: measured ĥ_S1 on both stores, the DomainError text, the E-F6-7 rows'
   status (expected: all met after R1, R9 and this order; say which are not).

## Acceptance (judged on these alone)

- C1 on the formation store: floor test passes (measured ĥ quoted), bitwise causal seed, count 0, `SAME` as cold.
- C2 the formation-store mutation: count ≥ 1 and refused out of domain; the two strict xfails gone (or ESCALATION
  X08-R2-Q1 with the refusal text, xfails kept).
- C3 the datum-0 leg unchanged and passing; the (c) counted xfail deleted; the (c) bitwise mutation test passes.
- C4 `git diff 3037e132 -- src/` empty; no registered digest moves; F0 PASS (`python scripts/corpus_identity.py
  --check`); ruff check and format clean.
- C5 the battery once at the end: copy `~/.cache/line07/x08-r9.sh` to `~/.cache/line07/x08-r2.sh` (GATE tag `x08-r2`,
  diff base 3037e132, read-only list = all of `src/openflowsheet`), run it through
  `/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh x08-r2 <cmd>` in the background, wait for its
  notice; report the GATE line, pytest counts (expected: passed up, xfailed down by 3 if C2 holds), slice SUMMARY
  (8/8), the matrix count (19/50). Start it with at least 40k context left.

## Report (200 to 300 words)

Commits; C1-C5 with numbers; DECISIONs, escalations and findings; tokens used.
