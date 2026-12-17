# LINE07-F6-W5b3 (W2): `std.pump` (both `work_model`s) and `std.compressor`; F6S.A7, A8, A9, A11

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
**Hard budget 150k context**: at the cap commit what is complete, write in `docs/F6_DECISIONS.md` where you stopped,
end. Items are ordered by priority; drop from the end, never from the acceptance runs. No push. Report 200 to 300
words. Read narrowly (`grep -n`, `sed -n`); read by function. Do not read whole test files; read the one you copy.

`std.turbine` exists (`src/openflowsheet/std/machines.py`, 268 lines: points `in` = PH, `isen` = PS with the owned
`isen_s` and the tie row `tie_isen_s` (ruling R3), form `machine-dormant`, `reseed` `unit_code`, `initialize`). This
order adds `std.pump` (`work_model: isentropic | incompressible`) and `std.compressor` on the same pattern (one shared
machine class with the sign of `MCH-work` per kind is the expected shape; your call, log it), registers them, adds
their §4.10 rows and their one-sided checks, and proves F6S.A7, A8, A9 and A11. W5b2/W5b2b/CERT-1 built the sheet
method (`tests/f6/sheet_method.py`), the heater and mixer, and the v2 certificate at zero-flow forms (ruling
LINE07-F6-cert: a dormant machine now certifies on its label row). **Known and not yours:** F6-W5b2b-F1 (βP point),
-F2 (the route refuses `{derived}` targets), -F3/F6-W5b1b-F1 (one-ulp label from a far start), F6-CERT1-F2
(F6-compiled-v1 label tolerance), `std.flash` (W5b-4). **Finding F6-W5b2b-F4**: the verifier's phase check refuses a
one-component support of the C = 3 sheet method (`methods/native.py:217`, "lnphi_H not served by a native
composition"). PMP-W is pure water on `composed.iapws95-v1` (C = 1, the FB-04 turbine certifies there, so it may not
bite); if any case of yours grades UNVERIFIED by it alone, keep that test strict xfail on F6-W5b2b-F4 and say so. Do
not edit `verify/phase_check.py` or `methods/`.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08` (head ac80496e). Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`. No other agent runs. Edits:
`std/machines.py`, `std/__init__.py`, `registry/builtin/std.json` (+ the registry/matrix/pinned sets a descriptor
moves), `verify/v2_certificate.py` **`unit_checks` only** (`:655`, today turbine only: add pump and compressor
P_spec ≥ P_I and W ≥ 0), `application/v2_compiled_run.py` only the start branch at `:844` (turbine-only today),
`scripts/zero_flow_coverage.py` (`SHEET_4_10`, `:56`), tests under `tests/f6/`. `phase/`, legacy `models/`,
`material/` read only. Legacy rows to restate: `models/syn001/pump.py`, `models/rows.py` (`PUMP-*`, `TPU-*`,
`TCO-*`).

## What is binding (read these lines only)

- `docs/derivations/F6-std-seed.md` §4.8 (191-225; the rows, admissibility, bounds, form, reactivation, A7-A11),
  §3 C4, C8 (54-97), §4.10 (231-244).
- ADR 0065 D16 (386-418), D7 (235-256), D8 (258-271); ADR 0064 `### D4` (grep -n) for `isen`'s candidates.
- Expectations: `docs/derivations/scripts/f6_std_seed_reference.json` keys `cases.PMP-1`, `cases.PMP-W`
  (`w_incompressible`, `w_isentropic`, `T_s`, `v_in`), `cases.CMP-1`, `cases.TRB-1` (50-digit strings; read them
  with `Decimal`, as `tests/f6/test_std_turbine.py:86 _ref` does).
- Patterns: `tests/f6/test_std_turbine.py` (`_ref`, `compiled_fb04`, `_Mutated`, `_judge`), `tests/f6/
  test_std_heater.py`, `docs/F6_DECISIONS.md` `## F6-W5b2b` and `## F6-CERT1` (how a case is hand-assembled vs run
  through `run_v2_compiled`).

## Defaults (record each as DECISION F6-W5b3-n)

- (i) `incompressible`: V̇^in = Σ_p n_p v_p read from `in`'s phase outputs (`v` is in `material/model.py:132
  PHASE_OUTPUTS`); `in` only, no `isen` point for that work model.
- (ii) Admissibility as §4.8: under `split`, pump inlet VAPOR active → `inadmissible_phase(inlet, VAPOR)`;
  compressor (and turbine, if not already) inlet LIQUID active → `inadmissible_phase(inlet, LIQUID)`; under `single`
  no character test. Where the turbine already does this, reuse its code path.
- (iii) Dormant: `machine-dormant` for all three, `MCH-work` reads `in` and `isen` `amount_weighted` (W = 0).

## Task (one commit each, `F6-W5b3: ...`)

1. `std.pump` (both work models) and `std.compressor` in `std/machines.py`, registered; the start branch in
   `v2_compiled_run.py:844` for all three machines.
2. PMP-1 and CMP-1 on the sheet method; TRB-1 on the sheet method (the turbine on a second case) with the wrong-side
   mutation.
3. PMP-W on `composed.iapws95-v1` (both work models) with the wrong-`work_model` mutation.
4. F6S.A11 on all three machines; `unit_checks` for pump and compressor; admissibility refusals.
5. `SHEET_4_10` rows for pump and compressor; E-F6-9 counts.

## Acceptance (judged on these alone; for each case say whether it ran through `run_v2_compiled` or was
hand-assembled, and its certificate grade)

- C1 (F6S.A7, PMP-1): (1.2, 0.9, 0.3), 300 K, → 1.8e5 Pa, η = 0.75: W_s = 19.2 W, W = 25.6 W, T_O =
  300.026 666 666 666 67 K, within the R/S tolerances of the registration, **for both work models, equal to each
  other within 1e-12 relative**.
- C2 (F6S.A8, PMP-W): water, 1 kg/s, 300 K, 1e5 → 1e7 Pa, η = 1: `incompressible` W = 9 934.210 037 875 670 W,
  `isentropic` W = 9 912.552 011 108 970 W with T_s = 300.200 294 923 402 K, each within 1e-9 relative. Mutation: the
  pump reading the other `work_model` misses by 21.66 W and the test fails, named.
- C3 (F6S.A9): CMP-1 (1, 1, 1) vapour, 380 K, 6e4 → 1.5e5 Pa, η = 0.8: T_s = 410.081 492 890 735 24 K, W =
  11 280.559 834 025 717 W, T_O = 417.601 866 113 419 06 K; TRB-1 430 K, 1.5e5 → 6e4 Pa, η = 0.85: T_s =
  398.457 386 721 271 40 K, W = −8 043.366 386 075 794 W, T_O = 403.188 778 713 080 69 K (R, S). Mutation (η on the
  wrong side at TRB-1) gives W ≈ −11 132.7 W and fails.
- C4 (F6S.A11): dormant inlet on pump (both work models), compressor, turbine: W = 0, ĥ_O bitwise ĥ_I, point
  evaluation counter 0; grade stated (expect VERIFIED on the label row after CERT-1).
- C5: pump with a vapour-active inlet under `split` → `inadmissible_phase(inlet, VAPOR)`; compressor with a
  liquid-active inlet → `inadmissible_phase(inlet, LIQUID)`; a pump case with P_spec < P_I gives a failing
  `bounds_and_domain.<pump>.p_out` row.
- C6 (E-F6-9): §4.10's machine row reproduced for pump and compressor by `scripts/zero_flow_coverage.py`, counts per
  spec set, 0 failures; a mutation (`MCH-energy` not swapped at dormancy) names its failure.
- C7: `compiler_sha256` before/after stated (move registered if any); registry and served digests stated, moves
  registered (`tests/test_t08_w2_surface_digest.py` `without_<pkg>` pattern); `git diff ac80496e --
  src/openflowsheet/phase/ src/openflowsheet/models/ src/openflowsheet/material/ src/openflowsheet/methods/` empty;
  `git diff ac80496e -- src/openflowsheet/verify/` touches `unit_checks` only; F0 must not move.
- C8: `ruff check .`, `ruff format --check .`, `python scripts/coverage_matrix.py --check`, `pytest -q tests/f5
  tests/f6` clean first; then the battery once through `/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/
  run.sh x08-w5b3 <cmd>` (copy `~/.cache/line07/x08-cert1-2.sh` to `~/.cache/line07/x08-w5b3.sh`, set the GATE tag
  and the diff base to ac80496e; read run.sh's usage line). Start it in the background, **wait for its notice and
  report the GATE line, the pytest counts and the slice SUMMARY**.

## Report (200 to 300 words)

Commits; C1 to C7 with the numbers; C8's GATE line and counts; DECISIONs and findings; tokens used. Next work order
(not yours): F6-W5b4 (CERT-2 routing first, `std.flash`).
