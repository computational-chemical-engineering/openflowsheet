# CAP-PILOT-2 checkpoint (engineer 2, 2026-12-21)

Brief `docs/briefs/CAP-PILOT-2.md` (main repo), rules `docs/LINE07_RULES.md`, ruling
`docs/derivations/F6GAP-rulings.md` (§9 = A1), decisions and STOPs `docs/F6GAP_DECISIONS.md`.

## STOP F6GAP-S3 RULED: A2 (60187239, 2026-12-21, orchestrator note)
A2 = `docs/derivations/F6GAP-rulings.md` §10 (§9.2 amended in place, "amended A2"): rule (iii) gains one case: under a
key named `plan_id`, a value starting with the measured model_version label + `-` gets the registered label + `-`;
(iv)'s bitwise hash still covers every other byte. Engineer 3 order (§10.4): (1) tests T7-T9, T7 must fail at
1b8fecf6; (2) the new case in `scripts/f0_diff.py`, one commit, acceptance §10.3 F6GAP.A2.C (`-k "a1_ or a2_"` 10
passed; the three f0 files 63 passed with the same 18 failures); (3) A2 `--reason` in `repin.sh` plus pointer checks,
rerun (a)-(f), then (g); (4) GAP-1. Card `ofs-line07-f6gap-m3-reading` re-asked with the A2 text
(`docs/briefs/F6GAP-S12-card.md`).

## Former STOP: F6GAP-S3 (history)
Rulings §9.3 step 3 (the re-pin) stopped at §9.2 item 4 (c): `F0 DIFF STOP: 13 moved (...)`, the 8 M2/M6/M9 rows
RE-PIN, the 5 M3 rows STOP. Cause: besides the 4 `model_version` strings, two `plan_id` values
(`/execution_plan/plan_id`, `/execution_plan/steps/0/solve_plan/plan_id`) carry the model_version stem as a prefix;
(iii) forbids prefix replacement. Substituting the stem at the start of those two values reproduces GP-C1's registered
6e6ab158 bitwise (probe). Proposal in the STOP. Nothing recorded; `benchmarks/f0/*` unchanged.

## Done (engineer 2)
- ffdeaa00: G2.4 to the closed-form trace identity (§9.1). `tests/f5/test_f6gap_gap2.py`: 15 passed. Z1 difference
  −5513.690212075472, rel 9.0e-14; Z2 −5513.690212075977, rel 1.8e-13 (expected −5513.690212074977); c, s per trace equal
  §9.1's table digit for digit. The file now puts `tests/f4` on sys.path (it did not collect alone).
- 1b8fecf6: `judge_m3` in `scripts/f0_diff.py` (+ `substitute_strings`), `corpus_identity.runs` keeps
  `raw[run]["r0_projection"]`; tests F6GAP.A1.T1-T6 + item (i) in `tests/test_f0_diff.py`: 7 passed. No existing test
  changed. Full `tests/test_f0_diff.py tests/test_f0_diff_amendment1.py tests/test_f0_corpus_identity.py` at 1b8fecf6:
  60 passed, 18 failed (log `~/.cache/line07/f6gap-a1-f0diff.log`). The 18 read the registry/M6 sample the wilson edit
  moved (test_no_fault_passes, the M6 sample tests, test_the_gate_passes, ...); **not yet proved** that the re-pin clears
  them (the commit message says it will: verify after the re-pin, or run them at cc1f3a06 with the old tool).
- 8aa5e19f: STOP F6GAP-S3 recorded.

## Next steps, in order
1. On the S3 ruling: amend `judge_m3` (and a T7) as ruled, then rerun the re-pin driver
   `~/.cache/line07/f6gap-repin/repin.sh` (§9.2 item 4 (a)-(f) verbatim, one grep per expected line; launch
   `LINE07_CORES=1 LINE07_EXPECT=10800 .claude/skills/line07/run.sh f6gap-repin <that script>`, about 45 min). Then (g): commit the
   two registry files, `evidence/F6GAP/f0-repin-A1/f0-diff.json`, DECISION F6GAP-REPIN-1; consumers
   `tests/test_f0_corpus_identity.py tests/test_f0_diff.py tests/test_f0_diff_amendment1.py
   tests/test_f1_builtin_identity.py`, `scripts/registry_builtin.py --check`; surface suites (`tests/test_t07_*.py`
   with `-p no:xdist` for `test_t07_w2d_noncanonical.py`, `tests/test_t08_w2_*.py`, `tests/test_m07a_surface_chain.py`;
   not yet run on this branch since cc1f3a06).
2. GAP-1 (ruling §2; nothing built). Anchors at cc1f3a06 (unchanged): `phase/flash.py` `flash()` l.171 refuses PBETA
   on non-native; C = 1 path `discover` (l.577) -> `solve_fixed_set` (`phase/fixed_set.py` l.114, two-phase branch
   l.164: add PBETA with β given, amounts (β n, n − β n) by family VAPOR/LIQUID, rows of §2.2: T (+0.0, +0.0, τ'),
   n_V (β, n, +0.0), n_L (1.0 − β, 0.0 − n, +0.0)); `lever_rule` l.81 reads Tsat and τ'. `material/model.py`
   `_beta_admitted` ~l.1696, `_beta_refusal` ~l.1710, PBETA sites l.546, 921, 1049, 1163, 1217, 1735, 1796;
   `verify/phase_check.py` l.483, `_beta_spec` l.532, `_saturated` l.558, `_saturation_one` l.581; registry
   `flash:PBETA`, `registry_builtin.py --write`, `coverage_matrix --write`, ADR 0062 D2 / ADR 0065 count errata in the
   matrix-move commit; G1.12 pins; reference `docs/derivations/scripts/f6gap_reference.json` `gap1`.
3. F2/F5 register entries (GAP-2, the M3 reading), B3-B6 end measurement (§4.4, `f6_equivalence.py --summary`),
   `docs/CAP2_ACCEPTANCE.md`, B7a-B9.

No job of engineer 2 is running. Test runs: `.venv-testmap/bin/python -m pytest -n 8` through `run.sh`
(LINE07_CORES=8); main `.venv` has no xdist.
