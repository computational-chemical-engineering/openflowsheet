# LINE07-V17C3-FR: fix round on wp/V17C3 (build review 4f41e9f0)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first; it
binds you). No push, merge, tag, workflow dispatch, **no LLM session, canary, campaign session or billed call**. Never
read or touch `~/.config/procsim/`; never copy the V17 login token (R-116). Budget about 150k context: at the cap
commit what is complete, log where you stopped in `docs/V17C3_DECISIONS.md`, and end. Commit named paths only,
messages prefixed `V17C3-FR`, trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 200 to 300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/v17c3`, branch `wp/V17C3`, HEAD 4f41e9f0. Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.`. **No edit under `src/` or to
`pyproject.toml`**. Read the review `docs/reviews/V17C3-build-review.md` whole; it is your specification.

## Do

1. **Must-fix F-1** as the review states: P1 under `v17-c3` reads a committed attestation line
   (`V17C3 P1 VERIFIED: <card id>`, P4's pattern; v17-c2's FRANK_APPROVAL) that the orchestrator commits after the
   Decision Desk verifier prints VERIFIED; a test that goes through the real `require(C3)` (no stub): not met without
   the line, met with a test line in a temporary copy.
2. **Must-fix F-2** as the review states: the client version in the canary record names; `client.version` passed to
   P7 and checked against the records; under the fallback rule the named failing record must exist; tests for the
   primary and the fallback path (offline, records synthesized in a temp dir).
3. **Should-fix F-3, F-4** as the review states (with tests); **F-5**: update `docs/derivations/release-procedure.md`
   line ~454 and the `scripts/m07a_rc.py` docstrings to the document-derived count (40 under rrc/c2, 55 under c3).
4. **Errata 1a to 1d** into `docs/derivations/V17-c3-registration.md`: a section "## Errata (build review 4f41e9f0)"
   with the four rulings as the review words them (1a FX-14; 1b refused outside call reported as an attempt; 1c the
   double match by session task, and add `free` to the T11 judged entry if the code/document lacks it (if adding it
   changes `t07_reference_c3.json`, regenerate through `--emit-c3`, keep `--check` passing, and report the new
   sha256); 1d `mcp-http` in-process). Apply notes F-6 to F-9 where they need a line; list the rest as not applied.

## Acceptance (judged on this alone)

The new tests pass; the full V17 set (`tests/test_t07_v17*.py`, c3, harness, fixtures, reference) passes; A15 still
60/60; `t07_reference.py --check` passes; the surface suites (`tests/test_t07_*.py`, `tests/test_t08_w2_*.py`,
`tests/test_m07a_surface_chain.py`), the rc-record tests touching `m07a_rc`/`t08_rc`, and F0 pass. Report each F-n:
fixed where, with the test that shows it.
