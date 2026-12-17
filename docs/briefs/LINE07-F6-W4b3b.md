# LINE07-F6-W4b3b (W2): reactivation (ADR 0065 D8, Q1.R6); E-F6-7 = Q1.A9; E-F6-9 on `std.feed`, `std.sink`, `std.turbine`

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
**Hard budget 150k context** (W2 agents ran 146-265k; W4b3a about 150k): at the cap commit what is complete, write in
`docs/F6_DECISIONS.md` where you stopped, end. Items are ordered by priority; drop from the end, never from the
acceptance runs. No push. Report 200 to 300 words. Read narrowly (`grep -n`, `sed -n`); read by function
(`grep -n '^def \|^    def '` gives the map). Do not read whole test files; read the one test you copy.

F6-W4b (X08 §12 row 6) runs in parts (DECISIONs LINE07-W4b-split, LINE07-W4b3-split in `docs/LINE07_DECISIONS.md`).
Done on wp/X08 (head 18ef493d): zero-flow forms and labels (W4b1), routing and compiled routed rows (W4b2, 2b, 2c),
sheet C4 dormant points and the no-read rule per opening, Q5.A8 at C > 1 (W4b3a). **This order, W4b3b, builds D8:**
an outlet whose `h` was last written by a label row is re-seeded at an opening where it flows again, by its declared
kind, before any state point reads it; an instrumented counter of state-point evaluations with a label input stays 0;
`reactivation_seed_unavailable(<connection>)` when a stream is left unseeded. Then E-F6-7 (Q1.A9 (a) to (c) with the
mutation control) and E-F6-9 on the three `std.*` units that exist. Not yours: W5b (`std.flash`, the rest of the
seed, finding F6-W4b2b-F1), X08-WO2, the registered policy (finding F6-W4b1-F2), run reports of point outputs
(finding F6-W4b3a-F1).

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08` (head 18ef493d, not pushed).
Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`. No other agent runs.
Edits in a new `src/openflowsheet/units_v2/reactivation.py` (named in ADR 0065's WO4 row), `units_v2/` (`types.py`
for `OpeningView`, `ReseedValue`; `compile.py`, `points.py` as needed), `application/v2_compiled_run.py`,
`material/model.py` (the counter only), `src/openflowsheet/std/{feed,machines}.py` (their `reseed` or kind wiring
only, if the premise check shows it missing), `scripts/zero_flow_coverage.py`, test-only probes and new tests under
`tests/f6/`. `src/openflowsheet/verify/`, `phase/contract.py` (read only unless the premise check proves the opening
cannot be reached otherwise; then record it), the v1 orchestrator and every registered policy file are read only.

## What is binding (read these lines only)

- ADR 0065 (`docs/adr/0065-F6-unit-model-framework.md`): **D8 (258-270)**; D2's `reactivation` row (105); E-F6-7
  (500), **E-F6-9 (502-504)**; D1 `reseed` (68).
- `docs/roadmap/foundation-rulings.md`: **Q1.R6 (52-58)**, **Q1.A9 (189-194)**, Q1.R4 (43-48).
- `docs/derivations/F6-std-seed.md`: §4.1 `std.feed` (102-113, F6S.A1's FEED-Z clause), §4.2 sink (114-116),
  §4.8 machines (191-225), **§4.10 coverage table (231-244)**.
- `docs/F6_DECISIONS.md` section `## F6-W4b3a` (985 on): DECISIONs F6-W4b3a-2 (a dormant point opens with its first
  candidate's signature as a nominal value, no flash, recorded as opened dormant) and -4 (the per-opening rule runs in
  `V2Problem` from `pattern()` and `residual()` when the opening changes); the open item "a point that opened dormant
  and later gains flow keeps its nominal signature until the screen flags it" is yours (reactivation's opening).
  Section `## F6-W4b1` (697 on): F6-W4b1-6, -8 (the generator `scripts/zero_flow_coverage.py`), finding -F2.

## Code anchors

- `units_v2/types.py`: `OpeningView`, `ReseedValue` 56-59 (`Any`, "not built yet"), `reseed` 318, 290-291.
- `units_v2/manifest.py`: `_reactivation_outlets` 260 (grammar validated today; mechanics absent).
- `std/feed.py:96` `{"outlet": {"kind": "feed_spec"}}`; `std/machines.py:131` `{"outlet": {"kind": "unit_code"}}`;
  `std/__init__.py:131` sink `{}`.
- `material/model.py`: `state_point` 296 (where D8's counter goes).
- `application/v2_compiled_run.py`: `V2Problem` (`open_forms`, `open_routing`, `pattern`, `residual`: grep), `_start`
  684, `run_v2_compiled` 826. Warm starts are passed as a start vector to the contract (see
  `tests/f6/probe_routing.py:142` and `tests/f6/test_routed_compiled.py:73`, 134-140).
- `scripts/zero_flow_coverage.py`: `Case` 55, `judge` 122, `run` 172.
- Probes: `tests/f6/probe_units.py`, `probe_forms.py`, `probe_routed_units.py`, `routed_support.py`.

## Facts

- At 18ef493d (W4b3a): battery 4653 passed, 28 skipped, 1 deselected, 3 strict xfailed (F5-W2a4-1, F5-W2d-F1,
  F5-W2d2-F2), 0 failed; slice_e2e 8/8; F0 PASS; `compiler_sha256` 2bb552f4.
- The public FB-04 dormant case and slice S-8 now end `policy_unsupported_on_route(F6-compiled-v1,v2_compiled)`
  (finding F6-W4b1-F2: no `specific_enthalpy` tolerance in `F6-compiled-v1`). **Do not amend a registered policy.**
  Runs that carry a label row on `mat-v1` use the test policy `F6-W4b1-probe` (registered policy plus
  `specific_enthalpy`: 1e-9 + 1e-12 × 1e6 J/kg), as W4b1's probes do.
- `std.splitter` and `std.flash` do not exist yet (W5b). Q1.A9 (a) and (c) run on test-only probes: a splitter
  probe with `copy_inlet`, and the compiled routed drum (`routed_support.py`) with `phase_outlet`. Q1.A9 (b) runs on
  `std.feed` (`feed_spec`).
- Q1.A9's numbers: water, T_spec = 300 K, P = 101 325 Pa; (b) the re-seeded ĥ more than 1.3e7 J/kg from the label
  `+0.0` (|Δf h°(H2O, g)|/M ≈ 1.342e7 J/kg, `benchmarks/s10/records.yaml`).
- A catalogue code added moves the catalogue digest (W4b2: 916efd85 -> c49e3974, re-pinned in
  `test_t07_w5e_application_results`). `reactivation_seed_unavailable` may need its catalogue entry; register the
  move in this WO.

## Defaults (record each as DECISION F6-W4b3b-n in `docs/F6_DECISIONS.md`; one commit each where separable)

- (i) **Where re-seeding runs.** At each opening (warm starts included), before the first point evaluation, the
  framework finds every outlet that flows in the opening's x and whose ĥ was last written by a label row (the form
  that labelled it was `present` at the previous opening, or the start vector holds a label value for a dormant root),
  and overwrites that ĥ in the opening's start vector by its kind. Passes in plan order until a pass seeds nothing;
  an outlet left unseeded refuses the opening `reactivation_seed_unavailable(<connection>)`.
- (ii) **Kinds.** `copy_inlet`: bitwise the named inlet's ĥ. `feed_spec`: Ḣ(T_spec, P, n)/ṁ from the feed's own point
  at the opening's (n, P). `phase_outlet`: the routed phase's ĥ from the opening flash (W4b2b's per-slot channel).
  `unit_code`: the unit's `reseed(decl, port, opening)`. No entry: Q1.R6 (2), Ḣ(T_seed, P, n)/ṁ at a TP point under the
  side's method, `T_seed` per `t_seed`. `OpeningView` and `ReseedValue` get concrete types (state them).
- (iii) **The counter.** A module-level counter in `MaterialModel.state_point` of evaluations whose input carries a
  label value (identify a label input by the opening's form state, not by the value `+0.0`); production never reads
  it; tests assert it stays 0.
- (iv) **A dormant point that gains flow** (W4b3a's open item): its nominal signature is replaced at the reactivating
  opening by the opening flash's signature, after the re-seed. State the order: re-seed, then point evaluation.

## Task (one commit each, `F6-W4b3b: ...`)

0. Premise check (no code, at most ~10k tokens), DECISION F6-W4b3b-1: (a) where an opening's start vector can be
   changed before the first point evaluation in the v2 route and in the contract's attempt loop; (b) how the
   framework knows, at an opening, that an outlet's ĥ was last written by a label row; (c) whether `std.machines`
   implements `reseed` and `std.feed` exposes its point for `feed_spec`. A failed premise: record it, take the smallest
   consistent reading, carry on; stop only if the reading would move F0, a released hash, or a served digest without
   a registered move, or would need an edit to `phase/contract.py`'s attempt semantics.
1. `units_v2/reactivation.py` (defaults (i), (ii), (iv)) and the counter (iii), with unit tests per kind.
2. E-F6-7 = Q1.A9 (a) to (c) and the mutation control.
3. E-F6-9 on `std.feed`, `std.sink`, `std.turbine` through `scripts/zero_flow_coverage.py`: every dormancy pattern of
   their material ports × every specification set in `coverage.specifications`; forms selected exactly; block
   regular after the swap; dormant ĥ bitwise its label; counter 0; the forms, reactivation kinds and `t_seed`
   reproduce §4.10's rows for feed, sink and pump/compressor/turbine (turbine only is built).

## Acceptance (judged on these alone)

- C1 (Q1.A9 (a)): splitter probe, fraction 0 -> 0.3, warm from the dormant root: the opening's ĥ bitwise the inlet's;
  counter 0; no domain refusal; root `same_root` as a cold start.
- C2 (Q1.A9 (b)): `std.feed` 0 -> 1 mol/s water at 300 K, 101 325 Pa, warm from the dormant root: ĥ bitwise its causal
  evaluation and more than 1.3e7 J/kg from `+0.0`; counter 0; `same_root`. Mutation control: keeping the label, the
  counter is at least 1 and the run is refused out of domain (report the code).
- C3 (Q1.A9 (c)): a fixed-(T, P) flash probe opened single-phase from a two-phase root: the restart's vapour ĥ
  bitwise its opening flash's; counter 0; `same_root`.
- C4: `reactivation_seed_unavailable(<connection>)` on a probe with an outlet no kind can seed (and no `t_seed`).
- C5 (E-F6-9): the generator's case count for the three units and 0 failures; the §4.10 rows reproduced (print them);
  a mutation (a dropped form or a wrong kind) names its failure.
- C6: unchanged where not in scope: `git diff 18ef493d -- src/openflowsheet/verify/ src/openflowsheet/phase/contract.py`
  empty (or the recorded exception); `tests/f6/test_no_read*.py`, `test_zero_flow_swap.py`, `test_zero_flow_coverage.py`,
  `test_routed_compiled.py` pass; no served digest moves unless registered (`tests/test_t08_w2_surface_digest.py`); a
  moved `compiler_sha256` or catalogue digest is stated.
- C7: `ruff check .` and `ruff format --check .` clean (run them **before** the battery); then once, at the end, the
  battery through `/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh x08-w4b3b <cmd>` (read its usage
  line; copy `~/.cache/line07/x08-w4b3a.sh` to `x08-w4b3b.sh`): `tests/f4 tests/f5 tests/f6 tests/test_f1_*.py
  tests/test_f2_*.py tests/test_f3_*.py tests/test_f8_*.py`, the surface suites (`tests/test_t07_*.py
  tests/test_t08_w2_*.py tests/test_m07a_surface_chain.py`) pass (the 3 strict xfails stay); `python
  scripts/slice_e2e.py` SUMMARY PASS 8/8; `scripts/registry_builtin.py`, `coverage_matrix.py`,
  `records_legacy_index.py --check`, the message catalogue's check and `scripts/doc_pages.py --check` clean; F0
  `scripts/corpus_identity.py --check` PASS.

## Report (200 to 300 words)

Commits; C1 to C6 with the numbers; C7 battery counts; DECISIONs (flag defaults (i), (iii), (iv)) and findings;
tokens used. Next work order (not yours): F6-W5b (`std.flash` and the rest of the seed; finding F6-W4b2b-F1).
