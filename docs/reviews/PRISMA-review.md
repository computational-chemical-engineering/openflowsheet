# PRISMA review (design lane, `reviewer`, 2026-12-18)

Scope: `git diff 1698d8b9..4cf4deb7` on wp/PRISMA (brief `docs/briefs/LINE07-PRISMA-review.md`). Authority:
`docs/derivations/PrISMa-registration.md` §1-§2, §5-§7, §14; `docs/PRISMA_DECISIONS.md`. Probes were run from the
scratchpad against the worktree with the test helpers (`tests/prisma/prisma_face.py`, `test_isotherm_model.py`),
thread pins 1. No source was edited.

**Verdict: PRISMA review: 2 must-fix** (M1, M2), 3 should-fix, 5 notes. Rulings for questions 2, 3 and 5 below.

## Q1 Numerics

`methods/isotherm.py` implements §2.1-§2.4 term by term. Re-derived here: ∂Φ/∂ψ = −D, ∂Φ/∂n_j = 1/(m_s q_j^0),
∂Φ/∂n_s = −1/n_s at the root, hence ∂ψ/∂n (`_fugacities`, lines 282-290); ∂ln f_i/∂n_j, ∂ln f_s/∂n_k, the T and P
columns (294-305); h̄, s̄, v̄ by Gibbs-Helmholtz (311-322); the h, s, v, ρ Fields with ∂h/∂T = C_p/n_tot, ∂h/∂P =
n_s v̂/n_tot, ∂s/∂T = C_p/(T n_tot), ∂s/∂P = 0 (= −∂V/∂T), ∂x/∂n_k = (x̄_k − x)/n_tot (valid because the x̄ are
true partial molar quantities: Σ_k n_k ∂s̄_k/∂n_j = 0 follows from Gibbs-Duhem plus the R M_s ψ term); ln φ's Field
(331-336). The ψ root: −q_min ln(1−Σθ) ≤ ψ* ≤ −q_max ln(1−Σθ) holds (at ψ_L each q_i^0 ≤ q_sat,i Σθ, so Φ(ψ_L) ≥ 0),
and Φ is decreasing and convex, so Newton from ψ_L rises monotonically. Stress probe (q_sat ratios to 1000, Σθ to
1 − 1e-6): ≤ 18 steps, relative error against a 40-digit root ≤ 5e-15 except where the problem's own conditioning
gives 5e-12.

PH lift (`phase/multiphase.py`): the fixed-set PH row sums N_p h_p over the slots with the slot's h per mole of the
slot (sorbent included); the sorbent has no equality row (one slot holds it); the NaN sorbent column of the FLUID
fields is dropped by `carry` before use (WO2-2 holds); the T column of each adsorbate equality row is Q_i/(RT²) from
ln φ's d_t. The bracket needs H(T) increasing on the box, which holds (heating desorbs, C10). A14's 2.52e-8 against
`DERIVATIVE_TOL` 1e-6 is credible. The formulas are sound. Defects are in the refusal plumbing and the box (M1, M2).

## Must-fix

**M1. `out_of_domain` never reaches the flash as a typed refusal; A18's flash clause is unmet.**
`methods/isotherm.py:256-273` raises `IsothermRefusedError` (a bare `Exception`). Nothing in `src/` catches it:
no handler in `phase/multiphase.py`, `phase/flash.py` (no `except` at all) or `methods/native.py`. WO1-5 left the
mapping to WO2, and WO2 did not add it. A18 reads "at 500 K the flash is refused `out_of_domain`". Only the model side
is tested (`tests/prisma/test_isotherm_model.py:368`). Probe: set NE with validity (273.15, 473.15), `flash_face(...,
"TP", 101325, 500.0)` raises `IsothermRefusedError` out of `flash_face`. This is an untyped exception on a user-reachable
path. *Minimal correction:* at the flash boundary (`flash_face`, or `_at` in `multiphase.py`), turn
`IsothermRefusedError` into `FlashRefusedError(Coded(e.code, e.params))`, and add A18's flash test (TP 500 K, and the
same inside a PH Newton step).

**M2. With an isotherm set that declares a validity, PH is refused or raises in production, even when the solution
lies inside that validity.** `phase/flash.py:260` passes `t_box = describe().domain["T"]`. `methods/native.py:362`
makes that the fluid records' `ideal_gas_cp` box, and §14.1 rejected intersecting the set's validity into it. PH's
bracket evaluates TP at both box ends (`multiphase.py` `_bracketed`, `at(lo), at(hi)`). The slot is therefore
evaluated outside its validity whenever the box is wider than the validity, as in A23 (box 200-1000 K, validity
273.15-473.15 K). Probe, F4 with validity (273.15, 473.15): on box (200, 1500), `IsothermRefusedError` at 200 K; on box
(273.15, 473.15), T = 322.9584985299133 K, which is A12's value. Every real PrISMa set will carry a validity, so PH as
admitted by §1.3 is not available through the compiled route. §14.1's argument that intersecting "adds nothing where it
is" is false for PH. **Needs a decision on the form.** I recommend this: `flash_face` intersects `t_box` with the
validity of each *active* isotherm model, read from a duck-typed attribute on the face (as `supports` is). That keeps
§14.1's reason for a dormant sorbent. The alternative is a typed refusal registered for 0.7, after M1, which leaves PH
unusable with real sets. Amend §14.1's rejected-alternative sentence to match whichever form is chosen.

## Should-fix

**S1. A mixed isotherm set passes silently on a substream it does not bind.** `methods/native.py:479` skips every
set with an `isotherm_*` entry. A set with both `isotherm_*` and `cubic.pr_kij` entries can register:
`records/isotherm_rules.py` does not check non-isotherm entries, and validate admits namespaced ids. On a gas-only
substream its k_ij is then dropped with no notice. On the sorbent's substream the same set is `records_not_delegable`
(`isotherm_parameters`). The FLUID ln φ of one gas then differs between substreams. §14.1 makes this
`records_not_delegable` without qualification. *Fix:* in `_kij`, raise `ValueError` for an isotherm set with any
non-isotherm entry, whether or not it is bound.

**S2. No test checks the composed route's values.** `tests/prisma/test_prisma_composition.py` covers A22 (a
difference in which everything except the formation cancels) and A23 (structure only). The model tests build
`IsothermParameters` directly (`test_isotherm_model.py:84`). Any of these would pass every test today: q_sat, b_ref or
Q permuted between adsorbates in `isotherm_parameters`, adsorbates and masses misaligned
(`native.py` `_IsothermSet.parameters`), or `solid_cp` applied per kg (FINDING WO2-F1's own defect class) on the
production path. *Fix:* through `project.compose`, assert A1 and A2 at M4-M8 (ln f and ∂ln f do not depend on h_ig), and
n_tot ∂h/∂T = n_S·`solid_cp` + Σ n_i c_p,i(l01) at one state (C11's form, using the record's 112.5).

**S3. WO2-11 makes the history test absorb module-set changes implicitly.** `benchmarks/perf/reconstruct.py:959-968`
(`_at_p0`) restores P0's module list for any later change. This is unlike `moved` and `added`, which are explicit and
load-bearing (`tests/test_perf2_reconstruct.py:230-236`). A future package that changes `cubic.pr-v1`'s modules would
pass with no registration. `prove` is unaffected: it reads the pack, and its `descriptor_sha256` STOP at
`reconstruct.py:513` stands. *Fix:* pass the module restoration as an explicit argument naming PRISMA-WO2. Add the
negative control "without it, `registry_sha256 != PRIOR_REGISTRY_PIN`", as for E0.

## Notes

- **N1.** `isotherm.py:293`: `log(expm1(ψ/q_sat))` overflows to +inf for ψ/q_sat > 709 while `present` stays True.
  Probe: q_sat (1, 1000), q (0.5, 499) gives ln f_1 = inf. This is reachable only for q_sat ratios ≳ 20 within about
  1e-15 of Σθ = 1. The exact identity x + log(−expm1(−x)) cannot overflow. It moves last bits, which is a re-pin under
  the pre-1.0 policy.
- **N2.** `spreading_pressure` returns the 100th iterate without a flag. The worst seen is 18 steps, so this is harmless.
- **N3.** A substream that holds the sorbent but none of the set's adsorbates gets `records_not_delegable` (from the
  `ValueError` of an empty `IsothermParameters`). The code is honest, but its wording is misleading.
- **N4.** `codehealth diff --base 1698d8b9`: "DIFF PASS ... 14 touched files, debt 728.30 -> 727.60", with no rise.
  13 doc anchors drifted (PERF-plan, PERF-P2-design, FL1, F6-S1, E01, X07a, NEW_HOST_SETUP).
- **N5.** A13 ran as two TP flashes, which the registration allows. `std.heater` on the composed `AdsorbedMethod` has
  never run (WO2-4: no `critical_constants`, and NaN in the sorbent column of the FLUID rows). WO5's compiled example
  will be the first, so it should assert A13 there.

## Ruling, question 2 (FINDING WO1-F1)

Adopt the engineer's reading. The tolerance argument already says "the sum cancels terms of order one". The terms of
order one are those that A2's identity adds back (n_j·1/n_j = 1, n_k/n_tot). Measured at 4cf4deb7: the worst value on
the new scale is 2.2e-16 (M2, column S: 3.1e-17 absolute). The defect N2 (no ψ in ln f_s) is ≥ 6.25e-7 on the new scale
(M2, column S; order one elsewhere), a margin of ≥ 6e3. Registration text:

- §6, replacing the Gibbs-Duhem bullet: "**Gibbs-Duhem and symmetry, 1e-10** (A3). Gibbs-Duhem per column j relative to
  max(1, the largest |n_k ∂ln f_k/∂n_j| of the column); symmetry relative to the column's largest |∂ln f_k/∂n_j|. The
  implied ∂ln f is recovered from ln φ's Field by adding δ_kj/n_k − 1/n_tot (A2's identity), so the sum carries terms
  of size 1 whose rounding is a few ε absolute; the floor is a few ε times that scale (measured 2.2e-16). The defect (no
  ψ in ln f_s) is ≥ 6.25e-7 on it (M2, column S), above the tolerance by ≥ 6e3."
- §7 A3: "At M1-M8, Gibbs-Duhem per column within 1e-10 of max(1, the column's largest |n_k ∂ln f_k/∂n_j|), and
  symmetry within 1e-10 of the column's largest |∂ln f_k/∂n_j|, both from the implementation's own derivatives."

## Ruling, question 3 (DECISION WO2-3): keep the refusal for 0.7

An adsorbed-only state is a true TP outcome. Probe: with F4's whole feed in the slot at 150 K, Σ_i f_i = 4.01e4 Pa <
P = 101325 Pa, so no ideal gas phase at P can form, and the gas is absent at equilibrium. It crosses P between 150 and
175 K. Computing it needs a stability reference that Q8.R7 does not provide, and that is new semantics, so 0.7 keeps
the typed refusal. Registration text (§8, new bullet, and §7):

"An adsorbed-only state (the slot holds the whole feed; no gas forms when the gas trial's tangent-plane distance
against the slot's fugacities is ≥ 0, for an ideal gas Σ_i f_i ≤ P) is a TP outcome that 0.7 does not compute: TP is
refused `construct_unavailable(flash_face:adsorbed_alone, design-lane)`, and PH is refused the same way when a box end
is such a state. A12 runs on the T box [200, 1500] K. **PRISMA.A28** TP of F4's feed at 150 K, and PH F4 on the box
(150, 1500) K, are that refusal. To 0.8: when no fluid slot is left, the stability test takes the adsorbed slot's ln f
as the gas trial's reference, and PH's bracket accepts a gas-absent box end."

If M2 is fixed by clipping, the box ends of real sets sit inside the validity (≥ about 273 K), and this refusal
becomes rarer.

## Ruling, question 5 (R1-0 binding, WO2-6 and WO2-8)

WO2-6 is what §14.1 means, apart from S1's exception. Matching is per substream (ADR 0061 D5). A set reaches a
substream when any of its keys matches (`lock_view.parameter_sets`), but it binds only where its sorbent is held.
Refusing a gas-only substream beside the adsorber's would make every flowsheet with an adsorber unusable. WO2-8
satisfies A27's equality clause. That clause tests the source of `confined` (R1-5), which depends neither on the unit
kind nor on which gases are used. The manifest must name the case that was run, which is not the registered {CO2, N2}
`std.flash`. Text to insert in §14.1 after "**Binding.**":

"A set reaches a substream when any of its keys matches one of the substream's components; it binds there only when
its `isotherm_t_ref` key matches a component of that substream, and is otherwise passed over, except that a
non-`isotherm_*` entry in an isotherm set is `records_not_delegable(<method>, <substream>)` on every substream the set
reaches. The adsorbates are the substream's components matched to the second index; an adsorbate key that matches none
is passed over. A bound set with no adsorbate in the substream is `records_not_delegable`. A27's equality clause may
run on any admitted revision whose substream holds the sorbent and at least one adsorbate."

## Q4 (FINDING WO2-F1, removed datum fields)

Consistent with §1.3 and §14.1. `sorbent_cp` is J/(mol K) per formula unit, `_fields` uses it directly (lines 313-315),
and C11's n_s M_s c_p,s equals n_s·`solid_cp`. Formula-unit invariance holds because n_s·cp_s, n_s v̂ and n_s M_s ψ
each scale as m_s. Removing `sorbent_h_ref` and `sorbent_s_ref` leaves the formation with one entry point (the shifts),
and A22 pins that. What is missing is a production-path test of the value, which is S2.

## Q6 Identity

No residual, and no stored state, of an existing flowsheet changes. The no-isotherm path is shown bitwise equal by the
PERF count proof (1928 equal leaves, `x_sha256` and `checks_sha256` equal), and F0 passes. The lock's `matches` is the
old predicate, rewritten without changing its result. `_phase_matches` is unchanged for non-`s:` rows. Certificate
digests that carry `model_version` move for every v2-compiled run (`compiler_sha256` 5bff6cc6 → 5c333187 → 530eb2dd).
These moves are registered in `PRISMA_MOVED`, the same class of move as any `COMPILER_MODULES` change. The refusal
paths that changed (`_check_heads` admitting a multi-component gas beside a sorbent, `tested`'s typed refusal in place
of `IndexError`, `_kij` passing over isotherm sets) are reachable only with isotherm records, and those could not
register before this branch. WO2-11 does not weaken `prove`. It makes the history test implicit (S3).

## Not examined

WO3's schema, units and catalogue edits beyond what A24-A26 claim; the wording of `records.yaml` and
`docs-site/messages/refusals.md`; `prisma_reference.py` (`--check` was not run); the re-pinned t07/t08/m07a tests and
`scripts/m07a_rc.py`; the text of the ADR amendments; `application/confinement.py` on the lowered branch (it runs on
the compiled branch only). No suite was run: the probes stand in for that, and the engineers' counts were taken as
reported.
