# PERF-P2D-1: codex's review of the P2 design 44f534ba (2026-12-13 15:06Z, relayed verbatim by hub)

Request: LINE07 PERF-P2D-1 on `docs/derivations/PERF-P2-design.md` and ADR 0079 (proposed) at main 44f534ba.
Verdict: accept the staged kernel boundary; two BLOCKs (points 1 and 5) to amend before the budget card.

Orchestrator's check (2026-12-13, main, `PYTHONPATH=src`): `_rachford_rice(-np.log(a), z)` with
a = [[1, .25], [.25, 1], [.5, .5]], z = [.5, .5] returns beta = [0.5 0.5 0.], g = [0. 0. 0.2]: point 1's
counterexample reproduces. pi > S does not imply a nonunique constrained minimum; §5.1's no-op proof is refuted.

## Reply (verbatim)

PERF-P2D-1 substantive review 44f534ba for OpenFlowsheet-TR09. Accept staged kernel boundary, amend before card.

1. BLOCK §5.1 as a general no-op. pi>S implies deficient Hessian, NOT a nonunique constrained minimum. Reproduced in
main _rachford_rice(-np.log(a),z), a=[[1,.25],[.25,1],[.5,.5]], z=[.5,.5]: beta=(.5,.5,0), g=(0,0,.2). Strict
positive reduced cost excludes slot 3 from every optimum, independent remaining rows give uniqueness. An interior null
direction need not be feasible at a boundary. A staged slot can disappear before singular TP Newton. This refutes the
proof, not an observed end-to-end witness regression. Zero hits on fixtures proves only corpus equivalence. Retain
fallback unless a sufficient condition for nonconversion is proved, or treat as scientific semantics change with
design ruling. Shadow original at all three sites incl end union and spec bracket, test witness near tau, perturb T3
on both sides, trace feeds, varied roots and trial order, count changed exceptions/records too. STOP on any
difference. §5.2 local stability cannot prove global uniqueness. Test competing branches, greedy ties/permutations,
PS too, shadow against full path.

2. Accept K1/K2/K3a,b with inspectable Python controller, K4 conditional. Measure actual post-P1 calls and
crossing/marshalling cost plus controller self time; 8 drum + 4 stream becomes 3+4 if stream unchanged, not 12.
Reconsider even below 25% if controller can close observed budget gap.

3. E1 one retake OK with separate per-commit gates AND cumulative comparison to pre-E1 including classifications.
Reference bit identity tied to exact environment/dispatch, test shipped defaults too. Keep 2^-40 as empirical gate,
not a proof: no demonstrated universal 1-ulp libm guarantee, 2 ulps ×20×100 can already approach 8.9e-13,
conditioning unbounded near zeros. Reconcile ADR D4 with §7 ln_phi absolute exception. Define near-zero scales and
near-coalescence independent high-precision residual/derivative checks, not just masks. Test MSVC and ARM actual
builds incl rank threshold, ties, subnormals, runtime contraction and default dispatch. Keep reference fallback on
unqualified legs, no silent tolerance relaxation.

4. 2.5–3.5 s plausible scenario only. 2.04 s outside four boundaries leaves 0.46–1.46 s for all native work, Python,
stream flashes and remaining certification. Controller estimate alone cannot establish that. Measure post-guard
fraction after reuse, remaining PR/RR calls, K3 self and crossing times and nonflash overhead. §3 product
8/3×3×(4–5)=32–40 not 100. c2 is changed/warm, do not copy cold projections. K5 and E0 need independent pilot
evidence.

5. BLOCK harness mismatch: dup_probe.py:101,107 hashes MaterialModel._flash inputs and result/face, NOT _bracketed.
native_target conversion before, _closure and implicit_rows after. Capture/replay outer _flash on fresh identical
model with counters inside _bracketed, or register separate inner hashes. Keep 80% and 1.3x as screening, separate
timing from counters, repeat borderline measurements. Require guard on/off equality for base,c1,c2 independently.
Separate 'cost dominated by closures' from 'more fallback substitutions caused it' (measure directly, restarts not
all necessarily closure). A mismatch blocks P2-1 no-op, contrary to unconditional proceed in §4.
