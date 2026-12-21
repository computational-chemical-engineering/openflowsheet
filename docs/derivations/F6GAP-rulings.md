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
| 4 | values at W-450 | per-phase h (the empty slot's too, read `raw`) within 1e-12 rel of S05's h_L, h_V; Ḣ/n within 1e-12 rel of `enthalpy_flow_per_mol` at β 0, 0.25, 1; the empty slot's `amount_weighted("h")` bitwise +0.0. Measured 1.3e-15, 3.0e-16 (P2) | E1 or E2 missing (a dormant refusal, a −0.0) |
| 5 | rows of §2.2's table | every entry of T, n_V, n_L and each o_p's n and β columns bitwise as written; T's P column bitwise τ' | a β-dependent T, a lever with dT/dβ ≠ 0 |
| 6 | **the edge column**: ∂Ḣ/∂β at W-450, β 0, 0.25, 1 | within 1e-12 rel of `beta_column_per_mol` (36485.40701250152…, the same at all three β: linear); the empty slot's `amount_weighted("h")` β column = n h_inc within 1e-12 rel. Floor: one subtraction of P2's values (1.1e-15) | the empty slot inactive (D6's +0.0 derivative): −h_L at β 0 (rel 1.37), h_V at β 1 (rel 0.37); generator claim |
| 7 | P columns of Ḣ and each o_p at W-101325, TH-C1/C, TH-C2/E, β 0, 0.25, 1 | against second-order central differences of points re-opened at P(1 ± 1e-5): worst ≤ 1e-6 rel, quoted; a worst above 1e-8 is reported first. Floor 4.5e-9 (P7; Tsat's own 4.7e-10, P6); 1e-4 is truncation-, 1e-6 roundoff-dominated | mutation: o_T τ' omitted must fail by > 1e-2 rel (estimated > 0.9 at every listed state from c_p τ' against P7's totals) |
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

   **What must not move.** F0 M1 (50), M4 (61), M5 (61), M7 (52), M8 (105); the other 56 M2 and M3 rows, 83 M6 keys,
   41 M9 files and M6's run trails; any `constants_sha256`; every other `m6-identity.json` member; `registry/builtin/*`.
   A served-surface digest may move only through `registry_sha256`, and is then registered by the `without_<pkg>`
   pattern (OQ-7). Anything else is a STOP with the report.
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
   the consumers. The 18 f0 tests must now pass. If they do not, it is a STOP with the failing ids.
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
