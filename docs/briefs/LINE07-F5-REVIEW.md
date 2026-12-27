# LINE07-F5-REVIEW: independent review of F5's last part (`wp/F5-W3`)

Design lane, `reviewer`. The package's one reviewer pass before its merge (the slice and X08 parts of F5 were reviewed
earlier: `docs/reviews/F5-slice-review.md`, `docs/reviews/X08-review.md`; do not repeat them). **Do not spawn sub-agents
yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md`. You read and test; you change no code.

**Object:** branch `wp/F5-W3`, worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f5w3`, `git diff
9dd7cbc5..69df42bc` (15 commits; about 590 added lines under `src/`): F5-W3 (E-F5-2 forced on the corpus, test-only),
F5-W5 (D6 `confined_exclusive` in the solver), F5-W5b (the verifier's own reading, warm and converged slots), F5-WO6
(manifest). Record: `docs/F5_DECISIONS.md` sections F5-W3 (:1981), F5-W5 (:2032), F5-W5b (:2097).

**Authority:** ADR 0064 (`docs/adr/0064-F5-phase-equilibrium.md`) D1, D2, D4, D6, D7, Risk 1, Amendment 5 (64-l to 64-n);
Q4.R8, Q4.A10, Q5.R3 to R5 in `docs/roadmap/foundation-rulings.md` (grep them).

**Established, do not repeat:** the orchestrator ran the complete `tests/f5 f6 w3 x08` at 1e44280c: 1902 passed, 0
failed, F0 PASS; codehealth debt over the touched files 208.60 -> 194.00.

**Questions, in this order. Rule on each: accept, must-fix (what, where, the test that shows it), or question for the
user.**
1. **E-F5-2 (ADR 0064 Risk 1).** 75 of 82 points identical; the 7 others are heater restarts after `phase_disappeared`
   where T05b opens LIQUID and the provider's TP flash reports TWO_PHASE. Risk 1's default keeps the dispatch. May F5
   merge and be accepted with E-F5-2 recorded as `fail` and the seven as strict xfails? What must the ADR say?
2. **DECISION F5-W5b-1:** `FLUID(<c>)` slots on `single` faces are now judged where they were `unsupported`. Can a
   registered method reach this code? Can it turn an `unsupported` into a wrong `pass`?
3. **DECISION F5-W5b-3:** under a declaration the search also tests the confined model. The engineer found the hole it
   closes ({FLUID} at (0.1, 0.9), T_d - 5 K passed). Look for a second one: a state that D6 or the stability test
   should fail and the declaring verifier passes. This is the most valuable part of the review.
4. **Independence (D7).** `verify/confined_exclusive.py` against `phase/exclusion.py`: independent derivations, or one
   error twice? Ties by definition order, trace amounts, an unknown name, two declared components.
5. **DECISIONs F5-W5b-4 and -5** (dropped warm slots; a converged forbidden slot refused `construct_unavailable`), and
   F5-W5-3 (a water-led feed without an opening candidate): right as refusals until X21 decides? No path without a
   declaration may change.
6. **Open point (a):** without a declaration the C > 1 search tests no inactive confined model for a `local` claim.
   Acceptable as a stated limitation, given no registered method has one?
7. **The manifest** (`evidence/F5/1e44280c*/manifest.json`): does each check say what its source says? Are E-F5-3 and
   E-F5-5's moves to 0.8 recorded decisions (`docs/reviews/X08-review.md` section 6)?
8. Tests that would pass with the feature broken; needless complexity in the 221-line change of `verify/phase_check.py`.

**How to test:** small probes on the fixtures of `tests/f5/x08_methods.py`, scripts and temporary files only in
`~/.cache/line07/f5review/`, `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`,
`OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`, one core. No wide suite. Budget 150k context.

**Deliverable:** `docs/reviews/F5-review.md` in the worktree, committed there (named path; trailers `Co-Authored-By:
Claude Opus 5.6 <noreply@anthropic.com>` and `Claude-Session:
https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`; if the pre-commit ledger check fails only on "merge without
ledger row: 6378b1d0", the branch's ledger predates that row: use `--no-verify` and say so). Verdict first (merge yes, yes
after must-fixes, or no), then findings by severity with `file:line` and evidence, then the rulings on 1 to 8, then what
the review did not establish. Not a sign-off: never set `reviewed`.

**Report (at most 250 words):** verdict; must-fixes; rulings in one line each; the ADR text owed for the acceptance card.
