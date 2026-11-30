# LINE07-SL-18a: register the `std.*` unit descriptors and the registered v2 solve policy (wp/F6, before wp/F8 merges it)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first; it
binds you). No push, no LLM session or billed call. **Never use `git stash`.** Budget about 150k context; at the cap
commit what is complete, write where you stopped in `docs/F6_DECISIONS.md`, and end. Commit named paths only,
trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 200 to 300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f6`, branch `wp/F6`, HEAD 27d4ec8c (after F6-A10; served digest D_16 `046edf69...`).
Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.`.

## Why split

SL-18 (`docs/derivations/LINE07-slice.md` §4 row SL-18, paragraph ~line 207) is too large for one context
(SL-12 and SL-17 each ran 250k to 290k). Its registry part belongs to F6 and goes first, on wp/F6, so that wp/F8's
merge of wp/F6 carries it; SL-18b (route, bundle v2, replay) follows on wp/F8.

## Task

1. **S2-1** (`docs/F6_DECISIONS.md:355-360`): register the three `std.*` `unit_model` descriptors in the built-in
   registry (status `preview`, `requires [["conn:mat-v1"]]`, as each module's `std.descriptor` states). This needs
   WO1-4's switch (`docs/F6_DECISIONS.md:41-44`): the v2 manifest check in `descriptor_problem`, with the F1 fixtures
   it would quarantine handled as WO1-4 describes. Table placement (existing `units.json` or a new table): DECISION,
   the reading that changes the fewest existing bytes. Regenerate `tables.sha256`, the registry fixture and the
   coverage matrix with their committed generators (`scripts/registry_builtin.py --write`, `scripts/coverage_matrix.py`),
   never by hand. Log the old and new `registry_sha256` and coverage-matrix hash. The declaration's `model` member
   (id, `1.0.0`, `descriptor_sha256`, module SHA-256) must equal the registered descriptor's.
2. **The registered v2 solve policy** (S2-6, ruling S3-4 in `docs/LINE07_DECISIONS.md` "SL-17 (F6-S3 + S3b) PASS"):
   one registered v2 policy carrying `energy_check` (and the scales the FB-04 turbine needs), built the way the
   existing registered v2 roots are (`tests/test_t05b_literal.py:110-122` `V2_SOURCES`; "a new root takes a row in
   both": also the table in `docs/derivations/T05b-limitations-spec.md` §6.6 as amended, R-560). Name after the
   existing pattern; DECISION; it will be listed on the merge card. A v2 policy without `energy_check` stays refused
   before the solve (`PolicyScalesError`, S3-4). `tests/f6/test_fb04_verified.py` runs under the registered policy as
   well (keep the test-only `F6-S3-fb04` case or retire it: DECISION).

## Acceptance (judged on this alone)

1. Three `std.*` descriptors resolvable from the built registry; `registry_builtin --check` and the coverage-matrix
   check clean; the hash moves logged in `docs/F6_DECISIONS.md` and, if the registry hash is pinned by F0 or a
   released artifact, STOP (it must not be).
2. FB-04 `VERIFIED` through `application/v2_compiled_run.py` under the registered policy, with SL-17b's numbers within
   rounding (worst row |r|/tol 1.8e-3; energy |residual| <= tau_E 1.813491e-2 W).
3. `tests/test_t05b_literal.py` passes with the new row; surface suites (`tests/test_t07_*.py`,
   `tests/test_t08_w2_*.py`, `tests/test_m07a_surface_chain.py`), `tests/test_x06_mcp_http.py`, `tests/f4 tests/f5
   tests/f6`, F1 registry tests: 0 failed. Served digest: unchanged at D_16 unless the registry hash is served (then
   register the move as c_16's recipe, link c_17, R-1080; log it). F0 PASS, nine checks. ruff clean. Tree clean.

## Stops

As the rules; plus: an F0 move; a legacy descriptor's bytes moving; a test that passes only by relaxing a check.
