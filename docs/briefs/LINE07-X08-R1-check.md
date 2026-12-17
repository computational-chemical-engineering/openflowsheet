# LINE07-X08-R1-check: independent check of ruling 1 (the singular warm start)

`derivation-checker`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md`. Read-only everywhere except
your verdict file `docs/derivations/F6-X08-ruling1-check.md`, committed on `main` in
`/home/eajfpeters/Code/OpenFlowsheet` (stage that one path; message `LINE07: X08 ruling 1 check`). An engineer works
in the worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08` (branch `wp/X08`): read it, never write
there. Report 300 words.

**The claim** (`docs/derivations/F6-X08-batch-rulings.md` §1, lines 14-107, on main): ESCALATION F6-W4b3c-Q1's
singular warm start (rank 8 of 9 at the opening; the released port's ĥ column empty because its only Jacobian entry,
in `mch_energy`, is −ṁ_S2 = −0.0) is not a contract or solver defect but a coverage gap: sheet §4.10 triggers the
machine/heater/mixer forms on the **inlet**, while the outlet's ĥ loses rank when the **outlet's own** flow is zero;
the warm start's pattern (inlet flowing, outlet at zero flow) is exactly the one the E-F6-9 generator skipped as
`infeasible`. Ruling: a form triggers on the port of the connection whose field it labels, coverage judges every
pattern, riders (DECISION F6-W4b3c-2) are released by the dormancy of the point that reads them; converged roots
unchanged; the warm start then takes one restart where the reactivation hook seeds S2.

**Check, in this order:**
1. Re-derive the rank claim on your own: for each `std.*` unit with an energy row (sheet
   `docs/derivations/F6-std-seed.md` §4.3, 4.5, 4.7, 4.8; the forms table §4.10), which dormancy patterns of its ports
   (amounts exactly +0.0) make the unit block structurally or numerically singular under (a) today's inlet triggers
   and (b) the ruling's per-connection triggers. Does (b) leave every pattern regular, at converged roots and at the
   warm start's opening?
2. Hunt a counterexample: a pattern regular under (a) that (b) makes singular; a converged root whose numbers (b)
   changes; a unit where "the port of the connection it labels" is ambiguous (splitter, flash with routed outlets,
   mixer with several inlets); the D7 `+0.0` exactness premise (open question 3 of the note).
3. The cheapest numerical falsifier: the note's R1 step 0 predicts which patterns fail today. Name it, and if it runs
   in minutes against the worktree's `scripts/zero_flow_coverage.py` (`judge`, `run`; tests in
   `tests/f6/test_zero_flow_coverage.py`) with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH
   PYTHONPATH=src:.:scripts`, run it from a scratch script outside the worktree (no edits to it) and give the numbers.

**Verdict file:** verdict (`holds` / `holds with amendments` / `fails`), the re-derivation (at most 60 lines), each
counterexample tried and its outcome, the falsifier's numbers or why it was not run, amendments as exact text.
