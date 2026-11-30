# LINE07-F6-S15a: ADR 0065 Amendment 6, point `inputs` (R3) and specification rows (R4), per the F6-S1 rulings

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first; it
binds you). No push, merge, tag or dispatch, no LLM session or billed call. **Never use `git stash`.** Budget about
100k context: at the cap commit what is complete, log where you stopped in `docs/F6_DECISIONS.md`, and end. Commit
named paths only, messages prefixed `F6-S15a`, trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`
and `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 200 to 300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f6`, branch `wp/F6`, HEAD 9577854d. The spec of this
work order is the ruling note `docs/derivations/F6-S1-rulings.md` (architect, 9577854d): read §2, §3 (R1 to R4),
§4, §5, §6, §7 rows R0, R1, R4, §8 gates G1, G3 (a), (g), G4. Build log `docs/F6_DECISIONS.md` (F6-S1-1..9). Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`. Another agent works in the f5
worktree: do not touch it.

## Task

1. **Commit 1 (docs only, isolated): R0.** Apply §5 to `docs/adr/0065-F6-unit-model-framework.md` exactly as its
   edit list says (it amends several places: the header's Amends list, D2, D3, D4 text, and adds the Amendment 6
   section); the ADR stays Proposed. Add DECISION entries to `docs/F6_DECISIONS.md`: F6-S1-2 confirmed (R1),
   F6-S1-5 superseded by R2 (lands in SL-17), F6-S1-6 ruled (R3), specification rows ruled (R4).
2. **R1 of §7 (R3 `inputs`):** `schemas/model-manifest-v2.schema.json` (closed source objects), `units_v2/manifest.py`
   rules, `compile._point_inputs` per entry with the slot-kind check.
3. **R4 of §7 (specifications):** `material/vid.py` `p` shape (0 or 1 index), `tests/f2/vid_parse.py` and E-F2-5's
   generator extended, `SpecificationRow(id, target, kind, value)` in `units_v2/types.py`, resolution and refusals in
   `units_v2/binding.py`, lowering in `compile_units(..., specifications=())`.

## Acceptance (judged on this alone)

1. Gates **G1**, **G3 (a)** and **(g)**, **G4** of §8 as written (numbers printed; G1 and G4 may use a minimal probe
   revision until SL-15 builds FB-04's units: say which).
2. `tests/f6` passes; the probe-unit problems keep every value and Jacobian entry bitwise (`test_compile`'s 336).
3. F0 PASS (nine checks); surface suites, `tests/f2`, `tests/f4`, `tests/f5`, `tests/f6` pass (once in full after the
   last change); registry/catalogue moves registered (I8). **The manifest schema may be embedded in the served list:
   measure it first; if the served digest moves, stop and ask** (next free: R-1080; c_16 is reserved for Amendment
   10's form). ruff, ruff format --check, mypy clean. Tree clean.

## Stops

As the rules; plus: an F0 move; a served-digest move (ask); a probe value or Jacobian entry changing; a ruling that
the code cannot meet as written (report it; do not reinterpret).
