# LINE07-X08-R3 (W2): `specific_enthalpy` row tolerance in `F6-compiled-v1` (ruling 4)

Build lane, `sonnet-implementer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
Budget 100k context. No push. Report 200 to 300 words.

The spec is complete; do not make design choices. If anything below does not hold as stated, stop and report.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08` (head: the F6-W5b6c result;
`git log -1` and state it). Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH
PYTHONPATH=src:.:scripts`. No other agent runs.

## The ruling (`docs/derivations/F6-X08-batch-rulings.md` §4, lines 166-189 on main; read them)

In `src/openflowsheet/orchestrator/compiled_policy.py`, set `_ROW_TOLERANCES["specific_enthalpy"] = 1e-6` (J/kg,
absolute; relative 0; scale the existing nominal 2.0e5 J/kg). The probe policy `F6-W4b1-probe` is unchanged.

## Task (one commit per step, message `X08-R3: ...`)

1. The edit. Re-pin `policy_sha256(F6_COMPILED_V1)` in `tests/test_f8_route_policy.py` and every fixture or served
   digest the change moves, in the same commit, each with its cause in a comment or the test's registered-move list
   (follow the existing pattern in that file: grep for how earlier moves are registered, e.g. `without_`). Find what
   moves by running `tests/test_f8_*.py tests/test_t08_w2_*.py tests/test_m07a_surface_chain.py` before and after.
2. Remove the strict xfail on `test_cf2_fb04_at_zero_feed_under_f6_compiled_v1` (grep for it); it must pass.
3. Regenerate `benchmarks/f6/coverage-matrix.json` (`python scripts/coverage_matrix.py --write`) and record the 4 POL
   triples (`std.valve`, `std.splitter` x `composed.coolprop-heos-v1`, `composed.iapws95-v1`): each `VERIFIED`, or its
   failure named exactly as the log gives it. Update the strict-xfail reason of the CI matrix test (W5b-6c) if it
   lists POL / F6-W4b1-F2.
4. Log `## X08-R3` in `docs/F6_DECISIONS.md` (on wp/X08): old and new policy sha, every re-pinned digest, the POL
   outcome, the matrix count (was 15/50).

## Acceptance (judged on these alone)

- C1 the edit is the one line; the probe policy untouched (`git diff` shows it).
- C2 `test_cf2_fb04_at_zero_feed_under_f6_compiled_v1` passes; every re-pin registered with its cause.
- C3 the 4 POL triples' outcome and the new matrix count.
- C4 bitwise solves: `tests/f5 tests/f6 tests/test_f8_*.py` pass with no tolerance edited in any test; F0 PASS
  (`python scripts/corpus_identity.py --check`); `ruff check .` and `ruff format --check .` clean.
- C5 the battery once at the end: copy `~/.cache/line07/x08-w5b6c.sh` to `~/.cache/line07/x08-r3.sh` (GATE tag
  `x08-r3`, diff base the head you started from, read-only diff list = `verify phase material methods models std
  units_v2 application`), run it through `/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh x08-r3 <cmd>`
  in the background, wait for its notice, report the GATE line, pytest counts, slice SUMMARY.

## Report

Commits; C1-C5 with numbers; tokens used.
