# LINE08-F7-WO2c: the derivative in the column of an absent component, for dynamic problems

Build lane, `opus-engineer`; the package's `reviewer` pass comes after WO8. Rules: `docs/LINE08_RULES.md` sections on stops, git and runs only. Worktree `.claude/worktrees/f7`, branch `wp/F7`. Do not spawn sub-agents, do not push.

**Budget.** 300k tokens of context planned, hard stop at 350k; at most 60k for reading before the first code. Read ranges, print one summary line per run. At the stop commit what is complete, write in `docs/F7_DECISIONS.md` where you stopped, and end.

**Task.** Section 7 of `docs/derivations/F7-absent.md`, items 1 to 5: `implicit_rows(entering=True)`, `MaterialModel.entering`, `PointEvaluation.no_derivative`, the delegated face without `s`, the switch in `compile_units`, the tests. Items of WO6a and WO6b (section 3's rules, AB8, AB11 to AB13) are not yours.

**First, before any code: a premise check of at most 15 minutes.** Which identities contain the files you edit (`phase/multiphase.py`, `material/model.py`, `methods/delegated_face.py`, `units_v2/compile.py`)? `COMPILER_MODULES` in `compile/structure_v2.py`; the module sets behind `implementation_sha256` of the methods and `BASE_MODEL_VERSION` (STOP F7-WO1-A in
`docs/F7_DECISIONS.md` tells how they are built). Only `compiler_sha256` may move. If `delegated_face.py`, or another of them, is in a method's set: build items 1, 2 and 4, report the affected cases through `no_derivative` instead of item 3 (a dynamic point on a delegated method with an absent component names it), log it as a DECISION with the list of identities, and go on.

**Read.** `docs/derivations/F7-absent.md` sections 1, 2, 4, 6, 7 and 10. `phase/multiphase.py` lines 270 to 300 and 1222 to 1350; `material/model.py`: `PointEvaluation` (353), `detached` (665), `_evaluate_two_phase` (1313), `_evaluate_face` (1384), `_face_solved` (2084); `methods/delegated_face.py` lines 1 to 180; `units_v2/compile.py`, `compile_units` (912).
`docs/derivations/scripts/f7_absent.json`: the member names of `cases`, `rank` and `traces`. `tests/f7/tank_support.py`, `tests/f7/test_probe_tank.py`: `test_the_column_of_an_absent_component`.

**Facts.**
- The formulas of section 1 are checked by a second derivation: 38 of 38 columns within 3.9e-12. Section 10 lists the corrected sentences.
- The scratch prototype of the ruling, which agreed to 2.0e-10: `/home/eajfpeters/.cache/line07/tmp.v5vCYhMBVw/proto.py`. Read it, do not copy it blindly.
- A component that no active phase holds (N2 over liquid NH3 of `composed.pr-c1-v1`) has no column: +0.0 and named in `no_derivative`. Below 1e-12 mol its flash ends in `FlashError`: known, not yours.
- The brief of X13-WO3b runs beside you on `wp/X13` and edits `material/model.py`, `phase/flash.py` and `units_v2/compile.py`. Keep your edits small and local, so that the merge is easy.

**Rules of the task.** With the switch off every operation is today's, in the same order: no steady Jacobian changes a bit. No substitute amount, no threshold: the predicate is `n_c == 0.0` after signed-zero normalisation. No call of a property method is added for a steady problem.

**Acceptance.**
1. F7.AB1 to F7.AB7, F7.AB9, F7.AB10 with the registered tolerances and controls (AB4 as far as the premise check allows); F7.AB14.
2. AB2 on every column of `ProbeTank`, all six cases; the pinned test of the wrong column is replaced.
3. AB3's control: the switch forced on for a steady point with an absent component changes its Jacobian; without it all v2 cases are equal to the base in every member under the base's source hashes (the method of F7-WO2a).
4. The number of property calls of a dynamic step with an absent component, before and after: a number, not a gate.
5. `tests/f7`, `tests/f5`, `tests/f6`, `tests/test_package_imports.py`, `tests/test_x01_example_plugin.py`, F0 (`scripts/corpus_identity.py --check`), whole-tree ruff and mypy, `codehealth diff` without an unexplained rise. Pins that carry `compiler_sha256` re-taken last, in a commit of their own with the cause.

Environment: `/home/eajfpeters/Code/OpenFlowsheet/.venv/bin` first on PATH, `PYTHONPATH=src`, `OPENBLAS_NUM_THREADS`, `OMP_NUM_THREADS`, `MKL_NUM_THREADS` = 1; runs through `~/.cache/line07/light.sh`, a wide test run through `~/.cache/line07/wide.sh`. Temporary files in a folder of your own (`mktemp -d -p ~/.cache/line07`), delete only there.
Scripts that clone or change directory: `set -euo pipefail`; faults only in scratch copies whose path you checked.
Decisions go into `docs/F7_DECISIONS.md`; no new register number (R-1149 covers it). **Report (200 to 300 words):** the premise check's answer, each acceptance number, DECISIONs, pins moved, what was not run, what WO5 needs to know.
