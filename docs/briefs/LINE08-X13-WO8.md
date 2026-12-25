# LINE08-X13-WO8: W4 to W6 of the X13 rulings, then the closing work of the trial

Build lane, `sonnet-implementer`. Rules: `docs/LINE08_RULES.md` sections on stops, git and runs only. Worktree `.claude/worktrees/x13`, branch `wp/X13`, after X13-WO7. Do not spawn sub-agents, do not push. **Budget:** 200k tokens.

**Authority.** `docs/derivations/X13-rulings.md` section 9, rows **W4, W5, W6**, with rulings 2, 5 and 8b; ADR 0082 Amendment 1 and ADR 0065 notes 14-1, 14-2 (Proposed; build them, the merge waits). `docs/X13_UNITS_CHECKPOINT.md`: where things are, which generators and counts a change moves, how pins are re-taken.

**Task, one commit group each.**
1. **W4.** Read the coverage test first (`tests/x13/test_x13_nodes.py`, `scripts/zero_flow_coverage.py`). `std.pfr` gets the two forms `reactor_at_rest` (trigger the inlet) and `reactor_dormant` (trigger the outlet) as Amendment 1-2 says; the coverage gate reads the list of registered exceptions of note 14-2, with one entry. If a pattern of `std.pfr` still fails, in particular in the set "T specified", report it and stop that row: no exception is admitted for it.
2. **W5.** The notice `rate_beyond_resolution` with its catalogue entry; A18's test as the spec now has it; the threshold and the text from X13-spec, not chosen by you.
3. **W6.** `application/v2_run_report.py`: the point whose closure reason is `zero_flow` is skipped too. Test on `std.heater` and on `std.gibbs_reactor`. This fault is in 0.7.0 as well: one line for the CHANGELOG under Unreleased.
4. Remove the comment in `tests/x13/test_x13_unit_refusals.py` that calls A16's code open (ruling 1).
5. **Closing work, after the last change of `src/`:** inventories, counts and pins by the checkpoint's list; each re-taken pin in its own commit with the reason; every generator check of the checkpoint; ruff check, ruff format, mypy; `scripts/prepush.py --base 062c9e4c3`; then **once, on a clean tree: the wide run** `~/.cache/line07/wide.sh x13units-e5` with the 298 files of run `x13units-e2` plus the new test files, F0 included: 0 failures. If something fails, repair it when the cause is an inventory, a count or a pin; anything else is a finding with its numbers, and you stop there.

**Rules of the task.** No tolerance and no registered value changes. No result of another unit moves. A test is never loosened. What is not decided by the rulings goes to the checkpoint's question list.

**Acceptance.** W4 to W6 with their tests and controls (controls in a scratch copy); U1 of the brief `LINE08-X13-UNITS.md` once more at the last `src/` commit (17 of 17 cases, 14 of 14 older units); the wide run 0 failures and F0 PASS at the final code commit; `codehealth diff --base 170e08a4a` no rise. Register numbers: the ones X13-WO7 left of R-1240 to R-1249. Habits as in the brief `LINE08-X13-UNITS.md`. **Report (200 to 300 words):** per row the result, the wide run's line, pins moved, what failed or was not run, head commit.
