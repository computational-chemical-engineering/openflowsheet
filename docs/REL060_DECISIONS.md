# REL060 build decisions (append-only)

Build-lane choices made while implementing the 0.6.0 release's work orders, each with the
alternative and how to reverse it. The design authority is `docs/briefs/REL060-line-0.6.md`.

## LINE06-R-WV: `scripts/wheel_data_check.py --f2` (RC item `WHEEL-F2`, D-5 WV-1 to WV-6)

- **DECISION R-WV-1: the input assertions are their own check, `f2.inputs`.** D-5 ("Inputs")
  says the script asserts each raised document has `schema_version` 2 and N differs from its
  source only at `/materials/thermal_coordinate`, but gives that assertion no check id among WV-1
  to WV-5. Choice: a sixth check `f2.inputs` (after `wheel.built`), which must pass like the others
  for exit 0; it also carries the five document digests WV-6 asks for. Strictest reading: a wrong
  input fails the item by name instead of only through whatever the probes then do. "Differs only
  at" is read as "differs exactly there": N equal to its source (control (e)) fails `f2.inputs` as
  well as `f2.refusal`. Alternative: fold the clause into `f2.probes` (WV-2). Reversible by moving
  the `inputs_findings` clause into the `f2.probes` condition in `run_f2_checks`.
- **DECISION R-WV-2: WV-4's registry is read with `git show C:benchmarks/f0/corpus.json`**, not
  from the working tree, so that "at C" holds even if the checkout carried an uncommitted edit (the
  item already refuses a checkout whose HEAD is not C). Alternative: read the working-tree file, as
  `run_checks` reads `benchmarks/v03/registration.json`. Reversible in `run_f2_checks`.
- **DECISION R-WV-3: the probes record the thread variables they ran with**, and `f2.probes`
  requires each of `OPENBLAS_NUM_THREADS`, `OMP_NUM_THREADS`, `MKL_NUM_THREADS` to be `"1"` on both
  sides, so WV-2's "both with ... = 1" is checked, not only arranged. Alternative: set them and not
  check them. Reversible by dropping the `threads` clause of `f2_findings`.
- **DECISION R-WV-4: a document's run in WV-3 also requires exactly one `run_manifest` output and
  every `artifacts` value to be 64-hex**; N's admission is a pass only as `{"admitted": ...}`, any
  other exception than `ApplicationError` is recorded as an error and fails WV-5. These make the
  check stricter than D-5's words without adding a value D-5 does not name.

## LINE06-R-FIX

- **DECISION R-FIX-1 (F-1): WV-5 records `{"admitted": bool(report.admitted)}` and requires `{"admitted": True}` for the base's v2.**
  An `AdmissionReport` with `admitted: false` is not an admission. Alternative: keep the type name. Reversible by
  reverting `ddf883ed`.
- **DECISION R-FIX-2 (F-2): the `junit-cases` tests build step 1's record with `step1_checks`, and `legs.junit` records
  `compared_with_step1` (the legs whose step-1 hash was found and compared).** Alternative: leave the silent skip.
  Reversible by reverting `d8e9fcab`.
- **DECISION R-FIX-3 (F-3, orchestrator: pin): `--case <file>::<test>=<N>` pins the matched count on every leg**
  (N a positive decimal integer, else exit 2); `legs.cases` fails on a leg whose count differs and records the counts.
  `F2-THREE-OS` pins 56 and 1 (measured on all four legs of run 46041020889). Alternative: four-leg equality only.
  Reversible by dropping `=N` from `release/lines/0.6.json` (the parser keeps the old form).
- **DECISION R-FIX-4 (N-1): controls for a push run not `completed` (fails exactly `legs.push_run`) and control (d)
  asserts `== {"legs.cases"}`.** Tests only. F-3 and N-1 share one commit (one test file).

## LINE06-K3 (2026-11-28): harvest `edbfde65`, K3 `92e1b20b43a011b5961b135d2b7c1ebfc80fd5d0`

- Harvest (RP §5.2): REL051's manifest (`ee934680…`) has 3 limitations and 0 non-pass checks; all 3 classed P in
  REL050's rows' form (no scientific judgement needed). `HARVEST_EXCLUDED = ("evidence/REL060/",)`. `HARVEST_SIZE`
  (111, 1188, 154) -> (112, 1191, 154), measured. Matrix 1342 -> 1345 items, P 841 -> 844; `--check` 0 problems.
  `evidence/REL060/` does not exist.
- K3: 0.6.0 in `pyproject.toml`, `__init__.py`, the two project_summary fixtures, `test_m06_w27_coverage.py`;
  envelope `v0.6-envelope-1` / `0.6.0` plus one header line; `ENVELOPE_ID`; `A10_PINS_0_6_0` (test_m07 sum and
  docstring, test_m07a loop, test_v03 `RELEASE_PINS`, swap control and a `pre_0_6_0` control). `RELEASED` in
  `test_v02_main_version.py` already holds 0.5.1; 0.6.0 enters after the tag, so nothing there at K3.
  `tests/fixtures/x06/pre_x06_policy_surface.json` keeps `0.6.0.dev0`: a snapshot taken at `aa5822ac`, and its test
  substitutes `__version__`.
- **DECISION K3-README: the status row's "New in 0.6.0" clause names F2 (material model, v2 specification and
  revision, lowered to the same solve), F8 WO1-WO3 as the bundle v2 format "no solve writes it yet" (WO6 wiring is
  0.7; `bundle_v2` is reached only by the CLI reader), X06's four capabilities, and "job resume is not in 0.6.0".**
  Evidence classes (F8-WO4) and per-platform records (WO5 has no real record yet) are left out. Alternative: a bare
  "Released in 0.6.0" row without a clause. Reversible by editing the README row (docs only, a D2.4 path: before C).
- Tests (K3 brief set plus the surface suites `test_t07_*`, `test_m07a_surface_chain`): 4284 passed, 73 skipped at
  the harvest and again at K3; no failure at K3. F0 at K3: PASS (M1 50/50 ... M9 42/42). Ruff check and format clean.
- Preconditions at K3: P1 all 28 packages have a `tested` manifest at an ancestor of K3; P3 36 of 36 required ADRs
  Accepted; P4 `RP.L01-L11: PASS`; P6 `ref-x86-64`.

## LINE06-J (2026-11-28): J `2eef9bafe986d10f21e4da61fb3ba266c4c614a0`, proposed C `c9380cacf9e44f5ccb97688d7bd3a3d24473dd0f`

- Re-takes from clean `rc-k3-060` at K3 92e1b20b (`git status --porcelain --ignored`: 0 lines, 18:04:43; kernel
  6.12.86+deb13-amd64; load 0.35), recipe of 0.5.1's J' (`run_case` + `write_files`; scripts under
  `~/.cache/line06/rel060-cut/bin/`): five G10 4-7 s, IDAES 8 s, REAL 2011 s (DECISION_STABLE, T* 653.1500351610193,
  run_cold 32), all exit 0, file sets equal (51 files). Old version and host read from the committed records:
  `0.6.0.dev0` (G10, re-taken by 0252f93f), sidecars `SMM-TR09`, platform
  `Linux-6.12.86+deb13-amd64-x86_64-with-glibc2.41`.
- Proofs: five G10 PASS with counts equal to 0.5.1's (TR-E2 41/146/20, TR-E2-FAR 79/320/35, TR-E2-FD 70/215/20,
  LOOP-R 91/285/26, LOOP-S 37/124/20; path=0 platform=0 other=0 environment=equal host=0); REAL PASS changed-digests=5
  digest=9 timing=528 path=0 version=0 platform=0 other=0 environment=equal host=0; IDAES PASS differing= platform=0
  inputs=0 other=0 (byte-identical, not changed).
- **J = 2eef9bafe986d10f21e4da61fb3ba266c4c614a0** (42 files, on f1d3e40f). At J: `-m nlp test_m05_g10_replay` 5
  passed; REAL `--replay` REPLAY PASS differences=0 (7 s); retake and journey-record tests 193 passed, 6 deselected.
- Journey from clean `rc-j-060` at J (0 lines, 18:39:48), PYTHONPATH=src: exit 0, 4557 s, refined, R3
  DECISION_STABLE, T* 653.1500351610193.
- **C (proposed) = c9380cacf9e44f5ccb97688d7bd3a3d24473dd0f**, the record under `benchmarks/m07/journey/2eef9baf.../`
  (12 files, file set equal to 0.5.1's). Against 0.5.1's record (6cf18bb1): journey.json 71 of 10794 leaves differ,
  the same classes and counts as 0.5.1 against 0.5.0: wall_s 27 (R0/R1 grid 9+9, budgets R0/R1/R3, accounting
  R0/R1/R3/journey/t_star_resolve, R3 t_star_resolve), digests 39 (coupling_sha256 R0/R1 grid and artifacts 9 each,
  R3 candidate coupling_record_sha256, parent_checks R3/journey run_sha256), `commit`, R3's `m05_record` 4 (path,
  sha256, offered.sha256, offered.anchor). Every number bitwise equal. The other files' counts equal the 0.5.0 to
  0.5.1 pair's (experiments 148/228, coupling 34/34/34/30, m05 experiments 48/144, m05 study 15/446: timing, digests,
  `run_commit`); both experiment stores equal after dropping timing and digest leaves.
- At C in clean `rc-c-060` (0 lines, 19:57:21): `check` ACCEPT; replay bitwise 26 s (PYTHONPATH=src) and 25 s
  (src:<nlp-test-tools>, step 15's line), tree clean after; OMP_NUM_THREADS=2 exit 2 (refused, as designed);
  `journey_carry(J, C)` carried, differs=(); `tests/test_m07_journey_record.py` 124 passed, 7 deselected.
  `git diff --name-only K3 C`: 42 m05 records, 12 journey files, 1 docs file (this log, before this entry).
- Load at the samples: 0.35 to 1.31 (1-min). No stop. Run worktrees removed; outputs kept in
  `~/.cache/line06/rel060-cut/`.
