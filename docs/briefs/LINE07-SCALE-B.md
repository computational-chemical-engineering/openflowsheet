# LINE07-SCALE-B: the trial jobs of a stability test in lockstep

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read first:
Pre-1.0 policy, Code health, Before any push, Host runs). Worktree
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/scaleb`, branch `wp/SCALE-B`, from dffbc547 (wp/F6-INT). No push. **Never use `git stash`.**
Commit named paths only, trailers `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>` and `Claude-Session:
https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`. Log choices as `DECISION SCALE-B-n` in `docs/PERF_DECISIONS.md` (new section at the end). Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`, `OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
OPENBLAS_NUM_THREADS=1`. Temporary files only in `~/.cache/line07/scaleb/`. Several agents work at the same time, each in its own
worktree: touch no other worktree.

**Hard budget 120k context.** Read by function or section with `sed -n`/`grep -n`, never a whole large file or log. Commit at
each step. **Wide run:** once, at the final code head, only through `~/.cache/line07/wide.sh <tag> <test dirs and files>`, started
in the background from your worktree: it waits for one of two shared slots, runs two parallel parts plus F0 and prints one line
(details in `~/.cache/line07/<tag>/`). Before it, run only the test files you touch, one process.

**The specification is `docs/design/D08-scale.md`** in the main checkout (`/home/eajfpeters/Code/OpenFlowsheet`; not on this branch): sections 3, 4, and the parts of 5 and 6 named for this work order. Prototypes: `~/.cache/line07/d08scale/` (read, do not change).
Other engineers work on `phase/contract.py`, `phase/flash.py`, `material/model.py`, `phase/stability.py:144` (F6-SATB) and on the split of `run_v2_compiled` (ST-V2b): keep your edits local, put new code in new modules, and list each function you edit in a shared file.

**Why.** 84 to 90 % of a column's run is the tangent-plane test, one property point at a time. The prototype evaluates the trials of one test together: a run of 73 s takes 24 s, and x, all 203 trial reports and the certificate are bitwise equal on the column and on the VCM plant (PR calls 6927 to 3181).

**Task.** WO-B as designed (5.2, 6): one arithmetic, two drivers; a method that does not declare batch independence is driven job by job in today's order. The verifier's own search (`verify/tpd_search.py`) is not touched unless the design says how it stays independent.

**Acceptance (judged on this alone):**
1. The design's own acceptance numbers for WO-B, each met or missed.
2. Bitwise: x, trial reports, certificate checks on the column (N = 10), VCM, the VLLE decanter, FB-04, and every coverage-matrix case; only `compiler_sha256` and what derives from it move, with the forced-digest proof.
3. Batch equals single bitwise for each vectorized method that declares it, on random points inside and at the edge of its domain, batches 1 to 64; a refusal inside a batch refuses that job only, in today's order and with today's message.
4. CPU time before and after for the column N = 10, VCM and one small case (the small case not slower by more than 5 %), median of 3.
5. The declaration is tested per method: one that would lie is caught by a test.
6. **Narrow tests only, no wide run:** the files you touch and their neighbours, `tests/test_perf2_reconstruct.py tests/test_f1_builtin_identity.py tests/test_package_imports.py tests/test_t05_*.py`, F0. Every script or test through `~/.cache/line07/light.sh`; over 5 minutes
   through `jobrun --cores 1`. CPU time, not wall time. Re-pins once, with cause and proof. Whole-tree ruff check and format, `mypy`. `/home/eajfpeters/Code/OpenFlowsheet/.venv-codehealth/bin/codehealth diff --base dffbc547 --head HEAD`.

**Report (at most 250 words):** head SHA; items 1-6; the timing table; pins; DECISIONs; what is host-dependent.
