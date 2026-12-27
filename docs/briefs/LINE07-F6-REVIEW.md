# LINE07-F6-REVIEW: independent review of F6's second half (`wp/F6-WO7`)

Design lane, `reviewer`. The package's one pass before its merge. Already reviewed, do not repeat: the slice (`docs/reviews/F6F8-slice-review.md`),
F6-WO6 (`F6WO6-review.md`), F6GAP (`F6GAP-review.md`), X10G. **Do not spawn sub-agents yourself.** Rules:
`/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md`. You read and probe; you change no code.

**Object:** commit 4b87cf7c, detached worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f6rev` (branch `wp/F6-REVIEW`);
`git diff 6f732a43..4b87cf7c -- src` (54 files, about 4500 added lines): expressions (F6-WO3, -3b), signals and `std.pid` (F6-WO7s, -7b), energy
connections (F6-WO7c), `heat_direction` and heat curves (F6-WO7d), the verifier's probes (F6-WO7e), templates (F6-WO8, F6-MM), the structural rank
(F6-WO8c). Record: `docs/F6_DECISIONS.md`, by section.

**Authority:** ADR 0065 by section (D2, D4, D10 to D13, D16, exit tests E-F6-1 to -22); `docs/derivations/L07-SPEC1-rulings.md` in the main checkout (S1 energy
sign; §3 freeze; §6 expressions); Q5.R9, Q5.R10, Q5.A11, Q5.A12 in `docs/roadmap/foundation-rulings.md`.

**Status of the tests:** the engineers' last wide run 5990 passed, 0 failed, F0 PASS (efea1d82); the orchestrator's complete run at 4b87cf7c is running.
Do not run a wide suite. E-F6-15 is a recorded miss (iteration slope 1.383 against 1.3; N = 100 stagnates): not yours to re-measure.

**Questions, in this order. Rule on each: accept, must-fix (what, where, the probe that shows it), or question for the user.**
1. **Can a wrong answer be `VERIFIED`?** The most valuable part. Plant faults in the compiler for signals, energy connections, controllers and templates,
   alone and combined (a controller in a template that manipulates a heat connection). In particular DECISION F6-WO7e-3: the remainder r/J of a derived
   probe comes from the fresh compile; |r| is bounded, r/J is not, so a compiler fault that scales an X-form row down could hide an error in T. Is that
   reachable, does `specification_check` have the same hole, and what is the smallest bound that closes both?
2. **The verifier's independence:** `verify/v2_energy.py`, `v2_heat.py`, `v2_signal.py`, `v2_controller.py`: what does each still take from the run or the
   compiler (flattened document, `heat_ports` intervals, regimes)? Who checks the flattening itself?
3. **Controllers:** regime transitions, anti-windup at steady state, a near-threshold case, two loops that interact, a loop whose sink is a specification
   of a dormant stream. Q-F6-WO7b-E; DECISIONs F6-WO7b-10 to -15.
4. **Zero flow and dormancy** through signals, energy connections and templates. FINDING F6-WO7s-F2 (a dormant probe without a controller ends
   LINEAR_SOLVE_FAILED) and F6-WO7e-F1 (vapour-fraction probe at beta = 1; an untyped `LinAlgError`): 0.7 must-fix, or 0.8 with a stated limit?
5. **Templates and identity:** ids, `model_version`, replay. A bundle embeds no template, so a replay elsewhere is `inspected`: acceptable for 0.7?
   DECISIONs F6-WO8-1 to -4. Is slot 7 ready to be registered as D13 (FR.3)?
6. **Expressions:** kind rules, constants with units, `expression_kind_mismatch` (F6-WO3b-2); no silent admission of a use.
7. **`numerics/transversal.py`:** correctness and the polynomial bound; the guard's semantics unchanged.
8. The other DECISIONs: F6-WO7c-2, -3; F6-WO7d-1, -2, -6, -7, -8 (a registered assertion's test was edited); two failing runs near T = 535.156 K. List only
   what you do not accept.
9. Which exits of E-F6-1 to -22 does the evidence meet now (F6-WO9a builds -1, -19 and TH-R1 in parallel); what must the manifest state as a limitation?
10. Tests that would pass with the feature broken; needless complexity. **ADR text owed** for one amendment of ADR 0065: known items are D2 `from_port`,
    `coverage.feed` optional, D10's `signal.<c>` sentence (in section F6-WO7e), D19 (L07-SPEC1 §3.5), F6-WO8-1 to -4. Complete the list, with the text.

**How to test:** small probes, scripts and temporary files only in `~/.cache/line07/f6review/`,
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`, `OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
OPENBLAS_NUM_THREADS=1`, one core. Budget 220k context.

**Deliverable:** `docs/reviews/F6-review.md` in the worktree, committed on `wp/F6-REVIEW` (named path; trailers `Co-Authored-By: Claude Opus 5.6
<noreply@anthropic.com>` and `Claude-Session: https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`). Verdict first (merge yes, yes after
must-fixes, no), findings by severity with `file:line` and evidence, rulings 1 to 10, the ADR text owed, what the review did not
establish. Not a sign-off: never set `reviewed`.

**Report (at most 300 words):** verdict; must-fixes; rulings in one line each; ADR text owed.
