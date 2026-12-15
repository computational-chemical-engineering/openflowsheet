# LINE07 POL: pre-1.0 numerics and certification policy card (DECISION-REQUEST to hub, 2026-12-14)

Card id: `ofs-line07-pre10-policy`. The user's words and the proposal: `docs/derivations/POL-1-question.md`; codex's
answer verbatim: `docs/derivations/POL-1-codex.md` (agrees, two guardrails).

## The policy (what option A and B adopt)

Keep now: determinism and replay on the same fingerprint (FP environment, backend, dispatch pinned; deterministic
reductions and ties; ordered ids; exact caches isolated; fresh verifier); the independent verifier and valid refusals;
honest provenance (`compiler_sha256` per ADR 0060, changes reported cheaply); exact hash validation of inputs and
artifacts (tolerance never applied to a hash); F0 M5 (outcomes, verification, each check decision), M6 exact key
semantics (signed zero included), M7 integrity and truthful replay verdicts, M8 round trips; X08 phase and root
identity, rank, active-set ties, NaN masks, refusal paths; exact cache on/off bitwise for the same algorithm; a
runnable reference backend, raw fixtures, bit-diff diagnostics.

Relax now: F0 M2/M4/M9 and the working pins become a diff report: a moved digit with equal discrete results and
numeric fields within predeclared tolerances of fixed independent anchors is re-pinned in the same commit with a
reason; a threshold breach or a discrete change is investigated first. Algorithmic changes (PERF P2, ADR 0079 D4.1):
one small automated suite per change and cumulatively against a fixed pre-P2 anchor (predeclared scales and
tolerances, equal discrete results, balances, residuals, verifier checks; the targeted RR boundary, rank, tie and
early-union cases), replacing E1 move cards and shadow logs. Kernels: tolerance against Python (signed card
ofs-line07-k1-pilot).

Deferred to a scheduled 0.9 rehearsal: cross-build bit gates, schema and certificate freezes, move paperwork. The 1.0
equality scope is defined now in the ADR. Published 0.6 commitments are preserved or explicitly amended and disclosed
in the 0.7 release notes. One ADR records this and amends the conflicting ADRs and rules once.

## Action texts (verbatim)

A: "Adopt the pre-1.0 policy in docs/briefs/LINE07-POL-card.md: one ADR (drafted by the design lane, accepted on a
card) amends the conflicting ADRs and LINE07 rules once; until it is accepted, new work follows the policy. Also a
standing approval: a work-package branch merges into main without a merge card when CI is green on all four legs at
its head and F0 passes on main after the merge; ADR acceptances, releases, tags, PyPI and billed runs keep their cards."

B: "Adopt the pre-1.0 policy in docs/briefs/LINE07-POL-card.md as in A, but every merge into main keeps its own card."

C: "Keep the current rules; nothing changes."
