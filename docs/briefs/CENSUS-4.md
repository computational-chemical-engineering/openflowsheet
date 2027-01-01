# CENSUS-4: the repairs of the review (`sonnet-implementer`)

Worktree `.claude/worktrees/census`, branch `wp/CENSUS`. Rules: `docs/LINE08_RULES.md`. Context 200k tokens, hard stop. Do not spawn sub-agents yourself. Do not push. Input: `docs/reviews/CENSUS-review.md` (7eda27e27); its numbers M, S, D are used here.

## Decisions already taken (orchestrator, 2027-01-01; defaults until the user signs)

- **D1:** real mixtures are told apart by the components that flow; the synthetic A, B, C is one system whichever of its letters flow. So C-MW and C-EW are two cases.
- **Optimisation:** a case needs at least one free direction at its optimum. OPT-A1 leaves (excluded, with that reason).

## Task

1. **M1:** `tests/test_case_census_routes.py`: the 17 RC states and SYN-001-nominal solved through `LocalApplication` as the review describes, each `CONVERGED` and `VERIFIED`, compared with the committed `ours-*.json`: RC exactly on x86-64 Linux and at the registered tolerance elsewhere, REF-08 at its registered tolerance. Also that every recorded `AGREE` holds with these numbers. Then the RC rows are `counted`, `route: revision`, with this test named.
   If one state does not reproduce, its pairs do not count: report it.
2. **M2:** `pairs()` takes comparisons from counted rows only; a control test for an `unsure` and for an `excluded` row. Check the `route` field against the record's own `path` where the record has one.
3. **M3:** STA-05 leaves (excluded, reason as REF-02).
4. **S2, S4, S6, S7:** other verdicts can be carried and are printed (`NOT_COMPARABLE` and `DISAGREE`, listed, never counted); the wrong fields corrected, each after opening its source; line 48 to 49 of the page; counts pinned per family in the test.
5. **S1, S3, S5:** the page says all of (a) to (e), the synthetic drum of TX-4 and TX-9B, and who wrote the vapour-pressure law in IDAES and BioSTEAM, in plain words and near the numbers.
6. **The ruling:** an "Amendment 1 (after the review)" at its end, which lists: the two decisions above; M3; S5; and for the plan the review's "Question 5" point by point, as conditions that each row's registration must meet before a run (row 1 an absolute part; row 3 the tolerance from two trajectories outside the package; row 6 irreversible laws or an ideal-gas method; row 7 new states; row 12 another optimiser, or a line of its own; rows 4, 5, 10 no DWSIM pair booked before the tool-only run).
   Correct the table of its section 1 in place to the new counts, and say how many planned pairs are at risk. Change no other ruling text.

Expected: 58 cases, 31 comparisons, 3 families. Set rows by the rule, then count; report a difference, do not repair it.

## Acceptance

`python scripts/case_census.py --check` exits 0; both census test files pass here, and in the environment of CI's `default-install` (`~/.cache/line07/default-venv/bin/python`); `ruff check .`, `ruff format --check .`, `mypy` as `scripts/check.sh` has it; `codehealth diff`. If the new test takes more than about 2 minutes, say so.

## Report

200 words: the printed lines, the counts per family, differences, the time of the new test, the gates, the commit ids.
