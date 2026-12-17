# Card draft: ofs-line07-x08-f1-overshoot (DECISION-REQUEST to hub, 2026-12-12)

## Question for the user

On macOS, CI run 48998122709 (wp/X08 9e2af745) shows an overshoot case: the zero-flow landing defect
X08-CID-2-F1 appears on a real platform kernel. Should X08 wait for a design ruling on it?

## Facts

- X08-CID-2 added exact-target landing (R2, K03 §5.3 (c), R-1085) for steps that **undershoot** an outlet amount's
  bound. Finding F1: when a step **overshoots**, only the amounts at the exact minimum ratio land, the others keep
  a residue, and the attempt can end `STAGNATION`. On x86 (Prescott, Nehalem, Sandybridge, Haswell) F1 showed only
  under a synthetic falsifier that scales each Newton step by +4 ulp, and only on the heater-duty case, which is
  recorded as a strict xfail (DECISION X08-CID-2-a).
- On CI, the macOS leg also fails the **dormant heater** under the same +4 ulp falsifier
  (`test_x08cid2_dormant_heater_under_either_sign[k+4]`). It CONVERGED, but the outlet's enthalpy stayed at the seed
  999999.9999999995, no row was labelled, and the zero-flow form is `absent` instead of `present`. The same case
  passes on every x86 machine. So whether a dormant outlet is labelled now depends on the platform's linear
  algebra.
- No unperturbed test fails on any leg: macOS 20369 passed, 6 failed. Five of those failures, and all five on each
  of the other legs, were a stale registry pin, which is now fixed (7f85dae9, not pushed).
- Before this CI run (LINE07-X08-CID-2-judged) we had agreed: red on an overshoot case means F1 goes to the user,
  as a design round on one problem.

## Options (action text, exact)

- **A (recommended):** "Run the planned design-lane round (architect) on X08-CID-2-F1, W3 review S1 and W3-RV-1-F1
  now; implement F1's ruling on wp/X08 as X08-CID-3 (Opus) before the X08 merge card; then push wp/X08 once and let
  one CI run judge it."
- **B:** "Merge X08 first: mark the macOS k = +4 dormant-heater case a strict xfail naming X08-CID-2-F1 (macOS
  only), push wp/X08, file the X08 merge card on a green CI run; F1 goes to the planned design round with W3 review
  S1 and W3-RV-1-F1 and is fixed on main before 0.7.0."
- **C:** "Hold wp/X08 and the design round until the user says otherwise."

## Recommendation

A. The planned design round costs the same with or without F1. Under B, the zero-flow labelling that X08 exists to
deliver would reach main platform-dependent, and an xfail that applies only on macOS is a relaxed check. Under A,
X08 waits for one ruling and one Opus work order, roughly a day.

Default if unsigned: C (nothing is pushed or launched).
