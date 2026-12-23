# LINE07-SCALE-A: the re-propagated start of a cascade (E-F6-15, N = 100)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read first:
Pre-1.0 policy, Code health, Before any push, Host runs). Worktree
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/scalea`, branch `wp/SCALE-A`, from dffbc547 (wp/F6-INT). No push. **Never use `git stash`.**
Commit named paths only, trailers `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>` and `Claude-Session:
https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`. Log choices as `DECISION SCALE-A-n` in `docs/F6_DECISIONS.md` (new section at the end). Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`, `OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
OPENBLAS_NUM_THREADS=1`. Temporary files only in `~/.cache/line07/scalea/`. Several agents work at the same time, each in its own
worktree: touch no other worktree.

**Hard budget 120k context.** Read by function or section with `sed -n`/`grep -n`, never a whole large file or log. Commit at
each step. **Wide run:** once, at the final code head, only through `~/.cache/line07/wide.sh <tag> <test dirs and files>`, started
in the background from your worktree: it waits for one of two shared slots, runs two parallel parts plus F0 and prints one line
(details in `~/.cache/line07/<tag>/`). Before it, run only the test files you touch, one process.

**The specification is `docs/design/D08-scale.md`** in the main checkout (`/home/eajfpeters/Code/OpenFlowsheet`; not on this branch): sections 3, 4, and the parts of 5 and 6 named for this work order. Prototypes: `~/.cache/line07/d08scale/` (read, do not change).
Other engineers work on `phase/contract.py`, `phase/flash.py`, `material/model.py`, `phase/stability.py:144` (F6-SATB) and on the split of `run_v2_compiled` (ST-V2b): keep your edits local, put new code in new modules, and list each function you edit in a shared file.

**Why.** E-F6-15 is a recorded miss: iteration slope 1.383 against 1.3, and N = 100 stagnates. The design found the mechanism: the start gives every stage fresh gas, so the liquid thins and vinyl chloride is trapped. One more start pass, with each tear set to the vapour that the first pass computed, converges at N = 100 and 200.

**Task.** WO-A as designed (5.1, 6): after a failure of the kinds the design names, one second start, exactly one extra pass, and a new solve; the outcome says which start was used, in a typed and documented way; the attempt and time budgets as designed. **A run that converges today keeps every bit.**
A run that fails today for another reason must end with the same status and code as before, or the design's stated one; list what changes.

**Acceptance (judged on this alone):**
1. The design's own acceptance numbers for WO-A, each met or missed.
2. E-F6-15 re-measured by `scripts/f6_scaling.py` at N = 10, 20, 40, 70, 100 with the interpreted kernel (one `jobrun` of one core; it may take two hours: start it early, in the background): outcome, iterations, evaluations, and **both slopes against 1.3**. A miss is a miss. The criterion and the case are not touched.
3. Bit identity of converging runs: the coverage matrix, W3's plant, FB-04, HD-a, Q5.A11; PERF-2 counts equal.
4. A list of the registered or tested runs that fail today and get the second start: outcome before and after, no change of a wrong kind (a refusal that a test asserts stays).
5. Replay of a run that used the second start: MATCH.
6. **Narrow tests only, no wide run:** the files you touch and their neighbours, `tests/test_perf2_reconstruct.py tests/test_f1_builtin_identity.py tests/test_package_imports.py tests/test_t05_*.py`, F0. Every script or test through `~/.cache/line07/light.sh`; over 5 minutes
   through `jobrun --cores 1`. CPU time, not wall time. Re-pins once, with cause and proof. Whole-tree ruff check and format, `mypy`. `/home/eajfpeters/Code/OpenFlowsheet/.venv-codehealth/bin/codehealth diff --base dffbc547 --head HEAD`.

**Report (at most 250 words):** head SHA; items 1-6; the table of item 2; DECISIONs; what the ADR or a guide must say.
