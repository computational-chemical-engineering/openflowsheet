# X27-FIX1: repair the flow rows and the projection after DC1 (`architect`)

Worktree `.claude/worktrees/x27`, branch `wp/X27`. Rules: `docs/LINE08_RULES.md`. Lane: design. No production code. Context 200k tokens, hard stop. Do not spawn sub-agents yourself. Do not push.

## Input

`docs/reviews/X27-DC1.md` (12557eb76) against `docs/design/X27-external-models.md` (f4c7823bb), sections 5.1 to 5.4, 9, 12, 13. Its falsifier is `docs/design/prototypes/x27/dc1_check.py`, the prototype `recycle.py` beside it. Take the verdict's measurements as given; do not repeat them all.

## Decide

1. **G1, the must.** A pivot with exactly zero flow in outlet 1 ends in `BOUND_BLOCKED`. Candidate to attack: keep all mC model rows and drop the r balance rows, since a closed p and a closed dp make the balances follow. Then answer:
   does the element balance still reach 3.1e-8 mol/s at a converged state when τ is larger than that, also after a shortened last step; does the row count of 5.1 still close; is the rank sound; and what is lost? Other candidates: pivots chosen per state or per outlet (the row set must
   stay one function within an attempt), balance rows as an added convergence test only. Measure the choice on DC1's seven cases of G1 and on `recycle.py` with either outlet first.
2. **G2, G3.** Condition R and the range test with its number in mol/s; what the block returns as derivative when M is singular, so that closure holds or the state is refused. A component that is absent now and appears in the next step must work.
3. **G4, G5.** The defect's denominator and the true bound of the correction. Say what a user sees when a trace takes a large correction.
4. **G6, G7.** If your choice for 1 removes them, say so; else say what follows when an omitted row is above τ.

## Deliverables

The note repaired in place, with a short "Revision 1" list (what changed, and why, by the numbers G1 to G8); ADR 0084 and the gates and work orders adapted where they depend on it, with one gate for a product that is absent from an outlet and one for a fully converted reactant; a prototype run of the chosen form, added to `measured.txt`.
The older lines stay. The note stays under 350 lines.

## Report

200 words: the choice and its rejected alternative, the numbers, which new claim needs a second check (name it as DC2, or say why none does), and the commit id.
