# X28F-DC2: check of rule (g) and of the ruling on VERIFIED (`derivation-checker`)

Worktree `.claude/worktrees/x28f`, branch `wp/X28F`. Object: `docs/design/X28F-bound.md`, Revision 2 (b3ba7d1f7), only what is marked [R2] in 4.2 step 6, 4.4 and section 8 (K03 (g), ADR 0065 Amendment 15). Before it: `docs/derivations/X28F-check.md`, claims 3 and 5. Context 150k tokens planned, 250k hard stop. Do not push. You repair nothing. The user is asked to approve WO3 and WO4 on your verdict.

1. **Rule (g).** After a held step, a state that passes the rows is accepted only if the Newton step from it, with the held components at 0, is within ADR 0018's tolerance for every variable. Does this bound the error of a flow held at 0, and by what, also for a singular or badly conditioned matrix? Can it refuse for ever a state that is right (a phase that left, a flow whose answer is 0), or cycle? Is the size of the step an honest measure of the error near a fold?
2. **Wrong zeros 177, 177, 326 to 0, 0, 0 of 3000.** Repeat on loops of your own, of another form than the author's three, and count wrong accepted states whatever the last step was.
3. **VERIFIED with the limitation `near_threshold`.** Is the held set the better answer whenever the three conditions of 4.4 hold? Look for a case where the flash is right and the held set wrong by more than the tolerance; the one-component point and the azeotrope are the first to try.
4. Which mutant of (g) would pass WO3's acceptance?
5. **Outside the order, one number:** the same error after a full Newton step, which every solve of today can have (114 to 116 of 3000). On a real flowsheet through the public route, with a recycle and a purge of 1e-3 or less, how wrong can a trace be in a result that is `VERIFIED` today? One or two cases are enough. This may become a question to the user of its own.

Product: a section "Revision 2" at the end of `docs/derivations/X28F-check.md`, at most 50 lines, and scripts in `docs/design/prototypes/x28f/check/`. Report, 150 words: the verdict per point, and whether the user can be asked to approve WO3 and WO4 as they stand.
