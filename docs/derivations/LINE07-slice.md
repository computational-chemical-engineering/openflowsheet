# LINE07-SLICE: the 0.7 vertical slice (the FB-04 turbine end to end first)

Design lane (`architect`), 2026-11-29. Brief `docs/briefs/LINE07-SLICE.md`; rules `docs/LINE07_RULES.md`.
Authority: ADR 0063 (F4), 0064 (F5), 0065 (F6) as written (Proposed); ADR 0067 (F8, Accepted); the sheet
`docs/derivations/F6-std-seed.md`; the user's adoption of the Codex review row 1 (`docs/LINE07_DECISIONS.md`,
2026-11-29, "Codex review triage"). This note fixes order, splits, the slice's exit and the small design choices the
ADRs leave open on the slice's path. It changes no decision clause of those ADRs (section 6).

## 0. The answer

- **18 work orders and 3 reviewer passes** reach E-F6-16 plus a native v2 bundle written by the public run and
  replayed from a wheel built at the head, with F0 unchanged. Ten are on the critical path, then the last review,
  the close-out and the milestone (section 4).
- **Whole ADR work orders in the slice:** F4-WO1, WO2, WO3; F6-WO1, WO2; F8-WO4, WO6.
- **Split now (slice part) and later (widening part):** F4-WO4 (4a / 4b); F5-WO1, WO2 and WO5 (S1 / W1, W2, W5);
  F5-WO3 (S2a, S2b / W3); F5-WO4 (S3 / W4); F6-WO4 (S1, S3 / W4b); F6-WO5 (S2 / W5b).
- **No ADR amendment.** No decision clause moves; four work-order line notes record the re-split (text in section 6).
- **Second:** the VLLE decanter (X08, F5 widening, F6 forms and routing, `std.flash`). **Third:** Seider VCM (X01,
  X09, X10, X11 rest, the row-5 panel). Section 7.
- `docs/briefs/LINE07-F4-WO1.md` and `docs/briefs/LINE07-F6-WO1.md` stay valid as briefed (section 8).

## 1. Problem and scope

**Build first:** one engineering journey through the native v2 path. A v2 revision, created by one change set through
the public surface, with `std.feed` -> `std.turbine` -> `std.sink` on `mat-v1` `h_mass`, `ELEMENTAL-ref-v1`, method
`composed.iapws95-v1`, water, superheated inlet, wet isentropic and wet actual outlet, no declared phase anywhere. It
compiles on the v2 compiler (not lowered), solves with phases discovered from the method's candidates, is graded
`VERIFIED` by a certificate that re-composes, re-checks phases and stream points, writes an `openflowsheet-bundle-v2`
bundle from the production `run`, and `reproduce` reruns it from an installed wheel with equal digests.

**Out of the slice (stays in 0.7, after it):** components C > 1 anywhere in the v2 path (Michelsen stability, trial
sets, N-phase flash, TV/PBETA/TBETA); zero-flow swaps, labels and reactivation; phase routing; energy and signal
connections; expressions; templates; method boundaries; `cubic.pr-v1` and batching; the rest of the `std.*` seed and
its T-form variants; the coverage matrix's generated cases; equivalence, retirement and the v1 adapter; E-F5-2; the
v2 plan decomposition (tears, sequential modular). Each is refused typed while absent (I4).

## 2. Constraints and invariants

- **I1 Identity.** F0 (`scripts/corpus_identity.py --check`, 9 of 9) passes on every branch at every work order and on
  `main` after each merge. No released number, hash or replay moves. A changed digit is a bug until shown otherwise.
- **I2 Legacy freeze (F0 M9).** No slice work order edits a file in M9's set (the legacy provider files under
  `thermo/` and the legacy unit modules under `models/`; `frozen_modules()` in `scripts/corpus_identity.py`). New
  code is imported by new modules and application entry points only; no M9 file gains an import.
- **I3 The v1 path by construction.** v1 documents and v2 documents that lower (ADR 0062 D12) run exactly today's code:
  `lower` first, always (D-S5). `orchestrator/region.py` and the T05b controller (`orchestrator/phase_contract.py`) are
  not edited for the slice except where F5-S2a's dispatch reads the new policy value (E-F5-1 proves it).
- **I4 No placeholder success.** Every construct the slice does not build is refused through the public route as
  `construct_unavailable(<construct>, <work order that builds it>)`, the established pattern (`revision_v2/lower.py`,
  `application/revision_replay.py:127`). The refusal list is S-8.
- **I5 Tolerance classes** are the sheet's (R), (P), (S), (B) (`F6-std-seed.md` section 3). The FB-04 numbers are the
  specifier's (SL-01), registered before any run that is judged on them.
- **I6 Slice bundles are not references.** No slice-era v2 bundle is committed as a regression reference; S-5 compares
  write and replay at the same head. v2 reference cases are registered at REL070 (F8's re-record tool exists).
  Reason: ADR 0065 risk 4 (the compiler self-hash is in `model_version`) moves every v2 `model_version` at each
  compiler edit, by design.
- **I7 ADR 0067's prerequisite** ("no v2-compiled run on `main` writes a v1-format bundle") holds at every commit of
  every branch, not only at the merge: no public operation runs a v2-compiled document until SL-18 (D-S5).
- **I8 Process.** At most two agents; about 150k context per work order; each work order's acceptance also includes F0
  and the surface suites (`tests/test_t07_*.py`, `tests/test_t08_w2_*.py`, `tests/test_m07a_surface_chain.py`); a
  work order that adds a built-in descriptor or a schema value moves the registry snapshot and possibly served digests
  and registers the move in the same work order (`tests/test_t08_w2_surface_digest.py`'s `without_<pkg>` pattern),
  old and new `registry_sha256` in the package's decisions file. A move of F0 is a stop.

## 3. Decisions

**D-S1 Split rule.** A work order is split only where its widening part needs something the slice does not build
(the specifier's LLE/VLLE systems, `cubic.pr-v1`, a run with two methods) or is large enough to delay the turbine by a
work order. Otherwise it is built whole. *Rejected:* splitting every work order (more briefs, judgments and identity
reasoning for no earlier evidence); splitting none (F5 whole puts Michelsen, N-phase and E-F5-2 before the first
turbine run, which is what the adoption avoids).

**D-S2 One EO solve driven by `phase/contract.py`.** A v2-compiled run in the slice is one equation-oriented block:
`phase/contract.py` owns the attempt loop (ADR 0005 D2 to D7 read with discrete coordinates, ADR 0064 D3) and calls
`numerics/newton.py` on the whole compiled problem. *Rejected:* driving it through `orchestrator/region.py` and the
v1 plan (couples v2 to v1 plan types and turns "T05b unchanged" from a construction into a proof obligation over F0
M3 to M5); a sequential-modular v2 executor (needs tears and `evaluate` everywhere; the turbine does not). Revisited
at step 3 only if Seider VCM's recycle fails as one EO solve (open question Q7).

**D-S3 The phase service at C = 1 first; one function per phase count.** F5-S1 builds `phase/`'s full API
(`flash`, `stability`, `EquilibriumResult`, `PhaseOutlet`, `StabilityReport`) for exactly one component with z > 0:
specs TP, PH, PS; candidates the method's phase models (VAPOR, LIQUID under `split`); discovery for non-TP specs by
ADR 0064 D1's bracketed search over the TP flash (at C = 1 the TP flash is the provider's own phase rule, ADR 0064 D3,
Q5.R5); the fixed set at pi = 2 by D1's C = 1 reduction (T = `Tsat`(P), lever rule in the spec's quantity, both
phases at saturation inside the legacy guard); stability by the scalar test, claim `exact`; derivatives by the
implicit-function theorem on the converged system (dT/dh = mdot/(dH/dT) at one phase, 0 at pi = 2). C > 1 is refused
`construct_unavailable(flash:multicomponent, F5-WO2)`. **pi = 1 has one solver forever:** `material/point_solve.py`
(SL-08; Newton on the free variable with ADR 0064 D1's spec residual scaled per ADR 0063 D6, any C). pi >= 2 lives in
`phase/fixed_set.py` (C = 1 reduction in S1; ADR 0064 D1's general augmented system in W2), which calls
`point_solve` for pi = 1 and never re-implements it. *Rejected:* full Michelsen first (its fixtures need the
specifier's LLE/VLLE registration, ADR 0064 risk 3, on the critical path); a turbine-specific shortcut in
`std.turbine` (breaks ADR 0065 D16's import rule and ADR 0064 D4's "candidates = the method's"); a second pi = 1 path
inside the general system (two float paths for one state).

**D-S4 The `zero_flow_form` coordinate is in the attempt signature from the slice on.** F6-S1 registers the F1
`discrete_coordinate` `zero_flow_form` and computes its value per (instance, form) by ADR 0065 D7's exact dormancy
test; the signature carries it (rendered as ADR 0064 D3 says). The value `present` is refused
`construct_unavailable(zero_flow_form:present, F6-WO4)` until W4b builds the swap. *Rejected:* omitting the coordinate
until W4b (every slice-era signature would change shape later; the cost of carrying it is a descriptor and a
dormancy test).

**D-S5 The public route opens in one work order, SL-18 (F8-WO6), by this dispatch rule.** `application/validation.py`
`v2_admission`: (1) F2 validation against a context that also holds the registry's v2 `unit_model` descriptors (their
ports from the manifest; built in SL-11 as `units_v2.binding.validation_context`); (2) `lower`; if it lowers, the v1
path, unchanged; (3) else `units_v2.binding.admit(revision)`; if it admits, outcome `compiled`; else the refusals are
F2's (filtered as today) plus the compiler's, unique and sorted, and lowering's `construct_unavailable` list is
dropped (the compiler's refusals are the authoritative ones once it exists). SL-18 records every existing test
expectation this changes, each as a DECISION. Before SL-18 the v2-compiled route is reachable only from tests
(`application/v2_compiled_run.py`, SL-17). *Rejected:* opening the route in F6-S3 (public runs would write
v1-format bundles until F8-WO6, against I7).

**D-S6 The certificate of a v2-compiled run (slice).** The existing `SolutionCertificate` and `grade()`, with the
optional `phase_report` (ADR 0064 D7), carrying these checks, each required: (1) every compiled row at the converged
x within the policy's row tolerance, rows rebuilt by a fresh compile on a fresh composition from the data lock
(ADR 0063 D8); (2) every state point re-evaluated on that fresh composition, values bitwise equal to the solver-side
values (E-F4-8); (3) material balance per component per unit, as v1; (4) energy balance per unit and overall within
tau_E = 1e-5 W + 1e-8 E, E as ADR 0063 D6 (`verify/energy_check.py`); (5) `verify/phase_check.py` (ADR 0064 D7,
independent of `phase/`): at C = 1, |ln f_V - ln f_L| <= 1e-10 at pi = 2, amounts >= 0, stability at claim `exact`;
(6) the `stream_point` check (sheet C7, ADR 0065 D11) for every flowing connection; (7) the unit's one-sided checks
and admissibility from the sheet (turbine: P_spec <= P_I, W <= 0, inlet LIQUID active under `split` closes
`inadmissible_phase(inlet, LIQUID)`); (8) the v1 regularity screen. A required check that cannot run grades
`UNVERIFIED`. No notice enters the certificate (ADR 0067 D6). *Rejected:* a v2 certificate type (a second `grade()`
and R0 projection to keep equal); notices in the certificate (ADR 0067 D6 forbids).

**D-S7 Branches and one slice milestone on `main`.** Per-package branches, stacked by merge commits: `wp/F4` and
`wp/F6` from `main`; `wp/F5` from `main` (S2a), merging `wp/F4` after SL-08; `wp/F8` from `wp/F4` at SL-08, merging
`wp/F6` after SL-17; `wp/F6` merges `wp/F4` after SL-08 and `wp/F5` after SL-04, SL-13 and SL-14 as its work orders
need. At the slice exit: one acceptance card for ADRs 0063, 0064, 0065; CI (four legs) on `wp/F8`'s head, which
contains all four; one merge card; merges into `main` in the order `wp/F4`, `wp/F5`, `wp/F6`, `wp/F8`, F0 on `main`
after each; one push. Each package's manifest is `tested` for its slice scope, its unbuilt exits listed under
`limitations` (the F8 precedent, `evidence/F8/1867631335f9f13eb86ab24d1c9a460950c433a8/manifest.json`). The branches continue with the widening
work orders after the merge. *Rejected:* one slice branch (mixes four packages' manifests and reviews; ADR 0059's
package ids); no merge until each package completes (the slice's evidence would sit off `main` for the whole line,
widening would start from a stale `main`, and the wheel claim would not run on `main`'s CI).

**D-S8 "Installed wheel" means the built wheel, not a copy of `src`.** SL-19's script builds the wheel at the head,
installs it with `pip install --no-deps --target <scratch>/site`, and runs the installed CLI with the main
environment's interpreter, `PYTHONPATH=<scratch>/site`, the working directory outside the tree, and an assertion that
`openflowsheet.__file__` lies under `<scratch>/site`. Both directions run: written in the checkout, reproduced from
the wheel; written from the wheel, reproduced in the checkout. *Rejected:* a fresh virtual environment with network
installs locally (CI's clean-install job already does that, open question Q4); the X05 copy-of-`src` model (it cannot
see a file the wheel omits, which is the failure to catch).

## 4. Work orders (in order; two lanes, at most two agents)

Lane A is the critical path; lane B runs beside it. "Closes" lists exit ids closed in full unless marked. Every row's
acceptance also has I8's F0 and surface suites.

| # | Lane | WO (package; ADR id) | Model | Depends on | Closes | Acceptance check | Context |
| --- | --- | --- | --- | --- | --- | --- | --- |
| SL-01 | B | FB-04 registration (F5; for WO5's "registered cases") | specifier | none | (enables E-F5-6, E-F6-16) | committed registration, numbered assertions, `benchmarks/f5/fb04/reference.json`; values from `docs/derivations/scripts/s05_reference.py` (50 digits) | 90k |
| SL-02 | A | F4-WO1 (whole) | Sonnet | none | F4-WO1 row | as `docs/briefs/LINE07-F4-WO1.md` | 100k |
| SL-03 | B | F6-WO1 (whole) | Opus, Sonnet fixtures | none | E-F6-2 (schema part), E-F2-5 ext. | as `docs/briefs/LINE07-F6-WO1.md` | 120k |
| SL-04 | B | F5-S2a (split of F5-WO3: contract value, `phase_set`, dispatch) | Opus | none | E-F5-1 | `tests/f5/test_dispatch.py`; the corpus under `F5-phase-contract-v3`: identical attempt and event sequences, bitwise floats, only `policy_sha256` differs | 100k |
| SL-05 | A | F4-WO2 (whole) | Opus | SL-02 | E-F4-1 (i); E-F4-6 `records_not_delegable`, `source_conflict` | `tests/f4/test_compose.py`, `tests/f4/test_m2_bitwise.py` (M6's request sets, every value and derivative bitwise); fresh-composition point check (E-F4-8's point level) | 150k |
| SL-06 | B | F6-WO2 (whole) | Opus | SL-03 | E-F6-3 | `tests/f6/test_admission_sides.py`; `scripts/coverage_matrix.py` verdict table | 100k |
| SL-07 | A | F4-WO3 (whole) | Opus | SL-05 | E-F4-2; E-F4-3 (PR-C1 half); E-F4-6 `anchor_unavailable`, `anchor_undetermined`, `convention_mismatch` | `tests/f4/test_convention.py` incl. the IAPWS-95 phi-zero anchor and E-F4-3's mutation | 150k |
| SL-08 | A | F4-WO4a (split of F4-WO4) | Opus | SL-07 | Q1.A2; E-F4-4's O-1 report; E-F4-5 (scales, step bounds) | `tests/f4/test_material_model.py`, `test_scales.py`, `test_entries_read.py`; O-1's achieved PH residual logged in `docs/F4_DECISIONS.md` | 150k |
| SL-09 | B | R-F4: review of `wp/F4` at SL-08 | reviewer | SL-08 | review | no open must-fix (a fix round, if any, before SL-11) | 170k |
| SL-10 | A | F5-S1 (split of F5-WO1, WO2, WO5) | Opus | SL-08, SL-01 | E-F5-6; Q1.A1; E-F5-9 O-2 clause at E-F5-6's states | `tests/f5/test_flash_c1.py` (TP, PH, PS against the 50-digit reference: T within 3e-9 K, beta within 1e-10; IFT derivatives against central differences within 1e-6 relative at a superheated, a wet and a subcooled state, dT/dh exactly 0 at pi = 2); `tests/f5/test_fb04_probe.py` | 150k |
| SL-11 | B | F6-S1 (split of F6-WO4: compiler) | Opus | SL-08, SL-03, SL-06, SL-04 | E-F6-17; E-F6-8 | `tests/f6/test_compile.py` (probe rows bitwise equal to hand-written rows, value and Jacobian), `test_structure_v2.py`, `test_no_read.py` | 150k |
| SL-12 | B | F8-WO4 (whole) | Opus | SL-08 | E-F8-7 | as ADR 0067's WO4 row; `run/evidence.py` reads `MaterialModel.entries_read` | 100k |
| SL-13 | A | F5-S2b (split of F5-WO3: attempt loop; F5-WO4's C = 1 indicators) | Opus | SL-10, SL-04 | (S-3 at toy level) | `tests/f5/test_contract_v2.py`: a hand-built problem (P_O - P_spec = 0 and one PS point) started at P_O = P_I opens {VAPOR}, reopens to {VAPOR, LIQUID} by adjacency, converges; attempt records rendered | 150k |
| SL-14 | B | F5-S3 (split of F5-WO4: certificate field, C = 1 check) | Opus | SL-13 | F5-WO4's N4 AST test; F0 M3, M5 | `tests/f5/test_phase_report.py`, `tests/f5/test_phase_check_c1.py` (no import of `phase/`; a mutated amount or beta fails it) | 120k |
| SL-15 | A | F6-S2 (split of F6-WO5: `std.feed`, `std.sink`, `std.turbine`) | Opus | SL-11, SL-13, SL-01 | F6S (R) on the turbine rows; S-3 | `tests/f6/test_std_turbine.py`: FB-04 compiled and solved (no certificate yet): outlet beta, h, T, W within SL-01's tolerances; the perturbed start of S-3 | 130k |
| SL-16 | B | R-F5: review of `wp/F5` at SL-14 | reviewer | SL-14 | review | no open must-fix | 150k |
| SL-17 | A | F6-S3 (split of F6-WO4 and WO5: run route, certificate) | Opus | SL-15, SL-14 | E-F6-16 (F6S.A10); E-F6-22; E-F4-8; E-F4-5 (verdict clause) | `tests/f6/test_fb04_verified.py` through `application/v2_compiled_run.py`: `VERIFIED`, all D-S6 checks pass; E-F4-5 with a test record whose formation enthalpy is +1e6 J/mol: scales, step bounds and verdict unchanged | 150k |
| SL-18 | A | F8-WO6 (whole) plus the public route (D-S5) (continued as SL-18c, SL-18d, SL-18e, `docs/design/LINE07-SL18-route-ruling.md`) | Opus | SL-17, SL-12 | F8-WO6 row: E-F8-2 on real v2 runs, E-F8-4 embedded clause, E-F8-6 first clause on a non-empty set; `reproduce` reruns via `served_stack` | as ADR 0067's WO6 row; `benchmarks/f5/fb04/changeset.json` applied to an empty project gives the revision whose `content_hash` equals `revision.json`'s | 150k |
| SL-19 | A | SLICE-E2E: `scripts/slice_e2e.py` | Sonnet | SL-18 | S-1 to S-8 harness | one summary line, log in a file; run through `.claude/skills/line07/run.sh` | 80k |
| SL-20 | B | R-F6F8: review of `wp/F6` and `wp/F8` at SL-19 | reviewer | SL-19 | review | no open must-fix | 200k |
| SL-21 | A | close-out: four manifests, decisions files | Sonnet | SL-09, SL-16, SL-20 | manifests `tested` (slice scope) | `tests/test_evidence_manifests.py` passes with the four manifests committed; each lists its unbuilt exits under `limitations` | 60k |

Critical path: SL-02, 05, 07, 08, 10, 13, 15, 17, 18, 19, then the milestone (section 5, S-exit; D-S7). Lane B in
order: SL-03, 01, 04, 06, 09, 11, 14, 12, 16, 20. About 2.7M tokens of agent context for the slice.

**What each split work order contains (files and rules not in the table).**
- **SL-08 F4-WO4a:** `material/model.py` (`MaterialModel.state_point`, one CasADi callback per composed method,
  block-diagonal Jacobian, the exact per-point cache of ADR 0063 D7), `material/point_solve.py` (D-S3), `material/
  scales.py` (D6), the `solve-policy` members `scales["specific_enthalpy"]` and `energy_check`, `entries_read`. The
  `phases` argument is given explicitly (one phase); discovery arrives with SL-10. Not here: `material/boundary.py`.
- **SL-10 F5-S1:** `phase/{__init__,types,flash,stability,fixed_set,order,labels}.py` per D-S3; Q4.R3's order for the
  VAPOR and LIQUID slots. `MaterialModel` points with `candidates: "method"` call `phase.flash` at openings.
- **SL-04 F5-S2a:** the enum value `F5-phase-contract-v3` in `schemas/solve-policy.schema.json`; the `phase_set`
  descriptor (F1 built-in); the v1-path dispatch: T05b's code runs under the new value. A v2-compiled run whose policy
  names another value is refused `construct_unavailable(phase_contract:<value>, F5)`.
- **SL-13 F5-S2b:** `phase/contract.py` (D-S2): signature = tuple in plan order of (coordinate, point or instance,
  value rendering) over `phase_set` and `zero_flow_form`; opening by ADR 0064 D4 at the initializer's state; screens
  with `phase/indicators.py` at C = 1 in closed form (iota = (g_absent - g_active)/RT at the point's T, P); closure
  by stability at the converged state; adjacency and reopen per ADR 0005 D2 to D7. May import generic helpers of
  `orchestrator/phase_contract.py` without editing them.
- **SL-14 F5-S3:** `SolutionCertificate.phase_report` (omitted when `None` from every serialization and from the
  module-level `run/identity.py` `r0_projection`, the P5 open row's default); `verify/phase_report.py` (the type);
  `verify/phase_check.py` at C = 1. Not here: D5's local-Newton indicators, C > 1 witnesses, Q5.A8, A9, E-F5-7.
- **SL-11 F6-S1:** `units_v2/{binding,compile,points,forms}.py`, `compile/structure_v2.py`. `points.py` is the D6
  handle (`amount_weighted`, `raw`, raw-read sets, the `inactive_phase_read` opening rule); `forms.py` holds only the
  trigger and exact-dormancy test and the coordinate values (D-S4). The `configuration` source applies v1's constants
  rule to v2: locate it first (P6 open row 4: `application/coupled_run.py:187`, `:195`, `:571`). `binding.py` also
  provides `validation_context(revision)` (F2's context plus the registry's v2 `unit_model` descriptors) and
  `admit(revision)` (SL-06's per-side admission plus the refusals below), used only from tests until SL-18. Constructs not built
  are refused per I4: `expression:<id>` (F6-WO3), `template:<i>` (F6-WO8), `energy:<c>`, `signal:<c>` (F6-WO7),
  `legacy_unit:<model>` (F6-WO6).
- **SL-15 F6-S2:** `std/{__init__,feed,sink,machines}.py` (`machines.py` holds the turbine; pump and compressor join
  it in W5b), rows per the sheet sections 4.1, 4.2, 4.8 on `h_mass` only (`nTP-v1` and `T` refused per I4, F6-WO5);
  manifests with every core D2 field, the `machine-dormant` form declared; `evaluate` for causal initialization;
  `benchmarks/f6/coverage-bases.yaml` with the `composed.iapws95-v1` entry; `benchmarks/f5/fb04/revision.json`.
- **SL-17 F6-S3:** `application/v2_compiled_run.py` (compile, D-S2's solve, D-S6's certificate, `solution-state-v2`
  and the R0 parts `run/identity.py`'s v2 projection reads); `verify/{v2_certificate,energy_check,stream_point}.py`.
- **SL-18 F8-WO6 + route:** D-S5 in `application/validation.py`; `application/revision_run.py` routes `compiled` to
  SL-17 and writes `run/bundle_v2.py` with SL-12's evidence; `application/revision_replay.py` reruns through
  `served_stack` (F8 decisions WO3-5, WO3-8) and drops `V2_RERUN_UNAVAILABLE`; the registered v2 solve policy (named
  after the existing registered-policy pattern; DECISION; listed on the merge card).

## 5. The slice's exit (S-1 to S-8; the orchestrator judges each at `wp/F8`'s head, before the milestone)

| Id | Check | Pass criterion |
| --- | --- | --- |
| S-1 | public route | From an empty project the installed CLI applies `benchmarks/f5/fb04/changeset.json` (one change set); the revision's admission outcome is `compiled` with 0 refusals; `check_admission` admits each of the three units on side `main` with `composed.iapws95-v1` and `mat-v1` |
| S-2 | `VERIFIED` | Public `run`: completed, `RunResult.solve_path = v2_compiled`, `policy_id = F6-compiled-v1`, `verification_status = VERIFIED`, every D-S6 check `pass`; `phase_report`: feed and `in` {VAPOR}, `isen` {VAPOR, LIQUID}, claim `exact` at each; outlet stream point two-phase; outlet beta, h, T and W within SL-01's tolerances of the 50-digit reference (defaults until SL-01 rules: beta 1e-9 absolute, h and W 1e-9 relative, T 3e-9 K); energy residual <= tau_E (E-F6-16) |
| S-3 | reopen | Test level (SL-15, run again at the head): initial P_O = P_I; opening signature at `isen` {VAPOR}; >= 2 attempts; `VERIFIED`; final h within tau_E/mdot and beta within 1e-10 of S-2's |
| S-4 | native bundle | `bundle_format = openflowsheet-bundle-v2`; `verify_bundle` PASS; SHA-256 of `data-lock.json` = `data_lock_sha256`; of `registry-snapshot.json` = `environment.registry.snapshot_sha256`; `run-evidence.json` validation entries = exactly the (component, entry) pairs of `entries_read` at the converged state; `extensions_used` is ADR 0060 D8's set derived from the documents (each instance's unit model at its version, the data lock's methods, the definitions' templates, the lock's record types). The rerun's usage set (the rerun session's own record) is non-empty, contains `composed.iapws95-v1`, `mat-v1`, `std.feed`, `std.turbine` and `std.sink`, equals the write run's, and is a subset of `extensions_used`. *(Erratum, LINE07-SL-18-R ruling 3: `phase_set` and `zero_flow_form` are removed. Their descriptors carry no implementation, so a resolve would be a declared list. That the run's coordinates are registered is checked at test level, G16.)* |
| S-5 | wheel replay | Wheel built at the head (D-S8), both directions: mode `exact_replay`, verdict `MATCH`, 0 R0 differences, 0 float differences; the rerun's `structural_sha256`, `artifact_r0_sha256` and every `state_sha256` equal the recorded |
| S-6 | missing data | Variant whose water record is a project-imported record with a source assessed `unknown` (so referenced, ADR 0067 D4): reproduced in a project without it gives `inspected_archived_results`, `NOT_RUN`, reasons exactly [`data_unavailable(<sha>)`]; in the writing project, `MATCH` (E-F8-4 on a real run). The S-6 variant's water record is the s05 payload re-imported under a project source assessed `unknown`. The writing project's run and S-2's run have bitwise-equal certificate R0 projections and different `data_lock_sha256` (D14's R0 half on a real run; not Q9.A4, whose real-run form is F4-WO5's). *(Erratum, SL-20 ruling 2: the write half runs on the route's own function; a project-registered record does not validate on the public route in the slice (SL19-5).)* |
| S-7 | identity | F0 PASS 9 of 9 at the head and after each milestone merge on `main`; E-F5-1, E-F8-1, E-F8-10 PASS; surface suites PASS with every served-digest move registered by the work order that made it |
| S-8 | honest refusals | Through public `run`, each of these is refused typed, never run: a two-component feed (`flash:multicomponent`, F5-WO2); a dormant turbine inlet (`zero_flow_form:present`, F6-WO4); a connected `work` port (`energy:<c>`, F6-WO7); `std.turbine` on `nTP-v1` (F6-WO5); an expression (F6-WO3) *(Erratum, LINE07-SL-18-R2 §12.3: `std.turbine` on `nTP-v1` names no foundation. The `std.*` ports accept `mat-v1` only, which is true of the units as built, so the refusal is port compatibility, `definition_incompatible(<connection>, <instance>.<port>)` (ADR 0062 D11), and in FB-04's `h_mass` revision also `thermal_coordinate_mismatch(nTP-v1)`, which no work order lifts. The `std.*` T-form that accepts `nTP-v1` is F6-WO5's and is judged by its coverage matrix (ADR 0065 D16). "Never run" means no job `completed` and no `replay_bundle`; a refusal at the run's start (job `failed`, `unsupported`) meets it. Addition, §12.4: `get_stream_table` of S-2's job is refused `unsupported` with `construct_unavailable(stream_table:openflowsheet-bundle-v2, unassigned)`; no operation on a v2-compiled job ends `internal_error`.)* |

The milestone (D-S7) follows S-1 to S-8 and the three reviews: acceptance card for ADRs 0063, 0064, 0065 (with the
section 6 line notes shown); CI on `wp/F8`'s head; merge card; four merges; F0 on `main` after each; one push.

## 6. ADR edits: no amendment; four line notes

ADR 0065 gains Amendment 10 part 2 (`solve_path` `v2_compiled`), an edit before acceptance ruled in LINE07-SL-18-R,
because §6 had not seen the frozen enum.

No decision clause (D-numbers, exit tests, catalogue) changes; every exit stays and closes in some work order. The
re-split changes only work-order tables, as ADR 0067's own "Line note, 2026-11-26" did. Text to insert under each
"## Work orders" heading (ADRs 0063 to 0065 are Proposed, so these are edits before acceptance; ADR 0067's is a line
note on an Accepted ADR and goes on the milestone card):

- **ADR 0063:** "(Line note, 2026-11-29, LINE07 slice, the user's adoption of the Codex review row 1,
  `docs/LINE07_DECISIONS.md`.) WO4 is built as **WO4a** (`material/{model,point_solve,scales}.py`, the `solve-policy`
  members, `entries_read`; Q1.A2, E-F4-4's O-1 report, E-F4-5's scale and step-bound clauses, E-F4-6 but
  `species_basis_incompatible`) and **WO4b** (`material/boundary.py`; Q1.A6, `species_basis_incompatible`). Q1.A1
  closes in F5-S1 (its pi = C + 1 points need ADR 0064 D1's C = 1 reduction). E-F4-5's verdict clause and E-F4-8 close
  on the first v2-compiled run (F6-S3). E-F4-3's `cubic.pr-v1` clause closes in WO5, which builds that method."
- **ADR 0064:** "(Line note, as above.) WO1, WO2 and WO5's E-F5-6 are built first as **S1** (the service at C = 1:
  TP, PH, PS, discovery, the C = 1 reduction, scalar stability; E-F5-6, Q1.A1, E-F5-9's O-2 clause at E-F5-6's
  states; C > 1 refused `construct_unavailable(flash:multicomponent, F5-WO2)`), then **W1** (WO1's rest), **W2**
  (WO2's rest), **W5** (D6, E-F5-8, E-F5-9 in full). WO3 as **S2a** (value, `phase_set`, dispatch; E-F5-1), **S2b**
  (the attempt loop for v2-compiled runs; C = 1 indicators) and **W3** (E-F5-2). WO4 as **S3** (the certificate field,
  `verify/phase_check.py` at C = 1, N4, F0 M3/M5) and **W4** (D5's indicators, C > 1 checks, Q5.A8, A9, E-F5-7)."
- **ADR 0065:** "(Line note, as above.) WO4 is built as **S1** (`units_v2/{binding,compile,points,forms}.py`,
  `compile/structure_v2.py`, the `zero_flow_form` coordinate with `present` refused; E-F6-17, E-F6-8), **S3** (with
  WO5: the v2-compiled run route, its certificate, the `stream_point` check; E-F6-16, E-F6-22) and **W4b** (swaps,
  labels, routing, reactivation, the sheet method, `phase_routing`; E-F6-9, E-F6-10 (b to d, f, g)). WO5 as **S2**
  (`std.feed`, `std.sink`, `std.turbine` on `h_mass`; the `composed.iapws95-v1` bases entry) and **W5b** (the rest
  of the seed and the T-form variants; E-F6-4, -7, -9, -10 (e), -13; F6S.A1 to A9, A11). S1 needs F4-WO4a and F5-S2a,
  not all of F4-WO4 and F5-WO3."
- **ADR 0067:** "(Line note, 2026-11-29, LINE07 slice.) WO4 follows F4-WO4a (which builds `entries_read`); WO6
  follows F6-S3 (the slice part of F6-WO4 and WO5 that builds v2-compiled runs) and is the commit that opens the public
  route to v2-compiled runs, so no v2-compiled run writes a v1-format bundle at any commit (LINE07-slice D-S5)."

## 7. Steps 2 and 3, and what follows them

**Step 2, the VLLE decanter** (each after the previous unless marked):
1. X08 specifier pass: the decanter case and E-F5-4's two systems (ADR 0064 risk 3). May start in lane B during the
   slice once SL-09 is done (it is also risk 5's falsifier).
2. F4-WO5 (`cubic.pr-v1`, batching, E-F4-1 (iii), E-F4-7, E-F4-3's cubic clause), if the registration uses it
   (ADR default: water and n-hexane); may run in lane B during the slice after SL-08.
3. F5-W1 (trial sets, Michelsen; Q5.A1 to A7, A10), then F5-W2 (N-phase, specs; E-F5-3 (Q4), -4, -5, -10), then F5-W4.
4. F6-W4b (forms, routing, reactivation; needs F5-W2), then F6-W5b's `std.flash` (and the units the case names).
5. X08's work orders; the decanter `VERIFIED`, its v2 bundle replayed from the wheel by `scripts/slice_e2e.py`.

**Step 3, Seider VCM** (after step 2's F5-W2 and F6-W4b):
1. The row-5 specifier pass (one hard recycle and one phase-boundary case, budgets and tolerances before the run) with
   the Seider VCM registration (Table 2.7 numbers cited by page and table).
2. X01 selectability, X11 rest, X09, X10 gaps (the basis-independent conversion reactor), each per its specifier pass.
3. F6-W5b's remaining seed, F6-WO2's matrix completed (E-F6-4), F4-WO4b if the case has two method sets.
4. Seider VCM `VERIFIED` against Table 2.7 through the public route; the panel cases run.

**After step 3, still 0.7:** F5-W3 (E-F5-2), F5-W5; F6-WO3 (expressions; lane B may take it earlier when idle);
F6-WO6 (equivalence, retirement, adapter: "`std.*` proved equivalent"); F6-WO7; F6-WO8 (E-F6-15); the close-outs
F4-WO6, F5-WO6, F6-WO9; X17, PrISMa; the coverage matrix complete; the preview parts of the v2 schema frozen; REL070.

## 8. The gate table in `docs/LINE07_STATE.md`

Replace rows **F4, F6a, F5, F6b, F8b** with:

| # | Step | Who | Pass criterion |
| --- | --- | --- | --- |
| SL | slice work orders SL-01 to SL-21 (this note, section 4) | specifier SL-01; Sonnet SL-02, 19, 21; Opus the rest; reviewer SL-09, 16, 20 | each work order's acceptance as in section 4; F0; surface suites; reviews with no open must-fix |
| SX | slice exit at `wp/F8`'s head | orchestrator | S-1 to S-8 PASS with section 5's numbers |
| SM | slice milestone | the user (cards), orchestrator | ADR 0063/0064/0065 acceptance card VERIFIED; CI `success` on four legs at `wp/F8`'s head; merge card VERIFIED; `wp/F4`, `wp/F5`, `wp/F6`, `wp/F8` merged in that order; F0 PASS on `main` after each |
| W2 | decanter (section 7) | specifier X08; Opus; reviewer per package at its end | the decanter `VERIFIED` and replayed from the wheel; E-F5-3, -4, -5, -10; E-F6-9, -10 |
| W3 | Seider VCM (section 7) | specifier (row 5, Seider); engineers | Table 2.7 within the registered tolerances; the panel's registered criteria |
| WT | tail (section 7) | as each package | every remaining E-F4, E-F5, E-F6 exit; manifests `tested` in full |

Row "per pkg r, m": reviewer passes become three at the slice (F4; F5; F6 with F8) and one per package at its
widening end (F4, F5, F6). Critical path line: "SL-02, 05, 07, 08 -> SL-10, 13 -> SL-15, 17 -> SL-18, 19 -> SX, SM ->
W2 -> W3 -> X10, X08 rest -> REL070". Next action 1: "start SL-02 (`LINE07-F4-WO1.md`) and SL-03 (`LINE07-F6-WO1.md`)".

**The two ready briefs stay valid** as SL-02 and SL-03: both are whole work orders in the slice with unchanged
acceptance; fill the base commit from `main` at start. Two words change in F6-WO1's: "which is WO4" becomes "which is
F6-S1 (LINE07-slice)". Their stop "if a builtin registry hash moves, stop" stays right for those two (neither adds a
descriptor); every later brief that adds a descriptor registers the move instead (I8).

## 9. Risks (each with its cheapest early falsifier)

1. **F0 M9's scan picks up the new v2 hash sites.** `identity_bearing_modules()` (`scripts/corpus_identity.py`)
   takes every `src/` file whose text contains the substring `_implementation_sha256`; today only the seven legacy
   provider files do (F1's `registry/selfhash.py` names its function `implementation_sha256`, which does not match).
   A composed provider mirroring the legacy `_implementation_sha256` helper would grow M9's set and fail F0.
   *Falsifier:* SL-05's acceptance adds `grep -rln "_implementation_sha256" src/` = exactly those seven files, and F0
   after its first descriptor commit. *If it grows anyway:* stop; an F0 ruling, never a re-record.
2. **The C = 1 saturation equality is looser than O-2's 1e-10.** The legacy guard's `Tsat` and the two roots inside
   the epsilon-sigma band may leave |ln f_V - ln f_L| above 1e-10, failing D-S6 (5). *Falsifier:* first hour of
   SL-10: evaluate it at `Tsat`(P) for 20 pressures across FB-04's range. *If it fails:* a fact for ADR 0064 risk 4's
   class (a measured target), to the design lane before SL-14.
3. **The signature-dependent Jacobian breaks Newton or sparsity reuse** (dT/dh jumps to 0 at pi = 2; the pattern
   changes between attempts). *Falsifier:* SL-10's derivative check plus SL-13's toy reopen problem, before SL-15.
4. **Checkout and wheel disagree** (descriptor files, schemas or the `std` manifests missing from package data, or
   self-hashes differing), so S-5 reports `extension_changed` or `compatible_reproduction`. *Falsifier:* at SL-05,
   extend `scripts/wheel_data_check.py`'s probe to compare `composed.iapws95-v1`'s `descriptor_sha256` and
   `self_sha256` between the checkout and a wheel built at that commit.
5. **Widening falsifies a decision accepted at the milestone** (the target architecture names X08 to X10 as the
   likeliest falsifiers of F4 to F6). *Falsifier:* the X08 registration (section 7 step 2.1) during the slice; any
   conflict with ADR 0064 or 0065 is written onto the acceptance card before the user signs.

## 10. Open questions (each with a default that work proceeds on)

| # | Question | Needs | Default |
| --- | --- | --- | --- |
| Q1 | Merge the slice to `main` as a milestone of four partial packages (D-S7), or keep it on branches until each package completes | the user's preference | merge at the milestone |
| Q2 | Accept ADRs 0063, 0064, 0065 at the milestone (before their widening is built) | the user's preference | yes, on one card with the line notes; later findings become amendments |
| Q3 | Six reviewer passes (three at the slice, three at widening) instead of one per package | the user's preference (token budget) | six |
| Q4 | Add `scripts/slice_e2e.py` as one step of CI's existing clean-install job on both architectures | the user's preference (CI cost; about a minute per leg) | add it at SL-19 |
| Q5 | Record the re-split as line notes, not amendments | the user's preference | line notes (section 6), shown on the card |
| Q6 | The FB-04 numbers: inlet T and P, P_out, eta, record (`s05` or `s10`) | a fact (SL-01) | superheated inlet at least 50 K above saturation, wet isentropic and actual outlet with quality in [0.85, 0.95], P_out >= 10 kPa, `s05` (as F6S.A8), a textbook example if one fits |
| Q7 | One EO solve (D-S2) is enough for Seider VCM's recycle | a fact (step 3's panel) | EO; an `architect` question only on a measured failure. Answered 2026-12-12 (W3 rulings §15.8): EO with the enthalpy-flow trial path suffices for HR φ 0.1 and 0.01; D-S2 unchanged. |
| Q8 | The registered v2 solve policy's public id | the user's preference (public name) | the existing registered-policy naming pattern, logged as DECISION in SL-18, listed on the merge card |
