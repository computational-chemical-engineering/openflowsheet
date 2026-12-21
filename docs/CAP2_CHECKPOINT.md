# CAP-PILOT-2 checkpoint (engineer 5, 2026-12-21)

Brief `docs/briefs/CAP-PILOT-2.md` (main repo), rules `docs/LINE07_RULES.md`, ruling
`docs/derivations/F6GAP-rulings.md` (§2 GAP-1, §11.2 item 6), decisions `docs/F6GAP_DECISIONS.md`.
Earlier: GAP-2 done; 13-row F0 re-pin ca3a6da2; consumers 6df291d5 (A3). No STOP open.

## Done (GAP-1 steps 1-2), commits 29220f19, 53aa034e, 95a61be0, 10ea226a
- Flash layer: `phase.flash.saturated_beta(method)` (not native, one component, `Tsat` in
  properties); `flash()` admits PBETA on it, `_checked_beta` (β + 0.0; non-finite or outside [0, 1]
  -> `FlashRefusedError(invalid_spec {quantity, value})`, DECISION F6GAP-5); `discover()` PBETA returns
  `canonical((VAPOR, LIQUID))`, record `saturation: beta/P at Tsat(P)`; outlets E1 (v at whole n).
  `fixed_set._beta_split` (rows of §2.2, amounts by family, β + 0.0), `_saturation` factored out of
  `lever_rule` unchanged. tests/f5 flash_c1, delegated_route (PINS), flash_wiring, dispatch, gap2: 51 passed.
- Material layer: `_beta_admitted` admits `saturated_beta`; `_beta_refusal` raises
  `StatePointRefusedError(invalid_spec {point, quantity "beta", value repr})`; `_evaluate_two_phase`
  E1 (empty family evaluated at n) and E2 (`_two_phase_outputs(..., whole)`: flow value + 0.0).
  DECISION F6GAP-6: `units_v2` `amount_weighted` left a product (−0.0 at an empty slot with o_p < 0,
  e.g. iapws95 ELEMENTAL β 1 LIQUID); o_p n/β columns bitwise +0.0 at n = 1, roundoff ≤ 4.6e-12 at n = 2.5.
- Probe (scratch, not gate evidence): T at W-101325 373.12429584768313 (ref …307963, 1.5e-16 rel);
  W-450 T = 450.0, Ḣ β column 36485.40701250156 (ref …152, 1.1e-15); R-327353 276.2685576984574;
  `no_saturation: Tsat at 500.0 Pa outside [611.6547710078928, 22038405.726924013] Pa` verbatim
  (flash FlashError, material DomainError `s#xp: …`); wilson, pr-c1 keep `flash_spec:beta/P`.
- G1.12 pins moved: W3S1.A10 third clause (wilson-ig-v2, `convention=None`: ELEMENTAL has no anchor),
  tests/f6 C3 β line (`_compile` helper). tests/w3 + test_specifications: only
  `tests/w3/test_component_separator.py::test_6_…[composed.iapws95-v1 | coolprop-heos-v1]` red,
  expected until the registry provides `flash:PBETA` (step 3).

## Next, in order
3. `verify/phase_check.py` (+ `v2_certificate.py` if needed): §2.4 spec row (VAPOR family counted) and
   saturation row at β* ∈ {0, 1} (tm* = ln φ_other − ln φ_bulk, τ_tm 1e-8, character check); registry
   `flash:PBETA` on the two methods, `scripts/registry_builtin.py --write`, `coverage_matrix --write`
   (OQ-1: the two separator rows VERIFY -> `built`, limitation entries removed), ADR 0062 D2 / ADR 0065
   count errata in the matrix commit; COMPILER_SHA256_PIN re-pin (phase/ edits); catalogue check
   (OQ-2: `msg_catalogue.py check` with `invalid_spec` params; add args if needed).
4. G1 tests (new `tests/f5/test_f6gap_gap1.py`, reference `docs/derivations/scripts/f6gap_reference.json`
   `gap1`); PERF-2 re-take (`F6GAP_MOVED`, `without_perf2`, A3 §11.2 item 6); provider-naming sweep (A3 F9).
5. F2/F5 register entries, B3-B6 end measurement (§4.4), `docs/CAP2_ACCEPTANCE.md`, B7a-B9.

No job running. Venvs: main `.venv` serial, `.venv-testmap` for `-n 8` (needs `--basetemp` parent).
