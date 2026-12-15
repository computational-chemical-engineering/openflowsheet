# VS1 derivation check (derivation-checker, 2026-12-16), report as returned

Scope: claims 1-5 of `docs/derivations/VS1-certificate-checks.md` (ADR 0081, proposed). Independent mpmath PR and
Margules models from the formulas (scratch `/tmp/claude-1000/-home-eajfpeters-Code-OpenFlowsheet/12d87324-fb3c-4a10-ad44-8481dc312f8f/scratchpad/vs1chk/indep.py`,
`indep.log`; not kept) match `vs1_reference.json` to about 1e-13 relative (the 1.8e-15 ln f gap at the drum is the
reference's parameter rounding, `x08_reference.py:36`). Verdict: **claims 1-4 CONFIRMED UNDER ADDED ASSUMPTIONS; claim 5
NOT ESTABLISHED.**

1. Holds (second route: for any competing state at the same H, H − T_c S' ≥ G_eq(T_c), equality only for a Gibbs
   minimiser at T_c). Added: M3 for every π including on-plane phases with tm = 0 (§4.1 states it only at π = C + 1);
   Lemma 3's "π ≤ C ⇒ H_eq continuous" is false at an azeotropic z (binary, π = 2 = C, H_eq jumps); for PR, C_p > C_v > 0
   needs c_p^ig > R (F5's c_p^ig = 4R and 17R, so M1 holds globally on F5); the search in (d) must be exhaustive (N2).
   No counterexample at (P, H_D, z_W = 0.4): V + L1 fails the balance (y_W 0.193 < z_W); V + L2 keeps n_V ≥ 60 mol/s
   (estimate); L1 + L2 reaches H_D only at 377.54 K, refused by the stability row.
2. Holds when ĥ = Σ n_j h_j exactly. Within τ_E an enthalpy deficit gives the stream a PH equilibrium with up to
   τ_E/Δh = 1.09e-6 mol/s of condensate, 35 × FLOW_TOLERANCE (3.1e-8) (measured); the drum's lever split is resolved only
   to the same bound. §4.8 and C3 should say the derived phase set is the point's subset by definition, exact in
   amounts only to that bound.
3. Holds. δH* = 3.3515e-6 W, τ_E/δH* = 1.048e4 (measured). The L1 slot crosses τ_β first at 7.95e-7 W (4.4e4 below τ_E),
   so "one to three phases" skips a possible {V, L1} result.
4. Holds: every control refused, none accepted (wrong T rows 1.894114e-5, 2.208091e-5, spec 1.366180 W = 38.9 τ_E; wrong
   lever 3.513054 W; metastable LL witness −2.6054537 at w_W 0.30499; PR single liquid −23.490213 (d ln f/d ln x 0.970,
   trivial as-is start); Margules −0.06773829 at 0.86390, vapour tm* +0.639842). **E-VS1-6.1 is vacuous** as a test of
   D4.1's new starts (neither held root is the minimum-Gibbs root, as-is tm* −1.6206 and −0.1136, single stationary
   point: today's local test meets every assertion); only 6.2 and 6.3 test the search; 6.2 also has a non-witness
   stationary point (w_W 0.7705, tm* +0.0448) not mentioned.
5. **Not established.** Unstated losses: starts seeded from the claimed phases (a wrong claim steers its own check); at
   π = 1 the starts are the solver's own trial set (the verifier differs only in code, not algorithm); the audit's
   rediscovery is `MaterialModel.open` (`v2_certificate.py:316-318`), the solver's discovery on a fresh instance (tests
   path dependence only); the audit covers two CI cases and the corpus at each RC, never user runs. The audit cannot
   catch a wrong but self-consistent state both paths reproduce.

Not checked: the code (`tpd_search` unwritten), FB-04, the generator's `--check`, the start counts, F5-perf and codex
facts.
