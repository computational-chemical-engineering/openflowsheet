# X28F-DC: independent check of the rules for blocked flows (`derivation-checker`)

Worktree `.claude/worktrees/x28f`, branch `wp/X28F`. Object: `docs/design/X28F-bound.md` (40eeb11b3), with K03 (`docs/derivations/`, section 5) and the code it names. Context 250k tokens, hard stop. Do not push. You repair nothing. The user is asked to approve WO3 (Newton core) and WO4 (phase controller) on your verdict.

Give for each claim: correct, correct with a condition, wrong, or undecided, with your own derivation or a counterexample and the cheapest number that decides it. The author's scripts show what the author measured; write your own for what decides.

1. **The hold rule gives a usable step (4.2).** With d' = d and d'_B = 0, is alpha_max > 0 always? The set B holds lower bounds only: what of variables with an upper bound, and of a component that the release or 5.3 (c) to (e) has set? Is d' a direction in which the merit falls, and if not always, is the end then really today's end?
2. **Termination (4.2, 4.3).** Every path ends within the existing budgets, also with the restarts of the contract inside the last start, and a cycle of hold, release and hold is impossible or is caught.
3. **No wrong answer.** A state accepted after a held step meets the same tests as any other. In particular the last step: a flow exactly 0 and a balance open by up to the row tolerance. Can a state be accepted where the true flow is above 0 and matters? Does the certificate see it?
4. **The no-op claim (I1).** By reading the order of section 4.1 against the code: is there a run that converges today and would take a new branch? Include the refused first solve and a flowsheet without a tear.
5. **Cause 3 (4.4).** The held set's routing stands where the flash finds another set. Can this keep a phase set that is wrong by more than the tolerance, and does the stability test at closure really come first and judge it unchanged?
6. **Section 7: "the 125 rough starts that still fail are not a fault of the bound".** The evidence is a scan of one balance, and six traced cases. Is there one steady state only, far from the start, in all 125? Check it on your own, on cases of your own choice. If some fail for another reason, say how many.
7. **The empty start (4.3)** may find another steady state than the hint meant. Construct a case, or show why the set of released units has none; say what the user of the program would see.

Also: which gate of sections 9 and 10 would pass although the rule is wrong?

Product: `docs/derivations/X28F-check.md`, at most 120 lines, committed; your scripts in `docs/design/prototypes/x28f/check/`. Say how many statements you checked, of about how many, and which you could not decide.

Report, 200 words: the verdict per claim, what must change before WO3 and WO4 are built, whether the user can be asked to approve them, the commit id.
