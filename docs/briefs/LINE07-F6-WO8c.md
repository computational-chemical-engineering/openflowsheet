# LINE07-F6-WO8c: the structural-rank check in polynomial time (FINDING F6-WO8b-F1)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read first:
Pre-1.0 policy, Code health, Before any push, Host runs). Worktree
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f6wo8`, branch `wp/F6-WO8`, from 99d867f3 (the branch's head). No push. **Never use `git stash`.**
Commit named paths only, trailers `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>` and `Claude-Session:
https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`. Log choices as `DECISION F6-WO8c-n` in `docs/F6_DECISIONS.md` (new section at the end). Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`, `OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
OPENBLAS_NUM_THREADS=1`. Temporary files only in `~/.cache/line07/f6wo8c/`. Several agents work at the same time, each in its own
worktree: touch no other worktree.

**Hard budget 90k context.** Read by function or section with `sed -n`/`grep -n`, never a whole large file or log. Commit at
each step. **Wide run:** once, at the final code head, only through `~/.cache/line07/wide.sh <tag> <test dirs and files>`, started
in the background from your worktree: it waits for one of two shared slots, runs two parallel parts plus F0 and prints one line
(details in `~/.cache/line07/<tag>/`). Before it, run only the test files you touch, one process.

**The defect.** `src/openflowsheet/numerics/linear.py:121` (`factorize`) calls scipy 1.15.3's `structural_rank` before every `splu`. On the column
of `scripts/f6_scaling.py` it takes 0.018, 0.53 and 17.2 s at N = 8, 10, 12 stages (about 5.5-fold per stage), so a 20-stage column does not end in
30 min, while SuperLU takes 0.7 ms at N = 10. Section F6-WO8b of `docs/F6_DECISIONS.md` has the measurements.
**Tried, does not help:** `maximum_bipartite_matching`, `min_weight_full_bipartite_matching` (as slow), the transpose (only delays it).
**Works:** augmenting paths as in `graph/matching.py`; its rank equalled scipy's on 412 matrices (12 Jacobians, 400 random, 280 deficient).

**Task.** Replace the call by our own maximum-matching size on the CSC pattern, in `numerics/` (`graph` lies above `numerics` in the layer list, so
no import from it): iterative (no recursion: patterns of 1e4 columns), a greedy pass first, then augmenting paths by phases (Hopcroft-Karp) or
another method with a proven polynomial bound; state the bound in the docstring. The check stays a precondition of every factorization (ADR 0004
D3.3) and reads **the same pattern scipy's call read**, stored explicit zeros included as they are today (determine it and test it). Error class
and message do not change. Remove `--rank-check` from `scripts/f6_scaling.py` when it has no more use.
**Not in scope:** N = 100's stagnation, the cost of the stability test and of `cubic_pr.evaluate`, any other solver change.

**Acceptance (judged on this alone):**
1. Rank equal to scipy's on at least 1000 random patterns (square, deficient ones, empty rows and columns, explicit zeros, 1 x 1) and on the N = 5
   to 12 column Jacobians; a brute-force or analytic check on small patterns, so scipy is not the only reference; a mutation (greedy pass
   only) is caught.
2. The guard of T04 S5 and T05 A28 still refuses its patterns before SuperLU sees them (`tests/test_t05_factorize_guard.py` unchanged).
3. Time: rank on the N = 10, 20, 40, 70, 100 Jacobians, with its log-log slope; a worst-case-shaped pattern (long augmenting chains, 1e4 columns)
   ends in seconds; a small system (3 x 3, 44 x 44) is not slower than 2 x scipy's, or say by how much.
4. **`scripts/f6_scaling.py` on the code as it is**, N = 10, 20, 40, 70, 100, median of 3: table, both slopes, outcomes; the verdict against 1.3 as
   it falls (a miss stays a miss). x bitwise equal to the diagnostic series where that converged. One core, `LINE07_CORES=1`.
5. Every value unmoved: complete `tests/f4`, `tests/f5`, `tests/f6`, `tests/w3`, `tests/x08`, the surface suites (`tests/test_t07_*.py
   tests/test_t08_w2_*.py tests/test_m07a_surface_chain.py`), `tests/test_f2*.py`, `tests/test_f8_*.py`, `tests/test_msg_*.py`,
   `tests/test_package_imports.py`, `tests/test_f1_builtin_identity.py`, `tests/test_perf2_reconstruct.py`, F0;
   `scripts/msg_catalogue.py check`, `scripts/registry_builtin.py --check`, `scripts/doc_pages.py --check`,
   `scripts/coverage_matrix.py --check`; mypy on touched modules; whole-tree `ruff check .` and `ruff format --check .`. **Name
   every failing test id**, also one you believe is inherited, and show that it fails at your base, and in the same run `tests/test_k03_linear.py tests/test_k04_regularity.py tests/test_m03_linear.py
   tests/test_t04_*.py tests/test_t05_*.py tests/test_t06_*.py tests/test_t08_kinetic_cstr.py tests/test_m02_experiment_body_isolation.py`. A
   moved case is a STOP. The `[parameter|probe|signal]` ids of `tests/test_f8_fr1.py::test_f2_parity_admit_refuses_each_refused_kind` fail at
   this base already (fixed on wp/F6-WO7); no other failure is inherited. No `compiler_sha256` moves (`numerics/` is not in
   `COMPILER_MODULES`).
6. `/home/eajfpeters/Code/OpenFlowsheet/.venv-codehealth/bin/codehealth diff --base 99d867f3 --head HEAD`: no file rises without a logged reason. Quote the summary line.

Items 4 and 5 are long: start both early, in the background, when items 1 to 3 pass; do not poll.

**Report (at most 250 words):** head SHA; items 1-6 with numbers; the table of item 4; test counts and failing ids; DECISIONs.
