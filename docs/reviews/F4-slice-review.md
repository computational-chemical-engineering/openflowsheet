# F4 slice review (SL-09): `wp/F4` at 1e1242a2 (F4-WO1, WO2, WO3, WO4a)

Reviewer (design lane), 2026-11-30. Base 64fa9c19. Specification: ADR 0063 (D1 to D7, M2, E-F4), the slice note
(§2, D-S3, SL-02/05/07/08), foundation rulings Q1, Q2, FB-04 (`wp/F5:docs/derivations/FB04-registration.md`).
Spot-runs used the main `.venv` with `PYTHONPATH=src:.`; scripts in the session scratchpad, not committed.

**Verdict.** The delegation layer (compose, lock view, identity, convention constants) is faithful to D2 to D4, and
the bitwise claims rest on a sound mechanism (the composition calls the unchanged legacy provider; `Bitwise` compares
bit patterns and fails loudly on anything it cannot compare). Two defects block the slice: the π = 1 point solve can
fail to terminate at its rounding floor (F-1), and the IAPWS-95 composition cannot be given FB-04's record, while
the record it is given has the wrong molar mass for a mass-native EOS (F-2). Both reach SL-10 and SL-15 directly.

## Findings

**F-1 (must-fix) `material/point_solve.py:100-118`: the solve loops at a collapsed bracket.** Convergence is tested
only on a Newton step strictly inside `(below, above)`. When the root lies between two adjacent doubles, the Newton
candidate lands on or outside a bracket end, the bisection midpoint rounds to that end, the same sample repeats, and
the loop ends with `not converged in 100 iterations`. Measured: (a) shipped config (`l01` H2O, ELEMENTAL), PH round
trip from the TP point's ĥ: (300 K, 101325 Pa, LIQUID) fails at n = 7 and n = 100 mol/s (stuck at T =
299.99999999999795 K, r = +1 ulp of Ḣ, 2.33e-10 W resp. 3.73e-9 W); 2 of 30 round trips over 6 states x n in {1, 2,
7, 100, 1000}. (b) FB-04's inlet at its own n = 100 mol/s (s05 record, admission bypassed, see F-2): `DomainError
... (last T = 623.1499999999996 K)`; the same ĥ at n = 1 converges (ΔT = -1.1e-13 K). O-1 and Q1.A2 test n = 1 only,
which hides it. **Fix:** when the bisection midpoint equals `below` or `above` (bracket = adjacent doubles), or the
candidate equals t, return the sampled bracket end with the smaller |r| as converged (keep both end samples; the
result stays a pure function of the key). Extend O-1 to n in {1, 7, 100} and FB-04's inlet at n = 100 mol/s.

**F-2 (must-fix) `methods/compose.py:316-320`, `material/model.py:284-289`: water record admission and molar mass.**
FB-04 is registered on `s05` (M = 0.018015268 = `iapws95.M`); `s05` carries no InChIKey, so
`compose` refuses it (`records_not_delegable`, measured). The tests compose `l01`'s H2O, whose M = 0.01801528. The
kernel's molar values are h_mass·M_kernel, and the model divides by the record's M, so every ĥ is off by
M_kernel/M_rec - 1 = -6.66e-7: at FB-04's inlet the native ĥ through the model is 3 116 061.301 J/kg against the
reference 3 116 063.377 (-2.08 J/kg); on ĥ_O - ĥ_I (-606 086 J/kg) +0.40 J/kg, against FB-04's 1e-5 J/kg (4e4 x).
D2's own principle ("admitted only when its delegate reads exactly the lock's data") is violated: the delegate uses
its own M, not the lock's. Falsifier with the admission bypassed on `s05`: shift Δ_h = -45 902.570 301 197 77 J/mol
(the generator's h_ig), Δ_s = -125.529 406 457 013 9 with `entropy_datum`, inlet elemental ĥ = FB-04's within
1.16e-10 J/kg. So the chain is right once the right record is admitted. **Fix:** ruling 2's clause below, in
`_admitted` (InChIKey, else CAS; plus `molar_mass == iapws95.M` bitwise, else `records_not_delegable`); apply the
same M check to `composed.coolprop-heos-v1` against CoolProp's molar mass. Move the IAPWS tests to `s05`
(FB-04's datum-0 path: `anchor_defaulted` ig, `entropy_datum`) and Q2.A11's formation-data path to an `s05`-derived
test record with `formation` registered in an in-memory store (as `test_scales._shifted_lock` already does).
`s10`'s H2O (M = 0.018015) is then refused for IAPWS too; ADR 0063 D4's water sentence should say so (`s10`
serves `composed.wilson-ig-v2`).

**F-3 (should-fix) `material/model.py:531-546`: the shift application is a second implementation.** `_extensive`
re-implements D4's extensive shift instead of calling `convention.shift_flow` / `shift_derivatives`, which no
production code calls. Q2.A1 (`tests/f4/test_convention.py:252,260`) and Q2.A7 (`:425`) therefore pin helpers, not
the path the solver uses: a reordered or fused sum in `_extensive` passes them. `_extensive` also drops Q2.A7's
`+0.0` normalisation (n = 0 with h < 0 gives Ḣ = -0.0). Same bits as `shift_flow` for a flowing C = 1 point, so no
slice number moves. **Fix:** `_extensive` calls the two helpers; before SL-17 (E-F4-8, energy check read Ḣ).

**F-4 (should-fix) `tests/f4/test_material_model.py:112-163`: the Jacobian check covers PH only and judges columns
loosely.** PS, `molar_*` and `*_flow` kinds (the isentropic reference uses (Ṡ, P)) are not checked; the error scale
`max_j |J_ij x_j|` reads |ĥ| including the elemental shift (-1.34e7 J/kg on `l01`), so the P column is judged about
100x more loosely than its own size (a 1e-4 relative error in dT/dP passes). Spot-run: PS specific, `entropy_flow`,
`molar_enthalpy`, `molar_entropy` on water: per-entry relative error <= 6.3e-7, at the CD noise, so the code is right.
**Fix:** add those kinds and judge each entry against its own column's |J_ij x_j| (or on the native convention).

**F-5 (should-fix, for SL-11) identity of the thermo face.** D2 says every composed method's closure includes
`material/*`; the computed sets hold only `material/{state,phase_id}.py` (`registry/builtin/methods.json`).
`material/{model,point_solve,scales}.py` are in no identity set, so an edit to the point solve moves converged bits
and no hash. **Fix:** SL-11 asserts that the v2 compiler's self-hash closure holds the three modules; amend D2's
sentence to "`material/state.py`, `material/phase_id.py` (the import closure)".

**F-6 (note) `material/model.py:397-420`.** `entries_read` lists a delegate's records whole, so a Wilson VAPOR
point reports `vapour_pressure:l` entries it does not read, and F8 could flag a false extrapolation at C > 1. ADR
0067 D6 asks for a phase-model reading. Slice unaffected (`inchikey` gives `()`); decide in the widening.

**F-7 (note) `material/model.py:288,613`.** A record without `molar_mass` becomes NaN and surfaces as "residual not
increasing"; refuse it at registration. `sum(n)` is compensated in Python 3.13 while the values use a sequential
total: one more source of 1-ulp disagreement at C > 1; use the same loop.

**F-8 (note) `methods/compose.py:206-209`.** `describe().reference_convention` is the flowsheet's while
`evaluate_phase` and `flash` return native values (per D2/D4; the shift lives in `MaterialModel`). Any consumer of
the frozen protocol would misread h. State it on the class; no slice route reaches it.

**F-9 (note).** O-1 measured PH only; FB-04's O4 asks for the PS/PH floor. SL-10 reports the achieved PS residual of
`point_solve` at π = 1. M2 (i) and the E-F4-8 point test assert `floats >= 1`; pin 606 and 13959 so a slide into
refusals fails. Both run on the native convention; the shifted values first meet E-F4-8 at SL-17.

## Rulings

1. **F4-WO2-1: adopt the build's reading.** D2 is a decision clause, M2 (i) a proof obligation written before
   S11's fill rule; `flashes` equals the legacy `("TP",)` anyway. Amend M2 (i): "... every `describe()` field
   except shifts, the identity fields (`provider_id`, `implementation_sha256`, `data_sha256`),
   `reference_convention` on a non-native convention, and D2's fixed `state_definition`, `phases`, `flashes`".
2. **s05 water: amend D2's identification rule** (and change the code, F-2). Replace the `composed.iapws95-v1`
   bullet by: "`composed.iapws95-v1`: one record identified as water (InChIKey XLYOFNOQVPJJNP-UHFFFAOYSA-N; a
   record without an InChIKey by CAS 7732-18-5) whose `molar_mass` equals the kernel's M (0.018015268 kg/mol)
   exactly; the method reads its identity, `molar_mass` and `formation`." Rejected: adding the key to `s05` (measured:
   the file SHA is pinned only in `records/legacy_index.json`, the record SHA 5cfda8d6... also in two `record_page`
   fixtures, and the v1 IAPWS basis does not read the file, `models/revision_flowsheet.py:232`, so F0 very likely
   stays, not run; but it leaves `l01`'s wrong M admitted and gives two records one key); moving FB-04 to `l01`
   (the premise "a constant shift of its h" is false: ĥ moves by the M ratio too, 0.40 J/kg on Δĥ).
3. **F4-WO3-3: adopt the build's reading (refuse; no exemption).** Q2.R9 (c) says the anchor evaluation passes the
   method's guard and declared domain "like any other evaluation", and the method keeps its native convention
   (Q2.R5), which is what the build does. An ideal-gas domain separate from the Psat box is a new method version with
   per-phase-model domains (widening), not a code exemption. No ADR edit; not on the turbine path.
4. **F4-WO4a-6: FB-04 uses M = 0.018015268** (s05, = `iapws95.M`) for every ĥ. With the molar feed (n = 100 mol/s),
   W = n Δh_molar and T, β do not depend on M; S-2's T, β, W tolerances survive either M, its ĥ tolerance (1e-5 J/kg)
   does not survive `l01`'s (-2.08 J/kg native at the inlet, +0.40 J/kg on Δĥ). Ruling 2's M clause enforces it.

## Not examined

`methods/vocabulary.py`, `description.py`, the PR-C1 and CoolProp adapters beyond `compose`, the catalogue texts and
`docs-site` pages, the four regenerated capability fixtures, `scripts/registry_builtin.py`, `wheel_data_check.py`.
Not re-run: the suites, F0, the 606 and 13959 float tests, anything with CoolProp. The registry fixture holds
c4588881..., the WO3 end state the log records.

F4's slice part ready for the milestone: yes after must-fixes (F-1, F-2).
