# LINE07-F4-WO4e: pay `v2_compiled_run.py` back to main's debt, bit-identical (fix of F4-WO4d item 8)

Build lane, `opus-engineer` (a refactor of the compiled run path; the reviewer reads it at F4's end). **Do not spawn
sub-agents yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read first: Pre-1.0
policy, Code health, Before any push). Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f4wo4b`, branch
`wp/F4-WO4b`, continue from its head f172408b. No push. **Never use `git stash`.** Commit named paths only, trailers
`Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and `Claude-Session:
https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Log choices as `DECISION F4-WO4e-n` in `docs/F4_DECISIONS.md`.
Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`,
`OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`; no xdist above `-n 3`. **Hard budget 80k context**: this
is a small WO. Read by function with `sed -n`, never whole files. Run the wide checks once at the end through one script
that writes a log and prints one summary line. **Your runner must not delete or move pytest's temp directory or its
parent** (the last engineer's did, about 1200 spurious errors).

**Task.** F4-WO4d (judged MISS on this clause only, `docs/LINE07_DECISIONS.md:5777`) raised
`src/openflowsheet/application/v2_compiled_run.py` from main's debt 49.4 to 49.5 (codehealth). Bring it to at most
49.4 against main without changing any behaviour or byte: start with `codehealth diff --base main --head HEAD` and the
file's per-function report (`codehealth scan` on the file) to see which function F4-WO4d grew, then extract or
simplify there. Moving code into a new or another module is fine if that module stays clean and no other file's debt
rises (the CH07 rule: the reviewer reads relocations; no gaming such as suppressions, splitting a function into
pass-through halves, or scope changes). The science is settled and judged; do not touch it.

**Acceptance (judged on this alone):**
1. `/home/eajfpeters/Code/OpenFlowsheet/.venv-codehealth/bin/codehealth diff --base main --head HEAD`: 
   `v2_compiled_run.py` debt <= 49.4; no other file higher than at f172408b (quote the line for each touched file).
2. Bit-identical: `python scripts/corpus_identity.py --check` PASS (M1 50/50, M2-M5 61/61, M6 85/85, M7 52/52, M8
   105/105, M9 42/42); `compiler_sha256` ca840fff unchanged (if `v2_compiled_run.py` is in COMPILER_MODULES and the hash
   moves, that is a STOP: report, do not re-pin); the three-revision byte probe of F4-BND design I-1
   (`docs/derivations/F4-BND-design.md:443`, as WO-A item 7 ran it, see `docs/F4_DECISIONS.md` section F4-WO4c) bytes
   equal.
3. Tests unchanged: `tests/f4/test_bnd_*.py` (14 passed, 1 xfailed at f172408b), `tests/f4`, the surface suites
   (`tests/test_t07_*.py tests/test_t08_w2_*.py tests/test_m07a_surface_chain.py`), `tests/test_msg_*.py`,
   `tests/test_package_imports.py`; mypy on touched modules; whole-tree `ruff check .` and `ruff format --check .`.

**Report (150-250 words):** head SHA; the debt line before and after; which functions changed and how; items 2-3 with
counts; DECISIONs.
