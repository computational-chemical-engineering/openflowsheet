# X08-decanter-registration: the VLLE decanter and E-F5-4's systems (X08, LINE07 W2.1)

Design lane (`specifier`), 2026-12-04, brief `docs/briefs/LINE07-X08-spec.md` (main 001b2f29). Reference values:
`benchmarks/x08/reference.json`, written by `docs/derivations/scripts/x08_reference.py` (mpmath, 50 digits, imports
nothing of `openflowsheet`; `--check` recomputes and byte-compares; `--floor` measures the evaluation floor). The JSON
governs every number; this text quotes 17 significant digits.

## 0. Authority and scope

- **Authority.** ADR 0064 D1, D2, D3, E-F5-3, -4, -5, -10, risk 3; ADR 0065 D2, D7, D8, D9, D16, E-F6-4, -9, -10; the
  rulings Q1.A3, A4, A7, Q4.R3, R9, R13, Q4.A1 to A16, Q5.R1 to R8, Q5.A1 to A10, Q8.A3, A5, A7; the sheet
  `docs/derivations/F6-std-seed.md` §3 (C3 to C7, tolerance classes), §4.7, §4.10, F6S.A6; the slice note §7 step 2
  and §9 item 5. This document changes none of them; where it needs a change it says so in section 9.
- **Scope.** E-F5-4's two systems with every parameter; the registered states that W2's gate (E-F5-3, -4, -5, -10;
  E-F6-9, -10) runs on; the decanter flowsheet case; numbered assertions X08.A1 to A26; the work-order table.
- **Extraction is not in 0.7's W2.** W2 registers the decanter only. A multistage extractor needs a cascade of
  equilibrium stages with counter-current recycles (a template or a column unit, ADR 0065 D13, preview) and a
  liquid-liquid method whose distribution coefficients are worth reporting; neither is on the decanter's critical path,
  and the slice note's critical path names "X08 rest" after W3. Default kept: extraction goes to "X08 rest".

## 1. Why these choices (the argument)

- **Two systems, two jobs.** E-F5-4 (i), MG, is a `split` test-only method with closed forms: its LLE is
  T- and P-independent (A constant), its three-phase line is one scalar equation, and its enthalpy is linear in T. It
  carries every F5 service assertion (E-F5-3, -4, -10, Q1.A3, A4, A7) and E-F6-10 (f). E-F5-4 (ii), PR, is
  `cubic.pr-v1`, a registered method that ships in the wheel; it is the only one of the two that the public route and
  the wheel replay can run, so it carries the decanter case, E-F6-10 (b) and (e), and the PR halves of E-F5-3/-4.
- **Default changed, with reason:** E-F5-4 (i) says "synthetic Antoine". MG's vapour pressure is the Antoine form with
  C = 0, ln P_sat = ln P_r + (L/R)(1/T_b − 1/T): SYN-001's own form, so MG is the sheet method `test.syn001-elemental`
  (sheet §2) with a γ factor and its own records. With C ≠ 0 the latent heat becomes T-dependent and every enthalpy
  closed form gains a term while the flash under test gains nothing.
- **A new unit, not `std.flash`.** `std.flash` declares `{vapor: vapor, light_to_heavy: [liquid]}`, so both liquids of
  a VLLE drum leave by `liquid`: it cannot decant. Re-declaring its ports would change F6S.A6's case and §4.10's row.
  X08 adds `std.decanter` (section 4) with §4.7's rows verbatim on the port set {vapor, light, heavy}.
- **One VERIFIED case, degenerate on purpose.** The decanter drum is a binary PH point at π = C + 1 = 3: T is fixed by
  equilibrium at T3(P), and only ĥ decides the three amounts (as F6S.A6 does for C = 1). A dropped energy row, a T
  specification taken for ĥ, or a permuted port each moves a registered number by many tolerances.

## 2. The systems (every input is the double nearest the decimal shown; the generator evaluates at that double)

R = 8.31446261815324 J/(mol K); T° = 298.15 K (double), P° = 1e5 Pa; convention `ELEMENTAL-ref-v1`, anchor `ig` with
datum 0 for every component (no formation data), so h = 0 at the ideal gas at (T°, P°).

**MG** (test-only, `split`: VAPOR ideal gas; LIQUID ideal solution × γ; candidates {VAPOR, LIQUID, LIQUID.2}).

| Comp. | M kg/mol | c_p J/(mol K) | L J/mol | T_b K (at P_r) | v_L m³/mol |
| --- | --- | --- | --- | --- | --- |
| MA | 0.08 | 100 | 28 000 | 340 | 1.2e-4 |
| MB | 0.12 | 140 | 32 000 | 360 | 1.0e-4 |

g^E/RT = A x_A x_B, A = 2.4; P_r = 1e5 Pa. Per mole: ln f_c^L = ln x_c + ln γ_c + ln P_r + (L_c/R)(1/T_b,c − 1/T) +
v_c(P − P_r)/(RT), ln γ_A = A x_B², ln γ_B = A x_A²; f_c^V = y_c P; h_c^V = c_p,c(T − T°); h^L = Σ x_c[c_p,c(T − T°) −
L_c + v_c(P − P_r)] (h^E = 0 because A is T-independent); v^V = RT/P, v^L = Σ x_c v_c. Gibbs–Helmholtz on ln f^L
gives exactly this h^L (the Psat term gives −L, the Poynting term v(P − P_r)). Unequal M, c_p, L, T_b and v make a
permuted component index visible everywhere.

**SL** (test-only, `split`, for Q8.A5 only): components SW (solvent) and S; candidates {LIQUID, SOLID(S)}, no vapour;
ideal liquid; pure solid S with ln x_S,sat = −(Δh_fus/R)(1/T − 1/T_m), Δh_fus = 20 000 J/mol, T_m = 350 K, so
tm_S = ln x_S,sat − ln x_S (claim `exact`).

**PR** (`cubic.pr-v1`, `single`; records synthetic, `synthetic: true`; values near the literature but cited as nothing).
Ω_a = 0.45724, Ω_b = 0.07780, κ = 0.37464 + 1.54226 ω − 0.26992 ω² for every ω (all ω here < 0.49), van der Waals
one-fluid mixing a_ij = (1 − k_ij)√(a_i a_j), b = Σ x_i b_i; ideal gas c_p/R = b0 (b1 to b4 = 0, validity 200 to
1000 K). These constants are the legacy `pr_c1`'s (`thermo/pr_c1.py:203-206, 285`); finding F1.

| Record | T_c K | P_c Pa | ω | M kg/mol | b0 = c_p/R |
| --- | --- | --- | --- | --- | --- |
| W (water-like) | 647.096 | 22 064 000 | 0.3443 | 0.018015268 | 4.0 |
| H (n-hexane-like) | 507.6 | 3 025 000 | 0.3013 | 0.08617536 | 17.0 |
| HO (heavy-oil pseudo-component) | 800 | 1 500 000 | 0.45 | 0.312 | 80.0 |

k_ij (synthetic-labelled): W–H 0.5, W–HO 0.5, H–HO 0. W carries water's InChIKey so Q4.R3's water key applies.
Character: Venkatarathnam–Oellrich's Π (q* = 1, > 1 liquid-like), F1.

## 3. Registered states (17 digits; the JSON key in brackets)

**MG.** LLE (T- and P-independent): x_A^I = 0.170715169797123 (Q5.A6's binodal), x_A^II = 1 − x_A^I, activity
0.88936567604749969 in both; ρ_I = 1094.3495192808642, ρ_II = 744.76208764071506 kg/m³ [`MG_LLE`].
- **MG-LL** TP 300 K, 1e5 Pa, z_A = 0.4: LIQUID (x_A^I), LIQUID.2 (x_A^II), β_II = 0.34815577453357238; vapour
  stationary point tm* = 0.65774117361550175 [`MG_LL`]. As one liquid the feed fails with tm*_min =
  −0.054747584305570843 at W_A = 0.85626449193307683.
- **MG-PBETA** P = 1.5e5 Pa, z_A = 0.1, VAPOR β = 0: T = 347.59886429668441 K, y_A = 0.57958349463115275.
- **MG-TBETA** T = 370 K, z_A = 0.1, VAPOR β = 1: P = 147 662.02980361827 Pa, x_A = 0.0061687431084937893.
- **MG-TV** T = 365 K, z_A = 0.1, n = 1 mol, V = 0.00830155668272007 m³ (the double; designed for β_V = 0.4):
  P = 147 295.07252470929 Pa, x_A = 0.016490168839704351, y_A = 0.2252647467404435, β_V = 0.4 (to 17 digits).
- **MG-VLLE** P = 1.2e5 Pa, z_A = 0.5: T3 = 335.84499059449223 K, y_A = 0.65622673348371344 (heteroazeotrope); the
  three-phase interval is h ∈ [−25 474.40112866093, −5 553.0887398324503] J/mol, LIQUID.2 vanishing at its top. PH
  points (ĥ the double fed to the flash): **1/3** ĥ = −188 339.63665718105 J/kg: β_V = 0.22607414174480804,
  β_LIQUID = 0.44059252492185859; **2/3** ĥ = −121 935.26202775277 J/kg: β_V = 0.45214828348961616, β_LIQUID =
  0.38118504984371716. Sweep: ĥ from −297 758 to 80 535.674519248302 J/kg, dew at 345.26306209937356 K.
- **MG-NP** (near-pure) P = 1e5 Pa, z_A = 1e-7, ĥ = −61 175.03987097674 J/kg: T = 359.99999393503704 K, x_A =
  9.9447951668952384e-9, y_A = 1.9005524381814483e-7, β_V = 0.49999989177462949 (bubble 359.999939014 K, dew
  359.999996809 K).
- **MG-REL** relabel path, TP 300 K, 1e5 Pa, z_A = 0.5 → 0.9 → 0.5.
- **MG-VB** bubble boundary path: P = 1.5e5 Pa, z_A = 0.1, T from T_bub − 1 K to T_bub + 1 K, boundary = MG-PBETA's T.
- **MG feeds** (liquid reference, 300 K, 1e5 Pa unless stated): F1 z_A 0.1 pass (tm*_min 0.70482155636195984, liquid
  trials all trivial); F2 0.4 fail (−0.054747584305570843); F3 0.2 fail (−0.035842868971656784); F4 0.1 at 380 K fail
  (vapour, −2.6000401892681312); F5 0.9 pass (0.67154391814020127).

**SL.** T = 300 K, 1e5 Pa, n_S = 1 mol/s, n_SW from 1.5 to 3.0 mol/s: x_S,sat = 0.31808043103273077, the solid
vanishes at n_SW = 2.143858918806291085 mol/s; at n_SW = 1.5 the solid amount is 0.300327093895149693 mol/s;
tm_S(one liquid) = −0.22916026853275968 at 1.5 and +0.24084336071297587 at 3.0 [`SL_DILUTION`].

**PR.**
- **PR-LL** TP 300 K, 5e5 Pa, z_W = 0.5 (E-F6-10 (e)): FLUID x_W = 3.9142257320653158e-4, FLUID.2 ln x_H =
  −49.404576025400649 (x_H = 3.5e-22), β_FLUID.2 = 0.49980421207758434; ρ 660.49593376621318 and 847.60375961063353
  kg/m³; Π 11.30 and 15.60 (both liquid-like); vapour stationary point tm* = 0.93295444536891319.
- **PR-VLLE** P = 101 325 Pa: T3 = 335.16777575300861 K; FLUID (hexane-rich) x_W = 0.0018966551956604988; FLUID.2
  (vapour) y_W = 0.19317161358314697; FLUID.3 (aqueous) ln x_H = −40.634043135091698; ρ 627.85492583301395,
  2.7423489294149541, 826.57877632032039 kg/m³; Π 9.857, 0.90973460081177385, 13.62.
- **PR-LB** LLE boundary path: P = 5e5 Pa, z_W = 1e-3, T from T_bd − 2 K to T_bd + 2 K, T_bd = 319.99011095045775 K
  (the aqueous phase vanishes above it).
- **PR-INV** (E-F6-10 (b)) W/HO, z = (0.5, 0.5), 5e5 Pa: at T_a = 300 K ρ_oil 840.87029929591272 < ρ_aq
  847.60375961063353; at T_b = 360 K ρ_oil 818.95607210937147 > ρ_aq 810.07794238263809; the densities tie at T_x =
  327.68689559106283 K (at its double, |Δ ln ρ| < 1e-12). Both phases liquid-like at both T (Π > 12).
- **PR-WSAT** pure W at 101 325 Pa: T_sat = 374.52605110843489 K (sanity for Q4.A8 and Q5.A10 (a)).

**Labels** (Q4.R3: water key, else definition order; richer → higher ordinal). MG: LIQUID = MA-poor (x_A^I),
LIQUID.2 = MA-rich. PR-LL: FLUID = hexane-rich, FLUID.2 = aqueous. PR-VLLE: FLUID = hexane-rich, FLUID.2 = vapour,
FLUID.3 = aqueous (the labels do not follow the characters; routing does). PR-INV: FLUID = oil-rich, FLUID.2 = aqueous.

## 4. The decanter

**Unit `std.decanter`** (new, `src/openflowsheet/std/`). Ports `inlet` (material, many), `vapor`, `light`, `heavy`
(material outlets), `duty` (energy, inlet); parameter ΔP ≥ 0 (non-structural); owned ĥ_D (`specific_enthalpy`);
point `drum` = PH(n_D, ĥ_D, P_D), n_D,c = Σ_k n_k,c, P_D = P_1 − ΔP, candidates the method's, no declared phase;
`phase_routing: [{point: drum, vapor: vapor, light_to_heavy: [light, heavy], solids: null}]` (Q4.A16's T3). Rows: §4.7's
FLS-energy, FLS-n:<port>:<c>, FLS-h:<port>, FLS-P:<port>, FLS-Pin:<k> verbatim, labelled DEC-*, with <port> ∈ {vapor,
light, heavy}; specifications as §4.7 (duty; T on a routed outlet = the drum's T, C3). Forms `flash-dormant` (inlet →
DEC-energy) and `flash-outlet-<port>` for each of the three ports; reactivation ĥ_D `unit_code`, outlets `phase_outlet`;
`t_seed` T_spec. **Coverage row** (E-F6-9 adds it beside §4.10's, which stays byte-unchanged):

| Unit | Rows changed by `h_mass` | Forms (trigger → swap) | Reactivation | `t_seed` |
| --- | --- | --- | --- | --- |
| decanter | `DEC-energy`, `DEC-h:<port>`, `DEC-n` | inlet → `DEC-energy` (ĥ_D); outlet port → `DEC-h:<port>` (vapor, light, heavy) | ĥ_D `unit_code`; outlets `phase_outlet` | T_spec |

**The case** (change set `benchmarks/x08/changeset.json`, by the frozen schemas; no phase declared on any unit, port,
connection or specification, no `phase_assertion`): components W, H (records `benchmarks/x08/components.yaml`, from
section 2); method `cubic.pr-v1` with the W–H k_ij parameter set; The change set lists HO last in `component_set`, in no substream and with no feed, because the registered `pr_kij` set names it (ADR 0061 D10); HO is absent from every port, point and row, so C = 2 (design round 5, ruling 2). `mat-v1` on `h_mass`; units `feed` (`std.feed`, T
form: n_W = 40, n_H = 60 mol/s, T = 300 K, P = 101 325 Pa), `decanter` (`std.decanter`, ΔP = 0, duty spec Q_spec =
1 155 601.09751954 W, the double), sinks `vap`, `lig`, `hvy`; connections feed.outlet → decanter.inlet,
decanter.{vapor, light, heavy} → {vap, lig, hvy}.inlet. The feed is LL at 300 K (ĥ = −625 240.64386477282 J/kg,
ṁ = 5.89113232 kg/s, β_aq = 0.399764192851). Drum: T = T3, ĥ_D = −429 081.22412192448 J/kg. Outlets (mol/s; J/kg):

| Port | Phase | n_W | n_H | n_total | ĥ |
| --- | --- | --- | --- | --- | --- |
| vapor | FLUID.2 (vapour_like) | 3.86343227166294 | 16.136567728337063 | 20.0 | 57 727.526513869111 |
| light | FLUID (ρ 627.85) | 0.083351896525164513 | 43.863432271662937 | 43.9467841682 | −283 382.26722368547 |
| heavy | FLUID.3 (ρ 826.58) | 36.053215831811896 | 8.1246244883187392e-17 | 36.0532158318 | −2 371 749.4747428518 |

**VERIFIED route.** The public route (the CLI's `api` operations: commit the change set, `solve` with the registered
default policy), a v2 bundle, and the replay of that bundle from the wheel in both directions, as `scripts/slice_e2e.py`
S-1 and S-5 do for FB-04 (default: a `--case x08-decanter` selection in that script, not a second script; O3).

## 5. Tolerances, floors and margins

**Measured floor** (`x08_reference.py --floor`, every operation rounded to 53 bits at the registered values):
max |Δ ln f| = 0.0 on MG's binodal, 5.33e-15 on PR-VLLE. **Solve floor:** D1's ln-fugacity target 1e-10 maps to
|δx| ≤ 1e-10/|∂ ln f/∂x| ≲ 1e-10 at the registered states (∂ ln f/∂x ≥ 1.8 on MG's binodal, ≥ 1/x elsewhere), to
|δ ln x| ≲ 1e-10 for traces, and to |δT/T| ≲ 1e-10/(L/(RT)) ≈ 1e-11 at a bubble point.

| Quantity | Tolerance | Over the solve floor | Smallest error worth catching |
| --- | --- | --- | --- |
| x, y (x ≥ 1e-2) | 1e-8 absolute (E-F5-4) | ×100 | Poynting dropped: 1.7e-3 in ln f (estimate: ≈ 1e-3 in y); A as float32: ≈ 5e-8 (estimate) |
| ln x (x < 1e-2) | 1e-8 absolute | ×100 | Ω_a = 0.45724 vs 0.4572355: ≈ 1e-5 in ln x (estimate; invisible to 1e-8 absolute at x = 3.9e-4) |
| T, P (free variable, E-F5-10) | 1e-8 relative | ×1000 | Poynting dropped at MG-PBETA: T = 347.66421698080627 K, 1.9e-4 relative (generator) |
| β | 1e-8 absolute (relative where E-F5-10 says so) | ×100 | 1/3 and 2/3 permuted: 0.226 |
| ρ, Π | 1e-8 relative | composition error ×(∂ ln ρ/∂x) ≲ 1e-10 | light and heavy swapped: 0.275 in ln ρ |
| Decanter amounts | 1e-8 relative + 3.2e-5 mol/J × τ_E (class S; max \|∂n_p/∂H\| = 3.114e-5 mol/J, JSON `dn_dH_mol_per_J`) | ≥ 7 decades below τ_E (ADR 0007 D2.4) | ports permuted: ≥ 7 mol/s |
| Decanter ĥ, T | ĥ within τ_E/ṁ (class S); T within 1e-8 relative | as above | ΔP ≠ 0 applied: T3 moves by kelvins per 1e4 Pa (estimate) |
| Same-T at π = C + 1 | 1e-9 K (Q1.A3) | T3 is fixed by equilibrium, not by ĥ | none |

## 6. Assertions

"Ref" is the JSON value. Every assertion runs on states with non-zero expected values unless it names a vanishing.

**E-F5-4 (systems) and E-F5-3 (Q4, Q5)**
- **X08.A1 Method evaluation** (cheapest falsifier; before any flash). At PR-VLLE's T3, P and Ref compositions,
  `cubic.pr-v1` gives |ln f_i^p − ln f_i^q| ≤ 1e-12 for every pair (floor 5.3e-15, ×190), ρ within 1e-12 relative and
  Π on the Ref side of 1; MG's method at MG-LLE likewise. Catches F1's constants before a flash hides them.
- **X08.A2 MG LLE** (MG-LL): signature {LIQUID, LIQUID.2}, no VAPOR; x_A of LIQUID and LIQUID.2 within 1e-8 of
  x_A^I, x_A^II; β within 1e-8; stability pass, claim `local`, trials reaching active phases reported (Q5.A4).
- **X08.A3 MG VLLE** (MG-VLLE, both PH points): signature {VAPOR, LIQUID, LIQUID.2}; T within 1e-8 relative of T3;
  x_A of the liquids equal to X08.A2's values within 1e-8 (the non-vanishing control: a T- or P-dependent A moves
  them); y_A and the three β within 1e-8 relative.
- **X08.A4 PR LLE** (PR-LL): signature {FLUID, FLUID.2}, both `liquid_like`, no `vapour_like` phase; FLUID x_W within
  1e-8; FLUID.2 ln x_H within 1e-8 of −49.404576025400649 (an implementation returning x_H = 0 fails); β within 1e-8;
  ρ within 1e-8 relative.
- **X08.A5 PR VLLE** (the decanter drum, also as a test-only PH point at its (n, ĥ_D, P)): signature {FLUID, FLUID.2,
  FLUID.3}; FLUID.2 `vapour_like`, the others `liquid_like`; T within 1e-8 relative of T3; FLUID x_W, FLUID.2 y_W within
  1e-8; FLUID.3 ln x_H within 1e-8; ρ within 1e-8 relative.
- **X08.A6 Order** (Q4.A1) on X08.A2 to A5's states: trials forward and reversed give identical labels (section 3's
  table) and state vectors that are bitwise permutations; Q4.A2's prefix scan holds on every record.
- **X08.A7 Relabel** (Q4.A3, MG-REL): the 0.5 → 0.9 step records `relabel(<point>: LIQUID.2->LIQUID)`, the 0.9 → 0.5
  step `relabel(<point>: LIQUID->LIQUID.2)`; the final state compares `SAME` under `same_root` with a run opened
  directly at z_A = 0.5; {LIQUID.2} alone is never constructed (Q4.A6).
- **X08.A8 Feeds** (Q5.A4, A7): F1 to F5 classified as section 3 (100 %); each fail carries a witness with tm* within
  1e-8 of Ref and the verifier reproduces it within 1e-12 (Q5.A3); every |tm*_min| is outside [1e-9, 1e-7] (the
  generator claims it); F1 and F5 report every liquid trial trivial.
- **X08.A9 Boundary paths** (Q5.A9 (c)): on MG-VB and PR-LB, ι is defined at both path ends with opposite signs, and
  the bracket the controller refines contains Ref's boundary T within 1e-8 relative.

**E-F5-10 and Q1**
- **X08.A10 PBETA, TBETA, TV** (MG): PBETA T within 1e-8 relative, y_A within 1e-8 relative; TBETA P within 1e-8
  relative, x_A within 1e-8 relative; TV P, x_A, y_A, β_V within 1e-8 relative. Mutation: without the Poynting term
  PBETA's T is 347.66421698080627 K (1.9e-4 relative, 1.9e4 tolerances; generator claim).
- **X08.A11 Binary PH at π = C + 1** = X08.A3's two points (E-F5-10's clause). **Q1.A3:** both T equal within 1e-9 K;
  β_V differ by 0.22607 (> 1e-3); Σ_p ṁ_p ĥ_p = ṁĥ within 1e-11 relative at each.
- **X08.A12 Sweep** (Q1.A4 [gen]): 200 points linear in ĥ over the sweep range at MG-VLLE's (z, P): T_{k+1} ≥
  T_k − 1e-9 K; at least two consecutive equal T within 1e-9 K (Ref: about 104 points on the plateau, generator claim
  ≥ 3); at least one step with ΔT > 1 K (generator claim on the vapour side).
- **X08.A13 Near-pure** (Q1.A7, MG-NP): no check reports `temperature_degenerate`; the verifier's independent PH split
  equals the solver's within the split tolerance with no substitution; T within 1e-8 relative, β_V within 1e-8, x_A
  and y_A within 1e-8 relative of Ref.

**E-F5-5**
- **X08.A14 Q8.A3 and Q8.A7** run as the rulings register them (no number added here).
- **X08.A15 Q8.A5** (SL): on n_SW from 1.5 to 3.0 mol/s the SOLID(S) amount reaches `+0.0` at an attempt boundary with
  cause `BOUND_BLOCKED`; tm_S changes sign inside the bracket, which contains n_SW = 2.143858918806291085 within 1e-8
  relative (finding F6); at n_SW = 1.5 the solid amount is within 1e-8 relative of Ref, claim `exact`.

**E-F6-10**
- **X08.A16 (b) Inversion** (PR-INV, a test-only T3-routed probe unit, T specification on its drum, 300 K then 360 K
  warm-started): at 300 K FLUID → `light`, FLUID.2 → `heavy`; at 360 K the first closure is
  `routing_order_changed(<unit>)`, the adjacent transposition opens and closes with FLUID → `heavy`, FLUID.2 → `light`;
  no `near_threshold` at either (|Δ ln ρ| = 0.0080 and 0.0109 ≥ 800 × 10 τ_ρ); densities within 1e-8 relative. (d) at
  T = T_x's double the pair is flagged `near_threshold`.
- **X08.A17 (e)** PR-LL in `std.flash` (feed at 300 K, 5e5 Pa, Q = 0): both FLUID phases leave by `liquid`; `vapor`
  dormant, ĥ bitwise its label; X08.A4's values at the drum.
- **X08.A18 (f)** MG-LL in a test-only probe `{vapor: null, light_to_heavy: [light, heavy]}`: LIQUID.2 (744.76 kg/m³)
  → `light`, LIQUID (1094.35) → `heavy`. Mutation: routing by slot ordinal sends LIQUID to `light`.
- **X08.A19 (g)** Q4.A16's vectors (1) to (10) and its mutation controls, verbatim (no number added).

**The decanter (E-F6-9, the W2 case)**
- **X08.A20 Unit**: `std.decanter`'s manifest validates (ADR 0065 D2's rules, routing ports outlets of the drum's
  side); its rows are §4.7's with the port index set {vapor, light, heavy}; `docs/derivations/F6-std-seed.md` §4.7,
  §4.10 and F6S.A6 and `std.flash`'s manifest are byte-unchanged (`git diff` empty on them).
- **X08.A21 Zero-flow coverage** (E-F6-9 [gen]): the generated check reproduces section 4's row for every dormancy
  pattern × specification: inlet dormant (every form selected, Q = 0 under a duty spec); `vapor` dormant at the feed's
  own LL state (decanter Q = 0: light and heavy carry the feed's split at 300 K, 101 325 Pa, `vapor`'s ĥ bitwise its
  label); `heavy` dormant at a one-liquid state (a lone liquid leaves by `light`, Q4.R13; finding F4). Label-input
  counter 0.
- **X08.A22 Case** (section 4): `VERIFIED`; no phase declared anywhere (the test asserts the change set has none);
  drum signature {FLUID, FLUID.2, FLUID.3}; routing as the table; outlet amounts within 1e-8 relative + 3.2e-5 mol/J
  × τ_E (class S, section 5), trace amounts (heavy n_H) within 1e-8 relative in ln; each
  outlet ĥ within τ_E/ṁ_port; drum and outlet T within 1e-8 relative of T3; Q = Q_spec exactly.
- **X08.A23 Energy**: |Σ ṁĥ_out − ṁĥ_feed − Q| ≤ τ_E. **Not alone:** a decanter that routes everything to `light`
  closes energy exactly and fails A22 by 20 and 36 mol/s.
- **X08.A24 Mutations** (test doubles): `light` and `heavy` swapped in the manifest fails A22 (n_total differ by
  7.89 mol/s); a router by slot ordinal sends FLUID.2 (the vapour) to `light`; a T specification read as ĥ fails A22.
- **X08.A25 Replay**: the case's v2 bundle replays from the wheel and from the checkout in both directions with the
  replay class `identical` and bitwise floats, as S-5.

**Generator**
- **X08.A26** `x08_reference.py --check` exits 0 (51 claims hold, JSON byte-identical, 50- and 60-digit chains agree to
  1e-40); `--floor` exits 0. The claims include every "generator claims" above, the LL/VL stability of each state, the
  heteroazeotropes, the characters' |Π − 1| ≥ 1e-2, the density orders, and the decanter's pairwise-distinct outlets.

## 7. Coverage of W2's gate

| Exit | Covered by | Registered elsewhere (unchanged) |
| --- | --- | --- |
| E-F5-3 | A2 to A9; Q5.A6's NC/NS on MG's A = 2.4 (same model) | Q4.A4, A5 [gen]; Q4.A8, A9 on `cubic.pr-v1` water (record W; PR-WSAT sanity); Q4.A10, A11; Q5.A1, A2, A3, A5, A6; Q5.A8 (W4b), A10 (a) on record W |
| E-F5-4 | A1 to A5 | none |
| E-F5-5 | A14, A15 | Q8.A3, A7 |
| E-F5-10 | A10, A11 | none |
| E-F6-9 | A20, A21 | §4.10's rows for the seed |
| E-F6-10 | A16 (b, d), A17 (e), A18 (f), A19 (g), A22 | (a) inside E-F6-5; (c) Q4.A12 |

**Excluded with reason:** Q5.A10 (b) [gen] (two distinct non-trivial FLUID minima): no state here; F5-W1's generator
finds one on record W or W/H (it is a generator search, not a registered value). E-F5-9 is not in W2's gate; its O-2
clause may run on every state above.

## 8. What an implementation reports when it cannot run an assertion

- A refused point, a stream point that cannot be evaluated, or a check that cannot run makes the run not `VERIFIED`
  (D-S6); the test asserts the grade and the typed reason, and the dependent assertions are reported **failed**.
- Before a work order exists, its assertions are listed as `not_yet_built(<WO>)` in the test module docstring, never as
  passes. A1 and A4/A5 need F4-WO5; A2 to A13 need F5-W2 (A8 F5-W1, A9 F5-W4); A16 to A19 need F6-W4b; A17 F6-W5b;
  A20 to A25 the X08 WOs.
- `cubic.pr-v1` refusing a W/H composition (domain) is `out_of_domain` typed, and A1 then fails, not skips.

## 9. Findings (each with a default; the orchestrator routes them; no ADR is amended here)

1. **F1** ADR 0063 does not fix `cubic.pr-v1`'s Ω_a, Ω_b, R, κ(ω) (1976 or 1978 above ω = 0.49), the mixing rule
   or its identification rule (O-11). *Default:* the legacy `pr_c1` constants, vdW one-fluid with (1 − k_ij), VO's Π
   with q* = 1. If F4-WO5 chooses otherwise, change `INPUTS` and re-emit; A1 decides first.
2. **F2** ADR 0063 does not fix `cubic.pr-v1`'s ideal-gas c_p form or the anchor of a record without formation data.
   *Default:* m01's form c_p/R = Σ b_k (T/1000 K)^k, anchor `ig` datum 0 (FB-04's precedent).
3. **F3** ADR 0065 D16's seed has no decanter. *Default:* X08 adds `std.decanter` as a line note on D16 (no change to
   any seeded unit); it enters E-F6-4's matrix like any new unit.
4. **F4** D9 / Q4.R13 send a lone liquid to the first `light_to_heavy` port whatever its density, so a decanter's
   lone aqueous phase leaves by `light`. *Default:* the rule as written (Q4.A16 (8) registers it); a density-
   threshold routing of a lone liquid is a later ADR, not 0.7.
5. **F5** E-F6-10 (f)'s `vapor: null` decanter has no public unit. *Default:* a test-only probe in F6-W4b; a public
   two-port decanter is "X08 rest".
6. **F6** Q8.A5 says "within F5's 1e-8 relative in T" for a dilution path, whose parameter is n_SW. *Default:* read as
   1e-8 relative in the path parameter.
7. **F7** E-F5-4's "1e-8 absolute" is vacuous for traces (3.5e-22, 2.3e-18 here). *Default:* this registration adds
   |Δ ln x| ≤ 1e-8 for every x < 1e-2 (a strengthening; record it in ADR 0064's next amendment).
8. **F8** VO's Π is exactly 1 for an ideal gas, so a low-pressure vapour approaches Q4.R9's flag band (Π_V = 0.9097 at
   101 325 Pa, 9e3 bands away). *Default:* no change; a fact for O-11.
9. **F9** A new built-in unit descriptor moves served registry digests. *Default:* X08-WO2 registers the move in the
   same work order (`tests/test_t08_w2_surface_digest.py`'s `without_<pkg>` pattern).
10. **F10** Slice risk 5: no accepted decision of ADR 0064 or 0065 is falsified by this case; F1 to F6 are silences.

## 10. Open questions (each with a default)

| # | Question | Kind | Default |
| --- | --- | --- | --- |
| O1 | `cubic.pr-v1`'s constants and Π rule | needs a fact: F4-WO5's implementation | F1's |
| O2 | τ_E of `std.decanter` (ADR 0063 D6 reading) | needs a fact: F4's τ_E for the unit's connections | per unit, its connections (FB04 O2) |
| O3 | Extend `scripts/slice_e2e.py` with `--case` or add a sibling script | the user's preference (CI cost) | `--case x08-decanter` in the same script |
| O4 | Extraction (multistage) in 0.7 | the user's preference | "X08 rest", after W3 |

## 11. What this does not establish

- Every value is a closed-form or 50-digit consequence of the registered potentials, not a measurement. The records
  are synthetic; agreement with real water/n-hexane (T3 = 335.17 K against the known heteroazeotrope near 335 K) is a
  coincidence carrying no weight. PR's liquid densities are poor (water 848 kg/m³); nothing here validates them.
- The tm*_min values are global minima of binary trial functions; they say nothing of an implementation's local
  search on more components. Nothing tests C > 2, an electrolyte, a solid solution or an adsorbed phase beyond Q8.A7.
- The floor is measured on the method's equations in 53-bit arithmetic, not on the v2 solve; O-2's measurement closes
  that.

## 12. Work orders (W2; slice §7 step 2 order; none may move F0)

| # | WO | Files | Assertions / exits | Identity | Lane |
| --- | --- | --- | --- | --- | --- |
| 1 | **X08-WO1** Records and test methods | `benchmarks/x08/components.yaml` (W, H, HO, k_ij set); `tests/f5/x08_methods.py` (MG, SL test-only compositions); a test that both equal `reference.json`'s `inputs` | A26 | no | Sonnet |
| 2 | **F4-WO5** `cubic.pr-v1`, batching | `methods/cubic_pr.py`; `scripts/bench_batching.py` | E-F4-1 (iii), E-F4-7, E-F4-3 cubic clause; A1 | no | Opus |
| 3 | **F5-W1** Stability, trial sets | `phase/{stability,trials}.py` | Q5.A1 to A7, A10; A8 | no | Opus |
| 4 | **F5-W2** N-phase flash, specs | `phase/{flash,order,labels}.py` | E-F5-3 (Q4), -4, -5, -10; A2 to A7, A10 to A15 | no | Opus |
| 5 | **F5-W4** Indicators, C > 1 checks | `phase/indicators.py`, `verify/phase_check.py` | Q5.A8, A9, E-F5-7; A9 | no | Opus |
| 6 | **F6-W4b** Forms, routing, reactivation | `units_v2/{forms,routing,reactivation}.py`; probe units | E-F6-9 (probes), E-F6-10 (b to d, f, g); A16, A18, A19 | no | Opus |
| 7 | **F6-W5b** `std.flash` | `std/flash.py`; bases entry for `cubic.pr-v1` | F6S.A6; E-F6-10 (e); A17 | no | Opus |
| 8 | **X08-WO2** `std.decanter` | `std/decanter.py`; manifest; coverage-bases; matrix; digest registration | E-F6-4, -9; A20, A21 | no | Opus |
| 9 | **X08-WO3** The case | `benchmarks/x08/changeset.json`, `revision.json`; `tests/x08/test_decanter.py`; `scripts/slice_e2e.py --case` | A22 to A25 | no | Opus |
| 10 | **X08 close-out** | manifest, decisions file, catalogue | all X08.A | no | Sonnet |

Each acceptance includes the LINE07 surface suites and F0. WO1 may run first (it unblocks the F5 tests' fixtures);
WO2 needs WO6 and WO7; WO3 needs WO2 and F5-W2.

## 13. Reproduce

    PATH=<main>/.venv/bin:$PATH python docs/derivations/scripts/x08_reference.py --check   # about 2 min
    PATH=<main>/.venv/bin:$PATH python docs/derivations/scripts/x08_reference.py --floor
