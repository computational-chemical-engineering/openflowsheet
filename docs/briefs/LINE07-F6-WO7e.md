# LINE07-F6-WO7e: the verifier's own reading of a probe (FINDING F6-WO7c-F1)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read first:
Pre-1.0 policy, Code health, Before any push, Host runs). Worktree
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f6wo7e`, branch `wp/F6-WO7e`, from f5a20438 (wp/F6-WO7's head). No push. **Never use `git stash`.**
Commit named paths only, trailers `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>` and `Claude-Session:
https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`. Log choices as `DECISION F6-WO7e-n` in `docs/F6_DECISIONS.md` (new section at the end). Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`, `OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
OPENBLAS_NUM_THREADS=1`. Temporary files only in `~/.cache/line07/f6wo7e/`. Several agents work at the same time, each in its own
worktree: touch no other worktree.

**Hard budget 90k context.** Read by function or section with `sed -n`/`grep -n`, never a whole large file or log. Commit at
each step. **Wide run:** once, at the final code head, only through `~/.cache/line07/wide.sh <tag> <test dirs and files>`, started
in the background from your worktree: it waits for one of two shared slots, runs two parallel parts plus F0 and prints one line
(details in `~/.cache/line07/<tag>/`). Before it, run only the test files you touch, one process.

**The defect.** With a negated `<c>#probe` row planted in the compiler, E-103 of case PR-1 leaves at 280 K instead of 320 K and the certificate is
`VERIFIED`: the verifier's fresh compile carries the same fault, and it has no reading of its own of any probe target (since F6-WO7s). Section
F6-WO7c, FINDING F6-WO7c-F1, in `docs/F6_DECISIONS.md`. A wrong signal is a wrong answer certified as right, so this closes before F6 merges.

**Task.** The verifier reads each signal connection as the revision writes it and compares the signal's value `x[<c>~s]` with its own evaluation of
the probed quantity, for every admitted target form (`{variable}`, `{derived}`, `{signal}`, `{energy}`; ADR 0065 D10), at its own points. Follow the
precedents: `verify/v2_energy.py` (connections as written), `verify/specification_check.py` (forms, tolerance per kind, refusal words),
`verify/v2_controller.py`. `verify/` imports nothing of `phase/`, `units_v2/signals.py` or the compiler for it. Use an existing check family and
tolerance rule where ADR 0065 or ADR 0062 names one; if none does, add a row `signal.<c>` with the target kind's certificate tolerance, log the
DECISION, and give the ADR sentence it needs (you do not edit the ADR). A certificate of a run without signals does not change by a byte.

**Not in scope:** `heat_direction` and `heat_ports` (F6-WO7d, running in worktree f6wo7 in parallel); FINDING F6-WO7s-F2 (a dormant probe without a
controller) keeps its present outcome: your check must not turn it into a pass.

**Acceptance (judged on this alone):**
1. The planted negated probe row: not `VERIFIED`, the failing row names the connection. The same for one planted fault per target form (a wrong
   variable, a derived quantity of another stream, a sign or a unit factor).
2. Every existing run with signals (F6-WO7s, `std.pid`, PR-1) keeps its outcome; its certificate gains only the new rows.
3. A run without signals: certificate byte-equal to f5a20438's (one test or probe, quoted).
4. complete `tests/f4`, `tests/f5`, `tests/f6`, `tests/w3`, `tests/x08`, the surface suites (`tests/test_t07_*.py
   tests/test_t08_w2_*.py tests/test_m07a_surface_chain.py`), `tests/test_f2*.py`, `tests/test_f8_*.py`, `tests/test_msg_*.py`,
   `tests/test_package_imports.py`, `tests/test_f1_builtin_identity.py`, `tests/test_perf2_reconstruct.py`, F0;
   `scripts/msg_catalogue.py check`, `scripts/registry_builtin.py --check`, `scripts/doc_pages.py --check`,
   `scripts/coverage_matrix.py --check`; mypy on touched modules; whole-tree `ruff check .` and `ruff format --check .`. **Name
   every failing test id**, also one you believe is inherited, and show that it fails at your base.
   No case without signals moves (a moved case is a STOP); a digest that moves is re-pinned with cause and proof.
5. `/home/eajfpeters/Code/OpenFlowsheet/.venv-codehealth/bin/codehealth diff --base f5a20438 --head HEAD`: no file rises without a logged reason. Quote the summary line.

**Report (at most 200 words):** head SHA; items 1-5 with numbers; pins; test counts and failing ids; DECISIONs; the ADR sentence owed.
