# LINE07-F5-S2b (SL-13): the attempt loop of `phase/contract.py` and the C = 1 indicators (split of ADR 0064 WO3/WO4)

Build lane, `opus-engineer` (reviewer-adjacent: phase logic, the reopen rule). **Do not spawn sub-agents yourself.**
Rules: `docs/LINE07_RULES.md` (read it first; it binds you). No push, merge, tag or dispatch, no LLM session or billed
call. **Never use `git stash`.** Budget about 150k context: at the cap commit what is complete, log where you stopped
in `docs/F5_DECISIONS.md`, and end. Commit named paths only, messages prefixed `F5-S2b`, trailers
`Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 200 to 300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f5`, branch `wp/F5`, HEAD 47a89dcf (F5-S2a; F5-S1:
`phase/` at C = 1, `material/point_eval.py`, MaterialModel `open()`/`signature()`; F4 through FR1). Read
`docs/F5_DECISIONS.md` first (S2a-1..6, S1-1..6). Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH
PYTHONPATH=src:.:scripts`. Another agent works in the f6 worktree: do not touch it.

## Specification

- The slice note `docs/derivations/LINE07-slice.md`: decision **D-S2** (§3, lines ~71-78: one EO solve driven by
  `phase/contract.py`, which owns the attempt loop and calls `numerics/newton.py` on the whole compiled problem; not
  through `orchestrator/region.py`); D-S4 (the `zero_flow_form` coordinate in the attempt signature; its dormant value
  refused until W4b); §4 row SL-13 and its detail bullet (lines ~185-188: signature = tuple in plan order of
  (coordinate, point or instance, value rendering) over `phase_set` and `zero_flow_form`; opening by ADR 0064 D4 at
  the initializer's state; screens with `phase/indicators.py` at C = 1 in closed form, iota = (g_absent -
  g_active)/RT at the point's T, P; closure by stability at the converged state; adjacency and reopen per ADR 0005
  D2 to D7; may import generic helpers of `orchestrator/phase_contract.py` without editing them); §9 risk 3 (the
  signature-dependent Jacobian: this WO's toy reopen problem is its falsifier).
- ADR `docs/adr/0064-F5-phase-equilibrium.md` D3, D4, D5 (indicators) and ADR 0005 D2 to D7 (read by section).
- F5-S2a's `contract_dispatch.v2_compiled_refusal` and `DISCRETE_COORDINATES`; `phase_set` moves to `implemented`
  here, which moves `registry_sha256`: register it (I8). A served-digest move: **stop and ask** (next free R-1080 is
  reserved for SL-11 if it needs one; ask for yours). An F0 move is a stop.

## Acceptance (judged on this alone)

1. `tests/f5/test_contract_v2.py`: a hand-built problem (P_O - P_spec = 0 and one PS point) started at P_O = P_I opens
   {VAPOR}, reopens to {VAPOR, LIQUID} by adjacency, converges; the attempt records rendered (print them); a mutation
   (adjacency disabled) fails to converge or fails closure.
2. `phase/indicators.py` at C = 1 tested against the closed form; the reopen uses it.
3. Newton on the reopened problem: the Jacobian's structure change between attempts handled (risk 3), with the
   iteration counts per attempt printed.
4. F0 PASS (nine checks); E-F5-1 still passes (`tests/f5/test_dispatch.py`); surface suites, `tests/f4`, `tests/f5`
   pass (once in full after the last change); registry move logged; ruff, ruff format --check, mypy clean. Tree clean.

## Stops

As the rules; plus: an F0 move; a served-digest move (ask); a need to edit `orchestrator/region.py`,
`orchestrator/phase_contract.py` or `material/point_solve.py`.
