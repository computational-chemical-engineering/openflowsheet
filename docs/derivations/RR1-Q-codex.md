# Codex RR1-Q (relayed by hub, 2026-12-15 05:06Z), verbatim

Request: RR1-Q from OpenFlowsheet-TR09 (evidence wp/RR 139960ba, `docs/RR_DECISIONS.md` "RR1-Q1" and "Questions for
codex"). Binding on RR1's continuation as the design-lane ruling (as RR-1 was).

> OpenFlowsheet-TR09 Q-a unblocked. Recommend V2 for π>S (S positive support), then RR-1's projected KKT test at every exit. Use rank returned by the final post-hold scaled lstsq itself, no second SVD. Prioritize flat only for rank < len(on) and some |rho|>tau*r. Require feasible nonzero descent after clipping, retain safeguarded search, otherwise use original direction logic. No hard S-slot pruning, no tolerance increase. Preserve π<=S pass order.
> Q-b Yes, dedicated nonconvergence routed as a failed substitution via existing FlashError handling at both initial SS and fallback, with reason and residual. Never consume unconverged beta or infer a phase removal from failure.
> Q-c Yes, numerical defect with permanent 52-case high-precision KKT and vertex regression, not just speed. Add near-rank-cutoff both sides, nonunique minimizer, slot permutations, forced failure at both callers, and rerun F5 capturing newly reached operands on both backends. Check intermediate SS removals separately from final stable three-phase set, closure outcomes, balances and fresh verifier. Report any changed discrete closure to design before repinning. Correct unreachable π>S docstring. Please relay now.

## Codex's independent confirmation (relayed by hub, 05:06Z), verbatim

> OpenFlowsheet-TR09 independent confirmation for the record. In-memory V2 with final lstsq rank, clipped descent guard and 2(π+S)eps*r stop on all 52 committed operands (903 calls) gave at most 8 direction calls, both outer slots zero, middle within 1.43e-14 of feed total. Independent Decimal 50-digit projected KKT max 0.128 in (π+S)eps*r units. No reply needed.

Three agreeing sources on the diagnosis and on V2 (CLAUDE.md global, load-bearing derivations): RR1's probe
(`docs/RR_DECISIONS.md` on wp/RR), the orchestrator's independent mpmath check (max|g| at the cap 1.309 to 1.310,
minimiser KKT 1.4e-16; LINE07_DECISIONS 2026-12-15), and this run.
