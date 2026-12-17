# W3 U-2 card text (collected)

Text for ADR 0065's U-2 W3 amendment card. One card, filed after the next design round; nothing here is filed yet.
Sources: `docs/derivations/W3-round1-rulings.md` §14.3 and §15.8.

## K03 §5.4

"A problem may supply a trial map; the trial point is then the map's image of §5.3's landed x + αd. A v2 compiled
problem with a cycle uses the enthalpy-flow path (W3 rulings §15.4)."

## §14.3 ADR 0025 D3 sentence

"..., except that for a stability row flagged from the phase report's claim (ADR 0007 D2.4; W3 rulings §14.3) the
entry's `value` is the claimed tm_min and its `threshold` τ_tm."

(This is the sentence that follows ADR 0025 D3's first sentence; §14.3 F1, W3-R1-5c.)

## Open for the design round

- D3-Q2 and D3-Q3 defaults: rulings §14.7 (D3-Q2 ownership of `tests/f5/test_boundary_diagnostics.py`, default: W3
  edits it on `wp/W3`; D3-Q3 whether §14.3's sentence is on this card, default yes, one sentence).
- The cycle-start ADR 0065 amendment: `docs/derivations/W3-cycle-start.md` §8 (U-2, two sentences), rulings line 197.
- W3 review S1 (`_Run.blocked` builds x̂ = result.x + d on a cyclic problem with the trial path): `docs/reviews/W3-review.md`
  in the main checkout (not on `wp/W3`); design round `docs/briefs/LINE07-D5.md`.
- Finding W3-RV-1-F1: `docs/briefs/LINE07-D5.md`, `docs/LINE07_DECISIONS.md`.

## ADR 0064 Amendment 6 (DECISION W3-A2-1, 2026-12-17)

- Action text: "accept ADR 0064 Amendment 6 (the C > 1 near band contains 0; STAB1.A2's vanishing state is
  near_threshold)". Text in `docs/adr/0064-F5-phase-equilibrium.md` (Amendment 6, Proposed); ruling in
  `docs/W3_DECISIONS.md` W3-A2-1. wp/W3 does not merge before it is signed.
- X11-FD1 (`docs/derivations/X11-registration.md` §9 on wp/X11): profile `w3`'s `ideal_gas_cp` origin {computed} ->
  {measured} (ADR 0061 D12), five record SHAs re-pinned; a W3 work item before the merge, covered by the X11 card.

## ADR 0065 Amendment 9 (W3-S1, 2026-12-17)

A separate card: `docs/derivations/W3-S1-card-text.md` (reactions by reference, component and carried-indexed
parameters, outlet states as specifications, the reaction term in the certificate, the reaction-heat notice). It can be
filed alongside this one; wp/W3 does not merge before both are signed.
