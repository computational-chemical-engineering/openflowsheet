# LINE07-V17C3-WO5: harness and preflight for v17-c3; the RC G16-b count (registration §10 row WO-5)

Build lane, `sonnet-implementer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it
first; it binds you). No push, merge, tag, workflow dispatch, **no LLM session, no canary, no campaign session, no
billed call**: every check here is offline or a dry run. Never read or touch `~/.config/procsim/`; never copy the V17
login token (R-116). Budget about 150k context: at the cap commit what is complete, log where you stopped in
`docs/V17C3_DECISIONS.md`, and end. Commit named paths only, messages prefixed `V17C3-WO5`, trailers
`Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 200 to 300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/v17c3`, branch `wp/V17C3`, HEAD 00cf5a26. Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.`; pytest-xdist is not installed. **No
edit under `src/` or to `pyproject.toml`**.

## Task (complete spec)

Specification: `docs/derivations/V17-c3-registration.md` §10 row WO-5, §5 (the 33-run order), §6 (agent
configuration: `V17_CLAUDE_BIN`, the version rule, CAN-c1's text and pass rule (a) to (f)), §11 (preconditions), §9
assertions A21, A23, A26, A28. Earlier work: `docs/V17C3_DECISIONS.md` (WO-1 to WO-4). In
`benchmarks/t07/v17/harness.py`, `preflight.py` and their tests:
1. Campaign `v17-c3`: 33 prompts from the c3 document (`docs/derivations/scripts/t07_reference_c3.json`) in §5's
   order (`registration.judging.run_order`).
2. The Claude Code binary from `V17_CLAUDE_BIN`. In both `run` and `canary`, the version check and the served-digest
   check (`de241b22…`, 35 tools) run **before** `prepare(paths)` and `run_dir.mkdir` (today `harness.py:820-821` and
   `:994-995`); a refusal leaves no run directory (A21).
3. `campaign.json` written before the first session with the client version, its rule, C and `product_commit`.
4. `preflight --campaign v17-c3` prints P2 to P10 offline; P3 by A28 (C's `src/` and `pyproject.toml` equal the
   product commit's tree). Make `preflight.p5` campaign-aware: under `v17-c2` it keeps its 40 runs and the c2 document;
   under `v17-c3` it uses the c3 document and 55 runs. Add the c3 entry to `preflight.REGISTERED_SHA256`.
5. CAN-c1's registered text and its pass rule as a check over a canary record (A22, A23); the canary commands ready,
   **not run**.
6. **The RC G16-b count** (decided, `docs/LINE07_DECISIONS.md` 2026-11-29 WO-4 entry): `scripts/m07a_rc.py:653`
   (`a37.g16b_clean`) and `scripts/t08_rc.py:1462` (`a49.g16b_clean`) assert `clean == len(runs) == 40`. Replace the
   literal 40 by the count the reference document in use implies (number of tasks with reference solutions x
   `reference_clients`: 40 under the rrc/c2 documents, 55 under c3). Add a test that reads 0.6.0's committed RC record
   (`evidence/REL060/139a20e774ee45c506a7577414f01231e12b5b42/`, the step 8 G16-b record; locate it by grepping
   `g16b_clean`) and shows it still reads 40 of 40 under its own document.

## Acceptance (judged on this alone)

1. `--dry-run` for `v17-c3` writes 33 `prompt.txt` whose SHA-256s equal the c3 document's (print the count of
   matches).
2. A21's two controls (wrong digest, wrong version) refuse with no run directory created.
3. A23's record check on a dry run, its positive control over `v17-c2`'s 30 committed transcripts (passes) and its two
   negative controls (fail).
4. A26 and A28 with their controls; `preflight --campaign v17-c3` output with P2 to P10 (P1 is the user's card: shown
   as not met).
5. The RC-count test; `scripts/m07a_rc.py`'s and `scripts/t08_rc.py`'s existing tests pass.
6. A15, the c3, fixture and reference tests, `t07_reference.py --check`, the surface suites (`tests/test_t07_*.py`,
   `tests/test_t08_w2_*.py`, `tests/test_m07a_surface_chain.py`) and F0 pass.

## Stops

As the rules; plus: anything that would start a real Claude Code session or touch the login; a check that can only
pass by running a canary.

## Report

Commits; each acceptance item's line; test counts; F0 line; DECISIONs; the exact canary and campaign commands (ready,
not run).
