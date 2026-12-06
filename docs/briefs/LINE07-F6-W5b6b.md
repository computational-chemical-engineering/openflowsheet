# LINE07-F6-W5b6b (W2): route start and text parameters (CYC, WM), E-F6-13, D2's registry rule

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
**Hard budget 150k context**: at the cap commit what is complete, write in `docs/F6_DECISIONS.md` `## F6-W5b6b` where
you stopped, end. Items are ordered by priority; drop from the end, never from the acceptance runs. No push. Report 200
to 300 words. Read narrowly (`grep -n`, `sed -n`); read by function. Do not read whole test files; read the one you copy.

F6-W5b6a measured E-F6-4's generated cases: 11 of 50 admitted triples `VERIFIED` (`docs/F6_DECISIONS.md`
`## F6-W5b6a`, the matrix table at about 2146-2170; `python scripts/coverage_matrix.py --check` reproduces it). Of the
39 misses, 8 are build-lane route gaps this order closes: **CYC** (4: mixer, heater on coolprop-heos and iapws95,
`construct_unavailable(initializer:cycle, F6-WO5)`; finding F6-W5b1-F5: the route's `_start` propagates `std.feed`
and `std.turbine` only) and **WM** (4: `std.pump` on coolprop-heos, iapws95, wilson-ig, cubic.pr, `KeyError:
'work_model'`; finding F6-W5b3-F1: the route's `_si` converts every instance parameter as a quantity, so a string
structural parameter never reaches `BUILDERS["std.pump"]`). The rest wait elsewhere (DECISION LINE07-W5b6a-routing):
F5-WO2 (23), the design batch (POL 4 = F6-W4b1-F2, F6-W5b4b-F1, F6-W5b6a-Q1/F2, F3). Do not touch those.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08` (head a69c7e99). Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`. No other agent runs. At a69c7e99:
battery `GATE f6-w5b6a registry=0 records=0 matrix=1 ruff=0 format=0 docpages=0 pytest=0 slice=0 f0=0` (`matrix=1` =
the 39 misses), 4828 passed, 28 skipped, 17 xfailed; `compiler_sha256` 51efffd4; registry ad21fbfe.
Edits: `application/v2_compiled_run.py` (`_start`, `_si`, `_builder`), the revision validator only if a text
parameter is refused there, `units_v2/compile.py` (mode refusal), `units_v2/manifest.py` or the registry check (task
4), `messages/catalogue/refusals.yaml`, tests. Read only: `verify/`, `phase/`, `material/`, `methods/`, `models/`,
`std/`.

## What is binding (read these lines only)

- ADR 0065 D14 (`docs/adr/0065-F6-unit-model-framework.md` 357-365), D18 (449-452), E-F6-13 (519), new codes (550-556);
  D2 `coverage` row (115).
- `docs/F6_DECISIONS.md`: F6-W5b1-F5 (1415-1417), F6-W5b3-F1 (1803-1805), F6-W5b3-1 (1782, `Machine.initialize`),
  `## F6-W5b6a` ESCALATION Q2 (2132-2136, the ready patch).
- Code: `application/v2_compiled_run.py` `_start`, `_si`, `_builder` (grep); `units_v2/compile.py:676` (dynamic
  refused as `_unavailable("mode:dynamic")`).

## Rulings and defaults (record each as DECISION F6-W5b6b-n)

- **LINE07-W5b6a-Q2 (orchestrator): option (a).** D2 says the registry checks `coverage` at `implemented`; build the
  rule there with the engineer's patch, accept the `compiler_sha256` move, re-pin in the same commit by the
  LINE07-W4b3c-repin pattern (the FB-04 move registered in `tests/test_f8_v2_route.py`, every fixture that pins it);
  lift the strict xfail in `test_coverage_cases.py`. State old and new `compiler_sha256`.
- (i) CYC: `_start` seeds any `std.*` outlet from the unit's own start (`initialize`/`reseed`, as the machines do)
  in topological order, not a per-model list. No change to the residual, the forms, or a converged number of an
  existing case (state: the 11 VERIFIED cases' residual checks bitwise before and after, from the log).
- (ii) WM: a revision instance parameter whose manifest kind is structural text passes through as text; a wrong
  value is refused typed by the builder. Remove the `_builder` patch from the W5b-3 PMP-W route test if the route now
  expresses it, and show PMP-W's numbers unchanged (F6S.A8 both work models).
- (iii) E-F6-13: `mode_unsupported` catalogued (params as D18: the mode); `mode: dynamic` refused
  `mode_unsupported(dynamic)`; a `cosimulation` unit in a steady run refused `mode_unsupported(steady)`; `cape_open`
  refused `construct_unavailable(cape_open, X15)` (D14). Re-pin the catalogue (msg_catalogue) in the same commit.

## Task (one commit each, `F6-W5b6b: ...`)

1. CYC (default (i)); 2. WM (default (ii)); 3. E-F6-13 (default (iii)) with tests (one per refusal); 4. D2's
registry rule (ruling Q2 (a)) with the re-pin; 5. `coverage-matrix.json` regenerated and the W5b6a table updated in
`## F6-W5b6b` (the 8 triples' new outcome; a new failure traced to a finding).

## Acceptance (judged on these alone)

- C1 the 4 CYC triples: each `VERIFIED`, or its new failure traced.
- C2 the 4 WM triples: each `VERIFIED`, or its failure traced (wilson-ig, cubic.pr may then stop at F5-WO2's refusal:
  say so); PMP-W through the route without the patch, numbers as F6S.A8.
- C3 E-F6-13: the three refusals typed with catalogued codes (tests).
- C4 D2's rule in the registry (test); `compiler_sha256` move stated and registered; the 11 previously VERIFIED cases
  still VERIFIED; `git diff a69c7e99 -- src/openflowsheet/{verify,phase,material,methods,models,std}/` empty; F0 PASS.
- C5 `ruff check .` and `ruff format --check .` clean before the battery; then once, at the end: copy
  `~/.cache/line07/x08-w5b6a.sh` to `~/.cache/line07/x08-w5b6b.sh` (GATE tag `f6-w5b6b`, diff base a69c7e99, the
  read-only list of C4) and run it through `/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh x08-w5b6b
  <cmd>` in the background; wait for its notice; report the GATE line (`matrix=1` acceptable only with the remaining
  misses listed and traced), pytest counts, slice SUMMARY, the matrix count. Start it with at least 40k context left.

## Report (200 to 300 words)

Commits; C1-C5 with numbers; DECISIONs and findings; tokens used. Next (not yours): F6-W5b6c (E-F6-4 mutation
controls, E-F6-9 from `coverage.specifications` with §4.10 in full, zero-flow `--check` wiring, D16's T-form reading).
