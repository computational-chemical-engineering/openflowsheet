# F5 slice review (SL-16): `wp/F5` at a8ddfcb2 (FB-04 registration, F5-S2a, S1, S2b, S3)

Reviewer (design lane), 2026-11-30. Base 64fa9c19 (`git log --first-parent 64fa9c19..a8ddfcb2`; F4's merges not
re-reviewed). Specification: ADR 0064 (D1 to D7, exit tests), the slice note (§2, D-S2, D-S3, D-S4, D-S6; SL-01,
SL-04, SL-10, SL-13, SL-14), `docs/derivations/FB04-registration.md`, `docs/F5_DECISIONS.md`. Spot-runs used the main
`.venv` with `PYTHONPATH=src:.:scripts`; scripts in the session scratchpad, not committed.

**Verdict.** The slice part is faithful to ADR 0064 and the slice note, and the numerics are right: the C = 1
discovery, the π = 2 reduction and its IFT rows (re-derived below), the scalar stability and the closed-form
indicator are correct, and the legacy path is untouched by construction (two reads of the literal, nothing else).
Two tests are red at the head and block the merge (F-1, and F-2 from F4's descriptors). One defect blocks SL-17's
first bundle (F-3).

## Spot-runs (what was doubted, and the number)

- **E-F5-1 falsifier** (v3 removed from `T05B_RULES` by monkeypatch, the committed test run unchanged): 61 cases
  (45 registered v2, 16 v1), 1159 events, 84 attempts, **17 differ**. The decisions file's number is reproduced; the
  test is sensitive. `grep` over `src/` finds no read of the contract literal besides `region.py:342` and
  `executor.py:812` (both through `t05b_rules`), so the dispatch is complete.
- **FB-04, third source.** CoolProp 8.0.0 `HEOS::Water` at the FB-04 states against `reference.json`: T_σ(P_out)
  −2.2e-11 K, β_isen −3.9e-14, β_out −3.2e-14, ĥ_O − ĥ_I −8.0e-8 J/kg, native ĥ_in 3 116 063.37662 J/kg (equal to
  10 digits). With the generator (mpmath, `mp.diff`) and the product (E-F5-6: β 2.7e-16, T 1.2e-13 K), three sources
  agree, all inside FB04 §4's tolerances. This closes FB04 §8's "no cross-check file covers the FB-04 states".
- **Adjacency, by hand:** `select_restart([({L}, α = 1), ({V+L}, α = 0.5)], frozen {V})` returns {V+L}. Correct, but
  no committed test exercises it (F-4).
- **Events against the schema:** the toy's 13 solve events all violate `solve-event.schema.json` (F-3).
- **Tests at the head:** `tests/f5` (dispatch's corpus test deselected), the chain, surface-digest, x06 and t05b
  literal suites: 168 passed, **1 failed** (F-1). Wider run (167 test files that name the contract, the policy or
  certificate schema, the registry, `MaterialModel`, identity or the executor): 4857 passed, 3 skipped, **1 failed**
  (F-2), 43 min.

## Findings

**F-1 (must fix).** `tests/test_t05b_literal.py::test_b06_no_registered_policy_names_v2` fails at a8ddfcb2:
`tests/f5/test_contract_v2.py:72` (the toy's v3 policy) and `:294` (the v2 policy of the refusal test) are
`phase_contract` keywords outside the exempt set. Broken since e4f3db5d; S2b's and S3's acceptance runs did not
include the file, and it is not in the surface suites, so CI on the merge would be red. Fix: extend S2a-5's exemption
to a per-file table with pinned counts (`test_dispatch.py`: 3, `test_contract_v2.py`: 2), each with its reason
(Ruling 1), and add `tests/test_t05b_literal.py` to F5's per-work-order test set.

**F-2 (must fix; F4's descriptors, red on this branch).**
`tests/test_s19_w5_gate.py::test_s2_the_real_chain_passes_a_comment_edited_tier_3_step` fails at a8ddfcb2: the W5
pin (`scripts/w5_identity.py`, W5-S2) reports `predict exit 1` because it holds no module set for the `methods`
table's `property_method:composed.*` descriptors (`held None, generated [...]` for `composed.iapws95-v1`,
`pr-c1-v1`, `wilson-ig-v2`, the CoolProp ones). Those descriptors arrived with `wp/F4`; F5's own `phase` table is
held (S2a-3). Not in the F4 review or either decisions file. Not checked on `wp/F4`'s head. Fix: the W5 pin learns
the `methods` table as F2 taught it `material.json` (4b820b97), on `wp/F4` if it fails there too, then remerge.

**F-3 (should fix; due before SL-17 writes a bundle; needs a decision).** `phase/contract.py:152-159`
(`core_signature`) hands the K03 core values `VAPOR+LIQUID`, `absent`, `present`; `solve-event.schema.json:65-71`
admits only `LIQUID`, `VAPOR`, `TWO_PHASE`, `ZERO_FLOW`. Every v2-compiled run carries a `zero_flow_form` entry, so
every event it writes is outside the published schema (toy: 13 of 13). Nothing validates at write time today, but
SL-17's `solve-events.json` and any schema test over it will. Fix: see Ruling 3.

**F-4 (should fix).** "Reopens ... by adjacency" (SL-13) is not falsifiable on the toy (S2b-6, measured), and
`tests/f5/test_contract_v2.py` has no test of `select_restart` itself: `adjacent → False` passes the whole suite.
Fix: one unit test with a non-adjacent larger-α candidate (the hand check above), asserting {V+L} is chosen; with
the mutation it picks {L} and fails.

**F-5 (should fix).** `run/identity.py:204` puts `phase_stability.reason` into R0, and
`verify/phase_report.py:96-104` constrains `reason` only for `unsupported`. A free-text reason that carries a number
(the verifier's own `witness … (tm* = …)` at `verify/phase_check.py:256` is one such format) would put an adaptive
float into R0, against S3-2's rule and replay identity across platforms. Fix: a closed vocabulary for `reason`
(`stable`, `witness`, `no_inactive_candidate_answered`, D7's four) checked in `__post_init__`; cheap now, costly once
REL070 registers v2 references.

**F-6 (should fix).** `verify/phase_check.py:156-164`: an active phase the method refuses at (T, P) makes
`equilibrium`, `spec`, `stability` `unsupported`. A state labelled {VAPOR} at a subcooled (T, P) outside the band
(the method refuses VAPOR `phase_not_stable`) then grades UNVERIFIED, not FAILED. Q5.R5 reads that refusal as the
method's admissibility decision, and the solver's screen treats it so (S2b-5). Fix: a phase-rule refusal of an
active phase fails `stability`; other refusals stay `unsupported`.

**F-7 (note).** `verify/phase_check.py:103` checks the report's labels against the state's but not Q4.R3's order
(VAPOR slot before LIQUID); a (LIQUID, VAPOR) pair agreed by both passes.

**F-8 (note).** `phase/fixed_set.py:120-122` reads `Tsat` from `active[0]` (VAPOR) at the T box's low end, `discover`
from the low end's phase. Spot-run: iapws95 and coolprop-heos answer `Tsat` from either family at 1e5 and 1e6 Pa, so
it holds today; a provider that guards `Tsat` by phase would refuse. Pass the T_σ that `discover` read.

**F-9 (note).** At π = 2 the rows for an absent component (`fixed_set.py:150-153`, the two-phase chain in
`material/model.py`) differentiate a function the solver cannot reach (n_c > 0 refuses `flash:multicomponent`).
Harmless for one-component methods (FB-04); F5-WO2 owns it.

**F-10 (note).** `phase/contract.py` `solve` lets `StatePointRefusedError` from an opening propagate
(`flash:multicomponent`); its docstring names only `ContractRefusedError`. SL-17's route must map both.

**F-11 (note).** c_14 (R-1077) and c_15 (R-1078) are registered consistently on this branch (`m07a_rc.py`, chain
and surface-digest tests pass). c_15 is ADR 0063 D6's schema member but lives only on `wp/F5` (88a116c0, not an
ancestor of `wp/F4`); D-S7's merge order still holds because `wp/F5` contains `wp/F4`. F4's manifest should say its
schema member ships with `wp/F5`.

**Checked and sound.** π = 2 IFT (`fixed_set.py:147-162`): with β = (t − F_L)/(F_V − F_L), dβ = (da − β dD)/D,
dF_p/dP = F_p,T τ' + F_p,P, dn_V = β dn + n dβ; the code matches term by term, dT/dn = dT/dvalue = +0.0 exactly.
The bracket rule (`flash.py:197-205`) is right at C = 1 (F monotone in T along the isobar, one jump at T_σ). Screen
and closure use one evaluation and one subtraction, so they agree to the bit. The certificate field is absent when
`None` (M3 and M5 pinned against `benchmarks/f0/corpus.json`). `phase_check` imports nothing of `phase/`,
`point_eval` or `material.model`, statically and transitively.

**Not examined:** F4's merged commits, `scripts/registry_builtin.py`'s table code, the full gate, CI.

## Rulings

1. **S2a-5 (exemption by path, count pinned): adopt, and change the code.** The mechanism is right: the guard keeps
   registered policies on v1, and these tests register none. Extend it to a per-file table (F-1).
2. **S1-6 (Richardson, absolute 1e-12 for analytic zeros): adopt.** At π = 1 the IFT's dT/dn at an intensive spec
   is (∂F/∂n − ∂t/∂n)/F_T, zero only to the solve's residual, so an exact +0.0 cannot be required. The bound is
   two-sided (a non-zero IFT entry where the difference is noise fails it), and the π = 2 exact zeros are pinned
   bitwise elsewhere (`test_dt_dh_is_exactly_plus_zero_at_two_phases`).
3. **S2b-3 (a `cast` into `PhaseSignature`): change (needs a decision).** At runtime the core treats the value as
   opaque, but the written events leave the schema (F-3). I would widen `AttemptSignature`'s value to `str`
   (`PhaseSignature` stays as it is; no released byte moves) and give `solve-event.schema.json` the v3 item form in
   SL-17, registering a served-digest move if one occurs (I8). ADR 0064 D3 clause: "The K03 core receives a v3
   signature as `(coordinate:subject, rendering)` pairs; `solve-event.schema.json`'s signature item admits that form
   besides the legacy regime enum." The other way, keeping the v3 trace out of v2 bundles, loses the attempt record
   that S-3 judges.
4. **S2b-6 (the mutation removes the whole reopen): adopt, with F-4's unit test.** With one PS point at C = 1 the
   reopen is the falsifiable toy claim. Adjacency itself is a pure function and is pinned by the unit test, so no
   second point or C > 1 is needed.
5. **S3-4 (the spec row in `phase_check`): adopt, and amend ADR 0064 D7.** D7 has the independent check re-check
   "equilibrium residuals", and D1's residuals include the spec row. D-S6 (2) re-evaluates through the solver's own
   path (`material.model` to `phase.fixed_set`), so it is not independent. Tolerance: τ_E on Ḣ, τ_E/T on Ṡ (T the
   point's converged T). For FB-04 both give a β resolution of about 4.4e-9 (τ_E = 0.0181 W against ṅ Δh_fg ≈
   4.1e6 W per unit β), consistent with D-S6 (4). SL-17 must form the target flow from the run's state, not through
   `material.point_eval.spec_target`. Clause for D7: "At a PH or PS point the independent check also re-evaluates
   D1's spec residual on the fresh composition, t − Σ_p n_p x_p(T, P) − Σ_c n_c Δ_c with x = h or s, within the
   caller's tolerance: τ_E of the point's unit (ADR 0063 D6) for Ḣ, τ_E/T at the point's T for Ṡ. Without a stated
   tolerance the row is `unsupported`."

F5's slice part ready for the milestone: yes after must-fixes (F-1, F-2; F-3 before SL-17 writes a bundle).
