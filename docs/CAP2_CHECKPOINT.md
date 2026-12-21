# CAP-PILOT-2 checkpoint (engineer 9, 2026-12-21; engineer 10 note below)

Brief `docs/briefs/CAP-PILOT-2.md` (main repo), rules `docs/LINE07_RULES.md`, ruling
`docs/derivations/F6GAP-rulings.md` (§2 GAP-1; A4 = §12), decisions `docs/F6GAP_DECISIONS.md`.
Earlier: GAP-2, F0 re-pin, GAP-1, A4 steps 1-4 (engineers 1-8). **S6 closed by A5** (rulings §13;
engineer 10, 466b5eb4, DECISION F6GAP-S6-A5: G1.7 worst 4.679e-9, mutation min 3.657e-2, 30 ids pass).
Engineer 10 next: paydown (2) (B9 ruling), candidate, B3 re-run, B2, B7a, B8, B1, CAP2_ACCEPTANCE.

## Done (engineer 9)
- **ee600685** G1.7 and G1.10 in `tests/f5/test_f6gap_gap1.py` (101 passed, 1 xfailed). G1.10:
  11 edges, saturation |value| <= 4.76e-14, spec 0.0, none `unsupported`; ±1e-5 K: W-450
  2.167e-7, R-327353 3.155e-7, all fail; β 0.25 both slots, no saturation row (DECISION F6GAP-9).
  G1.7: 55 pairs, mutation >= 3.66e-2 everywhere; Ḣ worst 4.53e-9; **cp_L at TH-C1/C 1.211e-6 >
  1e-6: STOP S6** (strict xfail on that one parameter; diagnosis: the partials are each accurate
  to <= 2.5e-8, the saturation-curve difference is noise-limited for cp near its minimum).
- **be604886** PERF-2 re-take (DECISION F6GAP-PIN-6): F1 c9fa29e7, F5D e3910dfe; `without_perf2`
  `provides_moved`; `tests/test_perf2_reconstruct.py` 32 passed, 8 skipped.
- **f8df7b1a** register R-1127 (GAP-2, F2), R-1128 (M3 reading, F5).
- **5bab4d67** `f6_equivalence.py --summary` plus its test.
- **10e5cc62** B3-B6 end measurement at src 5bab4d67 (MEASURED F6GAP-B3): 9/9 ids, no dup or
  skip, 9 digests equal; step 1 7 of 9, step 2 3 of 4; GAP-3 TH-R1 and GAP-4 GP-M2 lines; controls
  3 fail; parity PASS; reference --check PASS. `test_parity.py` list moved to [GP-M2, TH-R1].
  B9 rises logged with reasons and two paydown items (DECISION F6GAP-B9; DIFF FAIL 160.3 -> 179.9).

## Next, in order
1. Orchestrator: route **STOP S6** to the design lane (G1.7's o_p reading for cp, or its reference);
   decide B9 (accept the logged rises, or paydown (2): move the 4 saturated-β functions out of
   `verify/phase_check.py`, outside `COMPILER_MODULES`, then re-run B3 at the new SHA).
2. B2 numbers from the written `benchmarks/f6/equivalence.json` (G2.9: GP-M1 std VERIFIED, S2
   C2H5OH bitwise +0.0; GP-M2 std not refused) and the G2 tests' run.
3. B7a F0 (`scripts/corpus_identity.py --check`); B8 in full (gensweep, moved-pin consumers, whole
   tree ruff and format, mypy, `git merge main` + touched suites, POSIX paths, manifest schema).
4. `docs/CAP2_ACCEPTANCE.md`: B1 table G1.1-12 (as amended by A4) and A4.1-A4.6 with node ids, B2-B9.

No job running. Scratch evidence in `~/.cache/line07/f6gap-e9/` (b3.sh, fresh.sh, base tree,
run-base/run-head). Whole-tree ruff not re-run since fca400b7 (touched files clean).
