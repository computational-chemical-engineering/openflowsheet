# LINE07-PRISMA-FIX: the PrISMa review's fix round (M1, M2, S1-S3, rulings Q2, Q3, Q5)

Build lane, `opus-engineer` (phase logic, refusals, identity). **Do not spawn sub-agents yourself.** Rules:
`/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read it first). Worktree
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/prisma`, branch `wp/PRISMA`, head **84230a4c**. No push. **Never
use `git stash`.** Commit named paths only, trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Log choices as `DECISION PRISMA-FIX-n` in
`docs/PRISMA_DECISIONS.md`. Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH
PYTHONPATH=src:.:scripts`, `OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`; no xdist (at most 3 parallel
pytest processes; another engineer runs on wp/W3). Budget about 150k context.

**Authority:** the review `docs/reviews/PRISMA-review.md` (165 lines; read it whole): Must-fix M1, M2 (line 28 on),
Should-fix S1-S3 (53 on), the rulings for questions 2 (line 93), 3 (108) and 5 (125), with their exact text.
Registration `docs/derivations/PrISMa-registration.md` §7 (assertions), §14.1 (line 451 on), §14.7.

**Orchestrator ruling on M2 (DECISION LINE07-PRISMA-REV-1):** the reviewer's recommended form. `flash_face` intersects
`t_box` with the validity of each *active* isotherm model (read from a duck-typed attribute on the face, as `supports`
is); a dormant sorbent's slot is never evaluated, so it narrows nothing. Amend §14.1's sentence at line 471-473 to:
"The set's `validity` is not intersected into `_temperature_box`: it is the model's own `out_of_domain` when the slot
is evaluated (DECISION PRISMA-WO1-5, A18). PH's bracket, which evaluates the slot at the box ends, uses the box
intersected with the validity of each active isotherm model (review M2, DECISION LINE07-PRISMA-REV-1). *Rejected:*
intersecting the validity into `_temperature_box` (refuses states with a dormant sorbent whose slot is never
evaluated)." An empty intersection is a typed refusal `out_of_domain` with the set's params, not an exception.

**Task:** M1 (map `IsothermRefusedError` to `FlashRefusedError(Coded(code, params))` at the flash boundary; A18's flash
test at TP 500 K and inside a PH Newton step); M2 as ruled, with a test: F4 with validity (273.15, 473.15) on the
production box gives A12's T 322.9584985299133 K within A12's tolerance; S1 (`_kij` raises for an isotherm set with a
non-isotherm entry, bound or not; `records_not_delegable` test); S2 (a value test on the composed route that a parameter
permutation or a per-kg `solid_cp` would fail; show the mutation fails); S3 (explicit module-set argument in
`reconstruct.py`'s `_at_p0`, with a negative control); Q2 ruling (A3 scale max(1, column's largest term); registration
text as the review gives it; worst quoted); Q3 ruling (A28 added: registration text as given, a test pinning the
refusal); Q5 (note for WO5's manifest: name the case A27 ran; write it into the handoff list). Reviewer notes: fix if
one line, else list them as left.

**Identity:** any `COMPILER_MODULES` edit moves the compiler digest: PERF count proof vs 84230a4c as in WO2b (fields
equal except `structural_sha256` and `model_version` digests), re-pin once with cause; a differing x, value, check,
reason or outcome is a STOP.

**Acceptance (judged on this alone):** every review must-fix and should-fix closed with a test that fails before the
fix (say which); A1-A28 pass (A3 under the new scale); `tests/prisma`, `tests/f5`, `tests/f6` 0 failures; surface
suites (`tests/test_t07_*.py tests/test_t08_w2_*.py tests/test_m07a_surface_chain.py`); `tests/test_doc_pages.py
tests/test_m02_schemas.py tests/test_m04_study_job.py tests/test_perf2_reconstruct.py tests/test_f1_builtin_identity.py
tests/test_msg_*.py tests/test_m07a_harvest.py`; `prisma_reference.py --check`; `python scripts/corpus_identity.py
--check` PASS; `scripts/registry_builtin.py --check`; `scripts/doc_pages.py --check`; whole-tree `ruff check .`,
`ruff format --check .`; codehealth `/home/eajfpeters/Code/OpenFlowsheet/.venv-codehealth/bin/codehealth diff --base
main --head HEAD` line, every rise logged.

**Report (200-300 words):** head SHA; per item (M1, M2, S1-S3, Q2, Q3, Q5) the change and the test that failed before;
worst errors that moved; digests moved (old -> new, cause); test counts; codehealth line; DECISIONs; what is left.
