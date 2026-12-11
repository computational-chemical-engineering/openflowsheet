# LINE07-W3-WO13: `{derived}` specification targets on the public route (F6-W5b2b-F2) (Opus)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
Budget about 150k context (keep reading narrow: `grep -n`, `sed -n` ranges). At the cap commit what is complete, write
where you stopped in `docs/W3_DECISIONS.md`, end. Report 200-300 words. This touches residuals and phase logic: a
`reviewer` pass follows at the package end, so log every choice as a DECISION.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3`, branch `wp/W3`, base 3bb11dfe (W3-WO8 and
W3-WO9 judged). Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH
PYTHONPATH=src:.`. Do not push. Long runs through `/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh`,
logs under `~/.cache/line07/`.

## Task

Build the route support that finding **F6-W5b2b-F2** (`docs/F6_DECISIONS.md:1670-1673`) names, which was routed to
W5b-6 (LINE07_DECISIONS:1912) and never built. The design exists: sheet C3's X-form derived specification rows were
built in `units_v2/` by W5b-2b; every C3 case so far is hand-assembled in `tests/f6/sheet_method.py` (line 447:
`material_spec(compiled.derived.get(pid) or _declared_spec(compiled, pid))`, plus the X input's kind added there).
Move what that hand-assembly does into the route:

1. `src/openflowsheet/application/v2_compiled_run.py`: `_Topology` (:312) `kinds` and `_declared_spec` (:1580) know a
   derived target's X input and its XP point, so `V2Problem.__init__` (:610, `column_nominal` from `topology.kinds`)
   no longer raises `KeyError('t_drum~x[T]')`.
2. `run_v2_compiled` turns a `StatePointRefusedError` raised at an opening into the typed refusal it carries, never
   `internal_error` (`units_v2/compile.py:362` shows the existing catch).
3. Validation and route agree: `revision_v2/validate.py:531-536` refuses every `{derived}` target as
   `construct_unavailable(derived:<id>, F4)`, yet W3-WO9's change set with `{derived: T, stream: h3}` committed
   READY_FOR_SIMULATION. Establish why (one sentence in a DECISION), and make a target the route now supports admitted
   and one it does not support refused at validation, by one rule.

Facts established: W3-WO9 (wp/W3 3e491156, `docs/W3_DECISIONS.md` W3-WO9 section; logs `~/.cache/line07/wo9-c1.log`)
built the HR case `benchmarks/w3/panel/hr/` and `tests/w3/test_row5_hr.py`: 1 passed, 17 strict xfails on W3-WO9-F1
(this defect), at every φ, after 0.1-0.3 s. Its off-route diagnostic W3-WO9-F2 (three test-side patches imitating this
fix): attempt 0 ends `BOUND_BLOCKED` after 0 iterations, residual norm 2.6e6 on row `t_drum#xform`, 25.4 s. That is
**not** yours to fix: after your fix, run `pytest -s tests/w3/test_row5_hr.py` and report what the route now gives per
φ (outcome, iterations, attempts, wall, largest row residual); if `BOUND_BLOCKED` recurs, name the variable that hits
its bound and the bound (diagnosis only, finding `W3-WO13-F<n>`). Lift a W3-WO9-F1 xfail only where the test now passes
at its registered tolerance; any other HR test stays a strict xfail, re-pointed at the finding that now blocks it.

4. **MSG-G3 defect (W3-WO8-F4).** Rendering the refusal `root_absent: FLUID root 2 is absent at T = 380.0 K, P =
   1094850 Pa` (point `D#drum`, PB-D hint, `tests/w3/test_row5_pb.py`) raises `MSG-G3: missing param 'slot'` and fails
   the whole pytest session (`messages/audit.py`, the catalogue entry it reads). Fix the entry or the call that omits
   `slot` (whichever the catalogue's contract says is wrong; a DECISION), register any catalogue digest move by the
   existing pattern, then `git revert 99e53d18` (DECISION W3-WO8-4's guard) so A6 and A10[PB-D hint] run by default
   (still strict xfails on the refusal itself, finding W3-WO8-F4).
5. **Diagnosis only, last, if budget remains: the hinted drum opens near 380 K.** Both PB hint runs (hint on `s10` at
   277.27 K, 1013250 Pa) open `D#drum` near 380 K (W3-WO8-F3 BOUND_BLOCKED, -F4 root_absent at 380.0 K), and the HR
   diagnostic also ends BOUND_BLOCKED at 0 iterations. Hypothesis to test first (cycle-start finding F3 at
   `docs/derivations/W3-cycle-start.md` §7: each unit's own `_start` branch): the flash's start ignores its inlet's
   seeded T and uses a default (search for a 380 constant or a T_seed fallback; W4b3d added a `T_seed` fallback).
   Report the code location and the value chain in one finding `W3-WO13-F<n>`; do not fix.

## Acceptance (the orchestrator judges on these alone)

- C1 Route equals hand-assembly: one existing hand-assembled C3 case in `tests/f6` (a T-mode `std.flash`; pick one,
  name it) also run through `run_v2_compiled` from a v2 revision with a `{derived}` target: same outcome and solution
  bitwise (or every difference named and below 1 ulp-relative with a DECISION). New test in `tests/f6`.
- C2 Typed refusal: a test where an opening raises `StatePointRefusedError` through the route returns its typed
  refusal code, not `internal_error`.
- C3 HR: `api solve` on `benchmarks/w3/panel/hr/revision.json` ends in a typed outcome at φ = 0.1, 0.01, 0.001 (never
  `internal_error`); the per-φ table in the report and in `docs/W3_DECISIONS.md`. `pytest -q tests/w3`: 0 failed.
- C4 No numerics move elsewhere: `tests/f6`, `tests/x08`, `tests/test_t07_*.py`, `tests/test_t08_w2_*.py`,
  `tests/test_m07a_surface_chain.py`: 0 failed; `scripts/slice_e2e.py` 8/8; `scripts/coverage_matrix.py --check`
  PASS (state the VERIFIED count; it may rise, never fall from 50); `scripts/corpus_identity.py --check` PASS (no F0
  move); any served-digest or registry pin moved is registered in the same commit by the existing pattern.
- C6 Step 4: `pytest -q tests/w3/test_row5_pb.py` with no env var: session rc 0, A6 collected (not skipped).
- C5 `ruff check`/`ruff format --check` clean on touched Python. Commits prefix `W3-WO13:`, named paths, trailers
  `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
  `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Decisions `W3-WO13-<n>`, findings
  `W3-WO13-F<n>` in `docs/W3_DECISIONS.md`.

Stops: any change to an existing VERIFIED run's numbers; any F0 move; a change to the X-form rows themselves (sheet C3
is design-approved; a defect there is a finding); a loosened tolerance anywhere.

## Report (200-300 words)

C1-C5 with counts; the validate/route rule; HR per φ; commit shas; decisions; findings; stops.
