# X28F-FIX1: the design note after its check (`architect`)

Worktree `.claude/worktrees/x28f`, branch `wp/X28F`. Object: `docs/design/X28F-bound.md` (40eeb11b3). Input: `docs/derivations/X28F-check.md` (c905dbd50), section "Before WO3 and WO4" and claims 1, 3, 5 and 6. Context 250k tokens, hard stop. Do not spawn sub-agents yourself. Do not push. No production code. WO1 and WO2 are being built on `wp/X28F-WO1`: do not change their scope.

## Two points to design, not only to write down

- **P1, a trace held at 0 (claim 3).** In a loop with purge p, a flow held at 0 with its row open by r has a true value of up to r/p, and the certificate does not see it (1e-9 mol/s and purge 1e-3: true 9.1e-7, accepted as 0). The note's open question "one more Newton step after a held last step" has its fact now. Design the smallest rule by which a solve is not accepted on a held step while a held flow belongs above 0. It must still accept a flow whose answer is 0 (a phase that left), it must end, and it acts in the last start only. Measure: `purge` of the checker, the nine duties, G21, the 400 random steps, the stoichiometric reactor.
- **P2, a disagreement that nobody hears of (claim 5).** Where the held set's routing stands against the flash's set, the result must say so, by a means that exists (the near-threshold flag of the point, or a limitation in words). Can such a result be `VERIFIED`? Rule it, with the reason.

If P1 has no small rule, say so and say what the user of the program is told instead.

## Texts to correct

The five points of "Before WO3 and WO4", each at its place, marked as Revision 2; the acceptance of WO3 and WO4 with the added cases (`ascent`, the seed list, an independent answer for each newly converged run), and with a control for the merit test in held steps.

## Report

200 words: the rule for P1 and its numbers before and after, the ruling for P2, what the user must approve now, whether the changes need another check and of which claim only, the commit id.
