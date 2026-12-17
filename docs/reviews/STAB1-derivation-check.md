# STAB1 derivation check (LINE07-STAB1-CHK)

**Checker:** derivation-checker, 2026-12-16; brief `docs/briefs/LINE07-STAB1-CHK.md`; rules `docs/LINE07_RULES.md`.
**Object:** `docs/derivations/STAB1-trial-coverage.md` (ADR 0064 Amendment 5, proposed), numerics at wp/RR f7952f53.
**Method:** each result derived first from the definitions, then compared with the author's text; numbers from an
independent float64 PR written from the equations (no OpenFlowsheet import, no `stab1_reference.py` import), scripts
and logs in the checker's scratch directory (paths at the end). Tags: *derived*, *measured*, *estimate*.

**Overall: CONFIRMED UNDER ADDED ASSUMPTIONS**: the author's premises (V) and (L), plus (a) the reference on its
least-Gibbs root and (b) the skip rule read as the measurement reads it (a converged `trivial` end on the largest root
counts). No item is wrong; no counterexample found.

## Verdict per item

| item | verdict |
| --- | --- |
| 1 Lemma 1 | holds |
| 2 Proposition 1, Theorem 1 | holds (premises checked; one unstated premise named) |
| 3 Corollary 1 against the verifier | holds |
| 4 Lemmas 2, 3, §4 | holds; Lemma 3's many-dimension sentence is local only |
| 5 §5 requirement, §6 set, skip rule | holds under (V), exactly; no binary counterexample in 56 512 states; two wording fixes |
| 6 §7 claim levels | holds with two caveats |
| 7 §6.5 cost, §1 attribution | reproduced exactly; attribution confirmed by call stack |

## 1. Lemma 1 (the middle root): holds

*Derived.* At fixed (T, P, x) the roots differ only in the residual part, and G̃(v) = A(T, v, x) + Pv has
dG̃/dv = P − p(v). For P > 0, p → +∞ as v → b⁺ and p → 0⁺ as v → ∞, so p = P has 1 or 3 roots in v > b (odd count),
and none in v < b that the face keeps (Z > B). Between v₁ and v₂, p < P, so G̃ rises; between v₂ and v₃, p > P, so G̃
falls: G̃(v₂) > max(G̃(v₁), G̃(v₃)) strictly. At a fold the merged pair has the value of the inflection, and the sign
of P − p on the open interval to the third root is unchanged, so the survivor is strictly lower. Same as the author's
proof. *Measured:* 185 631 three-root points (8 binaries, T 200 to 900 K, P 1e3 to 3e7 Pa, random), 0 violations,
least margin 8.2e-8 (next to a fold) (`lemma1.py`).

## 2. Proposition 1, Theorem 1: hold

*Derived.* tpd_r(x) − tpd_r'(x) = g_r(x) − g_r'(x) at fixed x, because the plane is root-independent; so the
least-Gibbs root gives the least tpd at every x, and by Lemma 1 it is never the middle one: tpd_env = min(tpd_s, tpd_ℓ)
with s = ℓ where one root exists. Continuity: at a fold the merging pair lies above the survivor (Lemma 1), so the
minimum is the survivor on both sides; at a switching point g_s = g_ℓ. Theorem 1 is then immediate. Premises:
(a) *a branch that does not exist*: for a cubic with P > 0 at least one root Z > B exists at every x, so the envelope
is defined on the whole simplex; tpd_s and tpd_ℓ themselves jump at folds, which Theorem 1 does not need. (b)
*Simplex boundary*: x ln x → 0 keeps tpd_env continuous to the faces, and the −∞ slope of ln W_i puts every minimum
inside. (c) *S ≥ 3*: every step is pointwise in x, so the theorem holds for any S; only Lemma 3 is one-dimensional.
**Unstated premise:** the reference z is on its own least-Gibbs root (§2 says "on its root"). If not, tpd_env(z) < 0
on the other root; the theorem still holds (it reports instability), but "trivial" (same root) must then not absorb
that point, which Q5.R3's root test ensures. Worth one sentence in §2.

## 3. Corollary 1 against the verifier: holds

*Derived.* tm*_r(W) − tm*_env(W) = (ΣW)(g_r − g_env)(W/ΣW) ≥ 0, and tm*(W) = 1 − β + β ln β + β·tpd(W/β) with
1 − β + β ln β ≥ 0, so tm*_r(W) < 0 on any present root gives tpd_env < 0: a valid witness. The verifier
(`verify/phase_check.py:625-659`, `verify/tangent_plane.py:65-89`) re-scores W with `root=None`, the least Σ n ln φ
over present roots (the production rule, `trials.evaluate_point`), and returns `fail` whether or not the value
reproduces; "reproduced" needs |Δtm| ≤ 1e-12. So the witness must be reported with its least-Gibbs score, as §6.3
says; a held-root score would read "not reproduced" (still `fail`). Consistent.

## 4. Lemmas 2, 3 and §4: hold

*Derived.* Lemma 2: the global minimum of the continuous envelope is attained inside; there the least-Gibbs root is a
simple outer root, smooth nearby, so the point is a stationary point of that branch where it is least-Gibbs. A
superseded negative minimum is still a valid witness (Corollary 1), it just is not the global one; §6.2/§6.3 keep it
as a witness (the `witness` class comes first). Lemma 3 (1-D): min of two crossing smooth functions has a concave
kink; it is a local maximum only when the one-sided slopes oppose, and only those bound basins; a same-sign kink is
passable. Correct as stated. The many-dimension sentence is local: a descent can go round the ridge where the normal
slopes share a sign, and SS steps jump it (the author says so in §11). *Measured* (independent PR): WH-340 switching
points x_W 0.0132873615 and 0.9563674472, both opposed-slope kinks (F_env +2.57/−2.11 and +5.22/−19.5); one minimum of
tpd_ℓ, three roots on the whole face; vapour minimum tm* −0.0432745 at x_W 0.1007; exp(d) at x_W 0.10614944, tm* there
−0.04247670; d_W −2.2358839, K_W 0.31964464; the four v1 starts end at the feed (3) and the aqueous minimum
0.5628275440 (`repro_wh340.py`, `skipscan.py` on WH-340). All as §4.

## 5. §5 requirement, §6 set F5-trials-v2, skip rule (S): holds under (V); no counterexample found

*Derived.* (i) exp(d) held on ℓ does **not** reach every decisive minimum §5 names, and the text does not say it does:
it covers the largest branch under (V); decisive minima of tpd_s (minority liquids) rest on (L) and the v1 starts.
(ii) Skip rule: an envelope job that ends converged on root index R_present − 1 with three roots present sits at a
stationary point of tpd_env where ℓ is least-Gibbs, i.e. at a decisive minimum of tpd_ℓ among three-root points (a
trivial end there is a vapour active phase, also such a minimum). If (V) holds, that minimum is unique and exp(d) lies
in its basin, so job 2 would end at the same point: the skip is exactly as safe as (V), no more and no less. It can
lose only where (V) fails: a second decisive three-root minimum of tpd_ℓ, or exp(d) outside the basin (e.g. falling
through the vapour fold to a one-root liquid minimum that (L) also misses). *Estimate* of why (V)'s uniqueness is
robust at low pressure: on the gas root g_ℓ'' ≈ −2[(√A₁ − √A₂)² + 2k√(A₁A₂)] (second-virial order) against
1/(x₁x₂) ≥ 4, so tpd_ℓ is convex where three roots exist except next to the vapour fold, where it is concave and has
no minimum.

*Measured* (falsifier: dense two-root binary scan with jobs emulated as 5 SS steps on the job's root rule, then
descent on a logit grid, step 0.01 for |u| ≤ 30; witnesses by retention along the path):
- X08 faces W/H, W/HO, H/HO, T 280 to 700 K (10 K), P 1.013 to 100 bar (7 values), 14 feeds: 12 642 states, 4 483
  unstable; skip fires at 2 367; v2 with the skip misses 0; skip loss (skip, no v1 witness, job 2 witness) 0.
- Unregistered faces W/C1, W/CO2, H/C1, C1/HO, CO2/HO (synthetic records): 21 070 states, 6 939 unstable, skip at
  2 151, misses 0, skip loss 0.
- In all 4 518 skip states job 2 ends at a triggering envelope end (0 mismatches), as F5's 407 of 407.
- Two-minimum hunt, 10 binaries × k_ij ∈ {0, 0.2, 0.5, 0.8} × T 250 to 700 K × P 1 to 200 bar × 5 feeds = 22 800
  states: **0** with two decisive three-root minima of tpd_ℓ. 463 have a second decisive ℓ-minimum where only one
  root exists (462 liquid-like, Z < 0.5; one dense, Z 0.67, W/HO k 0.8, 575 K, 100 bar); none changes a verdict.
- The 1-atm basin half of (V): where the global minimum is on ℓ with three roots (454 states), job 2 ends at it in
  all but 6, and those 6 are grid artefacts at |u| = 30 with tm* ≈ −1e12 found by every job.
No counterexample on a binary PR face. **Wording fix:** (V) says "on the largest branch, the decisive vapour minimum is
unique"; the largest branch also carries decisive liquid minima where one root exists (463 states above), and the
skip argument needs uniqueness only among three-root (≥ 2 present) points. Say so. **Ambiguity:** ADR 0064:486 and
§6.1(3) "ended converged" do not say whether a `trivial` end counts; `stab1_f5_count.py` counts the flag
(`o.converged and o.root == 2`, trivial included), so the 407 and the +1 043 are for that reading. §5's "covers it only
if" is a sufficient condition, not a necessary one (one point with tpd_env < 0 suffices, by retention).

## 6. §7 claim levels: holds, two caveats

*Derived from the code at f7952f53.* An `unsupported` stability report makes the verifier's row `unsupported` before
any recheck (`verify/phase_check.py:623-624`; the C = 1 path at :805 likewise); `phase_admissibility` is in `REQUIRED_CATEGORIES`
(`verify/__init__.py:57-65`), and `grade` returns UNVERIFIED for any unsupported row in a required category, after
FAILED and before VERIFIED (`verify/verdict.py:233-266`). So rule 3 cannot yield VERIFIED, and rule 1 precedes it
(a witness from an unconverged job is a `fail`). Caveats: (a) a `refused` job (Q5.R5) is a search cut short that still
passes `local`; §7 and §11 say so, but "never a pass for a search that did not finish" holds for `unconverged` only;
(b) the claim holds at the certificate, not in the solve: the stage-wise loop and FL1's A5 read `witness is None`
today and accept an `inconclusive` test until §10's A5 text lands; §10 names this.

## 7. §6.5 cost and §1 attribution: reproduced; attribution confirmed

*Measured* (`stab1_f5_count.py` at f7952f53 plus a checker plugin that records the call stack; 52 s):
calls 560, v1 evaluations 14 634, job 2 with the skip rule 1 043 (+7.1 %), without 3 885 (+26.5 %), skips 407, skip
max |Δx| 3.13e-13, max |Δtm*| 8.9e-16, mismatches 0, twins 662 jobs / 4 616 evaluations, unconverged 0 and 0,
`new_only` 12 (the total, not the 12-case cap), all 12 `ideal_vapour` witnesses at z_W 0.0018967, T 335.1677775 to
337.5 K, tm* −4.78e-8 to −0.064, v1 tm_min 7.11e-8 to 0.088: every number of §1 and §6.5. **Attribution:** all 12
calls have the stack `verify/v2_certificate.certify → point_checks → verify/stream_point.stream_point_checks →
material/model.open → phase/flash.native_flash → multiphase.flash_face → _bracketed → _tp → _test →
stability.tangent_plane`, i.e. the verifier's bracketed (PH) re-flash of a stream point. 413 of the 560 tests are
verifier calls, 147 solve calls. The stack does not name the stream; that it is the L outlet rests on the composition
(the L1 of T₃). *Independent:* my PR gives the vapour witness −0.06405 at 337.5 K and −0.02078 at 335.9375 K at that
z (the near-threshold ones depend on z beyond its 7 printed digits). "Certify" in §1 should read "pass": these are
intermediate bracket tests, not certificates (§9 says so).

## Must-fixes for a fix round (all text; no result changes)

1. §2: state that the reference is on its least-Gibbs root (Theorem 1 and the panel use it).
2. §5 (V): uniqueness "among points with at least two roots present", matching the skip condition.
3. §6.1(3) and ADR 0064:486: say whether a `trivial` end triggers the skip (the measurement counts it).
4. §1: "certify" → "pass"; add the measured caller (verifier stream-point PH re-flash, 413 of 560 tests are verifier
   calls), replacing "by both these are ... (the harness does not record the caller)".
5. §5 "only if" → "if" (or say "for every state").

## What this check does not establish

S ≥ 3 (no ternary scanned); the production Newton's basins on the scanned states (the emulation is SS plus grid
descent; F5's measured 407 of 407 is the production evidence); the panel's per-test counts (+6/+7); WH-339 and WH-341 (not re-run; the other seven panel states give §8's v1 and
job-2 values in the emulation);
`stab1_reference.py --check` (not re-run); §8's 50-digit claims; §9's census; §10 (FL1, VS1); refused jobs. A codex
check (`git log` 989a4805) exists; it was not read, so this report is independent of it.

## Scripts and logs (checker scratch, not committed)

`/tmp/claude-1000/-home-eajfpeters-Code-OpenFlowsheet/dc505273-25a2-43e7-bead-6e7de783d790/scratchpad/chk/`:
`pr_oracle.py` (independent PR), `repro_wh340.py`, `lemma1.py`, `skipscan.py` (+ `skipscan_x08.json`,
`skipscan_extra.json`), `skipmatch.py` (`skipmatch.log`), `twovap.py`, `twovap2.py` (`twovap2.log`),
`stab1chk_caller.py` (`f5_count.json`, `f5_callers.json`); run logs `~/.cache/line07/stab1chk-*.log`.
