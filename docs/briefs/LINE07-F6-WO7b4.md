# LINE07-F6-WO7b4: the verifier reads `controller_regime`; the heater start under a signal (F6-WO7b plan steps 5, 7)

Build lane, `opus-engineer` (certificate; the F6 reviewer reads it). **Do not spawn sub-agents yourself.** Rules:
`/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read first: Pre-1.0 policy, Code health, Before any push,
Host runs). Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f6wo7`, branch `wp/F6-WO7`, continue from its
head af4d214a (F6-WO7b3). No push. **Never use `git stash`.** Commit named paths only, trailers `Co-Authored-By: Claude
Opus 5.6 <noreply@anthropic.com>` and `Claude-Session: https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`. Log
choices as `DECISION F6-WO7b-n` (next free n, from 11) in `docs/F6_DECISIONS.md`, new section "F6-WO7b4". Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts` (without `.` the probe modules are
skipped), `OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`. xdist is not installed; at most 3 processes.

**Hard budget 130k context.** Read `docs/F6_DECISIONS.md` lines 4596-4657 only (F6-WO7b2: what is built, DECISIONs -8
and -9, finding Q-F6-WO7b-E, numbers, "Next"); code by function with `sed -n`/`grep -n`; no log whole. Checkpoints, each
a commit: (i) verifier, (ii) heater start, (iii) gates. Wide suites once at the end through one script (log file, one
summary line; it must not delete pytest's temp directory or its parent). At 110k commit what is complete, update "Next
(resume here)", end.

**Authority:** ADR 0065 D10's `std.pid` paragraph (`docs/adr/0065-F6-unit-model-framework.md`, "**Steady controller
`std.pid`**"); Q5.R9 in `docs/roadmap/foundation-rulings.md` (grep it; its rule only). A scientific ambiguity: STOP and
report.

**Facts established (4fbad62e, F6-WO7b2).** The contract takes the regime: sp reachable, one attempt `tracking`, T =
515.15 K = sp, Q = 14.167154 MW, all checks pass; sp 530 K with out_max 14.1 MW: [tracking, saturated_high], cause
`controller_regime_changed(P-1)`, out = 1.41e7 W, T = 513.658 K, CONVERGED, and the verifier fails `residual.P-1.pid`
alone (16.34 K = e), since it still evaluates the tracking row. The solver's regime logic is `units_v2/controller.py`
(`closes`, `transition`, `notice`), the row swap `application/v2_controllers.py` (`RegimeRow`, id `<pid>.<regime>`).
Verifier side: `verify/v2_certificate.py` `compiled_checks` (:634), `_claimed` in `application/v2_compiled_run.py`
(:1530); the notice pattern is `_reaction_notices` there. FINDING F6-WO7s-F1 (`docs/F6_DECISIONS.md` :4423): a heater
whose T specification is replaced by a signal-driven target starts in duty mode and stays on the liquid root;
`_heater_start` keys the T-mode seed on a derived specification. The F6-WO7b2 tests start the duty at 8 MW to avoid it.

**Task.**
1. Step 5. The claimed `controller_regime` of the certificate chooses the row the verifier evaluates (`<pid>.pid` or
   `<pid>.<regime>`), and a check `phase_admissibility.<pid>.controller_regime` judges the claim at x by Q5.R9's
   normal-cone condition, at the tolerances of DECISION F6-WO7b-1. **The verifier writes its own condition** in the new
   `verify/v2_controller.py` from Q5.R9; it does not call `units_v2/controller.py` (an error there must not be
   certified). A regime outside the three names, or one missing for a pid, fails. Notice `controller_saturated` on a
   saturated run.
2. Step 7. The T-mode seed also applies when the specification is sunk by a signal of a loop whose probe is that
   heater's outlet T (the start value is `sp`): the smallest change, inert for every existing case. If the declared
   duty start of DECISION F6-WO7b-8 conflicts with it, choose, log it. Do not change `settle` or the contract's re-check
   of rows (Q-F6-WO7b-E is the reviewer's).

**Acceptance (judged on this alone):**
1. The run with sp out of reach is `VERIFIED` with claimed regime `saturated_high`, out = out_max (quote), notice
   `controller_saturated`; the reachable one stays `VERIFIED`, `tracking`.
2. Mutation controls that bite, each its own test: the claimed regime altered in the certificate (tracking <->
   saturated_high, saturated_low) fails; a saturated claim with the wrong sign of e fails; `controller.closes` patched to
   accept everything does not make the verifier accept a wrong regime.
3. F6-WO7s-F1's case (declared duty 0 W, no 8 MW start) is `VERIFIED` at T = sp (quote T and `residual.C1#xform`), and
   the F6-WO7b2 tests no longer need the 8 MW start; or a logged reason why a design ruling is needed (STOP on this
   item alone).
4. Replay: a pid run's certificate and state round-trip and replay equal, regime included.
5. F0 (`python scripts/corpus_identity.py --check`) PASS, no existing case moved (a moved case is a STOP); complete
   `tests/f6`, `tests/w3`, `tests/f5`, `tests/x08`, the surface suites (`tests/test_t07_*.py tests/test_t08_w2_*.py
   tests/test_m07a_surface_chain.py`), `tests/test_msg_*.py`, `tests/test_package_imports.py`,
   `tests/test_f1_builtin_identity.py`, `scripts/msg_catalogue.py check`, `scripts/registry_builtin.py --check`,
   `scripts/doc_pages.py --check`, `scripts/coverage_matrix.py --check`, mypy on touched modules, whole-tree `ruff check .`
   and `ruff format --check .`. **Name every failing test id**, also one you believe is inherited. A `COMPILER_MODULES`
   edit needs the PERF count proof against 4fbad62e and one re-pin; avoid one if you can. Pins re-pinned with cause.
6. Codehealth `/home/eajfpeters/Code/OpenFlowsheet/.venv-codehealth/bin/codehealth diff --base af4d214a --head HEAD`:
   `verify/v2_controller.py` at health >= 9.0; `v2_certificate.py`, `v2_compiled_run.py`, `v2_controllers.py` do not rise
   without a logged reason. Quote the lines.

**Report (200-300 words):** head SHA; items 1-6 with numbers; pins moved (old -> new, cause); test counts and failing
ids; DECISIONs; "Next (resume here)" for row F6-WO7b (step 6, the Sheet-harness Q5.A11 cases at C = 3; step 8, dormant
pv).
