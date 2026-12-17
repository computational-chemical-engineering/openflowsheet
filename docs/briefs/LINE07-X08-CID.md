# LINE07-X08-CID: X08's three cross-platform class changes (architect ruling)

Design lane, `architect`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md`. Budget about 150k
context: read by `sed -n` range, never whole files or CI logs. Writes no production code (probe scripts under
`~/.cache/line07/x08cid/` are welcome). Report 200-300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08`, head f96ba631 (pushed; CI run
in progress, the orchestrator watches it). Output: append `## X08-CID` to `docs/F6_DECISIONS.md` with the rulings and
work orders, commit that path only (prefix `X08-CID:`, trailers `Co-Authored-By: Claude Opus 5.5
<noreply@anthropic.com>` and `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`). Do not push.
Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.`. W3 agents work in
`.claude/worktrees/w3`: do not touch it.

## Context

wp/X08 must be CI green on the four `check` legs and `default-install` to merge into `main` (`main` is green on every
leg). X08-CI1 fixed every failure that was a test-harness or bits issue (`docs/F6_DECISIONS.md` `## X08-CI1`, line
3652; DECISION X08-CI1-1: bitwise pins on Linux x86-64, ADR 0007 D2.1 tolerance elsewhere, phase sets and routes
checked everywhere). Three failures change a **class** across platforms. By the rule (ADR 0007 D2) a class is not
loosened; it is ruled. The three are X08's own tests (none exists on `main`). Facts at lines 3709-3726:

- **F1** `tests/f5/test_rachford_rice.py::test_f5_coordinate_pass`: the case's premise (rcond truncates a 3.5e-17
  singular value) is the BLAS kernel's rounding. Zen/Haswell OpenBLAS kernels: 1 coordinate pass, β_1 2.8e-15, KKT
  0.234 units; `OPENBLAS_CORETYPE=Prescott` or `Sandybridge` (and CI ubuntu-latest, arm, default-install): 0 passes,
  β_1 0, KKT 1.9997 units (bound 3). Active set differs; the KKT certificate holds on both. Reproducible here with
  `OPENBLAS_CORETYPE`.
- **F2** macOS `tests/f5/test_boundary_diagnostics.py::...[PR-LB'-zero_flow]`: class `wrong_regime`, not `zero_flow`;
  attempt 1 drops the drum to `FLUID` after a phase-rejected trial (alpha 0.33796119576297556), converges with
  `heavy=-`.
- **F3** macOS `tests/f6/test_std_heater.py::test_f6s_a4_dormant_inlet_label_is_bitwise_the_inlet`: ĥ_O
  999999.9999999995 (the seed 1e6) against ĥ_I −298149.99999999994, `heater_dormant` did not open;
  `tests/f6/test_v2_certificate_forms.py` cf2 (`KeyError: 'residual.heater.h_label'`) and cf7 (`heater_dormant`
  `absent`) follow from it.
- F2, F3 pass on Linux x86-64 with and without CoolProp. macOS numpy uses Accelerate, not OpenBLAS; try the OpenBLAS
  core types here first to see whether one reproduces F2 or F3 (a local reproduction is the most valuable fact you can
  give). The old macOS job log is `~/.cache/line07/x08-ci-failed.log` (grep by test name).

## Questions

1. **F1:** is the coordinate-pass case a valid test at all when its premise is a kernel's rounding? Rule: an input
   whose truncation is robust across kernels (give it, measured under every core type you can set), or a different
   assertion. A path assertion kept only where its premise is measured, with the KKT bound everywhere, counts as a
   relaxed check unless you show why it is not.
2. **F2, F3:** is each a defect in X08's code (a decision that depends on the last bits of a LAPACK result, which X08
   should make robust), a test that asserts a path the method does not promise, or a real platform difference that
   needs an ADR? For a code defect: the seat (`file:line`) and the work order. Dormancy (F3) is a class: whether
   `heater_dormant` opens must not depend on bits; say what test decides it and why it fails at the seed.
3. Work orders (rows: id, scope and files, acceptance numbers, lane Opus/Sonnet), each acceptance including: the
   test passes under every `OPENBLAS_CORETYPE` you used, X08's VERIFIED cases bitwise on Linux x86-64, F0 PASS,
   `coverage_matrix --check` 50 VERIFIED.

**Stops:** a ruling that changes a registered value or tolerance, or `main`'s behaviour outside X08's files: state it
and stop (it needs a card).
