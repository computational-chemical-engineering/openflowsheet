# LINE07-POL-fix: the POL reviewer's fix round (opus-engineer)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md`. Worktree
`.claude/worktrees/pol`, branch `wp/POL`, head 1f474f62. Read first `docs/reviews/POL-review.md` there (the findings
are the task), then `docs/POL_DECISIONS.md` by `grep -n`; ADR 0080 D4 (lines 107-224) by `sed -n`. Budget **about
120k context**. Never run a bare `git stash`. Do not push. Report 200-300 words.

## Task

1. **Must-fix 1** (`f0_diff.py:459`): a moved v1 structure digest (ids, row accumulation: discrete, D4.2(e)) is
   INVESTIGATE, never explained into RE-PIN by an edited `src/` file.
2. **Must-fix 2** (`f0_diff.py:559, 600-607`): no global `m9_explained`; a run's M6 key-trail move is explained only
   through that run's own M2 implementation term (else STOP, POL-1-4).
3. **Must-fix 3** (`corpus_identity.py:1102-1158`): `--record` refuses unless the report's commit is HEAD, the tree is
   clean, the test seam is off, and the re-measured rows equal the report's moved rows (moved values and hashes
   bitwise); it then appends the `repins` entry.
4. **Should-fixes** as the review states them: a sign-only zero change inside a moved M4 row is a STOP; the set of
   `phase_branch` leaves compared; the state-hash count per artifact; make Amendment 1's commit revert alone again
   (its tests in their own file or section, shown by a scratch revert that applies cleanly and leaves the rest
   passing); the anchor labels per the ruling below.
5. **POL-1-2's base (should-fix, DECISION for you, default given):** the "edited" set is the diff from a base the
   report records: default the merge base with `main` (the last F0 PASS on main), overridable by `--base COMMIT`;
   never the registry's 2025 commit. With that base, the "no `src/` file edited" STOP can fire (test it).
6. **The reviewer's ruling on S11.A59 (binding):** TH-C1 is NO ANCHOR (A59's 1e-7 is on the efficiency, not on P.W,
   B.Q, T.W); TH-R1's `P.W` is not anchored (A61 registers flows and T only). Refresh `anchors.json` and the NO ANCHOR
   list.
7. Tests for each must-fix that fail on 1f474f62's code and pass after (show both), including `judge_m2`, the trail
   rule and a realistic edited set (the review's Q5).

## Acceptance (judged on this alone)

Each must-fix closed with a test shown failing before and passing after; the should-fixes closed; `--diff` on the
unmodified tree PASS 0 moved; `f0_anchors.py --check` PASS; F0 `--check` PASS; `tests/test_f0_corpus_identity.py`,
`tests/test_f0_diff.py`, the surface suites green; ruff and mypy clean on touched files; the Amendment 1 revert shown.
