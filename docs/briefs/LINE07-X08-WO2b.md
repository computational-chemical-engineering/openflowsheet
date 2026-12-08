# LINE07-X08-WO2b (W2): finish `std.decanter` (X08-WO2 step 6; the drum start; A21's PR patterns)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` on main (read it
first). **Hard budget 150k context** (WO2 ran to 194k: read narrowly, by function, `grep -n`/`sed -n`). At the cap commit
what is complete, write where you stopped in `docs/F6_DECISIONS.md` `## X08-WO2b`, end. No push. Report 200-300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08`, base **876a0877** (state
`git log -1`). Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`. A
diagnosis agent (X08-WO2-D) runs beside you in its own detached worktree; it does not touch this tree. Edits allowed:
`src/openflowsheet/application/v2_compiled_run.py` (the dispatch only, step 1), `src/openflowsheet/std/decanter.py`,
`scripts/zero_flow_coverage.py`, `benchmarks/f6/coverage-matrix.json` (through `scripts/coverage_matrix.py --write`),
tests under `tests/`, `docs/F6_DECISIONS.md`. Any other `src/` edit, and anything in `src/openflowsheet/phase/` or
`verify/`, is a STOP. Scratch `~/.cache/line07/x08-wo2b-scratch/`.

## Read first

`docs/F6_DECISIONS.md` `## X08-WO2` (line 2900 on: what WO2 built, findings F1, F2, what is not done); the WO2 brief
`docs/briefs/LINE07-X08-WO2.md` on main (binding sections, steps 5-6, acceptance C3-C5); X08 registration
(`docs/derivations/X08-decanter-registration.md`) §4 and X08.A21 (lines 238-241).

## Decided (orchestrator, DECISION LINE07-X08-WO2-F1)

`v2_compiled_run.py:1009` dispatches the routed drum start by model id (`== "std.flash"`). Replace it with a dispatch
on the unit being routed (the unit has a `phase_routing` entry, the property `_flash_start` already iterates over via
`routed.ports`), placed where the `std.flash` branch is now, so `std.flash` takes the same path in the same order.
Update `_flash_start`'s docstring to say "a routed drum's start". Alternative rejected for now: dispatch on the
`phase_outlet` reactivation kind. Reversible by: that one hunk.

## Facts

- With that dispatch applied (WO2's probe) §4's case CONVERGED with routing vapor = FLUID.2, light = FLUID, heavy =
  FLUID.3, T_drum 335.1677757530086 K, worst amount error 1.38e-15; the certificate FAILED on `stream_point.H` alone
  (finding X08-WO2-F2, F5's stability layer: tm* -8.2e22 at the saturated aqueous outlet). F2 is not yours: keep
  `tests/f6/test_std_decanter.py::test_x08_case_through_the_route` a strict xfail, its reason naming F2 only, and
  assert everything up to the certificate (convergence, routing, T, amounts) in a separate passing test.
- In-memory matrix after WO2: 132 triples, 55 admitted, 23 VERIFIED, 32 not = the 27 named misses + the 5 decanter
  triples. Two tests fail until the table is regenerated (`test_admission_sides::test_the_committed_verdict_table_is_clean`,
  `test_coverage_cases::test_check_on_the_builtin_registry`).
- Open question 8: the generator counts 0 `infeasible` on the decanter's 16 patterns; no change to its judgement.

## Task (one commit per step, `X08-WO2b: ...`)

1. The dispatch (above). Before/after: every `std.flash` row of the regenerated matrix and every existing solve in
   `tests/f6/test_std_flash*.py` / the E-F6-10 (e) tests unchanged (the matrix JSON diff touches only `std.decanter`
   rows; quote `git diff --stat` and a grep that no `std.flash` line moved).
2. The case test split as in Facts.
3. X08.A21's three PR patterns (inlet dormant, every form, Q = 0 under a duty spec; `vapor` dormant at the feed's own
   LL state, Q = 0, `vapor`'s ĥ bitwise its label; `heavy` dormant at a one-liquid state, the lone liquid by `light`),
   label-input counter 0. Where a pattern's certificate trips F2, judge the zero-flow claims (forms, labels, counter) and
   name F2 for the certificate; do not xfail the zero-flow claims.
4. Matrix regenerated: each decanter triple VERIFIED or a typed miss named in `tests/f6/test_coverage_ci.py` `FINDINGS`
   (new finding ids `X08-WO2-F<n>`, n >= 3); E-F6-4's two mutation controls still fail the check.
5. Log `## X08-WO2b`.

## Acceptance (judged on these alone)

- C1 the dispatch: `std.flash` rows of the matrix and its tests unchanged (evidence quoted).
- C2 the case: CONVERGED, routing as §4's table, T_drum and amounts within §5 (quote the worst error); certificate
  strict xfail on F2 only.
- C3 X08.A21: the three PR patterns pass on forms, labels (bitwise), counter 0; `zero_flow_coverage.py --check` exits 0.
- C4 matrix: decanter triples listed with verdict and finding; counts n/55 quoted; every `--check` miss named; the two
  mutation controls fail as required.
- C5 F0 PASS; ruff check and format clean; the battery once at the end: copy `~/.cache/line07/x08-r11a.sh` to
  `~/.cache/line07/x08-wo2b.sh` (GATE tag `x08-wo2b`, diff base 5ef1fc19, exclusions `std/decanter.py`,
  `application/v2_compiled_run.py`, `registry/builtin`), run it through
  `/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh x08-wo2b <cmd>` in the background, wait for the
  notice; report GATE line, pytest counts (0 failed), slice SUMMARY (8/8), matrix count. Start it with >= 40k left.
  Remove `/tmp/slice-e2e-*` afterwards.

## Report (200 to 300 words)

Commits; C1-C5 with numbers; new findings; DECISIONs; where you stopped if at the cap; tokens used.
