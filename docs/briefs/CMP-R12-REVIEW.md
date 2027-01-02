# CMP-R12-REVIEW: the one review of the package, with the verdict on its comparisons

Agent: `reviewer`, worktree `.claude/worktrees/cmp12`, branch `wp/CMP-R12`, from 7f525e7a1. Do not spawn sub-agents. Context: 150k planned, 250k hard stop. You change no code, record or registration; you write one file, `docs/reviews/CMP-R12-review.md` (at most 120 lines), and commit it. No push.

**Object.** `evidence/CMP-R12/` (tool records, `ours.json`, `comparison.json`, manifest), `scripts/cmp_r12_comparison.py`, `scripts/cmp_r12_ours.py`, `tests/test_cmp_r12.py`, `benchmarks/cmp/`, the census entries.
**Judged by** `docs/derivations/CMP-R12-registration.md` with section 15 (Amendment 1), and for the count `docs/roadmap/1.0-census-ruling.md` with its Amendment 1. Log: `docs/CMP_R12_DECISIONS.md`.

## Questions

1. **Order.** The classifier was committed (1d97aec07) before our values (ffb8dcda0), and its script then grew by 160 lines. Does any later line change a rule, a limit, a quantity or a class? Amendment 1 was written after the tool-only run: does it use anything that a comparison could have told? The engineer read two tool records and the expectations before the classifier's commit: does that matter here?
2. **Recompute.** From the records and the registered expectations only, with your own few lines and without the classifier: the class and the largest difference of all 8 pairs and 9 controls.
3. **Independence.** For each pair, what does the agreement show and what can it not show (shared property constants, our inputs given to the tool, ideal gas data)? Is a pair counted that is a copy of ourselves?
4. **W_pump of TESPy:** 9.6e-6 W off where the registration foretold 1e-8 W. Find the cause if it takes less than half an hour; else say whether it can touch a class.
5. **FB-04's route:** the certified one of `tests/f6/test_fb04_verified.py` in the place of the one that WO1 named. Same flowsheet, same state?
6. **Would it catch a fault?** Six to ten mutants of the classifier and of the records (a swapped sign, a wrong unit, a quantity dropped, a control not judged, a stale record). Which survive?
7. **Census.** Are the 8 comparisons, the 5 families and the "2 of 5 on real components" right by the definitions? Should TH-C1 be `independent` (finding F5)?
8. Does any text claim more than the evidence (numerical agreement is not validation)?

## Output

Per pair one of: met, not met, insufficient evidence. Then findings as must fix, should fix, note, each with `file:line` and the evidence. Say what you did not check, and how many of about how many statements you checked. 'Not found' is not 'absent': say what you searched. A statement about a source must be what that source says.

Runs: `~/.cache/line07/light.sh`, at most 2 cores. Report in chat: at most 200 words.
