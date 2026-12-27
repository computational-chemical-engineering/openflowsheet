# LINE08-INFRA-2: the pre-push command, x10g repaired, the full check set in 30 minutes

Build lane, `sonnet-implementer`. Rules: `docs/LINE08_RULES.md`, its sections on stops, git and runs only. Worktree `.claude/worktrees/infra1`, branch `wp/INFRA-1`. Do not spawn sub-agents yourself.
**Budget.** 150k tokens of context, at most 30k for reading. One summary line per run. At the cap commit what is complete, say where you stopped, and end.

**Why.** The user asked why such failures "show up only at the CI stage, and not much earlier". Past causes: whole-tree lint, stale identity pins, repository-wide counts that a new file or unit moves, generated
files. One command must find all four in minutes, before a branch is pushed.

**Part 1. `scripts/prepush.py`** (tests `tests/test_prepush.py`). `python scripts/prepush.py [--base REV] [--workers N] [--logs DIR]`; default base: the merge base with `origin/main`; default 2 workers. It runs, each step's
full output in a log file, and prints one line per step (`PASS|FAIL|UNMET name seconds log`) and one summary line; exit 1 on any FAIL; every step runs also after a failure.
1. `ruff check .`, `ruff format --check .`, `mypy` (as `scripts/check.sh` calls it), over the whole tree.
2. Pins: `scripts/registry_builtin.py --check` and pytest on `tests/test_f1_builtin_identity.py`, `tests/f6/test_structure_v2.py`, `tests/f6/test_template_run.py`, `tests/test_perf2_reconstruct.py`,
   `tests/test_t08_w2_surface_digest.py`, `tests/test_m07a_surface_chain.py`.
3. Counts: pytest on `tests/test_m07a_harvest.py`, `tests/test_rel_evidence_manifest.py`, `tests/test_wo_ledger.py`; `scripts/wo_ledger.py --check` for lines 0.7 and 0.8.
4. `scripts/generator_checks.py --affected BASE --workers N`. UNMET checks are printed by name and never counted as passed.
5. The test files changed since the base (`git diff --name-only`, untracked included), if not run above.
The script sets `OPENBLAS_NUM_THREADS`, `OMP_NUM_THREADS`, `MKL_NUM_THREADS` = 1 and `PYTHONPATH=src` for its children and uses its own interpreter's directory first on their PATH: a missing one of the three gave
false test errors on 2026-12-24. The lists of steps 2 and 3 stand at the top of the script. A test asserts that every listed file exists. Pytest steps get `--basetemp` under the log directory.
Tests use small fixture commands, not the real suites: a failing step, an UNMET step, all steps run after a failure, the environment of the children.

**Part 2. `docs/derivations/scripts/x10g_reference.py`.** Fails since 12f9ebd88 with `KeyError: 'feed'` at line 106: `std.pid` is a unit model without a material port. In `_facts`, leave out exactly the units whose
manifest has no material port (read the port list, not the name or the missing key), and add a claim that the set left out is `{std.pid}`, so a later unit of that kind is noticed. A unit with a material port and no `coverage.feed`
must still fail. No other claim and no registered number may change. If one changes, stop and report it.

**Part 3. The full set.** `scripts/generator_checks.py --all --workers 7` through `.claude/skills/line07/run.sh` with `LINE07_CORES=7`, in the background, once, after parts 1 and 2 are committed. Limit 1800 s, unchanged. Another agent uses
up to 4 cores: look at `uptime` first and write the load beside the result. Report the time as it is; a miss is a miss. Do not change `s07_reference`'s command or any `cost_s`.

**What not to do.** `t07_reference` stays red (D08-T07-GC19, design lane). No generator but x10g, no generated file, no CI workflow, no dependency.

**Acceptance.** `prepush.py --base main` on this branch: only `t07_reference` may fail, if it is due; its wall time without step 4 is at most 300 s with 2 workers (report it). Control: in a scratch copy of the tree, one stale pin, one unformatted file and
one uncounted manifest each make it exit 1 and name the step. `x10g_reference --check` passes. New tests, whole-tree ruff, mypy pass.
Environment: `/home/eajfpeters/Code/OpenFlowsheet/.venv/bin` first on PATH. Decisions go into `docs/LINE08_INFRA_DECISIONS.md`. **Report (200 to 300 words):** each acceptance number, the three controls, times, what is left.
