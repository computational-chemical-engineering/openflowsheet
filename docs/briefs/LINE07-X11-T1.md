# LINE07-X11-T1: the X11 wall-clock budget on the reference host, a scaling guard on every leg (L07-SPEC1 §5)

Build lane, `sonnet-implementer`. **Do not spawn sub-agents yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read first:
Pre-1.0 policy, Code health, Before any push, Host runs). Worktree
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x11t1`, branch `wp/X11-T1`, from main 9cd080e8. No push. **Never use `git stash`.**
Commit named paths only, trailers `Co-Authored-By: Claude Sonnet 5.6 (your own model's name if it differs) <noreply@anthropic.com>` and `Claude-Session:
https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`. Log choices as `DECISION X11-T1-n` in `docs/X11_DECISIONS.md` if it exists, else in the commit message. Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`, `OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
OPENBLAS_NUM_THREADS=1`. Temporary files only in `~/.cache/line07/x11t1/`. Several agents work at the same time, each in its own
worktree: touch no other worktree.

**Hard budget 70k context.** Read by function or section with `sed -n`/`grep -n`, never a whole large file or log. Commit at
each step. **Wide run:** once, at the final code head, only through `~/.cache/line07/wide.sh <tag> <test dirs and files>`, started
in the background from your worktree: it waits for one of two shared slots, runs two parallel parts plus F0 and prints one line
(details in `~/.cache/line07/<tag>/`). Before it, run only the test files you touch, one process.

**Task.** The specification is `docs/derivations/L07-SPEC1-rulings.md` §5 (:425-491): rulings X11-R1 to R3, assertions X11.1 to
X11.5, the exact registration text in §5.5. Files: `tests/x11/test_x11_fit.py` (:39-41, :440-449) and
`docs/derivations/X11-registration.md` (:115, :430). `src/` is not touched.

**Acceptance (judged on this alone):**
1. X11.1, X11.2 (with its O(N^2) mutation shown to fail, not committed as a slow test), X11.3 and X11.5 as written.
2. X11.4's first half: on this host (TR09) `tests/x11` passes with the budget asserted, not skipped (quote the time, the two
   times of the guard and the ratio). Then show the skip and its exact reason with `machine_class` patched. The CI half waits for
   the branch's CI run: say so.
3. `tests/x11` complete, 0 failed; whole-tree `ruff check .` and `ruff format --check .`; `scripts/doc_pages.py --check`. No wide run
   is needed (`src/` unchanged). Name every failing id.

**Report (at most 150 words):** head SHA; items 1-3 with numbers.
