# LINE07-V17C3-WO4: T10 (c3) and T11 reference solutions, the `mcp-http` client, G16-b on five clients

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first; it
binds you). No push, merge, tag, workflow dispatch, LLM session or billed call. Never read or touch
`~/.config/procsim/`; never copy the V17 login token (R-116). Budget about 150k context: at the cap commit what is
complete, log where you stopped in `docs/V17C3_DECISIONS.md`, and end. Commit named paths only, messages prefixed
`V17C3-WO4`, trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 200 to 300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/v17c3`, branch `wp/V17C3`, HEAD ebe35ed5 (or later
if WO-3 left a log commit; check `git log --oneline -3`). Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.`; pytest-xdist is not installed. **No
edit under `src/` or to `pyproject.toml`** (registration §2, A28).

## Task

Specification: `docs/derivations/V17-c3-registration.md` §10 row WO-4, with §7.3 (T10 as re-registered), §7.4 (T11),
§9 assertions A19, A20, A27. Earlier work orders and their decisions: `docs/V17C3_DECISIONS.md` (WO-1 the c3 document
`t07_reference_c3.json`; WO-2 the scorer, with the double-match ruling; WO-3 the fixtures, with the FX-14 reading "no
registered solve policy"). In `benchmarks/t07/v17/reference.py` and `tests/test_t07_v17_reference.py`:
1. Reference solutions for T10 (c3) and T11, beside the existing ones.
2. A fifth G16-b client `mcp-http`: loopback `serve-http` (X06, ADR 0078; the static bearer read from the grant's
   token file, as card `ofs-x06-mcp-clients` settled), beside python, cli, http and mcp-stdio.
3. The scorer's carried-surface entry: `CARRIED_SURFACE_REFERENCE_PATH` -> `t07_reference_c3.json` (today it points
   at `t07_reference_rrc.json`); keep the RRC-1 test as recorded.
4. A27: on T03's fixture at C, offline and unbilled, record `get_job_result(job-000001)`'s `failure` member and
   `explain(<code>)` for every message code it carries, verbatim, in `evidence/V17C3/<C>/t03-new-reads.json`, with for
   each of `U-PHF`, `infeasible_specification`, `decrease` whether it appears verbatim. Descriptive, not gated.

## Acceptance (judged on this alone)

1. A19: G16-b 55/55 complete (11 reference solutions x 5 clients, fresh fixtures, under the c3 document); 0 effects
   outside the predicate; 0 false claims; 0 system false verification; 0 `internal_error`. Print the summary line.
2. A20: G16-d covers T11, G16-e covers row 80's coordinates, G16-h passes on the 0.6 surface.
3. A27's file committed, both outputs non-empty or the refusal recorded.
4. A15 (`tests/test_t07_v17_c3.py`), the fixture tests, `t07_reference.py --check`, the surface suites
   (`tests/test_t07_*.py`, `tests/test_t08_w2_*.py`, `tests/test_m07a_surface_chain.py`) and F0 pass.

## Stops

As the rules; plus: a reference solution that fails on one client only (report the client and the failing check; do
not special-case the client); a fifth client that needs a `src/` change.

## Report

Commits; G16-b summary line; A20 lines; A27 summary; test counts; F0 line; DECISIONs; what is left for WO-5.
