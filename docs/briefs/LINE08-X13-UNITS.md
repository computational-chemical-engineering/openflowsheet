# LINE08-X13-UNITS: the four reactor units work (one outcome brief for X13-WO4, WO5 and WO6)

**Authority.** Card `ofs-08-workflow-briefs`, choice A: "Run X13-WO4, WO5 and WO6 as one outcome brief after X13-WO3b passes, and report its cost against the F7 work orders." Verify the card again at the start and write `executed` on it then. The criteria of section 2 are fixed by the commit of this file, before any run.

Build lane, `opus-engineer`, one at a time. Rules: `docs/LINE08_RULES.md` sections on stops, git and runs only. Worktree `.claude/worktrees/x13`, branch `wp/X13`. Do not spawn sub-agents, do not push.

## 1. The result

`std.gibbs_reactor`, `std.equilibrium_reactor`, `std.cstr` and `std.pfr` can be used in a flowsheet document through the public service, on `cubic.pr-v1` and, for kinetic units, on `composed.pr-c1-v1`; the verifier certifies their results by its own code; every refusal is typed. Authority: ADR 0082 (`docs/adr/0082-X13-reactors.md`) and `docs/derivations/X13-spec.md` sections 2.1, 3, 4, 5, 6.3 to 6.5, 7.
Suggested order: equilibrium units with V1 to V5 (WO4), `power_law` and `std.cstr` with V6 (WO5), index `node` and `std.pfr` with V7 (WO6). Another order is free.
**Not in it:** the kernel (`src/openflowsheet/reaction/` except what a unit must call), the speed of ln phi (X13-WO2c), dynamic reactors (TX), the spec's section 10.

## 2. Acceptance: one judgment, at the end

| # | Criterion | Pass |
| --- | --- | --- |
| U1 | E-X13-2, E-X13-12 | manifest documents and descriptor SHAs of all units shipped before are byte-identical; 17 of 17 v2 cases equal under the base's source hashes (`~/.cache/line07/x13w3eown/`: `iso.py`, `cmp.py`, `base.json`; copy them) |
| U2 | X13.A7, A12, A13, A14, A24, A25 (equilibrium units) | the spec's section 7, each through the public service |
| U3 | X13.A15 (Haber), A16 | one test per code of the spec's section 5, exact code and parameters |
| U4 | E-X13-8, E-X13-9; X13.A17 to A19, A29 | as stated there |
| U5 | E-X13-5 to E-X13-7; X13.A20 to A23, A30, A36 | as stated there, with the time per iteration at N = 32 (X13-Q6) |
| U6 | E-X13-11 | evidence members and notices present where the ADR says and nowhere else; `trace_underflow` is emitted |
| U7 | Verifier | no import of the solver's reaction or rate code by the verifier, by a test on imports; each defect of A25 is caught by the named check, and by a changed solver, not a changed verifier |
| U8 | Example documents | one runnable document per unit, solved to VERIFIED by the CLI in a clean process |
| U9 | Whole | F0; wide run of `tests/x13 tests/f4 tests/f5 tests/f6 tests/f7 tests/w3`, message, schema, registry, catalogue and surface suites with 0 failures at the final commit; ruff, mypy; all generator `--check`s; `codehealth diff --base <start>` (`.venv-codehealth/bin/codehealth` of the main checkout) without an unexplained rise; no new file over 2000 lines; and `tests/test_msg_coverage.py`, `test_f1_operations.py`, `test_f3_operations.py`, `test_t07_global_state.py`, `test_t07_w5e_application_results.py` |

A tolerance is never widened and no case dropped. A miss is recorded as a miss.

## 3. How it runs

- **Checkpoint:** `docs/X13_UNITS_CHECKPOINT.md`, one screen, rewritten in place: per criterion done or open with its number, the next step, open stops. Commit it with each finished part, and before 300k tokens of context; hard stop at 350k. Then end with a report of 200 words. A fresh engineer continues from this brief and the checkpoint. Nobody judges in between.
- **Pins** move once per engineer at most, in their own commit, with the cause; ADR 0082's table says which. Not `compiled.py`, `material/{phase_id,state}.py` or registry modules.
- **Decisions** go into `docs/X13_DECISIONS.md`; register numbers from R-1162. A choice the documents leave open and that is reversible: make it, as its own commit, and log it.
- **Stop and write it in the checkpoint** for: a result that disagrees with a registered value beyond its tolerance; a change of numerics on an existing path; a change of a frozen interface that ADR 0082 does not name; a sentence of the spec that cannot be right. Carry on with parts that do not depend on it.

## 4. Facts

- The point works: `flash.reactive_point`; a state point with `basis` through `compile_units`; derivatives and set S8, H1 and H2 passed. `docs/X13_DECISIONS.md`: the paragraphs "For WO4" and "For WO4 to WO6". `open_claimed`, `anchor` and `open_at` refuse such a point until this work gives the verifier's claims (X13-WO3b-CLAIM).
- `std.point_requests` does not pass `basis` on; `record_component_facts` is not touched.
- **Do first:** five test files fail on the branch since WO3, one test each (the last line of U9): the codes of the reaction kernel have no catalogue entry (`g_i`, `reaction_equilibrium_not_converged`, `reaction_rows`, `reaction_slot_limit`), an `lru_cache` in `reaction/structure.py` is not in the list of T07.G20, and fixtures hold the old catalogue hash. No wide run named these files.
- X13-WO1 gave the records with s° (`benchmarks/x13`): compose with `compose_method(..., "ELEMENTAL-ref-v1")`; T domain 200 to 1000 K; an installed wheel does not carry them. `tests/test_t08_w2_inventory.py` fails three tests until D08-X13-A32 names their vetting: not yours, and U9 does not count them.
- wp/F7 is merged up to d35d9593a. F7-WO5 has since added `discrete_states` and `event_functionals` to `ContributionV2`; merge wp/F7 only when the orchestrator says so.
- When an interface changes, search every caller in `src/`, `scripts/`, `docs/derivations/scripts/` and `tests/` before the commit: X13-WO3b missed four scripts.
- A new package, registry kind, code or message also has document and layer tests: `tests/test_package_imports.py`, `tests/test_x01_example_plugin.py`, `scripts/doc_pages.py --check`.
- `phase/multiphase.py` (2010 lines) and `material/model.py` (just below 2000) take no new code without an equal removal.

Environment: `/home/eajfpeters/Code/OpenFlowsheet/.venv/bin` first on PATH, `PYTHONPATH=src`, `OPENBLAS_NUM_THREADS`, `OMP_NUM_THREADS`, `MKL_NUM_THREADS` = 1; runs through `~/.cache/line07/light.sh`, tests split by file; wide runs through `~/.cache/line07/wide.sh`, on a clean tree, never two at once. Temporary files in a folder of your own (`mktemp -d -p ~/.cache/line07`), delete only there.

## 5. Report of the trial (orchestrator, at the end)

Tokens and hours of each engineer, handovers, stops, defects found by the judgment, by the `reviewer` and by CI, against the same figures of F7-WO5, WO6a and WO6b from `docs/LINE08_DECISIONS.md`. To the user through hub. Then the rule lapses.
