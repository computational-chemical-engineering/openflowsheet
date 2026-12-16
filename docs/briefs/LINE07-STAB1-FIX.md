# LINE07-STAB1-FIX: fix round of ADR 0064 Amendment 5 (specifier)

Design lane, `specifier`, fresh. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md`. Writes no
production code. Commit on `main` (docs, the reference scripts and their JSON; named paths; do not push). Budget about
200k context; read by `grep -n`/`sed -n`. Report 200-300 words.

## The task

Apply both checks of STAB1 to ADR 0064 Amendment 5 (`docs/adr/0064-F5-phase-equilibrium.md` :462) and its derivation
`docs/derivations/STAB1-trial-coverage.md`, in place; regenerate `docs/derivations/scripts/stab1_reference.json` and keep
`stab1_reference.py --check` passing; log in `docs/F5_DECISIONS.md`. Read the two checks first, in full:
`docs/reviews/STAB1-derivation-check.md` (derivation-checker) and `docs/derivations/STAB1-CHK-codex.md` (codex). The
orchestrator's judgement of them is the last two STAB1 entries of `docs/LINE07_DECISIONS.md` (grep "STAB1-CHK judged").

## What to change

1. Wording must-fixes (checker): §2 states assumption (a), the reference phase on its own least-Gibbs root; (V)
   requires uniqueness only among points with at least two roots; §1 "certify" -> "pass", with the measured caller (the
   verifier's bracketed re-flash of a stream point, `stream_point.L`); §5 "only if" -> "if". Codex item 1: §2's sign
   agreement holds after minimising the scale or at s = 1, not at arbitrary s; keep the threshold distinction; §6.4's
   claim that only the largest branch lacked a start is not established by Theorem 1: qualify or support it.
2. The skip rule (DECISION LINE07-STAB1-skip): the default becomes "skip the exp(d) job only once a valid negative
   witness is already retained". State what that saves and costs on F5's decanter run with
   `docs/derivations/scripts/stab1_f5_count.py` (counts with the proposed skip +1 043, without +3 885, on 14 634: give
   the new number). Add codex's synthetic binary as a registered panel case (item 2: Tc 343.235 K, Pc 1256981 Pa,
   omega 0, kij 0.775 symmetric, T 300 K, P 1e6 Pa, z (0.89621, 0.10379), reference root 2; exp(d) ends x1
   0.877047302543, tm* -0.00019227065027) with an exit assertion. Record the proposed skip (excluding trivial ends) as
   the rejected-for-now alternative with what proof would admit it. The verifier runs exp(d) without a skip.
3. Claim and grading (checker item 6, codex item 4): a `refused` job must not let `local` pass vacuously; all-refused
   is a rejection, not a pass; keep `unassessed` distinct. Witness data: keep the witness's W, root and score separate
   from terminal convergence; a negative line-search point proves instability but is not a stationary minimum and does
   not supply a D5 seed or indicator by itself (say what does); define priority among nonfinite, trivial, superseded,
   refused and capped ends; rescore and test triviality on the reporting root; dedup by model, root policy and W.
4. §10 (what FL1 and VS1 must change), codex item 4 in full: FL1 A5 checks the actual result `pass` (stable is the
   reason), requires usable coverage per candidate, rejects all-refused; re-measure N_TP per PH flash (changed
   intermediate TP phase sets may move PH bracketing); VS1 runs a superset of the solver's jobs (no skip), the binding
   mutation (VERIFY-1) and an explicit failure on WH-340; both early-union paths against independent truth, not parity.

## Do not reopen

Theorem 1, Corollary 1, exp(d) as a generator (both checks agree). Do not re-measure the WH-340 numbers.

## Output

The amended files in place; a "Fix round (date)" note at the end of Amendment 5 listing each item above with where it
landed; the report: the new skip rule's cost, the new exit-assertion ids, anything you could not apply and why, open
questions for the user (keep STAB1-Q4..Q6 with defaults).
