# X17 review (design lane, `reviewer`, once for the package)

Brief `docs/briefs/LINE07-X17-review.md`; diff `ec3569d7..f49a1dc0` on `wp/X17`; authority
`docs/derivations/X17-registration.md`, ADR 0062/0063/0068 X17 amendments, ADR 0019 Amendment 20, `docs/X17_DECISIONS.md`.
2026-12-17. Probes run (serial, thread pins, main venv): S-KG at a synthetic polar Z_c = 0.30; the NH3 dipole branch
sensitivity; `cells_for` with the checkout hidden (`legacy._checkout_root = None`); CoolProp CAS uniqueness.

**X17 review: 2 must-fix** (M2 needs the user's decision), 4 should-fix, 7 notes.

## Must-fix

- **M1 `application/stream_transport.py:205-208` (via `stream_table.py:938-946`): an installed wheel raises on
  `transport=True` for two of the five bases.** `cells_for` reads the basis's legacy record file through
  `legacy.available_bytes`; `benchmarks/syn001/components.yaml` and `benchmarks/s07/components.yaml` are not in
  `resources.PACKAGED`, so outside a checkout it raises `FileNotFoundError` (measured: s07 and syn001 raise, m01 is
  served). Scenario: `pip install openflowsheet[coolprop]`, a CoolProp-HEOS (s07) or SYN-001 job,
  `get_stream_table(job, transport=True)`: a traceback on Python and CLI, `internal_error` on HTTP and MCP. Every test
  runs in a checkout, so none sees it. Fix: a record file that is not available gives every cell a typed refusal
  (`cells.blocked`, an existing catalogue code such as `dependency_missing(<source>, records:<file>)`, or
  `record_parameter_missing`), plus one test with `_checkout_root` patched to `None`. Packaging the two files instead
  moves the inventory pins and is the larger change.
- **M2 `application/stream_transport.py:56-57` (`ASSIGN`), DECISION X17-WO4-2: the routing does not deliver decision
  1. Needs the user's decision (see ruling 3).**

## Should-fix

- **S1 `methods/transport/kinetic_gas.py:225-228, 345-356`: Lucas F_P is NaN for a polar component with Z_c > 0.292,
  and the NaN is served.** Measured: NH3 with V_c scaled to Z_c = 0.30, **at zero mole fraction** in an H2/N2 vapour,
  gives μ = NaN with no refusal (φ_ij reads μ_j for every i). `_cell` writes `{"value": nan}`, and the table's digest
  then raises `CanonicalizationError`. No 0.7 record reaches it. Fix: ruling 1.
- **S2 `tests/x17/test_x17_exposure.py:71-98, 150-170`: E1 covers S-CP cells only.** The cells come from TH-C1, which
  is pure water, so `D_ms` is empty. The S-KG path from a real bundle (provider-order fractions, the pair column map
  `_pairs` with declared ≠ provider order) is checked only synthetically, with two components (one symmetric pair) and
  `value > 0`. A column-map slip at three or more components would pass. Add a converged multi-component vapour bundle
  (an m01 NH3-loop flash, or X09's let-down once merged) whose every μ, λ (after M2) and Đ cell equals
  `KineticGas.evaluate` at the stored state bitwise.
- **S3 manifest `evidence/X17/874acc1c…/manifest.json`: it claims a little more than the evidence shows.** (a) The
  E2 text names TH-C1's c8a8bfac only. The registration asks for every R4-G3 snapshot: cite the unchanged ST snapshot
  suites as that evidence. (b) P1 and the WO5 text imply that an installed package serves the cells. No installed
  package was run, and M1 shows that it fails for s07 and syn001. (c) B1 should read `verified` (registration §9
  outcome words), not `pass`. (d) The Q1 limitation should carry the bound given under ruling 4.
- **S4 Q1 is closed before 0.7.0 (not before the merge).** NSRDS-NBS 10 is a free NIST publication. Read the three
  values and record table and page in X17_DECISIONS. A different value amends the record, as registration §10 says.

## Notes

- N1 X17-WO3-4 is acceptable: reuse `transport_out_of_domain(…, state, …)` and add no new code. The catalogue
  `action` (`refusals.yaml:2718`) advises "a lower pressure or a higher temperature", which is wrong for a LIQUID
  branch with no root and for a non-finite CoolProp value. Change it to "...or a state on the phase's own branch, or
  assign them to another source".
- N2 S-KG refuses a whole phase when a **zero-fraction** component lacks a parameter, and one pair's T* outside
  [0.3, 100] refuses every pair of the state. Both are conservative and match the registration's text, but this
  behaviour is not documented. Negative mole fractions (ST lists signed amounts, Q4.R11) are not guarded. Suggest
  `transport_out_of_domain(…, mole_fraction, …)` for any y_i < 0.
- N3 `stream_transport._route` re-implements `compose._route` and is held equal by a test. Under M2's rule it becomes
  the table's own documented default; say so in its docstring.
- N4 S-CP builds a fresh `AbstractState` for each evaluation (105 µs against 15 µs reused, X17-WO3-2). This is
  negligible at stream-table scale and right for history independence.
- N5 Code health +0.10 (X17-WO4-6) comes from parameter counts forced by the facade's keyword convention. It is
  logged with its paydown item and accepted.
- N6 A6 is a regression pin (CoolProp against CoolProp) except for water, where C23 checks against IAPWS. The
  manifest does not claim more.
- N7 The WO5-6 "unexplained" A32 pass is explained: the `built` fixture (`test_t08_w2_inventory.py:234-276`) copies
  git-tracked files only, so the file was absent until it was committed. It was not a stale artifact.

## Rulings

1. **Numerics (Q1).** `kinetic_gas.py` and `coolprop.py` implement §4 and decision 1 exactly, checked term by term:
   Lucas ξ, μ_r (D, bar), the three F_P branches, F_Q with exponent 1/M (g/mol), the bracket ×1e-7 Pa s; Chung
   α = c_p/R − 5/2 with θ = T/1000 K (ADR 0061 form table), β, Z, Ψ, λ = 3.75ΨRμ/M (kg/mol); Wilke φ_ij and the same
   φ for λ; TGS σ (atm, Å) and ε/k; Neufeld's eight constants; m_ij and Đ in SI, which matches Poling 11-3.1. S-CP
   fixes the branch by `specify_phase` before the PT update (VAPOR → gas, LIQUID → liquid, FLUID → none). CoolProp
   raises where the imposed phase has no root, which becomes a refusal, and a non-finite value is refused. CAS
   matching is unique: no duplicate CAS in CoolProp 8.0.0's FluidsList. **F_P at Z_c > 0.292: (a) a refusal, no new
   code.** In `KineticGas.__init__` keep `undefined = polar & ~(z_c <= 0.292)`. In `_static`, for `mu` and `lambda`
   only, after the missing-parameter check, the first such component gives `transport_out_of_domain(source,
   critical_compressibility, repr(Z_c), "0.292")`. This applies at every fraction, as missing parameters do, and Đ is
   unaffected. The catalogue `why` gains one sentence, and one test uses the synthetic NH3 above. A documented limit is
   not enough, because the NaN reaches the document.
2. **Output only (Q2): sound.** `compose.route_items` is called by `compose`/`native` only for its refusals. Its
   result is discarded, and no provider, residual, Jacobian, certificate or bundle reads a transport item. With
   `transport=False`, `build` and `_phase` are unchanged (one guarded member). The CLI sends `transport` only with the
   flag. The HTTP boolean parse applies only to declared-boolean members (no other GET has one). On MCP the property
   is optional. The document is byte-identical on every transport; this is tested at TH-C1 and by the unchanged ST
   snapshot suites.
3. **Routing (Q3): not what decision 1 means.** Decision 1 serves μ and λ of a VAPOR/FLUID phase **of any
   composition** (S-KG, A1–A2 are its evidence) and reference μ, λ of one-component phases (S-CP; it names steam).
   Decision 2 (d) routes per (item, family) inside a method set. Decision 4 says nothing on the table's default when a
   revision declares no sources, and that is the gap WO4-2 filled. `ASSIGN` drops all of S-KG's μ and λ: every gas
   mixture is refused. R4's split drops S-CP for pure vapour (TH-C1 steam is refused). **Change (my preference):** the
   table's default routes μ and λ of a phase with exactly one component present (X17-WO3-3's test) to
   `transport.coolprop-v1`, and of any other VAPOR or FLUID phase to `transport.kinetic-gas-v1`. LIQUID and Đ stay as
   they are, there is no fallback on a refusal, and each cell names its source. Replace `routes()` and its test with
   this rule and add S2's bundle. ADR 0068 X17-A3 gains: "With no `sources` declared, the table routes μ and λ of a
   phase with one component present to transport.coolprop-v1 and of any other VAPOR or FLUID phase to
   transport.kinetic-gas-v1, Đ to transport.kinetic-gas-v1; each cell names its source." That is a new sentence in an
   accepted amendment, so it needs the user's card, together with ruling 5. If the user declines, the alternative
   inside A2 with no card is R4's split (`mu@VAPOR`, `mu@FLUID`, `lambda@VAPOR`, `lambda@FLUID` → S-KG). Keeping
   `ASSIGN` with its limitation is the third option. **X17-WO3-4: accepted** (N1).
4. **Records and rights (Q4): confirmed, no row edit.** coolprop: MIT library, critical densities are published
   numerical facts, condition met by NOTICE. nsrdsnbs10: a US Government work, three numerical facts. symmetry: no
   third-party data (its `basis` text "published numerical constants" does not fit; cosmetic). lucas1981: one constant,
   Q(H2) = 0.76 as Poling eq. 9-4.17 gives. The rows' `decided_by` already names this pass. The NOTICE X17 section is
   accurate. **Q1 is acceptable as a stated limitation for the merge**, with a measured bound. NH3's μ_r = 0.0783
   against the 0.075 branch threshold flips only if the dipole is ≤ 1.439 D (−2.1 %). A flip moves μ_NH3 by +0.48 %
   (300 K) or −0.50 % (600 K). H2O (μ_r 0.0946, flip at −11 %) and C3H8 (1.2e-4) are far from any threshold, and
   nothing else reads the dipole. Close it before 0.7.0 (S4).
5. **ADR 0019 Amendment 20 (Q5), corrected sentence** (replacing "The served MCP tool list does not move; the served
   schema chain gains the link `without_x17`."): "The served MCP tool list moves, with no tool added or removed and no
   tool description changed. `get_stream_table`'s input schema gains the optional boolean `transport`. The
   quantity-kind enum in `list_models`' output schema gains the four kinds `dynamic_viscosity`,
   `thermal_conductivity`, `diffusivity` and `electric_dipole_moment`, and its description gains one sentence. The
   served digest is `0b168aaa…`. The served schema chain gains the link c_18 `without_x17`, which removes exactly these
   and restores F8-SL-18d's `46ab5311…`." Registration decision 4's "(one input schema)" has the same omission.
6. **Manifest (Q6):** S3.

## Not examined

`stream_table_format.py` text and CSV rendering beyond E2's check; `schemas/stream-table.schema.json`;
`scripts/m07a_rc.py` and `registry_builtin.py` generator edits; the 50-digit generator `x17_reference.py` and the
oracle script (taken as `--check` PASS, per the decisions log); the values of the individual re-pinned tests (their
causes were read, not recomputed); `methods.json` descriptor bytes; docs-site text.
