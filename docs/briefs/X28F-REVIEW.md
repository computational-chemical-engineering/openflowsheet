# X28F-REVIEW: the one review of the solver repairs

Agent: `reviewer`, worktree `.claude/worktrees/x28f`, branch `wp/X28F` (main is in). Do not spawn sub-agents. Context: 200k planned, 250k hard stop. You change no code. You write `docs/reviews/X28F-review.md` (at most 130 lines) and commit it; no push.

**Why it matters.** This changes the Newton core and the phase controller. The user signed card `ofs-09-solver-core`; its conditions for the merge: an independent review that also covers Revision 3; all runs that converge today compared on the real code, 0 moved; the 3 reactant cases and 400 random steps solved; the 3 heat duties just above the boiling point give a result (the third, 35554.6645 W, converged before too); a public known limitation on trace flows in recycles with very little purge, naming 0.8.0.

**Object:** `git diff main...HEAD -- src tests docs CHANGELOG.md docs-site`. F3, WO1 (F4, F5), WO2, WO2b, WO3, WO4.
**Judged by:** `docs/design/X28F-bound.md` Revision 3; K03 5.3 (f) and (g); ADR 0065 Amendment 15; `docs/derivations/X28F-check.md` (two checks of the derivation, both before Revision 3); log `docs/X28F_DECISIONS.md`.

## Questions

1. **Revision 3, which nobody has checked:** every state after a refused one is judged too; the sign limit tm < -1e-12. Is the rule right, does it end, can it accept a wrong state that Revision 2 refused, or refuse for ever a right one? Hunt for a counterexample with the built core, not with the prototype.
2. **Is the code the rule?** `numerics/newton.py`, `numerics/released_set.py`, `v2_repropagation.py`, `_first_solve`, `phase_routing`, `within`, `_phase_report`.
3. **Nothing moves:** by reading, can any run that converges today reach new code? Name each gate. Then repeat a sample of the ledger that you choose (20 files at most), not the whole.
4. **Can a wrong result end `VERIFIED`** by the new starts, where 0.8.0 gave none? Try at least 200 cases of your own make, other forms than the engineer's.
5. **Is the limitation true and complete for a user?** The numbers against the check; the advice "solve again with the result as the recycle's hint" (the engineer measured 37 of 37): does it hold for your cases, and could it give false trust? The changelog and the limitations page, read as a chemical engineer who has not seen this repository.
6. Six to ten mutants of your own: which survive?
7. Which tests pin the implementation and not the behaviour?

**Output:** merge, merge after named repairs, or not; findings as must fix, should fix, note, with `file:line` and evidence; for each must fix a correction exact enough to build. Each condition of the card, with your word on it: met, not met, not checked. Say how many of about how many statements you checked, and what you did not. 'Not found' is not 'absent'.

Runs: `~/.cache/line07/light.sh`, at most 3 cores, `PYTHONPATH=src`, root `.venv/bin` first on PATH, test folders below `~/.cache/line07/pt/`. Stop only processes that you started, by id. Report in chat: at most 250 words.
