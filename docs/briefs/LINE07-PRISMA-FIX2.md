# LINE07-PRISMA-FIX2: typed refusals on the compiled route, A13 through `std.heater`, notes N2 and N3

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules:
`/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read it first). Worktree
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/prisma`, branch `wp/PRISMA`, head **e3fa7781**. No push. **Never
use `git stash`.** Commit named paths only, trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Log choices as `DECISION PRISMA-FIX2-n` in
`docs/PRISMA_DECISIONS.md`. Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH
PYTHONPATH=src:.:scripts`, `OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`; no xdist (at most 3 parallel
pytest processes; another engineer runs on wp/W3). Budget about 120k context.

**Facts:** PRISMA-FIX PASS (e3fa7781; code e66c1f0a): M1 closed at `flash_face` (`_typed` decorator maps
`IsothermRefusedError` to `FlashRefusedError(Coded(code, params))`), M2 as ruled LINE07-PRISMA-REV-1, S1-S3, Q2, Q3
(A28), N1. `compiler_sha256` d1a99170, registry f3a479da, PERF F1 aea92107, F5D 611db16b. Handoff list at the end of
`docs/PRISMA_DECISIONS.md` ("Left (handoff)", about line 397). Review: `docs/reviews/PRISMA-review.md` (M1 line 30,
notes from line 78, N5 on A13).

**Task.**
1. The review's M1 on the compiled route: `material/model.py` and `material.point_eval` call the isotherm model
   directly and still raise `IsothermRefusedError` untyped (DECISION PRISMA-FIX-2). Map it to the route's existing
   typed refusal at the same boundary pattern as `flash_face` (find how that route reports a flash refusal today and use
   that; no new code unless none exists, then STOP and report). Test: a flowsheet whose stream with the sorbent is
   evaluated outside the set's validity ends in a typed refusal `out_of_domain` with the set's params, not an exception.
   DECISION FIX-2's QUESTION (backtrack instead of refuse) stays a refusal; not yours.
2. A13 through `std.heater` (review N5; reverses DECISION PRISMA-WO2-4): F2's feed through a compiled `std.heater` in
   the registered A13 mode, duty and outlet amounts within A13's tolerances [1e-9]; keep the two-TP test as well.
3. Notes N2 (`spreading_pressure`'s unflagged 100th iterate: make the cap a typed failure or prove it unreachable with
   the ψ bound of the review's Q1) and N3 (`records_not_delegable` wording for a bound set with no adsorbate) per the
   review's text. N4 (doc anchors) is WO5's, not yours.

**Identity:** a `COMPILER_MODULES` edit moves the compiler digest: PERF count proof vs e3fa7781 (fields equal except
`structural_sha256` and `model_version` digests), re-pin once with cause; a differing x, value, check, reason or
outcome is a STOP. Note FINDING PRISMA-FIX-F1 (F6 per-instance call split differed on a first base run only): run the
base twice if it recurs.

**Acceptance (judged on this alone):** the typed-refusal test fails before and passes after; A13 through `std.heater`
within [1e-9]; N2, N3 closed with a test each (or N2's proof written in the decisions file); A1-A28 pass;
`tests/prisma`, `tests/f5`, `tests/f6` 0 failures; surface suites (`tests/test_t07_*.py tests/test_t08_w2_*.py
tests/test_m07a_surface_chain.py`); `tests/test_doc_pages.py tests/test_m02_schemas.py tests/test_m04_study_job.py
tests/test_perf2_reconstruct.py tests/test_f1_builtin_identity.py tests/test_msg_*.py tests/test_m07a_harvest.py`;
`prisma_reference.py --check`; `python scripts/corpus_identity.py --check` PASS; `scripts/registry_builtin.py --check`;
`scripts/doc_pages.py --check`; whole-tree `ruff check .`, `ruff format --check .`; codehealth
`/home/eajfpeters/Code/OpenFlowsheet/.venv-codehealth/bin/codehealth diff --base main --head HEAD` line, rises logged.

**Report (200-300 words):** head SHA; per item the change and the test that failed before; A13's errors; digests
moved (old -> new, cause); test counts; codehealth line; DECISIONs; what is left for WO5 (Sonnet: user page, manifest
naming A27's case, N4 anchors, harvest).
