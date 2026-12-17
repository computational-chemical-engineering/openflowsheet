# LINE07-W3-D4-1: the enthalpy-flow trial path for cyclic v2 problems (Opus)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
Budget about 150k context (read narrow: `grep -n`, `sed -n`). At the cap commit what is complete, write where you
stopped in `docs/W3_DECISIONS.md`, end. Report 200-300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3-d41`, branch `wp/W3-D4-1`, head 1f44bd6d (wp/W3 with
rulings §15). Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.`. Do not push. Long
runs through `/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh <name> <cmd>` (one summary line; log
`~/.cache/line07/<name>.log`, PID in `<name>.pid`; name yours `d41-*`). Wait on your own job's PID, never on
`pgrep -f pytest` (it matches other agents' runs). A tests/f5 + tests/w3 run takes about 1 h wall under load.
W3-R1-5c (sonnet-implementer) works beside you in `.claude/worktrees/w3-r15c` (`verify/`, `tests/w3/test_row5_pb.py`):
touch neither. X08 work is in `.claude/worktrees/x08`: do not touch it.

## Task

Build rulings `docs/derivations/W3-round1-rulings.md` §15 (read `sed -n '812,990p'`): §15.3 (the path), **§15.4
"Design W3-D4-1 (normative)"** (lines 890-916; it is the spec) and §15.7's row **W3-D4-1**, whose scope, files and
acceptance numbers are binding. In short:

- `src/openflowsheet/numerics/newton.py`: `Problem` (class at 219) gains `trial_map: Callable[[x, d, α, trial,
  landed], ndarray] | None = None`; `_NewtonRun._line_search` (774) applies it after `point = _trial_point(...)` (def
  at 1145), with `landed = step.landing if halving == 0 else ()`. With None, today's path bit for bit. PTC and Anderson
  cores untouched. Docstrings.
- `src/openflowsheet/phase/contract.py` `attempt_problem` (801): passes the compiled problem's map.
- `src/openflowsheet/application/v2_compiled_run.py`: carriers (built once per compiled problem, in variable order;
  mass as `_mass` at 1447, fsum of M_k v_k in carried order), the map with the exact evaluation order §15.4 gives,
  `normalize_zero`, then the copy pairs from `_settles()` (786) with a source, in its order; the gate (a directed cycle
  in the material connection graph, else `trial_map = None`).
- New `tests/w3/test_w3_trial_path.py` (the unit clauses below); `tests/w3/test_row5_hr.py` (φ 0.01 xfails removed;
  φ 0.001 A16 reason re-pointed at §15.5; the `Q7` constant at 353 rewritten).
- Log `## W3-D4-1` at the end of `docs/W3_DECISIONS.md`: decisions, numbers, D4-Q1's count.

## Facts established

- The architect's falsifier `~/.cache/line07/w3d4/hpath3.py` (the path and copy pairs patched into
  `newton._trial_point`; run `python ~/.cache/line07/w3d4/hpath3.py hpath 0.1 0.01 0.001` from a worktree) was rerun
  by the orchestrator at 4258f70a, identical to the architect's: φ 0.1 CONVERGED VERIFIED 27.9 s, φ 0.01 CONVERGED
  VERIFIED 29.1 s, φ 0.001 CONVERGED UNVERIFIED 39.7 s; rcond_1 3.0669162057980016e-06, 3.669786517355115e-08,
  3.764829703141987e-10; iterations 4 / 5 / 8 (architect). Head without the path: φ 0.01 CHECKPOINT_INCOMPATIBLE,
  φ 0.001 BOUND_BLOCKED.
- Without the copy pairs (`hpath.py hpath`) the certificate catches a false success at φ 0.01 (`residual.M.mix_energy`
  1.107e-5 > 1e-6): the copy pairs are part of the design.
- "VCM C10" is the synthetic Wilson loop in `tests/f6/test_cycle_start.py` (C10 at about 412; criterion in
  `docs/derivations/W3-cycle-start.md` line 242): cyclic, so it gets the map. Its numbers are W3's own: a byte move is
  registered, not a STOP, but every C10 criterion must still hold.
- Expected base at 1f44bd6d (W3-D3-1b's and R1-6's counts combined; the orchestrator's confirming run
  `~/.cache/line07/orch-w3-4258.log` is in progress): tests/w3 96 passed, 11 xfailed; tests/f5 393 passed, 13 xfailed;
  tests/x08 18; tests/f6 555 passed, 2 skipped, 2 xfailed; tests/f4 148; surface (`tests/test_t07_*.py
  tests/test_t08_w2_*.py tests/test_m07a_surface_chain.py`) 2546 passed, 28 skipped; F0 PASS M1-M9; matrix 132/50.
  Measure your own base before your change if a count differs.
- X08's pending card (K03 §5.3 exact-target landing) will change `_trial_point`/`_bound_aware_step` on `wp/X08`; your
  hook sits after `_trial_point` and skips landed indices. Do not touch `_trial_point` or `_bound_aware_step`.
- The user's scope card (D4-3, options (a)/(b)/(c) in §15.6) is not signed yet. Build on this branch; the orchestrator
  merges into `wp/W3` only under (a) or (c).

## Acceptance (the orchestrator judges on these alone)

§15.7 row W3-D4-1, each number reported:
- Unit (hand vectors): mapped entries equal the formula bitwise; copy targets equal sources bitwise; landed and
  dm == 0.0 entries equal `_trial_point`'s bitwise; mt == 0.0 unchanged.
- Gate (D4-Q1): a counter over tests/f5, f6, x08, w3 (temporary, removed after): HR and C10 get a map; PB, X08 cells
  and every F0/matrix problem get None. Report the count of cyclic problems and name any besides HR and C10.
- HR: φ 0.1 VERIFIED, 1 attempt, ≤ 7 it., ≤ 60 s; φ 0.01 VERIFIED, 1 attempt, ≤ 7 it., ≤ 60 s, A11 to A16 [0.01] pass;
  φ 0.001 CONVERGED, 1 attempt, `UNVERIFIED` with exactly one limitation of kind `rank_limitation` `ILL_CONDITIONED`
  (report every limitation the certificate carries), rcond_1 within 1e-2 rel of 3.765e-10, A11 to A14 [0.001] and A12
  reported as measured; A17 (NC-HR) passes. Iterations beside the probe's 4 / 5 / 8.
- C10 VERIFIED with every C10 number; iterations logged.
- PB runs, X08 cells, matrix 132/50 and F0 M1-M9 bitwise; surface suites 0 failed; tests/w3, f5, f6, x08, f4 at base
  plus the named moves only.
- `ruff check`, `ruff format --check` on touched files clean; mypy on touched files: no new errors (wp/W3 carries
  pre-existing errors; diff the error lists against the base). Commits prefix `W3-D4-1:`, named paths, trailers
  `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
  `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`.

**Stops:** a VERIFIED byte of F0, the matrix, PB or an X08 cell moves; a non-HR, non-C10 cyclic problem moves outcome
or verdict; a loosened tolerance or removed case; φ 0.01 not VERIFIED on the built path (report the trace).

## Report (200-300 words)

Each acceptance item PASS/MISS with its number, D4-Q1's count, commits, decisions, findings.
