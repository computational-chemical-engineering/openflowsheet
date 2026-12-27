# LINE08-X13-WO3e: merge F7-WO2c into X13, code health, pins

Build lane, `opus-engineer`. Rules: `docs/LINE08_RULES.md` sections on stops, git and runs only. Worktree `.claude/worktrees/x13`, branch `wp/X13`. Do not spawn sub-agents, do not push. **Budget:** 200k tokens of context planned, hard stop 350k.

**Task, one commit per item, in this order.**
1. **`git merge wp/F7`.** Conflicts in `compile/structure_v2.py` (keep both module lines) and `material/model.py` (three places). Take both sides' behaviour, with these semantics:
   - A point without `reacting`: F7-WO2c's code unchanged (`absent`, `reader`, `entering`, `no_derivative`).
   - A point with `reacting`: the switch changes nothing. Its columns are `reaction.response`'s, which cover absent species at every inlet (X13.A10, A11), so `no_derivative` is `()` there. Do not trust this sentence: test it, in a problem with the switch on, against one-sided differences, an absent product and an absent reactant, one and two inlets, TP and PH, 1e-5 of the
     row's largest entry. If a column is not the derivative, name it in `no_derivative`.
   - A dormant point names every amount input: `point.count` of them, not `len(point.masses)`.
   - The union of the tests of both branches passes.
2. **Code health, bit for bit.** `codehealth diff` against 6f8c59985 fails on: `phase/flash.py:210 flash`, a brain function (cognitive 41, 76 lines): split it at its natural seam, the reading and checking of the inputs, the route by kind of method, the one-component solve. Three new layer violations: `phase.reactive` -> `material.phase_id` and
   `material.point_eval`; `units_v2.reacting` -> `registry.tokens`. First look how the neighbours (`phase/flash.py`, `phase/multiphase.py`, `units_v2/*.py`) get the same names, and follow that. Do not edit `material/{phase_id,state}.py`, `compiled.py` or a registry module (they move other identities), and do not change `.codehealth/config.toml` to make a violation go away; if one
   cannot be removed without that, stop with the reason. Bring down what is cheap in `reaction/enthalpy.py`, `units_v2/manifest.py`, `reaction/fixed.py`; do not chase numbers. `multiphase.py` over 2000 lines (F7-WO2c) is a CH08 item, not yours.
3. **Proof of 2:** the exact comparison of all F5 flash answers before and after your commit, with the plugin `/home/eajfpeters/.cache/line07/x13wo3b.BEmE/flash_dump.py` (copy it to a folder of your own; `dump.sh` there shows the call; four parts by file, side by side, take about nine minutes), and set S8 and H1, H2 through the service.
4. **Wide run** on the clean tree, once: `~/.cache/line07/wide.sh x13w3e tests/x13 tests/f4 tests/f5 tests/f6 tests/f7 tests/w3 tests/test_package_imports.py tests/test_x01_example_plugin.py tests/test_perf2_reconstruct.py`. Only the carriers of `compiler_sha256` may fail. To repeat it, stop the old one first.
5. **Pins, last:** the re-take of `compiler_sha256` (digest test, PERF-2 F1 cold and replay, F5D certificates) by the documented way, one commit, cause, old and new value. After it no source file changes. Nothing else may move.

**Facts.** The orchestrator compared the F5 flash answers of 1dde9a355 with those of 6f8c59985 (`reacting=None`): identical where both recorded them. 17 of 17 v2 cases and 14 of 14 `std.*` manifests equal the base (X13-WO3d). F7-WO2c passed the orchestrator's own checks: 263 columns against differences, 70 steady points equal to the bit.

Environment: `/home/eajfpeters/Code/OpenFlowsheet/.venv/bin` first on PATH, `PYTHONPATH=src:.:scripts`, `OPENBLAS_NUM_THREADS`, `OMP_NUM_THREADS`, `MKL_NUM_THREADS` = 1; runs through `~/.cache/line07/light.sh`, tests split by file. Temporary files in a folder of your own (`mktemp -d -p ~/.cache/line07`), delete only there.
Decisions go into `docs/X13_DECISIONS.md`; register numbers from R-1153. **Report (200 to 300 words):** each item with its numbers, `codehealth diff` before and after, pins old and new, DECISIONs, what was not run, what the outcome brief of WO4 to WO6 needs to know.
