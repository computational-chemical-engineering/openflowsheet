# LINE07-F5-mergeF4: merge wp/F4 into wp/F5 (after SL-08), then the `energy_check` schema member as chain link c_15

Build lane, `sonnet-implementer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first;
it binds you). No push, no LLM session or billed call. **Never use `git stash`.** Budget about 120k context. Commit
named paths only, trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 200 to 300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f5`, branch `wp/F5`, HEAD 86a964f9. `wp/F4` is at
1e1242a2 (F4-WO1 to WO4a). Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.`.

## Part 1: the merge (the slice note `docs/derivations/LINE07-slice.md` line ~125: `wp/F5` merges `wp/F4` after SL-08)

`git merge --no-ff wp/F4` conflicts in five files (measured by the orchestrator): `scripts/registry_builtin.py`,
`src/openflowsheet/registry/builtin/tables.sha256`, `tests/fixtures/registry/builtin-sha256.txt`,
`tests/test_f1_builtin_identity.py`, `tests/test_f1_legacy_builtins.py`. Cause: F4 added the built-in table
`methods.json` (registry 1b7db34e -> faa8bdca -> bd178465 -> c4588881, `docs/F4_DECISIONS.md`), F5 added
`phase.json` (1b7db34e -> b83b5833, `docs/F5_DECISIONS.md` S2a-3). Resolve as the union: both tables present; the
tables list and the tests carry both; regenerate `tables.sha256` and the registry fixture with the committed
generator (`scripts/registry_builtin.py`, its `--check`), never by hand-editing a hash. Record the combined
`registry_sha256` in `docs/F5_DECISIONS.md` ("merge of wp/F4: registry = F4's and F5's tables"). Merge commit
message: `F5: merge wp/F4 (F4-WO1..WO4a) after SL-08`. The served digest must not move by the merge (F4 moved none):
check it equals D_14 (845c352e...).

## Part 2: `energy_check` and `scales["specific_enthalpy"]` in `schemas/solve-policy.schema.json` (F4-WO4a's stop)

ADR 0063 D6 (`docs/adr/0063-F4-property-methods.md:121`) and Work orders row 4 name the `solve-policy` members
`scales["specific_enthalpy"]` and `energy_check`; F4-WO4a built `material/scales.py` and stopped before the schema
because the served tools `register_solve_policy`/`get_solve_policy` embed the schema (`application/operations.py:834`).
The orchestrator allocates **R-1078** and chain link **c_15** (after F5's c_14, R-1077). Add the members exactly as
D6 states (read `docs/F4_DECISIONS.md` F4-WO4a-1..6 and `material/scales.py` for the shapes and defaults c_ref = 2.0e3
J/(kg K), dT_ref = 100 K), then register every move as c_14 did (86a964f9 is the recipe: `scripts/m07a_rc.py` link
and strip, `tests/test_t08_w2_surface_digest.py` constant and decomposition test, `tests/test_m07a_surface_chain.py`
link tests, `tests/test_x06_mcp_http.py` pin, R4-G3 row if it moves, `## R-1078` in `docs/decision-register.md`
naming ADR 0063 D6 and F4-WO4). The strip for c_15 removes exactly the two members.

## Acceptance (judged on this alone)

1. Merge committed; `registry_builtin --check` clean; the combined hash logged; served digest after the merge = D_14.
2. Part 2 committed; served digest D_15 logged; `strip` takes D_15 back to D_14 exactly.
3. Surface suites (`tests/test_t07_*.py`, `tests/test_t08_w2_*.py`, `tests/test_m07a_surface_chain.py`) and
   `tests/test_x06_mcp_http.py`: 0 failed; `tests/f4`, `tests/f5`, `tests/f6` if present, F1/F2 tests pass; F0 PASS
   (nine checks); ruff and ruff format clean on touched files. Tree clean.

## Stops

As the rules; plus: a conflict outside the five files; the served digest moving at the merge; a digest other than
D_14 and D_15 appearing; any F0 move.
