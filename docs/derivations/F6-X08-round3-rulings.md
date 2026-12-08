# X08 design round 3: rulings (X08-WO2-F2 defects 1 and 2; X08-R11-Q1)

Design lane (`architect`), 2026-12-08. Brief `docs/briefs/LINE07-X08-design-round3.md`. Read at `wp/X08` 876a0877:
`phase/multiphase.py` (`_rachford_rice` 323-367, `solve_set`, `_substitution` 440-467, `_newton` removal 630-690, `_tp`
948-1000, `_spec_bracket` and `_bracketed` 1180-1345), `phase/stability.py` 330-390, `verify/phase_check.py` 55-72,
`verify/phase_report.py` 40-56, `std/machines.py` coverage blocks, `benchmarks/f6/coverage-bases.yaml`, ADR 0064 D1/D7,
ADR 0065 D16, the diagnosis `docs/design/X08-WO2-F2-diagnosis.md`, and `~/.cache/line07/x08-r11-scratch/precheck-wip.patch`.
Own probes (scratch, deleted): the RR variants on the diagnosis's operands against a 50-digit mpmath Rachford-Rice, and
a three-slot, two-component RR. No production code here. ADR texts riding on the ADR 0064/0065 acceptance card: **64-c**
and **64-d** (ADR 0064), **7-11 (replaced)** (ADR 0065). No item needs the `specifier`. Work orders: **X08-WO2c** (two
commit points, c1 and c2) and **X08-R11b**; order in section 4, table in section 6.

---

## 1. X08-WO2-F2 defect 1: `_rachford_rice`

**Ruling.** Adopt (i) Jacobi scaling and (ii) a per-slot relative move stop, with (ii)'s threshold set to 4ε relative
(ε = 2^-52), not 1e-16. No ADR text: D1 fixes successive substitution, not its inner solver.

**Argument.**
- For π ≤ S with distinct phases, h = A diag(z/E²) Aᵀ is symmetric positive definite, so F is strictly convex and its
  KKT point on β ≥ 0 is unique. With D = diag(h_ff)^-1/2, D·lstsq(DhD, -Dg) = h^-1(-g) in exact arithmetic: the same
  Newton step. What changes is what rcond sees: the slot-scale spread (h_pp ~ z_i/β_p² for a trace-rich slot) is a
  diagonal artefact and is removed; by van der Sluis, the Jacobi-scaled matrix's condition number is within a factor π
  of the best diagonal scaling, so rcond 1e-14 now truncates only genuine collinearity (two near-identical slots).
- The old stop |Δβ|max ≤ 1e-16·Σz is absolute, so a slot climbing from Σz·e^-40 by doubling stops at once. A stop must
  be scale-free per slot because the minimiser is unique. Set it at |Δβ_p| ≤ 4ε·max(β_p, β'_p) for every p. In binary64
  the diagnosis's 1e-16 means "no β changed at all" (any one-ulp move is > 1.1e-16 relative). Under a line search that
  accepts F(trial) = F, that invites ulp ping-pong to the 500 cap once the gradient stop's round-off (about S·ε)
  exceeds 1e-15. Four ulps ends it and is still about 40 decades below defect (b)'s scale.
- **Converged answers.** RR's output is an SS iterate. It seeds Newton and decides the SS τ_β removals. A converged
  `solve_set` answer can therefore change only by (α) a different surviving set, (β) Newton reaching a different root,
  or (γ) Newton's last iterate moving inside its own stop (|r| ≤ 1e-13). (α): the old iterates reach a trace slot's
  β from below (blocked to 0, then doubling), so the old error is always "removed wrongly". At a point that settles
  today, that would leave a phase the test then finds, so (α) can occur only at points refused today. (β) is measured
  (acceptance c1-ii). (γ) is the admissible digit move.
- Measured here, on the diagnosis's operands: old (4.0777535e-17, 18.0606372). Each fix alone, and both together,
  give the reference within 2.2e-16. So the operand falsifier does not separate (i) from (ii); the TP sweep does
  (diagnosis: (ii) is needed below n_H 1e-7).

**Finding F-R3-1 (latent, unreachable today).** For π > S the least-squares step never moves along null(h), where F is
linear with slope Σv. Measured on three slots and two components: both variants stop at F = -65.63 with g = (0, -0.175,
0.130), while the minimiser (one slot at 0) has F = -68.31. The controller never reaches it: TP holds π ≤ C before SS,
and SS runs at TP only. Default: correct the docstring's π > S claim in c1. No code (open question 5).

**X08-WO2c part c1 (Opus; reviewer: the X08 package pass).** Base: `wp/X08` after X08-WO2b lands. Files:
`phase/multiphase.py` (`_rachford_rice` only, and its docstring), `tests/f5/` (new RR tests), the `compiler_sha256`
re-pin (multiphase.py is in `COMPILER_MODULES`) in its own commit with cause, and `docs/F6_DECISIONS.md ## X08-WO2c`.
- (i): in the free block, D_pp = h_pp^-1/2 (1.0 where h_pp ≤ 0); y = lstsq(D h D, -D g, rcond=1e-14); step = D y. The
  descent fallback, the bound logic, the line search, the gradient stop (1e-15) and the 500 cap are unchanged.
- (ii): replace the move stop with `all(|β'_p - β_p| <= 4*eps*max(β_p, β'_p))`, eps = `np.finfo(float).eps`.
- *Acceptance (judged on these alone).*
  - c1-i **Operand falsifier.** On ln φ = [[4.640350003565635, -0.254828502729767], [-1.6320628519178406,
    40.37730666383858]] and z = (36.05321583181188, 1e-6), β = (1.0018912383624956e-06, 36.053215829920645) to
    1e-12 relative per slot. Reference: 50-digit two-slot RR at the same fixed φ, with K_i = exp(ln φ_{1,i} - ln φ_{0,i}),
    b solving Σ z_i(K_i - 1)/(1 + b(K_i - 1)) = 0, β = (bΣz, (1 - b)Σz). The test asserts the old result's failure
    mode is gone (β_0 > 1e-7).
  - c1-ii **Shadow comparison** (probe, not committed). Over tests/f5, tests/f6 and tests/test_t03_phase*, run old and
    new RR on every call's operands. Report the number of calls, the number bitwise equal, the maximum iteration count,
    and any call with π > S. Where the old result meets KKT to 1e-12 (|g_p| ≤ 1e-12 for β_p > 0, g_p ≥ -1e-12 at
    β_p = 0), require max |Δβ_p|/β_p ≤ 1e-12 over slots with β_p > τ_β Σz. List every other call with its operands'
    origin. Any listed call outside a trace-component point is a STOP.
  - c1-iii **TP/PH.** TP at 335.1677757530086 K, 101325 Pa, n = (36.05321583181188, 1e-8) settles with two FLUID slots
    and aqueous n_H within 1e-8 relative of 8.124624488318845e-17 (at fixed T and P a binary's coexisting compositions
    are fixed, so this independently confirms that the case outlet is saturated). TP at 200, 300, 335 and 360 K with
    n_H ∈ {1e-10, 1e-8, 1e-6} gives two phases. The repro's PH at n_H = 1e-10 is SETTLED. The repro at 8.12e-17 is
    still REFUSED; that is expected until c2.
  - c1-iv **Digits.** F0 PASS (bitwise). The surface suites pass and no served digest moves. `registry_sha256` is
    unmoved; the `compiler_sha256` move is registered. Run the X08 battery (as in X08-R10 C5) and diff solves and
    certificates against the base. Admissible: a solve that settled before settles with the same labels, models and
    roots, max |Δ ln n_{p,i}| ≤ 1e-8, |ΔT|/T ≤ 1e-10, and the same certificate verdict. Record each with the case, the
    point and both numbers. A set or verdict change at a point that settled before, or a move beyond those bounds, is a
    STOP. A point refused before that now settles is listed with its set (the intended effect).

---

## 2. X08-WO2-F2 defect 2: τ_β against the witness (ADR 0064 D1)

**Ruling.** The fault is the policy, not the bracket. Adopt (iii) in the form below: a witness whose staged slot τ_β
drops, while the rest of the set survives, is below D1's amount resolution, and the attempt closes on that set as
`stable` with reason `within_tau_beta`, claim `local`, and a record. The PH bracket stays as D1 has it. A PH point may
be refused when a box-end TP flash fails, because the ends' signs are D1's proof that the root lies in the box. What
was wrong is that this TP flash failed although D1's resolution defines its answer.

**Argument.**
- Two D1 rules cannot both terminate for β* ∈ (0, τ_β·n]: the test stages on tm* < -τ_tm, and the removal drops on
  β < τ_β·n. tm* measures driving force, not amount (here -8.2e22 for 8.1e-17 mol/s), so the rule that yields must be
  the amount rule's. τ_β is D1's declared resolution of phase amount, and a phase below it is "not there" everywhere
  else in D1.
- Rejected: **exempting a staged slot from τ_β.** It would keep 2e-18-fraction phases in routing, outlets and
  certificates, and it redefines τ_β for every flash, so results move. **Widening τ_tm**: no tm threshold separates an
  amount. **An a-priori capacity bound** min_i z_i/W_i ≤ τ_β n: it is sound but incomplete. Just above the threshold,
  where n_H,sat(T) lies within τ_β n of n_H, the witness is strong (|tm*| ~ 0.1 to 1) while capacity > τ_β n. That window
  is about 2 K wide at n_H = 1e-10 (van 't Hoff from the diagnosis: d ln x_sat/dT ≈ 0.23 K^-1 at 335 K), wide enough
  for a bisection midpoint to land in it.
- **Bracket.** At constant P and z, H_eq(T) does not decrease. f(lo) < 0 < f(hi) is therefore the existence proof the
  bisection relies on. Both ends are evaluated before any bisection, so their order only decides which failure is
  reported. Measured falsifier of "order is the fault": with c1 alone, the repro is REFUSED (diagnosis table). A
  warm-started bracket that never visits a far end would change every PH path and its digits; it is not built
  (open question 6). The TP flash at 200 K is also a legitimate request on its own (a heater outlet at 200 K).
- **c2 must not land without c1.** With the old RR, (iii) would close truly two-phase points as one-phase without any
  error (300 K, n_H 1e-6: SS gave β_H 7.96e-19 against a true value of 1e-6).
- **Why the repeat trigger in the loop.** Closing on the first drop could change points that settle today after a
  drop and a clean re-test. Closing only when the test returns the same witness again changes only points that loop
  today. τ_β does not apply at C = 1 (round 2, ruling 3), so the rule is for C ≥ 2.

**The rule (c2).**
- `stability.within_tau_beta(report)` returns `replace(report, result="pass", reason="within_tau_beta", witness=None,
  claim_level=CLAIM_LOCAL, limitation=LOCAL_LIMITATION)`. Every other field stays as tested, `tm_min` included (it keeps
  the witness's tm*). `verify/phase_report.py` `REASONS["stable"]` gains `"within_tau_beta"`.
- *Stage-wise loop (`_tp`).* When a witness is staged, keep (L, model, root, x_W = W/ΣW, S = the labels before
  staging), and from then on collect the labels that removal records name (`removed <L>: beta … (SS)` or `removed <L>:
  amount fraction …`). On a later test that returns a witness, check three things. (1) L was dropped by τ_β since the
  staging. (2) The current labels equal S. (3) The witness has the same model and root, with |x(W) - x_W|∞ ≤ τ_comp.
  If all three hold, append `stable_within_tau_beta(<point>, <L>: <trial>, tm* <tm!r>, <the removal's value!r>)` and
  return the current slots with `within_tau_beta(report)`. If not, stage as today, which replaces the kept tuple.
- *Bracket closures* (`_bracketed` in-set acceptance and union tail, `_spec_bracket` in-set acceptance). If the test
  returns a witness, stage its slot once (`_next` label, n = W, its root) and run `solve_set(..., "TP",
  successive=SS_STEPS)` at the point's (T, P). If that raises FlashError, keep today's path. If it drops the staged
  slot by τ_β and returns the input labels, convert the report, append the record, and treat the closure as stable.
  The returned slots are the bracket's own. Otherwise keep today's path.
- Not changed: `test_set` (fixed-set and route callers; open question 3), the `_spec_bracket` boundary (β* = 0 or 1)
  tail, the box, the evaluation order, τ_β and τ_tm.

**X08-WO2c part c2 (Opus; reviewer: the X08 package pass).** Files: `phase/multiphase.py`, `phase/stability.py`,
`verify/phase_report.py`, the module docstrings (multiphase "Removal and merging", "Unrestricted TP"; stability's
`fail`/`pass` paragraph; phase_report's reasons), `tests/f5/` (the falsifiers below), and the `compiler_sha256` re-pin
commit. The repro's inputs go into the test as literals: n = (36.05321583181188, 8.124624488318845e-17) mol/s,
h = -2371749.474742852, P = 101325 Pa, face construction as in `~/.cache/line07/x08-wo2-f2/repro.py`.
- *Acceptance.*
  - c2-i **Repro.** The repro is SETTLED with one FLUID, reason `stable` (no witness at T*), and
    |T - 335.1677757530086 K| ≤ 1e-6 K.
  - c2-ii **TP at 200 K, 101325 Pa, n_W 36.05321583181188.** At n_H = 8.124624488318845e-17 and 3e-11: one FLUID, the
    reason `within_tau_beta`, the record naming FLUID.2 from `near_pure[H]`, and n = z bitwise. At 8.12e-17, tm_min
    equals -8.20401129984443e+22 (report any difference). At n_H = 1e-10: two FLUID, with the organic slot's n_H within
    1e-9 relative of 1e-10. Report the edge pair 3.5e-11 and 3.7e-11 as a fact (expected one and two phases), not as a
    gate (open question 1).
  - c2-iii **PH sweep** (the repro's h, P and n_W): n_H ∈ {1e-18, 1e-17, 8.124624488318845e-17, 1e-16, 1e-15, 1e-14,
    1e-13, 1e-12, 1e-11, 3e-11, 1e-10, 1e-8, 1e-6}. Every point is SETTLED. Up to 8.1246e-17: one FLUID `stable`.
    From 1e-16 to 3e-11: one FLUID `within_tau_beta`, |T - 335.1677757530086| ≤ 1e-6 K. From 1e-10 up: two FLUID.
  - c2-iv **Digits.** c1-iv's gates against c1's head, except that bitwise is required. Any changed point that
    settled before is a STOP, unless it was a bracket closure whose report today is a witness (listed; expected none).
- **64-c** (ADR 0064 D1). In *Unrestricted flash*, "until stable or the slot limit below is reached" becomes "until
  stable (stable within τ_β included, below) or the slot limit below is reached". Append to *Removal and collapse*:
  "At C ≥ 2, a witness whose slot, staged and solved at the point's (T, P), is dropped by this rule while every other
  slot of the set survives lies below τ_β, and the attempt closes on the set without it. The stage-wise loop detects
  this when the test returns that witness again (same model and root, W within τ_comp) on the set from which its slot
  was dropped. A bracketed search's closure (its in-set solve or the union) stages and solves the witness's slot once
  at TP. `phase_stability` is then `stable` with reason `within_tau_beta` and claim `local`, `tm_min` keeps the
  witness's tm*, and the record `stable_within_tau_beta(<point>, <label>: <trial>, tm* <tm>, <the removal's value>)`
  names it. A witness whose slot survives is a witness as before. The bracket evaluates the TP flash at both ends of
  its box, whose signs prove a root inside it, and a failure there refuses the point (LINE07-X08 round 3, ruling 2)."
- **64-d** (ADR 0064 D7, after "…and every witness with a fresh composition (Q5.A3)."): "A `stable` claim with reason
  `within_tau_beta` (D1) is checked as a `local` pass; the verifier does not re-derive the dropped phase's amount
  (LINE07-X08 round 3, ruling 2)."

---

## 3. ESCALATION X08-R11-Q1: the coverage pressure pre-check

**Ruling.** (a) Withdraw selection by quantity kind. The pre-check judges absolute pressures of points, and a coverage
block now marks every such pressure: a parameter that fixes a point's absolute pressure is given as a ratio to the
pressure of the method's own feed state (`{value: r, unit: "1", of: "feed.P"}`), and the case takes r·P_feed. A
pressure-kind parameter given in a pressure unit is a difference and is not checked. (b) This also resolves the
infeasibility: the block stays one set (one r for every method), each method's points sit at r times its own feed's
pressure, and r is chosen inside every admitted method's domain. Text 7-8 stands. Text 7-11 is replaced (below).

**Argument.**
- `pressure_drop` is a difference, and the residual reads P_out = P_in - Δp. Judging 0.0 Pa against [P_min, P_max]
  compares quantities of different kinds, which is where the 8 false violations came from. Kind cannot tell them
  apart: ADR 0062 D2 has no difference kind, and adding one is out of scope.
- D16 already makes the feed per method: `feed` names a state, and its numbers are the method's own. An absolute
  outlet pressure given as an absolute number ignores that. With coolprop's liquid at 5e5 Pa (R134a at 280 K needs
  P > 3.7e5) and wilson-ig-v2's domain [3e4, 2e5], no absolute p_spec raises both. A ratio is one value that applies
  the same physical test to every method (a pump raising its liquid by a factor r), so it is not the per-method
  fallback that ruling 7 excluded. Ruling 7's concern was a fallback changing what is tested.
- Rejected: per-method values (7-8); exempting `construct_unavailable` triples, which would only postpone the same
  conflict to F5-WO2; recording wilson × pump as out of domain, which hides a capability inside [3e4, 2e5]; moving the
  bases, which leaves the problem in place for the next narrow-domain method.
- Values. Turbine r = 0.5: every vapour feed is 1e5 Pa, and 0.5·100000.0 = 50000.0 exactly, so every turbine row stays
  bitwise. Compressor r = 1.5 (today 3 = 3e5/1e5, outside wilson's 2e5). Pump r = 1.5: coolprop 7.5e5 (≤ its 5e6), the
  others 1.5e5 (< wilson's 2e5), a 5e4 Pa rise for water (about 1.2 J/mol of work at η 0.75, which is measurable).

**X08-R11b (Sonnet; no separate reviewer, the X08 package pass covers it).** After X08-WO3. Files:
`scripts/coverage_matrix.py` (instantiate `of: "feed.P"` as r × the feed state's P; `domain_problems` from
`~/.cache/line07/x08-r11-scratch/precheck-wip.patch`, with the selection changed to ratio-form parameters only), the
manifest schema if it validates coverage parameter dicts, `std/machines.py` (the three blocks), the registry and
matrix regeneration, tests (a synthetic block with r·P_feed outside a method's domain gives
`coverage_parameter_out_of_domain(...)`; a Pa-valued `pressure_drop` is not checked), and `docs/F6_DECISIONS.md`.
- *Acceptance.* The pre-check runs over every admitted triple with a bases entry, `construct_unavailable` included,
  and reports 0 problems. The log has one line per ratio parameter checked. Turbine rows are bitwise (instantiated
  50000.0 for every method). Pump and compressor rows that were VERIFIED stay VERIFIED, each listed with its old and
  new work. The matrix count does not drop. The `registry_sha256` move is registered, `compiler_sha256` is unchanged,
  and no served digest moves. F0 and the surface suites pass.
- **7-11 (replaced)** (ADR 0065 D16, directly after 7-8's inserted text): "the block's parameters are one set for every
  method (no per-method values). A parameter that fixes a point's absolute pressure is given as a ratio to the pressure
  of the method's own `feed` state (`{value: r, unit: "1", of: "feed.P"}`), and the case takes r·P_feed. A parameter of
  quantity kind `pressure` given in a pressure unit is a difference and is taken as given. Before any case runs,
  `--check` verifies that r·P_feed lies inside `describe().domain["P"]` (bounds inclusive) of every admitted method
  with a bases entry, whether or not the triple constructs today. A value outside is a defect of the block, named
  `coverage_parameter_out_of_domain(<unit>, <method>, <parameter>)`, not a refusal (LINE07-X08 round 2, ruling 2;
  round 3, ruling 3);"

---

## 4. Order

X08-WO2b (running) → **X08-WO2c c1** → **c2** (one engineer, two commit points; if the engineer is near 110k after c1,
c2 goes to a fresh engineer as X08-WO2d with this section as its brief) → **X08-WO3** (needs c1 and c2) →
**X08-R11b** (touches the matrix, so it runs after WO3; it blocks nothing in X08) → the X08 package `reviewer` pass,
covering c1, c2 and R11b, with open questions 1 to 3 as its attention items. **F5-WO2** starts from `main` after X08
merges and so carries c1 and c2. If it must start earlier, it cherry-picks the two isolated commits. Wilson's pump and
compressor rows are first judged there (open question 4).

## 5. Open questions (each with a default)

1. *Fact.* D1's τ_β removal acts on iterates (SS β, Newton's amount fraction), so a point whose converged β* is just
   above τ_β·n could close `within_tau_beta`. Default: accept D1 as written; c2-ii reports the edge pair; the
   reviewer judges it.
2. *Preference (design).* Should the verifier bound the dropped amount itself, for example by a two-slot RR at fixed φ
   in `verify/`? Default: no (64-d; the existing `local` contract).
3. *Fact.* `test_set` (route attempts, `discover`) does not apply the rule, so a route point with an in-band witness
   would still reopen. Default: unchanged; revisit when a case shows it.
4. *Fact.* Wilson's vapour (390 K) sits near its 400 K bound. The compressor outlet at r = 1.5 is estimated at about
   405 K (unmeasured; the static check is P only). Default: F5-WO2 measures it. If the outlet is outside, lower the
   compressor r and record the change as an R11-type block value change.
5. *Fact.* F-R3-1 (π > S) is unreachable unless a warm start brings C + 1 slots into a TP. Default: docstring only. If
   c1-ii sees a π > S call, report it.
6. *Preference.* A warm-started PH bracket that avoids far box ends (cost, robustness). Default: not in 0.7.
7. *Fact.* The RR iteration count after (ii). Default: c1-ii reports the maximum; above 100 anywhere is a finding.

## 6. Table

| item | ruling | WO | blocks which exit | ADR text |
|---|---|---|---|---|
| X08-WO2-F2 defect 1 (RR) | (i) Jacobi scaling + (ii) per-slot relative stop at 4ε; F-R3-1 docstring | X08-WO2c c1 (Opus) | X08.A22-A25 (via WO3) | no |
| X08-WO2-F2 defect 2 (τ_β vs witness) | (iii) `within_tau_beta` closure (loop: on repeat; brackets: one staging solve); the bracket is not at fault | X08-WO2c c2 (Opus) | X08.A22-A25 (via WO3) | yes: 64-c, 64-d |
| X08-R11-Q1 (a) | no kind selection; absolute point pressures only, marked by the ratio form | X08-R11b (Sonnet) | none in X08; E-F6-4 wilson rows at F5-WO2 | yes: 7-11 (replaced) |
| X08-R11-Q1 (b) | one set via `of: feed.P` ratios (turbine 0.5, compressor 1.5, pump 1.5); 7-8 stands | X08-R11b | as (a) | yes: 7-11 (replaced) |
