# Work order W3-RV3: no untyped `DomainError` out of the reactor start (Opus)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first;
code-health rule and the pre-push lint rule apply). Report 200-300 words. Context cap about 120k: the change is small.

## Task

Finding W3-RV2-F1 (`docs/W3_DECISIONS.md` on wp/W3, lines 2712-2722, item (b)): `std.conversion_reactor` R-100 in T
mode, with Cl2 fed at 100.798304444444445 mol/s (short of what the specified conversion consumes), raises
`DomainError("reactor_start:S3: amounts (0.0, -100.798..., ...) are not finite and non-negative")` out of
`run_v2_compiled`, untyped. The start is `_reactor_start` (`application/v2_compiled_run.py:1674`), dispatched from
`_STARTS` (`:1821-1823`) at `:1405-1406`. W3-R1-2's rule (`docs/W3_DECISIONS.md` line 546, rulings §1 (b), (d)) is
that a material `DomainError` never ends the v2 run untyped or `unsupported`; W3-WO6b-1 (line 2245) is the precedent
for a start-time failure ending as a typed, uncertified failed run. Work in
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3` (wp/W3, clean at a6155610). One code commit, one test
commit, one log entry under `## W3-RV3 (...; Opus; brief docs/briefs/LINE07-W3-RV3.md), 2026-12-19`. Do not push.

1. Find every `_STARTS` entry that can raise `DomainError` (or another untyped exception) from a property or state
   evaluation at the start, not only the reactor's. List them in the log.
2. Make each end as an existing typed outcome, by the same mechanism the route already uses for a start or opening
   failure (W3-R1-2, W3-WO6b-1). Prefer one seat (where `_STARTS` is called) over per-start edits. The start must not
   clamp the amounts or change any start value on a run that does not fail today.
3. **STOP** and report, without building, if the existing rules do not determine which typed outcome this is (for
   example if it reads as an infeasible specification that should be refused at compile, which is a design-lane
   question).

## Acceptance (judged on this alone)

1. A test reproducing (b) exactly: before the fix it raises the untyped `DomainError` (run once at a6155610, logged);
   after, `run_v2_compiled` returns a typed outcome, uncertified or graded FAILED/UNVERIFIED, never VERIFIED, and the
   message names the unit and the start.
2. Bit-identity: F0 (`python scripts/corpus_identity.py --check`) PASS; `coverage_matrix --check` and
   `registry_builtin --check` clean; `tests/w3 tests/f6` with thread pins (`OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
   MKL_NUM_THREADS=1`, `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.`) = a6155610's
   971 passed 2 xfailed plus the new tests, 0 failed (log to a file; quote the summary line; run in the background).
   If the compiler digest or a pin moves, report it and STOP before re-pinning.
3. `msg_catalogue.py check` PASS if a message is added; whole-tree `ruff check .` and `ruff format --check .` clean;
   `mypy` (as `scripts/check.sh` runs it) no new errors.
4. `codehealth diff --base a6155610` for the touched files: report the numbers; no rise above +3.0 without a DECISION.
