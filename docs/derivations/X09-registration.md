# X09-registration: domain widening (PR liquid regime, pure-NH3 flash, wider reactor box)

Design lane, `specifier`, 2026-12-17. Branch `wp/X09` (base aab70a08). Brief `docs/briefs/LINE07-X09-spec.md`.
Reference values: `benchmarks/x09/reference.json` from `docs/derivations/scripts/x09_reference.py` (`--check`).
Assertion ids `X09.A<n>` (thermodynamics) and `X09.R<n>` (reactor box).

## 0. Authority and scope

This registration is the authority for X09 (ADR 0056 row 10; roadmap "### 0.7"; card `ofs-line07-scope` B): which
states the PR liquid regime and the pure-NH3 flash are judged at, how the degenerate pure-component flash is solved,
the reactor's target inlet box and what its start strategy must satisfy, the expectations, tolerances, outcomes and
work orders. It is written **before** any run. It is consistent with ADR 0063 (methods), ADR 0064 with Amendments 3-5
(phase equilibrium), ADR 0081 (VS1), ADR 0065 (D5 and its amendment of card `ofs-line07-prc1-liquid-2`, D17's legacy
freeze), ADR 0027 and the M02 design note §12 N5, N7, §14.7 F1 (R-315), and the LINE07 rules (pre-1.0 policy, fast
lane, the user on speed). Where these are silent it decides and says so (section 1); where a change to one of them
would be needed it says so in section 12 and amends nothing.

**Sources.** Peng and Robinson, Ind. Eng. Chem. Fundam. 15 (1976) 59 (the EOS, κ(ω), the rounded Ω's); the C1 records
`benchmarks/m01/components.yaml` (NH3: T_c 405.56 K, P_c 11 363 400 Pa, ω 0.256, c_p^ig/R polynomial; the critical
point of Gao, Wu, Bell and Lemmon, J. Phys. Chem. Ref. Data 2020, as CoolProp 8.0.0 cites it); CoolProp 8.0.0
`HEOS::Ammonia` (the same reference EOS) as the accurate fluid. No new data enter.

## 1. Decisions (items 1 to 4 of the brief), each with its argument

1. **PR liquid regime: lifted on the v2 route with `cubic.pr-v1`; the legacy C1 refusals stay.**
   - On the M02 C1 path the liquid is pure NH3 by construction (R-143: H2, N2, Ar, CH4 vapour-only), so N5's "LIQUID
     regime" and "pure-NH3 saturation route" are the same thing there: a `c1.tp_flash` feed without light gas. The
     legacy unit (`models/c1/flash.py:331, 560`) and the legacy verifier (`verify/pr_c1.py:328`,
     `pr_liquid_regime_unsupported`) are identity-bearing modules under ADR 0065 D17's byte freeze (F0 M9). Changing
     them buys nothing the v2 route does not give, so **they are not changed**; their refusals remain the legacy
     route's answer (X09.A14 (c)). N5 is lifted **by route**, as ADR 0065 D17 intends for every legacy unit.
   - On the v2 route `composed.pr-c1-v1` stays refused at `std.flash`, `std.pump`, `std.decanter`
     (`liquid_components_excluded`, ADR 0065 D5 amendment, the user's card `ofs-line07-prc1-liquid-2` A, which rejected
     option B "pure-NH3 liquid"). X09 does not reopen a signed decision (X09.A14 (b); section 13 Q4).
   - The lift is `cubic.pr-v1` (F4-WO5) with the C1 records: the same Ω_a = 0.45724, Ω_b = 0.07780, κ(ω) of 1976,
     k_ij = 0 and c_p^ig form as `pr-c1-v1` (`methods/cubic_pr.py:2-8`), but a `single` FLUID model that lets every
     component dissolve. **What replaces `pr_liquid_regime_unsupported` on the v2 route is nothing**: liquid roots are
     evaluated, and the F5 verifier (ADR 0081, VS1) judges the claimed phases. Registered liquid states: the loop's
     product-separator split with dissolved gas (SEP), the separator's pure-NH3 liquid product (TP1) and its let-down
     to storage pressure (PH1, PH2), and an expander (PS2) (section 2).
2. **Pure-NH3 flash: TP, PH, PS and the saturation forms PBETA, TBETA at C_active = 1, on `cubic.pr-v1`, core and
   route; the in-dome case by the saturation route of section 4** (T_sat(P) by Newton on the fugacity difference, then
   the lever rule), not by bisection on T. Argument: at C_active = 1 a PH or PS flash inside the dome is square only
   with T eliminated by the saturation condition; the F5 core today brackets T to 1e-12 relative (`_bracketed`,
   `phase/multiphase.py:1627`; about 43 halvings over its (150, 1500) K box) before forming the two-phase union, the
   same structure that cost F5's drum start 502 PR evaluations (DECISION LINE07-F5-speed-stop). Only the v2 route is in
   scope (item 1).
3. **Wider reactor box: two candidate boxes measured in order, W1 = T_in [573.15, 773.15] K (the full hard domain's T)
   then W2 = [643.15, 733.15] K (the kinetics' data T, ADR 0039 D1's box before R-313); P, H2/N2 and the inert floor
   stay v3's (V5).** The start strategy is a software-design choice: its work order is **architect first** (X09-WO4),
   bound by the requirements of section 6. Outside the selected box: `out_of_domain` naming the violated bound (the
   adapter's existing typed refusal). Appended as variant v4; v3 and M05's `REAL_BOX` are untouched in X09 (Q1).
4. **W3 and X08.** W3 (wp/W3, not on main) registers PR liquid for the VC/EDC/HCl mixture at Seider's states
   (VCM.A6-A11, W3-WO5) including PBETA on one component (VCM.A6; its finding F5); X08 registers liquid-liquid splits
   on its W/H/HO records. X09 registers **no state of either**: its states are NH3 (pure) and the C1 five-component
   separator. Capabilities they share (PBETA at C_active = 1 on `cubic.pr-v1`) are **implemented once**, by whichever of
   W3-WO3/WO5 and X09-WO2 lands first; the other adds only its states (finding F5).

## 2. The registered states

All on `cubic.pr-v1` with the C1 records (`benchmarks/m01/components.yaml`; NH3 alone for the pure states, all five
for SEP), `ELEMENTAL-ref-v1`. 1 atm = 101 325 Pa. Every PH and PS state is defined by an **inlet state and an outlet
pressure** (a valve, an adiabatic flash, an isentropic machine), so every expectation is datum-free.

| Id | Form | Definition | Why it is in the list |
| --- | --- | --- | --- |
| SAT-P1, -P2, -P3 | PBETA, β ∈ {0, 1} | T_sat at 101 325, 1e6, 5e6 Pa | storage, ambient condensing, near-critical (Δh/RT 11.9, 8.3, 4.8) |
| SAT-T1, -T2, -T3 | TBETA, β ∈ {0, 1} | P_sat at 253.15, 300, 380 K | the separator T, ambient, 25 K below T_c,EOS |
| SAT-X | PBETA, TBETA | P = 1.5e7 Pa; T = 420 K | above P_c,EOS = 11.36 MPa and T_c,EOS = 405.55 K: registered **because** no saturation exists |
| TP1 | TP | 253.15 K, 1e7 Pa | the separator's liquid product; one root (compressed liquid) |
| TP2 | TP | 300 K, 5e5 Pa | superheated vapour, three roots |
| TP3, TP4 | TP | T_sat(1e6 Pa) ∓ 0.05 K, 1e6 Pa | straddle saturation: opposite roots (ΔG/RT = ∓1.39e-3) |
| TP5 | TP | 450 K, 2e7 Pa | supercritical, one root |
| PH1 | PH | inlet TP1 → 101 325 Pa | let-down to atmospheric storage: in-dome, β = 0.0488 |
| PH2 | PH | inlet TP1 → 1e6 Pa | liquid stays liquid and **heats 1.877 K** (∂h/∂P of the liquid) |
| PH3 | PH | inlet 400 K, 5e6 Pa vapour → 1e6 Pa | vapour throttling, cools 43.3 K |
| PS1 | PS | inlet 245.15 K, 101 325 Pa vapour → 1.5e6 Pa | refrigeration compressor, η = 1 |
| PS2 | PS | inlet 300 K, 2e6 Pa liquid → 101 325 Pa | isentropic expander into the dome, β = 0.178 |
| SEP | TP, five components | z = (0.6375, 0.2125, 0.10, 0.02, 0.03) (H2, N2, NH3, Ar, CH4), 253.15 K, 1e7 Pa | the loop's product separator with dissolved gas; H2/N2 = 3, 5 % inerts, a representative (not converged) reactor outlet (finding F7) |

## 3. Property method and data

`cubic.pr-v1` (`methods/cubic_pr.py`) with k_ij = 0. Its constants equal `pr-c1-v1`'s, so with the C1 records the EOS
critical point of NH3 is the generator's T_c,EOS = 405.55058048760 K, P_c,EOS = 11 362 562.645501 Pa,
v_c,EOS = 9.12239e-5 m³/mol (the rounded Ω's put it 0.0094 K below the record's T_c). The records reach
`cubic.pr-v1` through the legacy store (record sha256 `83fbd253…` for NH3, as `benchmarks/f6/coverage-bases.yaml:40`
lists for `composed.pr-c1-v1`); X09-WO1's premise check confirms that `parameters_from_records` binds them (else the
WO stops: no record is copied or re-typed).

## 4. The pure-component flash: the saturation route

**When.** A PH, PS, PBETA or TBETA flash whose feed has exactly one component with a positive amount (C_active = 1;
the others exactly 0.0), on a method whose face gives that component a liquid-like and a vapour-like root. TP at
C_active = 1 needs no route: its answer is the least-Gibbs root (TP3/TP4 decide it).

**Saturation.** For P < P_c,EOS, f(T) = ln φ^L(T, P) − ln φ^V(T, P) on the smallest and largest admissible roots,
f'(T) = (h^V − h^L)/(R T²) > 0. Newton from Edmister's seed T_0 = T_c/(1 − ln(P/P_c)/(5.373(1 + ω))), safeguarded to
the interval where three roots exist; converged when |f| ≤ 1e-12 (|δT|/T ≈ 1e-12/(Δh/RT) ≤ 2.1e-13 at the registered
P). For TBETA the same in ln P with ∂f/∂ln P = Z^L − Z^V. No three-root interval (P ≥ P_c,EOS, T ≥ T_c,EOS): the
request is refused `saturation_absent(<component>, P|T)` (new catalogue code), never answered with a number.

**PH and PS.** With T_s = T_sat(P), the targets ĥ = H/n (or ŝ = S/n) compare with h^L(T_s), h^V(T_s): below h^L a
single-phase solve on the liquid root for T < T_s; above h^V on the vapour root for T > T_s (each 1-D, monotone,
Newton in T with c_p > 0); in between T = T_s and β = (ĥ − h^L)/(h^V − h^L), exactly the lever rule. Above P_c,EOS the
single-root continuum is solved directly. The closure (stability report, slots, labels) is the core's as now; the
record names the route `pure_saturation` and the iteration count.

**PBETA and TBETA at C_active = 1.** T (or P) is T_sat (P_sat) for every β ∈ [0, 1]; β = 0 and β = 1 must give the
same T within 1e-12 relative (X09.A2, A3).

**Cost budget.** At most **20** face evaluations per registered PH/PS/PBETA/TBETA state, from a cold start (no warm
slots): Newton converges quadratically from a seed within a few K (for NH3, Edmister's 5.373 constant is the only
approximation), so about 6 saturation steps, 1 for the lever, and the closure. 20 leaves a margin of about 2; if the
measured count exceeds it this document is amended (rule 6), not the test (Q3).

## 5. Reference values (50 digits in the JSON; 11 to 14 shown)

The generator solves every state with mpmath at 50 digits (saturation by the Newton of section 4 to |f| < 1e-44;
single-phase T by a bracketed Anderson solve; SEP by successive substitution from Wilson K-values to 1e-46, then the
Rachford-Rice root), and **claims** (refuses to emit otherwise): equal-area (Maxwell) at all six saturation points to
1e-40 relative, a formula independent of ln φ's; Clapeyron dP_sat/dT = Δh/(TΔv) at SAT-T1..T3 to 1e-25 relative,
checking the enthalpy departure against ln φ; Ω_b(exact) = η/(3 + η) with η's closed form; the regions and margins of
every state; SEP non-trivial with every x_i > 1e-6; all registered temperatures pairwise > 1e-3 K apart.

| Id | Expected | Value |
| --- | --- | --- |
| SAT-P1, P2, P3 | T_sat, K | 240.08817569046; 298.14468895030; 361.76746165851 |
| SAT-T1, T2, T3 | P_sat, Pa | 188 147.22627191; 1 058 726.9608500; 7 185 282.7990423 |
| TP1 to TP5 | v, m³/mol | 2.83827255256e-5 (L); 4.78135135048e-3 (V); 3.15263891611e-5 (L, 298.09468895030 K); 2.26188776931e-3 (V, 298.19468895030 K); 8.96853102851e-5 (one root) |
| PH1 | T, β | 240.08817569046 K; 0.0487973605898 |
| PH2 | T | 255.02737042757 K (liquid) |
| PH3 | T | 356.71021404141 K (vapour) |
| PS1 | T | 456.01437159427 K (vapour) |
| PS2 | T, β | 240.08817569046 K; 0.17839515439 |
| SEP | β_V | 0.931793706742 |
| SEP | x (H2, N2, NH3, Ar, CH4) | 0.0043018162506, 0.0029545957742, 0.98915858737, 0.0011062533418, 0.0024787472626 |
| SEP | y | 0.68384942337, 0.22783849734, 0.034914551446, 0.021383001855, 0.032014525985 |
| SEP contrast | R-143's y*_NH3 (pure-NH3 liquid) | 0.035311835003 (cubic.pr-v1's dissolved gas moves y_NH3 by −3.97e-4) |

**(b) The accurate fluid** (`heos_comparison`): PR − HEOS for T_sat at SAT-P1..P3 is +0.254, +0.082, −0.268 K; P_sat at
SAT-T1..T3 −0.99 %, −0.23 %, +0.64 %; Δh_vap +2.17 %, +3.75 %, +3.08 %; liquid v at TP1 **+11.7 %** (finding F4).

## 6. The reactor box (item 3)

**Today.** v3 (`adapters/variants/pymrm-6089593-g2-nz800-s123-v3.json`) = rung V5: T_in [653.15, 693.15] K, P [9, 11]
MPa, H2/N2 [2.5, 3.5], y_Ar + y_CH4 ∈ [0.035, 0.2], per-tube flow [0.0035735, 0.0142939] mol/s; the M01 hard domain
(`models/c1/boundary.py:74`) is T [573.15, 773.15] K, P [5, 15] MPa, H2/N2 [1, 4], y_inert ≤ 0.2. Facts (M02 §14.5,
§14.7, R-315): S1 (cold at the trace inlet) exhausts its 400 steps at 573.15 K; NaN and certificate failures occur at
773.15 K; every V1-V3 failure was a 653.15 K, y_inert 0.02 corner, and every 0.2-inert twin was `ok`.

**Candidates** (`reference.json` `reactor_box`): W1 = V5 with T_in [573.15, 773.15] K; W2 = V5 with T_in
[643.15, 733.15] K. 21 points each (generator claim C16: distinct, inside the hard domain, containing V5): 16 corners
(T × P × H2/N2 × y_inert ∈ {0.035, 0.2}) at the flow midpoint, the centre (y_inert 0.1), its two flow edges and its two
T faces. **Selection:** W1 if all 21 points end `ok` (within the data domain or `extrapolated`) in each of two full
runs; else W2 by the same rule; else neither: v3 stays and N7 goes to the user (R-315's rule; no further narrowing
without the user).

**Start-strategy requirements** (what X09-WO4's design must satisfy; the choice is the architect's): (1) a pure
function of the request and the variant: no cache, no neighbour from another request, no clock (N6 stands); (2) every
limit a count; (3) a new start profile id recorded in the variant and so in every request's identity; (4) v3 and its
profile `M01-S123-v2` byte-unchanged (append-only variants); (5) X09.R3's start independence. Candidates the architect
weighs: S1 with a larger step count; a request-determined continuation in T_in from the request's projection onto
V5's box in registered steps, each step S2-warm from the last (deterministic because the path is a function of the
request alone).

## 7. Matching rules, tolerances, floors and margins

**Floors.** Measured evaluation floor of the saturation residual (binary64 at the 50-digit T_sat, over its
T-derivative): 3.8e-17, 8.9e-17, 5.8e-17 relative (`floors_rel_T`). **The binding floor is the solve's**: the
fugacity target 1e-10 of the F5 core maps to |δT|/T ≈ 1e-10/(Δh/RT) ≤ 2.1e-11 (Δh/RT = 4.8 at SAT-P3); an energy
or entropy target maps to |δβ| ≈ δĥ/Δh_vap, below 1e-10 here.

| Quantity | Tolerance | Over the solve floor | Smallest error worth catching (measured unless marked) |
| --- | --- | --- | --- |
| T (a) | 1e-8 relative (E-F5-10's value; 2.4e-6 to 4.6e-6 K) | ×470 over 2.1e-11 | ω of NH3 off by 1e-4: T_sat(1 atm) moves 8.14e-3 K (×3400); ∂h/∂P of the liquid dropped: PH2 off by 1.877 K |
| P (a), TBETA | 1e-8 relative | ×100 (δP/P ≈ 1e-10/\|Z^L − Z^V\|) | P_sat on the wrong root pair: order 1 |
| β (a) | 1e-8 absolute | ×100 | PH1 from a 0.5 K warmer inlet: β moves by about 1.7e-3 (estimate c_p δT/Δh); inlet h at P_sat instead of 1e7 Pa: about 4.7e-3 (estimate) |
| v, ln φ at TP states (a) | 1e-8 relative; 1e-9 absolute | closed forms, floor ~1e-15 | wrong root at TP3/TP4: v changes ×72 |
| x, y, β_V at SEP (a) | 1e-8 absolute each | ×100 | R-143's split substituted: y_NH3 off by 3.97e-4; light gas forced out of the liquid: x_H2 = 0 instead of 4.30e-3 |
| Identities: β = 0 vs 1; 1-component vs 5-component face | 1e-12 relative (T, P), 1e-12 absolute (β) | ×1000 over 1e-15 | a permuted component index: T changes by kelvins |
| Zero amounts | exactly 0.0 | n/a | any leak |
| (b) vs HEOS | P_sat 2 % (W22's stated accuracy, `thermo/pr_c1.py:763`); T_sat 1.0 K; Δh_vap 5 % | measured worst 0.99 %, 0.268 K, 3.75 % (generator claims margins 0.5 %, 0.25 K, 1.25 %) | a mis-typed record (ω 0.0256): tens of K |

## 8. Assertions

| Id | Assertion | Expectation | Tolerance | Miss → |
| --- | --- | --- | --- | --- |
| X09.A1 | SAT-X: PBETA at 1.5e7 Pa and TBETA at 420 K refused `saturation_absent(NH3, P)` / `(NH3, T)`, no T or P in the result; SAT-P3 and SAT-T3 (below the critical point) answer | code and absence | exact | failure |
| X09.A2 | SAT-P1..P3 by PBETA at β = 0 and β = 1: T = `saturation[*].T_K`; the two β agree | JSON | 1e-8 rel; agreement 1e-12 rel | failure |
| X09.A3 | SAT-T1..T3 by TBETA at β = 0 and 1: P = `saturation[*].P_Pa`; the two agree | JSON | 1e-8 rel; 1e-12 rel | failure |
| X09.A4 | TP1..TP5: one phase each; TP1, TP3 on the liquid-like root, TP2, TP4 on the vapour-like root, TP5 one root; v and ln φ_NH3 | `tp` | 1e-8 rel; 1e-9 abs | failure |
| X09.A5 | PH1: two phases, T, β; both phases pure NH3 (other amounts 0.0) | `spec.PH1` | 1e-8 rel; 1e-8 abs | failure |
| X09.A6 | PH2: one liquid phase, T = 255.02737042757 K (inlet 253.15 K) | `spec.PH2` | 1e-8 rel | failure |
| X09.A7 | PH3: one vapour phase, T = 356.71021404141 K | `spec.PH3` | 1e-8 rel | failure |
| X09.A8 | PS1: one vapour phase, T = 456.01437159427 K | `spec.PS1` | 1e-8 rel | failure |
| X09.A9 | PS2: two phases, T, β = 0.17839515439 | `spec.PS2` | 1e-8 rel; 1e-8 abs | failure |
| X09.A10 | A2, A3, A5-A9 at C_active = 1 take the saturation route: record `pure_saturation`, no "set change at" bisection record, at most 20 face evaluations each from a cold start | section 4 | count | failure |
| X09.A11 | SAT-P2, TP3, PH1, PS2 on the five-component face with z = e_NH3 equal the one-component face's; every other amount exactly 0.0 in every slot | A2, A4, A5, A9 | 1e-12; exact zeros | failure |
| X09.A12 | Route (v2, public): NH3 1 mol/s at TP1 → `std.flash` (Q = 0, ΔP to 101 325 Pa): vapour and liquid outlet flows β, 1 − β mol/s and T of A5; `std.valve` TP1 → 1e6 Pa: T of A6; `std.compressor` isentropic η = 1, PS1's inlet → 1.5e6 Pa: T of A8; each certificate VERIFIED | A5, A6, A8 | as there | failure |
| X09.A13 | SEP, core and route (`std.flash`, T specification 253.15 K, ΔP 0): β_V, x, y (11 cells), every x_i > 0 | `separator` | 1e-8 abs | failure |
| X09.A14 | Refusals unchanged: (b) `composed.pr-c1-v1` with `std.flash` refused at admission `liquid_components_excluded(std.flash, composed.pr-c1-v1)`; (c) legacy `c1.tp_flash` with a pure-NH3 feed `pure_nh3_flash_unsupported`, the legacy verifier's LIQUID branch `pr_liquid_regime_unsupported` (existing tests `test_m02_wo8_g7.py:138`, `test_m02_wo8_verifier.py:228` unchanged and passing) | codes | exact | failure |
| X09.A15 | (b): P_sat at SAT-T1..T3, T_sat at SAT-P1..P3, Δh_vap at SAT-T1..T3 against `heos_comparison` | HEOS | section 7 (b) | **mismatch** |
| X09.A16 | Identity: `scripts/corpus_identity.py --check` passes; any moved working pin or F0 M2/M4 item is a registered re-pin under the pre-1.0 policy with every discrete result equal, listed in the WO's decisions file; F0 M9 (legacy modules) does not move | F0 | exact | failure |
| X09.A17 | Negative control: PH1 run from an inlet at 253.65 K is graded **failure** of A5 (β off by about 1.7e-3), never verified | outcome | exact | failure of the harness |
| X09.R1 | Each registered point of the candidate box ends `ok` in each of two full runs; selection as section 6 | `reactor_box.candidates` | outcome | box not selected (finding to the user) |
| X09.R2 | At every `ok` point: element defect ≤ 1e-6 (DEFECT_LIMIT); Ar and CH4 outlet flows equal inlet within 1e-6 relative (inerts do not react) | conservation | 1e-6 (the variant's precision floor) | failure |
| X09.R3 | Start independence: at v3's 21 registered points the new profile's outlet (five flows, T_out) equals the S1 profile's | v3 runs | 1e-6 relative | failure |
| X09.R4 | Determinism: the two full runs are bitwise equal at every point | run 1 | bitwise | failure |
| X09.R5 | Outside: T_lo − 1 K and T_hi + 1 K of the selected box, and y_inert 0.034, are `out_of_domain` naming the bound, without an outlet | `outside_T_probes` | exact | failure |
| X09.R6 | No point ends `nonfinite` or crashes; every `not_accepted` names a registered stage | stage grammar | exact | failure |

## 9. Start, budgets and the four outcomes (fixed before the run)

**Start.** Core states from a cold start (no warm slots). Route cases from the std seeds (F6-WO5) with the feed as given;
no case override of `F6-compiled-v1`. **Budget:** A10's count; 60 s wall time for the whole thermodynamic group on the
workstation (estimate: 30 states, each well under 1 s at today's PR cost). Reactor: the variant's registered limits,
two full runs, timed in the ledger, long runs through `.claude/skills/line07/run.sh` with `LINE07_EXPECT`.

**Outcomes** (one per group, in the ledger): **refused**: a typed refusal before evaluation (a WO not built, a record
that does not bind); **failed**: any (a) assertion (A1-A14, A16, A17) or R2-R6 missed; **mismatch**: all (a) pass and an
A15 cell misses; **verified**: all (a) and A15 pass. For the reactor group the selected box (W1, W2 or none) is the
result; "none" is reported, never hidden.

## 10. What an implementation reports when it cannot run an assertion

An assertion whose WO is not merged is listed `not_yet_built(<WO>)` in the test module, never a pass. A state the
method refuses is `refused` with the code and the state named. No path reports `verified` with an assertion skipped;
a reactor point that cannot be run (environment missing) is `blocked`, not `ok`.

## 11. Ledger

`evidence/X09/<commit>/ledger.jsonl`, one row per group and run: `{"group": "thermo|route|reactor", "commit",
"outcome", "a_failed": [...], "b_mismatch": [...], "evaluations": {state: n}, "wall_s", "selected_box": "W1|W2|none"}`.

## 12. Findings (each with a default; no ADR is amended here)

- **F1** The brief says `thermo` is in the venv; it is not (`pip list` at aab70a08: CoolProp 8.0.0, mpmath 1.3.0, no
  thermo). *Default:* the PR oracle is the generator's own 50-digit mpmath code, self-checked by two identities that
  use other formulas (Maxwell equal area, Clapeyron); no thermo dependency for X09.
- **F2** N5's lift on the legacy route would move F0 M9 modules (ADR 0065 D17). *Default:* lifted by route (decision 1).
- **F3** ADR 0065 D5's amendment keeps `composed.pr-c1-v1` off liquid-coverage units. *Default:* not reopened (Q4).
- **F4** PR's liquid NH3 volume is 11.7 % high at TP1 (no volume translation): pump work and any volumetric use inherit
  it. *Default:* a stated limitation in X09's manifest; a volume-shifted method is not X09.
- **F5** PBETA at C_active = 1 is W3's too (VCM.A6, W3 finding F5). *Default:* implemented once (decision 4).
- **F6** The core's in-dome PH at C_active = 1 bisects T about 43 times. *Default:* section 4's route (X09-WO2).
- **F7** SEP's composition is representative: a converged loop on the v2 route needs cycles (W3-WO4). *Default:* SEP
  as registered; the loop state is a later registration.

*Amended 2026-12-17 (LINE07-X09-FL1, DECISION X09-FL1-1; the text above is kept).* F6's premise predates FL1's
early union (ADR 0064 Amendment 4). The core's in-dome PH at C_active = 1 now closes at the first gated bracket
with 4 TP flashes (pure W, FL1 §2.7), and the 43 halvings are EU off's. The route is kept for its cost: 16 face
evaluations against the early union's 246 to 1 297 on FL1's pure-W states, and 13 to 17 against 60 to 1 632 at
the NH3 states (`docs/derivations/scripts/x09_fl1_probe.py`; `test_x09_route_agrees_with_the_core_bracket`).

- **F8** (added 2026-12-17) Section 0's "amends nothing" fails for section 4. ADR 0064 D1 answers every non-TP
  spec by the bracketed search, and E-F5-11 (FL1.A9, A10, A13) asserts the early union for pure W on a `single`
  face, which is exactly section 4's class. *Resolution:* ADR 0064 Amendment 7 (Proposed: 64-o adopts section 4
  into D1, 64-p the switch, 64-q splits the three FL1 assertions into the early union with the route off and
  production on the route; FL1 §8). X09 merges after its acceptance.

## 13. Open questions (each with a default)

- **Q1** (*the user's preference*) Should M05's `REAL_BOX` widen to the selected box? *Default:* no in 0.7: released
  study numbers stay; v4 is selectable by explicit variant choice.
- **Q2** (*needs a fact*) Widen P and H2/N2 too? *Default:* no. Settled by: section 6's 21-point scheme on V1's P and
  H2/N2 with the new profile.
- **Q3** (*needs a fact*) Is 20 evaluations enough (A10)? *Default:* 20. Settled by X09-WO2's counts.
- **Q4** (*the user's preference*) Lift `composed.pr-c1-v1`'s liquid (card option B)? *Default:* no.
- **Q5** (*needs a fact*) An equilibrium bound y_NH3,out ≤ y_eq(T_out, P) as an independent reactor check. Needs the
  group model's equilibrium-constant form. *Default:* not registered in X09.

## 14. What this does not establish

Not that PR with k_ij = 0 is accurate for ammonia (A15 is a band around a reference EOS, not validation; liquid
volume F4; gas solubility untested against data); not states within 1 K of the critical point; not C_active ≥ 2 PH/PS
beyond today's tests; not the loop on the v2 route; not the reactor's correctness anywhere (the group's model is a
regression at its pin; outside the data T [643.15, 733.15] K results are `extrapolated`); not M05's optimum on a
wider box; not the legacy route's behaviour beyond its unchanged refusals.

## 15. Work orders (X09)

| # | WO | Files | Assertions | Acceptance number | Lane |
| --- | --- | --- | --- | --- | --- |
| 1 | **X09-WO1** premise and loader | `tests/x09/conftest.py` (reads `benchmarks/x09/reference.json`); a test that `parameters_from_records` binds the m01 records for `cubic.pr-v1` (1 and 5 components) | premise of A2-A13 | binds, or STOP | Sonnet |
| 2 | **X09-WO2** saturation route at C_active = 1; `saturation_absent` | `phase/multiphase.py` (PH/PS/PBETA/TBETA dispatch), `messages/catalogue/refusals.yaml`; `tests/x09/test_x09_pure.py` | A1-A11, A17 | all pass; A10 ≤ 20 | Opus, `reviewer` (phase logic) |
| 3 | **X09-WO3** route cases | `benchmarks/x09/{letdown,valve,compressor,separator}.json` change sets; `tests/x09/test_x09_route.py` | A12-A16 | all pass; F0 `--check` PASS | Opus |
| 4 | **X09-WO4** reactor start design | `docs/design/X09-reactor-start.md` (profile, variant v4 shape, run plan) | R1-R6 plan | section 6 requirements met | **architect first** |
| 5 | **X09-WO5** reactor box runs | `adapters/pymrm/child.py` (new profile; v3's untouched), `adapters/variants/…-v4.json`, `benchmarks/x09/reactor_box.py`, record `benchmarks/x09/reactor-box.json` | R1-R6 | box selected or "none" reported; two full runs | Opus (workstation reactor environment) |
| 6 | **X09 close-out** | `evidence/X09/<commit>/manifest.json`, support-envelope rows, `HARVEST_SIZE`, `docs/support-matrix.md`, decisions file | all | manifest `tested` | Sonnet |

Each acceptance includes the LINE07 surface suites and F0. WO1 first; WO2 and WO4 may run in parallel; WO3 needs WO2;
WO5 needs WO4; WO6 last.

## 16. Register entries proposed

R-1092 (decision 1), R-1093 (decision 2 and section 4), R-1094 (decision 3 and section 6), R-1095 (decision 4); text
in `docs/decision-register.md`, status proposed.

## 17. Reproduce

    PATH=<main>/.venv/bin:$PATH python docs/derivations/scripts/x09_reference.py --check   # about 6 s; CoolProp 8.0.0, mpmath 1.3.0
