# LINE07-SL-18b: F8-WO6 and the public v2-compiled route (wp/F8, after it merges wp/F6)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first; it
binds you). No push, no LLM session or billed call. **Never use `git stash`.** Budget about 150k context; at the cap
commit what is complete, write where you stopped in `docs/F8_DECISIONS.md`, and end. Commit named paths only,
trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 200 to 300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f8`, branch `wp/F8`, HEAD: 17e314ae (the merge of wp/F6
after SL-18a). Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.`.

## Task (slice `docs/derivations/LINE07-slice.md` D-S5 lines ~101-109, §4 row SL-18, paragraph ~line 207; ADR 0067
WO6 row, `docs/adr/0067-*.md:308`)

1. **D-S5 dispatch** in `application/validation.py` `v2_admission` (:475): F2 validation against a context with the
   registry's v2 `unit_model` descriptors (`units_v2.binding.validation_context`); `lower`; if it lowers, the v1 path
   unchanged; else `units_v2.binding.admit(revision)`; admitted -> outcome `compiled`; else F2's refusals (filtered as
   today) plus the compiler's, unique and sorted, lowering's `construct_unavailable` list dropped. Record every
   existing test expectation this changes, each as a DECISION.
2. `application/revision_run.py` routes `compiled` to `application/v2_compiled_run.py` `run_v2_compiled` (SL-17) and
   writes `run/bundle_v2.py` with SL-12's evidence: `run/evidence.py:59` `run_evidence(...)`, which takes
   `converged` {T, P} per point (WO4-7).
3. `application/revision_replay.py` reruns a v2 bundle through `served_stack` with the project's store (F8 decisions
   WO3-5 `RerunV2`, WO3-8) and drops `V2_RERUN_UNAVAILABLE` (:126, :326).
4. Q9.A4 and Q9.A7 on a real run (F8-WO4-5, `docs/F8_DECISIONS.md:699-702`: the test-only SHA-substituting double
   was the interim; now one real run).
5. `benchmarks/f5/fb04/changeset.json` applied to an empty project gives the revision whose `content_hash` equals
   `revision.json`'s.

## Acceptance (judged on this alone)

1. ADR 0067 WO6 row: E-F8-2 on real v2 runs (FB-04 through the public `run` operation: bundle v2 validates,
   `data-lock.json` and `registry-snapshot.json` hash as recorded); E-F8-4's embedded clause (a v2-compiled rerun that
   reads `served_stack` while the local store lacks the record); E-F8-6's first clause on a non-empty usage set;
   `reproduce` of a v2 bundle reruns through `served_stack` and reports MATCH; the interim refusal is gone.
2. Item 5's hash equality; Q9.A4, A7 on a real run.
3. Every existing v1 run, replay and validation expectation unchanged except the DECISIONs of item 1; F0 PASS, nine
   checks; surface suites (`tests/test_t07_*.py`, `tests/test_t08_w2_*.py`, `tests/test_m07a_surface_chain.py`),
   `tests/test_x06_mcp_http.py`, `tests/f4 tests/f5 tests/f6`, `tests/test_f8_*.py`, `tests/test_t05b_literal.py`:
   0 failed. A served-digest move, if any, registered as link c_17 / R-1080 (or the next free, see the register). ruff
   clean. Tree clean.

## Stops

As the rules; plus: a v1 bundle, replay verdict or released hash moving; a v2-compiled run writing a v1-format
bundle; a test that passes only by relaxing a check.
