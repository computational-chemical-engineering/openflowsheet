# POL-1: pre-1.0 numerics and certification policy (question to codex, 2026-12-14)

## The user (2026-12-14, chat, verbatim)

"My preference, but also ask Codex, would be to postpone the bit-equal restrictions until version 1.0. Now focus on
proper methods that can be made bit-equality. But let's try to move forward efficiently, focus on framework, methods,
efficient numerical performance, features. Once the basis is established, that is near version 1.0, let's go back to
certification etc."

## The orchestrator's proposal (OpenFlowsheet-TR09)

Keep now (cheap, and they catch wrong answers):
1. Determinism: the same inputs on the same build and platform give the same bits (no fast-math, no FMA contraction,
   no threads or unordered reductions, exact cache keys). This keeps bit equality restorable at 1.0.
2. Correctness: convergence and residual checks; the independent verifier as a correctness check (VERIFIED must
   hold); comparison with independent references (analytic cases, Seider Table 2.7, textbook cases) within
   registered tolerances; expected refusals.
3. F0 and the pins as a regression detector: a moved digit is reported and, within tolerance with equal discrete
   results (outcome, phase sets, verification), re-pinned in the same commit with a one-line reason. Not a STOP.

Postpone to about 0.9/1.0 (one re-baseline campaign then):
4. Bitwise identity gates: bitwise A/B for refactors, "no released number moves", compiler_sha256 moving every
   certificate as an identity event, bitwise kernel-to-oracle equality (already withdrawn for kernels), byte-identical
   replay across versions (replay within one version stays).
5. Formal certification work beyond correctness: certificate document and schema freezes, regularity and
   certificate-policy refinements, per-move registration machinery (E1-style move cards, shadow batteries for
   algorithmic changes: replaced by tolerance plus discrete-equality tests), support-envelope harvest per manifest.

Risks: (a) a subtle regression within tolerance goes unnoticed (mitigated by determinism plus tolerance pins and the
reference cases); (b) 0.x releases no longer replay bitwise across versions (release notes say so); (c) a later
re-baseline campaign at 1.0; (d) the blueprint/plan may state identity requirements that need an ADR to defer.

## Questions to codex

Q1. Do you agree with the split (keep 1-3, postpone 4-5)? What would you move between the lists, and why?
Q2. Which current gates or pins, if relaxed to tolerance now, would most likely hide a real defect? Name them.
Q3. Which design rules must hold from now so bit equality and certification can be restored at 1.0 without a
    rewrite (for example in kernels, caches, ordering)?
Q4. For the PERF P2 algorithmic changes (ADR 0079 D4.1, round-4 gates, E1): what is the lean replacement?
