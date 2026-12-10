# LINE07-F5-WO2b-4b (F5-WO2, part b, order 4b): close WO2b-4's two STOPs

Build lane, `sonnet-implementer` (complete spec, two isolated edits and a battery). **Do not spawn sub-agents
yourself.** Rules: `docs/LINE07_RULES.md` on main (read it first). **Budget 100k context**: read by line range. No
push. Report 150-250 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08`, base **78c6ebe7** (clean).
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`. Scratch
`~/.cache/line07/f5-wo2b4b-scratch/`. Log: a new section `## F5-WO2b-4b` in the worktree's `docs/F5_DECISIONS.md`
(read `## F5-WO2b-4` there first: its STOPs F1 and F2 and how it measured C0).

## Rulings (on main `docs/LINE07_DECISIONS.md`, last entries)

- **LINE07-F5-WO2b4-F1:** wilson-ig-v2's coverage `vapour` basis 370 -> 360 K. At 370 K the compressor's real outlet
  O1 is 402.83 K, above the method's T domain (300, 400) K.
- **LINE07-F5-WO2b4-F2:** the verifier's point request (`verify/v2_certificate.py:115-117` `_PHASE_OUTPUTS`, used at
  :801) asks every point for `entropy_flow`, which no code reads; composed.pr-c1-v1 has no `s`, so its six points
  are refused before `phase_check`. Request `entropy_flow` only when `"s"` is in the method's described properties;
  every native and wilson request stays exactly as today.

## Task (commits `F5-WO2b-4b: ...`, one per step)

1. **Measure, then edit the basis.** At 360 K, 1e5 Pa, z (0.3, 0.3, 0.4) on wilson-ig-v2, measure as WO2b-4's C0 did
   (reuse its scratch script under `~/.cache/line07/f5-wo2b4-scratch/`): the TP signature (must be VAPOR only), the
   compressor's isentropic point T and real outlet O1 T, the heater outlet T. All three must lie inside (300, 400) K
   with at least 2 K margin. If any fails, STOP with the numbers (do not pick another T). Otherwise set T 360.0 in
   `benchmarks/f6/coverage-bases.yaml` (the wilson `vapour` line) and run `scripts/zero_flow_coverage.py --check`.
2. **The request.** In `verify/v2_certificate.py`, build the point request per method: `mixture=("T",
   "enthalpy_flow", "entropy_flow")` when the method describes `s`, else `("T", "enthalpy_flow")`. Keep the name
   `_PHASE_OUTPUTS` for the full request. Find how the method is reachable at :801 by reading :760-805; do not add a
   new import path into `verify/` from `phase/`.
3. Tests: add to `tests/f5/test_delegated_verifier.py` one test that a pr-c1 heater case's certificate has its
   `phase_admissibility` rows evaluated (not `unsupported`), and one that the native request is unchanged (the tuple
   at an iapws95 point equals the old one).

Edit only `benchmarks/f6/coverage-bases.yaml`, `verify/v2_certificate.py`, `tests/f5/test_delegated_verifier.py`, the
log. Anything else is a STOP.

## Acceptance (judged on these alone)

- **C1.** Step 1's numbers in the log; all inside with 2 K margin.
- **C2.** Battery: copy `~/.cache/line07/f5-wo2b4.sh` to `~/.cache/line07/f5-wo2b4b.sh` (GATE tag `f5-wo2b4b`, diff base
  78c6ebe7, src exclusions `verify/v2_certificate.py`), run through
  `/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh f5-wo2b4b bash ~/.cache/line07/f5-wo2b4b.sh` in
  the background, wait for the notice: `matrix=1` allowed, `verified_rows=0` (33 base rows byte-identical), pytest
  exactly 1 failed (`test_check_on_the_builtin_registry`), all else 0; slice 8/8; F0 PASS. `compiler_sha256` cfbfa5a5
  -> new registered in the log if `verify/v2_certificate.py` is in `COMPILER_MODULES`, else unmoved.
- **C3.** The battery's matrix run: **50/55 VERIFIED**, the 5 misses exactly pr-c1 compressor, turbine, pump, flash,
  decanter. Fewer is a miss: list each row and its failing check.
- A miss is a STOP: commit what is complete, log where you stopped, report.

## Report (150 to 250 words)

Commits; C1-C3 with numbers; anything you could not do as specified; tokens used.
