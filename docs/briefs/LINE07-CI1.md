# LINE07 CI1: make wp/F8 green in CI (run 47153197880 at 42b3173c failed on every leg)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f8`, branch `wp/F8`, head `42b3173c` (clean, pushed).
Logs under `/home/eajfpeters/.cache/line07/ci1/` only; start long runs in the background and wait on their final line.
Tests: `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src`. Log every choice as
`DECISION CI1-<n>` in `docs/F8_DECISIONS.md` (on wp/F8). Do not touch the other worktrees (f4, f5, f6, v17c3, rel060*).
Do not push. Budget about 150k; if you reach it, commit what is complete, write where you stopped in F8_DECISIONS, end.

## Background

wp/F8 carries the forward merges F4 -> F5 -> F6 -> F8 (SL-21) and main (6a0c587b). Each package ran only the tests its
commits touched; no branch ran the full suite. Local `main` (8d50bd68) passes the four quick tests below; wp/F4 fails
`test_no_unexpected_layers`; wp/F6 fails that and `test_the_route_table_is_generated_from_the_http_rows`. The
previous green CI on wp/F8 was 46098069377 at d3846b8d (before SL-21). 42b3173c already fixed a collection error
(`tests/f4/*` importing `corpus_identity`); keep it.

## The facts (CI failed-jobs log: `/home/eajfpeters/.cache/line07/ci/f8-42b3173c-failed.log`, 15k lines; grep it by job
prefix `check (ubuntu-latest)` etc., never read it whole)

Group A, the same 26 failures on all four `check` legs (ubuntu, ubuntu-arm, macOS, Windows) and in `default-install`;
deterministic, reproduce locally (`test_doc_pages` fails locally in 2 s):
1. **Generated files stale:** `tests/test_doc_pages.py::test_the_committed_pages_are_the_generated_ones`;
   `tests/test_m06_static_scan.py::test_the_route_table_is_generated_from_the_http_rows` ("apps/web/js/routes.js is
   stale: run scripts/m06_web_routes.py --write"). Regenerate with the committed generators; read the diff: it must be
   only what F4/F5/F6/F8 added.
2. **Layer list:** `tests/test_package_imports.py::test_no_unexpected_layers`: the F packages added top-level packages
   (e.g. `material`, `methods`, `phase`, `units_v2`, `revision_v2`). Add them the way earlier packages did (grep the
   register and `git log -S` on the test for the precedent); the layer each takes follows its ADR (0063 F4, 0064 F5,
   0065 F6) and `.codehealth/config.toml` on the branch.
3. **Snapshot decompositions:** `tests/test_m02_schemas.py::test_g1c_*` and
   `tests/test_m04_study_job.py::test_a42_*`: `AssertionError: solve`, digest mismatch (e.g. `ab5a255f...` vs
   `9a9b7520...`). These strip later packages' additions to reach M02's snapshot (LINE06 precedent: X06 added
   `without_x06`; F1/F3 operations likewise). Identify exactly which fields of the `solve` response the F packages
   added, and strip them the same way. If the `solve` response changed in a field M02 already had (not an addition),
   STOP: that is a frozen-interface question for the design lane.
4. **Wheel inventory:** `tests/test_rel_wheel_f1_f3.py::test_the_index_and_its_package_data_at_c` (package-data list
   differs, a `benchmarks/...records.yaml`-style entry) and `::test_control_e_m01_deleted_from_the_installed_package`
   (`assert 5 == 4`). Find the new package-data file(s). If one is `benchmarks/s05/components.yaml` (IAPWS data): its
   shipping is item F-5 on the coming merge card, the user's call. Make the test describe the branch as it is, and log a
   DECISION naming the file and that F-5's sign-off gates the merge; do not remove the file from the wheel.
5. **Wheel F2:** `tests/test_rel_wheel_f2.py`, 18 cases with `assert {'no_extensio...s': True, ...} == {...}` (a
   checks dict gains or changes a key) and `test_a_base_v2_not_admitted_fails_exactly_refusal` (expects
   `component:CH3OH` in the message, gets `Validation check SCHEMA-01 did not pass ... INVALID`). Find the single cause
   (probably one F change to the v2 revision schema or admission order) and decide: test expectation follows a
   registered decision (cite it), or the code regressed (fix the code). If it needs a ruling, STOP item 5 only and
   carry on with the rest.

Group B, 3 failures on macOS, Windows and `default-install` only (both ubuntu legs pass them):
`tests/f4/test_convention.py::test_q2_a1_shift_identity[TH-C2]`,
`tests/f4/test_m2_bitwise.py::test_m2_i_values_and_derivatives_are_bitwise_the_legacy_providers[coolprop-heos-v1]`
(`assert (0 >= 1)`: no entry compared), `tests/f4/test_point_check.py::test_e_f4_8_*[TH-C2]`. `default-install` runs
without the extras (no CoolProp): find how other CoolProp tests skip there (marker or `importorskip`) and follow it.
For macOS/Windows grep the full assertion text in the log. If the cause is that CoolProp gives other bits on those
platforms in a comparison the ADR claims bitwise on one platform, do not relax it: STOP group B with the evidence
(values, platform) for the design lane. A skip because a dependency is absent is not a relaxation; a skip because a
value differs is.

The `codehealth` job is informational (`continue-on-error`; LINE06 rule 2026-11-27): ignore it. `identity` failed
downstream of the check legs: confirm from its log section that it is not an independent failure.

## Acceptance (judged on these alone)

Commits on wp/F8 (named paths, messages naming F8 CI1). At the final head:
- **The full local suite** `scripts/gate.sh /home/eajfpeters/.cache/line07/ci1/gate.log` prints `GATE PASS` (run it in
  the background in its own detached worktree per the gate-in-worktree rule: `git worktree add --detach
  /home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/ci1-gate <head>`, PATH as above, PYTHONPATH=src; no commits
  during the run; remove the worktree after). Group B's macOS/Windows part cannot be run here: state its cause.
- F0 `scripts/corpus_identity.py --check` PASS 9/9.
- No served digest moved, no released number or registered model_version moved (FB-04 strings in
  `docs/F8_DECISIONS.md` FR2 unchanged). A move is a STOP.
- No background job of yours running when you report.

Report in 200-300 words: cause and fix per item (1-5, B), any STOP with its evidence, commits, the GATE line, F0 line.
