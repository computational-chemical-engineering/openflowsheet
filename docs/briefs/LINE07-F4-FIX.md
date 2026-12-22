# LINE07-F4-FIX: the F4 review's must-fixes M-1 to M-3, with S-1 (a), S-2 and two registered pairs

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read first:
Pre-1.0 policy, Code health, Before any push, Host runs). Worktree
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f4wo4b`, branch `wp/F4-WO4b`, from 8cceb1bf (the branch's head). No push. **Never use `git stash`.**
Commit named paths only, trailers `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>` and `Claude-Session:
https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`. Log choices as `DECISION F4-FIX-n` in `docs/F4_DECISIONS.md` (new section at the end). Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`, `OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
OPENBLAS_NUM_THREADS=1`. Temporary files only in `~/.cache/line07/f4fix/`. Several agents work at the same time, each in its own
worktree: touch no other worktree.

**Hard budget 120k context.** Read by function or section with `sed -n`/`grep -n`, never a whole large file or log. Commit at
each step. **Wide run:** once, at the final code head, only through `~/.cache/line07/wide.sh <tag> <test dirs and files>`, started
in the background from your worktree: it waits for one of two shared slots, runs two parallel parts plus F0 and prints one line
(details in `~/.cache/line07/<tag>/`). Before it, run only the test files you touch, one process.

**Task.** `docs/reviews/F4-review.md` on this branch is the specification: read "Must fix", "Should fix" S-1 and S-2, ruling 5's and
6's last lines. Its probes are in `~/.cache/line07/f4review/` (read, copy what you need, do not change them). One commit per item:
- **M-1** `tests/f4/test_bnd_boundary.py:165-171`: `h_res` from the native PR face without any shift (`CubicPR.evaluate` h minus the
  ideal-gas mixture h, both native). The wrong NH3 anchor (1.0e4 J/mol) becomes the test's mutation control.
- **M-2** `verify/v2_certificate.py`: the assignment of methods to units is read from the revision (a copy of the document's
  `property_methods` and each connection's `from`, handed over in the evidence as `V2Evidence.specifications` is). A `state_point.<p>` or
  `stream_point.<c>` whose composition's method id is not the revision's fails; a derived point: its stream's producer. No new row, so
  no certificate without overrides moves. `verify/` must not import `phase/` or take the assignment from the solver's model.
- **M-3** `messages/catalogue/notices.yaml:241-242`: the `refused` text as the review words it; codes and args stay.
- **S-2** `_notices` in `application/v2_compiled_run.py` adds each report's `bridges` (`anchor_bridged`).
- **S-1 (a)** `methods/convention.py:155`: on `ELEMENTAL` the shifts are always computed. **Its own commit, revertible alone**: it moves
  `compiler_sha256`, re-pinned once with cause. S-1 (b) and the `absent` class of ruling 5 are NOT in scope.
- **Ruling 6:** the registered pairs `m01` (PR | PR-C1) and `s07` water (IAPWS-95 | CoolProp) as run tests of Q1.A6.

You write no ADR text: the orchestrator does. If a must-fix cannot be done as written, STOP on that item, report the numbers, and finish the
others.

**Acceptance (judged on this alone):**
1. M-1: the test passes on the correct code and fails with the wrong anchor (quote both `h_res`; expected -321.5934 and -1079.17 J/mol).
2. M-2: the review's three planted faults (a), (b), (c), each its own test, are not `VERIFIED`; the failing row names the wrong point or
   stream; both correct runs are unchanged, and a certificate without overrides is byte-equal to 8cceb1bf's (one test or probe, quoted).
3. M-3 and S-2: a test for the bridge notice in a run's output (the review's `p8.py` case); the rendered `refused` text quoted.
4. S-1 (a): the review's `p26.py` case gives -10.164007175308484 K; no registered method's run changes (F0).
5. The two registered pairs `VERIFIED`, jumps quoted (expected 0.2295 K and about -2.8e-11 K).
6. complete `tests/f4`, `tests/f5`, `tests/f6`, `tests/w3`, `tests/x08`, the surface suites (`tests/test_t07_*.py
   tests/test_t08_w2_*.py tests/test_m07a_surface_chain.py`), `tests/test_f2*.py`, `tests/test_msg_*.py`,
   `tests/test_package_imports.py`, `tests/test_f1_builtin_identity.py`, `tests/test_perf2_reconstruct.py`, F0;
   `scripts/msg_catalogue.py check`, `scripts/registry_builtin.py --check`, `scripts/doc_pages.py --check`,
   `scripts/coverage_matrix.py --check`; mypy on touched modules; whole-tree `ruff check .` and `ruff format --check .`. **Name
   every failing test id**, also one you believe is inherited, and show that it fails at your base.
   The catalogue sha is re-pinned once with cause. No other existing case moves (a moved case is a STOP).
7. `/home/eajfpeters/Code/OpenFlowsheet/.venv-codehealth/bin/codehealth diff --base 8cceb1bf --head HEAD`: no file rises without a logged reason. Quote the summary line.

**Report (at most 250 words):** head SHA; items 1-7 with numbers; pins (old -> new, cause); test counts and failing ids; DECISIONs.
