# LINE07-X11-FIX: fix round after the X11 review (M1, S1-S5, ruling 4a)

Build lane, `sonnet-implementer`. **Do not spawn sub-agents yourself.** Rules:
`/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read "Code health", "Before any push"). No push. **Never
use `git stash`.** Budget about 120k context. Commit named paths only, trailers `Co-Authored-By: Claude Opus 5.5
<noreply@anthropic.com>` and `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 150 to
250 words. Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts` and
`OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`; no `-n` (another engineer runs on wp/X17).

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x11`, branch `wp/X11`, head **e3033bba**. The review:
`docs/reviews/X11-review.md` (must-fix M1 from line 28, should-fix S1-S5 from line 51, ruling 4 (a) from line 109
with its code at lines ~118-119). Read those first; each item states its exact change.

## Task (orchestrator's rulings in brackets)

1. **M1** Replace `src/openflowsheet/application/bindings/descriptions/fit_record.md` with the review's replacement
   text (1498 characters, limit 1500). Update the text's hash and length in `REVIEW.json` with both reviews left
   **pending** (no agent records a review; a design-lane check of the new hash follows this round). Show the example
   table of the new text is accepted by `dispatch` (not refused).
2. **S1** [default taken: refuse] a table whose values pass the table checks but overflow in the fit is refused
   `fit_table_invalid` at `/points` (no crash, no record, the audit as for any refusal). Tests with c_p = 1e200 and
   T = 1e-300.
3. **S2** [refuse] `rounding` with a member it does not define is `invalid_request` at that member's pointer
   (`/rounding/<member>`), with a test that `{decimals: 6, mode: "half_up"}` is refused.
4. **S3** Correct X11-WO3-3 (append a correcting DECISION, the log is append-only) and the manifest's E4 entry: the
   list exists (`messages/catalogue/released-codes.txt`, 365 codes); ruling 4 (b): the freeze is REL070's step, so E4's
   second half is a limitation naming REL070.
5. **S4** Append the paydown item to the code-health DECISION (X11-WO2-5): the +6 is the frozen seven-keyword
   signature of ADR 0019 Amendment 19; paydown is a request-object form by a later ADR, listed for CH07's review.
6. **S5** Keep the 2 s budget; move the 10000-point timing assert under the repository's existing timing/perf marker
   (find how other wall-clock budgets are kept out of plain CI legs; follow that pattern, name it in a DECISION). If no
   such pattern exists, **STOP** and report rather than invent one.
7. **Ruling 4 (a)** In `tests/test_t07_v17_c3.py`, add `POST_C3_WRITES = {"fit_record": "draft"}` with the review's
   comment and compare line 135 against `{**EFFECT_RIGHTS, **POST_C3_WRITES}`; `t07_reference_c3.json` unchanged
   (sha256 b839c85e... before and after).
8. DECISION X11-FIX-<n> entries in `docs/X11_DECISIONS.md`; manifest limitations updated for M1/S3 (not rewritten
   otherwise).

## Acceptance (judged on this alone)

`tests/x11` pass incl. the new S1/S2 tests; the timing test runs under its marker and passes locally (report the
time); `tests/test_t07_v17_c3.py` passes with c3's JSON byte-identical; the LINE07 surface suites
(`tests/test_t07_*.py`, `tests/test_t08_w2_*.py`, `tests/test_m07a_surface_chain.py`) pass at the final head except
`test_t08_w2_description_reviews` (pending reviews); F0 (`python scripts/corpus_identity.py --check`) PASS;
`scripts/registry_builtin.py --check` and `tests/test_f1_builtin_identity.py` pass; `tests/test_evidence_manifests.py`
passes; whole-tree `ruff check .` and `ruff format --check .` clean; mypy on touched files; codehealth diff summary
line. Report the head SHA, counts and the new `fit_record.md` hash.
