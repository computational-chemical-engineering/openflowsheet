# PrISMa decisions

Purpose: the DECISIONs of the PrISMa line item (0.7) on `wp/PRISMA`, design lane and build lane, each isolated and
reversible. Append-only. Authority: `docs/derivations/PrISMa-registration.md` (the section named in each entry governs).

## PrISMa-spec (specifier, 2026-12-17; base ba4a7ed5)

- **DECISION PRISMA-S-1** 0.7 scope -> `langmuir-iast-v1` phase model, TP and PH flash with an adsorbed slot, records
  and rights; dual-site and tabulated isotherms, the cycle, KPIs, kinetics to 0.8; TEA CAPEX and LCA refused.
  Alternative: B (dual-site now) or C (TSA-dry cycle now). Reason: the roadmap line promises the phase; IAST is
  consistent, PrISMa's own rule, exact in its isosteric heat, one scalar root. Reversible by: the user's Q1 answer.
  Registration 1.1; R-1111.
- **DECISION PRISMA-S-2** Sorbent ln f = v̂ (P − P°)/(RT) − M ψ; adsorbate ln f by inverse IAST; absent root outside
  Σθ < 1. Alternative: a constant sorbent fugacity. Reason: Gibbs-Duhem over the support (claim C4; N2 shows the
  alternative off by order one). Reversible by: an ADR 0064 amendment. Registration 1.2; R-1112.
- **DECISION PRISMA-S-3** Sorbent `mol` basis with the formula unit's molar mass; `kg` refused in 0.7. Alternative:
  `kg` basis. Reason: one amount kind per slot; results invariant at fixed mass (C6). Reversible by: Q4. R-1112.
- **DECISION PRISMA-S-4** h̄ by Gibbs-Helmholtz (h_ig − Q_i; sorbent c_p and v̂ ΔP); PH admitted; PS, TV, PBETA, TBETA
  stay refused. Alternative: PrISMa's accounting formula. Reason: a state function; F5 reproduces PrISMa's S9-S11 up to
  the gas sensible heat. Reversible by: a later amendment admitting more specs. Registration 1.3; R-1113.
- **DECISION PRISMA-S-5** Isotherm entries `isotherm_q_sat`, `isotherm_b_ref`, `isotherm_q`, `isotherm_t_ref`; code
  `isotherm_parameter_invalid`; rights row `zenodo.11244258`. Alternative: a new record type. Reason: ADR 0061:10.
  Reversible by: renaming in WO3 before release. Registration 1.4; R-1114.
- **DECISION PRISMA-S-6** T outside validity -> `out_of_domain`; tolerances of registration 6. Alternative:
  extrapolate with a notice. Reason: the property-method rule. Reversible by: an amendment. R-1115.
- **DECISION PRISMA-S-7** The Zenodo extract -> WO4 on the workstation; A21 blocked until then. Alternative: none
  without download approval. Reason: the session's permission layer refused the download. R-1116.
