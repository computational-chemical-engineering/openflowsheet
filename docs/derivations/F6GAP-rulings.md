# F6GAP rulings: GAP-1 (β/P on a delegating pure-fluid method), GAP-2 (PS at an exactly-zero amount), and the second trial's frozen record

**Authority and scope.** Design lane (`specifier`), brief `docs/briefs/LINE07-F6GAP-S.md` (main), 2026-12-20, branch
`wp/F6GAP` from `9d606055` (wp/F6WO6's head). It rules the two `std.*` capability gaps the F6-WO6 trial found
(`docs/reviews/F6WO6-review.md`, "Rulings on the five batched questions" item 1) and freezes the record the second
capability-contract trial (card `ofs-line07-cap-pilot-2` A) starts from. Authorities read, none edited here: ADR 0065
D6, D17 and Amendment 10; ADR 0064 Amendment 6 item 5 and Amendment 7; ADR 0062 D2 and D4; ADR 0081 D1.1; W3 rulings
§17 and §21 (`docs/derivations/W3-round1-rulings.md`); `docs/derivations/F6WO6-S1-ruling.md`; S11.A78
(`docs/derivations/S11-units-design.md`); ruling LINE07-F5-WO2b1-R4 and DECISION F5-WO2b-3a-2; the X08 review's F-9.
GAP-1 amends Accepted ADR text (section 8: a card). GAP-2 amends no ADR. Everything is written against behaviour,
functions and equations; line numbers are not used because `material/model.py` and `phase/multiphase.py` are being
restructured on `wp/CH07`.

Machine-readable values: `docs/derivations/scripts/f6gap_reference.json`, written by
`docs/derivations/scripts/f6gap_reference.py` from committed inputs only (S05's 50-digit IAPWS-95 reference, S07's
CoolProp-library values, `f6wo6_corpus.json`, `benchmarks/f6/equivalence.json`); `--check` byte-compares; it refuses to
emit when any of its 38 claims fails. Probe (diagnostics, not gate evidence): `docs/derivations/scripts/f6gap_probe.py`.

| # | Ruling (one line) |
| --- | --- |
| GAP-1 | On a delegating method with one component that answers `Tsat`, a {β, P} point is the saturated pair: T = Tsat(P), n_V = β n, n_L = n − β n, both phase families in the signature at every β ∈ [0, 1] (the empty one at amount +0.0, evaluated at the whole amount); its rows are exact closed forms, its edges are certified by a saturation row |ln φ_other − ln φ_bulk| ≤ τ_tm; mixtures keep `state_point_spec:beta/P` |
| GAP-2 | A component at exactly zero amount (`== 0.0` after signed-zero normalisation; never a threshold) takes no part in a delegated PS point: the delegate answers `s` with the present components' n-derivatives, the absent component's columns are +0.0 by the face's existing retry, its phase amounts are +0.0; the typed refusal stays only for a delegate that cannot answer |
| Trial | Frozen ids: the 9 compared cases of `f6wo6_corpus.json` (sha256 7dd98273…); GAP-1 moves TH-C1, TH-C2; GAP-2 moves GP-M1, GP-M2's std leg; GAP-3 (TH-R1) and GAP-4 (GP-M2) are reported apart; E-F6-5 over 9 and E-F6-6 over 4 (+5 Wilson refused) re-run unchanged |

## 1. Facts (probe at 9d606055, 2026-12-20 11:15 to 11:22 UTC)

Command (from the worktree, serial): `LINE07_CORES=1 LINE07_EXPECT=1800 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
MKL_NUM_THREADS=1 PATH=<main>/.venv/bin:$PATH PYTHONPATH=src .claude/skills/line07/run.sh f6gap-probe2 python
docs/derivations/scripts/f6gap_probe.py` (logs `~/.cache/line07/f6gap-probe1.log`, `-probe2.log`, `-probe3.log`; probe2 extends
probe1 and its probe1 lines reproduce bitwise; probe3, the committed file after formatting, is byte-identical to probe2). "rel" is |a − b|/|b|.

| # | What | Number |
| --- | --- | --- |
| P1 | `composed.iapws95-v1`'s own `Tsat`(P) and dTsat/dP (`evaluate_state(..., ("Tsat",))`) against S05 (50 digits) | 101325 Pa: 373.12429584768313 K, rel 1.5e-16, slope rel 6.5e-15; 1e6 Pa: rel 5.0e-16, slope 3.9e-15; P = 932203.5636282015 Pa (nearest double to p_σ(450 K)): 450.0 exactly, slope rel 3.8e-15 |
| P2 | Both phases at (Tsat, P), whole amount 1 mol, native convention | 450 K: h_L 13496.346729298852, h_V 49981.75374180041 J/mol (S05: rel 1.3e-15, 3.0e-16); latent 36485.40701250156 (S05 36485.40701250152, rel 1.1e-15) |
| P3 | |ln φ_V − ln φ_L| at the method's Tsat | ≤ 4.8e-14 at every probed state (water 1e4, 101325, 1e6, 932203.56 Pa; R134a 2e5, 327353, 1e6 Pa) |
| P4 | `composed.coolprop-heos-v1` (component R134a) `Tsat`(327353 Pa) against S07 (CoolProp library) | 276.2685576984574 K, rel 2.1e-16 |
| P5 | Tsat outside its domain | IAPWS-95 at 500, 22050000, 22064000 (= P_c), 2.3e7 Pa: refused `no_saturation: Tsat at <P> Pa outside [611.6547710078928, 22038405.726924013] Pa`; CoolProp R134a 4.2e6 Pa: `... outside [962.7481429511513, 4053023.446630308] Pa` |
| P6 | Central differences of Tsat(P), relative step r | r 1e-5: rel ≤ 4.7e-10 (worst of 7 states); 1e-4: ≤ 2.6e-9 (truncation); 1e-6: ≤ 4.9e-9; 1e-7: ≤ 7.0e-8 (roundoff) |
| P7 | P column of the lever point's enthalpy flow, analytic n[(1−β)(h_L,T τ' + h_L,P) + β(h_V,T τ' + h_V,P)] against central differences of re-evaluated points, β ∈ {0, 0.25, 1} | r 1e-5: worst 4.5e-9 over 9 cases (water 101325, 1e4 Pa; R134a 2e5 Pa); r 1e-4: ≤ 2.9e-9; r 1e-6: ≤ 8.1e-8 |
| P8 | Today: `{beta, P}` on a delegating method | refused at registration `construct_unavailable(state_point_spec:beta/P, design-lane)` (trial 1, TH-C1 and TH-C2; W3 rulings §21.1 on all four delegating methods) |
| P9 | `wilson-ig-v2` `s` at z (0.4, +0.0, 0.6), 380 K, 5e4 Pa, VAPOR | derivatives (T, P, n_CH3OH, n_H2O): `unsupported` `derivative_singular: ds/dn_C2H5OH at n_C2H5OH = 0`; (T, P, n_C2H5OH): the same; (T, P): `ok` |
| P10 | PS today at z (0.4, +0.0, 0.6) | refused `construct_unavailable(flash:PS:zero_amount, design-lane)` at 380 K/5e4, 360 K/9e4, 357 K/9e4 Pa |
| P11 | Proxy: PS at z (0.4, 1e-300, 0.6) with S = the zero state's TP entropy | T rel to the TP state's T: 1.5e-16 (380 K vapour), 1.6e-16 (360 K vapour), 1.6e-16 (357 K two-phase); two-phase amounts against the TP flash's: worst 5.6e-17 and 1.9e-16 mol/s (357, 355 K) |
| P12 | Proxy rows at the trace state against central differences (C2H5OH held), relative step r | dT/d(n_CH3OH, n_H2O, S, P): r 1e-5 worst 9.9e-9 (dT/dS, two-phase); r 1e-6 worst 3.5e-7 (roundoff) |
| P13 | The absent component's T-row column at a trace amount (is unbounded as the amount falls) | 1e-12: −2.38e3, −2.21e3, −4.77e1; 1e-300: −5.42e4, −5.22e4, −6.40e2 (Z1, 360 K, 357 K) |
| P14 | The trial's isentropic outlets at the trace proxy | GP-M1 (370 K, 4e4 → 5e4 Pa): 387.41007090234444 K, VAPOR; GP-M2 (375 K, 1.5e5 → 9e4 Pa): 358.24284268480244 K, VAPOR + LIQUID (the state the legacy turbine refuses, S11.A81) |

## 2. GAP-1: the β/P point on a delegating pure-fluid method

### 2.1 Semantics (the Gibbs-degenerate case)

At C = 1 and π = 2 the phase rule leaves one degree of freedom: fixing P fixes T at the coexistence temperature
T_σ(P), the root of g_V(T, P) = g_L(T, P), and β only splits the amount. So at a {β, P} point of a pure fluid, at
every β ∈ [0, 1]:

    T = T_σ(P)                     (the method's own `Tsat`(P), the root of μ_V = μ_L)
    n_V = β · n,   n_L = n − n_V   (n = Σ_c n_c from +0.0 in component order; at C = 1, n = n_1)
    o_p = o_p(T_σ(P), P)           (each family's intensive outputs: h, s, v, ln φ, …)
    Ḣ = n_L h_L + n_V h_V  (+ Σ_c n_c Δ_c on the point's convention)

The phase set is the saturated pair at every β, edges included: at β = 0 the vapour is present with amount +0.0
(saturated vapour at T_σ), at β = 1 the liquid. This is the legacy SATURATED form's meaning (ADR 0051: a declared
two-phase point whose amounts the closure sets) and it is what makes the edge exact: Ḣ is linear in β at fixed P, so
∂Ḣ/∂β = n (h_V − h_L) on both sides, with no one-sided column, no incipient and no ADR 0065 D6 amendment (the empty
slot is active, so D6's product rule n_p o_p gives its β column (∂n_p/∂β) o_p). The alternative (the edge as the bulk
alone with an incipient) needs D6's inactive-slot rule amended (§17.4 item 2's `split_edge` reason) and is rejected.

**Where it applies.** A method that is not a `NativeProvider`, whose description lists exactly one component, and which
answers `Tsat` (the capability the C = 1 PH/PS saturation route already reads, `phase.fixed_set.lever_rule`). Among
built-in methods: `composed.iapws95-v1` and `composed.coolprop-heos-v1`, exactly. The decision is static (by the
method), never by the amounts: a mixture method fed one component keeps the registration refusal.

### 2.2 The equations and rows (implicit-function theorem on T − T_σ(P) = 0, n_V − β n = 0, n_L + n_V − n = 0)

Inputs in order (n_1, β, P); τ' = dT_σ/dP is the method's own `Tsat` P-derivative (IAPWS-95: Clausius-Clapeyron on the
converged phases). Rows, bitwise as written (each is one rounding or none):

| Output | ∂/∂n_c | ∂/∂β | ∂/∂P |
| --- | --- | --- | --- |
| T | +0.0 | +0.0 | τ' |
| n_V | β | n | +0.0 |
| n_L | 1.0 − β | 0.0 − n | +0.0 |
| o_p (intensive) | +0.0 | +0.0 | o_p,T τ' + o_p,P |
| Ḣ (mixture) | (1 − β) h_L + β h_V + Δ_c | n (h_V − h_L) | n [(1 − β)(h_L,T τ' + h_L,P) + β (h_V,T τ' + h_V,P)] |

These are `phase.fixed_set.solve_fixed_set`'s C = 1 two-phase reduction with the lever β given instead of solved: the
build adds PBETA to that reduction (amounts `(β·n, n − β·n)` assigned to (VAPOR, LIQUID) by family, not by list
position), and the material layer's two-phase evaluation of a delegating C = 1 point reads it. Two edge rules, for
PBETA points only (no PH or PS byte moves): **(E1)** a family whose amount is exactly +0.0 is evaluated at the point's
whole amount n (a pure fluid's molar outputs do not depend on its amount, and the providers refuse a dormant state);
**(E2)** that slot's extensive outputs (n_p o_p, its `amount_weighted` value) are +0.0
(signed zero normalised, ADR 0001 D1.5: 0.0 × h with h < 0 on a shifted convention would give −0.0).
*(Reading, A4 §12.2 and §12.3: on a PBETA point the o_p rows are formed from the table above with the amount term
omitted, since an intensive output of a one-component phase has an exactly zero amount derivative; E2 binds the values
the material layer serves, and `amount_weighted` at an empty slot is ADR 0065 D6's product, a zero whose sign is not
asserted.)*

The signature order is the C = 1 saturation route's for that method (the order a two-phase PH point there reports).
`flash()` serves the same point at the flash layer (it refuses PBETA on every non-native method today, `flash_spec:
beta/P`): one implementation, the flash layer and the material layer read it alike, route `"saturation"`.

### 2.3 Refusals and edges

| Input | Result | Why this class |
| --- | --- | --- |
| a method with ≥ 2 components (`composed.wilson-ig-v2`, `composed.pr-c1-v1`), or one without `Tsat` | at registration `construct_unavailable(state_point_spec:beta/P, design-lane)`, unchanged | static; C > 1 on a delegated `split` face is §17.4's `split_edge` problem, not this one |
| β not in [0, 1] (−0.001, 1.001, NaN, ±inf) | `StatePointRefusedError`, code `invalid_spec`, params `{point: <id>, quantity: "beta", value: <repr β>}`, raised before any provider call, where §17.4's value-dependent refusals are raised | β is pinned bitwise by its specification row (K03 §5.3 (e), `exact_columns`), so it is a document value, never an iterate: a typed refusal cannot abort a recoverable solve |
| β = −0.0 | normalised to +0.0: the β* = 0 edge, results bitwise those of +0.0 | ADR 0001 D1.5 |
| P outside the method's `Tsat` domain (IAPWS-95: below 611.6547710078928 Pa, above 22038405.726924013 Pa = p_σ(647.0 K), which is below P_c = 22064000 Pa; R134a above 4053023.446630308 Pa) | no served value: the point raises `DomainError` carrying the provider's message verbatim, `no_saturation: Tsat at <P!r> Pa outside [<lo>, <hi>] Pa` | P is an unknown that iterates visit: a state-level failure (line search, the attempt's verdict), never a capability refusal and never an extrapolated T_σ |
| n all exactly zero | dormant (ADR 0065 D6, sheet C4): not evaluated, labels +0.0 | unchanged |

### 2.4 The certificate

1. **The claim** (ADR 0081 D1.1 item 4: a slot has a positive total) carries the slots with positive amount: both at an
   interior β, the bulk alone at an edge. The empty slot is never written into a claim; the verifier re-creates it.
   *(A4 §12.4: the capture drops the empty slot on this route only.)*
2. **Spec row** (W3 rulings §17.7): β* n − Σ n_p over the claim's VAPOR-family phases; tolerance
   `KIND_TOLERANCE["molar_flow"]`. On these methods the counted family is VAPOR (today the row is `unsupported`, "no
   phase of the method names beta", for a method without a face).
3. **Saturation row** at β* ∈ {0, 1}, C = 1, on these methods (replacing the `split`-face `unsupported` reason for this
   route only; native `split` edges stay refused at the material layer): value tm* = ln φ_other(T, P) − ln φ_bulk(T, P)
   from the verifier's own `evaluate_phase` at the claim's (T, P) and the point's amounts, other = VAPOR at β* = 0 and
   LIQUID at β* = 1; passes iff |tm*| ≤ τ_tm = 1e-8 (two-sided: the empty family is no stability trial here) and the
   other family's character reads as the incipient's (VAPOR as `vapour_like`, LIQUID as `liquid_like`). It is what
   fixes T at an edge, where the `equilibrium` row has one phase (S1-F1: a subcooled liquid also has β = 0).
4. Interior β: both phases claimed; the existing `equilibrium` row checks ln φ_V = ln φ_L; no saturation row (§17.7's
   `_edge` rule unchanged).

### 2.5 The registry and coverage consequence

W3 rulings §21 S3-b: a method provides `flash:PBETA` iff the material layer registers a βP point on its face (a test,
W3S3.A4). GAP-1 makes that true for the two methods, so they provide the token, the separator's admission passes on
them, and its two coverage rows `(std.component_separator, composed.iapws95-v1)` and `(…, composed.coolprop-heos-v1)`
leave `limitation` (`capability_missing(..., flash:PBETA)`, `benchmarks/f6/coverage-matrix.json`). The separator's
D16 case is edges only (β 1 on O1, 0 on O2), which this ruling serves at C = 1. Registered move: each row whose case
runs VERIFIED becomes `built` with its `coverage-limitations.yaml` entry removed in the same commit; projected 0.7.0
counts 56 / 5 / 17 / 52 / 26 of 156 (from 54 / 5 / 19 / 52 / 26). `methods` table digest, `registry_sha256` and
`COMPILER_SHA256_PIN` move by construction (re-pinned with the reason, pre-1.0 policy). A row that does not VERIFY is a
STOP to the design lane (OQ-1), never kept as `limitation` silently (W3S3.A4 would then be false).

### 2.6 Amendment text (for the card, section 8)

**ADR 0064 Amendment 9 (Accepted 2026-12-20, card `ofs-line07-f6gap-am` A; text in ADR 0064): the βP point on a delegating pure-fluid method.** Amendment 6 item 5's table (W3
rulings §17.4 item 2) gains, above its last row, the row "a method that is not a `NativeProvider`, lists one component
and answers `Tsat` | β* ∈ {0, 1}: served | 0 < β* < 1: served", with the semantics, rows, edge rules E1 and E2, the
refusals and the certificate rows of `docs/derivations/F6GAP-rulings.md` §2.1 to §2.4; its last row reads "`beta_phase`
None and not that route, or the provider neither a `NativeProvider` nor that route". Amendment 6 item 5's adopted
§17.7 rows gain §2.4 items 2 and 3 for that route. Errata in the same commit as the matrix move: ADR 0062 D2's "Today
`flash:PBETA` is provided by `cubic.pr-v1`" names the methods that then provide it; ADR 0065's errata line "0.7.0
counts 54 / 5 / 19 / 52 / 26 of 156" reads the counts the move measures. *Alternatives rejected:* the edge as bulk plus
incipient (amends ADR 0065 D6 and Q5.R7 for an inactive family's column; §17.4's measured 13.5 % and 53.6 % column
errors are exactly what it would have to avoid); T-specified condensers in the equivalence map (reads the legacy
run's solution, forbidden by Amendment 10 (1)); deferring (TH-C1, TH-C2 stay refused, the canonical Rankine
specification stays unserved on the two methods `thermal.heater` serves it on). *Affected:* E-F6-5, -6 (TH-C1, TH-C2),
X10G's 0.7.0 counts, W3S1.A10's third clause, W3S3.A4. *Migration:* no released number; the moved pins of §2.7 G1.12.

### 2.7 Assertions (cite as F6GAP.G1.n; states and expectations in `f6gap_reference.json` `gap1`)

Registered states, each for a reason: **W-101325** (S05 Tsat; β 0, 0.25, 1: both edges and the interior),
**W-1.0e6** (S05; τ' 6.4× smaller), **W-450** (P the double nearest p_σ(450 K), shift 1.6e-15 K, generator claim; S05's
h' and h'' close Ḣ and its β column), **R-327353** (the second method; S07's CoolProp value), and the trial's
**TH-C1/C** (water 1e4 Pa, β 0), **TH-C2/C** (R134a 1e6 Pa, β 0), **TH-C2/E** (R134a 2e5 Pa, β 1). n = 1 mol/s unless
stated; G1.3 also uses n = 2.5 so that β n is not n.

| n | Assertion | Expected; tolerance and why | Falsifier |
| --- | --- | --- | --- |
| 1 | registration of `{beta, P}` | admitted on `composed.iapws95-v1`, `composed.coolprop-heos-v1`, `cubic.pr-v1`; on `composed.wilson-ig-v2` and `composed.pr-c1-v1` exactly `construct_unavailable(state_point_spec:beta/P, design-lane)` | admitting every `ComposedProvider`, or by amounts |
| 2 | T and τ' at W-101325, W-1.0e6, W-450, R-327353, every listed β (flash layer, route `saturation`) | T bitwise the method's own `Tsat`(P) and within 1e-12 rel of the reference; τ' within 1e-12 rel of S05's dT_dP (W states). Measured 1.5e-16 to 5.0e-16 and ≤ 6.5e-15 (P1, P4): margin > 1e3; a wrong family, unit or bracket is off by kelvins | today: refused `flash_spec:beta/P` |
| 3 | signature and amounts | the saturated pair at every β (edges included), order as the method's C = 1 PH two-phase route; n_V = β·n, n_L = n − β·n bitwise; at β 0: n_V +0.0 (copysign +1), n_L = n; at β 1 mirrored; n = 2.5, β 0.25: (0.625, 1.875) | a bulk-only edge, a lever on list position |
| 4 | values at W-450 | per-phase h (the empty slot's too, read `raw`) within 1e-12 rel of S05's h_L, h_V; Ḣ/n within 1e-12 rel of `enthalpy_flow_per_mol` at β 0, 0.25, 1; the empty slot's amount bitwise +0.0 and its `amount_weighted("h")` a zero whose sign is not asserted (amended A4 §12.3, F6GAP.A4.4). Measured 1.3e-15, 3.0e-16 (P2) | E1 missing (a dormant refusal) |
| 5 | rows of §2.2's table | every entry of T, n_V, n_L and each o_p's n and β columns bitwise as written; T's P column bitwise τ'. o_p is every item of h, s, v, Z, cp the method serves, both families, at G1.2's states and listed β, n 1 and 2.5; its rows are formed from the table (amended A4 §12.2, F6GAP.A4.1) | a β-dependent T, a lever with dT/dβ ≠ 0; the generic quotient rule (one ulp of o_p over n_p, A4 §12.1 fact 1) |
| 6 | **the edge column**: ∂Ḣ/∂β at W-450, β 0, 0.25, 1 | within 1e-12 rel of `beta_column_per_mol` (36485.40701250152…, the same at all three β: linear); the empty slot's `amount_weighted("h")` β column (∂n_inc/∂β) h_inc, +n h_V at β 0 and −n h_L at β 1, within 1e-12 rel, judged through its two factors (amended A4 §12.3, F6GAP.A4.4). Floor: one subtraction of P2's values (1.1e-15) | the empty slot inactive (D6's +0.0 derivative): −h_L at β 0 (rel 1.37), h_V at β 1 (rel 0.37); generator claim |
| 7 | P columns of Ḣ and each o_p (h, s, v, Z, cp, both families) at W-101325 (β 0, 0.25, 1), TH-C1/C (β 0), TH-C2/E (β 1): 55 (output, case) pairs, none dropped *(amended A5 §13.3, F6GAP.A5.1 to A5.3)* | against the fourth-order central difference D4 = (8 (o_1 − o_−1) − (o_2 − o_−2)) / (12 r P), o_j the output of the point re-opened at P_j = P (1 + j r), j ∈ {−2, −1, 1, 2}, r = 2e-3: worst ≤ 1e-6 rel, quoted; a worst above 1e-8 is reported first. Floor 4.68e-9 (cp_L, TH-C1/C, where it is the reference's own error: the column is within 8.9e-12 of S05's 50-digit derivative), every other pair ≤ 1.54e-10 (A5 facts 3 and 5): margin 2e2. *(Before A5: second-order differences at P(1 ± 1e-5) with P7's floor, which was measured on Ḣ alone; cp_L at TH-C1/C missed at 1.21e-6, all of it the served values' deviations from the exact ones over a stencil signal of 1.5e-6 J/(mol K), A5 §13.2)* | mutation: o_T τ' omitted (o_P at constant T; Ḣ's from both families' h_P) must miss D4 by > 1e-2 rel. Measured min 3.66e-2 (Z_L, TH-C2/E), Ḣ's ≥ 0.999 (A5 fact 5) |
| 8 | material layer = flash layer | the XP point the compile registers (spec (("beta", "dimensionless"), ("P", "pressure"))) on both methods, opened at G1.2's states: T, amounts, per-phase h and their rows bitwise G1.2 to G1.6's | two implementations |
| 9 | refusals (§2.3) | β ∈ {−0.001, 1.001, NaN, +inf} at W-101325: `invalid_spec` with the three params, no provider call; P ∈ {500, 22050000, 22064000, 2.3e7} on IAPWS-95, β 0.5: no served value, `DomainError` containing exactly `no_saturation: Tsat at <P!r> Pa outside [611.6547710078928, 22038405.726924013] Pa`; R134a 4.2e6 Pa likewise with `[962.7481429511513, 4053023.446630308]`; β −0.0: results bitwise β +0.0's; n (+0.0): dormant | an extrapolated T_σ above p_σ(647 K); a clipped β |
| 10 | certificate (§2.4) at every edge state (W and R, TH-C1/C, TH-C2/C, TH-C2/E) | the claim has one slot and binds; spec row passes, value 0.0; saturation row passes, \|value\| ≤ 1e-8, quoted (measured ≤ 4.8e-14, P3: margin 2e5); at W-450 and R-327353 the claim's T moved by ±1e-5 K fails the saturation row (expected \|value\| 2.17e-7 and 3.15e-7, ≥ 21 τ_tm, generator claims; resolution τ_tm over the slope, 4.6e-7 and 3.2e-7 K); no row `unsupported`; at β 0.25 both slots claimed, `equilibrium` passes, no saturation row | today's `unsupported` reasons; a subcooled claim passing |
| 11 | registry and matrix (§2.5) | `registry_builtin --check` clean after `--write`; `flash:PBETA` provided by exactly `cubic.pr-v1`, `composed.iapws95-v1`, `composed.coolprop-heos-v1` (W3S3.A4 updated, not removed); `coverage_matrix --write`: only the two separator rows move, each to `built` with a VERIFIED case; the other 154 rows byte-equal; counts 56 / 5 / 17 / 52 / 26 if both VERIFY (OQ-1) | a third row moving; a kept stale limitation entry (C7) |
| 12 | nothing else moves | the C = 1 PH and PS saturation routes on both methods bitwise (`tests/f5/test_delegated_route.py` PINS); `tests/f5`, `tests/f6`, `tests/w3`, `tests/x09`, `tests/x08` no changed outcome except the pins of the old refusal, which move to this ruling's expectation: W3S1.A10's third clause (`tests/f6/probe_units.material()` is `composed.iapws95-v1`: now admitted; the mixture refusal is asserted on `composed.wilson-ig-v2`), `tests/f6/test_specifications.py`'s β line on that material, and any test the build finds asserting `state_point_spec:beta/P` on the two methods (listed in the commit); F0 PASS; surface suites | a moved PH/PS digit |

### 2.8 Dependencies (flagged, not resolved here)

GAP-1's build touches `material/model.py` (registration, the two-phase evaluation of a delegating C = 1 point, E1, E2:
a CH07 module, MM's) and `verify/phase_check.py`, `verify/v2_certificate.py` (§2.4: CH07 VC's, restructured on
`wp/CH07`), besides `phase/fixed_set.py`, `phase/flash.py`, the registry's `methods` table and the coverage matrix (not
CH07 modules). It cannot start before CH07's VC and MM are merged into `main`; the card `ofs-line07-cap-pilot-2` already
orders the trial after CH07's MM merge.

## 3. GAP-2: a component at exactly zero amount in a delegated PS point

### 3.1 Semantics

At a PS point the spec row is S(T, n_p) − S_target = 0. For a component c with n_c = 0, ∂S/∂n_c = s̄_c − R ln x_c is
unbounded (P13: −2.4e3 at 1e-12, −5.4e4 at 1e-300), so no finite column is the derivative there, and the refusal of
DECISION F5-WO2b-3a-2 was correct for the column. It is not correct for the point: the column multiplies a Newton
update that the balances force to exactly zero (the X08 review's F-9, already the rule for h and ln φ on the delegated
face, ruling R4). So **a component at exactly zero amount takes no part in the point**: the point is the PS point of the
present components; every column of the absent component is +0.0 (structurally absent, not the derivative); its amount
in every phase is +0.0. The point's values are the limit of a trace amount (P11: the PS temperature at 1e-300 with the
zero state's entropy equals the TP state's T to 1.6e-16).

**Exactness.** Absent iff `n_c == 0.0` after signed-zero normalisation (ADR 0001 D1.5; −0.0 is +0.0), the same
predicate as ADR 0062 D4's dormancy and the delegated face's existing retry. Never a threshold: a positive amount,
however small, takes part (1e-300 and 1e-12 are normal doubles and stay so divided by n ≈ 1, generator claims, so a
trace never underflows to an absent component).

### 3.2 Where the change is

1. **The delegate** (`thermo/wilson_ig_v2.py`): `s` with n-derivatives is answered when every requested n-derivative is
   of a component with nonzero amount (the provider's own formula R (a_j − ln x_j − ln(P/P₀) − s/R)/n_tot holds at
   x_c = 0 for j ≠ c: the Gibbs-Duhem sum's c term vanishes); a request naming the n-derivative of a zero-amount
   component is refused exactly as today, `derivative_singular: ds/dn_<c> at n_<c> = 0`. This amends **S11.A78**
   ("any n-derivative of s at a zero mole fraction is refused") to "the n-derivative of s with respect to a component
   at zero amount is refused; T, P and the present components' n-derivatives are answered". Every answer given today
   is unchanged (it is only a previously refused request that is now answered). Computing ds/dn outside the delegate
   stays rejected (R4: one function).
2. **The delegated face** (`methods/delegated_face.py`): no logic change. Its existing `derivative_singular` retry
   (omit the zero components' n-derivatives, fill those columns +0.0) now succeeds for `s` as it does for h and ln φ;
   the R4 split (s's n-columns NaN) remains for a delegate that still refuses; docstring updated.
3. **The flash** (`phase/flash.py`, `delegated_flash`): the pre-flash refusal on any zero amount is removed. A PS point
   is refused `construct_unavailable(flash:PS:zero_amount, design-lane)` (same code) iff the face's `s` answer at the
   point carries a non-finite entry in the column of a present component, or any implicit row is non-finite: no NaN
   row ever leaves the flash.
4. **Not needed:** `phase/multiphase.py`. The face's PS path consumes +0.0 columns exactly as its PH path does, which
   flashes with finite rows at a zero amount today (R4's PH test). If the build finds a PS-specific branch there that
   must change, it is a STOP and the build waits for CH07's merge (`multiphase.py` is restructured on `wp/CH07`).
   `material/model.py` raises no PS zero-amount refusal of its own (trial 1's string is `flash.py`'s).

### 3.3 What the certificate reports

Nothing new. The existing rows already exclude an absent component (`phase_check`: "an absent component enters no trial
phase and no logarithm"); `amounts`, `balance`, `equilibrium` (ln x_i only where x_i > 0), `stability` and the PS spec
row (S at the claim against x's target, the provider's `s` values, answered at a zero amount today, P9) read as at any
delegated PS point. No new reason string, no new row.

### 3.4 Assertions (cite as F6GAP.G2.n; `f6gap_reference.json` `gap2`)

Method `composed.wilson-ig-v2` (components CH3OH, C2H5OH, H2O; molar masses 0.03204, 0.04607, 0.018015 kg/mol as
`tests/f5/test_delegated_route.py`), z (0.4, +0.0, 0.6) (GP-M1's and GP-M2's feed). States, each for a reason: **Z1**
380 K, 5e4 Pa (one-phase vapour round trip, GP-M1-like); **Z2** 357 K, 9e4 Pa (two-phase round trip, GP-M2's outlet is
two-phase); **GP-M1** and **GP-M2** (the trial's isentropic outlets); traces 1e-300 and 1e-12 (take part); −0.0;
full support (0.4, 0.2, 0.4) (control). S_target of a round trip: Σ over the TP flash's phases of n_p s_p plus Σ n_c
times the convention's entropy shift (as `_wilson_zero` forms it).

| n | Assertion | Expected; tolerance and why | Falsifier |
| --- | --- | --- | --- |
| 1 | delegate at Z1's state, VAPOR and LIQUID | `s` with (T, P, n_CH3OH, n_H2O): `ok`, both columns finite and within 1e-12 rel of the same request at the 1e-300 trace (regression cross-check; the c terms differ by ~1e-300); with n_C2H5OH: exactly today's `derivative_singular: ds/dn_C2H5OH at n_C2H5OH = 0` | today (P9) |
| 2 | S11.A78 restated | `tests/test_s11_wilson_v2.py`'s A78 test asserts the refusal for wrt = the zero component and answers for the present ones; the rest of the S11 wilson suite unchanged | — |
| 3 | PS values, Z1 and Z2 | served; T within 1e-12 rel of T0; signature equal to the TP flash's; phase amounts within 1e-12 mol/s of the TP flash's; every phase's C2H5OH amount +0.0 (copysign +1). Measured at the trace proxy 1.6e-16 rel and ≤ 1.9e-16 mol/s (P11): margin > 5e3 | today (P10); a dropped or −R ln x term moves S by O(R) and T by kelvins |
| 4 | exactness (amended A1, §9.1) | at +0.0: the C2H5OH column of T's row `== 0.0` (either sign, DECISION F6GAP-4, §9.1); at each trace t ∈ {1e-300, 1e-12}, with the +0.0 point's S_target: served as a three-component point with the +0.0 point's signature, T's C2H5OH column c(t) and S column s(t) finite and `!= 0.0`, and the **trace identity** c(1e-300)/s(1e-300) − c(1e-12)/s(1e-12) = R (ln 1e-300 − ln 1e-12) within 1e-10 rel, R = 8.31446261815324 J/(mol K) (the exact SI value N_A k, the provider's), `math.log` of the two literals: −5513.690212074977 (50 digits −5513.69021207497766631…); c, s and the difference quoted per state. Measured 9.0e-14 (Z1), 1.8e-13 (Z2): the O(t ln t) term of §9.1; roundoff floor ≤ 8.0e-15; margin > 5e2. T(+0.0) within 1e-12 rel of T(1e-300); −0.0: `repr` of the result bitwise +0.0's | any threshold ≥ 1e-300 (a zero c at a trace: the difference reads 0, +253 or +444); a dropped or mis-signed −R ln x term (0 or +5514); `log10` for ln (−2395); the flash's R wrong in its 5th digit (5.6e-5) |
| 5 | rows at Z1, Z2 (+0.0) | T's columns n_CH3OH, n_H2O, S, P and the phase-amount rows against second-order central differences of re-flashed PS points (C2H5OH held at +0.0, relative step 1e-5): worst ≤ 1e-6 rel, quoted; every row finite; Σ_p ∂n_p,c/∂n_c of a present c = 1 within 1e-12. Floor 9.9e-9 at the same step (P12; 3.5e-7 at 1e-6 is roundoff); G5's 1e-6 precedent | a present component's column dropped with the absent one's |
| 6 | the refusal kept | the stub delegate of `tests/f5/test_delegated_face.py` (refuses `derivative_singular` for every n-derivative at a zero amount): the PS point refused exactly `construct_unavailable(flash:PS:zero_amount, design-lane)`; no NaN row returned | silence as success |
| 7 | control (amended A1, §9.2) | full support PS point: `repr` digest bitwise unchanged; R4's PH test and `test_delegated_route.py`'s PINS unchanged; S11 GP suites unchanged; F0: the §3.2 item 1 edit moves exactly the 13 identity rows of §9.2 (M2 and M3: s11-gp/GP-C1, -C2, -C3, -M1, -M2; M6: `sample/provider/wilson-ig-v2/evaluate_phase`, `.../flash`; M9: `src/openflowsheet/thermo/wilson_ig_v2.py`), `corpus_identity.py --diff` judges them RE-PIN, they are re-pinned under ADR 0080 D4 by §9.2's commands, nothing else in F0 moves (M1, M4, M5, M7, M8: 0 moved), and after the re-pin `--check` passes M1 to M9 | a moved existing byte: an M4 or M5 row, an R0 byte other than the substituted identity string, an M6 input part, an M2 term other than `implementation`, an M9 file the change does not edit |
| 8 | certificate | a claim at Z1 (the PS point's own): VERIFIED rows as at a full-support point; the claim with 1e-6 mol/s C2H5OH added to the vapour (about 32× `KIND_TOLERANCE["molar_flow"]`, 3.1e-8 mol/s) fails `balance` | an absent component skipped by the checks |
| 9 | trial | in the end measurement GP-M1's std leg is VERIFIED and its converged S2 C2H5OH amount is bitwise +0.0 (recorded); GP-M2's std leg is not refused `flash:PS:zero_amount` | — |

### 3.5 Dependencies

Not a CH07 build: `thermo/wilson_ig_v2.py`, `methods/delegated_face.py` (docstring), `phase/flash.py`, the tests named
above. It needs no present-set logic of `phase/multiphase.py` (§3.2 item 4); the STOP there is the only path to a CH07
dependency. It touches `phase/` (in `COMPILER_MODULES`): `COMPILER_SHA256_PIN` moves by construction, re-pinned.
**(amended A1, §9.2)** It edits `thermo/wilson_ig_v2.py`, whose `implementation_sha256` hashes its own source (ADR 0060
D3, ADR 0080 D2.11). By construction, therefore, the built-in `registry_sha256` moves
(`tests/fixtures/registry/builtin-sha256.txt`, DECISION F6GAP-PIN-2; `registry/builtin/tables.sha256` and every table
byte unchanged), and so do F0's 13 identity rows of §9.2. They are re-pinned in one commit under ADR 0080 D4, after
§9.2's `f0_diff.py` change. The 0.7.0 release notes list wilson-ig-v2's moved fragment. No number moves.

## 4. The second trial's frozen record

### 4.1 Frozen ids and inputs

Frozen before start (`f6gap_reference.json` `trial`): the 9 compared cases of `f6wo6_corpus.json` (87 cases, 9
compared, 78 pending; sha256 7dd9827343acfde367188adf590cdcede7cb9dc58b24abf871cda55ad7ea8a8f), each with its
`document_sha256`: **S11-GP-C1, S11-GP-C2, S11-GP-C3, S11-GP-M1, S11-GP-M2, S11-TH-C1, S11-TH-C2, S11-TH-R1,
S11-TH-V1**. Trial 1's record: `benchmarks/f6/equivalence.json` sha256 421808633cf2928f8043eaf84446243921e8cb341c5f55ec897cc778f3a734e4.
Denominators unchanged: E-F6-5 over 9; E-F6-6 over 4 (TH-C1, TH-C2, TH-R1, TH-V1) with Wilson's 5 refusals counted
refused (F6WO6-S1.13). No case is added, removed or re-registered after the results.

### 4.2 Expected movement

| Case | Trial 1 (step 1; step 2) | Gap | Expected at the end |
| --- | --- | --- | --- |
| TH-C1 | std REFUSED `state_point_spec:beta/P`; both step-2 legs refused | GAP-1 | std leg not refused for it; VERIFIED; relation judged; equivalent predicted (both legs read the same delegate's T_σ and h at the condenser). Step 2: both legs VERIFIED, equivalent predicted |
| TH-C2 | the same | GAP-1 | the same |
| GP-M1 | std REFUSED `flash:PS:zero_amount`; step 2 native refused, ELEMENTAL refused P3 | GAP-2 | std VERIFIED, relation judged, equivalent predicted; step 2: native VERIFIED, ELEMENTAL still `anchor_unavailable` (counted refused; F6WO6-S1.13 unchanged) |
| GP-M2 | std REFUSED `flash:PS:zero_amount`; legacy `INITIALIZATION_FAILED` (S11.A81) | GAP-2, GAP-4 | std leg VERIFIED predicted (two-phase outlet, P14); case reported `legacy_refused` (Amendment 10 (7)) with both outcomes; in E-F6-5's 9, never equivalent |
| TH-R1 | REFUSED `initializer:cycle` on both steps | GAP-3 | unchanged unless GAP-3 is closed (reported apart, 4.3) |
| GP-C1, GP-C2, GP-C3, TH-V1 | equivalent (TH-V1 also step 2) | none | stay equivalent: a GAP build that breaks one is a defect of that build |

Predicted end counts if every prediction holds: E-F6-5 **7 of 9** (8 of 9 is the ceiling with GAP-3; GP-M2 cannot
count), E-F6-6 **3 of 4** (4 of 4 with GAP-3). A prediction that fails is reported with the case's failures, never a
reason to change a denominator. A gap counts as closed for a case when the std leg no longer carries that gap's refusal;
equivalence is measured, not implied.

### 4.3 GAP-3 and GAP-4, apart

- **GAP-3** (`construct_unavailable(initializer:cycle, F6-WO5)`, TH-R1): a build-lane harness fix (declare a tear on
  the recycle connection, seeded by the legacy route's tear-start rule from document data, never from the legacy run's
  solution). Not part of this trial; its count is reported on its own line. See finding F1.
- **GAP-4** (GP-M2's legacy refusal): `legacy_refused` since Amendment 10 (7), R-1125. Reported on its own line with
  both outcomes; it neither counts toward nor blocks `thermal` parity.

### 4.4 The end measurement and the acceptance record

At the candidate SHA: `scripts/f6_equivalence.py --write` (E-F6-5, E-F6-6 on the 9 frozen ids), then
`scripts/f6_parity.py --write` and `--check`. One acceptance record per criterion (G1, G2, E-F6-5, E-F6-6, GAP-3 line, GAP-4 line):
candidate SHA; case ids expected (4.2) and observed; exclusions with reasons (none expected); counts with their
denominators; verdict met / not met / insufficient evidence. Before measuring, `f6gap_reference.py --check` passes and
the 9 `document_sha256` values match the corpus at the candidate SHA (a changed document is a STOP).

## 5. Findings (outside the two rulings)

- **F1 (GAP-3 needs ADR text).** The review's ruling 1 asks for one Amendment 10 line, "the map also declares a tear
  where the legacy route tears". The Accepted Amendment 10 does not contain it, and F6WO6-S1 §2.1 says the map changes
  "models, parameters and specifications only": a declared tear is none of these. *Default:* GAP-3's harness fix waits
  for that line on its own one-line card when it is scheduled; it is not folded into the GAP-1 card.
- **F2 (reversal of a reviewed decision).** GAP-2 reverses the X08 review's "F5-WO2b-3a-2: adopt ... not a gap" for the
  point (the column reasoning stands) and amends S11.A78. Neither is ADR text; record it in `docs/decision-register.md`
  as a new entry citing §3.1.
- **F3 (GAP-1 and the native split edge).** This ruling serves the pure-fluid edge on delegating methods only. A native
  `split` face (the sheet method) keeps `state_point:PBETA:split_edge`: there the empty family is not a saturated
  partner of the bulk at C > 1 and D6's inactive-slot rule applies. Nothing here amends Q-S1-5.

## 6. Open questions (each with a default)

| Id | Question | Needs | Default |
| --- | --- | --- | --- |
| OQ-1 | Do the separator's D16 cases VERIFY on `composed.iapws95-v1` and `composed.coolprop-heos-v1` once admitted (§2.5)? | fact: `coverage_matrix --write` in GAP-1's build | each VERIFIED row moves to `built`; a row that does not is a STOP to the design lane with its outcome (card option B is the fallback) |
| OQ-2 | Can `invalid_spec` carry `{point, quantity, value}` without a catalogue edit? | fact: `msg_catalogue.py check` with the refusal raised | if the catalogue needs the args declared, add them: one registered catalogue move (sha, the two `message_entry` fixtures, `docs-site/messages`), precedent DECISION F6WO6-1 and -13 |
| OQ-3 | Should a mixture method fed one component (wilson with a pure feed) also serve β/P? | user preference (scope) | no: the route is chosen by the method, statically; revisit if a case needs it |
| OQ-4 | Does the compiled Newton keep a structurally zero amount bitwise +0.0 through GP-M1's run? | fact: G2.9 in the end measurement | yes (GP-C1, GP-C2 run VERIFIED with C2H5OH 0.0 on the same face today); a drift is a STOP, never a threshold |
| OQ-5 | E1 for PH/PS too (evaluate an empty family at the whole amount everywhere)? | user preference (low stakes) | no: PBETA only, so no PH/PS byte moves |

## 7. What this does not establish

- β/P on a mixture (delegated or native C > 1 split edges), on a native `split` face's edges, or on a mixture method at
  a one-component feed; the near-critical band between p_σ(T_σ,max) and P_c (refused, not served).
- That T_σ is right beyond the anchors: G1.2 compares the delegate with S05's 50-digit IAPWS-95 and S07's CoolProp
  library at four pressures; the rows are checked by closed forms and by central differences of the implementation's
  own re-opened points (numerical consistency, not validation).
- GAP-2's structural column is not a derivative (P13: the true one is unbounded); G2.5 checks the present columns
  only. Nothing is established for a delegate other than `wilson-ig-v2`, or for PS points at a zero amount on native
  faces (unchanged).
- The trial's predictions (4.2) are predictions: only the end measurement establishes equivalence; GAP-3 and GAP-4
  are not closed by this document. Agreement of `std.*` with the legacy units remains numerical consistency between two
  implementations, not empirical validation.

## 8. Cards

- **GAP-1 amends Accepted ADR text** (ADR 0064 Amendment 6 item 5's adopted table and §17.7 rows) and makes two
  Accepted sentences stale on the registered move (ADR 0062 D2's "Today `flash:PBETA` …"; ADR 0065's 0.7.0 counts):
  it needs the user's acceptance. Proposed id **`ofs-line07-f6gap-am`**.
- **GAP-2 amends no ADR** (S11.A78 is a design-lane assertion; F5-WO2b-3a-2 a build decision): no card; F2's register
  entry.
- **The trial record** amends nothing: no card (the trial's own card is signed).

Option texts for `ofs-line07-f6gap-am`:

A (recommended): Accept ADR 0064 Amendment 9 as `docs/derivations/F6GAP-rulings.md` section 2.6 states it: on a delegating property method with one component that answers Tsat (composed.iapws95-v1, composed.coolprop-heos-v1), a beta/P state point is the saturated pair at T = Tsat(P) for every beta in [0, 1], the empty phase kept at amount zero so that the edges beta = 0 and 1 are served with exact derivatives and certified by a saturation row; mixtures stay refused. Those two methods then provide flash:PBETA, and the component separator's two coverage rows on them move from limitation to built when their cases verify (0.7.0 counts 56 / 5 / 17 / 52 / 26 of 156), with ADR 0062 D2's and ADR 0065's count sentences corrected in the same commit.

B: Accept the same Amendment 9 for the state point and its certificate, but the two methods do not provide flash:PBETA: the separator rows stay limitation, the 0.7.0 counts stay 54 / 5 / 19 / 52 / 26, and W3 rulings section 21's rule "a method provides flash:PBETA iff the material layer serves beta/P on it" is narrowed to native methods.

C: Do not amend ADR 0064: beta/P stays refused on every delegating method in 0.7, TH-C1 and TH-C2 stay not equivalent, and the second capability-contract trial closes GAP-2 alone.

## 9. Amendment A1 (2026-12-21): STOPs S1 and S2

**Authority and scope.** Design lane (`specifier`), brief `docs/briefs/LINE07-F6GAP-S12.md` (main 172bbb09), on
`wp/F6GAP` at b1098dd2 (its `src/` is cc1f3a06's, the GAP-2 build). It rules STOP F6GAP-S1 and STOP F6GAP-S2
(`docs/F6GAP_DECISIONS.md`). It amends this document in place at G2.4, G2.7 and §3.5, each marked "amended A1"; those
rows were defects of this document, not of the build. It amends no ADR and needs no card (§9.5).

| STOP | Ruling (one line) |
| --- | --- |
| S1 | G2.4's "\|·\| > 1e2 (measured ≥ 6.4e2, P13)" misread P13 (6.4e2 is the 1e-300 minimum; P13's own Z2 value at 1e-12 is −47.7); replaced by a closed-form **trace identity**, c/s at 1e-300 minus c/s at 1e-12 = R ln(1e-300/1e-12) within 1e-10 rel, plus c, s finite and nonzero at each trace |
| S2 | Option (b): a registered F0 re-pin under ADR 0080 D4 of exactly 13 identity rows. M3's five rows are judged through what they cover (D4.1), by D4.4's substitution method, a build-lane change to `scripts/f0_diff.py` made first. Option (a) is rejected |

### 9.1 S1: G2.4's bound

**The defect.** G2.4 quoted "measured ≥ 6.4e2, P13" for both traces. P13 lists 1e-12: −2.38e3, −2.21e3, −4.77e1 and
1e-300: −5.42e4, −5.22e4, −6.40e2 (Z1, 360 K, 357 K = Z2). The 6.4e2 minimum holds at 1e-300 only, so the assertion
contradicted its own source at (Z2, 1e-12). The engineer measured −4.768e1 there and stopped instead of relaxing the
check, which was correct.

**Derivation of the replacement.** At a PS point with C2H5OH present at a trace t, the implicit-function theorem on the
point's rows gives T's columns c = ∂T/∂n_c = −(∂S/∂n_c)_{T,P,eq} / (∂S/∂T)_{P,n,eq} and s = ∂T/∂S =
1/(∂S/∂T)_{P,n,eq}. Here "eq" means that the phase amounts re-equilibrate (two-phase) or form the single phase. Hence

    c/s = −(∂S/∂n_c)_{T,P,eq}.

At fixed (T, P), Gibbs–Duhem in each phase gives (∂S/∂n_c)_{T,P,eq} = Σ_p θ_p s̄_{c,p} + Σ_p Σ_{i≠c} s̄_{i,p}
∂n_{i,p}/∂n_c, with θ_p = ∂n_{c,p}/∂n_c and Σ_p θ_p = 1. In both of the method's phases, s̄_{c,p} = −R ln x_{c,p} + a
term that stays finite as x_{c,p} → 0 (vapour: ideal gas; liquid: Wilson, where γ_c → γ_c^∞ and its T-derivative are
finite). Also x_{c,p} = k_p t + O(t²) with k_p > 0 independent of t, and θ_p and ∂n_{i,p}/∂n_c are finite and
independent of t to O(t). So (∂S/∂n_c)_{T,P,eq} = −R ln t + C(T, P) + O(t ln t). With S held at the +0.0 point's value,
the state moves between the two traces by O(t) in T (|c| t ≤ 2.4e-9 K at 1e-12). Therefore

    c(a)/s(a) − c(b)/s(b) = R ln(a/b) + O(b ln b),   a = 1e-300, b = 1e-12,

which is −5513.690212074977 in double, with R = 8.31446261815324 J/(mol K), the exact SI value N_A k and the
provider's own constant (`thermo/wilson_ig.py`). The 50-digit value is −5513.69021207497766631…, and the double
evaluation differs from it by 5.7e-17 rel. The identity uses no property data, only R and two literals. It fails for a
structural zero, for any threshold, for a dropped or mis-signed ln term, and for `log10`.

**Measured** (diagnostic probe at b1098dd2, not committed; the evidence is the amended G2.4 test):

| State | c(1e-300) | s(1e-300) | c(1e-12) | s(1e-12) | difference | rel to R ln(a/b) |
| --- | --- | --- | --- | --- | --- | --- |
| Z1 (380 K, 5e4 Pa, VAPOR) | −54243.51347775614 | 9.40653023642286 | −2378.8197835846327 | 9.40653023636429 | −5513.690212075472 | 9.0e-14 |
| Z2 (357 K, 9e4 Pa, VAPOR+LIQUID) | −640.3574295119026 | 0.10749266966436648 | −47.67614891369962 | 0.10749266966466116 | −5513.690212075977 | 1.8e-13 |

The floors come from the same probe. The roundoff floor alone is the identity between 1e-300 and 1e-200, at 1.2e-16
(Z1) and 8.0e-15 (Z2). The physical O(t ln t) term was measured on (c/s − R ln t) against its 1e-300 value, at t =
1e-12, 1e-9 and 1e-6: Z1 4.9e-10, 3.8e-7, 2.7e-4; Z2 9.9e-10, 8.5e-7, 7.2e-4. Divided by t ln t, those coefficients
are 18, 18.5 and 20 for Z1 and 36, 41 and 52 for Z2, which confirms the order. At 1e-12 that term is what the table's
rel shows. **Tolerance 1e-10 rel:** this is more than 5e2 above the worst measured value (1.8e-13) and more than 1e4
above the roundoff floor. It is 5.6e5 below an R wrong in its 5th digit (8.314 gives 5.6e-5) and far below the
falsifiers in G2.4's last column.

**Ruling.** G2.4 is amended in place as its row now reads. The node
`test_g2_4_a_trace_takes_part[Z2-357.0-90000.0-families1-1e-12]` and its siblings assert, per (state, trace), that c
and s are finite and `!= 0.0`, and, per state, the identity. They quote c, s, the difference and its rel. No other
G2 tolerance changes.

**Rejected readings.** The engineer's proposal ("> 1e2 at 1e-300 only; at 1e-12 finite and nonzero") catches every
threshold. It does not catch a trace column computed without its ln term: at Z1, 1e-300, that column would read about
−218 and pass. Its 1e2 also has no closed-form origin. The orchestrator's interim reading (each 1e-12 value rounds to
P13's 3 digits) is rejected because P13 is the implementation's own output (the probe at 9d606055): a regression
fixture, not an expectation. Three digits would also be a 5e-3 tolerance with no floor argument.

**DECISION F6GAP-4 stands.** The absent column of T's row reads −0.0, the implicit solve's negation of the face's +0.0
column, which is how R4's PH path reads it today. §3.1's "+0.0" names the face's columns. Normalising the row would add
a PS-only pass and make PS and PH differ. G2.4 asserts `== 0.0` (either sign) on the row. G2.3's phase amounts stay
+0.0 by copysign.

### 9.2 S2: the F0 moves of the ruled wilson edit

**Facts** (measured 2026-12-21 about 02:30 UTC at b1098dd2, serial, thread pins 1; logs
`~/.cache/line07/f6gap-s12-pin.log`, `~/.cache/line07/f6gap-s12-diff.log`; engineer's F0 log
`~/.cache/line07/tmp/f6gap-g2e/corpus-identity.log`):

1. `corpus_identity.py --check` (the engineer's run): `F0 FAIL: M1 50/50, M2 FAIL 5/61, M3 FAIL 5/61, M4 61/61, M5
   61/61, M6 FAIL 2/85, M7 52/52, M8 105/105, M9 FAIL 1/42`.
2. ADR 0077's static reach rules, `w5_identity.py predict --base ba10a9ae --files
   src/openflowsheet/thermo/wilson_ig_v2.py --against-log <1's log>`, gave `predict --against-log PASS: M2 5, M3 5, M6
   2, M9 1`. They also report `builtin-sha256.txt` moving and `registry/builtin/tables.sha256` unchanged.
3. The identity pin (ADR 0077 D4, R2), `w5_identity.py pin --base ba10a9ae -- scripts/corpus_identity.py --check`:
   `pin PASS: base ba10a9ae95d7, |E| 1, pinned 1 (13 read(s) from 4 caller(s)), unpinned 0, vacuous 0, foreign 0;
   command exit 0`, with the inner line `F0 PASS: M1 50/50, M2 61/61, M3 61/61, M4 61/61, M5 61/61, M6 85/85, M7 52/52,
   M8 105/105, M9 42/42`. With `wilson_ig_v2.py`'s bytes served from the base at its identity sites, the head's code
   reproduces every registered F0 byte. On the 61 runs and the 85-key sample the edit moves identity and nothing else.
4. ADR 0080's re-pin rule, `corpus_identity.py --diff --base ba10a9ae`: `F0 DIFF STOP: 13 moved (M1 0/50, M2 5/61,
   M3 5/61, M4 0/61, M5 0/61, M6 2/131, M7 0/52, M8 0/105, M9 1/42)`, and a second run in a fresh process reproduced
   every moved run.
   - M2 ×5 RE-PIN. The moved term is `implementation` only (`wilson-ig-v2-fff6d9ebaea2` → `wilson-ig-v2-5d3b7b9d70d8`),
     explained by the edited `wilson_ig_v2.py`; `constants_sha256` is unmoved.
   - M6 ×2 RE-PIN. The moved member is `implementation_sha256` only, and the substituted keys equal the registered
     63ebec8c… and a5e3f2d1….
   - M9 ×1 RE-PIN (the file is edited).
   - M3 ×5 STOP, for the sole reason "kept exact: D2.7 R0 structural projection (OQ-3)".
5. Why M3 moves. `run/identity.py` `r0_projection` takes the structural report whole (`graph/report.py` `r0_of`), and
   that report's first members are `model_version` and `constants_sha256` (`StructuralReport.as_document`). M3 is
   therefore a function of M2's identity terms. `registry_sha256` is not in R0: `registry-snapshot.json` is
   `R0_EXCLUDED`, and the 56 runs on other providers kept their M3 while `registry_sha256` moved.
   *Amended A2:* the structural report is not the only place. The execution plan, which R0 keeps whole, holds the
   `model_version` at three more pointers and its label at the start of every `plan_id` (§10.1 facts 2 to 6).

**The contradiction the brief names** was this document's. §3.2 item 1 requires editing a file that
`implementation_sha256` hashes (ADR 0060 D3), yet G2.7 asked "F0 PASS" and §3.5 named only `COMPILER_SHA256_PIN`. Both
are amended in place.

**Ruling: option (b).**

1. **The move is a registered F0 re-pin under ADR 0080 D4.** The pre-1.0 policy card relaxes F0 M2 and M9: a moved
   value "is re-pinned in the same commit with a reason". D2.11 requires provenance to be computed from bytes and a move
   to be reported. D3.3 replaces ADR 0065 D17's byte freeze for M9: "A legacy edit is allowed under D4, with its
   reason". D17's freeze exists to protect the legacy legs' results for E-F6-5. Fact 3 proves those results bitwise on
   every legacy corpus run (all five s11-gp cases), and B3 re-measures them at the end. DECISION LINE07-W3-R1-3b-mv does
   not apply: F0 sees this provider, so the move is registered rather than waived.
2. **M3, by this ruling (ADR 0080 D1: a kept-exact change is a STOP to the design lane).** D2.7 keeps the R0
   *structural* projection exact ("plan, event kinds and outcomes, solver counters, state ids"). The two identity
   strings R0 carries are D2.11 provenance, M2's own terms. D4.1: "A moved hash is judged only through what it covers."
   An M3 row is therefore judged the way D4.4 judges an M6 key: put the run's registered identity strings back, and the
   projection must then hash bitwise to the registered `artifact_r0_sha256`. Structural content stays kept exact, no
   tolerance touches a hash, and no other member is substituted.
   This is a reading of ADR 0080, not an amendment, for three reasons. The user's policy text names M5 to M8 kept exact
   and does not name M3. ADR 0080 already judges M6, which the user did name, by the same substitution. Under the
   literal reading, every edit of a provider with corpus runs (iapws95, pr-c1, coolprop, syn001, wilson) would be an
   unexplainable STOP, and D2.11 and D3.3 could never apply. ADR 0080's text should still say it (finding F4).
3. **The tool (build lane; one isolated commit before the re-pin, `F6GAP: f0_diff judges M3 through what it covers
   (rulings A1)`).** `scripts/f0_diff.py` gains a `judge_m3` step for each moved M3 row of run k:
   (i) `corpus_identity.py` keeps run k's measured R0 projection (floats-free), built from the same `documents`
   `run_measures` reads, and `r0_sha256` of it must equal the row's `new`; otherwise STOP "R0 projection does not
   reproduce the measured hash";
   (ii) run k's M2 row must have moved and carry no `stop` or `investigate` flag; otherwise the row keeps its STOP;
   (iii) every JSON string *value* (at any depth; keys untouched) equal as a whole to k's measured `model_version` is
   replaced by k's registered one, and likewise for `constants_sha256` if it moved. A substring or prefix match is never
   replaced, with one exception (*amended A2*, §10.2 item 2): under a key named `plan_id`, a value that starts with k's
   measured label (`split_model_version(·)[0]`) followed by `-` gets the registered label followed by `-` in that place;
   (iv) the row is explained iff `r0_sha256` of the substituted projection equals the registered `artifact_r0_sha256`.
   The `explanation` records `substituted` (JSON pointers) and `substituted_r0_sha256`. Otherwise it keeps "kept exact:
   D2.7 …" with the substituted hash recorded.
   M3 stays in `KEPT_EXACT`. An M3 move with an unmoved M2 row stays a STOP. The docstrings of `f0_diff.py` and the M3
   line of `corpus_identity.py` say this. Tests (cite as F6GAP.A1.T1 to T6; *amended A2*: A2 adds T7 to T9 and the
   acceptance F6GAP.A2.C, §10.3), in `tests/test_f0_diff.py`:
   - T1: an identity-only difference with M2 explained gives the row explained and verdict RE-PIN.
   - T2: identity plus one structural member (an event kind) gives STOP.
   - T3: run k's M2 stop-flagged (implementation moved, no feeding file edited) gives STOP.
   - T4: run k's `constants_sha256` moved (investigate) leaves M3 unexplained, and the verdict is not RE-PIN.
   - T5: M3 moved with M2 unmoved gives STOP.
   - T6: `model_version` occurring only inside a longer string gives STOP.
   Every existing `tests/test_f0_diff*.py` test passes unchanged, except one that asserts an identity-only M3 move is a
   STOP; any such test is listed in the commit.
4. **The re-pin (one commit, at a clean parent P that holds item 3 and the S1 test change).** From the worktree, with
   `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PATH=<main>/.venv/bin:$PATH PYTHONPATH=src`, through
   `run.sh` (`LINE07_CORES=1`), logs in L = `~/.cache/line07/f6gap-repin`:
   - (a) `python scripts/w5_identity.py pin --base ba10a9ae --json L/pin.json -- scripts/corpus_identity.py --check
     --log L/pin-f0.log`. Must read `pin PASS: … |E| 1, pinned 1 …, unpinned 0, vacuous 0, foreign 0; command exit 0`,
     with the inner line `F0 PASS: M1 50/50, M2 61/61, M3 61/61, M4 61/61, M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9
     42/42`.
   - (b) `python scripts/corpus_identity.py --check --log L/f0.log` (must FAIL with exactly fact 1's line), then
     `python scripts/w5_identity.py predict --base ba10a9ae --files src/openflowsheet/thermo/wilson_ig_v2.py
     --against-log L/f0.log`. Must read `predict --against-log PASS: M2 5, M3 5, M6 2, M9 1`.
   - (c) `python scripts/corpus_identity.py --diff --base ba10a9ae --reason "F6GAP GAP-2: wilson-ig-v2 answers ds/dn
     of the present components at a zero amount (F6GAP-rulings 3.2 item 1); its source-hash implementation_sha256
     moves; identity rows only, no number moves (rulings A1 9.2, A2 10)" --out L/f0-diff.json` (*amended A2*: the
     reason's last parenthesis). Must read `F0 DIFF RE-PIN: 13
     moved (M1 0/50, M2 5/61, M3 5/61, M4 0/61, M5 0/61, M6 2/131, M7 0/52, M8 0/105, M9 1/42)`, and each M3 row's
     `substituted_r0_sha256` must equal its registered value (GP-C1 6e6ab158…, GP-C2 f7ab5873…, GP-C3 aa3f4988…, GP-M1
     219d884e…, GP-M2 9a2e05d0…). Each M3 row's `substituted` must also meet §10.3's pointer checks (*amended A2*).
   - (d) `python scripts/corpus_identity.py --record --report L/f0-diff.json`, exit 0. `git status` must show exactly
     `benchmarks/f0/corpus.json` and `benchmarks/f0/m6-identity.json` modified.
   - (e) Copy the report to `evidence/F6GAP/f0-repin-A1/f0-diff.json`. Its sha256 must equal the registry's last
     `repins[].report_sha256`.
   - (f) `python scripts/corpus_identity.py --check`. Must read `F0 PASS: M1 50/50, M2 61/61, M3 61/61, M4 61/61, M5
     61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42`.
   - (g) Commit the two registry files, the report copy and one line in `docs/F6GAP_DECISIONS.md` (DECISION
     F6GAP-REPIN-1: parent P, report sha256, the 13 rows). The message body carries the line `F0 re-pin (ADR 0080 D4):
     <reason of (c)>`. Then run the consumers: `tests/test_f0_corpus_identity.py`, `tests/test_f0_diff.py`,
     `tests/test_f0_diff_amendment1.py`, `tests/test_f1_builtin_identity.py`, `scripts/registry_builtin.py --check`,
     and the surface suites (`tests/test_t07_*.py` with `-p no:xdist` for `test_t07_w2d_noncanonical.py`,
     `tests/test_t08_w2_*.py`, `tests/test_m07a_surface_chain.py`; the checkpoint's xdist note).
5. **What must move, exactly.**
   - F0 M2 and M3: s11-gp/GP-C1, GP-C2, GP-C3, GP-M1, GP-M2.
   - F0 M6: `sample/provider/wilson-ig-v2/evaluate_phase`, `sample/provider/wilson-ig-v2/flash`.
   - F0 M9: `src/openflowsheet/thermo/wilson_ig_v2.py`.
   - `m6-identity.json`: `implementation_sha256` of `members["provider/wilson-ig-v2/evaluate_phase"]` and
     `["provider/wilson-ig-v2/flash"]`.
   - `builtin-sha256.txt` (F6GAP-PIN-2) and `COMPILER_SHA256_PIN` (F6GAP-PIN-1).
   - *Amended A3* (§11.2 item 1): `benchmarks/f0/corpus.json` gains two top-level keys through `--record`: `repins`,
     holding this re-pin's entry (item 4 (e)), and `state_hash_counts`, the per-artifact state-hash counts of all 61
     M4 runs (ADR 0080 D4.2(e)), written here for the first time. Neither is an F0 row, so the count of 13 stands.
   - *Amended A3* (§11.2 item 3): two T07 W5c binding-structure pins, `EXPECTED["S11:C-MW"]` and
     `EXPECTED["S11:GP-M1"]` in `tests/test_t07_w5c_signatures.py`, through the flowsheet `label`'s wilson-ig-v2
     implementation term only. They are provenance pins (ADR 0080 D3.5), registered by DECISION F6GAP-REPIN-2.
   - *Amended A3* (§11.2 item 6): the consumers of F6GAP-PIN-1 and F6GAP-PIN-2 in `tests/test_perf2_reconstruct.py`:
     the certificate digests of F1-cold-1, F1-replay-1 and F5D-cold-1 (an `F6GAP_MOVED` table), and `without_perf2`'s
     restored set, which gains wilson-ig-v2's P0 `self_sha256`. DECISION F6GAP-PIN-3.

   **What must not move.** F0 M1 (50), M4 (61), M5 (61), M7 (52), M8 (105); the other 56 M2 and M3 rows, 83 M6 keys,
   41 M9 files and M6's run trails; any `constants_sha256`; every other `m6-identity.json` member; `registry/builtin/*`.
   *Amended A3:* `corpus.json`'s `format`, `reference_platform`, `corpus` and `archived_outputs`; the other 78 W5c
   rows; F4-cold-1's certificate digest; `PRIOR_REGISTRY_PIN`, `WITH_STAB1_REGISTRY_PIN` and `P0_SNAPSHOT_SHA256`.
   A served-surface digest may move only through `registry_sha256`, and is then registered by the `without_<pkg>`
   pattern (OQ-7). Anything else is a STOP with the report. *Amended A3:* the W5c binding table is not a served-surface
   digest. With the PERF-2 pins above, its two rows are the only pins outside F0 that the measured runs found moved
   (§11.1 facts 4 to 11; OQ-12 for the rest of the suite).
6. **Migration.** The 0.7.0 release notes list wilson-ig-v2's `implementation_sha256[:12]`, old against new as at the
   release (today fff6d9ebaea2 → 5d3b7b9d70d8). Bundles written by 0.6.x or earlier on wilson-ig-v2 replay with the
   `model_version` difference listed (`run/replay_rules.py` `COMPARED`), as ADR 0077's batch P recorded for 0.5.0.
   Honest provenance requires this (D2.2's "reports are truthful", D2.11), and F0 M7's 52 bundles are unaffected
   (fact 1).
7. **The trial record (orchestrator).** B8 (2)'s list gains the built-in `registry_sha256` for GAP-2 and the F0
   re-pin of item 5. CAP-PILOT-2 §6's "any F0 move" is discharged for these 13 rows only, and any other F0 move stays a
   STOP. G1.12's "F0 PASS" is judged against the re-pinned registry. If a later `git merge main` conflicts in
   `benchmarks/f0/corpus.json` or `m6-identity.json`, take main's two files and redo item 4 (a) to (g) at the merge
   commit; the JSON is never merged by hand.

**Rejected.**
- (a) Moving the rule out of the hashed source. The provider's own behaviour changes, since it answers a request it
  refused. Hiding that from its identity is what ADR 0060 D3 and ADR 0080 D2.11 forbid, and what ADR 0077 rejected
  ("would let behaviour change unseen"). It also breaks R4 (one function computes ds/dn).
- Relaxing M3 to D4.2's tolerances: weaker, and an ADR amendment.
- Editing `benchmarks/f0/corpus.json` by hand, or recording into a deleted registry: D2.11 ("never set by hand") and
  D4.5 (a re-pin carries its report).
- A `--record` override that accepts a STOP report on a ruling's word: a hole in the gate for every later package.
- Deferring GAP-2: GP-M1 and GP-M2 stay refused, inside a signed trial's scope, for an identity-only move.

### 9.3 What the next engineer does first, in order

1. S1: amend `tests/f5/test_f6gap_gap2.py`'s G2.4 to §9.1, run `tests/f5/test_f6gap_gap2.py`, and quote the identity
   per state.
2. S2: §9.2 item 3 (the tool commit, T1 to T6, `tests/test_f0_diff*.py`). *Amended A2:* then §10.4 steps 1 and 2
   (T7 to T9, the plan-id clause, F6GAP.A2.C) before step 3.
3. §9.2 item 4 (the re-pin commit) and its consumers. The surface suites have not run at cc1f3a06 yet (the f6gap-g2e
   xdist failure).
4. Then GAP-1 as the checkpoint lists it. G1.12's F0 PASS is now checkable at every GAP-1 commit.

### 9.4 Open questions (A1)

| Id | Question | Needs | Default |
| --- | --- | --- | --- |
| OQ-6 | Does `--diff` with `judge_m3` give RE-PIN at P with §9.2 item 4 (c)'s line? | fact: item 4 (c) | yes (facts 3 to 5); otherwise a STOP to the design lane with the report, nothing recorded. *Answered A2:* no at 1b8fecf6 (STOP F6GAP-S3); ruled in §10; OQ-9 carries the fact forward |
| OQ-7 | Does a served-surface digest move with `registry_sha256`? | fact: the surface suites at P | if one moves only through `registry_sha256`, register it by `without_<pkg>` in the re-pin commit; any other move is a STOP |
| OQ-8 | Should `f6gap_reference.py` carry the trace identity's value and a claim? | design-lane preference (low stakes) | no: the expectation is a closed form of R and two literals, evaluated in the test; add it at the generator's next design-lane touch |

### 9.5 Cards

None. A1 amends no ADR. S1 corrects this document's own assertion. S2 applies ADR 0080 D4 and, for M3, reads D2.7
through D4.1 with D4.4's method (§9.2 item 2). The pre-1.0 policy card already authorizes M2 and M9 re-pins with a
reason, D4.5's paperwork is a commit line, a decisions line and a `repins` entry, and nothing alters a scientific
requirement. **The trial continues without a signature.**

### 9.6 Findings (A1)

- **F4 (ADR 0080 text).** D2.7 and D4.4 should state the M3 substitution of §9.2 item 2 at ADR 0080's next amendment,
  so the reading lives in the ADR and not only here. Default: an erratum line folded into the next ADR 0080 card,
  with no card of its own. *Amended A2:* the line also carries §10.2 item 2's plan-id clause (F7).
- **F5 (register).** Record the M3 reading in `docs/decision-register.md` as a new entry citing §9.2 item 2, together
  with F2's entry for GAP-2.
- **F6 (this document's rows).** G2.7 and §3.5 missed a consequence of an edit this document ordered, and G2.4 misread
  P13. Both were caught by the build lane's STOPs. A later ruling that orders an edit of a file F0's M9 scans names
  the F0 rows it moves.

### 9.7 What A1 does not establish

- The trace identity checks that T's column carries −R ln t with the right coefficient and sign (the implicit solve's
  structure). It checks neither C(T, P), that is, the provider's partial entropies beyond that term, nor any delegate
  other than wilson-ig-v2.
- The re-pin establishes that the edit moves identity only on F0's 61 runs and 85-key sample. Runs outside F0's corpus
  rely on the suites.
- The M3 reading covers the run's own `model_version` and `constants_sha256` strings and, *amended A2*, that
  `model_version`'s label where it starts a `plan_id` value (§10.2 item 2). Any other moved R0 member stays a STOP.
- The facts of §9.1 and §9.2 are this ruling's diagnostics at b1098dd2. The gate evidence is the engineer's re-run at
  P and the amended G2.4 test.

## 10. Amendment A2 (2026-12-21): STOP S3

**Authority and scope.** Design lane (`specifier`), brief `docs/briefs/LINE07-F6GAP-S3.md` (main 8aea1701), on
`wp/F6GAP` at 9f37a089 (its `src/` is cc1f3a06's, byte for byte; the tool is 1b8fecf6's). It rules STOP F6GAP-S3
(`docs/F6GAP_DECISIONS.md`, 8aa5e19f; `docs/CAP2_CHECKPOINT.md`). It amends §9.2 in place at fact 5, item 3 (iii) and
its test list, item 4 (c), and §9.3, §9.4 OQ-6, §9.6 F4 and §9.7, each marked "amended A2". The S3 stop is this
document's defect: A1's fact 5 looked for the identity strings in the structural report only. A2 amends no ADR. The
pending card's text changes (§10.5).

| STOP | Ruling (one line) |
| --- | --- |
| S3 | Every `plan_id` value R0 can hold begins with the run's model_version label by construction (`execution.py:635`, `:668`, `:759`, `:839`). Rule (iii) gains one clause: under a key named `plan_id`, a value that starts with `<measured label>-` gets `<registered label>-` in that place. Nothing else is touched, and (iv)'s bitwise hash equality still judges every other byte. The engineer's proposal is accepted, with the label taken from `canonical.split_model_version`, plus tests T7 to T9 |

### 10.1 Facts

From engineer 2, at P = 1b8fecf6 (clean), run `f6gap-repin` (log `~/.cache/line07/f6gap-repin.log`):

1. Item 4 (a): `pin PASS: base ba10a9ae95d7, |E| 1, pinned 1 (13 read(s) from 4 caller(s)), unpinned 0, vacuous 0,
   foreign 0; command exit 0`, inner `F0 PASS` M1 to M9. Item 4 (b): `F0 FAIL` with exactly §9.2 fact 1's line, and
   `predict --against-log PASS: M2 5, M3 5, M6 2, M9 1`.
2. Item 4 (c): `F0 DIFF STOP: 13 moved (M1 0/50, M2 5/61, M3 5/61, M4 0/61, M5 0/61, M6 2/131, M7 0/52, M8 0/105,
   M9 1/42)` (report sha256 ca4b0476e154106b…). The 8 M2, M6 and M9 rows RE-PIN. The 5 M3 rows STOP. Each M3 row
   replaced `model_version` at four pointers (`/structural/`, `/execution_plan/`, `/execution_plan/steps/0/solve_plan/`,
   `/execution_plan/structural_report_ref/`) and still missed (GP-C1: 3e853f9b… against the registered 6e6ab158…).
   Nothing was recorded.
3. A diagnostic probe solved GP-C1 at the head and at ba10a9ae and diffed the two projections. Exactly 6 values differ:
   the 4 `model_version` strings and 2 `plan_id` strings, `/execution_plan/plan_id`
   (`<label>-T06-revision-v2-execution`) and `/execution_plan/steps/0/solve_plan/plan_id`
   (`<label>-T06-revision-v2-region0`). The label is `FSR1-bc372927fece-wilson-ig-v2-5d3b7b9d70d8-033e10b3f151` at the
   head and has `fff6d9ebaea2` in place of `5d3b7b9d70d8` at the base. Putting the base label back at the start of the
   two plan ids as well gives 6e6ab158… bitwise. This is a diagnostic only, never gate evidence.

Read from source by this ruling, at 9f37a089:

4. **How a plan id is built.** `orchestrator/execution.py:635` sets
   `label = declaration.model_version.split("@")[0] or "plan"`. At `:667` to `:669` the plan is `ExecutionPlan(plan_id=
   f"{label}-{policy.policy_id}-execution", model_version=declaration.model_version, …)`. A region step's solve plan
   (`_region_step`, `:759`) has `plan_id=f"{basis.label}-{basis.policy.policy_id}-{suffix}"`, with suffix `region<i>`
   (`:661`, `:820`) or `merge<i>` (`:854`). A loop step's solve plan (`:839`) has `…-loop<i>`. The plan's own
   `model_version` is the same `declaration.model_version` (`:669`, and `_solve_plan` at `:567`). Fact 2's whole-string
   replacement at `/execution_plan/model_version` shows that this string equals the run's measured `model_version`.
5. **What the label is.** `canonical.py:476` gives `MODEL_VERSION_PATTERN = ^[A-Za-z0-9][A-Za-z0-9._-]{0,63}@[0-9a-f]{64}$`.
   The label therefore has no `@` and is never empty. So `split("@")[0]` equals `split_model_version(…)[0]`
   (`canonical.py:530` to `:535`), and the `or "plan"` fallback never fires on a well-formed model_version. On this route
   the label is `FSR1-<configuration[:12]>-<provider_id>-<implementation_sha256[:12]>-<data_sha256[:12]>`
   (`models/revision_flowsheet.py:1128` to `:1149`). The wilson edit moves its fourth field, which is M2's explained
   `implementation` term.
6. **Where R0 holds a plan id.** Only inside `execution_plan`. `run/identity.py:116` to `:118` keeps
   `execution-plan.json` whole (`execution_plan_r0`, `:47` to `:56`). The solve plan's R0 (`_plan_r0`, `:155` to `:167`),
   the certificate's (`_certificate_r0`, `:183` to `:204`) and the failure bundle's (`_failure_r0`, `:314` to `:323`)
   carry no plan id. Two other id forms therefore never reach R0: `orchestrator/tear.py:503`'s
   `SYN-001-<label>-<policy>` (a `SolvePlan`, written to `solve-plan.json`) and `verify/certificate.py`'s
   `cert-<plan_id>` (`:812`, `:1096`).

### 10.2 Ruling

1. **Yes, by construction.** Every `plan_id` value in R0 has the form `L + "-" + policy_id + "-" + suffix`, where L is
   the run's model_version label (facts 4 to 6). L is a copy of D2.11 provenance, and M2 judges it. `policy_id` and the
   step suffix are D2.7 plan structure and stay kept exact.
2. **Rule (iii), amended A2.** First apply A1's whole-string replacements. Then let `L_new` and `L_reg` be
   `canonical.split_model_version(·)[0]` of run k's measured and registered `model_version`. The clause applies only when
   all three hold: `model_version` moved, both values parse, and `L_new != L_reg`. It covers every string value held
   under a key named exactly `plan_id`, at any depth, that A1 did not already replace as a whole and that starts with
   `L_new + "-"`. Its first `len(L_new) + 1` characters become `L_reg + "-"`. Its JSON pointer goes into the same
   `substituted` list, in document order, because the walk is one pass. Nothing else changes: no other key, no other
   position, no substring, no other identity string. If either `model_version` fails to parse, the clause adds nothing,
   no exception leaves `judge_m3`, and the row is judged on A1's replacements alone.
3. **Why the structure stays bit-exact.** Rule (iv) is unchanged: a row is explained only if the substituted projection
   hashes to the registered `artifact_r0_sha256`. The clause changes nothing beyond the first `len(L_new) + 1`
   characters of plan-id values. Barring a SHA-256 collision, hash equality therefore means every other byte of the
   projection equals the registered bytes, including the rest of every plan id (policy id and step suffix). By (ii), the
   only label field that moved is M2's explained implementation term. The clause is sound without fact 4. If the way
   plan ids are built ever changes, the clause stops matching and the row becomes a STOP, never a false RE-PIN.
4. **This is still a reading of ADR 0080, as in §9.2 item 2.** D4.1 judges a moved hash only through what it covers. A
   plan id's leading label is the same provenance string as the `model_version` that A1 already puts back, truncated at
   its `@` by the plan builder.

**Rejected.**
- Replacing L, or the 12-character implementation hash, wherever it occurs inside a value. This goes beyond how the
  values are built, and it would rewrite a structural string that merely contains the label, which T6 and T9 forbid.
- Replacing a leading L under any key. No other R0 member puts the label first (fact 6), so widening buys nothing and
  loses T8.
- A fixed pointer list (`/execution_plan/plan_id`, `/execution_plan/steps/<i>/solve_plan/plan_id`). It is equivalent
  today, but it would be a second hand-kept copy of R0's layout, the drift that `run/identity.py:105` to `:108` warns
  against.
- Dropping or truncating `plan_id` in `execution_plan_r0`. That changes R0 and moves all 61 M3 hashes, so it needs an ADR
  0080 amendment and a re-pin of every run.
- Accepting M3 on item 4 (a)'s identity pin alone. The pin proves the bytes, but the per-row judgment belongs to the tool,
  and A1 rejected a `--record` override.

### 10.3 Tests and the acceptance (cite as F6GAP.A2.T7 to T9 and F6GAP.A2.C)

All three tests go in `tests/test_f0_diff.py`, next to T1 to T6, named `test_a2_t7_…`, `test_a2_t8_…` and
`test_a2_t9_…`. They are built like T1 (`_implementation_moved`, a `_judge_m3` that takes a projection builder). Each
uses the plan-bearing projection Π, built once from the registered and once from the measured identity strings. The
registered M3 value is `r0_sha256(Π(mv_reg, cs_reg))`, and the measured projection is `Π(mv_new, cs_new)`. In Π,
`L = split_model_version(mv)[0]`:

```
Π(mv, cs) = {
  "events": [{"kind": "converged"}],
  "structural": {"model_version": mv, "constants_sha256": cs, "units": ["U1"]},
  "execution_plan": {
    "plan_id": f"{L}-T06-revision-v2-execution",
    "model_version": mv,
    "steps": [{"solve_plan": {"plan_id": f"{L}-T06-revision-v2-region0", "model_version": mv}}],
  },
}
```

| Id | Variant of Π (applied to both projections) | Expected |
| --- | --- | --- |
| T7 | none | Asserts `L_new != L_reg` first, because with equal labels T7 would pass without the clause. Verdict `RE-PIN`. The M3 row is `RE-PIN` with `reasons == []` and explanation `{"substituted": ["/structural/model_version", "/execution_plan/plan_id", "/execution_plan/model_version", "/execution_plan/steps/0/solve_plan/plan_id", "/execution_plan/steps/0/solve_plan/model_version"], "substituted_r0_sha256": <the registered value>}` |
| T8 | the step's key `plan_id` renamed `step_id` | `STOP`. `reasons[0]` contains `kept exact: D2.7`. `substituted` is T7's list without `/execution_plan/steps/0/solve_plan/plan_id`, and `/execution_plan/steps/0/solve_plan/step_id` is not in it. `substituted_r0_sha256` differs from the registered value |
| T9 | `/execution_plan/plan_id` = `f"SYN-001-{L}-T06-revision-v2"` (tear.py's form, L not at position 0) | `STOP`. `substituted` is T7's list without `/execution_plan/plan_id` |

T7 is written first and must **fail** against 1b8fecf6's `judge_m3`, giving STOP because the two plan ids are left
unchanged. Quote its one failing assertion line in the tool commit's message. This shows that T7 tests the clause and
not A1's rule. T1 to T6 and A1's item (i) test keep their assertions unchanged. T1's `substituted` stays
`["/structural/model_version"]` because its projection holds no plan id. There is no tolerance anywhere: every
expectation is an exact string or hash, and no tolerance ever touches a hash (rules, pre-1.0 policy).

**F6GAP.A2.C, the tool commit's acceptance.** The commit is `F6GAP: judge_m3 puts the registered label back at the
start of plan_id values (rulings A2)`, one isolated commit. It must meet four conditions:
(1) `pytest tests/test_f0_diff.py -k "a1_ or a2_"` gives `10 passed`.
(2) `tests/test_f0_diff.py tests/test_f0_diff_amendment1.py tests/test_f0_corpus_identity.py` gives `63 passed, 18
failed`, and the 18 failing ids are exactly the 18 of `~/.cache/line07/f6gap-a1-f0diff.log` (the registry-dependent
tests the re-pin clears). Any other failure is a STOP.
(3) `ruff check` and `ruff format --check` pass on the touched files.
(4) The docstrings of `judge_m3` and `substitute_strings` (or whichever function holds the clause), and the M3 line of
`corpus_identity.py`, cite "rulings A1 §9.2, A2 §10".

**Item 4 (c), amended A2.** The `--reason` text ends `(rulings A1 9.2, A2 10)` in place of `(rulings A1 9.2)`. The run
must read `F0 DIFF RE-PIN: 13 moved (M1 0/50, M2 5/61, M3 5/61, M4 0/61, M5 0/61, M6 2/131, M7 0/52, M8 0/105, M9
1/42)`. For each of the five M3 rows:
- `substituted_r0_sha256` equals the registered value (GP-C1 6e6ab158…, GP-C2 f7ab5873…, GP-C3 aa3f4988…, GP-M1
  219d884e…, GP-M2 9a2e05d0…).
- Every pointer in `substituted` ends in `/model_version` or `/plan_id`, and none ends in `/constants_sha256`.
- Every `/plan_id` pointer starts with `/execution_plan/`.
- There is at least one pointer of each kind. Every row STOPped under A1's rule (fact 2), so an explained row without a
  plan-id pointer would contradict that report.
- For GP-C1, the pointer set is exactly fact 2's four `model_version` pointers plus fact 3's two `plan_id` pointers.

Items (a), (b), (d), (e), (f) and (g) are unchanged. P is the clean commit holding F6GAP.A2.C. DECISION F6GAP-REPIN-1
names that P.

### 10.4 What the next engineer does first, in order

1. Write T7 to T9. Run T7 against 1b8fecf6's tool and see it fail (§10.3).
2. Add the clause (§10.2 item 2) to `scripts/f0_diff.py`, update the docstrings, and make the F6GAP.A2.C commit.
   `src/` is not touched.
3. In the re-pin driver `~/.cache/line07/f6gap-repin/repin.sh`, set (c)'s reason to the A2 text and add one grep per
   §10.3 check. Launch it as the checkpoint says (`LINE07_CORES=1 LINE07_EXPECT=10800`). Then do (d) to (g) and run
   the consumers. The 18 f0 tests must now pass. If they do not, it is a STOP with the failing ids. *Amended A3:* at
   ca3a6da2, 17 of the 18 passed, two other f0 tests and two W5c pins failed, and the engineer stopped (STOP F6GAP-S4).
   The consumers' edits, the pin registration and the acceptance of (g)'s rerun are §11.3 to §11.5.
4. Then GAP-1, as the checkpoint lists it.

### 10.5 Card

Card `ofs-line07-f6gap-m3-reading` is still open (version 1, filed 2026-12-21T02:45Z). Its option A approves "M3
judged by substitution per F6GAP rulings A1 section 9.2", and A1's (iii) said "A substring or prefix match is never
replaced". A2 adds one prefix replacement. The substance of the question is unchanged: identity is put back, structure
stays bit-exact, and the recommendation is still A. A signature on the old action, however, would approve a rule that
the re-pin no longer applies exactly. **A2 therefore changes the card's text.** Replacement text, with the same id and
the options and recommendation otherwise unchanged, is in `docs/briefs/F6GAP-S12-card.md`. The orchestrator sends it
to hub as a replacement DECISION-REQUEST. If the card is signed on version 1 before the replacement lands, that
signature does not cover A2's clause. The card is then asked again before wp/F6GAP merges. The trial does not wait for
the card: the card blocks only the merge.

### 10.6 Open questions (A2)

| Id | Question | Needs | Default |
| --- | --- | --- | --- |
| OQ-9 | Do GP-C2, GP-C3, GP-M1 and GP-M2 reproduce their registered hashes under the clause? Only GP-C1 was probed | fact: item 4 (c) at the new P | yes: same plan builder, same route, and each STOPped under A1 at the same four `model_version` pointers. Otherwise it is a STOP to the design lane with the report and that row's projection diff (as fact 3's probe), and nothing is recorded |
| OQ-10 | Should the clause also cover a label after a fixed prefix (`SYN-001-<label>-…`)? | fact: such an id entering R0 | no: none does today (fact 6). Rule it when one does |

### 10.7 Findings (A2)

- **F7 (ADR 0080 text).** F4's erratum line also carries A2's plan-id clause (§10.2 item 2), and F5's register entry
  cites §10 next to §9.2 item 2.
- **F8 (this document's method).** A1's fact 5 inferred where the identity strings sit in R0 from one member (the
  structural report) and did not look at a real projection. A ruling that judges a hash through what it covers lists
  every occurrence of the covered strings in one measured projection, as fact 3's probe did, before it rules.

### 10.8 What A2 does not establish

- Only GP-C1 was probed. The other four rows rest on item 4 (c) at the new P (OQ-9).
- The clause covers plan ids that start with the label: today, the ids built at `execution.py:668`, `:759` and `:839`. A
  label anywhere else (tear.py's `SYN-001-` form, `cert-<plan_id>`, or any future member) is not put back, and a move
  through it stays a STOP.
- A2 changes neither R0, nor any registered hash, nor how plan ids are built, nor ADR 0080's text. It does not freeze the
  plan-id format as an interface: facts 4 to 6 are cited, not frozen, and a change to them gives a STOP, never a silent
  RE-PIN.
- Facts 4 to 6 are read at 9f37a089, whose `src/` equals cc1f3a06's. wp/CH07 restructures `src/`, so after
  `git merge main` the function names are the anchors and the line numbers may shift.

## 11. Amendment A3 (2026-12-21): STOP S4

**Authority and scope.** Design lane (`specifier`), brief `docs/briefs/LINE07-F6GAP-S4.md` (main checkout), on
`wp/F6GAP` at 3f5282bc (the re-pin ca3a6da2 plus the STOP record; `src/` is cc1f3a06's). It rules STOP F6GAP-S4
(`docs/F6GAP_DECISIONS.md`; checkpoint `docs/CAP2_CHECKPOINT.md`). It amends §9.2 item 5 and §10.4 step 3 in place,
each marked "amended A3". It does not touch §9.2 items 1 to 4 or §10.2 and §10.3: the M3 rule and the 13-row re-pin are
A1's as amended by A2, and ca3a6da2 stands. It amends no ADR and changes no tool, no `src/` and no registered value.
S4 is this document's defect, as S2 and S3 were: item 5 listed F0's rows but neither what `--record` writes besides
them nor the pins outside F0 that hash the same label (F9). This ruling's own sweep (fact 6) found two more pins
outside F0, consumers of the branch's earlier pins F6GAP-PIN-1 and F6GAP-PIN-2, and rules them too (item 6).

| STOP item | Ruling (one line) |
| --- | --- |
| (1) `state_hash_counts` | Part of the re-pin, as ADR 0080 D4.2(e) and POL-fix b2553c8b intend; ca3a6da2 is the first `--record` since. It stays, item 5 names it, and a new test T10 pins its completeness |
| (2) The three f0 tests | Test edits only, in §11.3's forms. (a) as proposed, written as one list equality; (b) one leg pair on the committed registry with the run's registered counts in raw (not the proposed two); (c) the uncounted leg on a copy, the synthetic legs unchanged, and one permutation leg on the committed registry |
| (3) The two W5c pins | The same identity move: `label` carries wilson-ig-v2's `implementation_sha256[:12]`. They are re-pinned as provenance pins (D3.5), judged through what they cover (D4.1) by the identity pin over the table's generator (80 of 80 base rows back). B8 (2) gains them (the orchestrator's edit). The Desk card's text does not change |
| (4) Found by A3's sweep: two PERF-2 pins | Consumers of F6GAP-PIN-1 and F6GAP-PIN-2, which B8 (2) names with "its consuming tests": registered by the file's own patterns (`self_at` restores wilson-ig-v2's P0 `self_sha256`; an `F6GAP_MOVED` table heads `CERTIFICATE_MOVED`), in the same follow-up commit |

### 11.1 Facts

Measured by this ruling at 3f5282bc, serial, thread pins 1, main `.venv`, `PYTHONPATH=src`. These are diagnostics; the
gate evidence is the engineer's run of §11.5.

1. **The registry's diff**, `benchmarks/f0/corpus.json` from ba10a9ae to 3f5282bc. `format`, `reference_platform`,
   `corpus` and `archived_outputs` are equal. `measures` moved at exactly the 13 (measure, key) pairs of §9.2 item 5.
   Two top-level keys were added. `repins` holds one entry (parent a6578740…, A2's reason, `report_sha256`
   e649d0ca…). `state_hash_counts` has exactly M4's 61 run keys. Each value maps artifact file names to integers ≥ 0
   whose sum equals the run's registered M4 `n_state_hashes`, for 61 of 61 runs (1326 state hashes in all). The runs
   have three (52), two (6) or one (3) artifacts with a nonzero count. For `k05/SYN-001-nominal` (the tests' RUN) the
   counts are `solution-certificate.json` 2, `solve-events.json` 8, `solve-plan.json` 0, `structural-report.json` 0,
   total 10.
2. **Where the key comes from.** b2553c8b ("POL-fix: phase_branch leaf set and per-artifact state-hash counts are
   discrete results", POL review should-fix 7 and 8, on main). `corpus_identity.py` records each run's counts in its
   raw fields from the documents M4 reads (`runs`, `:366` to `:370`), and `record` writes them (`:1159` to `:1164`).
   `f0_diff.judge` compares them in a moved M4 row (`:825` to `:835`). If the registry has none for the run, it names
   the gap and compares the total. The commit message reads: "Until the next --record the registry predates them".
   ca3a6da2 is that next `--record`.
3. **Where `label` is formed.** `models/revision_flowsheet.py:1127` to `:1149`, `RevisionFlowsheet.label`:
   `FSR1-<configuration[:12]>-<provider_id>-<implementation_sha256[:12]>-<data_sha256[:12]>`, from
   `self.provider.describe()`. `spec()` passes it to `assemble(label=self.label, …)` (`:1151` to `:1154`), and the W5c
   structure takes `spec.label` (`tests/test_t07_w5c_signatures.py:112`). For wilson-ig-v2, `implementation_sha256` is
   the SHA-256 of `thermo/wilson_ig_v2.py`'s own bytes plus v1's hash (`thermo/wilson_ig_v2.py:119` to `:120`,
   returned by `describe()` at `:137`). Its first 12 characters, behind the provider id, are M2's moved
   `implementation` term (`wilson-ig-v2-fff6d9ebaea2` → `wilson-ig-v2-5d3b7b9d70d8`, §9.2 fact 4).
4. **The identity pin over the W5c table** (ADR 0077 R2, the tool of §9.2 item 4 (a)): `python
   scripts/w5_identity.py pin --base ba10a9ae -- tests/test_t07_w5c_signatures.py` (15 s) prints the table of the
   module's `__main__` and ends `pin PASS: base ba10a9ae95d7, |E| 1, pinned 1 (2 read(s) from 1 caller(s)), unpinned
   0, vacuous 0, foreign 0; command exit 0`, with the one read `PIN READ src/openflowsheet/thermo/wilson_ig_v2.py
   …wilson_ig_v2.py:WilsonIdealGasProviderV2.__init__<-…application/revision_binding.py:basis_provider x2`. The printed
   table equals `EXPECTED` at ba10a9ae in all 80 rows, in order. With the base bytes served at the one identity site,
   the head's binders build every registered structure bitwise.
5. **Unpinned**, `python tests/test_t07_w5c_signatures.py` differs from `EXPECTED` in exactly two rows:
   `S11:C-MW` `binds 8fb2721b4d47…` → `binds c9f1d7fa841069506eeb66e31f2cf6badb3979d8716b13d559ac8e72065cbe42`, and
   `S11:GP-M1` `binds 004bdba06ac1…` → `binds 39ffb0150f008479159cc087f8dfcdf192cbb14b76772921a74f997e2d3da6d1`. This
   agrees with the engineer's surface run and probe.
6. **A sweep beyond the runs so far.** Job `f6gap-a3-sweep` (`run.sh`, `-n 8`, driver and module list in
   `~/.cache/line07/f6gap-a3/`, output `sweep.out` there) ran the 73 test modules whose text names `wilson`,
   `s11_gp_support` or `s11_column_support`, less those run in (g) and in the f5 + S11 run at cc1f3a06: `2 failed,
   2584 passed, 12 skipped, 1 xfailed` in 465 s. Both failures are in `tests/test_perf2_reconstruct.py`:
   `test_without_perf2_reproduces_the_prior_registry_pin_and_p0_snapshot` (`registry_sha256` a273cdb0… against
   `PRIOR_REGISTRY_PIN` 1134d5d6…) and `test_the_canonical_certificate_digest_is_the_bundles_bytes` (F1-cold-1
   c2fc75c6… against `CH07_MM_MOVED`'s 576693d8…). In a detached worktree at ba10a9ae both pass (`2 passed`).
7. **Literal pins.** At 3f5282bc, `fff6d9ebaea2` occurs only in `docs/` and in the evidence report. At ba10a9ae, the
   full old `implementation_sha256` (fff6d9ebaea24823…) occurs only in `benchmarks/f0/m6-identity.json`.
8. **The §11.3 forms run.** A temporary prototype of A3.a, A3.b, A3.c and T10 (copied from §11.3, run at 3f5282bc,
   then deleted) gave 4 passed. A3.b's M4 row carries the discrete entries `n_state_hashes`, `state hashes per
   artifact`, `variable_ids`, `phase_branch labels`, `phase_branch leaves` and `null, NaN and zero pattern`. A3.c's
   permutation is `solve-events.json` 8 → 7 and `solution-certificate.json` 2 → 3. T10 counts 61 runs, 58 of them with
   two or more nonzero artifacts. Three mutants each failed the test that owns them: `Row.discrete` skipping
   `phase_branch leaves` (A3.b), `Row.discrete` skipping `state hashes per artifact` (A3.c), and `write_registry`
   keeping only the new `repins` entry (A3.a).
9. **Why `without_PERF2` moved.** Between ba10a9ae and 3f5282bc, exactly two built-in descriptors change
   `self_sha256` (`Registry.build`, each tree on its own `src/`): `property_method composed.wilson-ig-v2 1.0.0`
   cb8d689f… → f47c3b00…, which the test already restores (`W3_S3_COMPOSED`), and `property_method wilson-ig-v2
   1.0.0` 28437709… → dae7b7c9…, which it does not. The built-in `registry_sha256` moves 03aa9f67… → b24c6d6b…
   (F6GAP-PIN-2). `self_at` at the P0 sources gives 28437709945f… for wilson-ig-v2, the base value. With that
   descriptor added to the restored set, `without_perf2` gives `PRIOR_REGISTRY_PIN` 1134d5d6…,
   `WITH_STAB1_REGISTRY_PIN` 47375d80… and `P0_SNAPSHOT_SHA256` 5f1ec715… back. Without it, all three are missed.
10. **Why the certificate digests moved.** This ruling ran the `fresh` fixture's PERF count pilot (`run.main` with its
   argv: F1, F4 and F5D, cold and replay, thread pins 1, one core each) at ba10a9ae and at 3f5282bc. At the base it
   gives the registered F1 576693d8… and F5D e4871014…. At the head F1-cold-1 and F1-replay-1 give
   `c2fc75c6be255eadea5dc4870c922806f7d02771fea97be0f467e670030cd336`, F5D-cold-1 gives
   `3ecf8e0528ecd92b1267b790e761d77b9583840e7b44f45047ac9533214f13ca`, and F4-cold-1 stays de76bd51…. Base and head
   samples differ only in the digests that carry `model_version` or the registry (`certificate_sha256`,
   `certificate_canonical_sha256`, `bundle_certificate_sha256`, F1 cold's `structural_sha256`), in timings, paths,
   and host and git fields. `x_sha256`, `checks_sha256`, outcome, verification status and counters are equal. In F1's
   bundle, `solution-certificate.json` differs at `/model_version` alone (`FSR2-4dc08514026c@4e76fc44…` →
   `@be53c137…`), and `registry-snapshot.json` differs at the two descriptors of fact 9 and `registry_sha256` alone.
   `run-manifest.json` follows from those. Every other bundle file is byte-equal, the solution state included. This
   is the move every earlier table of the chain records ("`model_version` follows `compiler_sha256`"), and the branch
   moved that pin with F6GAP-PIN-1 (84ede3cd → 5e6421d3, `phase/flash.py`).
11. **The two PERF-2 edits run.** Applied temporarily to `tests/test_perf2_reconstruct.py` (§11.3 A3.d, A3.e) at
   3f5282bc, then reverted, the module gives `32 passed, 8 skipped`.

### 11.2 Ruling

1. **`state_hash_counts` is part of the re-pin.** ADR 0080 D4.2(e) lists "the count of state hashes per artifact"
   among M4's discrete results that must be equal, and equality needs a registered side. The POL review ordered
   `--record` to write that side (fact 2), and the first `--record` since wrote it from the documents M4 reads, so
   every run's counts add up to its registered total (fact 1). Not writing it now would take either a hand edit of the
   registry (D2.11: "never set by hand", rejected in §9.2) or a tool change that suppresses what the ADR asks for. The
   key moves no registered value: only `--diff` reads it, and only for a moved M4 row, of which this re-pin has none.
   It is not an F0 row, so the count of 13 and the card's text stand. §9.2 item 5 names it (amended A3). From now on, a
   moved M4 row on this registry is judged per artifact. A later `--record` that dropped or lumped the counts would
   silently send it back to the named gap. T10 (§11.3) makes that a failure.
2. **The three tests keep their power** in the forms of §11.3. For each, §11.3 states what it must still fail on, and
   fact 8 shows the cheapest mutant failing. (a) is strengthened: before the re-pin the registry held no `repins`, so a
   `--record` that replaced the list by its new entry passed. (b)'s subject is the `phase_branch` leaf set, and a
   measured raw always carries the run's counts (fact 2), so (b) gives raw those counts and keeps one registry. The
   proposed uncounted copy in (b) would test the counts a second time, and (c) owns that path. (c) keeps the named gap
   on a registry without counts, which a registry older than ca3a6da2 still is (main's until this branch merges, and the
   case of §9.2 item 7), and adds the leg the counts were registered for.
3. **The two W5c pins are the same identity move and are re-pinned.** The W5c digest covers the flowsheet `label`
   (fact 3), whose fourth field is the D2.11 provenance term that M2 judged explained by the edit. ADR 0080 D3.5 calls
   such pins provenance pins, not working pins, "re-pinned with cause as now". D4.1 judges a moved hash only through
   what it covers. Fact 4 is that judgment, made with the evidence class item 4 (a) gave F0: with `wilson_ig_v2.py`'s
   base bytes served at its one identity site, the head reproduces all 80 registered rows, so the two moved rows
   differ only through `implementation_sha256`. The two values are substituted into `EXPECTED` (fact 5), as 2a5f0322
   did for batch P. The regenerated table is not pasted whole. §9.2 item 5's sentence on served-surface digests
   stays: the W5c table pins a binder's structure, not a served document, and `without_<pkg>` does not apply. A third
   moved row, or a pin result other than 80 of 80, is a STOP.
4. **B8 (2) of `docs/briefs/CAP-PILOT-2.md` must change.** Its §6 stops on "a moved pin or digest other than those
   named in B8 (b)", and B8 (2) does not name the W5c rows. The orchestrator owns that file on main. Replacement for
   B8 (2)'s parenthesis:

   > (`COMPILER_SHA256_PIN` by construction, registry for `flash:PBETA` and for wilson-ig-v2's source hash, the 13-row
   > F0 re-pin of rulings A1 §9.2 with the `repins` entry and the first `state_hash_counts` it records (rulings A3
   > §11.2 item 1), the two W5c binding pins `S11:C-MW` and `S11:GP-M1` moved by the same source hash (rulings A3 §11.2
   > item 3), catalogue only per OQ-2; amended 2026-12-21 by the orchestrator, twice)

5. **The Desk card `ofs-line07-f6gap-m3-reading` (version 2) does not change.** Its action approves the merge "with
   the 13-row F0 re-pin (M3 judged by substitution per F6GAP rulings A1 section 9.2 as amended by A2 section 10)". A3
   leaves the 13 rows and the M3 rule (§9.2 items 2 and 3, §10.2) exactly as version 2 states them. A3's additions sit
   outside that action. The registry key is the recording tool's bookkeeping under D4.2(e). The W5c rows are
   provenance pins that the pre-1.0 policy card (`ofs-line07-pre10-policy`, signed) and ADR 0080 D3.5 already cover:
   "re-pinned with cause". So are the PERF-2 pins of item 6. A signature on version 2 therefore covers the merge.
   `docs/briefs/F6GAP-S12-card.md` is not edited. The merge commit and DECISIONs F6GAP-REPIN-2 and F6GAP-PIN-3 name
   these pins, so the user sees them with the merge.

6. **The two PERF-2 pins are consumers of moves the branch already registered**, not new pins. B8 (2) names
   `COMPILER_SHA256_PIN` and the registry for wilson-ig-v2's source hash, "and its consuming tests", and these two
   tests consume exactly those (facts 9 and 10). They are not a STOP under CAP-PILOT-2 §6, and B8 (2) does not change
   for them. They are registered in the same follow-up commit by the file's own patterns. `without_perf2` restores
   wilson-ig-v2's P0 `self_sha256`, as E0's `legacy-yaml` and W3-S3-WO's composed methods are restored, and asserts
   that the restoration is load-bearing. An `F6GAP_MOVED` table, with the chain's comment form, heads
   `CERTIFICATE_MOVED`. GAP-1 moves both pins again (`flash:PBETA`, `phase/` edits). Its re-take updates
   `F6GAP_MOVED`'s values and extends its comment, as PRISMA's re-takes did in `PRISMA_MOVED`, and adds to
   `without_perf2` what GAP-1's registry change needs. Registering now keeps the consumers green, so that GAP-1's own
   moves show alone.

**Rejected.**
- Leaving the PERF-2 registrations to GAP-1's re-take. The suite would stay red through GAP-1, and a red consumer
  hides the next move.
- Not writing `state_hash_counts` now, either by stripping it from the registry or by a `--record` switch. The first is
  a hand edit, the second suppresses an ADR result, and the next `--record` of any package would face the same
  question.
- Reverting ca3a6da2. Nothing in it is wrong. The failures are tests that model the registry's earlier state, and pins
  that item 5 did not name.
- (b) in the proposed two-leg form. It is correct, but it tests the counts twice, and (b)'s fault is the leaf set.
- Registering the W5c rows on the engineer's probe alone (`binding_probe.py`, outside the repository, one differing
  value each). It is a sound diagnostic, but the identity pin is the committed tool, it judges the whole table at once,
  and it is what F0's rows were judged by.
- A permanent substitution test for the W5c rows, in the manner of `test_t08_rename_substitution.py`. Fact 4 is
  one-time evidence of one move, and `EXPECTED` already catches any later structural move.

### 11.3 The test edits (cite as F6GAP.A3.a to A3.e and A3.T10)

A3.a to A3.c and A3.T10 are in `tests/test_f0_diff.py`, and A3.d and A3.e in `tests/test_perf2_reconstruct.py`. Every
expectation is an exact value, and no tolerance appears.

**A3.a**, `test_record_appends_one_repin_entry_only_after_a_re_pin`. In the RE-PIN leg, the assertion on `repins`
becomes

```
assert written["repins"] == [
    *registered.get("repins", []),
    {
        "parent": HEAD,
        "reason": "a kernel's operation order",
        "report_sha256": gate.sha256(report.read_bytes()),  # type: ignore[union-attr]
    },
]
```

The other legs and assertions are unchanged. It must still fail when `--record` does not append, appends twice,
prepends, replaces the registered list by the new entry (fact 8), or writes a wrong parent, reason or report hash, and,
in the INVESTIGATE and no-report legs, when it writes at all.

**A3.b**, `test_a_phase_branch_leaf_that_appears_is_a_discrete_change`. Raw becomes the A0 state plus the run's
registered counts, as a measured run's raw holds them, on the committed registry (no copy):

```
raw = {
    **f0_diff.decode(anchors["runs"][RUN]["a0"]),
    "state_hash_counts": dict(registered["state_hash_counts"][RUN]),
}
```

Leg 1: the verdict is `RE-PIN`, the M4 row's `discrete` holds an entry named `state hashes per artifact`, and every
entry is equal. Leg 2, with the leaf `S3_split/liquid[9]` = 0.5 added as now: the verdict is `INVESTIGATE`, and the
names of the unequal `discrete` entries are exactly `["phase_branch leaves"]`. The docstring gains "(raw carries the
run's registered per-artifact counts, as a measured run does; F6GAP rulings A3 §11.3)". It must still fail when
`judge_m4` does not compare the leaf set or compares only its non-numeric leaves (leg 2 gives RE-PIN), when an
unchanged run shows a discrete difference (leg 1), and when leg 2's INVESTIGATE has any other cause (the exact list).

**A3.c**, `test_the_state_hashes_are_counted_per_artifact`. There are four legs; `measured` and the A0 state are as now.
1. *Uncounted*, on `uncounted = {k: v for k, v in registered.items() if k != "state_hash_counts"}`, raw counts
   `{"a": 2, "b": 1}`: `RE-PIN`, and the row's `explanation["state_hash_counts"]` contains `not registered`.
2. and 3. *Synthetic*, unchanged: `counted = {**registered, "state_hash_counts": {RUN: {"a": 1, "b": 2}}}` gives
   `INVESTIGATE` against raw `{"a": 2, "b": 1}`, and `RE-PIN` once raw holds `{"a": 1, "b": 2}`.
4. *Committed registry*. Let `counts = registered["state_hash_counts"][RUN]`. Assert first that `sum(counts.values())
   == registered["measures"]["M4"][RUN]["n_state_hashes"]`. Move one hash from `high`, the artifact with the largest
   count (the first by name on a tie), to `low`, the first other artifact by name. Today that is `solve-events.json`
   8 → 7 and `solution-certificate.json` 2 → 3. With raw holding the permuted counts on `registered`: `INVESTIGATE`,
   the unequal `discrete` names exactly `["state hashes per artifact"]`, and `"state_hash_counts"` not a key of the
   row's `explanation`, so the gap is no longer named.

The docstring's "until then the gap is named" becomes "a registry without them, older than the F6GAP re-pin, names the
gap; the committed registry holds them (F6GAP rulings A3 §11.3)". It must still fail when the judge compares only the
total (legs 2 and 4 give RE-PIN), when it does not find the committed registry's counts (leg 4 names the gap), when it
flags equal counts (leg 3), and when a registry without counts passes unnamed or raises (leg 1).

**A3.T10**, new: `test_a3_t10_the_registry_counts_state_hashes_per_artifact(registered)`. No solve, so it runs on every
platform. Let `counts = registered["state_hash_counts"]` and `m4 = registered["measures"]["M4"]`.
- `set(counts) == set(m4)`.
- For each run, `counts[run]` is non-empty, every key ends in `.json`, every value `v` satisfies `type(v) is int and v
  >= 0`, and `sum(counts[run].values()) == m4[run]["n_state_hashes"]`.
- The number of runs with two or more nonzero artifacts is ≥ 1 (58 today).

It fails when a `--record` drops the key, drops or adds a run, lumps every run's hashes under one key, or writes a count
that disagrees with M4's total, and when a count is edited by hand.

**A3.d**, `without_PERF2`. After `W3_S3_COMPOSED`, add `WILSON_V2: Final = ("property_method", "wilson-ig-v2",
"1.0.0")` with the comment "F6GAP GAP-2 changed wilson-ig-v2's implementation after PERF-2 (`thermo/wilson_ig_v2.py`,
rulings §3.2 item 1; F6GAP-PIN-2): restored with the method's, as `legacy-yaml` is (rulings A3 §11.2 item 6)". In
`test_without_perf2_reproduces_the_prior_registry_pin_and_p0_snapshot`, `self_at`'s key list becomes `[LEGACY_YAML,
*W3_S3_COMPOSED, WILSON_V2]`, the test's comment gains one sentence naming F6GAP, and one negative leg is added beside
the others:

```
no_wilson = {key: value for key, value in e0.items() if key != WILSON_V2}
assert reconstruct.without_perf2(old, trials, no_wilson, **named)["registry_sha256"] != (
    PRIOR_REGISTRY_PIN
)  # F6GAP's move is load-bearing
```

No pin of the test changes (`PRIOR_REGISTRY_PIN`, `WITH_STAB1_REGISTRY_PIN`, `P0_SNAPSHOT_SHA256` stay). It must
still fail when the head registry moves through any descriptor it does not name, and the new leg fails when the
restoration is unnecessary.

**A3.e**, the certificate chain. Insert before `CERTIFICATE_MOVED`:

```
F6GAP_MOVED: Final = {
    "F1-cold-1": "c2fc75c6be255eadea5dc4870c922806f7d02771fea97be0f467e670030cd336",
    "F1-replay-1": "c2fc75c6be255eadea5dc4870c922806f7d02771fea97be0f467e670030cd336",
    "F5D-cold-1": "3ecf8e0528ecd92b1267b790e761d77b9583840e7b44f45047ac9533214f13ca",
}
```

and make it the tuple's first member. Its comment, in the chain's form: "Re-taken on wp/F6GAP (rulings A3 §11.2 item
6, DECISION F6GAP-PIN-3): `model_version` follows `compiler_sha256` (84ede3cd -> 5e6421d3, F6GAP-PIN-1:
`phase/flash.py`, GAP-2) and the registry snapshot follows wilson-ig-v2's `self_sha256` (F6GAP-PIN-2), nothing else:
F1 576693d8 -> c2fc75c6, F5D e4871014 -> 3ecf8e05; base ba10a9ae and head samples equal in x, checks, outcome, status
and counters, and F1's certificate document differs in `model_version` alone. F4 unmoved."

### 11.4 What the next engineer does first, in order

Work from the worktree, with the environment of §9.2 item 4 (thread pins 1, main `.venv` on `PATH`, `PYTHONPATH=src`).
Logs go to L = `~/.cache/line07/f6gap-e4/`.

1. **The W5c evidence, before any edit.** Run `python scripts/w5_identity.py pin --base ba10a9ae --json L/w5c-pin.json
   -- tests/test_t07_w5c_signatures.py > L/w5c-pin.log 2>&1` and `python tests/test_t07_w5c_signatures.py >
   L/w5c-head.log 2>&1`. Parse each printed table with `ast.literal_eval` (the text after the first `=` up to the line
   `}`), and parse `EXPECTED` from `git show ba10a9ae:tests/test_t07_w5c_signatures.py` with `ast`. Acceptance (A3.C
   (1)): the pin log ends `pin PASS: base ba10a9ae95d7, |E| 1, pinned 1 (…), unpinned 0, vacuous 0, foreign 0; command
   exit 0`; the pinned table equals base `EXPECTED` in all 80 rows and in key order; the head table differs from it in
   exactly the two rows and values of fact 5. Anything else is a STOP with both tables.
2. **`tests/test_t07_w5c_signatures.py`.** Substitute the two values of fact 5 into `EXPECTED`. No other row changes,
   and key order is unchanged. Directly above `"S11:C-MW"`, after the WO-D5 comment, add the comment "F6GAP GAP-2
   (rulings A3 §11, DECISION F6GAP-REPIN-2): S11:C-MW and S11:GP-M1 re-pinned; the one moved field is the label's
   wilson-ig-v2 implementation hash (fff6d9ebaea2 → 5d3b7b9d70d8); with wilson_ig_v2.py's bytes at ba10a9ae served at
   its identity site (w5_identity.py pin), the head gives every row of the previous table back." Directly above
   `"S11:GP-M1"`, add "F6GAP GAP-2: re-pinned with S11:C-MW above (rulings A3 §11)." Wrap at 100 columns.
3. **`tests/test_f0_diff.py`.** Make the edits A3.a, A3.b and A3.c, and add A3.T10 after A3.c (§11.3). Then
   **`tests/test_perf2_reconstruct.py`**: A3.d and A3.e.
4. **One commit**, `F6GAP: the re-pin's consumers (rulings A3)`, staging exactly `tests/test_f0_diff.py`,
   `tests/test_t07_w5c_signatures.py`, `tests/test_perf2_reconstruct.py` and `docs/F6GAP_DECISIONS.md`. The decisions
   file gets two lines. "DECISION F6GAP-REPIN-2: W5c S11:C-MW 8fb2721b… → c9f1d7fa…, S11:GP-M1 004bdba0… → 39ffb015…,
   moved through the label's wilson-ig-v2 implementation term only (rulings A3 §11.2 item 3); <A3.C (1)'s pin line>;
   STOP F6GAP-S4 ruled by A3". "DECISION F6GAP-PIN-3: PERF-2 consumers of F6GAP-PIN-1 and PIN-2: F1 576693d8 →
   c2fc75c6, F5D e4871014 → 3ecf8e05 (`F6GAP_MOVED`); `without_perf2` restores wilson-ig-v2's P0 `self_sha256`
   (rulings A3 §11.2 item 6)". The message body carries the pin line and the old → new values.
5. **The rerun of (g)**, through `run.sh` (`LINE07_CORES=8 LINE07_EXPECT=3600`) with the driver
   `~/.cache/line07/f6gap-e3/consumers.sh` unchanged, at the commit of step 4 on a clean tree. Acceptance is §11.5.
6. **The checkpoint** (`docs/CAP2_CHECKPOINT.md`): S4 closed, then GAP-1 as it lists. The orchestrator is told that
   B8 (2) needs §11.2 item 4's wording.

### 11.5 The acceptance of (g)'s rerun (cite as F6GAP.A3.C)

1. Step 1's three conditions.
2. `git diff --name-only ca3a6da2 HEAD` names no path under `src/`, `scripts/`, `benchmarks/`, `evidence/` or
   `registry/`, and no test file other than `tests/test_f0_diff.py`, `tests/test_t07_w5c_signatures.py` and
   `tests/test_perf2_reconstruct.py`. F0 (item 4 (f)) therefore stands without a rerun.
3. `pytest tests/test_f0_diff.py -k "a1_ or a2_ or a3_"` gives `11 passed`.
4. The driver's lines read: consumers `88 passed` (ca3a6da2's 84, the 3 edited, and T10), with no failure or error;
   `registry_builtin --check` rc=0; surface `2464 passed, 28 skipped`, with no failure or error; noncanonical
   `95 passed`; `SUMMARY PASS consumers, registry, surface`.
5. `pytest tests/test_perf2_reconstruct.py` (thread pins 1, `--basetemp` under `~/.cache/line07/pt/`) gives `32
   passed, 8 skipped`.
6. `ruff check` and `ruff format --check` pass on the three test files.

Any other count or failure is a STOP with the failing ids. A changed skip count with no failure is recorded and judged
by the orchestrator; it is not a STOP.

### 11.6 Open questions (A3)

| Id | Question | Needs | Default |
| --- | --- | --- | --- |
| OQ-11 | Should `f0_diff` judge a run missing from a counted registry's `state_hash_counts` as INVESTIGATE rather than as the named gap? | the design lane's preference, at ADR 0080's next amendment | no tool change in F6GAP. T10 keeps every committed registry complete, so the named gap is reached only on a registry older than ca3a6da2, and §9.2 item 7 redoes the `--record` there |
| OQ-12 | Does a test outside the runs of fact 6, (g) and the earlier f5 + S11 run consume one of the branch's moved pins? | fact: B8's preflight and CI (B11) run the whole suite | no: the sweep's two were the only ones among the modules naming the provider (facts 6 and 7). A failure there that passes at ba10a9ae and differs only through a named pin is registered by its file's pattern, as item 6 does; any other difference is a STOP |

### 11.7 Findings (A3)

- **F9 (this document's method, a third time).** Item 5 listed the F0 rows from the `--diff` report but inferred the
  rest. A ruling that registers an identity move takes its whole move list from measurement at the edit's commit: the
  `--diff` report; the writer of every file the re-pin records (here `corpus_identity.py` `record`, `:1116` to
  `:1169`), against the registry's top-level keys; and a run of the surface suites plus the test modules that name
  the provider. It rules on the failing set it measured, and names every member. The same holds for a build's own
  pins: GAP-2's build ran `tests/f6/test_structure_v2.py` for F6GAP-PIN-1 and `test_f1_builtin_identity.py` for
  PIN-2, and the PERF-2 consumers of both surfaced only in this ruling's sweep. "Its consuming tests" (B8 (2)) are
  found by such a sweep, not by name.
- **F10 (a stale comment).** The `S11:C-MW` comment in W5c `EXPECTED` names `wilson-ig-v1-4bcd8f4dc811 →
  wilson-ig-v2-8eab3b83551a`. The value moved again at 2a5f0322 (batch P) without a comment. §11.4 step 2's comment
  records the present move, and the history line stays.
- **F11 (ADR 0080 text, low stakes).** D3.5 re-pins provenance pins "with cause" but does not say how the cause is shown
  for a digest that covers a provenance string inside structure. §11.2 item 3's method (the identity pin over the pin's
  generator, or D4.4's substitution) belongs in F4's erratum line with F7's. No card of its own.

### 11.8 What A3 does not establish

- The W5c rows: fact 4 shows that the head's binders give the base table back with the base bytes at the identity site.
  It does not show that the binders build the right structure: the table is a regression pin, now as before.
- The counts: T10 checks completeness, form and agreement with M4's totals. Both come from the same measured
  documents through `state_hashes`, so a defect in that function would pass T10.
- The sweep (fact 6) covers the modules in its list at 3f5282bc, not the whole suite. B8's preflight and CI do that.
- The PERF-2 rows: facts 9 and 10 show that the moves are identity only on F1, F4 and F5D's count pilot. They say
  nothing about timings, which PERF's own budgets judge.
- A3 changes no tool, no `src/`, no registered value and no ADR. It does not rule on GAP-1.

## 12. Amendment A4 (2026-12-21): STOP S5 and the GAP-1 flags

**Authority and scope.** Design lane (`specifier`), brief `docs/briefs/LINE07-F6GAP-S5.md` (main checkout), on
`wp/F6GAP` at 652fdbfc (clean). It rules STOP F6GAP-S5 and, batched with it, the three GAP-1 flags held for the design
lane: DECISION F6GAP-6, DECISION F6GAP-7 and FINDING F6GAP-E7-1 (`docs/F6GAP_DECISIONS.md`; checkpoint
`docs/CAP2_CHECKPOINT.md`). It amends §2.7 G1.4, G1.5 and G1.6 in place and adds a reading under §2.2's edge rules and
§2.4 item 1, each marked "A4". It changes no ADR text (finding F12 proposes one erratum), no `src/`, no tool and no
registered value: the build makes the edits of §12.7. F6GAP-5 and F6GAP-8, accepted by the orchestrator, are not
reopened. G1.5's requirement is right; what §2.2 left out is where the rows are formed (F14).

| Item | Ruling (one line) |
| --- | --- |
| S5 | G1.5's bitwise +0.0 stands. At C = 1 an intensive o_p depends on (T, P) alone and T on P alone, so its n and β columns are exact zeros. The build forms the o_p rows from §2.2's table on the PBETA route, omitting the amount term. That is the engineer's default, derived rather than imposed. The P columns stay bitwise as they are |
| F6GAP-6 | E2 belongs to the material layer and stays there. `amount_weighted` stays ADR 0065 D6's plain product n_p · o_p. At an empty slot that product is a zero whose sign is IEEE's (−0.0 exactly where o_p < 0), one state under ADR 0001 D1.5. G1.4 asserts a zero, not its sign. No F0 or identity row moves either way |
| F6GAP-7 | Accepted, with one amendment: the capture drops a zero-total slot only on the saturated-β route, as the opening's re-creation already does, so a zero slot on any other route still fails ADR 0081 D1.1 cause 4. Two falsifiers pin `_off_claim` |
| E7-1 | Fix the harness. Add no tolerance and record no standing gap. At a connection where the std run has its own point at the connection's state, Π's T, β and phase amounts are that point's: F6WO6-S1 §2.3 assertion 5 says so. The PH sibling (F6WO6-4) stays where there is none and stays the cross-check. D2.1 and R1 are unchanged |

### 12.1 Facts

Measured by the build (engineers 5 to 7) unless marked. Fact 2's diagnostic was computed here.

| # | What | Number |
| --- | --- | --- |
| 1 | S5's deviations: h_L's (∂/∂n, ∂/∂β) on the material layer's XP point, native convention | W-101325 β 0.25 n 1: (9.094947017729282e-13, −1.2126596023639042e-12); W-1.0e6 β 0 n 2.5: (7.275957614183426e-13, −1.8189894035458565e-12); W-1.0e6 β 1 n 2.5: (0.0, −1.8189894035458565e-12); W-450 β 0 n 2.5: (−7.275957614183426e-13, 1.8189894035458565e-12); W-450 β 1 n 2.5: (0.0, 1.8189894035458565e-12). Every other (state, β, n), h_V everywhere and both R-327353 edges: (+0.0, +0.0). T and amount rows bitwise §2.2's |
| 2 | Their source (diagnostic, here, not a registered value) | `output_partials` forms a molar h's own amount column as (∂(N h)/∂n − fl(fl(N h)/N))/N, N = n_p (the whole n at an empty slot, E1), then `_two_phase_outputs` chains it through the amount row (1 − β, −n). For a pure fluid the exact column is 0, so what remains is the double rounding of N h / N. Each pair of fact 1 is u/N · (1 − β, −n) with u = ±ulp(h_L): h_L lies in [4096, 8192) J/mol at 101325 Pa (ulp 9.094947017729282e-13) and in [8192, 16384) at 1e6 Pa and 450 K (ulp 1.8189894035458565e-12). Check at W-450: with P2's h_L = 13496.346729298852, `(h - (2.5*h)/2.5)/2.5` is −7.275957614183426e-13, the measured n column bitwise. The rounding vanishes where N is a power of two (1, 0.25), and at other N it depends on the value: at N = 0.75 it is 0 for W-450's h_L and one ulp at W-101325 |
| 3 | F6GAP-6's −0.0 | iapws95 on ELEMENTAL, β 1: the empty LIQUID slot's h = −38353.13 J/mol, so `amount_weighted("h", LIQUID)` = (+0.0) × (−38353.13) = −0.0 (engineer 5). On the native convention o_p > 0 at every G1 state: +0.0 |
| 4 | `amount_weighted`'s production readers (grep at 652fdbfc) | `std/__init__.py` (Σ of `"h"` over a point's slots), `std/machines.py` (Σ of `"v"`), `units_v2/compile.py` (Σ of `"h"`): every read is a sum over all slots of one point |
| 5 | A zero's identity | `openflowsheet.canonical.normalize_zero` maps either zero to +0.0 in every state and constants hash (ADR 0002 D1; ADR 0001 D1.5: "−0.0 and +0.0 are the same state"). ADR 0065 D6: `amount_weighted(output)` "returns `n_p · o_p` (both block outputs)" |
| 6 | Pins over the touched files | `compile/structure_v2.py` `COMPILER_MODULES` holds `material/model.py` and `units_v2/points.py`. An edit to either moves `COMPILER_SHA256_PIN` (12bbc29b since F6GAP-PIN-4) and every v2 `model_version`, which PERF-2's `F6GAP_MOVED` consumes (A3 §11.2 item 6). `verify/` and `scripts/` are outside that set. F0's runs (`corpus_identity.py` `BASIS_CASES`, the legacy g8 path) never open a βP point on a delegating method: trial 1 refused that point at registration while F0 passed |
| 7 | F6GAP-7's sites | `capture` (`verify/v2_certificate.py`) drops a slot of total exactly 0.0 at **any** point whose spec names `beta`. `_claimed_signature` (`material/model.py`) re-creates the pair only for PBETA, a one-slot claim and `saturated_beta(provider)`. `_off_claim` skips a slot only when the slot counts differ, its family is not in the claim's signature and every amount is bitwise +0.0; `_evaluated_slot` remaps under the same count condition. `phase_check` restates the route itself (`_saturated_pair`: no face, one component, `Tsat`). Measured: the separator's D16 case (β 1 on O1) VERIFIED on iapws95 (tm* −2.671e-15) and coolprop (6.786e-15) |
| 8 | E7-1 | TH-C1 step 1 fails only on `S5.beta: 1.0552581188023242e-17 vs 0.0 (dimensionless, ratio 1e+09)` and R1's `near ['S5.VAPOR']`. The run's own βP point at S5: amounts (+0.0, 1.0), T 318.9563289239362 K (legacy's bitwise). The sibling re-flashes ĥ = 191805.94455948097 J/kg, one ulp above h_L, and returns VAPOR 1.055e-17 mol/s: β of order ulp(ĥ)/(h_V − h_L), 2.9e-11 J/kg over about 2.39e6 J/kg. Ḣ 3455.435495232192 against legacy's 3455.4354952321914 W |
| 9 | The harness rules | F6WO6-S1 §2.3 assertion 5: "every Π quantity of every connection and instance within §2.3; std T, β and phase amounts are the std run's own state-point values". D2.1: \|q − q'\| ≤ max(1e-9 max(\|q\|, \|q'\|), τ_kind), with no floor for `dimensionless`. R1's band: a phase amount within τ_molar_flow (3.1e-8 mol/s) of τ_molar_flow, so in [0, 6.2e-8], is a STOP. `_own_points` (review S5, F6GAP-8) defines "at connection c": the point's amount variables are c's and its P variable is `c~P`; any other point is a content point |

### 12.2 S5: G1.5 stands; the o_p rows are formed from §2.2's table

**Is bitwise +0.0 the right requirement? Yes.** At a PBETA point on the saturated-β route the method lists one
component, so each family's amount vector has one entry n_p: n_V = β n, n_L = n − β n, and the whole n at an empty slot
(E1). A molar output o_p ∈ {h, s, v, Z, cp} of a one-component phase is homogeneous of degree 0 in that amount,
o_p(T, P, λ n_p) = o_p(T, P, n_p) for every λ > 0, so ∂o_p/∂n_p = 0 identically. E1 already rests on this ("a pure
fluid's molar outputs do not depend on its amount"). With T = T_σ(P) and x ∈ {n, β, P}:

    ∂o_p/∂x = o_p,T · ∂T/∂x + o_p,P · ∂P/∂x + (∂o_p/∂n_p) · (∂n_p/∂x)

For x = n and x = β the three factors ∂T/∂x (T's row), ∂P/∂x (P is an input) and ∂o_p/∂n_p are all zero, so both
columns are exactly zero. For x = P the column is o_p,T τ' + o_p,P. §2.2's row is the derivative of the function the route
serves, and +0.0 is its exact value. Fact 1's nonzeros come from computing an identically zero term as the difference of
two roundings (fact 2). They are not a property of the function.

A tolerance would be the wrong fix. The exact value is representable and costs nothing to form, so a tolerance would
only admit the rounding of a term that should not be formed. A tolerance wide enough for fact 1 (1.8e-12 at n 2.5)
also has to scale with ulp(o_p)/n_p, so it loosens as n_p falls. The bitwise check has no such scale.

**Where it is enforced: in the formation, at the one place these rows are formed.** Inside `_evaluate_two_phase`,
PBETA is reached only on the saturated-β route: a native method's point is evaluated on its face, and registration
admits PBETA on a method without a face only through `saturated_beta`. There, in `_two_phase_outputs`, the row of each
`<family>.<item>` output with item in `PHASE_OUTPUTS` other than `n`, and the row of the channel's `<family>.h`, is
formed without the amount term:

    row_j = o_T · T_row_j + (o_P if input j is P else +0.0)

T_row's n and β entries are +0.0 (G1.5), so each such entry is o_T · (+0.0) + (+0.0), which is +0.0 bitwise for finite
o_T: a −0.0 product plus +0.0 is +0.0. The P entry is the double the code at 652fdbfc gives wherever o_T τ' + o_P ≠ 0.
The omitted term there is y_n · (+0.0), a signed zero, and a signed zero added to a nonzero double returns that double
exactly. This is the engineer's default, and it is the table derived, not a mask: no column is computed and then
overwritten. `<family>.n`, T and the mixture flows keep their rows, which are §2.2's already. The PH and PS routes do
not change (G1.12), though they form the same identically zero term (F13).

**What moves.** `material/model.py` is in `COMPILER_MODULES`, so `COMPILER_SHA256_PIN` moves by construction
(DECISION F6GAP-PIN-5). PERF-2's `F6GAP_MOVED` follows it, through the re-take the checkpoint already lists as 4b; do
that re-take once, after this edit. Each changed Jacobian entry moves to +0.0 from a rounding of order ulp(o_p)/n_p (for h, at most 1.82e-12, fact 1). A std
run with a βP point on these methods (TH-C1's and TH-C2's std legs, the two separator D16 cases) may therefore move in
its last digits. Its discrete results (outcome, VERIFIED, attempts, phase sets) must not move (OQ-13). No F0 row moves
(fact 6; OQ-14).

### 12.3 F6GAP-6: E2 stays at the material layer; `amount_weighted` stays D6's product

**Ruling.** E2 binds what the material layer serves for an empty family: its `<family>.n` (+0.0, row (n: +0.0, β: ±n,
P: +0.0)) and its share of the point's `enthalpy_flow` and `entropy_flow` (normalised, `y + 0.0`, as F6GAP-6 built).
`amount_weighted(output, slot)` stays ADR 0065 D6's `n_p · o_p` over two block outputs. At an empty slot it is
(+0.0) · o_p, a zero whose sign is IEEE's (−0.0 exactly where o_p < 0). §2.2's parenthesis "its `amount_weighted`
value" is read under ADR 0001 D1.5: −0.0 and +0.0 are one state, and identity is formed in canonical form, which
normalises the sign (fact 5). G1.4 now asserts that the product is a zero and does not assert its sign.

Three reasons not to normalise inside `amount_weighted`:

1. Nothing reads the sign. Every production read sums a point's slots (fact 4), and at a non-dormant point the bulk
   slot's term is nonzero, so (−0.0) + x = x and x + (−0.0) = x. No residual value, Jacobian entry or hash depends on it.
2. The forms that would normalise are inert or wrong. `n · o + 0.0` is folded by the expression backend (F6GAP-6:
   CasADi drops `x + 0.0`), so it normalises nothing. A branch `if_else(n == 0, 0, n · o)` differentiates the constant
   branch at the edge. The empty slot's β column then becomes +0.0 instead of (∂n_p/∂β) o_p, which is exactly G1.6's
   falsifier (the inactive-slot column, rel 1.37 at β 0).
3. It would amend ADR 0065 D6, which defines the accessor as returning `n_p · o_p`.

**F0 and identity, either way.** The ruled way changes no code (F6GAP-6's material-layer code stands), so nothing
moves. The rejected way was not built and not measured. An edit to `units_v2/points.py` would move
`COMPILER_SHA256_PIN`, every v2 `model_version` and PERF-2's `F6GAP_MOVED` by construction (fact 6). It would move no F0
row, because F0 runs the legacy path.

**The `amount_weighted` clauses of G1.4 and G1.6** have no test at 652fdbfc: `tests/f5/test_f6gap_gap1.py`'s G1.4 and
G1.6 read the material layer's values and Ḣ's β column. With D6's product fixed, both clauses reduce to its factors.
The value is a zero because the empty amount is +0.0 bitwise (G1.3). The β column is h_p · ∂n_p/∂β + n_p · ∂h_p/∂β,
which equals (∂n_p/∂β) h_p in one rounding, since n_p = +0.0 and, after §12.2, ∂h_p/∂β = +0.0. F6GAP.A4.4 tests the
factors. No compiled row is built for the product: that would test the backend's multiplication, not this ruling.

F6GAP-6's "o_p's n and β columns are bitwise +0.0 at n = 1" generalised from states where n_p is a power of two (fact 2).
Fact 1 supersedes it.

### 12.4 F6GAP-7: accepted; the capture's drop is tied to the route

F6GAP-7's reading is what §2.4 item 1 intends. The claim never carries a zero slot (ADR 0081 D1.1 cause 4 unchanged).
The fresh opening re-creates the saturated pair from the method and the claim (`_claimed_signature`). The verifier's own
rows restate the route without importing `phase` (`_saturated_pair`). `equilibrium` has one phase at an edge, and
`saturation` is §2.4 item 3's two-sided row, failed when the incipient is refused or is the claimed bulk. The family is
the evaluated model on these methods, so `ask(other, ...)` evaluates the incipient's own character. The pair's order is a
rendering, read from the entry as the claim's order always was; the membership check is what binds it. The measured
|tm*| (fact 7) sits more than 1e6 below τ_tm.

**One amendment.** The capture drops a zero-total slot at any point whose spec names `beta` (fact 7). That is a wider
set than the route the drop serves. On a native βP point, a zero slot reaching the claim is a defect that D1.1 cause 4
(`support`) catches today, and the drop would hide it. The drop is therefore conditioned on the re-creation's predicate:
PBETA on a method that `saturated_beta` admits (not a `NativeProvider`, one component, answers `Tsat`). On every other
route the capture is then the code from before GAP-1, bit for bit. `_off_claim` and `_evaluated_slot` need no condition
beyond their own. They act only when the slot counts differ, and on an opening without a face only the re-creation makes
them differ: everywhere else the opening is at the claim's signature. F6GAP.A4.3 pins their predicate.

### 12.5 E7-1: Π reads the run's own point at a connection where it has one

**Ruling: fix the harness.** Option (a). No tolerance on β (b), and no standing gap (c). Take a flowing connection c
where the std run has its own point at c by `_own_points`' test (fact 9): the point's amount variables are c's and its
P variable is `c~P`. A content point never qualifies, so F6GAP-8's isentropic reference never enters Π. At such a c,
Π(c)'s T and per-phase amounts, and hence β, are that point's evaluation at x:

- T is its temperature.
- The per-phase amounts are those of the slots of its rendered signature whose amount is > 0.0, by legacy label. A βP
  edge's empty slot (+0.0) is not a phase of the stream: R1's set and legacy's table list none.
- A declared-phase point gives its own phase.

n and P are x's, as now. Ḣ stays the sibling's `enthalpy_flow` at (n, ĥ, P): it is the stream's own quantity and is
well posed at a phase boundary. Where several own points are at c, Π reads the first in the model's registration order,
and the others stay cross-checked. Where there is none, Π is the PH sibling's (F6WO6-4), unchanged. The sibling is still
registered at every flowing connection, and `_own_points` is given the siblings' streams, never Π, so it still compares
each own point with the sibling (T within D2.1, the same R1 signature). A sibling that disagrees with the run is not
silent, and an own point is never compared with itself. The step-1 report names each connection read from
an own point (key `own_pi`, a list of `"<connection> <- <point id>"`), so the reading is visible in the record.

Why:

1. It is what the governing assertion says. F6WO6-S1 §2.3 assertion 5 reads "std T, β and phase amounts are the std
   run's own state-point values". F6WO6-4 read every connection through a re-flash. That is the right reading where the
   run has no point: a duty-specified heater outlet, F6WO6-4's own reason. Where the run has one, a re-flash is a
   re-derivation, not the run's value. F6WO6-4's rejected alternative, "only the run's own points", is not what this is.
2. The re-flash is ill-posed exactly where it failed. At a saturated-liquid connection ĥ = h_L(P) holds in the reals.
   Its double lies on one side of h_L or the other by rounding, and a PH flash's phase signature is discontinuous there.
   The sibling's β of 1.06e-17 is ulp(ĥ)/(h_V − h_L) (fact 8): it comes from rounding a boundary state, not from either
   leg.
3. Nothing is relaxed. D2.1, R1 and R1's band are unchanged, and every quantity is still compared. T and Ḣ carry the
   physics at S5 and are compared as before: a std S5 at β = 1e-3 would move Ḣ by about 43 W per mol/s of water at
   1e4 Pa, 4e4 times τ_heat_rate.
4. Option (b) would amend ADR 0007 D2.1's kind table, which is an ADR, and R1's band would still fire on the trace
   vapour. Option (c) would record a non-equivalence that F6WO6-S1's own assertion contradicts.

If TH-C1's S5 point is not "at S5" by `_own_points`' test, the fix does not reach it. That is a STOP (OQ-15), not a
reason to widen the test.

### 12.6 Assertions (cite as F6GAP.A4.n)

| n | Assertion | Expected; tolerance and why | Falsifier |
| --- | --- | --- | --- |
| 1 | G1.5 as amended: the n and β columns of every served o_p (h, s, v, Z, cp) of both families on the material layer's XP point, at G1.2's states and listed β, n ∈ {1, 2.5} | bitwise +0.0 (copysign +1). §12.2's derivation makes them exact, and no rounding forms them, so no floor applies. If a method refuses an item at a state, the test reports the refusal text in its id rather than skipping the item silently | the code at 652fdbfc: fails at W-101325 β 0.25 n 1 (h_L, both columns) and at fact 1's four n 2.5 edges (its `xfail(strict=True)` record). A fix applied to `h` alone fails on any item whose before-record (§12.7 step 1) shows a nonzero column. If an item shows none, its check is coverage only, and the DECISION says so |
| 2 | nothing else moves | at the same points, every entry of the T, Ḣ, n_V and n_L rows and the P entry of every o_p row is bitwise the before-record. The only entries that differ are o_p n and β entries that were nonzero before, and they are now +0.0 | equality is exact, because a signed zero added to a nonzero double returns it (§12.2). A changed P entry means more than the amount term was dropped |
| 3 | `_off_claim`'s predicate, on a real claim and its fresh evaluation at a G1.10 edge state (the separator D16 case, or the XP point opened through `open_claimed`) | (a) as captured: 0; (b) the re-created slot's amount replaced by (5e-324,): ≥ 1; (c) its family replaced by the claimed bulk's: ≥ 1. (d) The capture drops only under the route predicate. A native βP point cannot produce a zero slot without a seam, so the reviewer checks (d) by reading, and `tests/w3`'s βP certificate tests pass unchanged. Exact counts | a skip on slot counts alone; a drop at every βP point |
| 4 | G1.4's and G1.6's `amount_weighted` clauses, through their factors, at W-450, β 0 and 1, n 2.5 (so that ±n is not ±1) | the empty family's `<f>.n` value is bitwise +0.0, and its row's β entry is bitwise +n (β 0, VAPOR) or 0.0 − n (β 1, LIQUID). The product of that entry with the slot's raw `<f>.h` is within 1e-12 rel of +n h_V (β 0) or −n h_L (β 1), from `f6gap_reference.json` W-450 (S05). Floor: one product of a value measured at 1.3e-15 and 3.0e-16 (P2); margin > 1e2 | the slot inactive: β entry +0.0 (D6's inactive derivative), product 0 |
| 5 | E7-1: TH-C1 step 1 at the candidate | `equivalent` true; `failures`, `r1`, `r1_near` and `r2_differ` empty; `own_pi` holds `S5 <- <the βP point's id>`; Π(S5).β is bitwise +0.0 and Π(S5)'s phases have exactly the key `LIQUID`; `own_points` unchanged from before the edit. Exact (discrete) | Π read from the sibling alone: fact 8's two failures |
| 6 | no regression, and the control still bites | step 1 equivalent on GP-C1, GP-C2, GP-C3 and TH-V1 (B3 (c)) and on TH-C2 and GP-M1 (F6GAP-8's live results); each case's `own_points` pair unchanged; every `max_ratio` per kind ≤ 1; assertion 8's control still fails on each basis (3 fails, 2 without CoolProp). Exact; D2.1 | `_own_points` handed Π instead of the siblings' streams: it then compares each own point with itself and checks nothing. The existing divergence test (`test_s5_own_points_agree_with_the_sibling_and_a_divergence_is_caught`) still passes, and the reviewer checks the call |

### 12.7 What the next engineer does first, in order

Work in the worktree with §11.4's environment: thread pins 1, the main `.venv` on `PATH`, `PYTHONPATH=src`, pytest's
`--basetemp` under `~/.cache/line07/pt/`. Logs go to L = `~/.cache/line07/f6gap-e8/`. Every commit that touches `src/`
runs the codehealth diff (LINE07 rules) and reports its summary line.

1. **The before-record, before any edit.** A scratch driver (not committed) opens `tests/f5/test_f6gap_gap1.py`'s XP
   point (`_point`) and a second point with per-phase outputs h, s, v, Z and cp of both families. It covers G1.2's
   states and listed β with n ∈ {1, 2.5}, and writes every Jacobian row as `float.hex` to L/before.txt. Acceptance: the
   h_L n and β entries are fact 1's five pairs, bitwise. The step-2 DECISION records, per item, whether any n or β
   entry is nonzero (OQ-17).
2. **S5.** Make §12.2's edit in `material/model.py` (`_two_phase_outputs`, with a docstring citing A4 §12.2). In
   `tests/f5/test_f6gap_gap1.py`, remove G1.5's `xfail`, extend G1.5 to every served item (A4.1), and add A4.4. Re-pin
   `COMPILER_SHA256_PIN` in `tests/f6/test_structure_v2.py`. Acceptance: A4.1; A4.2, by L/after.txt against
   L/before.txt with a diff that prints only the differing entries; A4.4; `tests/f5` (including
   `test_delegated_route.py`'s PINS), `tests/w3` and `tests/f6/test_structure_v2.py` pass; `coverage_matrix.py --check`
   is clean. Make one commit, `F6GAP: o_p rows from the table on the saturated-beta route (rulings A4 12.2)`, with two
   DECISIONs: S5 ruled by A4 (the edit, the before/after summary, OQ-17's answer), and F6GAP-PIN-5 (12bbc29b → new;
   cause A4 §12.2; consumers `tests/f6/test_structure_v2.py` and PERF-2 `F6GAP_MOVED` at 4b).
3. **F6GAP-7.** Make §12.4's amendment in `verify/v2_certificate.py` (`capture`) and add A4.3 (a) to (c). Acceptance:
   A4.3; `tests/w3` and `tests/f5` pass. Commit `F6GAP: capture drops an empty slot on the saturated-beta route only
   (rulings A4 12.4)` with a DECISION citing A4 §12.4.
4. **E7-1.** Make §12.5's edit in `scripts/f6_equivalence.py` (`_std_streams`). Share the "at connection" test with
   `_own_points` rather than copying it, and keep handing `_own_points` the siblings' streams. Add a test in `tests/f6/test_equivalence_run.py` for A4.5's Π(S5) clause. Run
   step 1 on the 9 frozen ids through `run.sh` (`LINE07_CORES=1`). Acceptance: A4.5 and A4.6. Commit `F6GAP: equivalence
   reads Pi from the run's own point at a connection (rulings A4 12.5)` with a DECISION that narrows F6WO6-4 to
   connections without an own point.
5. **Then the checkpoint's list:** 4a (G1.7, G1.10), 4b (the PERF-2 re-take, after step 2, so that `F6GAP_MOVED` takes
   PIN-5's `model_version` in one move), and 5 (B3 to B9). B1's table maps G1.1 to G1.12 as amended by A4, plus A4.1 to
   A4.6.
6. **The checkpoint** (`docs/CAP2_CHECKPOINT.md`): S5 closed by A4; F6GAP-6, F6GAP-7 and E7-1 ruled.

A miss on any acceptance line is a STOP, with the numbers, to the orchestrator. It is never a widened tolerance or a
dropped state.

### 12.8 Cards and B8

- **Desk card `ofs-line07-f6gap-m3-reading`, version 2** (`docs/briefs/F6GAP-S12-card.md`): no change. A4 moves no F0
  row and touches neither the 13-row re-pin nor the M3 reading.
- **B8 (2) of `docs/briefs/CAP-PILOT-2.md`**: no change. Its "`COMPILER_SHA256_PIN` by construction ... and its
  consuming tests" covers F6GAP-PIN-5 and its two consumers (A3 §11.2 item 6). No registry, catalogue or F0 pin moves:
  A4 changes no capability. Another consumer found by B8's sweep is registered by its file's pattern (A3 OQ-12's rule).
  The merge commit names PIN-5 beside PIN-1 to PIN-4.
- **B1**: reads G1 as amended by A4 and maps A4.1 to A4.6 in the same table. This is an orchestrator's note, not a
  text change.
- **ADR 0064 Amendment 9**: no card. F12's erratum goes in at the ADR's next text revision.

### 12.9 Open questions (A4)

| Id | Question | Needs | Default |
| --- | --- | --- | --- |
| OQ-13 | Does §12.2's edit change a discrete result of a std run with a βP point on these methods (TH-C1's and TH-C2's std legs, the separator D16 cases)? | fact: step 2's `coverage_matrix --check` and B3 | no: the o_p Jacobian entries move by at most 1.82e-12. A changed outcome, attempt count or phase set is a STOP with both runs |
| OQ-14 | Does any F0 row move with steps 2 to 4? | fact: B7a at the candidate | no (fact 6). A move is a STOP (CAP-PILOT-2 §6), never re-pinned under this ruling |
| OQ-15 | Is TH-C1's S5 βP point "at S5" by `_own_points`' test? | fact: step 4's `own_pi` | yes (fact 8, "the run's own βP point at S5"). If not, a STOP with the point's inputs; the test is not widened |
| OQ-16 | Should the PH and PS saturation routes form their o_p rows the same way (F13)? | the design lane's preference, after 0.7.0 | no change in F6GAP (G1.12); a numerics item for 0.8 |
| OQ-17 | Does the before-record show a nonzero n or β entry for s, v, Z or cp? | fact: step 1 | likely for s, which takes h's quotient branch; v, Z and cp read the provider's own amount derivative and may already be exact. A4.1 asserts +0.0 for all of them either way |

### 12.10 Findings (A4)

- **F12 (ADR 0064 Amendment 9, erratum, low stakes).** The Amendment adopts §2.2's "edge rules E1 and E2" by
  reference. E2's parenthesis names `amount_weighted`'s value, which ADR 0065 D6 defines as a product that the unit's
  row graph forms, outside the material layer. Under ADR 0001 D1.5 the two zeros are one state, so §12.3's reading
  changes no requirement. Proposed erratum at the ADR's next text revision: "E2 binds the values the material layer
  serves for an empty family; `amount_weighted` at that slot is ADR 0065 D6's product, a zero (ADR 0001 D1.5)". It
  needs no card of its own, because nothing changes in meaning. The orchestrator decides whether it rides with the
  merge's errata.
- **F13 (the PH and PS routes).** `_two_phase_outputs` forms the same identically zero amount term on the C = 1 PH and
  PS saturation routes, where T = T_σ(P) too. Their o_p columns in n and in the h or s target should therefore carry the
  same rounding of at most ulp(o_p)/n_p. This is expected from the shared code path and was not measured. It is
  harmless to Newton (about 1e-16 of the column's scale) and stays unchanged under G1.12 (OQ-16).
- **F14 (this document's method).** §2.2 stated its rows "bitwise as written" without saying that the build forms them
  from the table. The material layer's generic chain rule is the natural implementation, and it forms an identically
  zero term by rounding. A ruling that asserts an exact structural zero must name where the zero is formed. A bitwise
  claim must also be measured at a state where the rounding can appear (n_p not a power of two), as W-101325 β 0.25
  was. F6GAP-6's "exact at n = 1" was not.
- **F15 (the harness, in general).** A re-flash from (n, ĥ, P) at a connection whose state is a phase boundary (a
  saturated outlet of a βP or SATURATED specification) lands on one side or the other by rounding. §12.5 removes this
  where the run has its own point. A boundary connection without one would show the same artefact; none is known in the
  9 frozen cases. If one appears, it is a STOP to the design lane, not a tolerance.

### 12.11 What A4 does not establish

- That the served intensive values o_p are bitwise independent of β or n. They are formed as fl(fl(n_p o)/n_p) (fact 2)
  and can move by one ulp with n_p; G1.4 judges them within 1e-12 rel. Only their derivative columns are exact.
- That the PH and PS saturation routes' o_p columns are exact (F13).
- That `amount_weighted` is +0.0 bitwise at an empty slot. It is a zero (§12.3).
- That a native βP point's capture is unchanged, as a tested fact. It is unchanged by construction and by reading
  (A4.3 (d)). That `tests/w3` passes is regression evidence only.
- That the PH sibling is right at a boundary connection without an own point (F15), or that D2.1's relative-only β and
  R1's band suit every case. Neither is reopened.
- Equivalence beyond the 9 frozen ids, or validation of either leg against data. TH-C1's equivalence after §12.5 is
  numerical agreement between two implementations, not empirical validation.
- A4 changes no ADR text, no tool and no registered value, and builds nothing.

## 13. Amendment A5 (2026-12-21): STOP S6

**Authority and scope.** Design lane (`specifier`), brief `docs/briefs/LINE07-F6GAP-S6.md` (main checkout), on
`wp/F6GAP` at a724106c (clean). It rules STOP F6GAP-S6 (`docs/F6GAP_DECISIONS.md`) and amends §2.7 G1.7 in place
(marked "A5"). It changes no ADR text, no `src/`, no generator, no pin and no registered value; the build makes the test
edit of §13.5. Facts 2 to 7 were measured here at a724106c by throwaway scripts (scratch space, not committed; the main
`.venv`, thread pins 1, `PYTHONPATH=src`, `tests/f5/test_f6gap_gap1.py`'s own `_point`, `_tsat` and `_p_partial`).
They are diagnostics, not registered values; §13.4's acceptance is stated so that the build's own run reproduces the
ones it relies on.

| Item | Ruling (one line) |
| --- | --- |
| S6 (1) | A falsifier limit, not a column defect, and settled here. Against S05's independent 50-digit IAPWS-95 the cp_L column at TH-C1/C is right to 8.9e-12 rel; the r 1e-5 difference of the served values misses by 1.21e-6 because their deviations from the exact values (at most 1.66e-12 J/(mol K), 2.2e-14 rel) are 1.2e-6 of the stencil's signal. The whole miss is that share |
| S6 (2) | G1.7's reference becomes, for every output and every case, the fourth-order central difference at r = 2e-3. Bound 1e-6 rel, the 1e-8 report line and the 55 pairs unchanged. Measured worst 4.68e-9 (cp_L, TH-C1/C), every other pair ≤ 1.54e-10; mutation ≥ 3.66e-2 |
| S6 (3) | The strict xfail goes, in the same commit as the reference. Card `ofs-line07-f6gap-m3-reading` v2 and B8 (2): no change |

### 13.1 Facts

| # | What | Number |
| --- | --- | --- |
| 1 | STOP S6 (engineer 9): second-order differences C2 at P(1 ± 1e-5) over G1.7's 55 pairs | worst cp_L at TH-C1/C (1e4 Pa, 318.956 K) 1.211e-6; cp_L at W-101325 3.32e-8; every other pair ≤ 4.53e-9; mutation ≥ 3.66e-2. cp_L at TH-C1/C against the step r: 1e-6 1.38e-6, 1e-5 1.21e-6, 3e-5 8.44e-7, 1e-4 2.48e-7, 3e-4 6.36e-8, 1e-3 6.71e-7 (reproduced here to 3 digits) |
| 2 | The column's formation, each cp pair | the material layer's cp column is bitwise fl(cp_T · τ' + cp_P) from `evaluate_state`'s partials of that family at the point's (T, P), at all 10 cp pairs (A4 §12.2's formation). At TH-C1/C, LIQUID: cp_T 3.7634e-3 J/(mol K²), cp_P −4.2613e-8 J/(mol K Pa), τ' 1.955980521410664e-3 K/Pa |
| 3 | The exact derivative: S05's generator functions (`s05_reference.py`'s `saturation`, `psat`, `at_rho`; mpmath, 50 digits, no `openflowsheet` import), T_σ from `findroot` on psat(T)/P − 1, the along-σ derivative as (cp_p(T + δ) − cp_p(T − δ)) / (psat(T + δ) − psat(T − δ)), δ = 1e-20 T (truncation of order 1e-40) | **1e4 Pa**: T_σ 318.9563289239363978 K (served rel 5.8e-16); dcp_L/dP\|σ 7.3186037982232986772e-6 J/(mol K Pa), served column 7.31860379828809e-6, **rel 8.9e-12**; dcp_V/dP\|σ 5.4570874774787440846e-5, served 5.457087477478648e-5, rel 1.8e-14; τ' 1.9559805214106512994e-3 K/Pa. **101325 Pa**: dcp_L/dP\|σ 5.7168352356327244554e-6, served 5.716835235630349e-6, rel 4.2e-13; dcp_V/dP\|σ 2.0182974336001257834e-5, served 2.0182974336001408e-5, rel 7.4e-15. About 290 s and 190 s per state |
| 4 | The miss's anatomy: served cp minus S05's exact cp at P, P(1 + 1e-5), P(1 − 1e-5) (the test's doubles), and its share of C2's error, (e₊ − e₋) / (P₊ − P₋) / (dcp/dP\|σ) | TH-C1/C cp_L: +2.86e-13, −1.658e-12, +1.13e-13 J/(mol K) (the largest −2.20e-14 rel, about 117 ulp of 75.31); share −1.210e-6 against the measured 1.211e-6; the exact values' own C2 against the exact derivative 6.5e-11 (truncation). W-101325 β 0.25 cp_L: −3.7e-13, −1.05e-13, +2.80e-13; share −3.322e-8 against the measured 3.322e-8. cp_V at both states: every deviation ≤ 1.7e-14 J/(mol K) |
| 5 | Every G1.7 pair against D4 (§13.3), points P (1 + j r) | r 1e-3: worst 3.25e-8 (cp_L, TH-C1/C), next 7.25e-10. **r 2e-3: worst 4.68e-9 (cp_L, TH-C1/C), next 1.54e-10 (cp_L, W-101325, each β), every non-cp pair ≤ 5.97e-11 (v_V, TH-C1/C), Ḣ ≤ 1.08e-11.** Mutation against D4 at r 2e-3: min 3.66e-2 (Z_L, TH-C2/E), Ḣ's 0.999 to 1.42. For comparison, C2 over the 10 cp pairs: r 3e-4 worst 6.36e-8; r 1e-3 up to 6.71e-7 (cp_L, TH-C1/C) and 1.73e-7 (cp_V, TH-C1/C); r 3e-3 up to 5.83e-6 |
| 6 | The cp pairs' log-sensitivity along σ, \|d ln cp/d ln P\|σ = \|column\| P / cp | cp_L TH-C1/C 9.72e-4; cp_L W-101325 7.63e-3; cp_V TH-C1/C 1.56e-2; cp_L TH-C2/E 4.59e-2; cp_V W-101325 5.46e-2; cp_V TH-C2/E 0.120 |
| 7 | History independence: W-101325 β 0.25, both families' cp at P and P(1 ± 1e-5), each in a fresh process, opened in three orders (P₊, P₋, P; P, P₋, P₊; after β 0 and β 1 at P(1 + 3e-4)) | bitwise equal in all three |

### 13.2 S6 (1): the column is right; the reference was the limit

**The reference's error.** Let o(P) be an output along σ as the code serves it and e(P) its deviation from the exact
function. The second-order difference at relative step r is

    C2 = o'(P) + (e₊ − e₋) / (2 r P) + (r P)² o'''(P) / 6 + …

so, if the column is exact, C2's relative error is (e₊ − e₋) / (2 r P |o'|) plus truncation. In logarithmic form the
first term is (relative deviation of o) / (2 r |d ln o/d ln P|σ). For cp_L at TH-C1/C, |d ln cp_L/d ln P|σ is 9.72e-4
(fact 6, the smallest of the cp pairs: cp_L lies near its minimum along water's saturation line, which engineer 9 places
at about 308 K), so a relative deviation of 2.4e-14 between the two stencil points gives 2.4e-14 / (2e-5 · 9.72e-4) =
1.2e-6. That is the miss.

**What settles it, and why it is decisive.** A comparison of the column with an exact derivative has no noise term at
all, and S05's generator is an independent implementation of the same equation of state (mpmath at 50 digits, the
closed-form Helmholtz function, its derivatives by `mp.diff`, no code shared with the provider). A column defect large
enough to explain the miss would show there as ≥ 1e-6. It shows 8.9e-12 (fact 3). Fact 4 then accounts for the whole of
the 1.211e-6 by the served values' deviations (share 1.210e-6), with 6.5e-11 left for truncation: nothing remains for
the column. W-101325's 3.32e-8 decomposes the same way. Fact 2 adds that the column is the chain rule of the provider's
own partials, bitwise, and engineer 9 measured each partial against its own differences (cp_T 1.4e-8, cp_P 2.5e-8).

This falsifier was run here once, so the engineer does not run it. It is not registered: an along-σ derivative in
`s05_reference.json` would extend that generator's scope and its admission rule (OQ-19).

**The deviations.** At most 1.66e-12 J/(mol K) (2.2e-14 rel) over the six measured points, and history-independent
(fact 7), so they are a property of the served function at each P and not run-to-run noise. They are far inside any
value tolerance G1 asserts. What gives them their size (the liquid density root's or the property sum's rounding) is not
established and does not matter here (§13.9).

### 13.3 S6 (2): G1.7's reference, for every output

**Not an exception for cp.** §2.7 carried one output's floor (P7, measured on Ḣ) to eleven outputs (F16). A reference's
floor belongs to each output, through §13.2's formula, so the remedy is a reference whose noise share is small for every
output at G1.7's states, not a different rule for the output that failed. The reference for all 55 pairs is

    D4 = (8 (o_1 − o_−1) − (o_2 − o_−2)) / (12 r P),   o_j the output at P_j = fl(P · (1 + j r)),   r = 2e-3

Its noise share is |8 (e_1 − e_−1) − (e_2 − e_−2)| / (12 r P |o'|) ≤ 1.5 max|e| / (r P |o'|), and its truncation is
(r P)⁴ |o⁽⁵⁾| / 30. With fact 4's largest deviation the noise share at TH-C1/C, cp_L, is at most 1.5 · 1.66e-12 /
(2e-3 · 1e4 · 7.32e-6) = 1.7e-8; measured 4.68e-9 (fact 5), which is the reference's own error there because the column
is exact to 8.9e-12. Truncation is not visible at r 2e-3 on any pair: the pairs with the smallest noise share (Ḣ, cp_V)
read ≤ 1.2e-11. At r 1e-3 the noise bound is twice as large and the measured worst is 3.25e-8.

**The bound.** 1e-6 rel stays, as stated before engineer 9's run: margin 2e2 over the measured floor 4.68e-9 and 6.5e3
over every other pair. The smallest defect worth catching stays caught: omitting cp_P from cp_L's column at TH-C1/C is
5.8e-3 rel (fact 2's partials), omitting o_T τ' is ≥ 3.66e-2 (fact 5). A worst above 1e-8 is still reported first.

**The stencil's domain.** P (1 ± 4e-3) spans 9960 to 10040 Pa, 100919.7 to 101730.3 Pa and 199200 to 200800 Pa, inside
IAPWS-95's [611.65, 22038405.7] Pa and R134a's [962.75, 4053023.4] Pa by a factor ≥ 16. A point outside raises
`DomainError` (G1.9), so it would fail loudly, never skip.

**Alternatives rejected.** (a) A wider second-order step for cp alone: its best single step, r 3e-4, reads 6.36e-8 over
the cp pairs (margin 16), with truncation already 1.73e-7 at r 1e-3 on cp_V; a thinner margin and a per-output
exception. (b) The composed reference D_T · τ' + D_P: fact 2 shows the column is that composition bitwise, so it would
test the partials (which G1.7 does not claim) and not the column, and it needs metastable re-opens at constant T or P.
(c) S05's 50-digit derivative as G1.7's expectation: water states only, TH-C2/E uncovered, the generator's scope moved
(OQ-19). (d) Widening the bound or dropping TH-C1/C's cp: forbidden by the trial's rules.

### 13.4 Assertions (cite as F6GAP.A5.n)

| n | Assertion | Expected; tolerance and why | Falsifier |
| --- | --- | --- | --- |
| 1 | G1.7 as amended: the P column of each of the 55 pairs against D4 at r = 2e-3 | each ≤ 1e-6 rel; worst 4.68e-9 (cp_L, TH-C1/C), every other ≤ 1.54e-10 (fact 5), reproduced to 3 digits (fact 7: same code, `.venv` and platform give the same bits). A different digit is reported with both numbers; a worst above 1e-8 is reported first; above 1e-6 is a STOP | omitting o_P from a column (5.8e-3 rel on cp_L at TH-C1/C) |
| 2 | the mutation, against D4 | every pair misses by > 1e-2 rel; measured min 3.66e-2 (Z_L, TH-C2/E), Ḣ's ≥ 0.999 | the mutated column itself: within 1e-2 of D4, the reference could not tell o_T τ' from its absence |
| 3 | no case dropped, no xfail | `test_g1_7_p_columns_against_central_differences` collects the same 55 ids as at a724106c; with CoolProp installed all 55 pass, none xfailed, xpassed or skipped (`-rxXs`) | an xfail left in place; a removed parameter |

### 13.5 What the next engineer does first, in order

Environment as A4 §12.7 (thread pins 1, the main `.venv` on `PATH`, `PYTHONPATH=src`, `--basetemp` under
`~/.cache/line07/pt/`). No `src/` is touched, so no codehealth diff, no pin and no generator `--check` beyond B8's
sweep.

1. **The test edit** in `tests/f5/test_f6gap_gap1.py`, G1.7 only. A named step `P_STEP: Final = 2e-3`. `_p_stencil`
   re-opens the XP point at `p * (1.0 + j * P_STEP)` for j in (−2, −1, 1, 2) (that expression, so that fact 5's numbers
   reproduce bitwise) and returns the four evaluations; the test forms `(8.0 * (o[1] - o[-1]) - (o[2] - o[-2])) /
   (12.0 * P_STEP * p)` as the reference, judges the column and the mutation against it, and keeps `P_REL = 1e-6`,
   `MUTATION_REL = 1e-2`, the mutation's definition and the per-pair print. `_p_case`'s strict xfail is removed (the
   parameter list becomes the plain product of cases and items). The docstring cites A5 and quotes fact 5. Acceptance:
   A5.1 to A5.3, and the whole module `tests/f5/test_f6gap_gap1.py` passes.
2. **The record.** A DECISION in `docs/F6GAP_DECISIONS.md` (S6 ruled by A5: the edit, the worst, the mutation minimum,
   the collected count), and STOP F6GAP-S6 marked ruled by A5.
3. **Commit** `F6GAP: G1.7 against the fourth-order difference at r 2e-3 (rulings A5 13.3)`, then the checkpoint
   (`docs/CAP2_CHECKPOINT.md`: S6 closed by A5).
4. **Then the orchestrator's order** (paydown (2), the candidate, B3 re-run). B1 maps G1.7 as amended by A5 and A5.1
   to A5.3 at the candidate (OQ-18).

A miss on any acceptance line is a STOP, with the numbers, to the orchestrator. It is never a widened tolerance, another
step chosen after the run, or a dropped pair.

### 13.6 Cards and B8

- **Desk card `ofs-line07-f6gap-m3-reading`, version 2** (`docs/briefs/F6GAP-S12-card.md`): no change. A5 moves no F0
  row and touches neither the 13-row re-pin nor the M3 reading.
- **B8 (2) of `docs/briefs/CAP-PILOT-2.md`**: no change. A5 moves no pin, digest, registry entry or catalogue row; the
  edit is a test's reference. B8 (1)'s sweep sees no changed generator.
- **B1**: reads G1.7 as amended by A5 and maps A5.1 to A5.3. An orchestrator's note, not a text change.

### 13.7 Open questions (A5)

| Id | Question | Needs | Default |
| --- | --- | --- | --- |
| OQ-18 | Does G1.7 at the candidate (after paydown (2)) print fact 5's numbers? | fact: B1's run at the candidate | yes: paydown (2) is bit-identical and outside the material layer. A different digit is reported; above 1e-6 is a STOP |
| OQ-19 | Should S05 register along-σ derivatives of the water o_p, so that G1.7's columns at the water states are also compared with an independent implementation? | the design lane's preference, after 0.7.0 | no in F6GAP: fact 3 decides S6 once, and G1.7 is a consistency check of column against values, which A5 makes sound |

### 13.8 Findings (A5)

- **F16 (this document's method).** §2.7 G1.7 quoted one output's measured floor (P7, Ḣ) for eleven outputs. A
  difference reference's floor is per output, through (relative deviation) / (r |d ln o/d ln P|), and is worst where
  the log-sensitivity is smallest (fact 6 spans 9.72e-4 to 0.120 over the cp pairs alone). Rule: a derivative assertion
  over several outputs quotes a floor measured on the output whose log-sensitivity is smallest at its states. It is the
  companion of F14: F14 asks where a claimed zero is formed, F16 where a claimed floor was measured.
- **F17 (what the falsifier showed beyond S6).** The water cp columns agree with S05's 50-digit derivatives to 8.9e-12
  and better (fact 3), a stronger statement than G1.7 makes. It is a diagnostic, not registered (OQ-19).

### 13.9 What A5 does not establish

- That the columns are right at TH-C2/E (R134a) against an independent implementation: G1.7 there is a consistency
  check of column against the served values. S07 holds CoolProp's values, not their derivatives.
- That D4 at r = 2e-3 has fact 5's floor at other states, in particular near an extremum of an output along σ (water's
  cp_L near 308 K), where |o'| tends to 0 and no relative bound holds. No G1 state is there; a state added near one needs
  its own measured floor (F16).
- What sets the served cp_L deviations' size, or how they vary between the measured points (engineer 9's r 1e-6 reading,
  1.38e-6, is not 10 times the r 1e-5 one, so they are not white at that scale). Fact 4 measures them at three points per
  state only.
- That the PH and PS routes' P columns are right; G1.7 covers the β/P point only.
- Validation against data. Fact 3 compares two implementations of IAPWS-95; it is numerical verification, not
  empirical validation.
- A5 changes no ADR text, no tool, no generator and no registered value, and builds nothing.
