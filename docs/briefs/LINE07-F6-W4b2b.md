# LINE07-F6-W4b2b (W2): routed outlet rows through compiled units at C > 1 (ADR 0065 D9)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
**Hard budget 150k context** (W2 agents ran 146-265k; W4b2 about 170k): at the cap commit what is complete, write in
`docs/F6_DECISIONS.md` where you stopped, end. Items are ordered by priority; drop from the end, never from the
acceptance runs. No push. Report 200 to 300 words. Read narrowly (`grep -n`, `sed -n`); read by function
(`grep -n '^def \|^    def '` gives the map). Do not read whole test files; read the one test you copy.

F6-W4b2 (done, wp/X08 776c1975) built the router (`units_v2/routing.py`), the `phase_routing` coordinate in the
contract (opening, closure `routing_order_changed(<unit>)`, adjacency, flags) and the per-trial dormancy screen, and
ran X08.A16 and A18 on **hand-built test-only problems** (`tests/f6/probe_routing.RoutedDrum`). Its premise (b) failed:
`V2Problem` cannot emit a routed port's per-component rows at C > 1, because point outputs carry each phase's total
`n` only and a native face emits the head slot's outputs only. So `V2Problem` refuses any routing declaration with
`construct_unavailable(phase_routing:<instance>, F6-WO5)`. **This WO (DECISION LINE07-W4b2b, `docs/LINE07_DECISIONS.md`
2026-12-05) removes that refusal**: routed outlet rows built by the framework inside `V2Problem` from every slot's
per-component amounts, and X08.A16, A18 re-run through compiled units. Not yours: W4b3 (reactivation D8,
`state_point_raw`, Q5.A8 at C > 1, sheet C4, std.feed/turbine E-F6-9), W5b (`std.flash`), X08-WO2 (`std.decanter`).

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08` (head 7552dc52, not pushed).
Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`. No other agent runs.
Edits in `src/openflowsheet/application/v2_compiled_run.py` (`V2Problem`), `src/openflowsheet/units_v2/`
(`compile.py`, `points.py`, `routing.py`, `types.py` as needed), `src/openflowsheet/material/model.py` (only to expose
per-slot per-component amounts and their derivatives on the face and native paths, see default (i)),
`src/openflowsheet/phase/contract.py` only if the protocol needs it, test-only probe units and manifests under
`tests/f6/`, new tests under `tests/f6/`. `src/openflowsheet/verify/` and the v1 orchestrator are read only.

## What is binding (read these lines only)

- ADR 0065 (`docs/adr/0065-F6-unit-model-framework.md`): **D9 (272-288)**; E-F6-10 (506-513); D3 (131-174) only for
  "what moves `model_version`".
- `docs/roadmap/foundation-rulings.md`: Q4.R13 (688-700), Q4.R9 (627-645).
- `docs/derivations/X08-decanter-registration.md`: PR-INV (113-120), MG-LL (79), **X08.A16, A18 (223-231)**.
- `docs/F6_DECISIONS.md` section `## F6-W4b2` (808-905): DECISIONs F6-W4b2-1 (the failed premise, read it first),
  -3 (router, rendering), -4 (coordinate, closure order zero-flow, phase, routing, swapped row), -6 (the probes).
- `docs/F5_DECISIONS.md:490-493` (F5-W2a2-3): per-phase outputs `<family>.<item>` are the head slot's; **per-slot
  output names are a compiled-interface change that needs a ruling**. This WO must not add one (default (i)).

## Code anchors

- `application/v2_compiled_run.py`: `V2Problem` 340, the refusal 354-355, `phase_routing`/`open_routing` stubs
  452-461; W4b1's in-place row replacement is the pattern to copy (`open_forms` 418, module docstring 37, the
  Jacobian assembly 514-517: residual and Jacobian rows replaced per opening outside the CasADi graph).
- `material/model.py`: `PHASE_OUTPUTS` 131; requested outputs 318-335; `_evaluate_face` 666; native evaluation
  700-740 (`rows.amounts[k, c, j]` is each slot's per-component amount derivative already; only the head slot's items
  are emitted as outputs); `_evaluate_native` 876; `_items` 1113. `PointEvaluation.amounts` (the verifier reads
  each slot's amounts from it).
- `units_v2/routing.py`: `route` 186, `port_amounts` 246 (value-level sum per port, +0.0 start, routing order).
- `units_v2/points.py`: `PointHandle` 106; `units_v2/manifest.py:271` (`phase_routing` validation); fixture
  `tests/f6/fixtures/manifest-v2/valid/flash-point-routing.json:167`; `UnitDeclaration.routing` (`types.py:143`).
- Probes to mirror: `tests/f6/probe_routing.py`, `tests/f6/test_routing_probes.py` (10 tests; PR-INV 300 K and 360 K
  warm, MG-LL, lone FLUID).

## Facts

- At 776c1975: battery 4639 passed, 28 skipped, 1 deselected, 3 xfailed (strict F5-W2a4-1, F5-W2d-F1, F5-W2d2-F2),
  1 failed then fixed by re-pin in 776c1975 (catalogue digest c49e3974); orchestrator spot 333 passed
  (`~/.cache/line07/x08-w4b2-spot.log`); slice 8/8; F0 PASS. 7552dc52 regenerated `docs-site/messages/notices.md`.
- RoutedDrum results to reproduce through compiled units: PR-INV densities within 2.2e-16 relative of the
  registration; 300 K: 1 attempt, FLUID -> light, FLUID.2 -> heavy; 360 K warm from 300 K: 2 attempts (attempt 0
  closes `routing_order_changed(DR)`, attempt 1 `closure_projection` with the transposition), FLUID.2 -> light,
  FLUID -> heavy; no flag at either; T_x flags `rho(FLUID.2|FLUID)`. MG-LL: LIQUID.2 (744.76) light, LIQUID (1094.35)
  heavy; slot-ordinal mutation caught.
- Defaults (record each as DECISION F6-W4b2b-n in `docs/F6_DECISIONS.md`; one commit each where separable):
  (i) **No new public output name.** Each slot's per-component amounts n_p,i and their derivatives with respect to
  the point's inputs reach `V2Problem` through an internal channel (the point evaluation the material model already
  returns, every slot, face and native paths), not through `PHASE_OUTPUTS` or a `<family>.<item>` name. If the
  premise check shows the routed rows cannot be built without a new manifest-visible or compiled-interface output
  name, **stop**: write the question in `docs/F6_DECISIONS.md` and end (F5-W2a2-3 says that needs a ruling).
  (ii) **The framework emits the routed rows**: for a routed outlet port and each component i,
  `port_i - sum_{p in port} n_p,i = 0`, in the port's routing order from +0.0 (as `port_amounts`), residual and
  Jacobian rows set per opening from the opened `Assignment` the way W4b1's swapped rows are. A port with no phase
  is dormant and W4b1's zero-flow form and label apply. The unit's own code does not write those rows (state how a
  routed port's rows are kept out of the unit builder's set, or why they are absent there already).
  Enthalpy of a routed port, if the probe needs it: `amount_weighted` of the assigned slots, same channel.
  (iii) `V2Problem.phase_routing(instance, x)` routes the point's flash at x (`route` over the slots' id, family,
  character, q, rho); `open_routing` installs the assignment's rows. The refusal at 354-355 and the stubs go.
  (iv) Identity: the assignment is an opening coordinate; the declaration digest and `model_version` do not move
  with it. No served digest moves; a moved `compiler_sha256` is stated.

## Not this work order

Reactivation (D8), `state_point_raw`, Q5.A8 at C > 1, sheet C4, E-F6-9 runs (W4b3). `std.flash`, `std.decanter`,
E-F6-10 (e), §4.10's table (W5b, X08-WO2). Per-slot public output names (F5-W2a2-3, parked). The v1 route,
`verify/`. Closed records in `docs/F5_DECISIONS.md` and `docs/F6_DECISIONS.md` (parked findings stay parked).

## Task (one commit each, `F6-W4b2b: ...`, DECISIONs F6-W4b2b-n in `docs/F6_DECISIONS.md`)

0. Premise check (no code, at most ~10k tokens), F6-W4b2b-1: (a) where each slot's n_p,i and dn_p,i/d(inputs) are
   available after a point evaluation, on the face path (`_evaluate_face`) and the native path (700-740), at C > 1
   and for every slot (not only the head); (b) how W4b1's row replacement in `V2Problem` can carry per-opening
   routed rows (row ids, tolerances, nominals; the scaling the routed rows get); (c) whether a compiled v2 unit with
   a `phase_routing` entry (fixture `flash-point-routing.json`) leaves its routed ports' rows to the framework.
   A failed premise: record it, take the smallest consistent reading, carry on; stop only under default (i)'s rule.
1. The per-slot amounts channel (default (i)), face and native, with a test that it equals the flash's
   `PhaseOutlet.n` bitwise at a state and that dn/d(inputs) agrees with central differences (h stated).
2. Routed rows in `V2Problem` (defaults (ii), (iii)); the refusal removed.
3. Test-only compiled probe units under `tests/f6/` (manifest v2 with routing; T specification on the drum):
   T3 `{vapor: vapor, light_to_heavy: [light, heavy]}` on `cubic.pr-v1` W/HO (PR-INV), D
   `{vapor: null, light_to_heavy: [light, heavy]}` on MG (MG-LL), run through the v2-compiled route.

## Acceptance (judged on these alone)

- C1 (X08.A16 through compiled units): PR-INV: at 300 K FLUID -> `light`, FLUID.2 -> `heavy`; at 360 K warm-started
  the first closure is `routing_order_changed(<unit>)`, the transposition opens and closes with FLUID -> `heavy`,
  FLUID.2 -> `light`; no `near_threshold` at either; densities within 1e-8 relative of the registration; the routed
  port amounts equal the slots' `PhaseOutlet.n` sums within the row tolerance. Report the attempt counts.
- C2 (X08.A18 through compiled units): MG-LL: LIQUID.2 -> `light`, LIQUID -> `heavy`; the slot-ordinal mutation sends
  LIQUID to `light` and the test catches it.
- C3: `grep -rn 'phase_routing:.*F6-WO5' src` is empty; no new entry in `PHASE_OUTPUTS` and no new public output
  name (state the diff of `material/model.py` in one line).
- C4: the assignment moves neither the declaration digest nor `model_version` (bitwise, two assignments compared on
  the compiled probe).
- C5: unchanged where not in scope: `git diff 7552dc52 -- src/openflowsheet/verify/` empty;
  `tests/f6/test_no_read.py`, `test_zero_flow_swap.py`, `test_routing.py`, `test_routing_probes.py` pass; no served
  digest moves (`tests/test_t08_w2_surface_digest.py`); a moved `compiler_sha256` is stated.
- C6: `tests/f4 tests/f5 tests/f6 tests/test_f1_*.py tests/test_f2_*.py tests/test_f3_*.py tests/test_f8_*.py`, the
  surface suites (`tests/test_t07_*.py tests/test_t08_w2_*.py tests/test_m07a_surface_chain.py`) pass (strict xfails
  F5-W2a4-1, F5-W2d-F1, F5-W2d2-F2 stay); `python scripts/slice_e2e.py` SUMMARY PASS 8/8;
  `scripts/registry_builtin.py`, `coverage_matrix.py`, `records_legacy_index.py --check`, the message catalogue's
  check and `scripts/doc_pages.py --check` clean; F0 `scripts/corpus_identity.py --check` PASS; `ruff check .` and
  `ruff format --check .` clean (run ruff **before** the battery). Run the battery once, at the end, through
  `/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh x08-w4b2b <cmd>` (read its usage line; copy
  `~/.cache/line07/x08-w4b2.sh` to `x08-w4b2b.sh`).

## Report (200 to 300 words)

Commits; C1 to C5 with the numbers; C6 battery counts; DECISIONs (flag defaults (i) and (ii)) and findings; tokens
used. Next work order (not yours): F6-W4b3 (reactivation, per-opening no-read, Q5.A8 at C > 1, sheet C4, E-F6-9).
