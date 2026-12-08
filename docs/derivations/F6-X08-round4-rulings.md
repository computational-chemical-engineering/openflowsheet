# X08 design round 4: ruling (the Rachford-Rice termination; replaces round 3 item 1 (ii))

Design lane (`architect`), 2026-12-08. Brief `docs/briefs/LINE07-X08-design-round4.md`. Read at `wp/X08` 6b3683f9:
`phase/multiphase.py` `_rachford_rice` (323-383), `solve_set` and `_substitution` (387-492), `_newton`'s stop (640-700);
`docs/F6_DECISIONS.md` `## X08-WO2c`; round 3 item 1. Probes (`~/.cache/line07/x08-round4/`, deleted): the f3de015f RR
("old"), the 6b3683f9 RR ("c1") and section 3 ("R4") on 7600 problems built from known equilibria (4000 general with
absent slots and trace components, 3000 with two slots alike in the bulk and apart in a trace component, 600 with
π > S), the c1-i operands, MG-TBETA's call 43807 and the X08 trace sweep; KKT evaluated at 40 digits. No ADR text (D1
fixes successive substitution, not its inner solver). No production code. Work order: **X08-WO2c2** (section 5).

## 1. Rulings

1. **Termination and acceptance.** `_rachford_rice` stops when Michelsen's stationarity g_p = 1 − Σ_i x_{p,i} holds
   within its own rounding bound τ r_p (τ = 2(π+S)ε, r_p = Σ_i x_{p,i}), accepts a trial on F or on the directional
   derivative, holds at zero a slot whose Newton component points out, and steps along the directions lstsq truncates;
   the 4-ulp move stop goes (section 3 is the algorithm, exactly).
2. **The gate.** c1-ii becomes a 40-digit backward-error gate on every RR call (the old RR is no reference); c1-iv keeps
   1e-8 for compositions and T but bounds slot totals by Newton's own stop (the (γ) class), and the 60 trace-point set
   changes are admissible as (α′) duplicate collapse or (α″) a corrected unconverged base RR, each checked (section 4).
3. **Base.** 1b0cfb6f stays: its Jacobi scaling is kept and only its stop is replaced, in a new commit with its own
   re-pin; a revert would only reinstate the defective RR between two commits.
4. **c2.** Round 3's c2 (`within_tau_beta`) is unchanged in rule, ADR text and acceptance; its base becomes X08-WO2c2's
   head, c2-iv's bitwise reference is that head, and "c2 must not land without c1" reads "without X08-WO2c2".

## 2. Argument

- RR's KKT: g_p = 0 where β_p > 0, g_p ≥ 0 where β_p = 0. The computed g_p, a sum of positive terms, carries ≤ (π+S+1)u
  r_p (u = ε/2), and rounding β to binary64 moves it by ≤ ½ε r_p (Σ_q h_pq β_q = r_p): one Newton step from the
  quadratic regime lands within (π+S+1.5)ε r_p, so τ is attainable and nothing below it means anything. **Converged** is
  |g_p| ≤ τ r_p on free slots: β is the exact minimiser of data perturbed by O(τ), with forward error the conditioning
  |h⁻¹|τr (MG-TBETA: 5.2e-7 relative on its 1.05e-7 slot). No move stop is scale-free: below the conditioning it runs
  to the cap (A21's 16-ulp moves), above it stops early (MG-TBETA, 2.77e-4).
- c1's fault: Newton's decrease ½gᵀh⁻¹g (1e-22 at |g| 3e-12) is below F's rounding ε|F|, so an F-only search halves to a
  tie. φ(λ) = F(β + λs) is convex: g(β+λs)·s ≤ 0 gives φ(λ) ≤ φ(0) exactly, resolved to ε|s|r, not ε|F|. F first keeps
  every λ accepted today. Rejected: the Newton decrement (h-weighted: a trace-dominant slot of fraction f is resolved
  only to τ/√f, 1e-9 at τ_β); "predicted decrease < ε|F| and |g| falls" (a model of F's rounding, ln E_i up to 700).
- The move stop hid two faults present at f3de015f: **(H)** a slot at zero with g_p < 0 and a negative Newton component
  sets limit = 0, a zero move, a stop off KKT (old 1289/4000, c1 1283/4000); **(Fl)** where a trace component gives the
  only curvature in a direction, rcond truncates it and lstsq never moves there although F falls linearly (old and c1
  return the start split). R4 on all 7600 problems: 40-digit backward ≤ 2.84 units of (π+S)εr, no cap or line-search
  exit, passes ≤ 1.44Λ + 8.2 for π ≤ S; for π > S (F-R3-1) KKT 600/600, up to 216 passes.

## 3. The algorithm (`_rachford_rice`; X08-WO2c2 implements exactly this)

Unchanged from 6b3683f9: a (1/φ scaled per component), the objective, the start Σz/π, the Jacobi-scaled lstsq (rcond
1e-14), the gradient stop 1e-15, the descent fallback, the 60 halvings and their exit, the 500 cap. τ = 2(π+S)ε with
(π, S) = `ln_phi.shape`, ε = `np.finfo(float).eps`. Each pass:

1. e = β@a, r = a@(z/e), g = 1 − r (bitwise today's g). F0 = {p: β_p > 0} ∪ {p: β_p = 0, g_p < 0}. Stop if F0 = ∅ or
   max_F0 |g| ≤ 1e-15.
2. h as today; s = the scaled Newton step on F = F0. **Hold:** while some p ∈ F has β_p = 0 and s_p < 0, drop every
   such p from F and recompute s on F (s = 0 if F = ∅); at most π re-solves.
3. q = h_FF s_F and ρ = g_F + q (ρ ≠ 0 only along truncated directions). Take the first that applies:
   - **(N)** some p ∈ F with |q_p| > τ r_p: if g·s ≥ 0, s = −g on F0 (today's fallback). λ_max = 1.
   - **(Fl)** some p ∈ F with |ρ_p| > τ r_p: s_p = −ρ_p/d_p on F (d_p = h_pp, or 1 where h_pp ≤ 0, as in D), 0
     elsewhere; then s_p = 0 where β_p = 0 and s_p < 0. If s ≠ 0, λ_max = +∞ (F is linear along s to rounding; descent
     since g·s = −‖U_nᵀDg‖², U_n the truncated singular vectors of DhD); if s = 0, go on to (C).
   - **(C)** some p ∉ F with β_p = 0 and g_p < −τ r_p: p* = argmin g_p/r_p (lowest index on ties); s = 0 except
     s_p* = −g_p*/h_p*p*. λ_max = 1.
   - otherwise **stop: converged**.
4. (N), (C): today's limit loop verbatim (limit 1, blocking −1). (Fl): limit = +∞, blocking = −1; for every slot k
   with s_k < 0, if −β_k/s_k < limit, set limit, blocking = −β_k/s_k, k (today's loop without its `β_k + s_k ≤ 0`
   pre-check); a limit still +∞ becomes 1.
5. Today's line search from λ = limit, halving at most 60 times; accept when all(trial@a > 0) and, in this order,
   F(trial) ≤ F(β) or (1 − a@(z/(trial@a)))·s ≤ 0. Then β, F ← trial, F(trial). No move stop.
6. Docstring: what converged means (the slot sums within τ r_p), the hold rule, the three pass kinds; F-R3-1's sentence
   becomes "for π > S the flat pass reaches the minimiser, slowly (probe: up to 216 passes); the controller does not
   reach that case". Remove `_RR_ULPS`.

## 4. The digit gate (replaces c1-ii and c1-iv)

- **RR, every call (shadow over tests/f5, tests/f6, tests/test_t03_phase\*).** g*, r* at 40 digits from the call's
  binary64 operands (terms with ln φ = +∞ are 0). Gate: |g*_p| ≤ 3(π+S)ε r*_p where β_p > 0 and g*_p ≥ −3(π+S)ε r*_p
  where β_p = 0 (τ plus the rounding of the evaluated g); forward, on two-slot calls with both β ≥ τ_β Σz: |β̂_p − β*_p|
  ≤ 2(|h⁻¹|η)_p + 2εβ*_p with η = 3(π+S)ε r and β* the 40-digit two-slot reference (as in the c1-i test; probe: at most 0.32 of this bound
  on 1594 two-slot calls); passes
  ≤ 20 + 2Λ, Λ = max over components with z_i > 0 of the spread of the finite ln φ_{p,i}; 0 cap and 0 line-search exits.
- **Solves (phase log against f3de015f, results matched by point and input set).**
  - **(γ)** same labels, models, roots and certificate verdict; |ΔT|/T (P for TV, TBETA) ≤ 1e-10; |Δ ln x_{p,i}| ≤ 1e-8;
    |ΔN_p| ≤ 1e-8 N_p + 4e-13 n/ℓ_p (N_p the slot total, n = Σz, ℓ_p = max_i |x_{p,i} − x_{q,i}|, q the base result's
    largest other slot; one slot: 1e-8 N_p). Newton stops at ‖r‖₂ ≤ 1e-13: compositions follow the ln f rows, a slot total follows the lever
    rule, δN ≈ n·r/ℓ, so two stopping points differ by up to 2e-13 n/ℓ (factor 2 margin). The 220 c1-iv moves (slot
    fractions 1e-12 to 1e-8) are expected here.
  - **(α′) duplicate collapse** (`solve_set` only): the base result has two slots of one model and root with
    |x_p − x_q|∞ ≤ τ_comp, the new result keeps one, and its amounts match the pair's sum under (γ).
  - **(α″) corrected base** (`solve_set` only): a set change in a solve with at least one RR call whose base result
    fails the RR gate; list the call and its kind (H, Fl, other).
  - Listed, not judged: refused → settled; sequence changes. **STOP:** anything else at a result that settled at base,
    including any `flash_face` set change, settled → refused, and any route outcome, attempt or certificate change.

## 5. Work order X08-WO2c2 (Opus; reviewer: the X08 package pass)

Base `wp/X08` 6b3683f9. Files: `phase/multiphase.py` (`_rachford_rice`, its docstring, its constants),
`tests/f5/test_rachford_rice.py`, the `compiler_sha256` re-pin in its own commit with cause, `docs/F6_DECISIONS.md`
`## X08-WO2c2`. Commits: algorithm; tests; re-pin; log. Reuse X08-WO2c's plugins (`x08c_phaselog` with its shadow,
`phasediff.py`), now with a 40-digit evaluator. Acceptance, judged on these alone:
- **a.** The c1-i and c1-iii tests pass unchanged.
- **b.** F1 to F4 (section 6) pass as tests and fail at 6b3683f9 where stated.
- **c.** The RR gate of section 4 on every shadow call: 0 exceptions. Report calls, max units, counts of (N), (Fl), (C)
  passes and of hold re-solves, base calls failing the same gate, max passes and max(passes − 2Λ).
- **d.** The solve classification of section 4: 0 STOP. F0 PASS (bitwise); the surface suites pass and no served digest
  moves; `registry_sha256` unmoved; the `compiler_sha256` move registered; the X08 battery green as at X08-WO2c.
- A miss is a STOP to the design lane. τ, the factor 3, the (γ) constants and the pass bound are not tuned.

## 6. Falsifiers (literals exact; references at 50 digits)

Pass counts in tests: count `np.linalg.lstsq` calls with `monkeypatch` (passes plus hold re-solves).
- **F1** c1-i (round 3) as committed, plus lstsq calls ≤ 20 + 2Λ = 101 (probe: 42 passes).
- **F2 bulk slot near a boundary** (MG-TBETA call 43807): ln φ = [[0.0, 0.0], [2.78567482092393, -0.09917286482936576]],
  z = (0.1, 0.8999982). β within 1e-13 (slot 0) and 1e-6 (slot 1) relative of (0.99999809474373651467,
  1.0525626346132457959e-07) (|h⁻¹|η: 5.7e-14 and 5.4e-14 absolute); KKT within 3(π+S)εr; lstsq calls ≤ 25. Probe: R4
  2.1e-15 and 1.8e-8, 7 passes. At 6b3683f9: β_1 2.77e-4 relative, KKT 3.4e3 units.
- **F3 hold (H)**: ln φ = [[0.9272864046196614, 5.399904454914001, -1.9719239487374889], [0.41043319720469396,
  5.232952798380362, -1.7198012038932988], [-0.43746996183785025, 5.224944586659083, -0.7901590186767615]], z =
  (0.20029800489564664, 0.5893017607866802, 0.8634929589805538). β_2 == 0.0; β_0, β_1 within 1e-12 relative of
  (1.054311140042972799186, 0.5987815846199077979225) (two-slot reference on slots 0, 1; g_2 = 0.0463 there); KKT within
  3(π+S)εr; lstsq calls ≤ 22. Probe: 8 passes, one hold. At 6b3683f9: β = (0, 1.4622, 0.1401), g_0 = −0.110.
- **F4 flat (Fl)**: ln φ = [[2.213806881023844, 12.001082653873862], [2.2137411254925934, 38.635416739311026]], z =
  (0.485108879253016, 9.5360146531793e-17). β_0 within 1e-9 and β_1 within 1e-14 relative of
  (1.359689230462559021348e-13, 0.4851088792528801163224); KKT within 3(π+S)εr; lstsq calls ≤ 73. Probe: 2.1e-12 and
  7.8e-17, 7 passes, one flat pass. At 6b3683f9: the start split (0.24255, 0.24255), β_0 1.8e12 relative.

## 7. Open questions (each with a default)

- **OQ-R4-1 (fact).** How often (H) and (Fl) occur in the flows: counted by acceptance c. Default: proceed.
- **OQ-R4-2 (fact).** (C) never fired in the probe; it closes the KKT definition when a held slot sits beside a
  truncated direction. Default: keep it; counted by c; the reviewer judges whether a constructed test is owed.
- **OQ-R4-3 (fact, D1).** Newton's slot-total resolution (2e-13 n/ℓ) exceeds τ_β n for ℓ < 0.2, so near τ_β whether a
  slot is removed can depend on where Newton stops. Pre-existing, not ruled here. Default: a (γ) or set change traced to
  it in d is listed with ℓ, not a STOP, and goes to the next design round.
- **Round 3 open question 7** (iteration counts) is closed by c's bound; **open question 5** (π > S) by the docstring of
  section 3.6, with no gate (unreachable).
