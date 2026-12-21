# CAP-PILOT-2 checkpoint (engineer 8, 2026-12-21)

Brief `docs/briefs/CAP-PILOT-2.md` (main repo), rules `docs/LINE07_RULES.md`, ruling
`docs/derivations/F6GAP-rulings.md` (§2 GAP-1; A4 = §12), decisions `docs/F6GAP_DECISIONS.md`.
Earlier: GAP-2 done; F0 re-pin ca3a6da2; GAP-1 steps 1-3; matrix moved 4fca68a0; G1 tests 1f691b44;
F6GAP-8 b7fadc9f. F6GAP-6 ruled by A4 §12.3 (no code change). **STOP S5 closed by A4; F6GAP-6,
F6GAP-7 and E7-1 ruled and built. No open STOP.**

## Done (engineer 8): A4 §12.7 steps 1-4
- **Step 1** before-record (840 Jacobian entries, `~/.cache/line07/f6gap-e8/before.txt`): fact 1's
  five h_L pairs bitwise. OQ-17: s_L at W-450 β 0.25 n 2.5 also nonzero; v, Z, cp none.
- **b5588929** S5 (A4.1, A4.2, A4.4): `_chained_row` in `material/model.py`; after-record: exactly
  10 entries -> +0.0, 830 bitwise equal. PIN-5 12bbc29b -> 4884c0fb. tests/f5 + w3 +
  structure_v2 1071 passed, 1 skipped, 14 xfailed; `coverage_matrix --check` clean.
- **3cefd57d** F6GAP-7 amended (A4.3): capture drops only on the saturated-β route
  (`_claimed_slots`). tests/f5 + w3: 1066 passed, 1 skipped, 14 xfailed.
- **fca400b7** E7-1 (A4.5, A4.6): `_own_pi`, `_at_connections` in `scripts/f6_equivalence.py`;
  key `own_pi` per leg. Step 1, 9 frozen ids: 7 equivalent (GP-C1/C2/C3, GP-M1, TH-C1, TH-C2,
  TH-V1; own_points unchanged), TH-R1 REFUSED (GAP-3), GP-M2 legacy INITIALIZATION_FAILED (GAP-4).
- codehealth per commit: model.py 33.0 -> 30.0, v2_certificate.py 16.5 -> 7.5 (both fell).

## Next, in order
1. **G1.7** (P columns of Ḣ and each o_p vs central differences at P(1 ± 1e-5): W-101325 β 0,
   0.25, 1; TH-C1/C 1e4 Pa β 0; TH-C2/E 2e5 Pa β 1 (`gap1.trial_states`); worst ≤ 1e-6 rel,
   quoted; mutation o_T τ' omitted, i.e. o_P alone from `evaluate_state` derivatives, fails
   > 1e-2) and **G1.10** (certificate rows via `phase_check` with a `PhasePoint` as in
   `tests/w3/test_w3s1_beta_rows.py::rows`, at every edge state incl. `trial_states`; ±1e-5 K
   falsifier at W-450, R-327353: expected 2.17e-7, 3.15e-7, reference `saturation_row_at_1e-5_K`)
   into `tests/f5/test_f6gap_gap1.py`.
2. **PERF-2 re-take** (`F6GAP_MOVED` values and comment, `without_perf2`; A3 §11.2 item 6;
   `tests/test_perf2_reconstruct.py`, thread pins 1). PIN-5 is in, so it moves once now.
3. F2/F5 register entries; **B3-B6**: `f6_equivalence.py --write` (add `--summary` first),
   then `f6_parity.py --write/--check`. `test_9_th_c2_live_matches_the_record` fails until that
   write (new `own_pi` key, TH-C2 now equivalent). A4.6's control (3 fails, 2 without CoolProp)
   is read from that write's `controls`.
4. `docs/CAP2_ACCEPTANCE.md` (B1 maps G1.1-12 as amended by A4 plus A4.1-A4.6); B7a F0; B8 full;
   **B9**: `codehealth diff --base ba10a9ae --head HEAD` is DIFF FAIL today, debt 160.3 -> 179.9
   over earlier GAP-1/GAP-2 commits (flash.py 46.0 -> 55.4, model.py 22.0 -> 30.0, fixed_set.py
   36.8 -> 39.0, phase_check.py 8.0 -> 10.0 plus `large_file` nloc 1024; wilson_ig_v2.py fell):
   each rise needs a logged reason or a paydown before B9.

No job running. Venvs: main `.venv` serial, `.venv-testmap` for `-n 8` (`--basetemp` under
`~/.cache/line07/pt/`). Whole-tree `ruff check .` and `ruff format --check .` clean at fca400b7.
