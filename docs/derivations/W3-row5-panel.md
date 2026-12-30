# W3-row5-panel: one hard recycle, one phase-boundary case, a measured-dataset default, two record rulings (W3.1b)

Design lane, `specifier`, 2026-12-11. Branch `wp/W3` (base 38be8d62). Brief `docs/briefs/LINE07-W3-spec-b.md`.
Reference values: `benchmarks/w3/panel/reference.json` from `docs/derivations/scripts/w3_panel_reference.py`
(`--check`; imports `w3_vcm_reference.py`'s PR and flash routines, never `openflowsheet`; about 30 s). Assertion ids
`R5.A<n>`. Numbers below are quoted from the JSON (its keys in brackets); the JSON has 17 digits.

## 0. Authority and scope

This note registers, **before any OpenFlowsheet run**, the two panel cases of Codex review item 2 (row 5,
`docs/LINE07_DECISIONS.md` 2026-11-29) beside W3.1a's Seider VCM: inputs, starts, budgets, the independent
expectations, tolerances, outcome classes and the ledger rows; the measured-dataset item (deferred, default named);
and two rulings for W3-WO1 (section 7). It is consistent with ADR 0063, 0064, 0065 and `docs/derivations/W3-cycle-start.md`
(W4-D1 to W4-D5) as they stand; it amends none. It reuses W3.1a's records (`benchmarks/w3/components.yaml`), method
(`cubic.pr-v1`, k_ij = 0), four outcomes (W3.1a §8) and ledger format (§9).

## 1. What it establishes, and what it does not

**Establishes:** two cases whose expectations come from closed forms or 50-digit solves that never touch the code
under test; a measured hardness for the recycle (spectral radius, conditioning, predicted iteration counts); for the
boundary case the distance of every registered state from the bubble boundary in units of τ_tm; which diagnostic
class (X08-WO4's map) each run must show; and the denominators of the panel ledger.

**Does not establish:** that PR with k_ij = 0 is accurate for HCl/VC/EDC (only that OpenFlowsheet reproduces it);
any property claim against measurement (section 5 defers the dataset); that EO converges for recycles other than
these three purge fractions, from starts other than the registered ones, or with an energy-coupled loop (F4); that
the route surfaces every diagnostic named here (F5, F6 say where that is not yet known). A pass of R5.A11 to A16 is
numerical verification of a solver on a registered loop, not validation of a process.

## 2. Notation and shared conventions

Components in W3.1a's order (C2H4, Cl2, EDC, VC, HCl); a component a case does not feed is an exact `+0.0` on every
connection of that case. τ_tm = 1e-8 (`phase/stability.py:77`); E-F5-3's band is [1e-9, 1e-7] for |tm*|. For a liquid
of composition z at (T, P), tm*_V = 1 − S, S = Σ z_c φ_c^L(z)/φ_c^V(w) at the vapour-like stationary point w (Q5.R1's
tm* = 1 + Σ W(ln W + ln φ(W) − d − 1) at a stationary point equals 1 − ΣW). τ_E: the energy row's declared tolerance.
Outcomes as W3.1a §8 (refused, failed, mismatch, verified); "class" is the diagnostic class of the run's attempt
record by X08-WO4's map (DECISIONs X08-WO4-B-1, C-1, C-2: causes, terminal code, the Q4 rule, `root_absent` note,
failure outcome, `indicator_untracked` note): none, wrong regime, zero flow, ambiguous, numerical.

## 3. The phase-boundary case (PB): stream 10 across its bubble boundary

**Flowsheet.** `std.feed` F9 -> `s9` -> `std.valve` V (`p_spec` P_k) -> `s10` -> `std.flash` D (`pressure_drop` 0,
duty specification Q = 0) -> `s10v` (vapor) and `s10l` (liquid) -> two `std.sink`. F9 is W3.1a's stream 9: EDC
134.39773925925926, VC 201.59660888888889, HCl 201.59660888888889 mol/s, C2H4 = Cl2 = +0.0; 279.15 K; 2634450 Pa (26
atm); liquid (bubble pressure 10.68 atm). The generator claims h9 equals W3.1a's stream-9 h within 1e-12. The valve is
isenthalpic, so the drum point is PH(n9, h9, P_k): T and β there are W3.1a's stream 10 when P_k = 12 atm.

**The boundary.** P* is the p_spec at which the isenthalpic liquid outlet sits on its own bubble point:
**P* = 1094865.3339447224 Pa (10.80548 atm), T* = 279.63960876 K** [`P_star_Pa`, `T_star_K`]; dtm*_V/dP at P* =
8.1705e-7 /Pa, so one τ_tm is 0.0122 Pa of p_spec.

| State | p_spec Pa | P − P* Pa | tm*_V | tm*_V/τ_tm | T_drum K (ref) | β (ref) | vapour mol/s | why it is in the list |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| PB-A | 1215900 (12 atm) | +121034.7 | +0.088935 | +8.9e6 | 279.601752702772 | 0 | 0 | Seider's own valve; ties the panel to VCM.A9 (T10) |
| PB-B | 1094880 | +14.666 | +1.198e-5 | +1198 | 279.639604184359 | 0 | 0 | liquid, 1198 τ_tm above: robustly stable, `near` false |
| PB-C | 1094865.334 | +5.5e-5 | +4.5e-11 | +0.0045 | 279.639608764755 | 0 | 0 | inside τ_tm by 220x: registered **because** it is ambiguous |
| PB-D | 1094850 | −15.334 | −1.253e-5 | −1253 | 279.639175527421 | 2.8101e-6 | 1.51073e-3 | two-phase, 1253 τ_tm below: a vapour 2800x above its tolerance |
| PB-E | 1013250 (10 atm) | −81615.3 | −0.072115 | −7.2e6 | 277.268779531812 | 0.0151934644 | 8.16786910 | clearly two-phase; β, x, y not near zero |

tm*_V of the two-phase states is that of the metastable liquid at its isenthalpic T (`T_liquid_K`), the value the
contract's screen meets when it opens one liquid. The double-precision floor of tm*_V at every state is below 1e-12
(measured, `tm_floor_double`). x, y of PB-D and PB-E are in the JSON (`states[*].x`, `.y`).

**Starts.** *prop*: the route's own start: the valve is `copy_inlet` (`v2_compiled_run.py:28-31`), so x0 at `s10` has
P = 26 atm and the drum opens one liquid with its vapour outlet dormant. *hint*: an `initialization_hint` on `s10`
(W4-D1, W4-F8: a hint on an acyclic connection overrides propagation): amounts = F9's, T = 277.27 K, P = 1013250 Pa
(a two-phase TP state, β_TP = 0.015214, claimed in (0.005, 0.5)); the drum then opens two-phase. **Budget:** the
registered policy's caps (F6-compiled-v1, no override), 60 s wall per run (three units; W3.1a's 300 s is for 16).

**Expected outcome and class per run** (predicted from the start rule above; F6):

| Run | Outcome | Class | Why |
| --- | --- | --- | --- |
| PB-A prop, PB-B prop | verified | none | liquid at x0 and at the solution |
| PB-B hint | verified | **zero flow** | opened two-phase, the vapour outlet vanishes (form `flash_outlet_vapor` to present, or the Q4 rule) |
| PB-C prop | verified with limitation `near_threshold`, or not verified | **ambiguous** | \|tm*\| ≤ τ_tm |
| PB-D prop, PB-E prop | verified | **wrong regime** | opened liquid at 26 atm; the screen finds tm* < −τ_tm and restarts LIQUID -> VAPOR+LIQUID |
| PB-D hint | verified | none | two-phase at x0 and at the solution |
| NC-PB (PB-E prop, iteration cap 1, a test double as X08-WO4-B's) | failed | **numerical** | the harness can say no |

## 4. The hard recycle (HR): a purge loop that closes through an equilibrium

**Flowsheet.** `std.feed` F (HCl 20, VC 50, EDC 30 mol/s; C2H4 = Cl2 = +0.0; 400 K; 486360 Pa = 4.8 atm; vapour, 29.0 K
above its dew point 370.99 K) -> `h1` -> `std.mixer` M (inlets in the order `h1`, `h5`; outlet P = the first inlet's)
-> `h2` -> `std.flash` D (T specification T_D = 330 K, `pressure_drop` 0) -> `h3` (vapor, product) and `h4` (liquid)
-> `std.splitter` S (`split_fraction` 1 − φ to its first `outlet` connection `h5`, the recycle, which closes into M
and is the tear; the second, `h6`, is the purge) ; `h6` -> purge `std.sink`; `h3` -> product `std.sink`. Three
registered states: **φ = 0.1, 0.01, 0.001**. Units used: feed, mixer, flash (T mode, sheet C3), splitter, sink, all at
wp/W3's head; no WO2/WO3 unit.

**Closed form (derivation).** At fixed (T_D, P_D), steady state gives F = V + φ·Lq with V the drum vapour, Lq the drum
liquid; each is an equilibrium phase at (T_D, P_D), so the pair (V, φ·Lq) is a split of F into phases in equilibrium
at (T_D, P_D): it is the once-through flash of F there (unique two-phase split on the tie line through z_F). Hence
x_D = x_F, y_D = y_F, V = V_F, purge = L_F for every φ, and the recycle is **r* = (1 − φ)/φ · L_F** (the generator
checks it is the tear map's fixed point to 1e-40). Once-through [`once_through`]: β_F = 0.59266954553914237,
x_F = (HCl 0.025769579825759097, VC 0.328288101438776, EDC 0.6459423187354649), y_F = (0.31974523875006939,
0.61801430696705285, 0.062240454282877757). Purge L_F = (1.04967346, 13.3721741, 26.3111978) mol/s at every φ. Drum
duty Q = H(products) − H(feed) = **−1577539.472 W at every φ** [`drum_duty_W`].

**What makes it hard, measured** (tear map r -> (1 − φ)·L(F + r) at (T_D, P_D), Jacobian J_T at r* by central
differences at 50 digits; `hard_recycle.states`):

| φ | recycle ratio Σr*/ΣF | \|λ\| of J_T | κ₂(I − J_T) | drum β | substitution passes to 1e-10 | reduced Newton from the seed |
| --- | --- | --- | --- | --- | --- | --- |
| 0.1 | 3.666 | 0.9, 0.6197, ~0 | 16.88 | 0.12702 | 218 | 4 |
| 0.01 | 40.33 | 0.99, 0.9472, ~0 | 216.9 | 0.014341 | 2290 | 4 |
| 0.001 | 406.9 | 0.999, 0.9945, ~0 | 2247 | 0.0014528 | 23014 | 4 |

The spectral radius is exactly 1 − φ (claimed to 1e-25): the amount mode along the tie line. The second eigenvalue is
the composition mode (how the drum's split responds to a feed off the tie line); it also tends to 1. **Beyond Seider**
(W3-cycle-start §3, fact 10): Seider's loop is linear in amounts with gain 0.4 and its x0 has the converged
compositions; here the loop closes only through VLE and a purge, the gain reaches 0.999, κ reaches 2247, the flows span
four decades (purge 1.05 to recycle 26285 mol/s), and the seed is off the tie line, so the first Newton step does not
land on the solution (the reduced Newton on the tear needs 4 steps; on the pass-1 seed, which lies on the tie line, it
needs 1, finding F3).

**Start.** One declared tear, `h5`, hint (W3-cycle-start §4): **pure EDC 30 mol/s, 325 K, 486360 Pa** (HCl, VC,
C2H4, Cl2 omitted = `+0.0`), the same for all φ; liquid (91.4 K below EDC's saturation T at 4.8 atm). x0 is 0.873,
0.988, 0.9989 (max-norm relative) from r*; the drum at x0 is two-phase (β0 = 0.3514), the solution's signature, so a
miss is not a regime artefact. **Budget:** F6-compiled-v1's caps unchanged; 60 s wall per run.

**Expected:** verified at every φ (the reduced-Newton prediction and κ ≤ 2247 do not predict a failure). A miss with
all units built is a **Q7 result** (W3-cycle-start §6 decision rule: one design-lane question, nested-EO tear vs
globalization), recorded `failed` and never re-registered. The φ-ladder is what makes a failure informative.

## 5. The measured dataset (deferred; default registered)

No measured, citable dataset with stated rights for any of the five components is in the repository (searched
`benchmarks/`, `docs/derivations/`), and this session has no network. **Default:** the claim is *cubic.pr-v1 with the
W3 records reproduces EDC's saturation pressure on 300 to 420 K* (EDC carries W3.1a's largest (b) residual, T15, 2.355
K). The generator already emits the PR values at 300, 330, 360, 390, 420 K [`dataset_default.rows`; e.g. 420 K:
526475.31734547338 Pa] and, labelled as an equation of state and not a measurement, CoolProp's Thol-THESIS-2015 values
(|ln ratio| ≤ 0.006). Source to acquire: a primary measured EDC vapour-pressure set (a data paper, not a database
export) whose numbers the repository may hold; who: the build lane lists candidates with citations on the workstation,
the design lane writes the rights check (as `docs/l01-rights-check.md`), the user is asked only if a licence is needed
(Q1). Tolerance when acquired: |ln(P_PR/P_meas)| ≤ 0.07 per point (W3.1a's 3.0 K band times dlnP/dT ≥ 0.0236 /K on
390 to 420 K from the generator's rows); a miss is a **mismatch**.

## 6. Assertions

Tolerances and their floors: T 1e-8 relative and β 1e-8 absolute as W3.1a §6 (solve floor ~1e-11; the smallest
errors worth catching below are each ≥ 100x larger). Vapour amount 1e-9·n_tot = 5.376e-7 mol/s (PB-D's 1.51e-3 is
2800x above it). tm_min 1e-9 absolute: floor < 1e-12 measured (x1000), τ_tm/10, and 15 Pa of p_spec moves it by
1.2e-5. HR flows 1e-6 x the stream's n_tot: the flash-target floor is 1.44e-10 relative (`flow_floor_rel` = ∂lnL/∂lnK
1.44 x 1e-10), the EO row-tolerance floor is that row tolerance times κ ≤ 2247 (an estimate; Q2); a 1 % change of φ
moves r* by 1 %, a swapped splitter order by a factor ((1 − φ)/φ)², a 1 % error in K_EDC moves L_F by ~1.4 %.

| Id | Assertion | Expectation | Tolerance | Miss -> |
| --- | --- | --- | --- | --- |
| R5.A1 | PB-A: T_drum, β = 0, vapour outlet, signature LIQUID; T equals VCM T10 | `phase_boundary.states[0]` | T 1e-8 rel; vapour 5.376e-7 mol/s | failure |
| R5.A2 | PB-B prop: as A1; reported tm_min of the drum = +1.198e-5; `near_threshold` false; no restart cause | `states[1]` | tm 1e-9 abs | failure |
| R5.A3 | PB-B hint: final state as A2; class zero flow on the attempt record | `states[1]`, class | as A2; class exact | failure |
| R5.A4 | PB-C: \|tm_min\| ≤ τ_tm and `near_threshold` true at the drum point, the verdict carrying `near_threshold` (or not VERIFIED); T; β ≤ 1e-8. VERIFIED without the flag is a failure (silent ambiguity) | `states[2]` | T 1e-8 rel | failure |
| R5.A5 | PB-D prop: signature VAPOR+LIQUID; T; β = 2.8101e-6; vapour 1.51073e-3 mol/s; x, y; class wrong regime with an observation `tm_min:<drum>` < −τ_tm on the restarted attempt; final tm_min ≥ −τ_tm | `states[3]` | T 1e-8 rel; β, x, y 1e-8 abs | failure |
| R5.A6 | PB-D hint: final state as A5; class none | `states[3]` | as A5 | failure |
| R5.A7 | PB-E prop: T, β = 0.0151934644, vapour 8.1678691 mol/s, x, y; class wrong regime | `states[4]` | as A5 | failure |
| R5.A8 | Regime contrast: vapour outlet ≤ 5.376e-7 mol/s at A, B, C and equal to the reference (≥ 2800x the tolerance) at D, E; P of `s10` and of the drum = p_spec of its state | states | 1e-9 rel on P | failure |
| R5.A9 | NC-PB: PB-E prop with iteration cap 1 graded failed, class numerical (`residual_norm` observation present), never verified | outcome | exact | failure of the harness |
| R5.A10 | PB drum duty \|Q\| ≤ τ_E and valve ĥ_10 = ĥ_9 at every PB run | spec | τ_E; 1e-12 rel | failure |
| R5.A11 | HR: every component flow of `h1`..`h6` at each φ (90 cells; 36 exact `+0.0`: C2H4, Cl2) | `hard_recycle.states[*]` | 1e-6 x stream n_tot; zeros exact | failure |
| R5.A12 | HR closed form: recycle = (1 − φ)/φ·L_F; purge = L_F and product = V_F, the same at the three φ | `purge_mol_s`, `vapor_mol_s` | 1e-6 rel | failure |
| R5.A13 | HR drum x = x_F and y = y_F at every φ; drum β per φ | `once_through`, `drum_beta` | x, y 1e-8 abs; β 1e-6 rel | failure |
| R5.A14 | HR drum duty −1577539.472 W at every φ; T_D, P_D the specs | `drum_duty_W` | 1e-6 rel + τ_E; 1e-9 rel | failure |
| R5.A15 | HR start: x0 at `h5` equals the hint (amounts and P bitwise, omitted amounts `+0.0`); the drum's first opening VAPOR+LIQUID | hint | bitwise | failure |
| R5.A16 | HR: converged within the caps and 60 s at each φ, outcome verified; iterations, attempts, wall logged beside the predictions (4; 218/2290/23014) | section 4 | budget | failure (Q7 result) |
| R5.A17 | NC-HR: φ = 0.01 with the splitter's `outlet` connections in the order `h6`, `h5` graded failed (A11 listed) | outcome | exact | failure of the harness |
| R5.A18 | Each W3 record's M in its IUPAC interval (section 7 (b)); `elemental_verification: VERIFIED` | `rulings` | interval | failure |
| R5.A19 | ADR 0061 D7 over the W3 records gives `molar_mass_inconsistent` for R-100 and F-100, no refusal | `rulings.adr0061_d7` | exact codes | failure |
| R5.A20 | EDC P_sat on cubic.pr-v1 equals the generator's rows; against the measured set when acquired | `dataset_default.rows` | 1e-8 rel; 0.07 in ln P | failure; **mismatch**; until then `not_yet_acquired(W3-WO11)` |

## 7. Rulings for W3-WO1 (batched)

**(a) T08.A32 amendment for `benchmarks/w3/components.yaml`** (the build lane applies items 1 to 7 in one commit;
both A32 tests failing today must then pass):
1. `VETTED_RECORD_FILES["benchmarks/w3/components.yaml"] = (("C2H4", "Cl2", "EDC", "VC", "HCl"), REPO_ROOT /
   "benchmarks" / "w3" / "records-vetting.json", _w3_vetted)`, with the comment "W3 panel §7 (a)".
2. `W3_VETTING_EQUALITIES = frozenset({"molar_mass_coolprop", "critical_temperature", "critical_pressure",
   "acentric_factor", "ideal_gas_cp_b0_b4", "ideal_gas_cp_range", "cas", "inchi", "inchikey",
   "elemental_composition_formula", "molar_mass_iupac_interval", "rights_eos_source"})`.
3. `_w3_vetted(vetting, component, path)` is true iff `set(equal) == W3_VETTING_EQUALITIES` and every flag is `True`
   (`equal = vetting["retrieval"][component]["equal"]`), `vetting["retrieval_all_equal"] is True`,
   `vetting["retrieval_failures"] == []`, `vetting["records_sha256"] == sha256_of(REPO_ROOT / path)`,
   `vetting["inputs_sha256"] == {"benchmarks/w3/reference.json": sha256_of(...)}` (that file's current digest) and
   `vetting["generator"] == "docs/derivations/scripts/w3_vcm_reference.py"`.
4. The vetting is written by `docs/derivations/scripts/w3_records_vetting.py` (`--check`; CoolProp 8.0.0; never
   `openflowsheet`). Per record: M float-equal to `PropsSI("M", fluid)`; T_c, P_c, ω, b_0..b_4 equal the rounding of
   `w3_vcm_reference.derive_data`'s values to W3.1a §3's decimals (import its `REG`, `REG_CP` and rules); the c_p range
   240/800 K; `cas`, `inchikey`, `inchi` equal the fluid JSON's `CAS`, `INCHI_KEY`, `INCHI_STRING`; the composition
   equals the parse of `identifiers.formula`; M in the IUPAC interval of (b); `rights.source` contains the fluid JSON's
   `EOS[0].BibTeX_EOS`.
   Amended 2026-12-30 (W3-VCKEY, R-1463; X13-spec 13.5): `inchikey_of_inchi` takes the place of `inchikey` in items 2 and 4;
   the key must be the one of the record's InChI, because CoolProp's `INCHI_KEY` of VinylChloride is not.
5. Each record gains `identifiers.inchi` = CoolProp 8.0.0's `INCHI_STRING` (clause (ii) requires `cas`, `inchi`,
   `inchikey`; the records have no `inchi` today).
6. `_vetted_conventions()` reads `document.get("reference_convention")`; `benchmarks/w3/components.yaml` states none
   (`cubic.pr-v1` has no native convention, `methods/cubic_pr.py:12`), and must **not** state `PR-C1-ref-v1`, a
   formation-datum convention in `REACTION_CONSISTENT_CONVENTIONS` (`thermo/conventions.py:21`). `None` groups as its
   own convention in `_one_datum_problems`. The W3 ids are not S07 ids (S07 uses CoolProp names), so `compared`
   stays `CAS_COMPARED_IDS` and the provider test's first assertion holds unchanged.
7. Acceptance: both A32 tests pass; three mutation checks fail their clause: VC's T_c + 0.001 K -> (iv); `inchi`
   removed -> (ii); the file's sha256 changed by one byte without regenerating the vetting -> (iv).

**(b) The elemental bar.** `elemental_verification: VERIFIED` on a record whose M comes from an equation of state means:
**M lies inside the interval Σ_e n_e [A_e,min, A_e,max] of the IUPAC standard atomic weights** (Meija et al., Pure
Appl. Chem. 88 (2016) 265: H [1.00784, 1.00811], C [12.0096, 12.0116], Cl [35.446, 35.457] g/mol). The 1e-6 bar is
withdrawn. Measured [`rulings`]: all five inside, nearest-edge margins 6.70e-5 (C2H4) to 1.15e-4 relative of
half-widths 9.05e-5 to 1.55e-4. Why this bar: an EOS paper's M uses its own atomic weights, which differ from any one
table by up to ~2e-5 (the WO1 measurement); the claim the flag makes is about the formula. The smallest formula error
worth catching at these masses is an isobar (C2H4 against N2 or CO: 1.28e-3 and 1.40e-3 relative outside C2H4's
interval, claimed disjoint); one H atom is 2.8 % or more. The test `test_the_elemental_composition_matches_the_molar_mass`
replaces its `WEIGHTS` and 1e-6 by the interval check (R5.A18).

## 8. The ledger

One JSON line per run in `evidence/W3/<commit>/ledger.jsonl`, W3.1a §9's format with `"case"` one of
`w3-seider-vcm`, `w3-pb-<A..E>-<prop|hint>`, `w3-hr-<0.1|0.01|0.001>`, `w3-nc-<vcm|pb|hr>`, `w3-dataset-edc`, and two
added members: `"class"` (none, wrong regime, zero flow, ambiguous, numerical) and `"predicted"` (section 3's class or
section 4's counts). **Denominators:** 11 positive runs (VCM 1, PB 7, HR 3) over 9 states (VCM 1, PB 5, HR 3), 3
negative controls, 1 dataset comparison (5 points). **Counting:** each run counts once in exactly one of refused,
failed, mismatch, verified; the panel summary prints `verified v / 11, mismatch m, failed f, refused r` and, separately,
`negative controls graded failed k / 3` and the dataset row. Mismatch exists only where a published or measured
expectation exists (VCM.A13, R5.A20); a PB or HR miss is a failure. A run that cannot execute an assertion lists it
`not_yet_built(<WO>)`; it is never counted verified.

## 9. Work orders (appended to W3.1a §14; none may move F0)

| # | WO | Files | Assertions | Identity | Lane |
| --- | --- | --- | --- | --- | --- |
| 9 | **W3-WO8** PB case | `benchmarks/w3/panel/pb/{changeset,revision}.json` (one revision per state, the hint as a second change set); `tests/w3/test_row5_pb.py` | R5.A1 to A10 | no | Opus |
| 10 | **W3-WO9** HR case | `benchmarks/w3/panel/hr/{changeset,revision}.json` (φ as one parameter); `tests/w3/test_row5_hr.py` | R5.A11 to A17 | no | Opus |
| 11 | **W3-WO10** A32 amendment and elemental bar | `tests/test_t08_w2_inventory.py`; `benchmarks/w3/components.yaml` (`inchi`); `docs/derivations/scripts/w3_records_vetting.py`; `benchmarks/w3/records-vetting.json`; `tests/w3/test_w3_records.py` | §7 (a) 7; R5.A18 | no | Sonnet |
| 12 | **W3-WO11** Measured dataset | candidate list, rights check, the data file and R5.A20's test | R5.A20 | no | build lane, then `specifier` (rights) |
| 13 | **W3-WO12** Panel ledger | `scripts/slice_e2e.py --case w3-panel`; ledger rows | §8 | no | Sonnet |

**Order.** WO10 now (independent). WO8 and WO9 need only WO4 (hints) and WO5 (`cubic.pr-v1` selectable), not WO2/WO3:
they run **before WO6** and give the first Q7 measurement on a nonlinear, near-singular loop (F9); WO9 runs φ = 0.1
first. R5.A19 runs with WO2 (the reactor's D7 call). WO12 after WO7. WO11 whenever its rights check closes.

## 10. Findings (each with a default)

- **F1** The A32 admission needs `inchi` on the records and a convention-less file (section 7 (a) 5, 6). *Default:* as
  written there.
- **F2** EOS molar masses are not mass-consistent across Seider's reactions: Σν M/Σ|ν M| = −3.84e-6 (R-100) and
  6.06e-7 (F-100), 4.3e9 and 6.8e8 times D7's 4ε. *Default:* keep them (changing M moves W3.1a's registered numbers);
  the two `molar_mass_inconsistent` notices are expected in the VCM ledger's `notices` and are not failures; stream mass
  flows stay Σ n_c M_c per stream (VCM.A3 unaffected).
- **F3** A seed on the converged tie line makes the purge loop exactly linear for Newton (1 step). *Default:* the
  registered seed is pure EDC; any later recycle registration states whether its seed is on the solution's tie line.
- **F4** The HR steady state is the once-through flash for every φ; its hardness is conditioning and the composition
  mode, not a different solution. *Default:* accept; an energy-coupled variant (adiabatic drum) is registered only
  after R5.A16 passes or fails on this one.
- **F5** Whether the route reports `near_threshold` for a C > 1 drum point in `phase_report` and the verdict is not
  established at 38be8d62 (C = 1's `stability.py:125` sets it; the C > 1 path was not read here). *Default:* R5.A4
  stands; if the flag is absent the assertion is `not_yet_built(X08 carrier)` and a finding to the X08 owner, never a pass.
- **F6** Section 3's classes assume the valve's `copy_inlet` start (P = 26 atm at x0). *Default:* registered; a changed
  start rule re-registers the classes through the design lane before the next run.
- **F7** The HR row-tolerance floor (τ_n x κ) is estimated, not measured. *Default:* 1e-6 relative; a miss at φ = 0.001
  with every row converged goes to the design lane as conditioning evidence, not as a tolerance change.
- **F8** W3.1a §8's 300 s is for the 16-stream case; the panel's runs have 60 s. *Default:* as registered.
- **F9** The panel needs neither the conversion reactor nor the component separator. *Default:* order in section 9.

## 11. Open questions (each with a default)

- **Q1** Rights posture for the measured EDC dataset (*needs the user's preference* only if a licence is involved).
  *Default:* a data paper's numbers, cited, after a rights check in the repository; no licensed database.
- **Q2** F6-compiled-v1's molar-flow row tolerance at HR's scales (*needs a fact*: the first WO9 run's row residuals
  times κ). *Default:* section 6's 1e-6.
- **Q3** Does the C > 1 stability path set `near_threshold` (*needs a fact*: one WO8 run at PB-C). *Default:* F5.

## 12. Reproduce

    PATH=<main>/.venv/bin:$PATH python docs/derivations/scripts/w3_panel_reference.py --check   # about 30 s; CoolProp 8.0.0
