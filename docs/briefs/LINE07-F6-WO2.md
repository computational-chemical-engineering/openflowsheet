# LINE07-F6-WO2 (SL-06): per-side admission, the matrix skeleton, the built-in semantic roles (ADR 0065 WO2; E-F6-3)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first; it
binds you). No push, merge, tag or dispatch, no LLM session or billed call. Budget about 120k context: at the cap
commit what is complete, log where you stopped in `docs/F6_DECISIONS.md`, and end. Commit named paths only, messages
prefixed `F6-WO2`, trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 200 to 300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f6`, branch `wp/F6`, HEAD 26d8484c (F6-WO1 PASS;
read `docs/F6_DECISIONS.md` first, WO1-1 to WO1-7 and the semantic_role stop). Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.`.

## Specification

- ADR `docs/adr/0065-F6-unit-model-framework.md`: the Work orders row 2 (:500: `units_v2/admission.py`;
  `scripts/coverage_matrix.py`, verdict table only; the Amendment 10 request form), E-F6-3 (:432), the coverage
  matrix paragraph (:347), the `semantic_role` paragraph (:325-327), new catalogue codes (:487-490). ADR 0060 D5 is
  the per-side verdict E-F6-3 compares against. Read ADRs by section.
- The slice note `docs/derivations/LINE07-slice.md` §4 row SL-06 (acceptance `tests/f6/test_admission_sides.py`;
  `scripts/coverage_matrix.py` verdict table).
- **Carry from F6-WO1 (orchestrator's ruling, `docs/LINE07_DECISIONS.md` 2026-11-30 "SL-03"):** register the 18
  built-in `semantic_role` descriptors here (ADR 0065:325: the v1 enum's fourteen values (ADR 0054) plus `utility`,
  `controller`, `shaft`, `relief_device` (ADR 0062 D11)); payload `{description}`, one neutral sentence each from
  ADR 0054's enum meaning and ADR 0062 D11; descriptive only (no code reads them; ADR 0054 D2). This moves
  `registry_sha256`: register the move under I8 (old and new hash in `docs/F6_DECISIONS.md`). A served-digest move:
  **stop and ask** the orchestrator for the register number and chain link id before adding a link. An F0 move is a stop.

## Acceptance (judged on this alone)

1. `tests/f6/test_admission_sides.py`: E-F6-3: over the full `admission_matrix`, every single-side verdict equals ADR
   0060 D5's bitwise (same list; print the count); a two-side probe admitted per side and refused naming the failing
   side; `semantic_role_mismatch` triggered and catalogued.
2. `scripts/coverage_matrix.py` writes the verdict table (one summary line; log in a file) and has a `--check`.
3. The 18 descriptors registered; registry move logged; their descriptions listed in the log for the F6 review.
4. F0 PASS (nine checks); surface suites (`tests/test_t07_*.py`, `tests/test_t08_w2_*.py`,
   `tests/test_m07a_surface_chain.py`), `tests/f6`, F1/F2 tests pass; ruff, ruff format --check and mypy clean on
   touched files. Tree clean.

## Stops

As the rules; plus: an F0 move; a served-digest move (ask first); a verdict that differs from ADR 0060 D5's (report
the cell and both verdicts; do not adjust either).

## Report

Commits; per acceptance item the line with numbers; registry/digest moves; F0; DECISIONs; what is left.
