# LINE07-F5-W5b: the verifier reads `confined_exclusive`; warm-start and Newton slots guarded (E-F5-8, verifier half)

Build lane, `opus-engineer` (certificate and phase logic; the F5 reviewer reads it). **Do not spawn sub-agents
yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read first: Pre-1.0 policy, Code health,
Before any push, Host runs). Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f5w3`, branch `wp/F5-W3`,
continue from its head 2b63a50c (F5-W5, judged PASS). No push. **Never use `git stash`.** Commit named paths only,
trailers `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>` and `Claude-Session:
https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`. Log choices as `DECISION F5-W5b-n` in `docs/F5_DECISIONS.md`
(new section "F5-W5b"). Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`,
`OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`; no xdist above `-n 3`.

**Hard budget 130k context.** Read by function with `sed -n`/`grep -n`, never whole files; never `cat` a log. Checkpoints,
each a commit: (i) verifier, (ii) solver guard, (iii) gates. Run the wide suites once at the end through one script (log
file, one summary line; it must not delete pytest's temp directory or its parent). At 110k commit what is complete, write
"Next (resume here)" in the F5-W5b section, end.

**Authority:** ADR 0064 D6 (`docs/adr/0064-F5-phase-equilibrium.md` lines 81-88) and D7 (lines 90-99: the verifier is
independent, **no import of `phase/`**); DECISIONs F5-W5-1 to -3 (`docs/F5_DECISIONS.md`, section "F5-W5"). A
scientific ambiguity these do not settle: STOP and report. Where they are silent, take the reading that changes no
existing byte, log it, carry on.

**Facts established (2b63a50c).** The declaration is a face attribute `confined_exclusive` (component names) beside
`supports`. The solver reads it through `src/openflowsheet/phase/exclusion.py` (`declared`, `unconfined`, `omits`,
`excluded`, `limitation`) in `trials.py`, `stability.py` and `multiphase.py` `_opening` (:1383). Nothing under `verify/`
reads it: `verify/tpd_search.py` `_jobs` (:389) still runs `near_pure[<k>]` on the unconfined models and `_judge` (:681)
retains an end rich in k as a witness, so the certificate of a declaring method fails a point the solver passes.
`phase_check.py`: `_stability_many` (:1015), `_closed_pass` (:1080), the scalar `_stability` (:1205, refuses any claim
but `exact` at C = 1), `_claimed` and `audit_checks` (:1256, :1286). In the solver, `_tp_start` (`multiphase.py` :1603)
takes warm slots as they are, and a Newton iterate may move an unconfined slot to a composition led by k. Fixture:
`tests/f5/x08_methods.py` (Q4.A10) and `tests/f5/test_confined_exclusive.py`. No registered method declares it.

**Task.**
1. Verifier, its own implementation (a small module under `verify/`; it re-derives D6 from the ADR and does not import
   or copy `phase/exclusion.py`): the omitted `near_pure[<k>]` job, the excluded ends (a non-trivial end on an unconfined
   model whose largest mole fraction is k, ties by definition order, is no witness, and stays in the record), in the
   point check and in the audit's search and scan rows. Under a declaration an `exact` claim is a fail (D6: "every pass is
   then at most `local`"), and a `local` pass states the limitation `confined_exclusion(<k>)`. At C = 1 judge what D6 says
   of the scalar test and log it. A claimed active unconfined phase led by a declared component fails the row: D6 lets
   none be opened.
2. Solver guard: a warm slot D6 forbids is dropped before the start (none left: the ordinary opening); a converged set
   that holds such an active slot is not returned as a result: it ends with a typed refusal, never a pass. Take the
   existing code of F5-W5-3 if it fits, and log the choice. No path without a declaration changes.

**Acceptance (judged on this alone):**
1. End to end on Q4.A10's declaring fixture: the state F5-W5 passes as `local` (pure water, 380 K, 1e5 Pa) and the
   Q4.A10 pair at T_d -/+ 0.01 K pass the verifier's stability row, with the limitation in the row (quote). On the
   default face the same first state still fails, witness tm -0.24934667125269883.
2. Mutation controls that bite: the verifier's omission or exclusion removed fails the declaring state; a declaring face
   with a real witness NOT led by water still fails the row; an `exact` claim and an active water-led FLUID slot each fail.
3. A water-led warm slot is dropped and the result equals the cold one (quote the signature); a converged forbidden slot
   ends typed. One test each.
4. An independence test: nothing under `verify/` imports `openflowsheet.phase` for this (extend the existing import test
   if there is one).
5. F0 (`python scripts/corpus_identity.py --check`) PASS, no existing case moved (a moved case is a STOP); all of
   `tests/f5`, `tests/x08`, `tests/w3`, `tests/f6`, the surface suites (`tests/test_t07_*.py tests/test_t08_w2_*.py
   tests/test_m07a_surface_chain.py`), `tests/test_msg_*.py`, `tests/test_package_imports.py`, `scripts/msg_catalogue.py
   check`, `scripts/registry_builtin.py --check`, `scripts/doc_pages.py --check`, `scripts/coverage_matrix.py --check`,
   mypy on touched modules, whole-tree `ruff check .` and `ruff format --check .`. **Name every failing test id**, also one
   you believe is inherited, and show that it fails at 2b63a50c too. Pins re-pinned once with their cause.
6. Codehealth `/home/eajfpeters/Code/OpenFlowsheet/.venv-codehealth/bin/codehealth diff --base 2b63a50c --head HEAD`:
   new files at health >= 9.0; no touched file's debt rises without a logged reason. Quote the summary line.

**Report (200-300 words):** head SHA; items 1-6 with numbers; pins moved (old -> new, cause); test counts and failing
ids; DECISIONs; what is left for F5-WO6 and the reviewer.
