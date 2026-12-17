# LINE07-FL1-WO1: the early union at an invariant set change (opus-engineer, fast lane)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules:
`/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read the "Fast lane" rule: wall-clock time matters; no
design round, no re-check that the card does not require). Worktree
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/stab1`, branch `wp/STAB1` (the combined STAB1+FL1+VS1 branch),
head e94c384f (STAB1-WO1 done and judged). Commit named paths; log DECISIONs in `docs/FL1_DECISIONS.md` (new,
append-only); do not push. Budget about 150k context: at the cap commit what is complete, write where you stopped, end.
Report 200-300 words including your wall-clock time.
Local runs: `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1`, interpreter
`/home/eajfpeters/Code/OpenFlowsheet/.venv/bin/python`, `PYTHONPATH=src`. Long runs: log to a file, read the summary.

## The task

Implement ADR 0064 Amendment 4 (Accepted 2026-12-16, card `ofs-line07-fl1-accept` A, OQ-5 = no), work order FL1-WO1
of its table: in `phase/multiphase.py` `_bracketed`, one private gate-and-union helper, the EU switch, docstring 64-k;
tests `tests/f5/test_fl1_early_union.py`. The method is the textbook one (Michelsen 1987; Michelsen and Mollerup
ch. 11-12): at a bracket whose ends share a phase and hold S slots, solve the union with T as an unknown instead of
bisecting T to the invariant point; accept it only on the amendment's explicit checks and one stability pass (A5),
else today's bisection runs bit-identically. FL1-WO2 (re-pins, F0 `--diff`, manifest) is NOT yours: the branch does
one re-take at the end.

## Read (by section; `grep -n '^#'` first)

- `docs/adr/0064-F5-phase-equilibrium.md` "## Amendment 4" (line 280 to 604): Decisions (64-j, 64-k and the A-gates),
  "Exit test E-F5-11" (FL1.A0 to A18 and tolerances), "Work orders", "Fix round (2026-12-16)".
- `docs/derivations/FL1-ph-flash-set-change.md` by section, only where the ADR cites it.
- Reference: `docs/derivations/scripts/fl1_reference.py --check` (49 claims), `fl1_reference.json`.

## Facts established

- The X08 decanter drum sits within 1e-8 K of the three-phase point T₃; today's T-bisection runs about 42 steps,
  each a tau_beta closure (3 slots, 2 components, π > S): 205 TP flashes at the drum (H6 confirmed, FL1 §2). Codex's
  drum-only early-union probe: F5 CONVERGED VERIFIED, 9 drum calls with 5 Newton steps; diagnostic F5D about 10.8 s.
- STAB1-WO1 is on this base (F5-trials-v2; reasons `trial_search_incomplete`/`trial_search_refused`; claim
  `inconclusive`): FL1.A16 and A17 (a) are now runnable, not `blocked`. STAB1-F1 (A5 accepts iff `pass` with usable
  coverage; every unsupported reason and an uncovered pass rejects as `unassessed`) is in the amendment's fix round text.
- Pins already moved on this branch (do not re-pin; the re-take does): `compiler_sha256` (612a676a now), descriptor
  count 95, `test_q5_a4_pr_lle_state`, `test_native_method_flashes_bitwise_as_before`. Yours will add to that list.

## Acceptance (judged on this alone)

- FL1.A0 to A13, A15, A16, A17 (a) to (d), A18 (flash level) pass in `tests/f5/test_fl1_early_union.py`.
- `tests/f5`, `tests/f6`, `tests/x08`, `tests/test_t03_phase*` green except working pins that move: list each (test,
  old, new, cause) in `docs/FL1_DECISIONS.md`; a pin moving where no union is accepted is a STOP.
- FL1 OQ-1 trace, OQ-2 floor, OQ-3 answer, OQ-6 count recorded in the decisions file.
- One F5 cold timing (N=1, `time`, quiet host not required; label it diagnostic) and the drum's TP-flash count.
- F0 `scripts/corpus_identity.py --check` outcome listed; `fl1_reference.py --check` PASS; ruff and mypy clean.
