# LINE07-X08-WO6 (W2): the RR (C) pass under test (review F-4) and a typed removed amount (X08-WO4-C-4)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` on main (read it
first). **Never use `git stash`.** **Hard budget 120k context**: read by line range, never whole files. At about 100k
commit what is complete, write where you stopped in `docs/F6_DECISIONS.md` `## X08-WO6`, and end. No push. Report
200-300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08`, base 43fb642c (tree clean).
Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`. Scratch
`~/.cache/line07/x08-wo6-scratch/`. Nobody else works in the tree.

## Binding (read these only)

- `docs/reviews/X08-review.md` (worktree) lines 52-61 (F-4) and 63-69 (F-5, already done in X08-WO5).
- `src/openflowsheet/phase/multiphase.py` `_rachford_rice` (the (Fl)/(C) block at about lines 425-440; the (C)
  pass is `if not flat:  # (C)`), and the screen's removal record at about line 537
  (`records.append(f"removed {slot.phase.render()}: amount fraction {gone.fraction!r}")`).
- `src/openflowsheet/phase/contract.py:144-147` (`_REMOVED`, the regex that reads that string back) and its use at
  about line 541 (DECISION X08-WO4-C-4 in `docs/F6_DECISIONS.md` section `## X08-WO4-C`).
- Round 4 rulings `/home/eajfpeters/Code/OpenFlowsheet/docs/derivations/F6-X08-round4-rulings.md` §1 (RR
  termination; the 20 + 2Λ lstsq bound; the 3(π+S)εr KKT gate) and its OQ-R4-2.
- The instrumented RR of X08-WO2c2 in `~/.cache/line07/x08-wo2c2-scratch/` (reuse; do not rebuild).

## Facts

- X08-WO2c2 counted the (C) pass 0 times in 62412 shadow calls; F1 to F4 do not reach it. The review's argument: at a
  held slot p (β_p = 0, g_p < 0) the full Newton component −(h⁻¹)_pp g_p > 0 when h is positive definite, so (C) can
  fire only beside a truncated direction, i.e. with a singular or near-singular h (two bitwise-identical slots plus
  a third at β = 0, or π > S).
- wp/X08 at 43fb642c: battery `x08-wo4c` GATE all 0 but `matrix=1` (the three pr-c1 misses); pytest 5866 passed, 16
  xfailed, 0 failed; slice 8/8; x08-decanter 2/2; F0 9/9; `compiler_sha256` 2459dbb3; registry 26ea37e9.

## Rejected (do not reopen)

Changing what `_rachford_rice` computes (any change of a step, a bound or a tolerance); a new serialized field; a new
catalogue code; a changed refusal message text.

## Task (commits `X08-WO6: ...`)

1. **F-4.** A bounded, deterministic search over constructed RR operands with a singular h (the two families above;
   state the grid), with the instrumented RR. If a call takes (C): commit it as a test in `tests/f5/` (operands as
   exact float literals or `float.fromhex`), asserting the pass is taken, KKT within 3(π+S)εr and at most 20 + 2Λ
   lstsq calls. If none takes it within the grid: add a docstring sentence at the (C) pass stating that it is not
   reached on the searched families and why (the review's argument), and log the grid and the count.
2. **X08-WO4-C-4, typed.** Carry the removed slot and its amount fraction as data beside the screen's string record
   (for example a tuple of `(label, fraction)` on the object that holds the records today), with the string itself
   byte-unchanged; switch `contract.py` to read the data and delete `_REMOVED`. If the holder is serialized anywhere
   (a certificate, a bundle, R0, a hash input), **STOP** and log it as X08-WO6-Q1.

## Acceptance (judged on these alone)

- **C1.** Step 1's outcome with its numbers (grid size, calls, (C) count; the test, or the docstring and log).
- **C2.** `pytest -q tests/f5 tests/x08 tests/f6/test_coverage_cases.py` 0 failed;
  `tests/f5/test_boundary_diagnostics.py` 91 passed, 10 xfailed as at base; `_REMOVED` gone (`grep`).
- **C3.** The battery: copy `~/.cache/line07/x08-wo4c.sh` to `~/.cache/line07/x08-wo6.sh` (tag `x08-wo6`), run
  `/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh x08-wo6 bash ~/.cache/line07/x08-wo6.sh` in the
  background (about 2 h), one completion notice, no polling: GATE all 0 but `matrix=1`; pytest 0 failed; matrix 50/53,
  VERIFIED rows byte-identical; slice 8/8; x08-decanter 2/2; F0 PASS. `compiler_sha256` moves only by the phase/
  bytes you changed: registered as a DECISION with its cause. Any certificate, R0, bundle, replay or served-digest move
  is a STOP.
- A miss is a STOP: commit what is complete, log where you stopped, report.

## Report (200 to 300 words)

Commits; C1-C3 with numbers; hash moves old -> new; DECISIONs; findings; tokens used.
