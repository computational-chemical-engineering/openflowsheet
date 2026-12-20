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
| 4 | exactness | at +0.0: the C2H5OH column of T's row `== 0.0`; at 1e-300 and 1e-12: served as three-component points, that column finite with \|·\| > 1e2 (measured ≥ 6.4e2, P13); T(+0.0) within 1e-12 rel of T(1e-300); −0.0: `repr` of the result bitwise +0.0's | any threshold ≥ 1e-300 reads 0.0 at a trace |
| 5 | rows at Z1, Z2 (+0.0) | T's columns n_CH3OH, n_H2O, S, P and the phase-amount rows against second-order central differences of re-flashed PS points (C2H5OH held at +0.0, relative step 1e-5): worst ≤ 1e-6 rel, quoted; every row finite; Σ_p ∂n_p,c/∂n_c of a present c = 1 within 1e-12. Floor 9.9e-9 at the same step (P12; 3.5e-7 at 1e-6 is roundoff); G5's 1e-6 precedent | a present component's column dropped with the absent one's |
| 6 | the refusal kept | the stub delegate of `tests/f5/test_delegated_face.py` (refuses `derivative_singular` for every n-derivative at a zero amount): the PS point refused exactly `construct_unavailable(flash:PS:zero_amount, design-lane)`; no NaN row returned | silence as success |
| 7 | control | full support PS point: `repr` digest bitwise unchanged; R4's PH test and `test_delegated_route.py`'s PINS unchanged; F0 PASS; S11 GP suites unchanged | a moved existing byte |
| 8 | certificate | a claim at Z1 (the PS point's own): VERIFIED rows as at a full-support point; the claim with 1e-6 mol/s C2H5OH added to the vapour (about 32× `KIND_TOLERANCE["molar_flow"]`, 3.1e-8 mol/s) fails `balance` | an absent component skipped by the checks |
| 9 | trial | in the end measurement GP-M1's std leg is VERIFIED and its converged S2 C2H5OH amount is bitwise +0.0 (recorded); GP-M2's std leg is not refused `flash:PS:zero_amount` | — |

### 3.5 Dependencies

Not a CH07 build: `thermo/wilson_ig_v2.py`, `methods/delegated_face.py` (docstring), `phase/flash.py`, the tests named
above. It needs no present-set logic of `phase/multiphase.py` (§3.2 item 4); the STOP there is the only path to a CH07
dependency. It touches `phase/` (in `COMPILER_MODULES`): `COMPILER_SHA256_PIN` moves by construction, re-pinned.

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
