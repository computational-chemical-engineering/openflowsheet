# PERF build decisions (LINE07 PERF)

Design: `docs/derivations/PERF-plan.md` with §0.1 A1-A5. Card `ofs-line07-perf-gate` VERIFIED A. Each
DECISION is isolated in the commit that introduces it and revertible there.

## PERF-1

Work order `docs/briefs/LINE07-PERF-1.md`; branch `wp/PERF` from `main` b0ededd3; protocol
`benchmarks/perf/protocol.json` (first commit 89c6a026, before any sample); runner `benchmarks/perf/run.py`;
fixtures `benchmarks/perf/fixtures.py`; tests `tests/test_perf_protocol.py`, `tests/test_perf_runner.py`.

- **DECISION PERF-1-1 (cold sample).** A cold sample is one new process running the cli's `api solve`
  (`{revision_id, policy_id: default}`) on a fresh copy of the fixture's template project; the template is made
  once per runner invocation, untimed, by `project init` and the change set's `commit_change`. For F2 that is the
  quickstart's third command, the first two being the setup. Alternative: the quickstart's five commands as one
  sample. Reversible by: a `plan` in the child that runs the five commands.
- **DECISION PERF-1-2 (X2 public route, A2).** CF-3 on the public route is `scripts/coverage_matrix.py`'s
  `std.heater` coverage case on FB-04's method `composed.iapws95-v1` with every feed amount set to 0.0
  (`fixtures.x2_change_set`). Confirmed before the freeze: `api solve` completes on `v2_compiled` with
  `SPECIFICATION_CONFLICT`, `FAILED`, message `zero_flow_conflict(unit.htr_energy)` (the instance is `unit`, not
  `heater` as in `tests/f6/test_std_heater.py:165`, whose sheet method is test-only). Alternative: the row labelled
  solver-only. Reversible by: `X2_METHOD` and the protocol row.
- **DECISION PERF-1-3 (warm process).** One process per fixture: c1 and c2 committed once (each `set
  ['specifications']` from the base revision's values), one discarded solve, then per index `warm, c1, warm-sep, c2`;
  `warm-sep` is the unchanged solve between c1 and c2, kept and outside every statistic, so each changed sample
  follows a warm one and every row has N samples. Alternative: 2N warm samples. Reversible by: `WARM_ORDER`.
- **DECISION PERF-1-4 (boundary amendment before any sample).** A smoke run outside the evidence tree (F1, F3, X1)
  showed `other` at 6.7 % (F1 cold), 14 % (F1 warm) and 12.6 % (X1 cold) of the total: the application layer above
  the route (job service, validation, admission outside `select_solve_route`, job records), the cli's project open,
  the process registry's lazy build (about 80 ms: `importlib.metadata` entry points) and the refusal's message
  formatting. Added to both routes: `open` (`LocalApplication.open`), `job` (`JobService.solve`, exclusive),
  `registry` (`discovery.checked_builtin_tables`, `discovery.entry_points`, `Registry.build`), `respond` (the cli's
  `_print_document`, `_print_refusal`); `import` ends after the boundary installation (its imports were in
  `other`). After: `other` 0.4-0.7 % on F1-F4 and X2 cold, 4.5 % (46 ms) on X1 cold, 0.7-2.4 % warm. Recorded in
  `protocol.json` `amendments`. Alternative: keep §3.3's list and fail gate P0 (3). Reversible by: the commit.
- **DECISION PERF-1-5 (count and profile scope).** Count mode takes one sample per fixture and kind (counts are
  deterministic); profile mode takes the cold kind of F1-F5 and F5D. Count and profile children may run on another
  core (`--core`, recorded per sample): pinning matters for timing only. Alternative: profile every kind.
- **DECISION PERF-1-6 (profile groups).** `profile/<fixture>.json` gives the four groups twice: `groups_by_file`
  (numpy and scipy self time in the Newton/linear-algebra group, as the brief lists it) and `groups_attributed` (the
  self time of every function outside `openflowsheet`, numpy ufuncs included, charged to its callers' groups in
  proportion to the time each caller spent in it, up to five levels), since most numpy time on F5 is called from
  `cubic_pr.py`. Alternative: one partition. Reversible by: `profile_report`.
- **DECISION PERF-1-7 (S1, S2).** S1 is FB-04 duplicated U times in one revision (instances `feed_k`, `turbine_k`,
  `sink_k`, connections `S1_k`, `S2_k`, specification `n_feed_k`) through the public route; probed at U = 10:
  CONVERGED, VERIFIED on `v2_compiled`. S2 is skipped `fixture_absent(E-F6-15)` (F6-WO8 not built; OQ-7's default).
- **DECISION PERF-1-8 (identity digests).** v2: `x` = SHA-256 of `result.x`'s float64 bytes and the certificate
  digest = SHA-256 of `json.dumps(certificate.as_document(), sort_keys=True, default=str)` (the PERF-0 pilot's
  definitions), both taken from `run_v2_compiled`'s return. Legacy: `x` = SHA-256 over the sorted (name, float64
  bits) of `execute_plan`'s state; the certificate is `verify_revision`/`verify_bound`'s return. Only F5D carries an
  existing pin (§4); every other fixture's pilot records its digests and later modes must equal them.
- **DECISION PERF-1-9 (F6, F7).** Both environments are present on TR09 (`.venv-nlp` imports pyomo; `pymrm.env
  verify --variant pymrm-6089593-g2-nz800-s123-v1` prints `verified`), so both are piloted, not skipped. F6 runs
  `performance.run_case('C-MW', ...)` only (the plan names C-MW; the script's `main` runs all three cases); F7 runs
  `g12_real_loop.py` whole (solve, reproduce, live rerun) as its runner records it.
- **DECISION PERF-1-10 (F5D).** F5D (the direct `run_v2_compiled` row of A1) is a count and profile row only; a
  timing run records it as `mode_not_in_row(count,profile)`. Its counts are used only if its drum flash input digest
  equals F5's.
- **DECISION PERF-1-11 (work-package id).** `schemas/evidence-manifest.schema.json` refused `PERF` as a
  `work_package`, so `evidence/PERF/<commit>/manifest.json` could not pass `tests/test_evidence_manifests.py`. Applied
  ADR 0059 D3 as Amendment 1 did for `V17C3`: Amendment 2 appends `|PERF` (additive; `PER`, `PERF1`, `perf` stay
  refused), one isolated commit. For the orchestrator to confirm (an ADR amendment from the build lane). Alternative:
  file the manifest under an admitted id. Reversible by: that commit.
