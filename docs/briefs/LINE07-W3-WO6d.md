# LINE07-W3-WO6d: the Seider VCM case test, part 2 (A13 against Table 2.7, A17's negative control, the real-run grade)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules:
`/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read it first). Worktree
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3`, branch `wp/W3`, head **0ceed5e8**. Environment, parallelism,
`run.sh`, trailers exactly as `/home/eajfpeters/Code/OpenFlowsheet/docs/briefs/LINE07-W3-WO3b.md` paragraph 1 (read that
paragraph only). No push. **Never use `git stash`.** Budget **120k context, strictly** (W3-WO6c ran to 175k): at 90k
commit what is complete, write where you stopped under `## W3-WO6d` in `docs/W3_DECISIONS.md`, end. Do not read solve
traces, whole source files or whole logs (`grep -n`, `sed -n` ranges only).

**The task.** Registration `docs/derivations/W3-seider-vcm-registration.md` §14 row 6, part 2 of 2. Read §6 (lines
251-282, the (b) rows and why 3.0 K), §7's A13 and A17 rows and the paragraph under the table (lines 283-311), §8's
outcomes, §9's ledger row (313-336). Read `docs/W3_DECISIONS.md` `## W3-WO6c` for part 1's structure and its DECISIONs
W3-WO6c-1 to -4 (follow them; do not reopen them). Extend `tests/w3/test_seider_vcm.py` and `scripts/w3/vcm_grade.py`:
1. **VCM.A13**: every Table 2.7 cell (`reference.json` `book`; 160 cells: T computed 3.0 K, T specified exact, P, vf,
   molar totals, component flows, mass) against §6 (b)'s tolerances (`tolerances_b`) on part 1's run, in lbmol/h and
   lb/h exactly as the registration converts them. A cell outside its tolerance is a `b_mismatch` row in §9's form, not
   a test failure: the test asserts the grader's list equals what it measures, prints every row, and asserts the
   (b) prediction `predicted_b` (all 16 streams inside; largest T15 2.355 K, T12 1.028 K, vf13 0.0195, mass 90.9 lb/h)
   as a regression expectation with each number quoted. If the run disagrees with `predicted_b`, that is a FINDING
   with the cells, not a reason to change a tolerance.
2. **VCM.A17**: the same change set with F-100's X = 0.5 (one `set`, built from `scripts/w3/vcm_case.py`, not a hand
   copy), solved on the same public route in a second module-scoped fixture; the grader must give **failed** with A1
   listed (§6: recycle 201.6 instead of 134.4 mol/s), never verified or mismatch. Quote the A1 miss.
3. **The real-run grade**: with A13 in, the grader's only missing input is A18 (W3-WO7). Give A18 as an explicit input
   `not_yet_built(W3-WO7)` and keep W3-WO6c-1's rule (an incomplete grade raises). The test asserts the (a) half
   clean, A13's rows, and that the grade completes to the outcome §8 implies once A18 is supplied as `identical`
   (a test double for A18 only, named as such). §9's ledger row is produced by the grader for W3-WO7 to write; this
   WO writes no ledger file.

**Facts.** Part 1's run at 0ceed5e8: CONVERGED VERIFIED, 1 attempt, 2 iterations, module 28 s (solve fixture 28.3 s);
(a) worst values in `docs/LINE07_DECISIONS.md` "W3-WO6c judged PASS". The second solve (A17) may fail to converge
or converge to the wrong recycle; either grades `failed`, which is the pass condition. If the negative control is
`refused` instead (a typed refusal), that is a FINDING (the harness cannot say no on this case): log it and STOP.

**Acceptance (judged on this alone):** A13 with its measured worst cell per quantity class against tolerance; A17
graded `failed` with A1's miss quoted; the grader's completed outcome with A18 doubled; the module's wall time; suites
at 0ceed5e8's counts plus the new tests (f5 689/1s/13x; f6+w3+f1 1070/2x; x09+x08 160; surface 2555/28s); F0 PASS 9/9;
`COMPILER_SHA256_PIN` unchanged at 4c026e7a; `registry_builtin`, `coverage_matrix`, `doc_pages` `--check` clean;
whole-tree `ruff check .` and `ruff format --check .`; codehealth against 0ceed5e8. Commit named paths only;
DECISIONs in `docs/W3_DECISIONS.md` under `## W3-WO6d`.

**Report (200-300 words):** head and commits; A13 (worst per class, any `b_mismatch` rows); A17's outcome and A1 miss;
the completed grade; wall time; test counts; codehealth; findings; what W3-WO7 needs.
