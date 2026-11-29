# LINE07-V0: register the V17 agent campaign `v17-c3` on the 0.6 surface

Design lane, `specifier`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first; it
binds you). Write documents only: no code, test, harness, fixture or record edit; no billed run, no session with an
LLM, no push. Never read or touch `~/.config/procsim/`; never copy the V17 login token (R-116). Budget about 200k
context: if you near it, commit what is settled, write which questions remain, and stop. Report at most 30 lines.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/v17c3`, branch `wp/V17C3` (from main 11da877b, which
carries the 0.6.0 surface: F1, F3, F2, F8 WO1-WO3/WO5, X06). Commit named paths only, messages prefixed `V17C3`,
trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`.

## The question

The user, 2026-11-29: "Carrying v17-c2 for 0.6.0, with v17-c3 the first item for 0.7. Make sure it is done then."
`v17-c2` (2026-09-28, the 0.1 surface, `claude-sonnet-5`, Claude Code 2.1.283, 30 sessions, 25/30, CP lower 0.681,
cost about 9.65 USD; G17 MET, `docs/reviews/T07-verdicts.md`) has been carried through 0.5.0, 0.5.1 and 0.6.0; 0.7.0
must not carry it. Write the preregistration of `v17-c3` so that the build lane can adapt the harness and the user can
sign the billed campaign on one card. Decide, each with its reason:

1. **Surface coverage.** The 0.6 surface additions (roadmap "### 0.7", the V17 bullet): F1's 2 and F3's 5 tools,
   X06's 9 tools and the ChangeSet `branch` member, F2's v2 revisions and quantity kinds, F8's replay-report members,
   the changed `commit_change.md`, `preview_change.md`, `check_admission.md`. For each: covered by an existing task
   (T01 to T10, re-pinned), by a new task, or excluded with a reason. Locate the served tool list and descriptions on
   main (the served-interface digests in `tests/test_t08_w2_surface_digest.py`, `tests/test_m07a_surface_chain.py`;
   ADR 0078 for X06; ADR 0062 for F2; ADR 0067 for F8).
2. **Comparability with v17-c2.** Which tasks stay byte-identical in prompt, fixture and oracle so that a change in
   result is attributable to the surface, and which must change because the surface did. State whether `v17-c3` is
   judged alone (as R-115 judged `v17-c2`) and that no combined rate is formed (R6.7 (5)).
3. **Threshold, session count, order**: keep G17's gate (v17-c2: at least 24/30, zero-gated counters at 0) unless a
   new task changes the denominator; then register the new numbers before any run.
4. **Agent configuration** (§8, R-113): the model pin (v17-c2's `claude-sonnet-5`; is it still served, and if not,
   what replaces it and what that does to comparability), the Claude Code version, isolation (R-116, R6.6), the
   transports (§9; X06 adds MCP over HTTP with a static bearer, card `ofs-x06-mcp-clients`: in or out).
5. **Fixtures, references, oracles and preflight** (§4.2, §13, §14, R6.8, R6.9): what changes for the 0.6 surface,
   and the build-lane work orders that follow (harness `benchmarks/t07/v17/{harness,fixtures,reference,scorer,
   preflight,export}.py`; records `benchmarks/t07/v17/runs/`), each with an acceptance check.
6. **The spend**: session count times v17-c2's cost per session, as an estimate for the user's card.

## Facts and anchors

- Authority: `docs/derivations/T07-v17-tasks-spec.md` (2272 lines; read by section, `grep -n '^#'`): §4 common
  definitions, §5 the ten tasks, §6 payloads, §7 scoring, §8 agent configuration, §9 transports, §13 assertions, §14
  reference generator, ruling rounds 3 and 5, Amendment R6 (R6.0 to R6.9, how v17-c2 was preregistered). Register
  R-111 to R-116 (`docs/decision-register.md`, search "## R-11"). v17-c2's run facts: `docs/T07_DECISIONS.md` (search
  "v17-c2 started"). Verdict form: `docs/reviews/T07-verdicts.md`.
- The campaign runs at the v0.6.0 tag (expected 2026-11-29/30; `main` at 11da877b has the same surface).
- No V17 campaign has driven F1, F3, X06, F2 or F8's surface additions.

## Deliverable

`docs/derivations/V17-c3-registration.md`: header (authority, date, what it amends in the T07 spec), the six decisions
above, the task table (task, changed or unchanged, surface it exercises), numbered assertions `V17C3.A1...` for the
manifest and tests, the build-lane work orders with acceptance checks, register entries (text; numbers assigned at
merge), "What this does not establish", and open questions each with a recommended default. Commit only that file.

## Stops (report rather than choose)

A task oracle that the 0.6 surface makes uncomputable without a new derivation you cannot finish in budget; a choice
that would ease a task relative to v17-c2 (R-115: none eases a task); anything needing a billed run to decide.

## Report (at most 30 lines)

The coverage table in short; tasks changed or new; threshold and session count; model pin and its comparability
consequence; the work orders (one line each); the spend estimate; open questions with defaults; the commit sha.
