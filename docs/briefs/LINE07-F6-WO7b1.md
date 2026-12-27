# LINE07-F6-WO7b1: close F6-WO7b's checkpoint (i): register `std.pid`, re-pin, prove inert

Build lane, `opus-engineer`. Split from F6-WO7b after two engineers stopped at the context cap (cc8fda3c, 61d70ae6):
this WO is deliberately small. **Do not spawn sub-agents yourself.** Rules:
`/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read first: Pre-1.0 policy, Code health, Before any push).
Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f6wo7`, branch `wp/F6-WO7`, continue from its head
61d70ae6 (a WIP commit; amend nothing, add commits). No push. **Never use `git stash`.** Commit named paths only,
trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and `Claude-Session:
https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Log choices as `DECISION F6-WO7b-n` (next free n) in
`docs/F6_DECISIONS.md`. Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`,
`OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`; no xdist above `-n 3`.

**Hard budget 100k context. Narrow reads only:** read `docs/F6_DECISIONS.md` lines 4471-4560 (the F6-WO7b section:
plan, Continuation 1, "Next (resume here)" at line 4549) and nothing wider of that file; read code by function with
`sed -n`/`grep -n`; do not read the ADR or the sheet beyond the lines named here; never `cat` a test log. Run the wide
checks once at the end through one script that writes a log and prints one summary line; it must not delete pytest's
temp directory or its parent. At 85k commit what is complete, write where you stopped, end.

**Ruling on Q-F6-WO7b-D (orchestrator, from the sheet):** `docs/derivations/F6-std-seed.md` §4.10's coverage table
has a `pid` row with "—" in every column ("dormant pv refused"). So `std.pid` gets a `coverage` block that reproduces
that row, and `scripts/coverage_matrix.py` emits it without a material feed case (a unit with no material port has no
`h_mass` rows, forms, reactivation or `t_seed`). Log as DECISION; if E-F6-9's generated check then differs from §4.10
anywhere else, STOP.

**Task (the "Next (resume here)" items up to the re-pin, nothing beyond):**
1. Register `std.pid` (`STD_UNITS`, `std.json` via `scripts/registry_builtin.py`), coverage per the ruling.
2. `controller_regime` as a discrete coordinate in `unit_coordinates` (v2_compiled_run.py near :1071; values
   `tracking`, `saturated_low`, `saturated_high`, opening value `tracking`), no contract wiring yet (that is F6-WO7b2).
3. `mode_unsupported` gains its `reason` argument (ruling C): catalogue edit, one `msg_catalogue` re-pin with cause.
4. Tests for the two refusals in `application/v2_controllers.py`: `out_min > out_max` ->
   `parameter_quantity_invalid(<U>, out_min)`; `law: p` -> `mode_unsupported(steady, proportional_only)`. One test that
   a flowsheet with a `std.pid` (pv probing a stream T, out sinking into a heater duty) compiles: rows and owned
   variable present (it need not solve yet).
5. Re-pin `compiler_sha256` 02afedcf -> new once, with the PERF count proof against 97c38e33 (pattern
   `tests/test_perf2_reconstruct.py:444-539`, the `F6_WO7S_MOVED` table at :648).

**Acceptance (judged on this alone):** items 1-5 with their tests passing; F0 (`python scripts/corpus_identity.py
--check`) PASS with no existing case moved (a moved case is a STOP); `tests/f6`, `tests/w3/test_w3_signals.py`,
`tests/test_structure_v2.py`, the surface suites (`tests/test_t07_*.py tests/test_t08_w2_*.py
tests/test_m07a_surface_chain.py`), `tests/test_msg_*.py`, `tests/test_package_imports.py`, `scripts/msg_catalogue.py
check`, `scripts/registry_builtin.py --check`, `scripts/doc_pages.py --check`, `scripts/coverage_matrix.py --check`,
mypy on touched modules, whole-tree `ruff check .` and `ruff format --check .`; codehealth
`/home/eajfpeters/Code/OpenFlowsheet/.venv-codehealth/bin/codehealth diff --base 97c38e33 --head HEAD`: new files at
health >= 9.0 or a logged reason, `v2_compiled_run.py` not above its 97c38e33 debt. Update "Next (resume here)" for
F6-WO7b2 (plan steps 3-4).

**Report (150-250 words):** head SHA; items 1-5; pins moved (old -> new, cause); test counts; F0 line; codehealth
line; DECISIONs.
