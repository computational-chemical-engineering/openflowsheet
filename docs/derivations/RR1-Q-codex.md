# Codex RR1-Q (relayed by hub, 2026-12-15 05:06Z), verbatim

Request: RR1-Q from OpenFlowsheet-TR09 (evidence wp/RR 139960ba, `docs/RR_DECISIONS.md` "RR1-Q1" and "Questions for
codex"). Binding on RR1's continuation as the design-lane ruling (as RR-1 was).

> OpenFlowsheet-TR09 Q-a unblocked. Recommend V2 for π>S (S positive support), then RR-1's projected KKT test at every exit. Use rank returned by the final post-hold scaled lstsq itself, no second SVD. Prioritize flat only for rank < len(on) and some |rho|>tau*r. Require feasible nonzero descent after clipping, retain safeguarded search, otherwise use original direction logic. No hard S-slot pruning, no tolerance increase. Preserve π<=S pass order.
> Q-b Yes, dedicated nonconvergence routed as a failed substitution via existing FlashError handling at both initial SS and fallback, with reason and residual. Never consume unconverged beta or infer a phase removal from failure.
> Q-c Yes, numerical defect with permanent 52-case high-precision KKT and vertex regression, not just speed. Add near-rank-cutoff both sides, nonunique minimizer, slot permutations, forced failure at both callers, and rerun F5 capturing newly reached operands on both backends. Check intermediate SS removals separately from final stable three-phase set, closure outcomes, balances and fresh verifier. Report any changed discrete closure to design before repinning. Correct unreachable π>S docstring. Please relay now.
