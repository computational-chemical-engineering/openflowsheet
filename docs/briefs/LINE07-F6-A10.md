# LINE07-F6-A10: `check_admission`'s per-side request form (ADR 0065 D5, Amendment 10) as chain link c_16

Build lane, `opus-engineer` (served surface, frozen interface by ADR). **Do not spawn sub-agents yourself.** Rules:
`docs/LINE07_RULES.md` (read it first; it binds you). No push, no LLM session or billed call. **Never use `git
stash`.** Budget about 150k context; at the cap commit what is complete, write where you stopped in
`docs/F6_DECISIONS.md`, and end. Commit named paths only, trailers
`Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 200 to 300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f6`, branch `wp/F6`, HEAD d3178da3. Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.`. The served digest at HEAD is D_15
(`59eba35f...`, `scripts/m07a_rc.py`; F4's c_15 from wp/F5). Allocated: **R-1079, chain link c_16**. Next free after
yours: R-1080 (do not use it).

## Task

ADR 0065 D5 (`docs/adr/0065-F6-unit-model-framework.md:189-201`) and the Amendment 10 line (:28):
`check_admission` accepts `{unit, sides: {<side>: {method, definition}}}` beside ADR 0060 D11's two forms (`pair`,
`revision`). The orchestrator's ruling (LINE07_DECISIONS "wp/F6 merges wp/F5 (73538cb8)", binding):

1. The request gains a third member of the "exactly one of" set; the new form is `{unit, sides: {<side>: {method,
   definition}}}` with `unit`, `method`, `definition` as `EXTENSION_ID`. No `unit_version`, no per-side
   `method_version` (the ADR names none).
2. The verdict is one combined report (`AdmissionReport`, `application/inspection_types.py:340`) from
   `units_v2/admission.py:55` `admit_sides`; it refuses with the first failing side in manifest order as
   `capability_missing(<unit>, <method>, <clause>)` with `params.side`. No `side` member is added to `AdmissionPair`;
   no existing response byte changes. Sides that do not match the unit's manifest sides: a typed `invalid_request`
   (not the bare `ValueError` `admit_sides` raises; catch and map it at the application layer).
3. A unit without `sides` sent in the new form with `{"main": {...}}` gives exactly the pair form's verdict (E-F6-3's
   bitwise rule); test it.

Anchors: request schema `application/operations.py:244` (`CHECK_ADMISSION_REQUEST`); implementation
`application/capabilities.py:350` (`admission_report`, pair/revision dispatch); `application/validation_service.py:257`,
`application/local.py:751`, `application/contract.py:234` (signatures); CLI `application/cli.py:775-817` (add
`--side SIDE=METHOD[:DEFINITION]` only if it is a few lines; otherwise log a DECISION leaving the CLI on the two old
forms); `units_v2/admission.py` (`admit_sides`, `side_ids`).

Out of scope: Amendment 10's `list_capabilities` part (v2 port and parameter schemas from the manifest): not part of
this link; log it as DECISION A10-x "to F6 widening (WT)" and carry on.

## Registering the move (c_15 is the recipe: wp/F5 88a116c0, LINE07_DECISIONS "wp/F5 merges wp/F4; link c_15")

`scripts/m07a_rc.py` link c_16 and its strip; a new `tests/f6_schema_support.py` with `without_f6` (removes exactly
the new `sides` member and restores the old "exactly one of" text, if any); `tests/test_t08_w2_surface_digest.py`
constant `F6_SERVED_SHA256`-style naming as the existing F4/F5/F8 constants, and the decomposition test (strip takes
D_16 back to D_15 exactly); `tests/test_m07a_surface_chain.py` link tests; `tests/test_x06_mcp_http.py` pin; the
R4-G3 row if it moves; `test_t07_q26` inventory if it moves; `## R-1079` in `docs/decision-register.md` naming ADR
0065 D5 and Amendment 10. Log D_16 and every moved hash in `docs/F6_DECISIONS.md`.

## Acceptance (judged on this alone)

1. Tests for the new form: admitted two-side unit; refusal with `params.side` = first failing side in manifest order;
   wrong side set -> `invalid_request`; one-side unit in the new form bitwise equal to the pair form; the request
   schema refuses two forms at once. Through `LocalApplication` and the MCP/HTTP path (one each).
2. D_16 logged; the strip takes D_16 back to D_15 exactly; no response byte of the two old forms moves (the existing
   check_admission tests pass unchanged).
3. Surface suites (`tests/test_t07_*.py`, `tests/test_t08_w2_*.py`, `tests/test_m07a_surface_chain.py`),
   `tests/test_x06_mcp_http.py`, `tests/f4 tests/f5 tests/f6`, `tests/test_t05b_literal.py`, F1 admission tests: 0
   failed. F0 (`scripts/corpus_identity.py --check`) PASS, nine checks. ruff and ruff format clean on touched files.
   Tree clean.

## Stops

As the rules; plus: any existing response byte of `check_admission` moving; a digest other than D_15 and D_16
appearing; F0 moving; the registry or catalogue hash moving (the new form adds no message code: `capability_missing`
and `invalid_request` exist; if a new code seems needed, stop).
