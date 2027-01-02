# X27-FIX2: the findings of DC2 (`architect`)

Worktree `.claude/worktrees/x27`, branch `wp/X27`. Rules: `docs/LINE08_RULES.md`. Lane: design. No production code. Context 150k tokens, hard stop. Do not spawn sub-agents yourself. Do not push.

## Input

`docs/reviews/X27-DC2.md` (e309cf602) against `docs/design/X27-external-models.md` (611eee7f6), sections 5.2, 5.3, 9, 12 to 15. Reference code: `docs/design/prototypes/x27/fix1.py`; falsifier: `dc2_check.py` beside it. The algebra of claims 1, 2 and 4 stands: do not redesign.

## Settle

1. **H1:** where step 0 cleans a flow, its derivative is cleaned too. Derive the limit (the checker's 1e-10 was not derived), and show that claim 2 still closes.
2. **H2:** an absolute allowance in the three refusal limits, derived from what step 0 can remove, and a statement of which wrong models no test on sums can see.
3. **H3:** units opened in flow order along their direct connections; what is done for a closed ring of direct connections, a unit that feeds itself included (refusing it with a clear code is allowed, if you say why that is no loss).
4. **The sentences:** H5, H6 (a positive floor for typical_i, with its number per kind), the restart of a flash outlet that feeds the unit, and the replay that projects the recorded y again.
5. **H4 is not yours to solve.** It lies in the Newton core, and work order X28F-COLD examines a similar ending now. Write it as a named risk with its measured cases, say which gates and work orders can go on without it, and which acceptance needs it settled (a reactant that is almost used up while the temperature rises is ordinary for a reactor).

## Measure

Put the corrected form in `fix2.py`, and run on it: the cases of `dc2_check.py` that failed (3b, 3c, 4a, 5a, 5b), DC1's cases and the recycle of `fix1.py`. Add the lines to `measured.txt`; the older lines stay. No third check is planned: these runs, and the property tests of WO3 that repeat them, are the evidence. So list for WO3 the exact cases that become its tests.

## Deliverables

The note in place ("Revision 2" in section 15; under 360 lines), ADR 0084 where it depends on this, `fix2.py`, `measured.txt`.

## Report

200 words: per finding what was done and its numbers, what WO1 to WO4 may start with, and whether you think that a third check is needed after all, and of what; the commit id.
