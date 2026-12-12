# LINE07-X08-CI1: make wp/X08 green on CI (Opus)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
Budget about 150k context: read narrow (`grep -n`, `sed -n`); never read the CI logs whole. At the cap commit what is
complete, write where you stopped in `docs/F6_DECISIONS.md`, end. Report 200-300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08`, head ffd16d20. Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.`. Do not push (the orchestrator pushes for
the next CI run). Long runs through `/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh`, logs under
`~/.cache/line07/`. W3 agents work in other worktrees; do not touch them.

## Task

CI run 48909256489 at ffd16d20 failed. `main` (e9bf708f, run 47333042618) is green on every job, so each failure is
X08's until shown otherwise. Merge needs the four `check` legs and `default-install` green (`codehealth` is
informational by precedent, LINE07_DECISIONS line 1143; `identity` failed only because no leg uploaded artifacts).
Fix each failure at its cause, in the smallest change, without moving a VERIFIED byte on Linux x86-64.

Logs (grep them, never read whole): `~/.cache/line07/x08-ci-failed.log` (all failed jobs except windows, 7399
lines; prefix per line is the job name), `~/.cache/line07/x08-ci-job-150420090525.log` (ubuntu-latest). The windows
log is not retrievable (BlobNotFound); treat windows as failing at least the all-leg group below. The failing set per
leg: `~/.cache/line07/x08-ci-failing.txt` (macos and arm; ubuntu-latest and default-install below).

## Failures, grouped (orchestrator's reading; confirm each)

- **A. All legs (ubuntu-latest, arm, macos, default-install, presumably windows):**
  `tests/test_rel_wheel_f1_f3.py::test_the_index_and_its_package_data_at_c` (`assert 153 == 149`: the record index
  and package data counts, X08 added records?), `tests/test_rel_wheel_f2.py::test_control_b_a_gp_c1_record_altered_in_the_installed_index`
  (`legacy_record_drift` instead of `SCHEMA-01: component_unknown(CH3OH)`),
  `tests/test_x06_solve_policies.py::test_e_x06_11c_every_open_member_is_checked_against_its_registry`, and
  `tests/f5/test_rachford_rice.py::test_f5_coordinate_pass` (`AssertionError: 0`; ubuntu-latest, arm,
  default-install). These pass locally only if the local runs never selected them: run them locally first.
- **B. CoolProp absent (default-install has no CoolProp; macos may lack its wheel): 13 default-install failures**,
  e.g. `FlashError: coolprop_unavailable`, `CompositionRefusedError: anchor_unavailable`:
  `tests/f5/test_delegated_route.py::...[composed.coolprop-heos-v1-VAPOR--10000.0]`,
  `tests/f6/test_coverage_cases.py::test_check_on_the_builtin_registry`, `tests/f6/test_coverage_ci.py` (4 tests),
  `tests/f6/test_phase_enthalpies.py::...[coolprop-heos-PH-two-phase]`,
  `tests/f6/test_route_start.py::...[std.mixer|std.heater-composed.coolprop-heos-v1]`, plus group A. Find how
  `main`'s tests guard CoolProp (a marker or `importorskip`) and how the coverage matrix treats a missing optional
  backend on `main`; X08's new cases must follow the same rule. Check on macos whether CoolProp is installed in CI
  (`.github/workflows/ci.yml`) before deciding which group a macos failure belongs to.
- **C. Platform bits (arm, macos):** `tests/f5/test_fluid_labels.py::test_q4_a8_pure_fluid_order_by_v_hat[0.5]`
  (`0.009007634 == 0.009007634000000002`), `...::test_q4_a8_mutation_mass_alone_swaps_the_labels...`,
  `tests/f6/test_reactivation_flash.py::test_q1_a9_c_restart_vapour_h_is_the_opening_flash_bitwise` (arm; a hex
  digit), `tests/f6/test_x08_r7_saturated_point.py::test_table_phase_sets_and_temperatures` (arm; O2 LIQUID at
  288.88 K), macos: `tests/f6/test_std_heater.py::test_f6s_a4_dormant_inlet_label_is_bitwise_the_inlet`,
  `tests/f6/test_v2_certificate_forms.py` (cf2 heater h_label, cf7 heater),
  `tests/f5/test_boundary_diagnostics.py::...[PR-LB'-zero_flow]`. Rule (ADR 0007 D2): a bitwise assertion holds only
  on the reference platform; across platforms the K04 numerical policy applies. Find how `main`'s tests restrict a
  bitwise pin to its platform (search for the existing helper or marker) and apply the same, keeping the bitwise pin
  on Linux x86-64. A result that changes *class* across platforms (a phase set, an outcome, O2's phase at 288.88 K)
  is not a bits issue: report it as a finding with both values; do not loosen it.

## Acceptance (the orchestrator judges on these alone)

- C1 every test named above passes locally (Linux x86-64), and for B, passes with CoolProp hidden
  (`python -c` check or a venv without it: say how you hid it; `default-install` installs the package without
  extras, see its job in `.github/workflows/ci.yml`).
- C2 `tests/f5`, `tests/f6`, `tests/x08`, the surface suites (`tests/test_t07_*.py`, `tests/test_t08_w2_*.py`,
  `tests/test_m07a_surface_chain.py`), and group A's three top-level test files: 0 failed, counts reported.
  `scripts/corpus_identity.py --check` PASS (F0). `scripts/coverage_matrix.py --check` PASS (VERIFIED 50).
- C3 `ruff check`/`ruff format --check` clean on touched Python. Commits prefix `X08-CI1:`, named paths, trailers
  `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
  `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Log `## X08-CI1` in
  `docs/F6_DECISIONS.md`: each failure, its cause, the fix (or finding).

**Stops:** a fix that changes a registered value, tolerance or VERIFIED byte; a class change across platforms (a
finding for the design lane: report it, fix the rest); a fix outside X08's own files that changes `main`'s behaviour.

## Report (200-300 words)

Per group: cause and fix, findings, C1-C3 numbers, commits.
