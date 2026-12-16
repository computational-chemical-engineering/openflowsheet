# FL1 derivation check (derivation-checker, 2026-12-16), report as returned

Scope: claims 1-5 of `docs/derivations/FL1-ph-flash-set-change.md` (brief in LINE07_DECISIONS). Scripts and logs:
`/tmp/claude-1000/-home-eajfpeters-Code-OpenFlowsheet/12d87324-fb3c-4a10-ad44-8481dc312f8f/scratchpad/fl1chk/` (scratch,
not kept). Verdict: **CONFIRMED UNDER ADDED ASSUMPTIONS**: (a) the tangent-plane test is exact (tm* ≥ 0 over every
composition and root); (b) "distinct phases" means affinely independent (rank X = π). The gate is a cost filter that
can fire without an invariant set change.

1. Holds (derived). β non-unique, G_eq kinks, iff π = S + 1 or affinely dependent phases; H jumps by (t₊ − t₋)·h·ν;
   otherwise a phase enters at β = 0 (a kink). For S ≥ 3, §2.1's "π ≤ S, distinct phases" should read "affinely
   independent".
2. Holds (derived). Fugacity rows are degree-0 homogeneous in each n_p: block-triangular Jacobian; with intrinsically
   stable phases the intensive block reduces to det[Xᵀ|s] = det[Xᵀ|h]/T, the extensive to det[X; hᵀ]; both ∝ Δh_r, so
   det J ∝ Δh_r². Same rank-S caveat.
3. Holds for an exact test; **not established for the shipped test.** Gap 1: A5 checks tm* ≥ −τ_tm, not ≥ 0 (§2.4's
   "the finite trial set is the only gap" is wrong). Gap 2, the trial set, **measured on F5's W/H PR face**: at
   z = (W 0.1, H 99.9), 340 K, 1 atm the TP flash returns a single L1, result pass, claim local, tm_min 0.563, all four
   trials on root 0; the checker's scan (2 roots × 6000 points) finds TPD −0.042 to −0.070 at 339.998-341 K on the
   vapour root at y_W ≈ 0.10. PH at H_TP(341 K) returns single L1 at 341 K; the true answer is L1 + V at 339.99806 K
   (G lower by 0.0122 RT for the 100 mol feed, fugacity mismatch 6e-15, stable on the scan). **Predates FL1**; the
   early union reaches the correct state and A2 rejects it as `vanished`. No accepted early union with S + 1 slots was
   wrong in any case run. "Both paths wrong identically" holds only for the union: an early acceptance skips later
   in-set attempts, so with a missed witness discrete results can differ from today's.
4. Holds (derived and measured). tm* slope for the missing phase k is ±Δh_r/(|ν_k| R T₃²), reproducing the table's three
   slopes to 15-16 digits; the solver's TP flash returns metastable V + aq down to T₃ − 2.351098e-7 K and L1 + aq from
   T₃ − 2.351100e-7 K (predicted 2.3510996e-7); the solver's T₃ agrees with the reference to about 2e-13 K.
5. "No width threshold" holds; "fires only at an invariant change" fails. "Share one phase" is right only for S = 2; G2
   (one slot unmatched on each side, S − 1 shared) is the general rule. Misfire measured: z_W = 0.001 on [300, 342] K
   (L1 + aq, L1, L1 + V; no invariant change): G1, G2, G4 pass (lever 94.2, 0.050, 5.73); the union drops slots and A2
   rejects it at one solve's cost. Does not fire on a face of the simplex, or when a trace component makes S = 3.

Not checked: §2.7 cost and N_TP, §2.2 derivative values, the generator's `--check`.
