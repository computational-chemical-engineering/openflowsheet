# LINE07-X08-design-round4: the Rachford-Rice termination (round 3 item 1 failed its digit gates)

Design lane, `architect`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md`. You write no production
code. Output: `docs/derivations/F6-X08-round4-rulings.md`, committed on `main` only (stage that one path; message
`LINE07: X08 design round 4 ruling`). Read code at `wp/X08` 6b3683f9 (`git -C /home/eajfpeters/Code/OpenFlowsheet show
6b3683f9:<path>`); an engineer may work in `.claude/worktrees/x08` (X08-R11b, coverage files only): never write
there. Probes in your own detached worktree under `~/.cache/line07/x08-round4/` (remove it at the end). Report 300
words. Hard budget about 150k context: this is one question; read by line range.

## The question

Round 3 ruling 1 (`docs/derivations/F6-X08-round3-rulings.md` lines 15-75) adopted for `_rachford_rice`
(`src/openflowsheet/phase/multiphase.py`, at 6b3683f9 after commit 1b0cfb6f) (i) Jacobi scaling and (ii) a per-slot
relative move stop at 4 eps, arguing that converged answers move only in last digits. X08-WO2c built it (log
`docs/F6_DECISIONS.md` `## X08-WO2c`, line 2990 on, in the worktree; read it whole, about 50 lines). Measured:

- c1-i (operand falsifier, 50-digit reference) and c1-iii (TP/PH table) MET.
- c1-ii STOP: 62538 RR calls over tests/f5, f6, t03_phase; 19707 bitwise. On 60895 calls where the old RR meets KKT
  to 1e-12, the new differs by up to **2.77e-4 relative** (bound 1e-12); 5949 listed calls are not trace-component
  points (worst MG-TBETA, z = (0.1, 0.9)). Engineer's cause: when a Newton step's decrease (~1e-22) is below F's
  round-off, the F-only line search halves until F ties; the tiny accepted moves then trip the 4-ulp stop with |g| at
  3e-12. The old RR has the same limit elsewhere: KKT holds for the old only on 442 calls and for the new only on 793.
- Open question 7: 52 calls reach the 500-pass cap, 82 take >= 100 (base maximum 48).
- c1-iv STOP: 220 phase solves move beyond |Δ ln n| 1e-8 (worst 5.44e-6), all on slots with β 1e-12 to 1e-8; 60
  solve_set set changes, all at the decanter's trace-H points (two identical slots become one). Route outcomes: 0
  changes; certificate verdicts: 0 changes. Battery green (4956 passed, 0 failed), F0 PASS, slice 8/8.
- Engineer's proposal (not taken, new numerics): accept a step when its predicted decrease is below about eps|F| and
  |g| falls, or stop on the Newton decrement.

Rule: (1) the RR termination and line-search acceptance that make the solve accurate to its conditioning on every call
(the Newton decrement, a gradient-based acceptance, or other), with the argument and what "converged" means for an
RR whose F is flat to round-off; (2) the digit gate c1-ii/c1-iv should have been (which moves are admissible at tiny
slots, the (γ) class, and whether the 60 trace-point set changes are the intended (α) effect); (3) whether 1b0cfb6f
stays as the base for the change or is reverted first. Give falsifiers with numbers (the round-3 operand falsifier
stays; add one bulk case such as MG-TBETA's z = (0.1, 0.9) with its 50-digit β; an iteration-count bound). Round 3's
c2 (`within_tau_beta`, lines 77-158) waits on this; say if anything in c2 changes.

## Output format

Ruling in one sentence per part; argument at most 15 lines; the work order (X08-WO2c2: files, acceptance with numbers,
Opus, reviewer at the package pass); falsifiers; at most about 120 lines.
