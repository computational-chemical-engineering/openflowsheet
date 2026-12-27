# LINE07-F5-FIX: the F5 review's must-fixes M-1 to M-3

Build lane, `opus-engineer` (certificate and phase logic). **Do not spawn sub-agents yourself.** Rules:
`/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read first: Pre-1.0 policy, Code health, Before any push,
Host runs). Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f5w3`, branch `wp/F5-W3`, continue from its
head (ADR 0064 Amendment 10 proposed, on the review 4d8b4c22). No push. **Never use `git stash`.** Commit named paths
only, trailers `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>` and `Claude-Session:
https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`. Log choices as `DECISION F5-FIX-n` in `docs/F5_DECISIONS.md`
(section "F5-FIX"). Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`,
`OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`. Temporary files only in `~/.cache/line07/f5fix/`.

**Hard budget 110k context.** Read `docs/reviews/F5-review.md` in full (150 lines): it gives each defect's place, fix,
numbers and test; the reviewer's probes are in `~/.cache/line07/f5review/`. Read code by function, no log whole. One
commit per must-fix. Wide run once at the end, at the final code head: `~/.cache/line07/chk_shard.sh <tag> 2 <dirs and
test files>` (2 parallel parts plus F0; it reads the current directory) through `.claude/skills/line07/run.sh` with
`LINE07_CORES=3`, **not more** (shared host until 12-24).

**Task.** M-1, M-2, M-3 as the review states them, and its note on NaN trials (`_least_trial`: a NaN trial is skipped, it
hides none). M-3's rule is written separately in `phase/exclusion.py` and `verify/confined_exclusive.py`: neither imports
the other. **Not here:** S-1, S-2, S-3 and the other notes (X21's; ADR 0064 Amendment 10-3), the manifest (Sonnet,
after your head is judged).

**Acceptance (judged on this alone):**
1. M-1: {FLUID 0.4, FLUID.2 0.3, FLUID(water) 0.3} at pure water, 380 K, 1e5 Pa fails `equilibrium` with the worst value
   (0.249 in ln f; quote it); three FLUID slots with one off its root fail too; the two-slot values are unchanged.
2. M-2: the review's two `pass` rows (declared `local`; default `local`) fail at tm -0.5877866649021191; the default
   job list gains `pure_phase[water]`.
3. M-3: on the sorbent face, {FLUID} at (0.6, 0.4, 0), 400 K is refused by the solver and failed by the verifier;
   {FLUID(water)} at pure water, 380 K passes both. `methods/isotherm.py`'s own registered cases are unchanged.
4. Each test fails with its fix removed (say how you showed it).
5. F0 (`python scripts/corpus_identity.py --check`) PASS, no existing case moved (a moved case is a STOP); complete
   `tests/f5`, `tests/f6`, `tests/w3`, `tests/x08`, the surface suites (`tests/test_t07_*.py tests/test_t08_w2_*.py
   tests/test_m07a_surface_chain.py`), `tests/test_msg_*.py`, `tests/test_package_imports.py`,
   `tests/test_f1_builtin_identity.py`, `tests/test_perf2_reconstruct.py` and the adsorbed-phase tests
   (`grep -rl isotherm tests`); `scripts/msg_catalogue.py check`, `scripts/registry_builtin.py --check`,
   `scripts/doc_pages.py --check`, `scripts/coverage_matrix.py --check`; mypy on touched modules; whole-tree `ruff check .`
   and `ruff format --check .`. **Name every failing test id**, also one you believe is inherited. `compiler_sha256`
   re-pinned once, with cause.
6. Codehealth `/home/eajfpeters/Code/OpenFlowsheet/.venv-codehealth/bin/codehealth diff --base 4d8b4c22 --head HEAD`: no
   file rises without a logged reason. Quote the summary line.

**Report (at most 250 words):** head SHA; items 1-6 with numbers; pins; test counts and failing ids; DECISIONs.
