# LINE07-F5-WO2b-design: the C > 1 flash on delegating composed methods (design pass)

Design lane, `architect`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` on main (read it first).
Writes no production code. Output: a design note committed on main as `docs/derivations/F5-WO2b-design.md` (at most
about 250 lines), plus a report of 200-300 words. Budget about 150k context: read by line range.

## Question

ADR 0064's F5-WO2 must let the native v2 route (`run_v2_compiled` -> `phase/contract.py`) solve C > 1 points on the
two delegating composed methods `composed.wilson-ig-v2` and `composed.pr-c1-v1`. Today `phase/flash.py:133-134`
refuses any non-native provider with more than one component at z > 0 (`construct_unavailable(flash:multicomponent,
F5-WO2)`); native methods (cubic.pr-v1, the X08 test methods) already go through `native_flash` (:170) and
`phase/multiphase.py:1224` `flash_face` on a `PhaseModelEvaluator`. Design how a delegating method reaches the C > 1
flash, the verifier, and the coverage cases, with work orders an `opus-engineer` can build and a test that decides
each. Decide, or state with a default:

1. **Route.** Wrap a `ComposedProvider` (`methods/compose.py:131-170`: `evaluate_phase`, `flash` on the legacy
   delegate via `_legacy`) as a `PhaseModelEvaluator` from its `lnphi_<c>`, h, s/v items
   (`methods/legacy_adapters/__init__.py:25-60`; `pr_c1.py:21` items h, v, Z, lnphi, no s; `wilson_ig_v2.py:24` h, s,
   lnphi), or a separate path in `flash()`? ADR 0064 D3/Q5.R5: at two-candidate points of a `split` delegating method
   the controller keeps the legacy admissibility decision and opens from the provider's own TP flash. What derivatives
   does the fixed-set Newton need, and does the delegate provide them (or finite differences, and is that admissible
   on the exact path, CLAUDE.md "Residual and Jacobian paths must describe the same function")?
2. **Excluded components (round 2 ruling 4,** main `docs/derivations/F6-X08-round2-rulings.md` lines 174-225**).**
   pr-c1's flash keeps H2, N2, Ar, CH4 out of its liquid. What does the delegate return for lnphi of an excluded
   component in that phase (measure it: one TP call at 240 K, 5e5 Pa)? How do the fixed-set unknowns (ADR 0064 D1:
   "each component i of its support") and the certificate / `verify/phase_check.py` (D7) judge equilibrium for a
   component absent from one phase but present at the point? Is this inside the ADR as written (a phase's support
   narrower than the point's) or an ADR amendment (say which text)?
3. **Missing items.** pr-c1 has no `s`: what do PS points and the isentropic machines (std.turbine, compressor on
   pr-c1, both admitted in the matrix) do? Refuse typed, or already handled by a convention elsewhere (check
   `methods/convention.py`)? Say which, with `file:line`.
4. **Work orders** (each about 150k context, Opus): files, steps, acceptance with numbers. The end state:
   `coverage_matrix --check` VERIFIED on the 19 composed `flash:multicomponent` triples (wilson-ig-v2: compressor,
   decanter, feed, flash, heater, mixer, pump, sink, splitter, turbine, valve; pr-c1: compressor, feed, heater, mixer,
   sink, splitter, turbine, valve), or each one refused with a new typed reason you justify. F0 unmoved, no released
   byte moved, every VERIFIED case's floats bitwise. The pr-c1 `liquid` grid re-measure (card ofs-line07-prc1-liquid
   A: z_light 1e-5..1e-8, P {5e5, 1e6, 1.5e6} Pa, T {240, 260} K) is part c; say what part b must deliver for it.

## Facts

- Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08`. Another engineer (F5-WO2a)
  is editing `std/*.py`, `application/v2_compiled_run.py` and tests there now: **read only in the worktree, do not
  commit there, do not run its battery.** Scratch measurements in `~/.cache/line07/f5-wo2b-design-scratch/` with
  `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`, cwd the worktree.
- F5-WO2a lifts the std units' C = 1 limits and `_topology`'s guard; after it the composed triples refuse at
  `flash.py:134`, and cubic.pr-v1's seven triples are expected VERIFIED (matrix 33/55).
- Built at C > 1 already (W2, `docs/F5_DECISIONS.md` in the worktree): `phase/flash.py` (`flash` :103, `native_flash`
  :170, `discover` :310), `phase/multiphase.py` (`solve_set` :452, `implicit_rows` :770, `flash_face` :1224),
  `phase/order.py`, `phase/labels.py` (`candidates_of` :154), `phase/stability.py` `tangent_plane`,
  `verify/tangent_plane.py`, `verify/phase_check.py` (C > 1 since F5-W4a). `methods/phase_model.py` (`ln_fugacity`
  :114), `methods/native.py:114` `NativeProvider`, `methods/cubic_pr.py` (face :227, ln_phi :368-421).
- ADR 0064 (worktree `docs/adr/0064*.md`): D1 lines 15-47, D3 58-67, D7 90-98, exit tests 117-133, work orders
  141-156.
- Coverage bases: `benchmarks/f6/coverage-bases.yaml` (pr-c1 :35-55, wilson-ig-v2 :56-80).

## Rejected already

- Waiting on pr-c1 `liquid` with option 2 (de-admit) or 3 (pure NH3): the user chose A (wait for F5-WO2), card
  `ofs-line07-prc1-liquid` VERIFIED 2026-12-08. They return only if part c finds no liquid state.
- The legacy region route (`orchestrator/`, `RegionAttempt`, `FailureBundle`, `kernel.py`): not the native route;
  X08-WO4 stopped on that premise miss.

## Report (200-300 words)

The note's commit; the decision per question 1-3 with the measured lnphi values; the work orders (one line each);
anything that needs an ADR amendment or the user; tokens used.
