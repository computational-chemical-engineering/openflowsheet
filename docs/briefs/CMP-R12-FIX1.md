# CMP-R12-FIX1: the findings of the review

Agent: `sonnet-implementer`, worktree `.claude/worktrees/cmp12`, branch `wp/CMP-R12`, from 162f88a8b. Do not spawn sub-agents. Context: 150k planned, 200k hard stop.

**Specification:** `docs/reviews/CMP-R12-review.md`, section "Findings": S1 to S5 and N1 to N5, each as written there. Section 6 has the mutants.

1. **Tests only for S1, S2, S3, N1.** No rule, limit, tool record, `ours.json` or class changes. If a test needs a hook in `scripts/cmp_r12_comparison.py`, add the smallest one; `--check` must give `comparison.json` with the same bytes.
   *Acceptance:* each of the mutants 5, 6, 7, 11, 12 and 13, applied by hand to a scratch copy, makes at least one test fail. Give the table mutant, test, result in `docs/CMP_R12_DECISIONS.md`.
2. **Texts for S4, N2, N3, N5;** the registration keeps its text, and N3's correction of its line 192 and N2's of its line 70 go in one line each at the end of section 15.
3. **S5:** TH-C1's census row, then regenerate `docs/roadmap/1.0-census.md` with its own script. No count moves.
4. **Manifest last:** taken again at the head of the code commits by the script or the way of 7f525e7a1, with A1 to A4 named (N4). `status: tested`; never `reviewed`.

Checks: `tests/test_cmp_r12.py`, `tests/test_case_census.py`, `tests/test_generator_checks.py`, the tests that read the manifest, `python scripts/cmp_r12_comparison.py --check`, `ruff check .`, `ruff format --check .`. Through `~/.cache/line07/light.sh`, at most 2 cores. Paths staged by name. Do not push.

Report: at most 150 words. Commits, the mutant table in one line, tests with counts, what is not done.
