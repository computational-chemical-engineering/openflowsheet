# LINE07-F5-FR1: fix round after the F5 slice review (F-1, F-2 must-fix; F-3 to F-6 should-fix; rulings 3, 5)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first; it
binds you). No push, no LLM session or billed call. **Never use `git stash`.** Budget about 150k context: at the cap
commit what is complete, log where you stopped in `docs/F5_DECISIONS.md`, and end. Commit named paths only,
messages prefixed `F5-FR1` (or `F4-FR2` on wp/F4), trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`
and `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 200 to 300 words.

## Where

The review `docs/reviews/F5-slice-review.md` on `wp/F5` (2e967c98) is the spec: read it whole. Worktrees:
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f4` (`wp/F4`, 9a112f6a) for F-2 only, then
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f5` (`wp/F5`, 2e967c98). Another agent works in the f6 worktree:
do not touch it. Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`.

## Task, in order

1. **F-2 on wp/F4 first:** `tests/test_s19_w5_gate.py::test_s2_the_real_chain_passes_a_comment_edited_tier_3_step`
   fails because the W5 pin holds no module set for the `methods` table's `composed.*` descriptors. Measure whether
   wp/F4's head fails it; fix it there (the W5 pin, as its existing entries are made, by its generator if it has one),
   commit on wp/F4, then `git merge --no-ff wp/F4` into wp/F5 (regenerate any registry pin with
   `scripts/registry_builtin.py --write`).
2. **F-1** (wp/F5): extend `test_t05b_literal.test_b06`'s exemption to a per-file table with pinned counts, covering
   `tests/f5/test_contract_v2.py`.
3. **F-3 and ruling 3:** widen `AttemptSignature`'s value to `str` and add the v3 signature form to
   `solve-event.schema.json` (the review's D3 clause text into ADR 0064 as an amendment section, isolated commit);
   the toy's 13 solve events then validate (test it). If the schema change moves the served digest: **stop and ask**
   (next free R-1080; c_16 is reserved).
4. **F-4:** a unit test where `select_restart`'s choice by adjacency decides the outcome (the `adjacent -> False`
   mutation must fail it).
5. **F-5:** `phase_stability.reason` kept out of R0 (or rendered without floats); test.
6. **F-6:** a method refusing an active phase grades FAILED, not UNVERIFIED; test.
7. **Ruling 5:** the review's D7 clause text for the spec-row check into ADR 0064's amendment section.
Notes F-7 to F-11: log each as acknowledged.

## Acceptance (judged on this alone)

The two must-fix tests pass (and the whole `tests/test_t05b_literal.py`, `tests/test_s19_w5_gate.py`); F-3 to F-6
each with its test; F0 PASS (nine checks) on wp/F4 and wp/F5; surface suites, `tests/f4`, `tests/f5` pass once in
full after the last change; E-F5-1 still 61 cases, 0 differ; registry/catalogue moves registered (I8); ruff, ruff
format --check, mypy clean. Both trees clean.

## Stops

As the rules; plus: an F0 move; a served-digest move (ask); any legacy byte changing.
