# LINE07-F6-W4b2c (W2): X08.A18 (MG-LL) through compiled units; F6-W4b2b's battery

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
**Hard budget 100k context.** No push. Report 150 to 250 words. Read narrowly (`grep -n`, `sed -n`); do not read whole
test files; read the one test you copy.

F6-W4b2b (wp/X08 f77afc88..1383c9ca, brief `docs/briefs/LINE07-F6-W4b2b.md`) built per-slot amounts on
`PointEvaluation`, framework routed rows in `V2Problem` and a compiled routed-drum probe; its C1, C3, C4, C5 passed and
the orchestrator's spot-check at 1383c9ca passed (`test_routed_compiled.py`, `test_structure_v2.py`,
`test_routing_probes.py`, `test_zero_flow_swap.py`: 24 passed). It stopped at the context cap with **C2 not started**
and the full battery not rerun after DECISION F6-W4b2b-5. This order finishes exactly those two things.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08` (head 1383c9ca, not pushed).
Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`. No other agent runs.
Edits: test-only files under `tests/f6/` (and `tests/f5/x08_methods.py` only if a helper is missing there). No change
under `src/` unless C2 cannot run without one; then record it as a DECISION with the reason and keep it minimal.

## Read

- `docs/F6_DECISIONS.md` section `## F6-W4b2b` (`grep -n 'F6-W4b2b' docs/F6_DECISIONS.md`), above all "Where this
  order stopped" (the recipe: a `NativeProvider` over `x08_methods.mg()` with phase models VAPOR, LIQUID; a lock or
  test-only `MaterialModel` whose substream masses are MG_M, since the router's rho = 1/v uses the point's masses;
  `probe_routed_units.Drum` with `D = Routing("drum", None, ("light", "heavy"))`, z (0.4, 0.6), 300 K, 1e5 Pa).
- `docs/derivations/X08-decanter-registration.md`: MG-LL (line 79), X08.A18 (230-231).
- The C1 test in `tests/f6/test_routed_compiled.py` (the pattern to copy) and `tests/f6/test_routing_probes.py`'s MG-LL
  test (the hand-built precedent, numbers and mutation).

## Task (one commit each, `F6-W4b2c: ...`; DECISIONs F6-W4b2c-n in `docs/F6_DECISIONS.md`)

1. C2 through the compiled route, with the slot-ordinal mutation control.
2. The battery once, at the end, through `/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh x08-w4b2c
   <cmd>` (copy `~/.cache/line07/x08-w4b2b.sh` to `x08-w4b2c.sh`; run ruff first).

## Acceptance (judged on these alone)

- C2 (X08.A18 through compiled units, `V2Problem`): LIQUID.2 (744.76 kg/m³) -> `light`, LIQUID (1094.35) -> `heavy`;
  densities within 1e-8 relative of the hand-built probe's values; the routed port amounts equal the slots' n sums
  within the row tolerance; the mutation (route by slot ordinal) sends LIQUID to `light` and the test catches it.
- C6 (F6-W4b2b's, unchanged): `tests/f4 tests/f5 tests/f6 tests/test_f1_*.py tests/test_f2_*.py tests/test_f3_*.py
  tests/test_f8_*.py tests/test_t07_*.py tests/test_t08_w2_*.py tests/test_m07a_surface_chain.py` pass with 0 failed
  (strict xfails F5-W2a4-1, F5-W2d-F1, F5-W2d2-F2 stay); `python scripts/slice_e2e.py` SUMMARY PASS 8/8; registry,
  records, coverage matrix, message catalogue and `scripts/doc_pages.py --check` clean; F0
  `scripts/corpus_identity.py --check` PASS; `ruff check .` and `ruff format --check .` clean;
  `git diff 7552dc52 -- src/openflowsheet/verify/` empty.

## Report

Commits; C2 numbers; battery counts and log path; DECISIONs and findings; tokens used.
