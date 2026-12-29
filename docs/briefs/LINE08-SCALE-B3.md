# LINE08-SCALE-B3: the repairs of the review of the lockstep trials

Build lane, `sonnet-implementer`. Worktree `.claude/worktrees/scaleb`, branch `wp/SCALE-B`, head 9065f0889. Do not spawn sub-agents, do not push. **Budget: 90k tokens planned, 150k hard stop.** Read by `grep` and ranges.

**The specification is `docs/reviews/LINE08-SCALE-B-review.md`** on the branch. Do its findings S1, S2 and S3 and correct the log and the register where its notes N2, N4 and N5 say so. **No line of `src/` changes, comments included**: the pins would move; if a note asks for a change in `src/`, list it in the report and leave it.

1. S1: the test the review proposes, with two phase models whose numbers differ, for the solver's driver and for the verifier's.
2. S2: the test that a skipped job 2 raises nothing.
3. N2: in B1's test every batch size covers all 1540 points of each C, if the test then stays under a minute; else say what it covers.
4. S3 and the notes: `docs/PERF_DECISIONS.md` (new lines under part SCALE-B2, "Corrections after the review"; the old sentences stay, since it is a log) and R-1423 in `docs/decision-register.md` (its sentence corrected, with "corrected 2026-12-27").

**Acceptance.** Each of the three planted faults that passed all 94 tests in the review is planted again in a scratch copy of `src/` (`~/.cache/line07/scaleb3/`) and now fails a named test; without them everything passes. `tests/f5/test_lockstep.py`, `tests/f5/test_vs1_tpd_search.py`, the register's generator check, ruff. Also once in `~/.cache/line07/default-venv`.

**Runs.** `.venv/bin` of the root checkout first on PATH, `PYTHONPATH=src:.:scripts`, OPENBLAS, OMP and MKL threads 1, one process, through `~/.cache/line07/light.sh`. Logs to files, read by `grep` and `tail`.
Commits by named path, trailers `Co-Authored-By: Claude Sonnet 5.6 <noreply@anthropic.com>`, `Claude-Session: https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`. No em dashes.
**Report (at most 150 words):** which test catches which planted fault; what you left; head.
