# LINE07-F5-WO2b-3b (F5-WO2, part b, order 3 of 5, second half): the 17 cases, R6, R9, the part-c grid

Build lane, `opus-engineer` (diagnosis on the delegated route; phase logic). **Do not spawn sub-agents yourself.**
Rules: `docs/LINE07_RULES.md` on main (read it first). **Hard budget 150k context**: read by line range, never whole
files. No push. Report 200-300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08`, base **0482a069** (clean).
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`. Scratch
`~/.cache/line07/f5-wo2b3b-scratch/`. Log: a new section `## F5-WO2b-3b` in the worktree's `docs/F5_DECISIONS.md`
(read `## F5-WO2b-3a` there first, from line 1508: the route, DECISIONs 3a-0..4, findings).

## Authority

Design note on main `docs/derivations/F5-WO2b-design.md`: section 6 "F5-WO2b-3 Route" acceptance (the 17 cases) and
"Part c" (lines 199-207); section 8 R6, R9 (lines 236-252). Orchestrator rulings on main `docs/LINE07_DECISIONS.md`:
**LINE07-F5-WO2b3-split**, **LINE07-F5-WO2b3a-judged** (last entries). Not this order's: the verifier (WO2b-4: the
composed rows stay UNVERIFIED until then), admission 5.6, the matrix table and `test_check_on_the_builtin_registry`
(WO2b-5).

## Facts (3a, measured)

- Battery at 0482a069: GATE all 0 except matrix=1 (allowed) and pytest=1: 5024 passed, 2 failed, both stale tests
  (LINE07-F5-WO2b3a-judged). Log `~/.cache/line07/f5-wo2b3a.log`, script `~/.cache/line07/f5-wo2b3a.sh`.
- The 17 composed rows (wilson-ig-v2 11; pr-c1 feed, heater, mixer, sink, splitter, valve): 15 UNVERIFIED, 2 FAILED:
  wilson std.compressor `EVALUATION_ERROR` at `isen`; wilson std.heater failing `stream_point.O1`.
- Part c's prediction (note Q2): at every grid point VERIFIED-able only with VAPOR active; beta_V close to
  Sum z_light / (1 - y_NH3); no pr-c1 liquid state exists.

## Task (commits `F5-WO2b-3b: ...`)

1. **The 17 cases** run one by one through the matrix's own runner: per case status, iterations, worst residual,
   phase signature at each opened point, wall time; one table in the log.
2. **Diagnose the 2 FAILED** (compressor `isen`, heater `stream_point.O1`): name the cause with `file:line` and the
   failing numbers. A fix inside `phase/flash.py` or `material/model.py` that is inert at native and C = 1 points is
   allowed (one commit each, DECISION logged, G6 re-proved by the battery). A cause in the face, the delegate, a unit or
   the design (for example an `s` path the note did not foresee) is a STOP with numbers, not a choice.
3. **R6:** std.decanter on wilson-ig-v2: does it solve (status, residual, signature)? VERIFIED cannot be judged before
   WO2b-4; a refused or non-converged solve is a STOP.
4. **R9:** each of the 17 cases' wall time against the same unit on cubic.pr-v1 (same machine, same run). Over 10x is a
   finding with the numbers; do not build the memo (that is a separate order if needed).
5. **Part c grid** through `flash()`: z_light in {1e-5, 1e-6, 1e-7, 1e-8} (each light equal), P in {5e5, 1e6, 1.5e6}
   Pa, T in {240, 260} K (24 points). Per point: status, signature, beta_V, the prediction's beta_V, liquid lights.
   The falsifier is any point whose signature lacks VAPOR: report it, do not act on it (the orchestrator files the card).
   Commit the script under `scripts/` only if it is under 100 lines; else leave it in scratch and name it.
6. **Re-target** `tests/f5/test_flash_c1.py::test_more_than_one_component_is_refused` per LINE07-F5-WO2b3a-judged: the
   refusal stands for a `ComposedProvider` with C > 1 and no delegated face. Use a registered one if any exists, else a
   minimal test-local stub; assert the exact refusal code. Add a twin asserting wilson at C > 1 now flashes.

Edit only `phase/flash.py`, `material/model.py` (step 2), `tests/f5/test_flash_c1.py`, `tests/f5/test_delegated_route.py`,
an optional script under `scripts/`, the log. Any other `src/` edit is a STOP.

## Acceptance (judged on these alone)

- **C1.** The 17-case table in the log, every column filled.
- **C2.** Both FAILED rows diagnosed with `file:line` and numbers; each fixed (DECISION) or a STOP.
- **C3.** R6, R9 and the 24-point grid in the log as stated.
- **C4.** Battery: copy `~/.cache/line07/f5-wo2b3a.sh` to `~/.cache/line07/f5-wo2b3b.sh` (GATE tag `f5-wo2b3b`, diff
  base 0482a069, src exclusions the two files above), run through
  `/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh f5-wo2b3b bash ~/.cache/line07/f5-wo2b3b.sh` in
  the background, wait for the notice: `matrix=1` allowed, `verified_rows=0` (33 base rows byte-identical), pytest
  exactly 1 failed (`test_check_on_the_builtin_registry`, WO2b-5's), all else 0; slice 8/8; F0 PASS;
  `compiler_sha256` cfbfa5a5 unmoved unless step 2 changed `material/model.py` (then register old -> new).
- A miss is a STOP: commit what is complete, log where you stopped, report.

## Report (200 to 300 words)

Commits; C1-C4 with numbers (status counts of the 17, the two causes, R6, the worst R9 ratio, grid falsifier yes/no);
DECISIONs, findings, STOPs; tokens used.
