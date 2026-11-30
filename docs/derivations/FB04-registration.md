# FB04-registration: the FB-04 steam turbine (F5 registered case; E-F5-6, E-F6-16)

Design lane (`specifier`), 2026-11-30, LINE07 SL-01 (brief `docs/briefs/LINE07-FB04-reg.md`; slice note
`docs/derivations/LINE07-slice.md` §4, §5, Q6). Reference values: `benchmarks/f5/fb04/reference.json`, written by
`docs/derivations/scripts/s05_reference.py --fb04` (50 significant digits). Measured floor:
`docs/derivations/scripts/fb04_floor.py`.

## 0. Authority and scope

- **Authority.** ADR 0064 D1 (C = 1 reduction), D4 (the isentropic reference is a PS state point, candidates = the
  method's, no declared phase), E-F5-6; ADR 0065 E-F6-16; ADR 0063 D4 (shift), D6 (τ_E); the sheet
  `docs/derivations/F6-std-seed.md` §3 (C7, C8, tolerance classes), §4.1, §4.2, §4.8 (rows `MCH-energy`, `MCH-work`,
  admissibility, one-sided checks), F6S.A10; the slice note D-S3, D-S6, S-2, S-3. This document changes none of them.
- **Scope.** One case: the numbers, the change set's shape, the numbered assertions FB04.A1 to A10 with tolerances,
  and what an implementation reports when it cannot run them. Its readers: SL-10 (`tests/f5/test_fb04_probe.py`,
  E-F5-6), SL-15 (`tests/f6/test_std_turbine.py`), SL-17 (E-F6-16, F6S.A10), SL-18 (`changeset.json`), SL-19 (S-2,
  S-3). Where those notes quote defaults for these numbers, this document replaces them (section 9).

## 1. The case

| Item | Value |
| --- | --- |
| Component | water, one component, record `s05` (`benchmarks/s05/components.yaml`, id `H2O`, M = 0.018015268 kg/mol) |
| Method | `composed.iapws95-v1` (`split`; VAPOR and LIQUID candidates) |
| Connection type | `mat-v1`, coordinate `h_mass` (each connection carries n, ĥ, P) |
| Convention | `ELEMENTAL-ref-v1`; the `s05` record has no formation data and no phase-tagged entry, so its anchor is `ig` (derived, `anchor_defaulted`) with datum 0 (ADR 0063 D4 step 4; s shift with `entropy_datum`) |
| Feed (`std.feed`, `thermal_spec: T`) | n_H2O = 100 mol/s (ṁ = 1.8015268 kg/s), T = 623.15 K, P = 3.0e6 Pa |
| Turbine (`std.turbine`) | P_spec = 7.5e4 Pa, η = 0.85; `work` port unconnected (W is a solved variable) |
| Sink (`std.sink`) | none |

Every input is the nearest double of the decimal shown; the generator evaluates at that double (the JSON records both).

**Change set shape** (spelling of fields is SL-15's `revision.json` and SL-18's `changeset.json`, by the frozen
schemas): one change set on an empty project creating three units `feed` (`std.feed`), `turbine` (`std.turbine`),
`sink` (`std.sink`); two material connections `feed.outlet -> turbine.inlet` and `turbine.outlet -> sink.inlet`, both
`mat-v1` on `h_mass`; the component set above; one method set mapping the substream to `composed.iapws95-v1`; the
convention `ELEMENTAL-ref-v1`. **No declared phase anywhere:** no phase field on a unit, port, connection or
specification, no `phase_assertion`, no phase routing. No energy or signal connection, no expression, no template.

**Q6's defaults, checked by the generator:** inlet superheat T − T_σ(P_in) = 116.146 893 327 784 58 K (≥ 50 K);
isentropic quality 0.886 14 and actual 0.933 09 (both in [0.85, 0.95]); P_out = 75 kPa (≥ 10 kPa); record `s05`.
ṁ ≠ 1 kg/s deliberately: a dropped ṁ factor, or a molar/mass confusion (factor M), changes W and τ_E.

**Source.** Synthetic. These inlet and outlet states are those of a common textbook ideal-Rankine example
(3 MPa, 350 °C, 75 kPa; the recalled isentropic quality 0.8861 and h ≈ 2403.0 kJ/kg agree with the native values
below), but its edition and page were not verified in this pass, so no textbook is cited (open question O1). η = 0.85
and the flow are this registration's. No expectation below comes from a textbook or from the product.

## 2. Derivation (the generator's chain)

All quantities are IAPWS-95 (`S05-IAPWS95-spec.md` §2) on φ° + φʳ from the committed coefficient file, evaluated by
`s05_reference.py` at 60 digits; every derivative of φ is `mp.diff` (independent of the product's closed forms).
Molar h, s are native (IAPWS's own convention) unless marked "elemental".

1. **Inlet** (`feed` TP point, `in` PH point): ρ₁ is the vapour root of p(T₁, ρ) = P_in (claimed below the saturated
   vapour density at T_σ(P_in) = 507.003 106 672 215 40 K); h₁, s₁, c_p,₁ from φ at (T₁, ρ₁).
2. **Saturation at P_out:** T_σ by secant on p_σ(T) = P_out, each p_σ the Maxwell pair (equal p and g, both branches
   mechanically stable; claimed). T_σ(P_out) = 364.907 998 885 408 811 46 K.
3. **Isentropic point** (`isen` = PS(n, Ṡ^in, P_O), sheet C8): at C = 1 with s_L < s₁ < s_V at P_out, ADR 0064 D1's
   C = 1 reduction gives T = T_σ(P_out) and the lever rule in the spec's quantity:
   β_V = (s₁ − s_L)/(s_V − s_L), h_s = h_L + β_V (h_V − h_L). β is the VAPOR slot's amount fraction n_V/n (equal to
   the mass fraction at C = 1).
4. **Actual outlet:** `MCH-work` W − η(Ḣ^isen − ṁ ĥ_I) = 0 and `MCH-energy` W + ṁ ĥ_I − ṁ ĥ_O = 0 give
   W = n η (h_s − h₁), h₂ = h₁ + η (h_s − h₁); its stream point (C7) is PH(n, ĥ₂, P_out), wet, so T₂ = T_σ(P_out)
   and β_V,2 = (h₂ − h_L)/(h_V − h_L).
5. **Shift** (ADR 0063 D4 with the `s05` record): Δ_h = 0 − h_ig(T°), h_ig = R T° (1 + τ° φ°_τ(τ°)) at T° = the
   double nearest 298.15 K (δ-independent); ĥ_elemental = (h_native + Δ_h)/M. Δ_s = −s_ig(T°, P° = 1e5 Pa) cancels
   in every fixed-amount use (C8), so no assertion reads it. W and ĥ_O − ĥ_I are convention-free.
6. **Energy tolerance** (ADR 0063 D6): τ_E = 1e-5 W + 1e-8 E, E_turbine = |W| + Σ_S ṁ_S c_ref ΔT_ref over the
   turbine's two material connections, c_ref = 2.0e3 J/(kg K), ΔT_ref = 100 K (reading O2).
7. **Derivatives** a Jacobian needs: at `isen`, (∂ĥ/∂P)_ŝ = v̂ (dh = T ds + v dP), so ∂Ḣ^isen/∂P_O = ṁ v̂ at fixed
   Ṡ (the generator confirms it by a central difference of its own isentrope, step 1e-12 relative, agreement
   < 1e-20 relative); (∂ĥ/∂ŝ)_P = T_σ; dT/dĥ = 0 exactly at a π = 2 point (D-S3); at `in`, dT/dĥ = 1/ĉ_p.

## 3. Registered values (20 significant digits here; 50 in the JSON, which governs)

| Quantity | Value | JSON key |
| --- | --- | --- |
| ĥ_in (elemental) | 568 081.836 674 816 336 45 J/kg | `inlet.h_mass_elemental` |
| ĉ_p at `in`; dT/dĥ | 2 355.866 340 258 800 456 2 J/(kg K); 4.244 722 983 266 301 837e-4 K kg/J | `inlet.cp_mass`, `inlet.dT_dh_mass` |
| T at `isen` and outlet | 364.907 998 885 408 811 46 K | `isen.T`, `outlet.T` |
| β_V at `isen` | 0.886 140 864 191 105 365 61 | `isen.beta_VAPOR` |
| ĥ at `isen` (elemental) | −144 960.598 258 884 806 88 J/kg | `isen.h_mass_elemental` |
| (∂ĥ/∂P)_ŝ = v̂ at `isen` | 1.964 667 707 405 550 135 9 m³/kg | `isen.dh_mass_dP_at_S` |
| β_V at outlet | 0.933 093 792 218 470 594 02 | `outlet.beta_VAPOR` |
| ĥ_O (elemental) | −38 004.233 018 829 619 548 J/kg | `outlet.h_mass_elemental` |
| W | −1 091 880.297 659 770 979 4 W | `W` |
| ĥ_O − ĥ_I (convention-free) | −606 086.069 693 645 955 99 J/kg | `delta_h_mass` |
| Δ_h/M (elemental − native) | −2 547 981.539 946 991 904 1 J/kg | `shift.Delta_h_molar` / `M` |
| E_turbine; τ_E | 1 812 491.017 659 770 979 4 W; 0.018 134 910 176 597 709 794 W | `E_turbine`, `tau_E_turbine` |
| τ_E/ṁ | 0.010 066 J/kg | (derived) |
| Mutation: η on the compressor side | W = −1 511 253.007 141 551 607 6 W | `mutations.W_eta_wrong_side` |

Native ĥ (for diagnosis): inlet 3 116 063.376 621 8 J/kg, `isen` 2 403 020.941 688 1 J/kg, outlet
2 509 977.306 928 2 J/kg.

## 4. Tolerances, floors and margins

**Measured floor** (`fb04_floor.py`, the chain of section 2 in IEEE double on the product's legacy kernels
`phi_jet`, `_pressure`, `_tsat`, `_saturation`, the ingredients D-S3's C = 1 reduction uses): T_σ 1.1e-13 K;
β 5.3e-16; ĥ_in 2.4e-10, ĥ_isen 7.4e-10, ĥ_O 5.3e-10 J/kg; W 1.3e-9 W. The script fails when any error exceeds
1/100 of its tolerance. A converged solve adds its termination error: at O-1's default (1e-12 relative on rows whose
terms are ṁĥ ≈ 1e6 W) about 1e-6 W, i.e. ≈ 6e-7 J/kg on ĥ and ≈ 3e-13 on β (δĥ/ĥ_fg, ĥ_fg ≈ 2.28e6 J/kg).

| Quantity | Tolerance | Over the solve floor (estimate) | Below the smallest error worth catching |
| --- | --- | --- | --- |
| ĥ (any point) | 1e-5 J/kg absolute | ×15 (×1e4 over the measured evaluation floor) | inner PS solve stopped at 1e-8 relative in Ṡ: ≈ 3e-2 J/kg; float32 anywhere: ≈ 0.3 J/kg; M rounded to 4 digits: ≈ 10 J/kg |
| β | 1e-10 absolute | ×300 | 1e-8 relative inner solve: ≈ 1e-8; `isen` and outlet permuted: 0.047 |
| T | 3e-9 K (class P) | ×3e4 over the measured T_σ floor | T_σ from the vapour-pressure ancillary instead of the Maxwell solve: ≫ 1e-6 K |
| W | 1e-9 relative (1.09e-3 W) | ×1000 | η on the wrong side: 4.2e5 W; M to 4 digits: 280 W |
| Derivatives (A8) | 1e-6 relative | closed forms in double: ≲ 1e-12 (estimate, not measured: O3) | a dropped dT_σ/dP term: O(1) |

Absolute, not relative, for ĥ: ĥ is shifted by a convention constant, and ĥ_O ≈ −3.8e4 J/kg is small only because of
that shift, so a relative bound would mean different things at the three points. 1e-5 J/kg equals ĉ_p × 4e-9 K, the
(P) class's T bound mapped to ĥ. Both ĥ and W bounds sit below the certificate's own (τ_E/ṁ = 0.010 J/kg, τ_E =
0.018 W), as the slice requires (the generator claims it). S-3 keeps the slice's τ_E/ṁ on ĥ (its point is the attempt
sequence, not the digits).

## 5. Assertions

Each assertion names where it runs. "Reference" means the JSON value at 50 digits.

- **FB04.A1 Isentropic point** (`isen`; SL-10's probe for E-F5-6 at P_O = P_out with Ṡ = Ṡ^in, and SL-15/SL-17 in the
  solved turbine): β_V within 1e-10 of `isen.beta_VAPOR`, β_L = 1 − β_V within 1e-10 of `isen.beta_LIQUID`; ĥ within
  1e-5 J/kg of `isen.h_mass_elemental`; T within 3e-9 K of `isen.T`; closed signature {VAPOR, LIQUID} with stability
  claim `exact`. No phase was passed to the point (candidates = the method's).
- **FB04.A2 Actual outlet** (the `turbine.outlet` connection and its stream point, C7): ĥ_O within 1e-5 J/kg of
  `outlet.h_mass_elemental`; stream point two-phase {VAPOR, LIQUID}, β_V within 1e-10 of `outlet.beta_VAPOR`, T within
  3e-9 K of `outlet.T`.
- **FB04.A3 Inlet** (`feed` TP point, `turbine` `in` PH point): signature {VAPOR} at both; ĥ_I within 1e-5 J/kg of
  `inlet.h_mass_elemental`; `in`'s T within 3e-9 K of T_in (the double of 623.15). No `inadmissible_phase(inlet,
  LIQUID)`.
- **FB04.A4 Shaft work:** W within 1e-9 relative of `W`; W < 0 and P_spec ≤ P_I (the turbine's one-sided checks pass).
  Mutation (SL-15): η applied as for a compressor gives `mutations.W_eta_wrong_side` and fails A4 by 3.8e8 tolerances.
- **FB04.A5 Energy:** the turbine's energy residual |W + ṁ ĥ_I − ṁ ĥ_O| ≤ τ_E and the overall residual ≤ τ_E; the
  certificate's τ_E for the turbine within 1e-6 relative of `tau_E_turbine` (a wrong E, such as one stream term,
  no |W| or a molar flow, misses by ≥ 19 %). **Not alone:** a dead turbine (W = 0, ĥ_O = ĥ_I) satisfies A5 exactly; it
  fails A2 (outlet superheated, β_V = 1), A4 and A6, which is why A5 is never asserted without them.
- **FB04.A6 Signatures, default start** (S-2): at closure `feed` {VAPOR}, `in` {VAPOR}, `isen` {VAPOR, LIQUID}; the
  outlet stream point {VAPOR, LIQUID}; rendered per ADR 0064 D3 (Q4.R3 order: VAPOR slot, then LIQUID). The opening
  signature at the default start is not asserted (it depends on the initializer; A7 fixes one).
- **FB04.A7 Reopen** (S-3): initial P_O = P_I = 3.0e6 Pa. At that start the isentrope passes through the inlet state
  (generator claim: s₁ > s_V(T_σ(P_in))), so the opening at `isen` is {VAPOR} with T within 3e-9 K of T_in. Then: at
  least 2 attempts, the last closing `isen` at {VAPOR, LIQUID} by adjacency; `VERIFIED`; final ĥ_O within
  τ_E/ṁ = 0.010066 J/kg and β_V within 1e-10 of the S-2 run's.
- **FB04.A8 Derivatives** (SL-10's IFT, SL-15's Jacobian): at `isen`, ∂ĥ/∂P_O at fixed Ṡ within 1e-6 relative of
  `isen.dh_mass_dP_at_S` (= v̂; extensive: ∂Ḣ^isen/∂P_O = ṁ v̂), ∂ĥ/∂ŝ at fixed P within 1e-6 relative of `isen.T`;
  dT/dĥ exactly `+0.0` at `isen` and at the outlet stream point; at `in`, dT/dĥ within 1e-6 relative of
  `inlet.dT_dh_mass`. The exact zero is registered because it vanishes at π = 2; the non-zero inlet value is its
  counterpart.
- **FB04.A9 Convention:** at every point ĥ − ĥ_native = Δ_h/M (`shift.Delta_h_molar`/`M`) within 1e-5 J/kg, the same
  constant at all three; the method's `describe_method().shifts` for H2O within 1e-9 relative of
  `shift.Delta_h_molar`. ĥ_O − ĥ_I within 1e-5 J/kg of `delta_h_mass` (convention-free).
- **FB04.A10 Generator** (`s05_reference.py --fb04 --check`): exits 0 with every claim holding and the committed JSON
  byte-identical; `fb04_floor.py` exits 0. Claims include: the coexisting pairs; superheat ≥ 50 K; both qualities in
  [0.85, 0.95]; the opening claim of A7; (∂h/∂P)_s = v; the 50- and 60-digit runs agree to 1e-44; the three ĥ pairwise
  more than 1e6 ĥ tolerances apart; β_isen and β_O more than 1e6 β tolerances apart; the mutation of A4 outside 1e6
  W tolerances; the ĥ and W tolerances below τ_E/ṁ and τ_E.

**Why these states.** Three distinct point states (superheated, wet isentropic, wet actual): a permutation of `isen`
and the outlet is caught by β and ĥ (T is equal at both, by physics, and is therefore not used to tell them apart). The
superheated inlet makes the PS point change signature between the S-3 start and closure. ṁ ≠ 1 and η ≠ 1 make a
dropped factor visible.

## 6. What an implementation reports when it cannot run an assertion

- A run that cannot evaluate a point (`isen` refused, stream point refused, phase check unable to run) is not
  `VERIFIED` (D-S6: a required check that cannot run grades `UNVERIFIED`); the test asserts the grade and the typed
  reason, and A1 to A9 are then reported **failed**, never skipped.
- Before SL-15/SL-17 exist, SL-10's probe asserts A1 and A8's `isen` and `in` parts only; the others are not yet
  claimed (the test lists them as `not_yet_built(<work order>)` in its docstring, not as passes).
- A run that declares a phase anywhere is not FB-04; the test asserts the change set has none (A6's precondition).

## 7. Open questions (each with a default)

| # | Question | Kind | Default |
| --- | --- | --- | --- |
| O1 | Cite the textbook ideal-Rankine example these states coincide with | needs a fact: edition and page read from the book | synthetic; cite nothing until checked (no number depends on it) |
| O2 | E's stream set: the unit's material connections (2 for the turbine) or each connection once flowsheet-wide | needs the reading of ADR 0063 D6 by F4 | per unit, its connections; the overall check uses the flowsheet's boundary connections; if F4 reads otherwise, `tau_E_turbine` is re-emitted and A5 follows |
| O3 | A8's 1e-6 relative rests on an estimated floor | needs a fact: SL-10's IFT against central differences at these states | 1e-6; amend if SL-10 measures the IFT error above 1e-8 |
| O4 | The solve floor of section 4 (O-1's 1e-12) | needs a fact: F4's O-1 report (SL-08) | 1e-5 J/kg; amend if O-1's achieved PS/PH residual maps above 1e-6 J/kg |

## 8. What this does not establish

- No row has run. Every value is a closed-form consequence of IAPWS-95 at 60 digits by the generator (independent of
  the product's derivative code), not a measurement of a turbine and not validation against plant or literature data.
  The textbook coincidence (O1) is unverified and carries no weight.
- The generator's φ is the one admitted against CoolProp 8.0.0 and `iapws` 1.5.5 at S05's states; no cross-check file
  covers the FB-04 states themselves.
- The floor script measures the legacy kernels in double, not the composed method or the v2 solve; O4 closes that.
- Nothing here tests C > 1, a declared phase, zero flow, an energy connection or another method.

## 9. Effect on the slice note's defaults

S-2's defaults are replaced: β 1e-9 → **1e-10** absolute (the (P) class and S-3's own bound; floor margin ×300);
ĥ 1e-9 relative → **1e-5 J/kg absolute** (a relative bound on a shifted value is ill-posed; at the outlet the old
default was 3.8e-5 J/kg, so the strength is about the same); T 3e-9 K and W 1e-9 relative kept. Q6's defaults are
kept; the textbook clause resolves to "synthetic" (O1).

## 10. Reproduce

    PATH=<main>/.venv/bin:$PATH python docs/derivations/scripts/s05_reference.py --fb04 --check   # about 7 min
    PATH=<main>/.venv/bin:$PATH PYTHONPATH=src python docs/derivations/scripts/fb04_floor.py
