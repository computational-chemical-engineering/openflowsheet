# LINE07-F6-W4b2 (W2): port routing of phases (ADR 0065 D9), E-F6-10 (b to d, f, g)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
**Hard budget 150k context** (W2 agents ran 146-265k; W4b1 about 175k): at the cap commit what is complete, write in
`docs/F6_DECISIONS.md` where you stopped, end. Items are ordered by priority; drop from the end, never from the
acceptance runs. No push. Report 200 to 300 words. Read narrowly (`grep -n`, `sed -n`); read by function
(`grep -n '^def \|^    def '` gives the map). Do not read whole test files; read the one test you copy.

F6-W4b (X08 §12 row 6) is split in three (DECISION LINE07-W4b-split, `docs/LINE07_DECISIONS.md` 2026-12-05).
W4b1 (done, e9c1395f) built the zero-flow swap. **W4b2** (this): port routing of phases, the `phase_routing`
coordinate, and the per-trial dormancy screen (finding F6-W4b1-F3, routed here by DECISION LINE07-W4b1-routing).
W4b3 (not yours): reactivation (D8), the per-opening no-read rule (`state_point_raw`), Q5.A8 at C > 1, sheet C4
(F6-W4b1-F1), std.feed/std.turbine's E-F6-9 run.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08` (head e9c1395f, or the commit
holding this brief, not pushed). Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH
PYTHONPATH=src:.:scripts`. No other agent runs. Edits in `src/openflowsheet/units_v2/` (a new `routing.py` for the
router, `compile.py`, `types.py` only if needed), `src/openflowsheet/application/v2_compiled_run.py`,
`src/openflowsheet/phase/contract.py` (the routing coordinate's opening and closure; the dormancy screen), test-only
probe units under `tests/f6/` (beside `probe_units.py`, `probe_forms.py`), new tests under `tests/f6/`.
`src/openflowsheet/verify/` and the v1 orchestrator are read only. `std.flash` is not built here (W5b).

## What is binding (read these lines only)

- ADR 0065 (`docs/adr/0065-F6-unit-model-framework.md`): **D9 (272-288)**; E-F6-10 (506-513); D3 (131-174) only for
  "what moves `model_version`".
- `docs/roadmap/foundation-rulings.md`: **Q4.R13 (688-700)**, Q4.R9 (627-645), **Q4.A16 (815-827, the ten vectors
  and mutation controls, verbatim)**, Q4.A12 (756-760: read for (c)/(d) only; its `std.flash` path is W5b's).
- `docs/derivations/X08-decanter-registration.md`: PR-INV (113-120), MG-LL (79), **X08.A16, A18, A19 (223-232)**.
  X08.A17 (E-F6-10 (e), PR-LL in `std.flash`) is W5b's: not here.
- ADR 0064 D3 (`grep -n '^### D3' docs/adr/0064-F5-phase-equilibrium.md`, that section only): the screen (dormancy
  agreement per trial) and closure semantics.
- ADR 0005 cycle rule (`grep -n -i 'cycle' docs/adr/0005*.md`, the rule only).

## Code anchors

- Manifest grammar is there: `units_v2/manifest.py:271` (validation of `phase_routing`), fixtures
  `tests/f6/fixtures/manifest-v2/valid/flash-point-routing.json:167`. `UnitDeclaration.routing`
  (`units_v2/types.py:143`, document 175); `std/__init__.py:133, 226` (empty today). Nothing routes yet.
- Points: `units_v2/points.py` `PointHandle.amount` 131, `amount_weighted` 153, `slots` 122.
- Character: `phase/multiphase.py:1404-1439` (Q4.R3 labels, characters `liquid_like`/`vapour_like` from π);
  `methods/cubic_pr.py:465 _character`.
- Contract: `phase/contract.py` `adjacent` 183, `select_restart` 192, `CompiledProblem` protocol 205-245 (W4b1 added
  `zero_flow_form`, `open_forms`, `swapped_rows`), `_Run.screen` 351, `converged` 405, `_zero_flow_closure` 441,
  `_open` 569, `_open_forms` 589, `_reopen` 602. **W4b1's zero-flow coordinate is the pattern to copy**
  (DECISION F6-W4b1-5 in `docs/F6_DECISIONS.md`: closure order, restart through `decide`, cause string).
- `application/v2_compiled_run.py`: `zero_flow_form` 384-396 (per-x coordinate), the problem class.
- v1 precedent (read only): `verify/table.py:180 _routing`, `verify/saturation.py:222 split_route`.

## Facts

- At e9c1395f: battery 4596 passed, 28 skipped, 1 deselected, 3 xfailed (strict F5-W2a4-1, F5-W2d-F1, F5-W2d2-F2),
  0 failed (`~/.cache/line07/x08-w4b1.log`); slice_e2e 8/8 (`~/.cache/line07/x08-w4b1-slice.log`); F0 PASS;
  `compiler_sha256` 045418ae.
- No catalogued code `routing_order_changed` yet (`grep -rn routing_order_changed src` is empty); W4b1 used the
  catalogued `kernel_disagrees(<instance:form>, <value>)` as its closure cause rather than add a code. D9 and Q4.R13
  name `routing_order_changed(<unit>)` explicitly: add it to `messages/catalogue/refusals.yaml` (and whatever the
  catalogue's generator/`--check` needs), unless the catalogue rules forbid a new code in a WO (then reuse
  `kernel_disagrees(<unit>:routing, <rendering>)` and record why).
- PR-INV numbers: ρ_oil 840.870... < ρ_aq 847.604... at 300 K; ρ_oil 818.956... > ρ_aq 810.078... at 360 K;
  |Δ ln ρ| 0.0080 and 0.0109; T_x the tie (registration line 114).
- Defaults (record each as a DECISION F6-W4b2-n in `docs/F6_DECISIONS.md`; one commit each where separable):
  (i) **Router** `units_v2/routing.py`: a pure function of the declaration's routing entry and the active phases
  (id, family, character, q, mass density) returning port -> phases and the `near_threshold` flags, exactly Q4.R13.
  No property calls inside.
  (ii) **The assignment is an opening coordinate**, not part of the declaration: computed at each opening from the
  opening state's phases (their characters fixed with it, Q4.R9), fixed for the attempt. The declaration digest and
  `model_version` do not move with the assignment (test, as W4b1's C1). The routed outlet ports' rows read the
  assigned phases' amounts (`amount`, `amount_weighted` for h); a port with no phase is dormant and W4b1's zero-flow
  form/label machinery applies. Whether the framework emits routed-port rows or the unit's code receives the
  assignment: your premise check decides; prefer the framework emitting them (units cannot route wrongly).
  (iii) **Closure**: recompute groups and liquid-group order at x*; a difference closes the attempt with cause
  `routing_order_changed(<unit>)` and the controller opens the adjacent assignment (one transposition of
  density-adjacent liquid-group phases, or one fluid phase moved between the groups), restart through `decide` as
  the zero-flow closure does; the cycle rule as ADR 0005. Order in `converged`: zero-flow, routing, phase, swapped
  row (state yours if different, with the reason).
  (iv) **Flags**: τ_char = τ_ρ = 1e-6, band 10 τ, attached to the run's record (ADR 0007 D2.4's `near_threshold`);
  inside the vapour group nothing is ordered or flagged.
  (v) **Screen (F6-W4b1-F3)**: ADR 0064 D3's per-trial dormancy agreement for `zero_flow_form`, in `_Run.screen` beside
  the phase screen: a trial whose recomputed form differs from the opened one is rejected as a phase-screen
  rejection is. Routing gets no per-trial screen unless D9 or ADR 0064 D3 requires one (they name closure only); say
  which you read.

## Not this work order

Reactivation (D8), `state_point_raw`, Q5.A8 at C > 1, sheet C4, std.feed/std.turbine E-F6-9 (W4b3). `std.flash`,
`std.decanter`, E-F6-10 (e), Q4.A12's supercritical `std.flash` path, §4.10's table (W5b, X08-WO2). The v1 route,
`verify/`. Any closed record of `docs/F5_DECISIONS.md` or `docs/F6_DECISIONS.md` (do not reopen; parked findings
stay parked).

## Task (one commit each, `F6-W4b2: ...`, DECISIONs F6-W4b2-n in `docs/F6_DECISIONS.md`)

0. Premise check (no code, at most ~10k tokens), F6-W4b2-1: (a) where a v2 point exposes per-phase character, q and
   mass density at a state (or how to compute them from the point's method block without a new property path);
   (b) how outlet port rows of a unit are built today and where a routed assignment can enter per opening without
   moving the declaration (W4b1's `CompiledUnitsV2.labels`/`open_forms` is the precedent); (c) how a `single`-method
   (cubic PR) point with two FLUID slots and a `split` point with VAPOR/LIQUID slots both fit one router input.
   A premise that fails: record it, take the smallest consistent reading, carry on; stop only if D9 cannot be built
   without a design ruling (then write the question and end).
1. The router (default i) and X08.A19: Q4.A16's vectors (1) to (10) and its mutation controls, verbatim, as a
   table-driven test of the pure function.
2. The assignment at opening and the routed rows (default ii).
3. Closure, adjacency and flags (defaults iii, iv); the catalogue code.
4. Probes: a T3 probe `{vapor: vapor, light_to_heavy: [light, heavy]}` on `cubic.pr-v1` W/HO with a T specification
   (X08.A16), and a D probe `{vapor: null, light_to_heavy: [light, heavy]}` on MG (X08.A18), test-only.
5. The screen (default v).

## Acceptance (judged on these alone)

- C1 (X08.A19, E-F6-10 (g)): Q4.A16's ten vectors pass exactly; each named mutation control fails as Q4.A16 states.
- C2 (X08.A16, E-F6-10 (b), (d)): PR-INV through the T3 probe: at 300 K FLUID -> `light`, FLUID.2 -> `heavy`; at
  360 K warm-started, the first closure is `routing_order_changed(<unit>)`, the adjacent transposition opens and
  closes with FLUID -> `heavy`, FLUID.2 -> `light`; no `near_threshold` at either; densities within 1e-8 relative of
  the registration; at T_x the pair is flagged `near_threshold`. Report the attempt count.
- C3 (X08.A18, E-F6-10 (f)): MG-LL through the D probe: LIQUID.2 (744.76 kg/m³) -> `light`, LIQUID (1094.35) ->
  `heavy`; mutation (route by slot ordinal) sends LIQUID to `light` and the test catches it.
- C4 (E-F6-10 (c)): a single FLUID phase on a probe routes as Q4.R9 (`liquid_like` -> first liquid port,
  `vapour_like` -> `vapor`), the other outlet dormant with its label; or, if no registered state gives a lone FLUID
  phase without `std.flash`, a router-level test plus the reason recorded.
- C5: the assignment moves neither the declaration digest nor `model_version` (bitwise, two assignments compared);
  the screen rejects a trial that flips a form (a test) and the W4b1 closure tests still pass.
- C6: unchanged where not in scope: `git diff e9c1395f -- src/openflowsheet/verify/` empty; `tests/f6/test_no_read.py`
  and `tests/f6/test_zero_flow_swap.py` pass; no served digest moves unless registered the `without_<pkg>` way
  (`tests/test_t08_w2_surface_digest.py`); a moved `compiler_sha256` is stated.
- C7: `tests/f4 tests/f5 tests/f6 tests/test_f1_*.py tests/test_f2_*.py tests/test_f3_*.py tests/test_f8_*.py`, the
  surface suites (`tests/test_t07_*.py tests/test_t08_w2_*.py tests/test_m07a_surface_chain.py`) pass (strict xfails
  F5-W2a4-1, F5-W2d-F1, F5-W2d2-F2 stay); `python scripts/slice_e2e.py` SUMMARY PASS 8/8;
  `scripts/registry_builtin.py`, `coverage_matrix.py`, `records_legacy_index.py --check` and the message catalogue's
  check clean; F0 `scripts/corpus_identity.py --check` PASS; `ruff check .` and `ruff format --check .` clean (run ruff
  **before** the battery). Run the battery once, at the end, through `/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh x08-w4b2 <cmd>`
  (read its usage line; copy `~/.cache/line07/x08-w4b1.sh` to `x08-w4b2.sh`).

## Report (200 to 300 words)

Commits; C1 to C6 with the numbers; C7 battery counts; DECISIONs (flag defaults ii and iii) and findings; tokens used.
Next work order (not yours): F6-W4b3 (reactivation, per-opening no-read, Q5.A8 at C > 1, sheet C4).
