# LINE07-X11-WO2: `fit_record` on four transports (X11 registration §12 row 2)

Build lane, `sonnet-implementer`. **Do not spawn sub-agents yourself.** Rules:
`/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read "Pre-1.0 policy", "Code health", "Before any
push"). No push. **Never use `git stash`.** Budget about 150k context; at the cap, commit what is complete, write
where you stopped in `docs/X11_DECISIONS.md`, and end. Commit named paths only, trailers `Co-Authored-By: Claude Opus
5.5 <noreply@anthropic.com>` and `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report
150 to 250 words. Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts` and
`OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`; no `-n` (another engineer runs on wp/X17).

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x11`, branch `wp/X11`, head **972bc0fd** (X11-WO1
judged PASS: `records/fit.py`, `fit_record(base, request)` returning a `RecordOutcome`, `check_request` public,
`FitRequestError(pointer, message)` for `invalid_request`; decisions X11-WO1-1..4 in `docs/X11_DECISIONS.md`, read
them first). Authority: `docs/derivations/X11-registration.md` §1.5 (the operation table, line ~183), §7 assertions
F5 (line ~320), R4, R5 (operation level), E5, E6 (lines ~326-333), ADR 0061 Amendment 1 item 3 and ADR 0019 Amendment
19 (Accepted, on this branch). Precedent for a new operation on four transports and a chain link:
`tests/x04_schema_support.py`, `tests/f3_schema_support.py` and their use in `tests/test_m07a_surface_chain.py`.

## Task

1. `fit_record` as a sixth records operation, right `draft`, on all four transports: `application/{contract,
   records_service,operations,authz,local}.py`, `application/bindings/{http,mcp}.py` and their descriptions
   (route `POST /v1/records/fit`, MCP tool `fit_record`), `application/cli.py` (`openflowsheet records fit --request
   <file.json>`), the operation catalogue YAML, `docs/interfaces-frozen.md`, the ADR 0019 Amendment 19 pointer. The
   service stores the record and its audit row (WO1 left this); a request `source.id` with the `legacy.` prefix goes to
   the service's existing `forged` check (X11-WO1 "not done").
2. The surface-digest chain link `without_x11` (`tests/x11_schema_support.py`, after `tests/f3_schema_support.py` in
   the chain): it removes `fit_record` and restores the pre-X11 served digest exactly. Register the moved served
   digest with its cause in the commit and a DECISION.
3. `tests/x11/test_x11_fit_record_op.py`: F5, R4, R5 (operation level), E5, E6.
4. Choices: isolated commit, DECISION X11-WO2-<n>, continue. **STOP** if a record, index or registry SHA would move
   (E6 says none does), or if the frozen response type `RecordRegistrationResult` would need a change.

## Acceptance (judged on this alone)

F5, R4, R5, E5, E6 pass; `tests/x11` all pass; the served MCP tool list moves only by `fit_record` and `without_x11`
restores the pre-X11 digest exactly; the HTTP route list moves by one route; F0 (`python scripts/corpus_identity.py
--check`) PASS; `scripts/records_legacy_index.py --check`, `scripts/registry_builtin.py --check` clean;
`tests/test_f1_builtin_identity.py` passes; the LINE07 surface suites (`tests/test_t07_*.py`,
`tests/test_t08_w2_*.py`, `tests/test_m07a_surface_chain.py`) pass **at the final head** (rerun after any re-pin);
ruff and mypy on touched files. Code health: `/home/eajfpeters/Code/OpenFlowsheet/.venv-codehealth/bin/codehealth diff
--base main --head HEAD` summary line before the last commit; a rise needs a logged DECISION with its reason. Report
the head SHA, counts and moved digests.
