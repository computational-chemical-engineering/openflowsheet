# LINE07-F5-W2c (W2): the verifier at FLUID (C = 1 `single`) and X08.A13's verifier half

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
**Hard budget 150k context** (W2 agents ran 146-265k): at the cap commit what is complete, write in
`docs/F5_DECISIONS.md` where you stopped, end. No push. Report 200 to 300 words. Read narrowly (`grep -n`, `sed -n`);
do not read whole large files (`phase/multiphase.py` is about 1100 lines, `verify/split_checks.py` 519: read by
function).

This is the first W2 work order that changes `src/openflowsheet/verify/`. Its scope is the verifier side only. The
solver-side leftovers (`implicit_rows` for TV, PBETA, TBETA and for confined slots, per-slot output names, finding
F5-W2b-F1) are F5-W2c2, not yours.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08` (head ca2408bd, not pushed).
Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`. No other agent runs.

## What is binding (read these sections only)

- ADR 0064 (`docs/adr/0064*.md`) D7 (line 90) and Amendment 1's D7 clause (line 197: the spec row at PH/PS, its
  tolerance; without a stated tolerance the row is `unsupported`).
- `docs/derivations/LINE07-slice.md` D-S6 (line 111): the certificate of a v2-compiled run.
- `docs/roadmap/foundation-rulings.md` Q1.A7 (line 185).
- `docs/derivations/X08-decanter-registration.md` §6 X08.A13 (line 212), §3 (MG-NP), §5 tolerances; Ref
  `benchmarks/x08/reference.json` key `MG_NEARPURE`.
- `src/openflowsheet/verify/phase_check.py` (291 lines; the docstring lines 1-31 is its contract, `phase_check` line
  85: the early `unsupported` return at about line 99 is where `fluid_model != "split"` and C != 1 stop today).

## Facts

- At ca2408bd: battery 3962 passed, 28 skipped, 1 xfailed (F5-W2a4-1, strict), 0 failed
  (`~/.cache/line07/x08-w2b.log`); slice_e2e 8/8; F0 PASS; registry, records index, coverage matrix, ruff clean.
- The Q9 route (`tests/f4/test_q9_route.py` lines 202-229, X08 water through a turbine, native method,
  `fluid_model: single`): every check passes except 18 `unsupported`, the six `phase_admissibility.<point>.*` rows at
  `feed#feed`, `turbine#in`, `turbine#isen` (`UNSUPPORTED_706A2FCA`), so its verdict is UNVERIFIED. They are
  unsupported only because `phase_check` handles `split` families (VAPOR, LIQUID) and not the `single` family FLUID
  (`phase/labels.py:91`: a `single` method's family is `("FLUID",)`).
- `phase_check` must import nothing of `openflowsheet.phase` nor `material.point_eval`
  (`tests/f5/test_phase_check_c1.py` pins it). The solver's C = 1 `single` stability is root enumeration
  (`phase/trials.py` `enumerate_roots` line 315, `phase/stability.py` about line 289-330, `TAU_COMP` for "the same
  root"); the verifier needs its own route to the same judgement through the method's public face (`evaluate_phase`,
  `describe_method`), or a stated `unsupported` reason from D7's list.
- `verify/split_checks.py` and `verify/table_kit.py` hold the legacy `temperature_degenerate` logic
  (`is_temperature_degenerate`, `degenerate_split_rows`); they judge legacy lifted splits. Whether a native C = 2 run
  (MG-NP) reaches any of them, or reaches only `phase_check` (C > 1 is F5-W4's: X08 §12 row 5), is not known: find
  out first (item 2 below).
- Open records (do not reopen): F5-W2a3 R1/R2 (settle), F5-W2a4-1, F5-W2a5-5, F5-W2b-1..5, F5-W2b-F1, -F2.

## Task (one commit each, `F5-W2c: ...`, DECISIONs F5-W2c-n in `docs/F5_DECISIONS.md`)

1. `phase_check` at C = 1 on a `single` method: the six rows for FLUID labels (one FLUID slot; and two FLUID slots,
   the π = 2 two-root case, if the method's labels produce it). `equilibrium` at π = 2 is ln f equality between the two
   roots' fugacities; `stability` judges the inactive roots by the verifier's own enumeration at (T, P) through the
   method's face. How the verifier finds the roots without importing `phase/` is yours: take the reading that keeps
   `split` paths operation for operation the same, log it as a DECISION, and update the module docstring. Then the
   Q9 route's 18 rows are evaluated: update `test_q9_route.py`'s expectation to what they now give.
2. X08.A13 verifier half (Q1.A7 on MG-NP). First establish (and record in a DECISION) what the verifier runs on a
   native C = 2 MG-NP point today: through `flash_face` directly there is no certificate; find the narrowest route that
   gives one (an existing test helper that builds a native run, or the verifier's split rows called on the solver's
   answer). If the independent PH split at C = 2 exists only as F5-W4's `phase_check` at C > 1, do not build it:
   write the test as `not_yet_built(F5-W4)` (strict xfail or skip with the reason), and record DECISION F5-W2c-n
   moving A13's verifier half to F5-W4. If it does exist, test both clauses: no check reports
   `temperature_degenerate`; the independent split equals the solver's within the split tolerance, no substitution.

**Not this work order:** `implicit_rows` for TV, PBETA, TBETA or confined slots, per-slot output names, F5-W2b-F1
(F5-W2c2); `phase_check` at C > 1 and indicators (F5-W4); X08.A14, A15 (F5-W2d). Record a gap as a finding, not a
workaround.

## Acceptance (judged on these alone)

- C1: the Q9 route's 18 `phase_admissibility.*` rows are no longer `unsupported`; each passes, or the ones that cannot
  are `unsupported` with a D7 reason and the reason recorded as a finding. State the run's verdict (expected
  VERIFIED) and each row's value. A mutation test: one inactive root made more stable (or the active slot's amount
  shifted) makes `stability` (or `spec`) fail.
- C2: X08.A13's verifier half passes as stated, or is moved to F5-W4 by a recorded DECISION with the evidence.
- C3: `split` behaviour unchanged: `tests/f5/test_phase_check_c1.py` and the FB-04 slice route (S-2: every D-S6 check
  `pass`, VERIFIED) unchanged; the five X08 fixtures' flash results (MG-LL, MG-VLLE third and two-thirds, PR-LL,
  PR-VLLE, forward and reversed, `repr(FaceFlash)`) unchanged (`git diff ca2408bd -- src/openflowsheet/phase/` empty
  suffices); no served digest moves unless registered (the `without_<pkg>` pattern in
  `tests/test_t08_w2_surface_digest.py`); a moved `compiler_sha256` is expected and stated.
- C4: `tests/f4 tests/f5 tests/f6 tests/test_f1_*.py tests/test_f3_*.py tests/test_f8_*.py`, the surface suites
  (`tests/test_t07_*.py tests/test_t08_w2_*.py tests/test_m07a_surface_chain.py`) pass (the strict xfail stays);
  `python scripts/slice_e2e.py` SUMMARY PASS 8/8; `scripts/registry_builtin.py`, `coverage_matrix.py`,
  `records_legacy_index.py --check` clean; F0 `scripts/corpus_identity.py --check` PASS; ruff check and format clean.
  Run the battery once, at the end, through `.claude/skills/line07/run.sh x08-w2c <cmd>` (read the script's usage
  line first; the W2b gate commit ca2408bd shows how it was called).

## Report (200 to 300 words)

Commits; C1 with the verdict and the row values; C2's outcome and evidence; C3's check; C4 battery counts; findings.
Next work order (not yours): F5-W2c2.
