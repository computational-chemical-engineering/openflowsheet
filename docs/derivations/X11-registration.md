# X11-registration: component data, the 0.7 rest (regression and the estimated flag)

Design lane, `specifier`, 2026-12-17. Branch `wp/X11` (base d9afa91f). Brief `docs/briefs/LINE07-X11-spec.md`.
Reference values: `benchmarks/x11/reference.json` and the fit tables `benchmarks/x11/tables/*.json`, both written by
`docs/derivations/scripts/x11_reference.py` (`--check`, 19 claims; CoolProp 8.0.0 and mpmath 1.3.0 at generation time
only). Assertion ids `X11.F<n>` (fit values and identity), `X11.R<n>` (refusals), `X11.E<n>` (the estimated flag,
exposure, identity). Decisions `X11-S-<n>` in `docs/X11_DECISIONS.md`; register entries R-1105 to R-1110.

## 0. Authority and scope

This registration is the authority for X11 rest in the 0.7 line (ADR 0056 Amendment 1 row X11; roadmap "### 0.7",
"X11 rest: data fetchers, regression, estimation flagged as estimated"; card `ofs-line07-scope` B; FB-07; R-926,
R-706). It builds on ADR 0061 (F3, Accepted, R-1050) as written: records v2, D2 identity, D4 provenance, D8 store, D11
rights, D12 importers, D13 operations. It amends nothing by itself; the ADR text it needs is in section 10, Status
Proposed, for one card. Where it rules on a semantic question an earlier package left to the design lane (W3's
DECISION W3-WO5-1, "for the design-lane batch"), it says so (X11-S-3).

What it fixes: which parts of X11 rest are 0.7 and which 0.8 (1.1); how W3's "derived" maps onto D4 (1.2); the
semantics and identity of a fit (1.3); how an estimated value is flagged (1.4); the one new operation (1.5); the
offline and replay rules every later fetcher inherits (1.6); the registered cases, references, tolerances and
numbered assertions (sections 2 to 7); the work orders (section 12).

## 1. Decisions, each with its argument

### 1.1 Scope for 0.7.0 (X11-S-1)

**In 0.7:** (a) **regression**: a deterministic fit of the `cp_ig_poly4_theta` correlation to a table of (T, c_p)
points, written as a `derivation: fitted` entry with hashed inputs, reachable on all four transports as the operation
`fit_record` (1.3, 1.5); (b) **the estimated flag**: a run that reads an entry of origin `estimated` says so in its
evidence, and a record search shows each record's origins (1.4); (c) **the semantics** of 1.2 and 1.6, which cost
nothing to build and which W3 and every later fetcher or estimator need settled.

**To 0.8:** (d) group-contribution estimation (Joback or another named method); (e) web fetchers (NIST WebBook,
PubChem, ThermoML); (f) core record ids for X17's quantities (V_c, dipole moment, Lucas Q); (g) fits of other forms
(`ln_psat_abcd_theta`), weighted or relative objectives, fits from record inputs, k_ij regression.
*(Note, 2026-12-30: none of these is in 0.8. (d) is in 0.9 by card `ofs-08-tx-merge` A, (e) to (g) by card `ofs-08-x11-rest` A; "0.8" for them below reads "0.9".)*

**Argument.** Judged against the 0.7 consumers:
- **Seider VCM (W3)** needs T_c, P_c, ω and c_p^0 for five components. They exist on `wp/W3` as the legacy profile `w3`
  (`benchmarks/w3/components.yaml`, imported by `records/legacy_profiles.yaml` profile `w3`, DECISION W3-WO5-1), from
  CoolProp 8.0.0, "none estimated". W3 needs from X11 the provenance ruling (1.2) and an independent reproduction of
  its c_p^0 fit; section 2.2 gives both. It needs no estimator and no fetcher.
- **X17** defers "core record ids on component records and fetchers" to X11 in 0.8 (X17 registration :44-52, :66-72):
  (e) and (f) wait with it.
- **X09** needs no X11 data (`pr_kij` only). **PrISMa** fits no isotherm model; a Langmuir fit for its uncertainty is
  its own (`docs/briefs/PrISMa-scoping.md:75-84`), and a Langmuir form is not a registered correlation form.
- So **no 0.7 consumer needs an estimator or a fetcher.** Each is a sizable build with its own obligations: an
  estimator needs a cited group table transcribed and an oracle fixture, and its estimates of formation enthalpy reach
  Constants, which the run evidence does not read yet (section 11); a fetcher needs the offline test harness and a
  rights row per web source. Building either without a consumer is the "weight dragged along" the user named
  (2026-12-16). The regression is different: c_p^0 fitting is the live case (W3's reference generator does it by hand,
  `docs/derivations/scripts/w3_vcm_reference.py` `derive_data`), and R-926 names `fit` among the agent operations.
- **The flag is in 0.7 although no estimator is**, because estimated data can already enter today: `register_record`
  accepts a record of origin `estimated` (D12 user file, `defaults.origin`), and Q9.A7 makes a fit of estimated inputs
  estimated. Without (b) such a value flows into a solve unmarked.

Dropping (d) and (e) from 0.7 narrows a scope the user signed (card `ofs-line07-scope` B kept "X11 rest" whole).
That is the user's call: open question Q1 (section 9), default as above, with the estimator work order ready (WO6).

### 1.2 What W3's "derived" is in D4's vocabulary (X11-S-2)

"Derived" is not an origin and no origin is added. D4 has two axes: **origin** (⊆ {measured, computed, estimated,
synthetic}: what kind of knowledge the cited source holds) and **derivation** (direct | fitted | generated: the step
from the cited source to the stored value; "a derivation inside the source belongs in `note`", D12). W3's "derived"
is a statement about the second axis only. Mapped value by value, as W3-WO5-1 did, with one correction (1.2a):

| W3 value | origin | derivation | inputs | why |
| --- | --- | --- | --- | --- |
| M (CoolProp's molar mass) | {measured} | direct | — | as D12 classifies s07's molar masses |
| T_c, P_c (the EOS critical point, rounded to 0.001 K, 100 Pa) | {measured} | direct | — | as m01's EOS critical point; rounding is a presentation step, named in `note` |
| ω (by definition, −log10(P_sat(0.7 T_c)/P_c) − 1 on the EOS) | {measured} | generated | — (`fit_inputs_unhashed`) | a stated formula on source values, as s10's Δf h° from NASA-7 |
| b_0..b_4 (least squares to the EOS ideal-gas part, 240-800 K) | **{measured}** | fitted | — (`fit_inputs_unhashed`) | as s10's vapour pressure fitted to the same CoolProp 8.0.0 EOSs |

**(1.2a) The c_p^0 origin is {measured}, not {computed} (X11-S-3, the ruling W3-WO5-1 asked for).** D12's rule, as the
W1 P1 review confirmed it (ruling 1): "A value read from, or evaluated with, a reference EOS has origin {measured}."
The b_k are evaluated with five reference EOSs (Smukala 2000; Thol 2015, 2018, 2021, 2022). W3-WO5-1 chose {computed}
by analogy with m01's `ideal_gas_cp`, but that entry's source is NASA TM-4513, a table of statistical-mechanical
values, whose origin is {computed} because of what the source is. Origin classifies the cited source, not the
history of the data inside it: whether an EOS author fitted its ideal-gas part to spectroscopic statistics or to
zero-pressure speed-of-sound measurements is inside the source and belongs in `note`. Taking {computed} here would
give a value fitted to one CoolProp EOS a different origin from s10's value fitted to another, by who wrote the
profile. The brief's "nearest is {computed}" is therefore not adopted. No D12 text changes and no record on `main`
moves (main has no record with an `ideal_gas_cp` from an EOS); the change is W3's (finding X11-FD1, section 9).

### 1.3 The fit: semantics and identity (X11-S-4)

**The table** (`openflowsheet-fit-table-v1`), a closed JSON object:

    {"table_format": "openflowsheet-fit-table-v1",
     "variable": {"name": "T", "kind": "temperature", "unit": "K"},
     "result":   {"kind": "molar_heat_capacity", "unit": "J/(mol K)"},
     "points":   [[T_1, c_p,1], [T_2, c_p,2], ...]}

Every T and c_p a finite JSON number with T > 0 and c_p > 0; 1 to 10000 points (`N_MAX`); duplicates allowed (a
measured table may repeat a temperature). Units are the kinds' SI units (`schemas/units.json`); no conversion is done.

**Normalisation and identity.** The table is normalised by sorting `points` ascending by (T, c_p), keeping duplicates.
Its identity is `table_sha256 = document_sha256(normalised table)` (ADR 0002 D3 canonical JSON). A table file in the
repository is stored as exactly those canonical bytes (no trailing newline), so D4's "SHA-256 of the file's
LF-normalised bytes" and the document SHA are the same number (generator claim C9). A permuted table has the same SHA.

**The fit.** With θ_i = T_i / 1000 taken exactly (the rational T_i/1000 of the binary64 T_i) and R = 8.31446261815324
J/(mol K) taken as that **exact decimal** (D4's "exactly"; not the binary64 nearest to it), the coefficients are the
exact minimiser

    b* = argmin_b Σ_i ( c_p,i / R − Σ_{k=0}^{4} b_k θ_i^k )²       (unweighted least squares on c_p/R, "ols")

computed in exact rational arithmetic (normal equations, Gauss-Jordan on `fractions.Fraction`; the 5×5 system is
nonsingular whenever the table has at least 5 distinct T). The stored double is:
- `rounding: null`: `float(b*_k)`, the correctly rounded binary64 of the exact value;
- `rounding: {decimals: d}` (0 ≤ d ≤ 15): `float(round_half_even(b*_k · 10^d) / 10^d)`.

Because every step is exact and the final conversion is correctly rounded, **the same table gives the same bits on
every IEEE-754 platform**, and so the same record SHA. A binary64 least-squares solver does not: LAPACK `gelsd`
through numpy misses the exact answer by 98 to 42 400 ulps on the registered tables (section 4). The cost is small:
4 ms for 57 points, 0.51 s for 10000 points of full-precision random data (measured, TR09) (0.885 s on 2026-12-22, best of 3).

**Residual statistics**, with r_i = c_p,i − R Σ_k b_k θ_i^k evaluated exactly with the **stored** doubles b_k:
`max_abs = float(max_i |r_i|)` (J/(mol K)), `max_rel = float(max_i |r_i| / c_p,i)`, `rms = math.sqrt(float(Σ_i r_i² /
n))` (two correct roundings, so deterministic).

**The written entry** (added to the base record, or replacing its `ideal_gas_cp` entry of phase `ig`):

| Member | Value |
| --- | --- |
| `property`, `phase`, `form` | `ideal_gas_cp`, `ig`, `cp_ig_poly4_theta` |
| `coefficients` | `{b0..b4}` as above |
| `validity` | `{"T": [T_min, T_max]}` of the table: a fit claims nothing outside its data |
| `uncertainty`, `meaning`, `note` | `null` (a fit residual is not a data uncertainty) |
| `provenance.origin` | the request's `origin`, sorted (D4: a fitted entry carries the origin of its inputs; a table carries none of its own, so the caller states it, and Q9.A7 applies: estimated inputs give an estimated entry) |
| `provenance.derivation` | `fitted` |
| `provenance.source` | the request's `source.id`; the record's `sources` gains that entry |
| `provenance.inputs` | `[{"scheme": "file", "sha256": table_sha256, "path": null}]`: never empty, so never `fit_inputs_unhashed` |
| `provenance.transformation` | the canonical JSON text of `{"fit_format": "openflowsheet-fit-v1", "objective": "ols", "n_points": n, "rounding": null \| {"decimals": d}, "residuals": {"max_abs", "max_rel", "rms", "unit": "J/(mol K)"}}` |

`path` is always `null`: where a table is kept is not identity (D2 already treats `local_path` as volatile), and the
same data fitted from a file and from an inline request then give one SHA. The repository's tables are found through
`benchmarks/x11/reference.json` (`cases.<id>.file`).

**The record.** The fit takes a base record (a `component` record in the project store stack) and returns a new record
equal to the base except: the entry above added or replaced; `sources` gains the request's source (an identical
existing entry is reused; a different entry under the same id is `invalid_request`); `volatile` is
`{"adapter_version": <openflowsheet version>}`. Nothing else changes; a source the replaced entry used stays in
`sources` (removing it would make the result depend on a scan the caller cannot see). The new record goes through
D2's normaliser and D7 and is stored (D8). **Identity:** the record SHA is a function of (base record, normalised
table, form, rounding, origin, source) only; **two fits of the same data with the same request give one SHA**, and a
repeated call returns `created: false`.

**Refusals, in this order** (the first that applies is returned; no record is written): request shape and the
property/form pair, `form` having to be the property's form in D4's core table (`invalid_request`); unknown base (`not_found`); base not a `component`, or the base carries
`legacy` or a `legacy.` source (`invalid_request`, resp. `reserved_namespace(legacy)`, ADR 0060's code, as D11 would
refuse the result); a form other than `cp_ig_poly4_theta` (`fit_form_unsupported(<form>)`); the table
(`fit_table_invalid(<pointer>)`, the first failing JSON pointer into the **submitted** table, checked in the order
`/table_format`, `/variable`, `/result`, `/points` (count), then each point by index, T before c_p; a member the
format does not define is reported at its own pointer); fewer than 5
distinct T (`fit_data_insufficient(<distinct>, 5)`); then D7's errors on the result.

**Why a legacy base is refused** rather than silently re-sourced: the result would name a `legacy.` source outside the
importer, which D11 refuses; stripping it would change the record's other provenance behind the caller's back. A user
who wants c_p on a CoolProp (s07) record registers a non-legacy copy under their own source first (the catalogue's
`action` text says so). Revisit in 0.8 if it proves a nuisance.

### 1.4 The estimated flag at every surface (X11-S-5)

| Surface | 0.7 behaviour | Built by |
| --- | --- | --- |
| Record view (`get_record`) | unchanged: the record carries `provenance.origin` on every entry and Constant | exists (F3) |
| Record search (`search_records`) | each `RecordPage` item gains `origins`: the sorted union of `provenance.origin` over the record's entries and Constants (`molar_mass`, `formation[].h/.s`, `transitions[].h/.s`; a parameter set's entries) | WO3 |
| Solve report (`run-evidence.json`, ADR 0067 D6) | the validation class already lists each (component, entry) read with its origin; `notices` gains `estimated_data_read(<component>, <entry>)` once per validation row whose origin contains `estimated`, merged with D9's notices and sorted by (code, params) | WO3 |
| Certificate, verdict, `RunResult` | **unchanged**: no data origin moves a verification verdict or an identity (D14, Q9.A4); the notice is evidence, not verification | — |
| Stream table | a v2 bundle's stream table is refused `unsupported` today (ADR 0068 line note); the v2 stream table amendment must carry the flag (obligation, section 11) | later |
| MCP, HTTP, CLI | the same documents on all four transports (rule C1); no transport-specific rendering | — |

**Does a solve that consumes an estimated value carry a finding?** Yes, the notice above, and only as a notice: an
estimated parameter does not make a computation wrong, it makes its validation weaker, which is what the validation
class reports. Entries are what `MaterialModel.entries_read` returns; an estimated **Constant** (a molar mass, a
formation enthalpy) read by a run is shown by search and the record view but not by the run notice in 0.7
(section 11; the 0.8 estimator must close this, because Joback estimates Δf h°).

### 1.5 Operations (X11-S-6): one, `fit_record`

| Operation | Right | HTTP | Request | Response |
| --- | --- | --- | --- | --- |
| `fit_record` | `draft` | `POST /v1/records/fit` | `{record_sha256, property, form, table, origin: [...], source: {id, version, citation, licence_stated?, url?}, rounding?: null \| {decimals}}` | `RecordRegistrationResult {results: [{record_sha256, created, findings}]}` (one result; the existing frozen type) |

MCP tool `fit_record`; CLI `openflowsheet records fit --request <file.json>` (the request document, as the HTTP body;
DECISION X11-S-8). One T07 audit row per call, as `register_record`. Idempotent by content, as `register_record`.
**Why an operation and not a mode of `register_record`:** a fit computes; a registration stores what it is given.
Folding them would make `register_record`'s request a union of three shapes and hide the one verb (R-926: "fit") an
agent looks for. **Why not `estimate_record` or `fetch_record` now:** no 0.7 implementation exists behind them, and an
operation that can only answer "unsupported" is surface without capability (1.1). Each arrives with its 0.8 package
through the same pattern (ADR 0061 "What each unblocks": "X11 rest's `fetch` and `fit` follow the same operation
pattern").

### 1.6 Offline and replay (X11-S-7): the rules a 0.8 fetcher inherits, and what holds now

1. **Identity is parsed content** (D2): every network fact (`retrieved_at`, request, response status and headers,
   host, duration) goes into D2's closed `volatile` set and moves no SHA. A fetched record cites its source by its
   published release in `sources.<id>.version`, never by a fetch time.
2. **Replay never fetches.** A run resolves a fetched record by SHA from the store stack (D8, D10); a SHA not in the
   stack is `data_unavailable(<sha>)` (existing code). No path re-fetches on a miss. This holds today for every record
   and needs no change; a fetcher must not add one.
3. **CI never opens a network connection.** A fetcher is split into a transport (injected) and a pure parser. CI tests
   the parser on recorded responses committed under `tests/fixtures/x11/recorded/<source>/` with the request that
   produced each and its SHA-256; the default transport refuses unless the caller opts in explicitly. The 0.8 package
   writes the repository's first CI network policy with it.
4. **A failed fetch is a typed result** (`source_unreachable`, `source_response_invalid`; 0.8 catalogue), never an
   empty success.
5. **Rights before embedding.** A web source gets a rights row (D11) before any of its records is embedded in a
   bundle; until then its assessment is `unknown` and F8 references its records by SHA.

The fit (1.3) obeys these already: no network, inputs by SHA, replay reads the stored record and never refits.

## 2. The registered cases (tables in `benchmarks/x11/tables/`; why each is in the list)

### 2.1 Synthetic (known answer)

- **S1 `s1-exact`**: 17 points, T = 200, 250, ..., 1000 K; c_p = R Σ b_k θ^k with b = (3.5, −1.25, 2.0, 0.75, −0.5)
  evaluated at 50 digits and rounded to binary64. The known answer: the 6-decimal fit returns b exactly (C10); the
  unrounded fit is within 3.4e-15 relative of b but not equal to it (the table's rounding; C11). Registered **because
  its residual vanishes** (max_rel 6.6e-17, C12), against S2 where it does not. Every coefficient non-zero, both signs
  (C17), so a dropped term or a sign error moves a value.
- **S2 `s2-perturbed`**: S1's grid with c_p,i multiplied by (1 + 10⁻³·(−1)^i), i the ascending index. The alternating
  pattern is not representable by a quartic, so the residual does not vanish (max_rel 1.16e-3, C13) and the answer
  depends on the objective: relative weighting moves b by up to 109 %, interpolation through five points by 1.09e4,
  dropping the last point by 1970 % (section 4). It is the case that tells OLS from its look-alikes.

### 2.2 Seider VCM (the live case: CoolProp 8.0.0's ideal-gas part, reproduced against W3)

`seider-<c>` for c ∈ {C2H4, Cl2, EDC, VC, HCl}: 57 points, T = 240, 250, ..., 800 K (W3 registration section 3),
c_p,i = R · (c_p^0/R)_EOS(T_i) at 50 digits, rounded to binary64, where (c_p^0/R)_EOS = 1 + a + Σ_k n_k (t_k τ)²
e^{t_k τ}/(e^{t_k τ} − 1)², τ = T_r/T, from the fluid's CoolProp JSON `alpha0` (`IdealGasHelmholtzLogTau` a,
`IdealGasHelmholtzPlanckEinstein` n_k, t_k; the other terms present, `Lead` and `EnthalpyEntropyOffset`, carry no
c_p, C2). Independent checks in the generator: CoolProp's own `cp0molar()/R_eos` equals the 50-digit terms to 1.4e-15
or better at all 57 points (C6), which confirms the term set; the 6-decimal fit equals W3's registered b_k (W3
registration section 3, its table, computed by W3's 40-digit LU route on 50-digit data, not on this binary64 table)
for all 25 coefficients (C15); max_rel prints as W3's three-figure values (C16).

**Note on R.** The tables hold R_SI times the EOS's dimensionless c_p^0/R, so the fit returns the EOS's c_p^0/R
(W3's convention). CoolProp's dimensional c_p^0 uses each EOS's own gas constant and differs from these tables by
R_eos/R_SI − 1 = 5.70e-6 (C2H4, R = 8.31451), −3.39e-7 (Cl2, HCl), −6.23e-8 (EDC), −1.8e-11 (VC): at least 200 times
below each fluid's own fit residual (the closest, HCl: 3.39e-7 against 6.93e-5); recorded, not asserted.

Why these five: they are the consumer's data; the magnitudes reach 174 with alternating signs (EDC), so cancellation
makes a binary64 solver miss by up to 2.2e4 ulps (VC), which is what separates an exact implementation from an
approximate one; and they span residuals from 6.9e-5 (HCl) to 4.3e-3 (C2H4).

## 3. Reference values (`benchmarks/x11/reference.json`, key `cases`)

Per table: `file`, `table_sha256`, `n_points`, and for `fits.none` and `fits.decimal6`: `coefficients` (b0..b4,
binary64 as JSON numbers), `residuals` (max_abs, max_rel, rms), `validity_T`, `transformation` (the exact text), and
`margin` (section 4). Printed here for reading; the JSON governs.

| Table | rounding | b0 | b1 | b2 | b3 | b4 | max_rel |
| --- | --- | --- | --- | --- | --- | --- | --- |
| S1 | 6 | 3.5 | −1.25 | 2.0 | 0.75 | −0.5 | 6.58e-17 |
| S1 | none | 3.5 | −1.2500000000000009 | 2.0000000000000013 | 0.7500000000000009 | −0.5000000000000017 | 8.73e-17 |
| S2 | 6 | 3.524948 | −1.457482 | 2.596491 | 0.038927 | −0.200226 | 1.158e-3 |
| C2H4 | 6 | 3.781088 | −7.703250 | 63.428583 | −85.130455 | 37.758185 | 4.266e-3 |
| Cl2 | 6 | 2.667442 | 8.501385 | −16.892690 | 16.150081 | −6.003375 | 2.637e-4 |
| EDC | 6 | 13.187508 | −42.705040 | 151.872170 | −174.407706 | 69.608137 | 7.045e-4 |
| VC | 6 | 1.463623 | 17.875243 | 0.894533 | −19.211839 | 11.611304 | 1.744e-3 |
| HCl | 6 | 3.435371 | 0.759163 | −3.022544 | 4.827475 | −2.227201 | 6.933e-5 |

`refusals` R1-R6 carry the refusal inputs and the expected code and params (section 6).

## 4. Floors (measured; `reference.json` `seider`, `sensitivities`, each case's `margin`)

- **Exact against 80-digit:** the Fraction route and an mpmath LU route at 80 digits agree to better than 1e-60
  relative on every coefficient (C3). The implementation's floor is therefore **zero**: it computes an exact value and
  rounds once.
- **Rounding margins:** every unrounded registered coefficient lies at least 1.5e-20 relative (C2H4) from a binary64
  rounding midpoint, and every registered residual statistic more than 1e-40 (C4, C5); so any implementation exact to
  1e-40 (mpmath at 50 digits included) gets the same bits. Every 6-decimal coefficient lies at least 5.09e-8 (EDC) from
  a decimal rounding boundary, while the binary64 table moves b by at most 4.6e-13 against W3's 50-digit data: a
  ratio of 1.1e5 at the closest (EDC); C7 asserts more than 1e3 per fluid.
- **CoolProp cross-check:** `cp0molar()/R_eos` against the 50-digit terms, worst 1.39e-15 (EDC) (C6).
- **What a wrong implementation changes** (`sensitivities`): binary64 `numpy.linalg.lstsq` 98 (HCl) to 42 400 (S2)
  ulps from the exact answer; R taken as binary64 instead of the exact decimal changes 1 to 4 of the 5 stored
  coefficients in every table; relative weighting 1.9e-3 (HCl) to 4.07 (VC) relative; interpolation through the first five points 2.16 to
  1.09e4; dropping the last point 1.85e-2 to 19.7 (S1 excepted throughout: an exact quartic is returned by every
  objective, which is why S2 exists).

## 5. Tolerances

| Quantity | Tolerance | Floor | Smallest error worth catching |
| --- | --- | --- | --- |
| Coefficients, residual statistics, `validity_T` | **bitwise** (`==` on binary64) | 0: exact arithmetic, one correct rounding (margins ≥ 1.5e-20 rel, section 4) | R as binary64: ≥ 1 coefficient changed in every table; binary64 lstsq: ≥ 98 ulps; any wrong objective ≥ 1.9e-3 rel |
| `transformation` text, `table_sha256`, record SHA equalities | byte-exact | 0 | any bit of any coefficient or statistic |
| Seider vs W3's b_k | exact equality with W3's 6-decimal values | margin 5.09e-8 vs data effect 4.6e-13 | a coefficient off by one in its sixth decimal (1e-6) |
| Seider max_rel vs W3 | equal at 3 significant figures | — | a residual computed with unrounded b or relative to the wrong y |
| Codes and params | exact | — | any other code, a code with a number written, a record written beside a refusal |

**Why bitwise and not a relative tolerance:** a coefficient is identity (it is inside the record SHA), and the
operation promises one SHA for one request on every platform. A tolerance would admit a binary64 solver whose bits
differ by platform and so whose record SHA does; that is exactly the defect the bitwise check exists to catch, and the
measured floor of a correct implementation is zero.

## 6. Refusal codes (new catalogue entries; `messages/catalogue/records.yaml`)

| Code | Kind (MSG) | Params | When |
| --- | --- | --- | --- |
| `fit_form_unsupported` | not supported | `form` | any form but `cp_ig_poly4_theta` (0.7) |
| `fit_table_invalid` | input | `pointer` | the table violates 1.3 (first failing pointer into the submitted table) |
| `fit_data_insufficient` | input | `distinct`, `required` | fewer distinct T than coefficients (5) |
| `estimated_data_read` | notice | `component`, `entry` | a run read an entry of origin `estimated` (1.4) |

Each with what, why and action (the MSG standard); `fit_form_unsupported`'s action names 0.8 for other forms;
`fit_table_invalid`'s explains the SI units and the 10000-point limit. A legacy base is refused with ADR 0060's
existing `reserved_namespace`, whose text is not changed; the copy-first route is stated in `fit_record`'s operation
description (HTTP and MCP descriptions).

## 7. Assertions

| Id | Assertion | Expected | Tolerance | Failure means |
| --- | --- | --- | --- | --- |
| X11.F1 | S1 known answer: the 6-decimal fit returns (3.5, −1.25, 2.0, 0.75, −0.5); the unrounded fit equals `cases.s1-exact.fits.none` and is not the truth | JSON; truth | bitwise | failure |
| X11.F2 | S2 and the five Seider tables, both roundings: coefficients, residuals, `validity_T`, `transformation` | JSON `cases.*.fits.*` | bitwise; byte-exact | failure |
| X11.F3 | Seider: the 6-decimal coefficients equal `float()` of W3's printed b_k (`seider.<c>.w3_b`), all 25; max_rel at 3 s.f. equals `seider.<c>.w3_max_rel` | W3 registration section 3 | exact; 3 s.f. | failure |
| X11.F4 | Table identity: `table_sha256` of each registered table equals the JSON; SHA-256 of each committed file's bytes equals it; the reversed table and the permutation i → 7i mod n give the same table SHA, coefficients and record SHA | JSON | exact | failure |
| X11.F5 | Record identity (operation): the same request twice gives one `record_sha256`, the second `created: false`, one audit row each; changing only `rounding`, only `origin` ([measured] → [computed]) or only `source.citation` gives three further, pairwise distinct SHAs; the base record is still in the store, unchanged | equalities | exact | failure |
| X11.F6 | The written entry (S2, [measured], decimal 6, on a synthetic base with no c_p entry; then again on a base that has one, which is replaced): members as the 1.3 table; `inputs` = `[{file, table_sha256, null}]`; findings contain no `fit_inputs_unhashed`; `sources` gains exactly the request's source; every other member of the base deep-equal | 1.3 | exact | failure |
| X11.F7 | Q9.A7 through the fit: S2 fitted with origin [estimated] gives an entry of origin [estimated], derivation `fitted` | 1.3 | exact | failure |
| X11.R1 | R1 (8 points, 4 distinct T): `fit_data_insufficient{distinct: "4", required: "5"}`; no record written | JSON `refusals.R1` | exact | failure |
| X11.R2 | form `ln_psat_abcd_theta` (property `vapour_pressure`) with the S1 table: `fit_form_unsupported{form}`, before any table check | `refusals.R2` | exact | failure |
| X11.R3 | R3 c_p = 0 at submitted index 2: pointer `/points/2/1`; R4 unit `J/(kg K)`: `/result/unit`; R5 T = 0 at index 0: `/points/0/0`; R6 10001 points: `/points`; each `fit_table_invalid`, no record | `refusals.R3-R6` | exact | failure |
| X11.R4 | Request: unknown base `not_found`; a `parameter_set` base, `property: vapour_pressure` with `form: cp_ig_poly4_theta`, empty or unknown `origin`, a `source.id` already in the base with a different entry: each `invalid_request`; a read-only principal: `forbidden` | codes | exact | failure |
| X11.R5 | A legacy base (s07 `Ethylene`): `reserved_namespace(legacy)`; no record | code | exact | failure |
| X11.E1 | Real run, Q9.A4 pattern (`tests/f4/test_q9_route.py`): two C = 1 v2 runs on `cubic.pr-v1` from records identical but for one read entry's origin, [measured] vs [estimated]: the estimated run's `notices` hold exactly one `estimated_data_read{component, entry}` for it, the measured run's none; all other notices, every `solution-state-v2` float and the R0 projections bitwise equal | notices | exact; bitwise | failure |
| X11.E2 | Writer level (`run.evidence`): rows of origins [estimated], [computed, estimated] (two components) and [computed, measured], the first read at three points: exactly two notices, once each, sorted by (code, params) together with an `extension_unreviewed` notice | notices | exact | failure |
| X11.E3 | Search: `origins` is the sorted union over entries and Constants; a record whose only estimated datum is `formation[0].h` lists `estimated`; the m01 N2 legacy record lists `["computed", "measured"]`; no other member of an item changes | items | exact | failure |
| X11.E4 | The four codes of section 6 are complete catalogue entries (`explain <code>` renders); the released-codes list carries them | catalogue tests | exact | failure |
| X11.E5 | Four transports: the S2 request through the Python API, HTTP `POST /v1/records/fit`, MCP `fit_record` and CLI `records fit --request` returns the same `record_sha256` on each | equalities | exact | failure |
| X11.E6 | Identity: F0 `--check` passes; `scripts/records_legacy_index.py --check`, `scripts/registry_builtin.py --check` and `tests/test_f1_builtin_identity.py` pass unchanged (no record, index or registry SHA moves); the served MCP tool list moves only by `fit_record` and the `without_x11` link restores the pre-X11 digest exactly; the HTTP route list moves by one route | digests | exact | failure |

## 8. Unsupported paths and what an implementation must report

- Any correlation form but `cp_ig_poly4_theta`: `fit_form_unsupported(<form>)`, never a fit of the wrong form.
- Estimation and fetching: no operation exists in 0.7; `explain` and the support matrix say "0.8". A record a user
  registers with origin `estimated` is accepted (F3) and flagged (1.4).
- A fit is never silently degraded: no fallback to binary64, no truncation of an oversized table, no relaxation of
  the 5-distinct-T rule.

## 9. Findings and open questions (each with a default; work proceeds on the default)

- **X11-FD1 (finding against `wp/W3`, design ruling X11-S-3).** Profile `w3`'s `ideal_gas_cp` is classified
  `{origin: [computed], derivation: fitted}` (W3-WO5-1, left "for the design-lane batch"); D12 gives {measured} (1.2a).
  **Default:** on `wp/W3`, before its merge: one line in `src/openflowsheet/records/legacy_profiles.yaml`
  (`ideal_gas_cp: {origin: [measured], derivation: fitted}`), `scripts/records_legacy_index.py --write`, re-pin the
  five record SHAs where W3 pins them (`tests/w3/test_w3_pr_states.py` `RECORDS`, the panel `revision.json` files), a
  registered move with equal discrete results (pre-1.0 policy). If W3 merges first, the same change is X11-WO4 on
  this branch. The `fit_inputs_unhashed` findings stay: W3's legacy profile has no per-component input file, and
  citing X11's tables would couple the two branches for no number.
- **Q1 (needs the user's preference): the 0.7 scope.** A: regression and the flag in 0.7, estimator and fetchers in
  0.8 (**default**, 1.1). B: also Joback in 0.7 as a fast-lane work order (WO6). C: also one fetcher in 0.7.
  Proposed card text in section 10.3.
- **Q2 (needs a fact, settles itself): ADR 0067 D6's notice list** is closed in prose ("Notices:
  `extension_unreviewed` ... `preview_kind`"); `schemas/run-evidence.schema.json` admits any code. The amendment adds
  the third (section 10). Measurement that settles it: none; it is text.
- **Q3 (needs the user's preference, low stakes): a legacy base.** Refused (1.3). Alternative: the fit re-sources a
  legacy base. **Default:** refuse in 0.7; revisit with the 0.8 fetchers if users hit it.

## 10. Proposed ADR text (Status: Proposed; one card for 10.1 and 10.2, and 10.3's scope question)

### 10.1 ADR 0061 Amendment 1 (X11 rest, 0.7) — Status: Proposed

> **Amendment 1 (X11 rest; Proposed 2026-12-17; registration `docs/derivations/X11-registration.md`).** Additive; no
> record, index or registry SHA on `main` moves.
> 1. **D4, fitted entries from a table.** A fit table is the closed document `openflowsheet-fit-table-v1` of the
> registration's section 1.3; its identity is `document_sha256` of the table with `points` sorted ascending by
> (variable, result). An entry fitted from a table has `provenance.inputs = [{scheme: file, sha256: <that SHA>, path:
> null}]`; a table kept as a file is stored as exactly its canonical bytes, so the file's SHA is that SHA. Its
> `provenance.transformation` is the canonical JSON text of `{fit_format: "openflowsheet-fit-v1", objective, n_points,
> rounding, residuals {max_abs, max_rel, rms, unit}}`. For `cp_ig_poly4_theta`, the coefficients are the correctly
> rounded exact ordinary-least-squares minimiser on c_p/R, with θ = T/1000 exact and R the exact decimal
> 8.31446261815324, optionally rounded half-even to d decimals first; `validity` is the table's span of T. Other forms
> are refused `fit_form_unsupported(<form>)` until an amendment registers their fit.
> 2. **D12, classification (clarification, ruling X11-S-3).** "Evaluated with a reference EOS" includes the EOS's
> ideal-gas part: a c_p^0 fitted to a reference EOS has origin {measured}. Origin classifies the cited source; how
> the EOS's authors obtained its terms is inside the source and belongs in `note`.
> 3. **D13, a sixth operation** `fit_record` (right `draft`, `POST /v1/records/fit`, request and response as the
> registration's section 1.5, audited, idempotent by content), and `RecordPage` items gain `origins` (sorted union of
> the record's provenance origins over entries and Constants). New codes `fit_form_unsupported`, `fit_table_invalid`,
> `fit_data_insufficient`.
> 4. **ADR 0067 D6, by pointer** (a paragraph appended there): the run evidence's `notices` gain
> `estimated_data_read(<component>, <entry>)` once per validation row whose origin contains `estimated`; outside every
> identity and every verdict, as D6's other notices.

### 10.2 ADR 0019 Amendment 19 — Status: Proposed

> **Amendment 19 (Proposed 2026-12-17; X11 rest) — pointer to ADR 0061 Amendment 1.** Additive. Protocol `Records`
> gains `fit_record(*, record_sha256, property, form, table, origin, source, rounding=None) ->
> RecordRegistrationResult` on all four transports (route `POST /v1/records/fit`, MCP tool `fit_record`, CLI `records
> fit --request`), right `draft`, one audit row per call; no new result type. `RecordPage` items gain the member
> `origins`. `docs/interfaces-frozen.md` §2's Records line gains both; the served MCP tool list moves by one tool
> (chain link `without_x11`).

### 10.3 Scope question for the same card

> X11 rest in 0.7.0. **A (recommended):** regression (`fit_record` for the ideal-gas c_p correlation) and the estimated
> flag in 0.7.0; group-contribution estimation and web fetchers move to 0.8 with X17's record ids, because no 0.7
> consumer needs them (Seider's data come from CoolProp, none estimated). **B:** as A, plus Joback estimation in 0.7.0
> as a fast-lane work order (oracle `thermo`, one Opus work order and one review). **C:** as A, plus one web fetcher
> (NIST WebBook) in 0.7.0 with recorded-response tests. Action text: A: "accept ADR 0061 Amendment 1 and ADR 0019
> Amendment 19 as on wp/X11 at <head>, with X11 rest's 0.7 scope A"; B and C the same with "scope B" or "scope C".

## 11. What this does not establish

- **No validation of any correlation against experiment.** The fit reproduces its table; the Seider check shows that
  the operation reproduces W3's numbers from CoolProp's ideal-gas part, not that those numbers are right for the
  real fluids (that is the EOS authors' claim) nor that a quartic in θ is adequate outside 240-800 K (validity says it
  claims nothing there).
- **The registered tables are synthetic or derived fixtures.** S1 and S2 test the arithmetic; no later package may
  cite them as data.
- **No estimated value is produced in 0.7.** The flag is tested with records that are labelled estimated, not with
  estimates; the 0.8 estimator must re-run X11.E1-E3 with its own output.
- **Estimated Constants are not flagged in run evidence.** `entries_read` lists entries; an estimated molar mass or
  Δf h° read by a run shows in search and the record view only. The 0.8 estimator (which estimates Δf h°) must extend
  the run notice to Constants before it ships.
- **The stream table does not carry the flag**: it refuses v2 bundles today; the v2 stream table amendment owes it.
- **Determinism is claimed for IEEE-754 binary64 platforms with correctly rounded int/int division and `math.sqrt`**
  (CPython on the four CI legs). Nothing is claimed for other number formats.
- **Fitting other forms, weights, or record inputs; k_ij regression; uncertainty of fitted coefficients**: not
  specified here.
- **No rights decision on any web source**, and none on CoolProp beyond the existing `legacy.s07` row.

## 12. Work orders (X11)

| # | WO | Files | Assertions | Acceptance number | Lane |
| --- | --- | --- | --- | --- | --- |
| 1 | **X11-WO1** fit core | `src/openflowsheet/records/fit.py` (table validation and normalisation, `table_sha256`, exact fit, rounding, statistics, transformation, the record build of 1.3); three refusal codes in `messages/catalogue/records.yaml`; `tests/x11/test_x11_fit.py` reading `benchmarks/x11/reference.json` and the tables | F1-F4, F6, F7 (library level), R1-R3, R5 | all bitwise; each registered fit ≤ 50 ms (measured 4 ms); R6's 10001-point refusal ≤ 1 s; a 10000-point fit ≤ 2 s best of 3 on `ref-x86-64` only (measured 0.51 s at registration, 0.885 s on 2026-12-22; L07-SPEC1 §5), and t(10000)/t(1000) ≤ 30 on every class (measured 9.64) | Opus, `reviewer` |
| 2 | **X11-WO2** `fit_record` on four transports | `application/{contract,records_service,operations,authz,local}.py`, `application/bindings/{http,mcp}.py` and descriptions, `application/cli.py` (`records fit --request`), operation catalogue YAML, `docs/interfaces-frozen.md`, ADR 0019 Amendment 19 pointer, surface-digest chain link `without_x11` (`tests/x11_schema_support.py`, after `tests/f3_schema_support.py`); `tests/x11/test_x11_fit_record_op.py` | F5, R4, R5 (operation level), E5, E6 | all pass; served digest move registered; surface suites green | Sonnet |
| 3 | **X11-WO3** the estimated flag | `run/evidence.py` (`estimated_data_read`), `schemas/run-evidence.schema.json` (description), `application/records_service.py` and `schemas/record-results.schema.json` (`origins`), `messages/catalogue/*.yaml` (notice); tests extending `tests/f4/test_q9_route.py` (E1) and `tests/test_f8_run_evidence.py` (E2), `tests/x11/test_x11_origins.py` (E3) | E1-E4 | all pass; no `solution-state-v2` float or R0 projection moves (E1) | Sonnet |
| 4 | **X11-WO4** (only if W3 merged first) | X11-FD1's change on this branch | the re-pinned W3 tests | `records_legacy_index.py --check` clean; W3 suites green | Sonnet |
| 5 | **X11 close-out** | `evidence/X11/<commit>/manifest.json`, support-envelope rows, `HARVEST_SIZE`, `docs/support-matrix.md`, README/CHANGELOG current restrictions (fit available; estimation and fetchers 0.8), `docs/X11_DECISIONS.md` | all | manifest `tested`; generator `--check` PASS | Sonnet |
| 6 | **X11-WO6** Joback (only with Q1 answer B) | fast lane: `records/estimate/joback.py` from Joback and Reid 1987 (Chem. Eng. Commun. 57, 233-243), groups given as counts (no structure parsing), origin {estimated}, derivation `generated`, refused outside the method's groups; oracle `thermo` results committed as JSON with their script | oracle agreement 1e-12 rel; refusals; E1-E3 re-run on its output, extended to Constants | as stated | Opus, `reviewer` |

WO1 first; WO2 after WO1 (it calls `records.fit`); WO3 is independent and may run beside WO1 (at most two engineers);
WO5 last. Each acceptance includes the LINE07 surface suites (`tests/test_t07_*.py`, `tests/test_t08_w2_*.py`,
`tests/test_m07a_surface_chain.py`) and F0. The branch merges after the card of section 10 is signed and CI is green.

## 13. Register entries proposed

R-1105 (1.1, scope), R-1106 (1.2 and 1.2a, "derived" and the EOS ideal-gas origin), R-1107 (1.3, fit semantics and
identity), R-1108 (1.4, the estimated flag), R-1109 (1.5, `fit_record`), R-1110 (1.6, offline and replay); text in
`docs/decision-register.md`, status proposed.

## 14. Reproduce

    PATH=<main>/.venv/bin:$PATH PYTHONPATH=src python docs/derivations/scripts/x11_reference.py --check   # about 3 s; CoolProp 8.0.0, mpmath 1.3.0, numpy
