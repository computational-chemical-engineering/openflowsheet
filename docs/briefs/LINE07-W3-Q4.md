# LINE07-W3-Q4: root index of a density branch across a root-count change (architect ruling)

Design lane, `architect`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md`. Budget about 120k
context: read the anchors below by `sed -n` range, not whole files. Writes no production code. Report 200-300 words.

## Question

W3-R1-3 stopped at rulings §11 Q-4 (`docs/derivations/W3-round1-rulings.md` §3 lines 85-107, §11 line 242). Rule how a
`single` (`fluid_model: single`) FLUID slot's held root is read when the number of real roots of the cubic changes
between its opening and a later evaluation, so that the unrestricted TP flash of `cubic.pr-v1` is total on the method
box (the invariant §3 states), and give the work order that builds it (row R1-3b: files, steps, acceptance numbers,
identity statement).

## Facts (measured, wp/W3-R1-3 78bcfab9; `docs/W3_DECISIONS.md` section `## W3-R1-3`, F1-F3, has the root table)

- `cubic_roots` (`src/openflowsheet/methods/cubic_pr.py:195-215`) returns real roots Z > B ascending, shape (3, N),
  a lone real root at index 0 and NaN at 1, 2. A slot holds an integer `root`; `_at` (`phase/multiphase.py:229-238`)
  and `implicit_rows` (`multiphase.py:865-876`) read `present[root]` and raise `root_absent` when false.
- z = F9 (EDC, VC, HCl) = (0.25, 0.375, 0.375), T = 380 K: at 1013250 Pa every phase has three roots and TP returns
  β_V 0.8945263064980584 (50-digit 0.89452630649805795945). At 1094850 and 1094880 Pa the **equilibrium vapour has one
  real root** (Z = 0.91196; the liquid has three; z has three, the opening takes root 2). Successive substitution moves
  the vapour slot into the one-root region, the vapour branch sits at index 0, `_at` reads index 2 and raises. The
  two-phase sets are stable (50-digit tm_min −5.3e-51, −1.9e-50, 0.0). PH at (z, ĥ, 1094850) fails at the bisection's
  second midpoint, 380 K. This one cause gives PB-D prop's 80 invalid trials (STAGNATION), PB-D hint's `unsupported`
  and PB-B hint's iteration-1 BOUND_BLOCKED (F3; its x0 opening T is 277.27 K, not 379.64 K).
- Falsifier (F2, diagnostic only): a face proxy reporting the lone root at every index makes all four states match
  the 50-digit references (β_V within 4.4e-16, PH T rel 2.2e-16), but the closure then records
  `root_switch(point, FLUID)` (tie to index 0), so a warm start from that closure into a three-root state puts the
  vapour slot on the liquid root.
- Orchestrator observation (not measured): the asymmetry runs the other way too. A slot opened on root 0 (liquid-like)
  at a three-root state, evaluated where one root remains and that root is vapour-like, reads index 0 without a raise
  today: a silent branch change. Check whether that path exists and whether your rule must cover it.

## Constraints already registered (read these, do not reopen them)

- Q4.R6 (`docs/roadmap/foundation-rulings.md:607-614`): each FLUID slot keeps the root **(density branch)** it opened
  on within an attempt, never re-selected at an iterate; a lower-Gibbs root at closure is a Q5.R3 witness, and the
  next opening records `root_switch`.
- `root_absent` notice text (`src/openflowsheet/messages/catalogue/notices.yaml:134-151`): past a spinodal the held root
  stops existing, the state is outside the domain, the solve steps back. Keep this behaviour where the branch has
  really vanished.
- Rulings §3: no warm bracket for the PH bisection (rejected: moves every PH opening's bits). `root_absent` from a
  bisection midpoint is never a correct outcome.
- F5-W2a4-1 (`docs/F5_DECISIONS.md:632-646`): root switch at an unchanged rendering has no reopen route today; do not
  widen into it unless your rule needs it.
- Identity: no change to bytes of any run that does not raise `root_absent` today, unless you name each moved case and
  why (F0 `scripts/corpus_identity.py --check`, coverage matrix 50 VERIFIED, slice 8/8 must stay).

## Candidates (the engineer's; you may rule otherwise)

(a) Method layout: the lone root reported at every index (moves `PhaseModelValues` at every one-root point;
`phase/trials.py` root loops see duplicates). (b) Flash rule in `_at` and `implicit_rows`: a held root absent where the
model has exactly one root reads that root if it is on the slot's branch, label unchanged; the closure's `root_switch`
decides by branch (larger Z for a slot opened on the top root), not index order. Engineer prefers (b). Say how "on the
slot's branch" is decided at a one-root state (the vapour/liquid character rule O-11, Z against an inflection, or
another test) and what happens when the lone root is on the other branch.

## Output

Append `## 12. Q-4 ruling` to `docs/derivations/W3-round1-rulings.md` on branch wp/W3-R1-3 in worktree
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3-r13` (commit that path only, do not push): the rule, its
justification, the hazard F2 named and how the rule removes it, the R1-3b row (Opus; files; steps; acceptance: the
three strict xfails in `tests/w3/test_w3_flash_totality.py` pass against the 50-digit references within 1e-12, PB-D
prop with 0 `root_absent` invalid trials, R5.A5/A6 as §9 states, F0, matrix 50, slice 8/8), and any new question with
a default. A cheap numerical check of your branch test against the root table is welcome; name the script and result.
