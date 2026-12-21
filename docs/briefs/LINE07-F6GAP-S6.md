# LINE07-F6GAP-S6: design-lane ruling on CAP-PILOT-2 STOP F6GAP-S6 (specifier)

Standing rules: `docs/LINE07_RULES.md`. Do not spawn sub-agents yourself. Do not push. Write no production code.

## Task

GAP-1 (rulings `docs/derivations/F6GAP-rulings.md` §2, amended through A4 §12) is built on wp/F6GAP (worktree
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f6gap`, head a724106c, clean). Engineer 9 stopped on one
parameter of G1.7 with STOP F6GAP-S6. Rule it in one appended section `## 13. Amendment A5 (2026-12-21): STOP S6`,
amending G1.7 in place if its wording changes. Commit on wp/F6GAP with message `F6GAP: rulings A5 (S6)`.

Read in `docs/F6GAP_DECISIONS.md` (headings by `grep -n '^## '`), whole: **STOP F6GAP-S6** (line ~283). Facts it
records: G1.7 checks the P columns of H-dot and each o_p (G1.5's served items h, s, v, Z, cp, both families) against
central differences of points re-opened at P(1 +- 1e-5), bound 1e-6. Over 55 (output, case) pairs all pass except
cp_L at TH-C1/C (1e4 Pa, 318.956 K): 1.211e-6. Worst others: H-dot 4.53e-9, cp_L 3.32e-8 at W-101325. The mutation
control (o_T tau' omitted) fails every pair by at least 3.66e-2. The column cp_L,T tau' + cp_L,P: each part checks on
its own (cp_L,T to 1.4e-8, cp_L,P to 2.5e-8, tau' within 1e-12 by G1.2). Along saturation the discrepancy vs step:
1.2e-6 to 1.4e-6 at 1e-5 and 1e-6, 8.4e-7 at 3e-5, 2.5e-7 at 1e-4, 6.4e-8 at 3e-4, 6.7e-7 at 1e-3. cp_L sits near its
minimum (about 308 K), changing 2e-8 relative over the stencil, so per-point noise of order 1e-12 J/(mol K) from the
re-opened liquid root and Tsat solves is 1e-6 of the difference. Currently a strict xfail on
`tests/f5/test_f6gap_gap1.py::test_g1_7_p_columns_against_central_differences[TH-C1/C-0.0-cp]`; no tolerance widened.

## Rule

(1) Is the miss a falsifier limit (reference noise) or a column defect? Say what evidence settles it; if a cheap
falsifier decides (for example a Richardson or complex-step-free composed reference: cp_L,T tau' + cp_L,P each from
their own converged differences, or a higher-precision re-open), name it exactly with its acceptance number so the
engineer runs it. (2) G1.7's acceptance line for cp (all cases, not only TH-C1/C): the reference and bound, stated
before the run, with no case dropped. (3) What the next engineer does, in order, and whether the strict xfail goes.
Say whether Desk card `ofs-line07-f6gap-m3-reading` (version 2; text `docs/briefs/F6GAP-S12-card.md`) or B8 (2) of
`/home/eajfpeters/Code/OpenFlowsheet/docs/briefs/CAP-PILOT-2.md` must change (replacement wording if so).

Context, not for ruling: the orchestrator read B9 (DECISION F6GAP-B9) and ordered paydown (2) (saturated-beta
certificate functions out of `verify/phase_check.py`, bit-identical, no compiler move) before the candidate; B3 is
re-run at the candidate after A5's edits.

## Report (150-250 words)

The ruling in a few lines, the commit SHA, the card/B8 answer, what the next engineer does first.
