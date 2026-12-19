# Work order W3-CI1: wp/W3's first CI run is red (Opus)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first;
scientific conduct: no relaxed checks, no re-pin without a registered cause; the code-health and pre-push lint rules
apply). Report 200-300 words. Context cap about 150k.

## Task

CI run 50457875463 (workflow `ci`, wp/W3 at 4c79b60e, the branch's first CI run ever) failed on check
(ubuntu-latest), check (ubuntu-24.04-arm), check (macos-latest) and default-install; check (windows-latest) was still
running at 09:45Z (when it ends: `gh run view 50457875463 --json jobs`, and add its failures to your table). Diagnose
every failure, fix what has a registered cause, STOP on what would need a ruling. Work in
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3` (wp/W3, head 2f714380: 4c79b60e plus docs-only
acceptance commits, card `ofs-line07-w3-accept` A). Commit named paths; log under a new heading
`## W3-CI1 (opus-engineer; brief docs/briefs/LINE07-W3-CI1.md), 2026-12-19` at the end of `docs/W3_DECISIONS.md`.
Do not push (the orchestrator pushes). Logs already fetched (ANSI stripped): `~/.cache/line07/ci_w3_job_<id>.log`,
ids 155690431870 default-install, 155690431940 arm, 155690432009 macos, 155690432073 ubuntu-latest. Read them by
`grep`, never whole.

## Failures (from the logs) and the orchestrator's local reproduction

Local, thread pins, `.venv`, at 2f714380 (`~/.cache/line07/w3_ci_repro.log`): the first five fail locally too; the
others pass locally.

| # | Test | Legs | Local |
| --- | --- | --- | --- |
| A | `tests/test_e0_cold_start.py::test_a_every_legacy_record_is_byte_equal_before_and_after` (line 58), `::test_b_a_read_imports_only_its_file_and_a_listing_imports_all` (161): 158 == 153 | all | fails |
| B | `tests/test_rel_wheel_f1_f3.py::test_the_index_and_its_package_data_at_c` (115): 158 == 153 | all | fails |
| C | `tests/test_f8_v2_route.py::test_fr2_f3_r0_moves_only_by_the_efficiency_row` (608, `FB04_STRUCTURAL_SL19B`), `::test_fr2_f6_model_version_moves_only_by_the_descriptive_members` (675) | all | fails |
| D | `tests/w3/test_w3_start_rules.py::test_cases_without_the_new_units_keep_their_start_digests` (171; head `evidence/W3/wo4/start-digests-head.json`): x0 and x digests differ (case `std.compressor@1.0.0|composed.coolprop-heos-v1@1.0.0|mat-v1` on arm/macos, `...composed.wilson-ig-v2...` on ubuntu-latest) | all | **passes** |
| E | `tests/f6/test_route_derived.py::test_c1_fls_1_t_route_against_run_t` (178): 1.843e-15 <= 1e-15 | ubuntu-latest, default-install | passes |
| F | `tests/w3/test_component_separator.py::test_6_the_delegating_rows_are_refused_typed[composed.coolprop-heos-v1]` (`CompositionRefusedError: anchor_unavailable`); `tests/w3/test_row5_hr.py::test_d4_2_phi_0001_is_unverified_by_conditioning_only` (near_threshold lists differ); `tests/w3/test_row5_pb.py::test_r5_a3_pb_b_hint` (FAILED), `::test_r5_a10_duty_and_valve_enthalpy[PB-B-hint]` (2.87e-7 > 1e-12) | macos only | pass |
| G | codehealth (informational, continue-on-error) | | |

Facts: A, B: W3-WO5 step 1 (67f6775f) added the W3 records as legacy profile `w3` (158 records in 9 files; main has 8
files, 153); E0 (main, ec107bab) pinned 153 after W3 branched, and W3's local acceptance ran only `tests/w3`, `tests/f6`
and the surface suites. C: W3-S3-WO re-measured `COMPILER_SHA256_PIN` 9facce4f -> f120257c (corrigendum
LINE07-W3-S3-WO-1); precedent for a registered model_version re-pin: DECISION W3-R1-3b-mv in `docs/W3_DECISIONS.md`.
F0 (`scripts/corpus_identity.py --check`) passed on W3's head.

## What to do

- **A, B:** update the pins to 158 with the cause in a comment (W3-WO5's profile `w3`, +5) and the arithmetic of
  B's comment; no other change.
- **C:** find what moved each digest (bisect over `main..HEAD` or decompose the projection). If the cause is a
  registered W3 move (compiler pin, a registered structural member), re-pin with the cause chain in the test comment
  and a DECISION. If a released number or a v0.6.0 replay moves, STOP.
- **D:** find why CI differs from local (test order and global state from earlier test files, an environment
  difference, an unseeded or cached value, a platform-dependent bit). Reproduce it locally (run the files CI runs before
  it in CI's order, `scripts/check.sh`'s pytest selection). Fix a leak at its source. If the digest is genuinely
  platform-dependent, follow the F0 pattern (judge bitwise only on the registered reference platform,
  `tests/test_f0_corpus_identity.py` `reference_platform`) and log a DECISION. Never turn a bitwise check into a tolerance.
- **E, F:** find the cause. If the fix is widening a tolerance or changing an expected grade, STOP that item and report
  the measured numbers and the cause (design lane). A macOS-only CoolProp difference (`anchor_unavailable`): report
  the CoolProp version on each leg (from the logs) and what the anchor needs.
- After the fixes, run the full CI selection locally if feasible through `.claude/skills/line07/run.sh`, else the
  touched files plus `tests/w3`, `tests/f6`, `tests/test_e0_cold_start.py`, `tests/test_f8_v2_route.py`,
  `tests/test_rel_wheel_f1_f3.py` and the surface suites.

## Acceptance (the orchestrator judges on this alone)

1. A, B, C, D fixed with registered causes, or STOP with evidence; E, F fixed or STOP with numbers.
2. D reproduced locally before the fix and passing after (quote both lines).
3. F0 `scripts/corpus_identity.py --check` PASS; `scripts/coverage_matrix.py --check` clean.
4. Test summary lines quoted (0 failed except STOP items named); whole-tree `ruff check .`, `ruff format --check .`;
   `mypy` on touched files; `codehealth diff --base main --head HEAD` no rise unlogged.
5. A table in the log: failure, cause, fix commit or STOP.
