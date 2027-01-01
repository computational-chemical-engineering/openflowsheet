# X28F-COLD: three faults of the cold route on a flash with a recycle (`opus-engineer`)

Worktree `.claude/worktrees/x28f`, branch `wp/X28F` (from `main`). Rules: `docs/LINE08_RULES.md` and, through it, `docs/LINE07_RULES.md`. Context 300k tokens planned, 350k hard stop. Do not spawn sub-agents yourself. Do not push.

## Facts (X28-DESIGN, `wp/X28`: `docs/design/X28-std-optimisation.md` R2 and section 3 M3, `spikes/x28/RESULTS.md`; script `spikes/x28/held_set_prototype.py` in worktree x28)

The case: a `std.*` flash with a recycle, Peng-Robinson, the duty fixed, cold runs through `run_v2_compiled`.
- **X28-F1:** duties 375 and 450 kW end `BOUND_BLOCKED`, between two regions that solve, towards the dew point.
- **X28-F2:** within about 1e-3 W above a bubble point the run is refused with `reactivation_seed_unavailable`.
- **X28-F3:** a `DomainError` of the routing closure leaves `run_v2_compiled` uncaught (seen once, in a sweep of 10 duties from 0 to 900 kW).

## Task

1. Reproduce each in a script of this branch that uses the public entry, without the optimiser. Say which released versions have it: try tag v0.8.0's tree if it is cheap.
2. Find the cause of each, by evidence and not by likeness.
3. **F3:** repair it. A refusal inside the closure must end in a typed result with a message, never in an exception. Look for the same gap at the other callers of that closure.
4. **F1 and F2:** repair them only if the cause is a plain fault, where the code does not do what its design note or ruling says. If the repair would change the globalisation, the phase controller's contract, a tolerance or any numerics of a case that solves today, stop: write the cause, the options and their cost for the design lane, and leave the code.
   Nothing that solves today may move by a digit.
5. A regression test per repaired fault, and one test per fault left open that records today's outcome as a known failure, marked as such.

## Acceptance

The tests of the files you touch and the phase, units_v2 and application tests that import them pass; `scripts/corpus_identity.py --check` (F0) passes with 0 rows moved (through `.claude/skills/line07/run.sh` or `~/.cache/line07/wide.sh` if it is long); `ruff check .`, `ruff format --check .`; `codehealth diff` by `docs/LINE07_RULES.md`. Findings and choices go to `docs/X28F_DECISIONS.md`.

## Report

300 words: per fault the cause with `file:line`, repaired or for the design lane, with the numbers before and after; the printed summary lines of the gates; the commit ids.
