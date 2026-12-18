# LINE07-X11-WO3: the estimated flag (X11 registration §12 row 3)

Build lane, `sonnet-implementer`. **Do not spawn sub-agents yourself.** Rules:
`/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read "Pre-1.0 policy", "Code health", "Before any
push"). No push. **Never use `git stash`.** Budget about 120k context. Commit named paths only, trailers
`Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and `Claude-Session:
https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 150 to 250 words. Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts` and `OMP_NUM_THREADS=1
MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`; no `-n` (another engineer runs on wp/X17).

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x11`, branch `wp/X11`, head **478a1e7a** (X11-WO1
PASS; X11-WO2 built `fit_record`; read `docs/X11_DECISIONS.md` first). Authority:
`docs/derivations/X11-registration.md` §1.4 (the estimated flag at every surface), §1.2 and 1.2a (what "derived" and
the EOS ideal-gas origin are), §7 assertions E1-E4, ADR 0061 Amendment 1 (Accepted, on this branch).

**Known red at 478a1e7a, not yours (leave them):** `tests/test_t07_v17_c3.py::test_a8_effect_classes_hold_every_write_operation_and_its_right`
(fit_record is a 15th write operation; the V17-c3 reference question goes to X11's reviewer) and
`tests/test_t08_w2_description_reviews.py::test_every_description_is_reviewed_by_both_lanes` (fit_record.md's reviews
are pending; no agent records them). Every other surface test passed there (2629).

## Task

1. `run/evidence.py` (`estimated_data_read`), `schemas/run-evidence.schema.json` (description),
   `application/records_service.py` and `schemas/record-results.schema.json` (`origins`), the notice in
   `messages/catalogue/*.yaml`, as §1.4 states them.
2. Tests: extend `tests/f4/test_q9_route.py` (E1) and `tests/test_f8_run_evidence.py` (E2); new
   `tests/x11/test_x11_origins.py` (E3); E4 where §7 places it.
3. **Identity:** E1 requires that no `solution-state-v2` float or R0 projection moves. If a hashed file moves a pin
   (catalogue sha256 in message fixtures: re-pin in its own commit as X11-WO1 did, commit 0b0b8e1b; a
   `COMPILER_MODULES` file or a registry digest: **STOP** and report before re-pinning). Choices: isolated commit,
   DECISION X11-WO3-<n>, continue.

## Acceptance (judged on this alone)

E1-E4 pass; no `solution-state-v2` float or R0 projection moves (show it); `tests/x11`, `tests/f4`,
`tests/test_f8_run_evidence.py` pass; F0 (`python scripts/corpus_identity.py --check`) PASS;
`scripts/registry_builtin.py --check` clean; the LINE07 surface suites (`tests/test_t07_*.py`,
`tests/test_t08_w2_*.py`, `tests/test_m07a_surface_chain.py`) pass at the final head except the two known reds
above; ruff and mypy on touched files. Code health: `/home/eajfpeters/Code/OpenFlowsheet/.venv-codehealth/bin/
codehealth diff --base main --head HEAD` summary line before the last commit; your own rise needs a logged DECISION
with its reason (the branch already carries WO2's 26 -> 32). Report the head SHA and counts.
