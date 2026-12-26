# LINE08-X13-WO8: W4 to W6 of the X13 rulings, then the closing work of the trial

Build lane, `sonnet-implementer`. Rules: `docs/LINE08_RULES.md` sections on stops, git and runs only. Worktree `.claude/worktrees/x13`, branch `wp/X13`, after X13-WO7. Do not spawn sub-agents, do not push. **Budget:** 200k tokens.

**Authority.** `docs/derivations/X13-rulings.md` section 9, rows **W4, W5, W6**, with rulings 2, 5 and 8b; ADR 0082 Amendment 1 and ADR 0065 notes 14-1, 14-2 (Proposed; build them, the merge waits). `docs/X13_UNITS_CHECKPOINT.md`: where things are, which generators and counts a change moves, how pins are re-taken.

**Task, one commit group each.**
1. **W4.** Read the coverage test first (`tests/x13/test_x13_nodes.py`, `scripts/zero_flow_coverage.py`). `std.pfr` gets the two forms `reactor_at_rest` (trigger the inlet) and `reactor_dormant` (trigger the outlet) as Amendment 1-2 says; the coverage gate reads the list of registered exceptions of note 14-2, with one entry. If a pattern of `std.pfr` still fails, in particular in the set "T specified", report it and stop that row: no exception is admitted for it.
2. **W5.** The notice `rate_beyond_resolution` with its catalogue entry; A18's test as the spec now has it; the threshold and the text from X13-spec, not chosen by you.
3. **W6.** `application/v2_run_report.py`: the point whose closure reason is `zero_flow` is skipped too. Test on `std.heater` and on `std.gibbs_reactor`. This fault is in 0.7.0 as well: one line for the CHANGELOG under Unreleased.
4. Remove the comment in `tests/x13/test_x13_unit_refusals.py` that calls A16's code open (ruling 1).
5. **Not in this order (changed 2026-12-25 before the launch):** the closing work (pins, all generator checks, prepush, the wide run) moves to X13-WO9, after the rulings of D08-X13-R6. Here: the touched tests, `tests/x13`, the catalogue and message checks, ruff, mypy.

**Rules of the task.** No tolerance and no registered value changes. No result of another unit moves. A test is never loosened. What is not decided by the rulings goes to the checkpoint's question list.

**Acceptance.** W4 to W6 with their tests and controls (controls in a scratch copy); every converged case of `tests/x13` keeps its state; `tests/x13`, `tests/test_msg_coverage.py`, `tests/test_f1_operations.py`, `tests/test_f3_operations.py`, `tests/test_package_imports.py` and the zero-flow coverage tests 0 failures; `codehealth diff --base 53f5c7b56` no rise. X13-WO7 added `steady_state_not_found` to the same catalogue: follow its commits. Register numbers R-1246 to R-1249. Run through `~/.cache/line07/light.sh` (one core). Update `docs/X13_UNITS_CHECKPOINT.md`. **Report (200 to 300 words):** per row the result and the numbers, what failed or was not run, open questions, head commit.
