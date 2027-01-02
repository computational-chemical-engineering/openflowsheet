# X27-REVIEW3: the external unit in a flowsheet, WO5a and WO5b (`reviewer`, one pass)

Worktree `.claude/worktrees/x27w5`, branch `wp/X27-WO5`. You change no code; you write `docs/reviews/X27-review3.md` and commit it. Do not spawn sub-agents. Do not push. Context 200k planned, 250k hard stop.

**Diff:** WO5a is `git diff wp/X27-WO4...96ebee646`; WO5b is `git diff 365ca4280..7fc822fea`. What came in between is wp/X28F, reviewed already (`docs/reviews/X28F-review.md`): not yours, except where the two meet in `v2_compiled_run.py` and `v2_certificate.py` (merge 4a1c2522c).
**Against:** `docs/design/X27-external-models.md` 3, 4.1, 5, 6, 9, 12, 13; `docs/reviews/X27-review2.md` (rulings, section 6). **The builders' statements:** `docs/X27_DECISIONS.md`, sections X27-WO5a and X27-WO5b. Ask of each statement that you use: is it what the code does? Say how many you checked, of about how many.

## Questions, in this order

1. **Can a wrong result end `VERIFIED`** through the opening rule, the closing rule, reactivation, or an absent product? Look for a counterexample by runs of your own, with a closed form or a hand balance. The trace fault of X28F (a reacting trace in a recycle with a purge of 1/1000 or less) is known; does an external unit make it larger, or does the projection keep it out?
2. **Does anything move for a flowsheet without an external unit?** The change of `v2_repropagation.py`, `reactivation.py` and `binding.py` is the place to look.
3. **The process:** children, budget and time limit over all starts, the closing solve and the verifier; the new pipe for the error output (a thread per child?): can a run hang, leave a child behind, or lose the first error line? Windows and macOS by reading.
4. Choices X27-WO5-n and X27-WO5b-1 to -7: right, wrong, or to be told to the user in the result (the closing solve gives no notice).
5. The repair of `target_state_sha256` (WO5b-7): is the digest the one that the state's artifact has?
6. Which tests would pass with a wrong program? Five mutants of your own are enough.

## Rulings that are asked

(a) **G2:** at most 8 iterations; the note does not say from which start. At purge 0.005 the counts are 8, 10, 13, 11, 6, 5, 5 for starts of 1, 2, 3, 5, 10, 20, 50 passes; all 21 runs are `VERIFIED`. Was the limit meant for a given start (look at what the prototype measured)? Rule met, missed or to be restated, with the reason. A limit is not widened because it was missed.
(b) **`row_tolerance_raised`** comes with every external unit: keep, change as WO5a proposes, or drop.
(c) **F9 and G21:** 3 of 3 now pass by X28F's last start. Closed, or what is still open? X28F's note 4.1 proposes `last_start=True` from the first start for external units: needed or not?
(d) A stored state with flow whose feed is then set to 0 ends `BOUND_BLOCKED`: a limitation to write down, or must it be repaired before WO6?
(e) What must WO6 (record, replay, stream table, notices) take over from this?

**Style of the findings:** must fix, should fix, note; each with `file:line`, a run or a proof, and the correction. Mark [M] measured, [R] by reading, [E] the builder's evidence.

**Runs:** root `.venv/bin` first on PATH, `PYTHONPATH=src`, `~/.cache/line07/light.sh`, at most 3 cores, files below `~/.cache/line07/pt/`. No program that can write without end. Stop only processes that you started. No absolute local path in the review.

**Report:** at most 200 words: the verdict, must fix, the five rulings in one line each, what you did not check.
