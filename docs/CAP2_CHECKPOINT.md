# CAP-PILOT-2 checkpoint (engineer 7, 2026-12-21)

Brief `docs/briefs/CAP-PILOT-2.md` (main repo), rules `docs/LINE07_RULES.md`, ruling
`docs/derivations/F6GAP-rulings.md` (§2 GAP-1, §11.2 item 6), decisions `docs/F6GAP_DECISIONS.md`.
Earlier: GAP-2 done; F0 re-pin ca3a6da2; GAP-1 steps 1-2; certificate rows f28c99b8 (F6GAP-7,
flagged); registry b496f09a; compiler pin 3f0dac8b. F6GAP-6 held for the reviewer (unchanged).


## STOP F6GAP-S5 RULED: A4 (6d7a274d, 2026-12-21, orchestrator note)
A4 = rulings §12 (G1.4, G1.5, G1.6 amended in place). S5: G1.5 bitwise +0.0 stands; on the PBETA route build the rows
from §2.2's table without the amount term (COMPILER_SHA256_PIN moves, F6GAP-PIN-5). F6GAP-6: E2 stays at the material
layer, G1.4 asserts a zero, not its sign. F6GAP-7 accepted, amended: `capture` drops the empty slot only on the
saturated-beta route. E7-1: harness reads T, beta, amounts from the run's own point at a connection; no beta tolerance.
Next engineer, in order (§12.6, §12.7 acceptance lines): (1) record every Jacobian row before any edit; (2) S5 edit and
re-pin (A4.1, A4.2, A4.4); (3) capture amendment (A4.3); (4) harness fix, step 1 on the 9 frozen ids (A4.5 TH-C1
equivalent, A4.6); (5) G1.7, G1.10, PERF-2 re-take (after (2)), B3-B9, CAP2_ACCEPTANCE. Card v2 and B8 (2) unchanged.
## Done (engineer 7)
- **TH-C2 Watch resolved, b7fadc9f (DECISION F6GAP-8):** a harness defect, not a divergence.
  `G#isen` (325.3748421590814 K = CoolProp isentropic T, rel 3.2e-13) was held by S5's
  `_own_points` against S2's actual outlet (336.3204458395399 K, η 0.75). Std vs legacy at every
  connection within D2.1 (T ratio ≤ 1.14e-7, Ḣ ≤ 3.6e-9; S5 263.0737275397669 vs ...668 K).
  Fix: an entropy-specified point not at a connection is skipped. Live after: TH-C2 step 1
  equivalent, own [4, 0]; GP-M1 equivalent, [2, 0] (same defect before); GP-C1 (3, []) unchanged.
- **FINDING F6GAP-E7-1 (design lane, not a STOP, brief §6):** TH-C1 step 1 still fails only on
  `S5.beta 1.055e-17 vs 0.0` (D2.1 has no β floor) and R1 band `near S5.VAPOR`: the harness's PH
  sibling (F6WO6-4) re-flashes ĥ one ulp above h_L; the run's own βP point is exact (+0.0, 1.0).
- **Step 3 (matrix), 4fca68a0:** `coverage_matrix --write` exactly the
  two separator rows move to `built` (VERIFIED, 1 attempt), 154 rows equal; counts 56 / 5 / 17 /
  52 / 26 of 156 (prediction met); two limitation entries removed; E-F6-4 test, rc10 54 -> 56,
  ADR 0062 D2 and ADR 0065 count errata, and the class/case count pins in
  `tests/f6/test_coverage_ci.py`, `test_coverage_cases.py` in the same commit (matrix tests: 48 +
  23 passed after the pins).
- **G1 tests 1f691b44** `tests/f5/test_f6gap_gap1.py`: G1.1, G1.2, G1.3, G1.4, G1.6, G1.8, G1.9:
  46 passed. **STOP F6GAP-S5:** G1.5's intensive (h_L) n and β columns are not +0.0 (≤ 1.8e-12 at
  W-101325 β 0.25 n 1 and four n 2.5 edges); held as `xfail(strict=True)`; default in the file.

## Open STOP (orchestrator routes): F6GAP-S5 (with F6GAP-6, one ruling).

## Next, in order (work not depending on S5)
4a. G1.7 (P columns of Ḣ and o_p against central differences at P(1 ± 1e-5): W-101325,
    TH-C1/C (1e4 Pa), TH-C2/E (2e5 Pa), β 0, 0.25, 1; worst ≤ 1e-6 rel; mutation o_T τ' omitted
    fails > 1e-2) and G1.10 (certificate rows at every edge state; ±1e-5 K saturation falsifier at
    W-450, R-327353; expected 2.17e-7, 3.15e-7) into `tests/f5/test_f6gap_gap1.py`.
4b. PERF-2 re-take (`F6GAP_MOVED` values and comment, `without_perf2`; A3 §11.2 item 6;
    `tests/test_perf2_reconstruct.py`, thread pins 1).
5. F2/F5 register entries; B3-B6 (`f6_equivalence.py --write` adds `--summary`, then
   `f6_parity.py --write/--check`; expected now: TH-C2, GP-M1 step 1 equivalent, TH-C1 not
   (F6GAP-E7-1)); `test_9_th_c2_live_matches_the_record` moves with that write;
   `docs/CAP2_ACCEPTANCE.md`; B7a-B9 (codehealth diff vs ba10a9ae).

No job running. Venvs: main `.venv` serial, `.venv-testmap` for `-n 8` (`--basetemp` under
`~/.cache/line07/pt/`). Scratch drivers used: per-case step-1 print (fe.step1 on a case list).
