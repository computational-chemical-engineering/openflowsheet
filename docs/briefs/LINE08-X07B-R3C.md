# LINE08-X07B-R3C: check of the rule that compares two certificates of a nearly singular matrix

`derivation-checker`. Worktree `.claude/worktrees/x07b`, branch `wp/X07b` (another agent commits there too: use `git commit -- <your path>`, touch nothing else). No production code, no edit of the ruling. Do not spawn sub-agents, do not push. **Budget: 80k tokens planned, 130k hard stop.**

**The claim** is section 11 of `docs/derivations/X07b-ruling-1.md` (head 000e5a402), 11.2 to 11.5 and 11.7. In short, for a matrix A with `N` = its 1-norm, `e` = the estimate of the 1-norm of its inverse, `r` = 1/(N e):

1. A relative perturbation h of A moves r by at most h (1 + r)/(1 - h), and moves e relatively by up to h/r.
2. So two sound certificates of one state are compared by r with the floor 1e-14, and by e only where the greater r is at least 1e-14/1e-9 = 1e-5 (E2).
3. In each document e must equal 1/(N r) of that document within 1e-9 relative, without a floor (E1).
4. What is lost is only a consistent move of e and r under r = 1e-5 that moves r by no more than 1e-14 (11.4).
5. Between two records that the program wrote, the rule can turn a `MISMATCH` into a `MATCH` and never the reverse (11.7).

**Do this.** Derive 1 on your own before you read 11.2. Then look for a counterexample to each of 2 to 5. Places to look first:
- e is an *estimate* (a lower bound from an iteration that picks columns), not the norm: does 1 carry over, and what happens when two kernels pick another column? 11.9 names this; is what it says right, at r above and below 1e-5?
- the difference of the two *states* (not of the roundoff in one factorization) moves A: does the floor 1e-14 hold the cases that ADR 0025 promises, and does the text claim more than was measured?
- 5: E1 is a new demand. Is there a program path that writes e, N and r so that E1 fails (a rounded or scaled member, another norm, an estimate taken from another factorization, an older schema)? Read where the members are written: `src/openflowsheet/verify/regularity.py` and its callers.
- the table 11.4 against the comparator's code (`src/openflowsheet/run/compare.py`): is any alteration that is refused today, and accepted under the rule, missing from it?
- the measured table in 11.2: its two columns 1e-8 and 1e-5, with your own matrix and not the ruling's scripts.

**Runs.** `.venv/bin` of the root checkout first on PATH, `PYTHONPATH=src:scripts`, OPENBLAS/OMP/MKL threads 1, one process at a time, each under 2 minutes; run them directly, not through `light.sh` (its queue is an hour long today). Scripts in `~/.cache/line07/x07b-r3c/`.

**Output.** `docs/derivations/X07b-ruling-1-check.md`: at most 80 lines; for each of the five claims HOLDS, HOLDS WITH A CORRECTION (the corrected text) or FAILS (the counterexample with numbers), and how it was checked. No em dashes.
**Report (at most 200 words):** the five verdicts; corrections the amendment's text needs before it goes to the user; what you could not decide; head.
