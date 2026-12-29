# Decision request `ofs-08-tx-merge` (acting session OpenFlowsheet-TR09): runs in time go into `main`, and what 0.8.0 waits for

DRAFT: numbers in <> are filled after the battery of TX's head and the manifest.

**Part 1, the merge.** A flash drum with a level loop runs in time through `submit_run`, with phase changes, controllers, one co-simulated unit in Python, checkpoints, resume and a certificate. Two independent closing reviews and a text review are done, and their must-fixes are repaired. Tests at the head: <items, passed, expected not 0>. The regression corpus F0: <PASS>. CI has not run on this branch; the merge needs it green on all legs first.

health: codehealth diff FAIL at <commit>; debt of the touched files <154.50 -> 157.30>. The debt rises mostly because the program's front object and its contract each get the operation for reading a run in time; the check also counts eight imports against the layer table of `main`. <what TX's own table says of the eight>

**Part 2, the scope of 0.8.0.** Every acceptance item of the 0.8 line is met once TX is in. Recommended: release 0.8.0 when TX is merged, the open exit of F7 is tested (a tank on the MEA, CO2, H2O basis) and code health is above 9.0. These move to 0.9:
- the compiled Peng-Robinson kernel, with the faster call for the reactor (speed only);
- the Joback estimator;
- three phase-equilibrium items from 0.7: a record per solver attempt, the kinetic heater, a salt that disappears;
- the check of a property method's own reference state against its enthalpy.
The last two groups are in 0.8 by the user's cards of 2026-12-22, so only the user can move them.

**Question: merge TX, and release 0.8.0 without those items?**
- **A (recommended). Merge, and move the items to 0.9.**
- **B. Merge, and keep all items in 0.8.0.** The release comes later.
- **C. Do not merge yet.** The user writes what is missing.

**Default without an answer:** TX stays on its branch.

**Action on signature, A:** "Push wp/TX-FIX-C, and when its CI is green on all legs merge it into `main`, run F0, and push `main`, with the code-health FAIL as stated on this card; move SCALE-C, X13-WO2c, X11-EST, F5-TAIL and F4R-4 from 0.8 to 0.9 in the roadmap and the ledger."
**Action, B:** "Push wp/TX-FIX-C, and when its CI is green on all legs merge it into `main`, run F0, and push `main`, with the code-health FAIL as stated on this card; keep all open items in 0.8."
**Action, C:** "Keep wp/TX-FIX-C out of `main` and do what the user writes on this card."
