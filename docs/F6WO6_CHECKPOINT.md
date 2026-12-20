# F6WO6 checkpoint (capability-contract trial; brief `docs/briefs/CAP-PILOT-F6WO6.md`)

**Position: ready for integrated judgment.** Engineer run 5 ended 2026-12-20, `wp/F6WO6`, no open STOP. Merge with
main at b9386da4 (main brought docs only). Builds on the S1 ruling `docs/derivations/F6WO6-S1-ruling.md` (Proposed
Amendment 10, not applied to the ADR), S2, and the S3 ruling (kept below). History: git log.

## Run 5 commits
c8ff958d assertions 9 and 11's cross-check (`tests/f6/test_equivalence_run.py`); 41009d8a `wheel_data_check.F2_REFUSAL`
-> `design-lane` (ruling 2.5's move, an unlisted consumer: `tests/test_rel_wheel_f2.py` was 18 failed, now 26 passed;
DECISION F6WO6-11); b9386da4 merge main; b0671b3b A7 logged (DECISION F6WO6-12).

## A1-A7 (measured at b9386da4, thread pins 1, PYTHONPATH=src:scripts)
- **A1** step 1: 9 compared, 4 equivalent (GP-C1, -C2, -C3, TH-V1), 5 not_equivalent with typed refusals (S3 ruling:
  NOT MET on 5 of 9); 78 pending printed and committed; syn001 `equivalence_pending(syn001)`; controls Wilson fails,
  IAPWS-95 fails, CoolProp "no case holds". `equivalence.json` reproduced exactly by a full rerun at the merge head.
- **A2** step 2: 1 of 9 equivalent (TH-V1; max |shift| 45902.6 W); the other 8 refused or not equivalent (as A1).
- **A3** met (run 4). **A4** met (run 4); generator `--check` clean at the merge.
- **A5** F0 PASS M1 50/50, M2-M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42 (branch; main after merge: orchestrator).
- **A6** generators: 44 of 50 `--check` clean; `msg_identity_gate` is a branch gate (baseline + full-suite stores), not
  run; 5 need environments absent in the worktree, inputs untouched by the branch: `m03_ipopt_inventory` (.venv-nlp),
  `m06_w27_acquire` (W27 archive), `benchmarks/perf/reconstruct` (pack), `m01/external_crosscheck` (chemicals),
  `l01/components_crosscheck` (sources). ruff check clean; ruff format 1720 files clean; mypy 530 files clean.
  Touched set 309 passed, 0 skipped (incl. wheel F2, rc items, f1 identity); msg suites 186 passed, 3 xfailed; surface
  suites (t07, t08_w2, m07a) 2559 passed, 28 skipped (all R-150 archived history fbd322a, standing). Logs
  `~/.cache/line07/f6wo6-pf.log`.
- **A7** `codehealth diff --base 9909ea50 --head HEAD` (73465f0e): DIFF FAIL, 5 new `repo-layers` edges from
  `units_v2/adapter_v1.py:29-33` (logged, DECISION F6WO6-12); debt 5.00 -> 5.00 over 4 files; debt flow fell 0.0 in 0,
  rose 0.0 in 0; `shape (touched, python): functions 20 -> 29, cognitive 145 -> 180, params 40 -> 56, function nloc
  331 -> 454`.

## Assertions 1-18
1, 2, 3 met. 4 not met (4 of 9). 5 met on 4, not on 5. 6, 7 met on 4. 8 met Wilson, IAPWS; CoolProp no case holds.
9 met (find_spec patched: TH-C2 skip "import CoolProp ...", SUMMARY compared 8, skipped 1; legs stubbed for the count).
10 met 1 of 4 (TH-V1). 11 met on TH-V1: Δ/M equals P2's -2547981.539946992 bitwise at S1, S2, S4 (and D~x[h]); S3
-2547981.5399469915, 1.8e-7 of D2.1's bound. 12 met on TH-V1. 13 met 5 of 5. 14-18 met.

## For the orchestrator and the reviewer batch
- DECISIONs F6WO6-7, -9, -10 (readings D17 does not spell out), -11 (string move), -12 (layer edges; units_v2 placement
  is a design-lane question, F8 CI1-1).
- Not done: `benchmarks/t08/support_envelope.yaml:10430,10481` still says F6-WO6 "not built in the 0.7 slice"; editing
  it moves the T08 served digest (trial section 4), so it is left for after the merge.

## Ruling before run 3 (orchestrator, 2026-12-20, on STOP S3), standing
9 compared stays; TH-C1, TH-C2, GP-M1, GP-M2, TH-R1 reported not_equivalent with typed refusals; A1/assertion 4 not met
on 5 of 9; gaps F6WO6-GAP-1 (betaP on a delegating method, CH07 `material/model.py:1719`), GAP-2 (PS flash zero amount,
`phase/flash.py:467`), GAP-3 (`initializer:cycle`, F6-WO5), GAP-4 (GP-M2 legacy leg refused by registration, DECISION
F6WO6-6) go to the design lane at review; F6WO6-2 text unedited.
