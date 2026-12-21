# F6WO6-S1 ruling: D17 equivalence and the v1 adapter on an `h_mass`-only seed

**Authority and scope.** Design lane (`specifier`), brief `docs/briefs/LINE07-F6WO6-S1.md`, 2026-12-20, `wp/F6WO6` at
4016b720, for trial items A1, A2, A4. It fixes how ADR 0065 D17's steps 1 and 2 and E-F6-21 are built, and the corpus.
D17 names step 1's coordinate (`T`, `nTP-v1`) explicitly, so this is a **Proposed amendment (section 6)**, not an
interpretation: the engineer builds on it now; `wp/F6WO6` merges after the user accepts it on a card. Counts come from
`docs/derivations/scripts/f6wo6_corpus.py` (writes `f6wo6_corpus.json`; `--check`; refuses to emit on a false count).
Root cause: Amendment 6's review (B-4) dropped D16's T-form variants; D17 and E-F6-21 kept relying on them.

## 1. Facts (probes at 4016b720: the `std.heater` coverage case, `run_v2_compiled`, `F6_COMPILED_V1`)

| # | configuration | result |
| --- | --- | --- |
| P1 | `h_mass`, `mat-v1`, the method's native convention: `IAPWS95-ref-v1`, `COOLPROP-DEF-ref-v1`, `WILSON-IG-ref-v1` | `VERIFIED` on all three delegating methods |
| P2 | `composed.iapws95-v1`, `composed.coolprop-heos-v1` on `ELEMENTAL-ref-v1` vs P1 | `VERIFIED`; every other state variable (n, P, the feed's T) bitwise equal; ĥ moves by Δ/M = −2547981.539946992 J/kg (H2O), −426355.0277901018 J/kg (R134a), the same double at inlet and outlet |
| P3 | `composed.wilson-ig-v2` on `ELEMENTAL-ref-v1` | refused `anchor_unavailable(composed.wilson-ig-v2, CH3OH, ig, out_of_domain)`: the records' T domain [300, 400] K excludes T° = 298.15 K |
| P4 | document and definition `T`, `mat-v1` | untyped `KeyError: 'h'` |
| P5 | `T`, `nTP-v1` connections | `capability_missing(<std unit>, <method>, conn:nTP-v1)` per instance |
| P6 | document `T`, definition `h_mass` | `VERIFIED` on the route, which does not apply F2's `thermal_coordinate_mismatch(mat)` |

The checkpoint's "any non-ELEMENTAL convention on `h_mass` refused" holds only for a convention that is not the method's
own (Q2.R5); the native one runs (P1). P3 means D17's step 2 as written, and reading (b), cannot run on Wilson at all.

## 2. Ruling

**2.1 Step 1 (E-F6-5).** `std.*` on `h_mass` (`mat-v1`; the legacy provider's native convention, through its
delegating composed method) against the legacy units on their `T` flowsheet, on every case registered `compared`.
Provider numerics are the legacy ones (E-F4-1 (i), bitwise on the native layer) and the convention is the same on both
legs, so Π's shift term is zero on both; what differs is the unit equations and the coordinate. The std document keeps
the legacy instance and connection ids (the map changes models, parameters and specifications only). Legacy leg: the
case's existing route (`tests/s11_thermal_support.solve`, `tests/s11_gp_support`), certificate by `verify_revision`.

**2.2 Step 2 (E-F6-6).** `std.*` on `h_mass` native against `std.*` on `h_mass` with `ELEMENTAL-ref-v1` (same method),
at every flowing connection of every `compared` case whose basis composes `ELEMENTAL-ref-v1` (IAPWS-95, CoolProp). The
ELEMENTAL leg's Ḣ_native = Ḣ − Σ n_c Δ_{m,c}, Δ read from the composed method's description, never from the runs.
Wilson's registered step-2 outcome is P3's refusal: reported, never counted as a pass. "Non-degenerate" reads "flowing":
both legs are on ĥ; a dormant connection compares Π's dormant clause only.

**2.3 Relation and comparison.** Relation and Π: target-architecture §2.4, as D17 cites, unchanged. Each float:
ADR 0007 D2.1, |q − q'| ≤ max(1e-9·max(|q|, |q'|), τ_kind), τ_kind from ADR 0025 D5 (molar_flow 3.1e-8 mol/s,
heat_rate 1.01e-3 W, temperature 1e-6 K, pressure 1e-2 Pa; other kinds relative only), as `run/compare.py` implements
it. Two readings D17 left open, settled: **R1** a phase signature in legacy rendering is, per flowing connection, the
set of phases whose amount exceeds τ_molar_flow, named LIQUID/VAPOR, a FLUID phase by its `character` (ADR 0063
Amendment 2's mapping); the threshold is Π's own amount floor. A phase amount within τ_molar_flow of it on either
side is reported with both amounts (a STOP), never resolved by the harness.
**R2** "check ids present in both" is the intersection of the two id sets with instance ids preserved (legacy
`material_balance.<i>.<c>`, `energy_balance.<i>` meet std ids of the same pattern); it must be non-empty per case.
Margin: step 2's floor is the shift's cancellation, about ε·|Σ n Δ| ≈ 1e-11 W at 1 mol/s of water, eight decades
under τ_heat_rate; a dropped or reversed shift is about 4.6e4 W there, seven decades over it. Step 1's floor is the two
solves' convergence and is not measured here (OQ-1).

**2.4 E-F6-21.** No revision can join an adapted unit and a `std.*` unit: ADR 0062 D11 keeps legacy instances and
`nTP-v1` out of `h_mass` revisions (`revision_v2/validate.py:446-461`), and no `std.*` unit runs on `T` (P4, P5).
Joining them needs a T ↔ ĥ conversion at a port (adapter state points, which D17 excludes) or T-form `std.*` variants:
new architecture either way. The adapter is built to its contract (assertions 14 to 16); mixing is an unsupported
capability, refused typed (17); "feeding `std.heater` runs" moves to a later bridge ADR (none planned; risk 3's default).

**2.5 Admission guard.** `units_v2/binding.admit` (not in `COMPILER_MODULES`, not a CH07 module) refuses, before
compile, a v2 unit instance in a `T` document `unit_coordinate_unsupported(<instance>, T)` and a definition whose
coordinate differs from the document's `thermal_coordinate_mismatch(<definition>)` (both catalogued). The foundation of
`construct_unavailable(legacy_unit:<model>, …)` and `(specification_target:legacy, …)` becomes `design-lane` (F6-WO6
no longer builds them); expected string moves: `tests/f6/test_binding.py:52-63`, `tests/test_f2_amendment9.py:413-416`,
`tests/f6/test_specifications.py:230`. A served digest that moves with them is reported to the orchestrator (trial §4).

## 3. Corpus (the engineer's default, corrected)

87 cases: `tests/t07_corpus.py` CORPUS (50) and the 37 v1 revisions under `benchmarks/`. **Compared (9):** TH-C1, TH-R1,
TH-V1 (IAPWS-95), TH-C2 (CoolProp), GP-C1, GP-C2, GP-C3, GP-M1, GP-M2 (Wilson): 47 instances, 39 material connections,
4 flash instances; step 2 compares 4 (26 instances, 23 connections) and registers 5 Wilson refusals. **Pending (78):**
`equivalence_pending(syn001)` 71 (T07 50; OPT-A1, A2, A2b, A3v; PTC-R1; the 16 S11 column flowsheets, 13 on SYN-001 and
C-EW, C-MW, C-MW-stripper on Wilson); `equivalence_pending(c1)` 7 (four with a c1 reactor outside the seed; c1-flash-f1,
c1-heater, c1-mixer on pr-c1, not a step-1 basis), each with its reason. Added to the engineer's list: OPT, PTC-R1 and
the c1 cases. Expected parity (E-F6-20): `thermal` (its seven models occur in
TH-C1, TH-C2, TH-R1, TH-V1, GP-M1, GP-M2); not `syn001` (`column`, `heat_exchanger`, `kinetic_cstr`) or `c1`.

## 4. Assertions (cite as F6WO6-S1.n; "exact" means equal strings, sets or float64 `==`)

| n | exit | assertion | expected; tolerance |
| --- | --- | --- | --- |
| 1 | E-F6-5 | the harness enumerates the corpus by the generator's definition; per case status and reason equal `f6wo6_corpus.json`; the pending list is printed and committed | 87 / 9 / 78; exact |
| 2 | E-F6-5 | `equivalence-map.yaml`'s model → std unit equals the registration's `counterparts` for every model listed there | exact |
| 3 | E-F6-5 | each std document: `h_mass` on the document and every definition; convention = `step1_convention`; default method = `std_method`; ids = the legacy document's | exact (guards P6) |
| 4 | E-F6-5 | both legs `VERIFIED` | 9 of 9; exact |
| 5 | E-F6-5 | every Π quantity of every connection and instance within §2.3; std T, β and phase amounts are the std run's own state-point values; per case and kind the max \|Δq\|/tol is recorded | 9 of 9; D2.1 |
| 6 | E-F6-5, -10 (a) | R1 signatures equal on all 39 connections; the 4 flash instances route each phase to the port legacy routes it to | exact |
| 7 | E-F6-5 | R2 intersection non-empty, every shared id the same result; ids recorded | 9 of 9; exact |
| 8 | E-F6-5 | control: per basis, the first case's first feed amounts × (1 + 1e-6) on the std leg fail assertion 5 | 3 fails (2 without CoolProp); 1e-6 is 1e3× D2.1's relative part |
| 9 | E-F6-5 | without the `coolprop` extra, TH-C2 is a pytest skip naming the import, and the printed compared count is 8 | exact |
| 10 | E-F6-6 | native vs ELEMENTAL on the 4 cases: both `VERIFIED`, R1 and R2 as 6 and 7, Π within §2.3 with Ḣ_native | 4 of 4; D2.1 |
| 11 | E-F6-6 | non-vacuity: per case some flowing connection has \|Σ n_c Δ_{m,c}\| > 1e3·τ_heat_rate; Δ/M equals P2's | 4 of 4; regression cross-check, D2.1 |
| 12 | E-F6-6 | control: Π with the shift not removed, or added, fails | 4 of 4 fail |
| 13 | E-F6-6 | Wilson ELEMENTAL legs refused `anchor_unavailable(composed.wilson-ig-v2, <c>, ig, out_of_domain)`, c ∈ {CH3OH, C2H5OH, H2O}; counted refused | 5 of 5; exact |
| 14 | E-F6-21 | candidate `c1.feed_source` on `composed.pr-c1-v1` if `legacy_adaptable.json` marks it adaptable, else the test-only legacy-shaped unit: its declaration validates, one side, `nTP-v1` ports, no state points, its ADR 0012 D12 forms | exact |
| 15 | E-F6-21 | at 3 registered x (≥ 2 components with distinct amounts, T and P unequal to any amount; one at the zero-flow form if it has one), adapted rows' ids, order, values and Jacobian entries equal v1's; swapping two component ids or dropping a row fails | exact |
| 16 | E-F6-21 | `legacy_adaptable.json` generator `--check` clean, counts printed; for every model it marks not adaptable (at least one flash, as E-F6-21 expects; none is a STOP), the refusals at `binding.admit` of a `T` v2 revision holding it contain `legacy_unit_not_adaptable(<model>)` with D17's remedy | exact |
| 17 | E-F6-21 | mixing refused typed at `binding.admit`, never run, never untyped: an adaptable legacy instance feeding `std.heater` over `nTP-v1`, in an `h_mass` and in a `T` document: the refusals contain `construct_unavailable(legacy_unit:<model>, design-lane)` and `capability_missing(std.heater, <method>, conn:nTP-v1)` (F2's validator separately keeps D11's codes) | exact |
| 18 | guard | P4's document refused `unit_coordinate_unsupported(<instance>, T)` per std instance, P6's `thermal_coordinate_mismatch(mat)`; `coverage_matrix --check` byte-identical | exact |

## 5. Open questions (each with a default)

- **OQ-1, needs a fact:** step 1's floor (two independent solves). Measured by assertion 5's ratio table on the first
  case of each basis. *Default:* the comparison stands; a ratio above 1 is a STOP to the design lane with the table,
  never a widened tolerance.
- **OQ-2, needs the user's preference:** a coordinate bridge so legacy and `std.*` units share a revision. *Default:* not
  in 0.7; assertion 17 is the reported result; revisit when a user needs it or when `syn001`/`c1` parity work starts.
- **OQ-3, needs the user's preference (low stakes):** compare c1-heater and c1-mixer on `composed.pr-c1-v1` as extra
  step-1 evidence. *Default:* no (D17's three bases); they stay pending with their reason.

## 6. Proposed: ADR 0065 Amendment 10 (2026-12-20, F6WO6-S1; acceptance by the user's card)

(1) **D17 step 1** reads: "`std.*` on an `h_mass` flowsheet (`mat-v1`, the legacy provider's native convention through
its delegating composed method) against the legacy units on their `T` flowsheet"; the rest unchanged.
**[departure]** from target-architecture §2.4 step 1: no T-form `std.*` exists (Amendment 6 review B-4; DECISION
F6-W5b6c-6). (2) **Step 2** reads: "`std.*` on `h_mass` in the native convention against `std.*` on `h_mass` with
`ELEMENTAL-ref-v1`, at every flowing connection of every step-1 case; a basis on which `ELEMENTAL-ref-v1` does not
compose reports the composition's refusal and does not pass." (3) The relation's phase signature and shared check ids
read as R1 and R2 of `docs/derivations/F6WO6-S1-ruling.md` §2.3. (4) **E-F6-21** reads: assertions 14 to 17 of that
file; a revision joining an adapted unit and a `std.*` unit is refused typed until an ADR adds a T ↔ ĥ port bridge.
A "phase-selecting point" is a signature unit of T05b's registry (a lifted split, the staged column) or a material
outlet that admits `vapor_liquid` (DECISION F6WO6-7, review ruling 3). Bridge limit (review S1): until that ADR
reconciles D4's owned-variable names `<instance>~x[<local>]` with the v1 ids `<unit>.<local>`, the adapter also refuses
a unit that owns a variable or has a non-material port (`AdapterLimitError`; 9 of the 18 adaptable models have a duty or
work port, `c1.tp_heater` among them), so E-F6-21 is met for units that own no variable.
(5) **Admission:** a v2 unit in a `T` document is refused `unit_coordinate_unsupported(<instance>, T)`, a definition off
the document's coordinate `thermal_coordinate_mismatch(<definition>)`; the legacy constructs' foundation becomes
`design-lane`. (6) D16's and sheet §4.8's T-form mentions read "if one is built; none is in 0.7". Unchanged: Π, the
comparison rule, the retirement rule (on step 1 as amended), the byte freeze, the catalogue. ADR 0057's summary
"first on `nTP-v1`, then from `nTP-v1` to ĥ" reads per (1) and (2).
*Alternatives rejected:* (a) T-form variants of the seed: a second manifest per
unit and a compiler and certificate `T` path (CH07 modules), digests moved, for code only this proof uses; (b) one
comparison on ELEMENTAL: cannot run on Wilson (P3), so it loses five cases, and step 2 is left empty; a port bridge now:
new architecture no corpus case needs. *Affected:* R-929 (M2), E-F6-5, -6, -21. *Migration:* no released byte, no F0
measure; refusal strings as §2.5. *Acceptance:* assertions 1 to 18, `f6wo6_corpus.py --check`.

## 7. What this ruling does not establish

Equivalence of T-form `std.*` rows (none exist), on SYN-001 or pr-c1, or of units outside the seed; convention
equivalence on Wilson (P3); zero-flow equivalence if the 9 cases have no dormant connection (count recorded; E-F6-9 is
that evidence); that the adapter runs in any revision; step 1's floor (OQ-1); any corpus beyond the generator's
definition. Agreement with the legacy units is numerical consistency between two implementations, not empirical
validation; P2's Δ values are this implementation's (a regression cross-check, not a closed form).
