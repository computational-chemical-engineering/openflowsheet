# X28F-BOUND: flows that reach zero in a Newton step (`architect`)

Worktree `.claude/worktrees/x28f`, branch `wp/X28F` (head 1f8b9b3fd). Rules: `docs/LINE08_RULES.md`. Context 250k tokens, hard stop. Do not spawn sub-agents yourself. Do not push. You write a design note and prototypes, no production code.

## Question

What is the smallest change, or set of changes, that makes the solver get past a flow that a Newton step cuts to exactly zero, for the three causes below, without moving any solve that succeeds today? If one rule does not serve all three, say so and give each its own.

## Facts, measured

- **The rule.** K03 section 5.3, `src/openflowsheet/numerics/newton.py:423`: a step that would pass a bound is cut, the variable lands on 0, and when the next direction points outward the solve ends `BOUND_BLOCKED`.
- **Cause 1, a phase leaves in a recycle (X28-F1).** Flash with half of its liquid recycled, 340 to 500 kW: VC in the liquid 1.892 mol/s, step -6.184, cut to 0.306, lands on 0, next direction -0.578. The answer there is 0 (one vapour phase). The vanishing-phase restart (`phase/contract.py` `_restart_point`, W3 rulings section 8 step 3) gives up because the recycled streams go negative too. The public start ends blocked; the second start as well (at 500 kW `STAGNATION`).
- **Cause 2, a steep reactant (X27 H4).** `../x27/docs/reviews/X27-DC2.md` (H4), `../x27/docs/design/X27-external-models.md` risk F9 and gate G21, script `../x27/docs/design/prototypes/x27/dc2_check.py` (`steep`): a step changes ln f of a small flow by more than about 1; the answer is above 0; 3 of 3 cases fail, and 127 of 400 rough starts do not converge.
- **Tried** (`docs/X28F_DECISIONS.md`, X28-F1): A, a third start from empty tears also without a `std.cstr`: 340, 375, 400, 450, 500 kW all `VERIFIED`. B, every variable below its bound set to its bound in step 3: not enough alone. C, another bound rule in Newton: not tried.
- **Cause 3, a set that disagrees inside the tolerance (X28-F2).** Same file: option A of F2 ends with a `FAILED` certificate; B (keep the open routing where the sets differ) `CONVERGED`, `UNVERIFIED`. B changes ADR 0065 D9.
- **Beside it:** X28F-F4 (a failed run's certificate has no state hash, so its bundle is called tampered; the repair of F3 on this branch now reaches it, so it must be settled before this branch merges) and X28F-F5 (a start above the T box raises `DomainError` out of the entry).

## Product

`docs/design/X28F-bound.md`, at most 200 lines:
1. For each cause: the rule, its exact place (file, function), why it is right (also when the flow belongs above 0), and when it must not act. Termination: why it cannot cycle.
2. Measured prototypes, outside the tree or in `docs/design/prototypes/x28f/`: the 9 duties of X28-F1, the steep cases and the 400 rough starts of X27, the three duties of X28-F2, `std.conversion_reactor` with a short key reactant, `std.cstr`. Before and after, with failures shown.
3. **The no-op proof:** how it is guaranteed, and then shown, that every solve that succeeds today is bit-identical (F0, and the iteration counts of the committed corpora).
4. F4 and F5: one ruling each, with the effect on certificate identities.
5. Which ADRs and rulings change, with the amendment text; which identity hashes move.
6. Work orders for the build lane with acceptance numbers written before the run; say separately which of them touch the Newton core or the phase controller, because the user approves those before they are built.
7. What is not solved.

Wide test runs are not yours. Keep each prototype run under about 5 minutes, through `~/.cache/line07/light.sh`.

## Report

250 words: the rule per cause, the before and after counts, whether the Newton core changes, what the user must approve, open risks, the commit id.
