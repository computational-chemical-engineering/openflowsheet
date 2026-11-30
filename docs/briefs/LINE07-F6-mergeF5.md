# LINE07-F6-mergeF5: merge wp/F5 into wp/F6 (before SL-11), then Amendment 10's request form as chain link c_16

Build lane, `sonnet-implementer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first;
it binds you). No push, no LLM session or billed call. **Never use `git stash`.** Budget about 130k context. Commit
named paths only, trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 200 to 300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f6`, branch `wp/F6`, HEAD c8de1a74. `wp/F5` is at
670b2cfd (it contains wp/F4 through F4-FR1, F5-S2a, links c_14 R-1077 and c_15 R-1078). Another agent works in the
f5 worktree: do not touch it. Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.`.

## Part 1: the merge

`git merge --no-ff wp/F5` conflicts in eight files (measured): `scripts/registry_builtin.py`, `scripts/w5_identity.py`,
`src/openflowsheet/registry/builtin/tables.sha256`, `tests/fixtures/registry/builtin-sha256.txt`, the two
`tests/fixtures/schemas/application_results/message_entry/{invalid/missing_code,valid/phase_regime_mismatch}.json`,
`tests/test_f1_builtin_identity.py`, `tests/test_f1_legacy_builtins.py`. Cause: each branch added a built-in table
(F4 `methods.json`, F5 `phase.json`, F6 `units.json`) and catalogue entries (F4: catalogue 4494240e; F6: 456ec59c;
both from main's 430780d5). Resolve as the union; regenerate every hash and digest with the committed generators
(`scripts/registry_builtin.py --write`/`--check`; the message catalogue and its doc pages by their generators, as
F4-WO2 and F6-WO2 did, see `docs/F4_DECISIONS.md` and `docs/F6_DECISIONS.md`), never by hand. Log the combined
`registry_sha256` and catalogue digest in `docs/F6_DECISIONS.md`. Merge commit message
`F6: merge wp/F5 (F4 to FR1, F5-S2a, c_14, c_15) before SL-11`. The served digest after the merge must be D_15
(59eba35f...).

## Part 2: Amendment 10's request form (`check_admission {unit, sides}`), F6-WO2's stop

Read `docs/F6_DECISIONS.md` (F6-WO2's stop: `CHECK_ADMISSION_REQUEST` is in the served tool list; the request `$def`,
per-side report pairs, a `without_f6` step; `admit_sides` is ready) and ADR 0065 / ADR 0019 Amendment 10 as it
names. The orchestrator allocates **R-1079** and chain link **c_16** (after c_15). Build the form, then register the
move exactly as c_15 did (88a116c0 on wp/F5 is the recipe: link and strip in `scripts/m07a_rc.py`, constant and
decomposition test in `tests/test_t08_w2_surface_digest.py`, chain tests, `tests/test_x06_mcp_http.py` pin, any
R4-G3 row, `## R-1079` in `docs/decision-register.md`).

## Acceptance (judged on this alone)

1. Merge committed; `registry_builtin --check` clean; MSG and doc-page checks pass; combined hashes logged; served
   digest after the merge = D_15.
2. Part 2 committed; D_16 logged; its strip takes D_16 back to D_15 exactly.
3. Surface suites (`tests/test_t07_*.py`, `tests/test_t08_w2_*.py`, `tests/test_m07a_surface_chain.py`),
   `tests/test_x06_mcp_http.py`, `tests/f4`, `tests/f5`, `tests/f6`, F1/F2 tests: 0 failed, run once in full after
   the last change (counts printed); F0 PASS (nine checks); ruff and ruff format clean. Tree clean.

## Stops

As the rules; plus: a conflict outside the eight files; the served digest moving at the merge; any F0 move.
