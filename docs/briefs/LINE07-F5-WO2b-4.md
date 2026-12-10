# LINE07-F5-WO2b-4 (F5-WO2, part b, order 4 of 5): the verifier on a delegated face

Build lane, `opus-engineer` (certificate logic; scientific-adjacent, the reviewer reads it). **Do not spawn sub-agents
yourself.** Rules: `docs/LINE07_RULES.md` on main (read it first). **Hard budget 150k context**: read by line range,
never whole files (`verify/phase_check.py` is 782 lines). No push. Report 200-300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08`, base **c8c15719** (clean).
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`. Scratch
`~/.cache/line07/f5-wo2b4-scratch/`. Log: a new section `## F5-WO2b-4` in the worktree's `docs/F5_DECISIONS.md`
(read `## F5-WO2b-3b` there first, from line 1609: the 17-case table and the two FAILED rows' diagnosis).

## Authority

Design note on main `docs/derivations/F5-WO2b-design.md`: **5.5** (lines 167-172), section 4 Q2 (supports, Q4.R8),
gate **G7** (section 7). Orchestrator rulings on main `docs/LINE07_DECISIONS.md` (last entries):
**LINE07-F5-WO2b3b-judged** and **LINE07-F5-WO2b3b-basis** (step 0 below). Not this order's: 5.6 admission, the matrix
table rewrite, FINDINGS, `test_check_on_the_builtin_registry` (WO2b-5).

## Facts (measured)

- `verify/phase_check.py`: `phase_check` :163 (face read :181), `_many` :357 (face read :371; a missing face is
  refused there), `_closed_forms` :533, `_stability_many` :562, `_roots` :643, `_models` :691. The C = 1 branch is
  not touched.
- 3b at c8c15719: the 17 composed rows (wilson-ig-v2 11; pr-c1 feed, heater, mixer, sink, splitter, valve) all
  converge in 1 attempt (worst residual 2.91e-11) and end UNVERIFIED (no delegated branch in the verifier) except
  wilson std.compressor and std.heater, FAILED on the method's T domain (300, 400) K: the wilson `vapour` basis is
  390 K (`benchmarks/f6/coverage-bases.yaml:66`), the compressor's isentropic point is at about 415.5 K, the heater's
  outlet `stream_point.O1` at about 408.8 K. A TP flash gives VAPOR from about 355 K at 1e5 Pa (3b's estimate).
- WO2b-2 finding: `indicators.open_tracking` reads `pure_component`, so pr-c1's narrow LIQUID (support {NH3}) is
  tracked as a trial model there, not as the scalar closed form.
- Battery at c8c15719: GATE all 0 except matrix=1 and pytest=1 (`test_check_on_the_builtin_registry`, WO2b-5's).

## Task (commits `F5-WO2b-4: ...`)

0. **Basis** (one commit, ruling LINE07-F5-WO2b3b-basis): wilson-ig-v2 `vapour` T 390.0 -> 370.0 K in
   `benchmarks/f6/coverage-bases.yaml`. First measure at 370 K: VAPOR-only TP signature at 1e5 Pa, z (0.3, 0.3, 0.4);
   compressor isentropic T and heater outlet T inside (300, 400) K with their margins. If either is outside, STOP with
   the numbers (do not pick another T). Run the generators' `--check` that read the bases (`coverage_matrix`,
   `zero_flow_coverage`) and register any hash they move (old -> new).
1. **Verifier** per 5.5: face = `getattr(method, "face", None) or delegated_face(method)`; supports per face;
   `amounts` (outside-support max |n|, tolerance exactly 0.0), `equilibrium` (pairs within supports; z_i > 0 with
   n_{p,i} = 0.0 inside p's support fails, value inf), `stability` (reference = the first active phase whose support
   holds the point's; each active phase a trial on its own model over its support; an absent root is unanswered, not
   a witness). If `open_tracking`'s reading changes any delegated row's verdict, STOP with the row and the numbers.
2. **Tests** `tests/f5/test_delegated_verifier.py`: G7's four mutations (pr-c1 liquid light 1e-30 -> `amounts`;
   vapour NH3 x (1 + 1e-6) -> `equilibrium`; a wilson VAPOR component zeroed at z > 0 -> `equilibrium`; beta shifted
   1e-6 at a PH point -> `spec`), each failing its row; unmutated, all six rows pass on the 17 cases.
3. Log DECISIONs (each isolated) and findings.

Edit only `verify/phase_check.py`, `benchmarks/f6/coverage-bases.yaml` (step 0), the new test file, any hash
registration step 0 forces, the log. Any other `src/` edit is a STOP.

## Acceptance (judged on these alone)

- **C0.** Step 0's measurements in the log, both points inside the domain.
- **C1.** G7: four mutations fail their rows; the 17 cases' six rows pass unmutated (table in the log).
- **C2.** The 17 composed rows VERIFIED in the battery's matrix run (expected 50/55; the 5 misses pr-c1 compressor,
  turbine (WO2b-5 de-admits) and pr-c1 pump, flash, decanter (`liquid`, card prc1-liquid)). Fewer is a miss: name each
  row and its failing check.
- **C3.** G6: the 33 base VERIFIED rows' matrix lines byte-identical (as 3a/3b compared them); `tests/f5`, `tests/f6`,
  E-F5, `tests/test_f8_*` pass; surface suites pass; `compiler_sha256` cfbfa5a5 -> new registered if
  `verify/phase_check.py` is in `COMPILER_MODULES`, else unmoved.
- **C4.** Battery: copy `~/.cache/line07/f5-wo2b3b.sh` to `~/.cache/line07/f5-wo2b4.sh` (GATE tag `f5-wo2b4`, diff base
  c8c15719, src exclusions `verify/phase_check.py`), run through
  `/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh f5-wo2b4 bash ~/.cache/line07/f5-wo2b4.sh` in
  the background, wait for the notice: `matrix=1` allowed, `verified_rows=0`, pytest exactly 1 failed
  (`test_check_on_the_builtin_registry`), all else 0; slice 8/8; F0 PASS.
- A miss is a STOP: commit what is complete, log where you stopped, report.

## Report (200 to 300 words)

Commits; C0-C4 with numbers (matrix count, the rows if fewer than 50); DECISIONs, findings, STOPs; tokens used.
