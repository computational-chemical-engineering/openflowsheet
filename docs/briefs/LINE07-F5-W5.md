# LINE07-F5-W5: D6 `confined_exclusive` both ways (E-F5-8) and E-F5-9 in full (O-2, O-8)

Build lane, `opus-engineer` (phase logic: trial set and witness admission; the F5 reviewer reads it). **Do not spawn
sub-agents yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read first: Pre-1.0 policy,
Code health, Before any push). Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f5w3`, branch
`wp/F5-W3`, continue from its head b178b735 (F5-W3, judged PASS). No push. **Never use `git stash`.** Commit named
paths only, trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and `Claude-Session:
https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Log choices as `DECISION F5-W5-n` in `docs/F5_DECISIONS.md`.
Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`,
`OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`; no xdist above `-n 3`.

**Hard budget 130k context** (the last three engineers ran 150k-320k by reading wide). Read by section with `sed -n` and
`grep -n`, never whole files; never `cat` a test log. Run the wide suites once at the end through one script that
writes a log and prints one summary line; it must not delete pytest's temp directory or its parent. Commit at each
checkpoint: (i) D6 declaration and admission with E-F5-8, (ii) E-F5-9 O-2, (iii) O-8 timing, (iv) gates. At 110k commit
what is complete, write in `docs/F5_DECISIONS.md` where you stopped (next step with `file:line` anchors), end.

**Authority (by section only):** ADR 0064 D6 (`docs/adr/0064-F5-phase-equilibrium.md` lines 81-88), E-F5-8 and E-F5-9
(lines 128-131), the line note at line 143 ("W5 (D6, E-F5-8, E-F5-9 in full)"); `docs/roadmap/foundation-rulings.md`
Q4.A10 (line 747 and its paragraph) and O-8 (line 1308: "F5 times N = 50; all components; a reduced set keeps claim
level `local`"). Where the ADR is silent, take the reading that changes no existing byte, log it, carry on; a
scientific ambiguity: STOP and report.

**Facts established:** `confined_exclusive` exists nowhere in `src/` or `tests/` (grep at b178b735): D6's declaration
is unbuilt. Q4.A10's fixture is `tests/f5/x08_methods.py` (docstring lines 30-37, constants :308, method :319: `single`,
phase models `FLUID` and `FLUID(water)`, `unconfined=True` as its mutation control) with tests in
`tests/f5/test_confined.py` (`test_q4_a10_*`, :73-140). E-F5-9's O-2 clause at E-F5-6's states was met in F5-S1; this WO
extends it to "the registered converged states" of F5's exits. F5-W3 left a Risk 1 finding (7 of 82 E-F5-2 points
differ; `docs/F5_DECISIONS.md` F5-W3 section): not in scope, do not touch.

**Acceptance (judged on this alone):**
1. E-F5-8 "D6 both ways on Q4.A10's fixture": (a) default (no declaration): both representations admitted, the
   stability test decides by Gibbs energy; a lower-Gibbs unconfined witness fails the point (a test that shows the
   failing witness and its tm, quote it); (b) with `confined_exclusive: [water]`: the unconfined model omits that
   `near_pure` trial, no unconfined slot whose largest mole fraction is water (ties by definition order) is a witness or
   opened, every pass is at most `local` with limitation `confined_exclusion(water)` (quote the claim level and the
   limitation). A mutation control that bites for each of (a) and (b).
2. The declaration is schema-validated where methods are declared (unknown component refused with a catalogued code);
   no existing method declares it, so no existing case moves.
3. E-F5-9 O-2: max |tm*| of the active phases as trials at the registered converged states of F5's exit tests <= 1e-10
   (one test; quote the max and the state that attains it).
4. E-F5-9 O-8: the cost of N near-pure trials at N = 50 timed and logged (median of 3; quote it and the host) in
   `docs/F5_DECISIONS.md` and the test's output; a reduced set, if used, keeps the claim `local`.
5. F0 (`python scripts/corpus_identity.py --check`) PASS, no existing case moved (a moved case is a STOP); `tests/f5`,
   `tests/x08`, `tests/w3`, the surface suites (`tests/test_t07_*.py tests/test_t08_w2_*.py
   tests/test_m07a_surface_chain.py`), `tests/test_msg_*.py`, `tests/test_package_imports.py`, `scripts/msg_catalogue.py
   check`, `scripts/doc_pages.py --check`, `scripts/coverage_matrix.py --check`, mypy on touched modules, whole-tree
   `ruff check .` and `ruff format --check .`; every pin re-pinned once with its cause; codehealth
   `/home/eajfpeters/Code/OpenFlowsheet/.venv-codehealth/bin/codehealth diff --base main --head HEAD`: new files at
   health >= 9.0 or a logged reason, no touched file's debt above main's without a logged reason, and none of
   `phase/multiphase.py`, `verify/phase_check.py`, `v2_certificate.py`, `v2_compiled_run.py` regrows.

**Report (200-300 words):** head SHA; items 1-5 with numbers; where the declaration and the exclusion live; pins moved
(old -> new, cause); test counts; codehealth line; DECISIONs; what is left for F5-WO6 (close-out).
