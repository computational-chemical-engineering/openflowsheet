# Work order CH07-RFIX (Sonnet): the reviewer's should-fix S1 and S2

Status: brief, 2026-12-20. Standing rules: `docs/LINE07_RULES.md` (read it). Branch `wp/CH07`, worktree
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/ch07`, WO base `ab761927`. Review:
`docs/reviews/CH07-review.md` on main, section "Should-fix" (read S1 and S2 there). Plan:
`docs/design/CH07-split-plan.md` section 6 (gates). Do not spawn sub-agents yourself. Do not push.

## Task

Two behaviour-neutral edits, one commit each, then the gates.

1. **S1.** Move the `_Frame` dataclass from `src/openflowsheet/verify/phase_check.py` (about line 646; data only)
   into `src/openflowsheet/verify/phase_check_reads.py`, verbatim (same fields, order, defaults, decorator). In
   `phase_check.py`, import `_Frame` from `phase_check_reads` beside the helpers it already imports from there. In
   `phase_check_reads.py`, drop `_Frame` from the `TYPE_CHECKING` import of `verify.phase_check` (remove that
   `TYPE_CHECKING` block entirely if nothing else remains in it). `_framed` stays where it is. Nothing else changes:
   no reordering, no renames, no other moves. If `_Frame`'s body references a name only `phase_check.py` defines, STOP
   and report (do not move that name too).
2. **S2.** `scripts/rr1/probe.py` lines 61, 65 (`mp._rr_newton`) and 87, 96 (`mp._rr_direction`, read and then
   patched) refer to names that moved to `openflowsheet.phase.rachford_rice`. Retarget those four uses to that module,
   following how `scripts/rr1/record.py` and `scripts/rr1/record_b.py` were retargeted (look at them first). Check by
   running `python scripts/rr1/probe.py --help` or, if it has no CLI, `python -c "import runpy; ..."` up to the
   point where it imported and resolved the names; record what you ran.

## Acceptance (all at the last commit; environment `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
PYTHONPATH=src`, tools by absolute path from `R=/home/eajfpeters/Code/OpenFlowsheet`)

- `tests/f5/test_phase_check_c1.py` and every test under `tests/` that names `phase_check` (grep) pass.
- G3a and G3b as in plan section 6 with DECISION CH07-WO0-G3SPLIT (`docs/CH07_DECISIONS.md`): G3a 4628 passed 0
  failed; G3b 309 passed 0 failed. Run them through `$R/.claude/skills/line07/run.sh <name> ...` with
  `run_in_background` and wait for the job's end notice (never wait on `pgrep`); read logs only by `tail`/`grep`.
- G4 `scripts/corpus_identity.py --check`: PASS M1-M9.
- G6 `$R/.venv-codehealth/bin/codehealth diff --base ab761927 --head HEAD`: DIFF PASS.
- G7 whole tree `ruff check .` and `ruff format --check .` clean; `mypy` 0 errors (main `.venv`).
- G9 `codehealth arch`: violations and cycle edges at or below 102 / 1 cycle / 11 edges.
- `git diff --stat ab761927 HEAD` lists only the three files above plus `docs/CH07_DECISIONS.md`.

Log one entry `## CH07-RFIX` in `docs/CH07_DECISIONS.md` with the gate numbers and the commits; commit it (named
paths). A miss is reported as a miss; do not relax a check.

## Report

200-300 words: commits, each gate's number, anything you stopped on.
