# LINE07-FL1-FIX: fix round of ADR 0064 Amendment 4 (FL1) (specifier)

Design lane, `specifier`, fresh. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md`. Writes no
production code. Commit on `main` (docs, the reference scripts and their JSON; named paths only, another specifier
commits on main at the same time; do not push). Budget about 200k context; read by `grep -n`/`sed -n`. Report 200-300
words. Local runs: export `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1`; interpreter
`/home/eajfpeters/Code/OpenFlowsheet/.venv/bin/python`; current numerics at
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/rr` (wp/RR f7952f53).

## The task

Apply both checks of FL1 and STAB1's consequences to ADR 0064 Amendment 4 (`docs/adr/0064-F5-phase-equilibrium.md`
:280) and its derivation `docs/derivations/FL1-ph-flash-set-change.md`, in place. Keep
`docs/derivations/scripts/fl1_reference.py --check` passing (41 claims now; regenerate its JSON if values are added).
Log in `docs/F5_DECISIONS.md` under "FL1-FIX". Another specifier amends
ADR 0081 (VS1) at the same time: do not edit ADR 0081 or its derivation. Amendment 5 (STAB1, ADR 0064 :462) is the stability test FL1 now rests
on: cite it, do not restate it.

## Inputs (read in full; they are short)

- Derivation-checker: `docs/reviews/FL1-derivation-check.md` (32 lines): claims 1, 2, 4 hold with rank X = S and
  "affinely independent" for S >= 3; claim 3 holds for an exact test only (A5 checks tm* >= -tau_tm, not >= 0); claim 5:
  "fires only at an invariant change" fails, G2 (one slot unmatched on each side, S - 1 shared) is the general rule;
  the measured misfire at z_W = 0.001 on [300, 342] K.
- Codex: `docs/derivations/FL1-CHK-codex.md` (15 lines). The orchestrator's summary is the "codex FL1-CHK answered"
  entry of `docs/LINE07_DECISIONS.md` (grep it): A5's "no witness" includes `unsupported` (`stability.py:402`);
  explicit final amounts, residual, balance, spec, no collapse; LinAlgError in the speculative try is a failure with
  the bracket intact; conditioning beyond rank; remove "settling is cost-only"; §2.1/§2.3 conditions (rank X = S,
  feasible interval, regular blocks); keep A14; FL1.A3 is impossible as written.
- STAB1's consequences: `docs/derivations/STAB1-trial-coverage.md` §10 (:422-474) and codex STAB1-CHK item 4
  (`docs/derivations/STAB1-CHK-codex.md`): A5 checks the actual result `pass` (stable is the reason), requires usable
  coverage per candidate, rejects all-refused (no vacuous `local` pass), keeps `unassessed` distinct (FL1.A17 exists
  from STAB1-FIX: keep it consistent); re-measure N_TP per PH flash with F5-trials-v2 (changed intermediate TP phase sets
  may move PH bracketing; the drum prediction was 44 -> 6); exercise WH-340 and compare the early and fallback paths
  each against independent truth, not against each other.

## Do not reopen

The early-union design itself (both checks support it), the bit-identical fallback, the (200, 1000) K box.

## Output

Amendment 4 and the derivation amended in place, with a "Fix round (2026-12-16)" note at the end of Amendment 4 that
lists each item above and where it landed. Report: the trigger rule as now stated, A5 as now stated, N_TP re-measured,
new or changed assertion ids, anything not applied and why, open questions for the user (keep OQ-5 with its default).
