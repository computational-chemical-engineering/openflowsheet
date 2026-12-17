# LINE07-F6-W5b6a (W2): E-F6-4's generated cases (bases file, `coverage` blocks, VERIFIED per admitted triple)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
**Hard budget 150k context**: at the cap commit what is complete, write in `docs/F6_DECISIONS.md` `## F6-W5b6a` where
you stopped, end. Items are ordered by priority; drop from the end, never from the acceptance runs. No push. Report 200
to 300 words. Read narrowly (`grep -n`, `sed -n`); read by function. Do not read whole test files; read the one you copy.

ADR 0065 D16's coverage matrix has its verdict half (`scripts/coverage_matrix.py`, F6-WO2: 120 triples, 10 v2 native
units x 12 methods x definitions; **50 admitted**, all `mat-v1`, on `composed.coolprop-heos-v1`,
`composed.iapws95-v1`, `composed.pr-c1-v1`, `composed.wilson-ig-v2`, `cubic.pr-v1`; 70 refused `capability_missing`).
Its case half is missing: no `benchmarks/f6/coverage-bases.yaml`, and no `std.*` manifest has a D2 `coverage` block
although every descriptor is `status: implemented` (`std/__init__.py:170`), for which D2 makes `coverage` required
("which the registry checks"; that check does not exist). This order builds the case half and measures it. W5b-6b
(next, not yours) does the mutation controls, CI wiring, E-F6-9 from `coverage.specifications`, E-F6-13 and D16's
T-form reading (DECISION LINE07-W5b6-split).

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08` (head 6dde4d56). Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts` (CoolProp 8.0.0 is installed
there). No other agent runs. At 6dde4d56: battery GATE all 0 (4821 passed, 28 skipped, 16 xfailed; slice 8/8; F0 9/9),
`compiler_sha256` 51efffd4.
Edits: `std/*.py` (the `coverage` block of each manifest only; re-pin the registry in the same commit, the
LINE07-W4b3c-repin pattern), `scripts/coverage_matrix.py`, `benchmarks/f6/coverage-bases.yaml` (new),
`benchmarks/f6/coverage-matrix.json` (regenerated), `units_v2/manifest.py` or the registry's descriptor check (the
"`coverage` required at `implemented`" rule, only if it is not elsewhere), tests under `tests/f6/`. Read only:
`application/`, `verify/`, `phase/`, `material/`, `methods/`, `models/`, `units_v2/` other than `manifest.py`.

## What is binding (read these lines only)

- ADR 0065 D2 `coverage` row (`docs/adr/0065-F6-unit-model-framework.md` 115), D16 (386-418, "Coverage matrix"
  paragraph), E-F6-4 (495), E-F6-19 (539, the log it will read). Schema: `schemas/model-manifest-v2.schema.json`
  1028-1055.
- `scripts/coverage_matrix.py` (docstring 1-24; `verdict_rows` 70, `run` 147).
- The route: `application/v2_compiled_run.py:1085` `run_v2_compiled`; the case builder to copy:
  `tests/f6/test_route_c3.py` 56-200 (`_quantity`, `_instance`, `_connection`, `_fixed`, `revision`, `feed1`).
- Known route limits (do not fix; record which triples they block): the route refuses `{derived}` specification targets
  (F6-W5b2b-F2) and carries no text parameter such as `work_model` (F6-W5b3-F1); the verifier's phase check grades a
  degenerate (zero-amount) support `unsupported` (F6-W5b2b-F4, parked for the design lane).

## Defaults (record each as DECISION F6-W5b6a-n)

- (i) Bases entries. One entry per admitted method: component set and the four named states `liquid`, `vapour`,
  `two_phase`, `supercritical`, each (T, P, z) inside the method's domain, z strictly positive (avoid F4's degenerate
  support). Check each state's phase with the method's own flash and record T, P, z and the measured phase set. A
  state the method cannot realise (`two_phase` at fixed (T, P) for a one-component method, off saturation) is omitted
  and named in the DECISION; D16 then fails any unit that names it, so no unit's coverage names a state some admitted
  method lacks (default (ii)).
- (ii) `coverage` blocks. Per unit: `feed` names one state every admitted method has; `specifications` a set the route
  expresses (duty, not a derived T target; the pump on its default `work_model`); `parameters` numeric only. Choose
  so the case is physically sensible for the unit (pump liquid, compressor and turbine vapour, flash reaching two
  phases by its duty). The registry rule: a v2 descriptor at `implemented` or above without `coverage` is refused typed.
- (iii) The case. For an admitted triple: feed(s) from the bases entry's named state -> unit with its `coverage` ->
  sink(s), as a v2 revision through `run_v2_compiled`. Record per case: status, attempts, certificate status, the
  failing check ids, residual and tolerance (E-F6-19 reads these later). Extend the committed table
  (`coverage-matrix.json`) with each case's outcome; the table format moves to `-v2` if its rows change shape.
- (iv) The check. As D16: `--check` fails on an admitted triple without a bases entry or without the named state, on
  a case not `VERIFIED`, and on an untyped refusal. **No exception list, no skips.** A case that misses stays a miss:
  the summary line names the count and the triples; `matrix=` in the battery is then non-zero and E-F6-4 is reported
  not met with the blocking findings. If CoolProp is not importable, the CoolProp triples fail as missing (not skipped).

## Task (one commit each, `F6-W5b6a: ...`)

1. `benchmarks/f6/coverage-bases.yaml` (default (i)) with the measured phase sets.
2. `coverage` blocks on the ten `std.*` manifests (default (ii)) and the registry rule; registry re-pinned.
3. The case generator in `scripts/coverage_matrix.py` (defaults (iii), (iv)); one summary line, per-case rows in the
   log; the table regenerated.
4. A test in `tests/f6/` that runs `--check` on the built-in registry and one that runs a single case by hand and
   compares the generator's outcome (status, certificate) with it.
5. The measured matrix: a table in `docs/F6_DECISIONS.md` `## F6-W5b6a` (unit x method: VERIFIED, or the failing
   ids and the finding they trace to: F6-W5b2b-F2, F6-W5b3-F1, F6-W5b2b-F4, or new `F6-W5b6a-Fn`).

## Acceptance (judged on these alone)

- C1 the bases file: 5 entries, each state with its measured phase set; omissions named.
- C2 ten `coverage` blocks; the registry refuses a v2 `implemented` descriptor without one (a test); registry
  re-pinned, `compiler_sha256` 51efffd4 unmoved, no served digest moved (state both).
- C3 all 50 admitted triples run by the generator; the C5 table with every miss traced. E-F6-4's case half stated as
  met (50/50 `VERIFIED`) or not met with the count and findings.
- C4 `git diff 6dde4d56 -- src/openflowsheet/{application,verify,phase,material,methods,models}/` empty; `units_v2/`
  limited to `manifest.py`; `std/` diffs only in `coverage` blocks; F0 PASS.
- C5 `ruff check .` and `ruff format --check .` clean before the battery; then once, at the end: copy
  `~/.cache/line07/x08-w5b5.sh` to `~/.cache/line07/x08-w5b6a.sh` (GATE tag `f6-w5b6a`, diff base 6dde4d56, the
  read-only list of C4) and run it through `/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh x08-w5b6a
  <cmd>` in the background; wait for its notice; report the GATE line (`matrix=` non-zero is acceptable only as C3's
  stated misses), pytest counts, slice SUMMARY. Start it with at least 40k context left (about 65 min).

## Report (200 to 300 words)

Commits; C1-C5 with numbers; DECISIONs and findings; tokens used. Next (not yours): F6-W5b6b.
