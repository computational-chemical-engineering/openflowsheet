# LINE08-F7-WO4: openings at an event, anchors, phase volumes, watch functions

Build lane, `opus-engineer`. Rules: `docs/LINE08_RULES.md`, its sections on stops, git and runs only. Worktree `.claude/worktrees/f7`, branch `wp/F7`. Do not spawn sub-agents yourself.

**Budget.** 250k tokens of context, at most 50k of it for reading before the first code. Read the ranges below, not whole files; one summary line per run; one wide run, at the end. At the cap commit what is
complete, write in `docs/F7_DECISIONS.md` where you stopped, and end. Build and commit in the order of the parts, so that a stop leaves whole parts.

**Task.** Row 4 of `docs/design/F7-refresh.md` section 4. The design is section 3.2 (lines 203 to 337) and, for the controller, 3.3 (338 to 374); the ruling on bands is `docs/derivations/F7-rulings.md` R2.
1. **Phase volumes by slot**, with derivatives, as a member of `PointEvaluation` (`material/model.py:341`) beside `phase_amounts` and `phase_enthalpies` (note, section 3.1, last lines of the table's text). WO2b waits for it.
2. **The boundary table** of 3.2 ("What a point does at a boundary") as tests at C = 1 and C = 3, before you change behaviour. A row that does not hold is a finding: report the measured value.
3. `MaterialModel.anchor(point, inputs)` and `MaterialModel.open_at(point, inputs, signature)`, slot leaves and slot appears as 3.2 "At the event" says.
4. `phase/contract.py`: the argument `opening` of `solve` (line 1357) and one branch in `_open` (line 1046). `None` is today's code path, statement for statement.
5. `units_v2/controller.py`: the unclamped output. New `src/openflowsheet/dynamic/watch.py`: the functions of the table "Coordinate / Function g" and their bands. **Not** the locator, the step loop or
   the slide guard (WO6a).

**Facts.**
- WO1 and WO2a are judged PASS. `tests/f7/probes.py` has `ProbeVessel`; a point over contents takes amounts `("holdup", cv)`.
- The prototype `~/.cache/line07/d08f7b/proto.py` ran this design outside `src/`; its numbers are in 3.2.
- `TAU_BETA` = 1e-12 raises `SetChangedError`; a claim of one phase inside the envelope is accepted, so a claim proves nothing about the set.

**Pins.** As in F7-WO2a: in one commit after the code, with cause and isolated proof, you may re-take `compiler_sha256`, `BASE_MODEL_VERSION` (`tests/f6/test_template_run.py`), PERF-2 F1 and F5D (read all four samples)
and the registry digest if a method's module set moves it. Any other pin is a stop. Tools: `~/.cache/line07/f7wo2/` (`again.sh`, `decl.sh`, `env.sh`, `patch_sh.py`); use copies under `~/.cache/line07/f7wo4/` with your start commit as base.

**What not to do.** No change of a steady path: `open_at` and `anchor` are called by no steady code. No tolerance changes. No flash or Newton step in `anchor`.

**Acceptance.**
1. Phase volumes: derivatives against central differences <= 1e-6 relative at C = 1 and 3, one and two phases; their sum equals the total volume of the point to 1e-12 relative.
2. The boundary table's tests pass at C = 1 and C = 3.
3. An opening seeded at a fraction of 1e-9 solves the next step for step lengths from 1e-3 s on; tracking is present after a removal.
4. The change of a value at fixed inputs by anchoring is logged and at most 1e-10 relative.
5. Steady: 17 of 17 v2 cases equal in every member with the source hashes of the start commit; v1 documents 76, 0 differing; `tests/f5`, `tests/f6` contract suites with equal Newton and flash call counts.
6. Each watch function against its value from an independent calculation on one state on each side of its zero.
7. F0 (`scripts/corpus_identity.py --check`), `tests/f7`, the surface suites, `registry_builtin.py --check`, `codehealth diff`, whole-tree ruff, mypy. Wide run through `~/.cache/line07/wide.sh` in the background.

Environment: `/home/eajfpeters/Code/OpenFlowsheet/.venv/bin` first on PATH, `PYTHONPATH=src`, all three of `OPENBLAS_NUM_THREADS`, `OMP_NUM_THREADS`, `MKL_NUM_THREADS` = 1, at most 4 cores.
Decisions go into `docs/F7_DECISIONS.md`. **Report (200 to 300 words):** each acceptance number, pins moved with cause, DECISIONs, what was not run, what WO2b, WO3 and WO6a need to know.
