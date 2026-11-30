# LINE07-F6F8-FR2: the v2 identity moves (F-3's certificate row, F-6's configuration hash) and F-7

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first; it
binds you). No push, no LLM session or billed call. **Never use `git stash`.** Budget about 130k context; at the cap
commit what is complete, write where you stopped in `docs/F8_DECISIONS.md`, and end. Commit named paths only, one
commit per item, trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 200 to 300 words.
Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts` and
`OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1` (as CI does); pytest-xdist is not installed (no `-n`);
run long jobs in the background through `.claude/skills/line07/run.sh <name> <command...>`.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f8`, branch `wp/F8`, HEAD bc9cb3f8 (tree clean).
Review: `docs/reviews/F6F8-slice-review.md` (F-3 line 44, F-6 line 72, F-7 line 82, ruling 1 line 150). FR1's log:
`docs/F8_DECISIONS.md` section FR1 (its F-3 stop).

## Facts established

- FR1 (0d16b5c0..bc9cb3f8) passed items 1, 2, 4 to 7: slice_e2e 8/8, F0 9/9, battery 4528 passed 0 failed. FB-04 at
  bc9cb3f8: model_version ...@1704b7a8, structural 17496c93, R0 35f4b790 (`FB04_R0_BASE`,
  `tests/test_f8_v2_route.py:363`), state b77e8241.
- FR1 stopped on F-3 by the brief: adding v1's `bounds_and_domain.<unit>.efficiency` check to the v2 certificate's
  `unit_checks` moves FB-04's R0 35f4b790 -> 71b6cdde (the certificate is inside R0); the new certificate minus that
  row equals the old exactly; FB-04 VERIFIED 36 of 39; eta 1.5 and 0.0 FAILED. The 13-line patch:
  `~/.cache/line07/fr1-f3.patch`.
- **Orchestrator DECISIONs (LINE07_DECISIONS 2026-11-30):** F-3's R0 move is accepted (v2 R0 unreleased; exactly
  decomposed; a must-fix). F-6 adopted: Proposed ADR 0065 D3 is amended so that `semantic_role`, `notes`,
  `description` of instances and connections, and `sections` bodies leave the v2 `configuration` source
  (`compile/structure_v2.py:126-162`); measured by the reviewer: a role change moves `configuration_sha256`
  31a6aa2b -> 56fd3ea8, a note -> 9e13009c. F-7 adopted: on `v2_compiled`, admission step 4 refuses a policy member
  the route does not apply (`initializer_chain`, `max_property_calls`, `recycle`, `derivative_path`,
  `linear_solver`) when it differs from `F6_COMPILED_V1`'s value, `policy_unsupported_on_route(<id>,v2_compiled)`
  with detail naming the member (`orchestrator/policies.py:201-202`, `route_admits`).

## Items (each its own commit; each identity move decomposed exactly onto the previous value)

1. **F-3.** Apply the patch; re-pin `FB04_R0_BASE` with a test that the new certificate minus the efficiency row is
   bitwise the old one (R0 35f4b790 recovered). Tests for eta 1.5 and 0.0 FAILED.
2. **F-6.** One line in ADR 0065 D3 ("Amended (SL-20 F-6): ..." naming the four members and ADR 0054 D2's
   descriptiveness rule); the `configuration` source drops them. Register FB-04's `model_version` and
   `structural_sha256` move with a test that restores the four members and gets the old values exactly. Add ruling 1
   (c)'s `model_version` clause to `tests/test_v03_semantic_roles.py`'s A31 (c) (every role `other`: `model_version`
   equal too). Tests: a changed role, note, description or section body leaves `configuration_sha256` unchanged; a
   changed member that selects rows or ids still moves it.
3. **F-7.** The step-4 refusal and its tests (each of the five members differing: refused, 0 jobs; equal to
   `F6_COMPILED_V1`'s value: admitted); `route_admits`' 24-cell table (G6) unchanged.

## Acceptance (judged on this alone)

- Each item's tests pass and fail on the old code (say how you checked).
- `run.sh fr2-e2e python scripts/slice_e2e.py --work <scratch>` ends `SUMMARY slice_e2e PASS 8/8`.
- FB-04: R0 moves only by item 1 and `model_version`/`structural_sha256` only by item 2, each decomposed; every
  `state_sha256` and every float unchanged; new values recorded in `docs/F8_DECISIONS.md` (section FR2) as the new
  G17 strings. F0 PASS 9/9; no legacy case's R0, state or verdict moves; any served-digest move registered (c_18,
  R-1083).
- 0 failed in the FR1 brief's test set (`docs/briefs/LINE07-F6F8-FR1.md`, Acceptance), run with the thread pins.
- ruff check and format --check; mypy on `src/openflowsheet`; `scripts/msg_catalogue.py check`; tree clean.

## Stops

A float or `state_sha256` moving; an identity move that does not decompose onto its previous value; F0 moving; a
legacy R0, verdict or route moving.
