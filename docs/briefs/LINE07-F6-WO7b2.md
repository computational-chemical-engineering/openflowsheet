# LINE07-F6-WO7b2: `controller_regime` in the attempt loop and the regime row swap (F6-WO7b plan steps 3-4)

Build lane, `opus-engineer` (phase-attempt controller logic; the F6 reviewer reads it). Second part of the F6-WO7b
split. **Do not spawn sub-agents yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read
first: Pre-1.0 policy, Code health, Before any push). Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f6wo7`,
branch `wp/F6-WO7`, continue from its head 5df1a8fa (F6-WO7b1, judged PASS). No push. **Never use `git stash`.** Commit
named paths only, trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and `Claude-Session:
https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Log choices as `DECISION F6-WO7b-n` (next free n) in
`docs/F6_DECISIONS.md`. Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`,
`OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`; no xdist above `-n 3`.

**Hard budget 130k context.** Every engineer on F6-WO7b so far ran 150k-210k by reading wide. Read
`docs/F6_DECISIONS.md` lines 4471-4600 only (the F6-WO7b section: the 8-step plan with anchors, DECISIONs -1 to -7,
"Next (resume here, F6-WO7b2)" at 4592); read code by function with `sed -n`/`grep -n`; read no ADR text beyond D10's
`std.pid` paragraph (`docs/adr/0065-F6-unit-model-framework.md` lines 330-340). Never `cat` a log. Run the wide checks
once at the end through one script (log file, one summary line; it must not delete pytest's temp directory or its
parent). Checkpoints, each a commit: (i) the start of a port-ended `~s` and the contract coordinate, (ii)
`open_regime` and the row swap, (iii) the F6-WO7b-7 paydown and the re-pin, (iv) gates. At 110k commit what is
complete, update "Next (resume here)", end.

**Task:** plan steps 3-4 as "Next (resume here, F6-WO7b2)" states them: `phase/contract.py`'s `controller_regime`
coordinate (`_open` value `tracking`, `_step` via `controller.step`, closure after `_routing_closure` in `converged`,
cause `controller_regime_changed(<instance>)`, `exhausted` -> ADR 0005's cycle status, `_reopen` tells the problem the
regime, near-threshold flags into `run.near_threshold`); `V2Problem.open_regime` in `application/v2_controllers.py`
(saturated row `x[out] - limit` in place of `<pid>.pid`, as `open_forms` swaps); the start of the port-ended `~s`
(`_start` skips it today). Plus the **DECISION F6-WO7b-7 paydown**: `units_v2/binding.py` back to at most 4.0 and
`units_v2/compile.py` to at most 99.5 (their 97c38e33 debts), no gaming (no suppressions, no pass-through splits).
Steps 5-8 (verifier, Sheet-harness acceptance cases, F6-WO7s-F1 heater start, dormant pv) are row F6-WO7b's: not here.

**Acceptance (judged on this alone):**
1. `tests/w3/test_w3_signals._pid_loop` (or its successor) runs past `_start` and converges in regime `tracking` with
   outlet T = sp within the certificate tolerance when sp is reachable (quote both), at the route's level (no verifier
   check of the regime yet is fine; the run's status may be what the verifier gives without step 5, quote it).
2. A test with sp out of reach: the attempt sequence tracking -> `saturated_high` is taken by the contract (the
   conversion cause `controller_regime_changed(<pid>)` recorded), `out = out_max` (quote).
3. A wrong-sign saturated start opens `tracking`; an exhausted cycle ends with ADR 0005's cycle status (one test each).
4. F0 (`python scripts/corpus_identity.py --check`) PASS, no existing case moved (a moved case is a STOP); `tests/f6`,
   `tests/w3`, `tests/f5`, `tests/x08`, the surface suites (`tests/test_t07_*.py tests/test_t08_w2_*.py
   tests/test_m07a_surface_chain.py`), `tests/test_msg_*.py`, `tests/test_package_imports.py`, `scripts/msg_catalogue.py
   check`, `scripts/registry_builtin.py --check`, `scripts/doc_pages.py --check`, `scripts/coverage_matrix.py --check`,
   mypy on touched modules, whole-tree `ruff check .` and `ruff format --check .`. One `compiler_sha256` re-pin with the
   PERF count proof against 5df1a8fa; every other pin re-pinned once with its cause.
5. Codehealth `/home/eajfpeters/Code/OpenFlowsheet/.venv-codehealth/bin/codehealth diff --base 97c38e33 --head HEAD`:
   `binding.py` <= 4.0, `compile.py` <= 99.5, `phase/contract.py` and `v2_compiled_run.py` not above their 97c38e33
   debt, new files at health >= 9.0. Quote the lines.

**Report (200-300 words):** head SHA; items 1-5 with numbers; pins moved (old -> new, cause); test counts; F0 line;
codehealth lines; DECISIONs; "Next (resume here)" for row F6-WO7b (steps 5-8).
