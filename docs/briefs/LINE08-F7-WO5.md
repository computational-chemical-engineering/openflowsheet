# LINE08-F7-WO5: scenario, events, inputs, functional programs, the policy and the binder of a dynamic document

Build lane, `opus-engineer`; the package's `reviewer` pass comes after WO8. Rules: `docs/LINE08_RULES.md` sections on stops, git and runs only. Worktree `.claude/worktrees/f7`, branch `wp/F7`. Do not spawn sub-agents, do not push.

**Budget.** 300k tokens of context planned, hard stop at 350k; at most 70k for reading before the first code. Read ranges, print one summary line per run. At the stop commit what is complete, write in `docs/F7_DECISIONS.md` where you stopped, and end.

**Task.** Row 5 of the table in `docs/design/F7-refresh.md` section 4. Four groups, each with its own commits:
1. **Policy `F7-dynamic-v1`** (note 3.5): its own document; `F6_COMPILED_V1`'s entries unchanged in it; theta = 100 s; the locator's numbers of note 3.2; the event floors per kind (D2.2). Also the nominal, tolerance and floor of an attribute's holdup (FINDING F7-WO2b-2), and iota's floor, at most 1e-9 (F7-WO4-7).
2. **Schemas and types**: `dynamic-scenario` and `functional-program`; `dynamic/{spec,events,inputs,functional}.py`; `discrete_states` and `event_functionals` of `ContributionV2` (left open by F7-WO2a-1).
3. **The binder** (note 3.7, A-3b): dynamic units named directly, `variant_parameters`, `fills`; it checks the manifest's `modes` and carries `zero_holdup_form` into the `HoldupDecl`; it checks a `HoldupDecl` against the inlet's layout (Q1.R7, FINDING F7-WO2b-3).
4. **The opening of a run at t0**: the checks `IndexGuard.check_structure` and, for a steady start, `check_steady_start`, both called; the opening record lists (point, component) from `PointEvaluation.no_derivative`, and a rank refusal is reported with that list.
Not yours: the step loop, the locator's search, the ledger (WO6a); `std.flash.dynamic` and `std.pid.dynamic` as units that run (WO6b); run kinds and `submit_run` (WO7); trajectories (WO8). The example of note 3.7 must *bind*, not run; if it needs manifests of those two units to bind, they are test manifests in `tests/f7/probes.py`.

**Read.** `docs/design/F7-refresh.md` 3.2 (only the locator's numbers and the floors), 3.5, 3.7 (lines 459 to 637), 3.8 if it speaks of inputs. ADR 0066 `docs/adr/0066-F7-problem-ir-run-kinds.md` lines 422 to 453 (A-3, A-3b, A-4), 324 and 329 (E-F7-11, E-F7-13). `docs/derivations/F7-absent.md` section 2 (the record) and section 4, last sentence. `docs/F7_DECISIONS.md`: grep `WO5`.
Code by function: `units_v2/{binding,types,manifest,holdups}.py`, `compile/{spec,serialize}.py`, `dynamic/{index,operators,watch}.py`, the module that holds `F6_COMPILED_V1`.

**Facts.**
- wp/F7 has WO1, WO2a to WO2c, WO3 and WO4. A dynamic binding sets `MaterialModel.entering` in `compile_units`; it is not in the cache key, so nothing may evaluate a point before.
- A tank with a constant outlet flow has no determined steady state; a given pressure with a free flow passes A-6 and fails D7. Both are tests for group 4.
- X13-WO3e works beside you on `wp/X13` and edits `units_v2/manifest.py`, `phase/flash.py` and `material/model.py`. Keep your edits of shared files small. When an interface changes, search every caller in `src/`, `scripts/`, `docs/derivations/scripts/` and `tests/` before the commit: X13-WO3b missed four scripts.
- No unit can state a lower bound on an owned variable (FINDING F7-WO2b-4, `docs/F7_DECISIONS.md`): WO6a needs it for the amounts. Say what it takes; build it only if it is additive and moves no steady document.

**Rules of the task.** Steady results, documents, manifests and `F6_COMPILED_V1`'s hash do not move. No edit of `compiled.py` or `registry/descriptor.py` (STOP F7-WO1-A). No program code from a document is executed: a functional program is data of a closed schema, refused outside it. No placeholder: what is not built is refused by a typed code.

**Acceptance.**
1. The example of note 3.7 binds and compiles; its document, spec and policy hash are the same in two processes.
2. One invalid fixture per refusal of note 3.7, each with its own code and pointer.
3. E-F7-11: simultaneous events apply in (priority, id) order; control: with two priorities exchanged the result differs. E-F7-13: an event program added to a probe leaves the main problem's `model_version` unchanged.
4. The twin's residual at t0 is bit-equal to the pinned backend's; 0 recompiles over 5 segments.
5. A missing floor gives `event_floor_unregistered`; every entry of `F6_COMPILED_V1` is in `F7-dynamic-v1` byte for byte.
6. Group 4: three tanks (accepted, undetermined, index refused) each with its record; an absent component in the record.
7. **After the last code commit, once and on a clean tree:** `wide.sh f7wo5 tests/f6 tests/f7 tests/f5 tests/w3 tests/test_package_imports.py tests/test_x01_example_plugin.py tests/test_perf2_reconstruct.py` with the message, schema, registry and document suites; F0; whole-tree ruff and mypy; `codehealth diff` without an unexplained rise. Pins last, in their own commit.

Environment: `/home/eajfpeters/Code/OpenFlowsheet/.venv/bin` first on PATH, `PYTHONPATH=src`, `OPENBLAS_NUM_THREADS`, `OMP_NUM_THREADS`, `MKL_NUM_THREADS` = 1; runs through `~/.cache/line07/light.sh`, the wide run through `~/.cache/line07/wide.sh`, never two at once. Temporary files in a folder of your own (`mktemp -d -p ~/.cache/line07`), delete only there; check a tool's options before giving it a path in the worktree.
Decisions go into `docs/F7_DECISIONS.md`; register numbers from R-1156. **Report (200 to 300 words):** each acceptance number, DECISIONs, pins moved, what was not run, what WO6a needs to know.
