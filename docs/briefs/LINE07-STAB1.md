# LINE07-STAB1: the stability trial set misses a vapour basin (ADR 0064 D2 amendment) (specifier)

Design lane, `specifier`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md`. Writes no production
code. Commit on `main` (docs only, named paths). Budget about 200k context; read by `grep -n`/`sed -n`. Report 200-300
words.

## The question

The shipped stability test (ADR 0064 D2, trial set `F5-trials-v1`) certifies a state as stable when it is not. Derive,
from first principles, what a registered trial set must cover so that a finite local search does not miss a phase the
model admits, and write it as a proposed ADR 0064 Amendment 5 (a new built-in trial set, e.g. `F5-trials-v2`, plus the
claim rule when coverage cannot be shown) with numbered, falsifiable exit tests and machine-checkable reference values.
FL1 (ADR 0064 Amendment 4, proposed) and VS1 (ADR 0081, proposed) are built on this test; state exactly what each must
change because of your answer.

## The defect (two independent sources; do not re-measure the numbers, reproduce them only as exit-test values)

- FL1 derivation check, claim 3: `docs/reviews/FL1-derivation-check.md:15-22`.
- codex, independently on f7952f53: `docs/derivations/STAB-1-codex.md` (verbatim). Key facts: PR, z = (W 0.1, H 99.9)
  mol, 340 K, 1 atm. Shipped TP returns single L1, claim local, tm_min 0.56282754. All trials (Wilson vapour, Wilson
  liquid, near-pure) evaluate root 0 at every iterate; both Wilson starts (normalised W_W 0.00033634 and 0.00296927)
  return to the feed. A root-2 scan gives TPD -0.04236432 at y_W 0.10071 (340 K), -0.07020451 (341 K). Starting at
  W = exp(d) (ideal-vapour estimate, normalised 0.10614944) or (0.1, 0.9) stays on root 2 and converges to
  tm* = -0.043274496, y_W = 0.10070038. Truth for PH at H = -2329502.22802 J: L1 + V at 339.998060949665 K,
  x_W 0.000583773154, y_W 0.0612288557, betaV 0.00686332393. Fixed 340 K split: betaV 0.00687848.
- No registered certificate is known wrong: the seven `fl1_reference` states and F5's PR-LL scan clean (codex item 4).
  That is not a corpus-wide clearance; say what evidence would be.

## Read first

- ADR 0064 (`docs/adr/0064-F5-phase-equilibrium.md`): D1 (:15-48), D2 (:49-56), exit tests (:117), Amendment 3 (:202,
  the face rule and the root rule), Amendment 4 (:280, FL1's A2 and A5).
- The code (wp/RR, current numerics): `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/rr/src/openflowsheet/phase/trials.py`
  (module docstring :1-40: generators, the FLUID minimum-Gibbs root rule Q5.R3; `run_trials` :284) and
  `phase/stability.py` (`stability` :82).
- ADR 0081 (VS1) D4 (check (5) on the claim) and the two checks of it: `docs/reviews/VS1-derivation-check.md`,
  `docs/derivations/VS1-CHK-codex.md` (item 1, VERIFY-1: the check does not bind the claimed T, P to x; still one
  source).
- ADR 0080 D2.9, D4, D5 (a trial-set change is an algorithmic change: what re-pins, what stays bitwise).

## What to settle (codex item 3 is input, not a ruling)

1. Why the minimum-Gibbs root rule at each trial composition does not make a local search cover the vapour basin
   here (codex: the selection is right pointwise; the basin is never entered). State the coverage requirement in terms
   of root branches and basins, including minority phases.
2. The generator set: exp(d), branch-directed starts (each start run on each admissible root branch?), the existing
   Wilson and near-pure starts. Cost per stability test against today's (the user: solver speed is essential,
   `docs/LINE07_RULES.md`); give the count of extra tm* evaluations for F5's fixtures.
3. Witness retention (any valid negative tm* found on any branch is kept) and the claim: when the set cannot show
   coverage, `claim` is `inconclusive`, not `local` passing as stable. Where the claim levels live and who reads them.
4. Exit tests: this case must be rejected as single L1 by TP and PH, by the solver and by VS1's check in regression;
   an independent binary scan (two roots, a dense grid) as the oracle on a registered panel of binary faces (W/H,
   and at least two others you choose with a reason); FL1's early-vs-fallback comparison exercised on this case.
5. Migration: which F0 corpus entries and pins move (ADR 0080 D4/D5), and whether FL1 and VS1 must be re-sequenced
   behind this amendment or can absorb it.

## Already ruled out (do not propose)

- A fixed root index, or Wilson starts alone (codex item 3; measured above).
- Treating FL1's A5 explicit pass as sufficient (FL1 check claim 3, gap 1; codex item 3).

## Output

ADR 0064 "## Amendment 5 (proposed, <date>, LINE07-STAB1)" in place, a derivation note
`docs/derivations/STAB1-trial-coverage.md`, machine-readable reference values beside it, a log entry in
`docs/F5_DECISIONS.md`. No register entry (the orchestrator takes R-1091). Report: the coverage rule in two sentences,
the generator set, the cost, the exit-test ids, what FL1 and VS1 must change, open questions for the user.
