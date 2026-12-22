# LINE07-F6-WO7c: the energy connection, compiled (L07-SPEC1 S1, ADR 0065 D10)

Build lane, `opus-engineer` (residual structure and identity; the F6 reviewer reads it). **Do not spawn sub-agents yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read first:
Pre-1.0 policy, Code health, Before any push, Host runs). Worktree
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f6wo7`, branch `wp/F6-WO7`, from 064bb3bd (the branch's head). No push. **Never use `git stash`.**
Commit named paths only, trailers `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>` and `Claude-Session:
https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`. Log choices as `DECISION F6-WO7c-n` in `docs/F6_DECISIONS.md` (new section at the end). Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`, `OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
OPENBLAS_NUM_THREADS=1`. Temporary files only in `~/.cache/line07/f6wo7c/`. Several agents work at the same time, each in its own
worktree: touch no other worktree.

**Hard budget 150k context.** Read by function or section with `sed -n`/`grep -n`, never a whole large file or log. Commit at
each step. **Wide run:** once, at the final code head, only through `~/.cache/line07/wide.sh <tag> <test dirs and files>`, started
in the background from your worktree: it waits for one of two shared slots, runs two parallel parts plus F0 and prints one line
(details in `~/.cache/line07/<tag>/`). Before it, run only the test files you touch, one process.

**Authority, accepted by the user (card `ofs-line07-spec1` A):** `/home/eajfpeters/Code/OpenFlowsheet/docs/derivations/L07-SPEC1-rulings.md`
§1 (:35-240): the ruling S1-R1 to R6 (:79-100), what it changes (:122-140), registered states and tolerances (:142-190), assertions
S1.1 to S1.12 (:172-222, on which this work order is judged). Values: `/home/eajfpeters/Code/OpenFlowsheet/docs/derivations/scripts/l07_spec1_reference.json`.
The amended ADR text is on main (2430ff47), not on this branch: read it there, do not copy it; copy the reference JSON to the same path
on this branch in a commit of its own. The sign question is closed: do not reopen it.

**Facts established.**
- Today: refused `construct_unavailable(energy:<c>, F6-WO7)` at `units_v2/binding.py:344` (specification target), `:392` (connection),
  `:421` (probe). The direction rule: `revision_v2/validate.py` (`port`, about :410).
- Left by F6-WO7s (`docs/F6_DECISIONS.md:4466-4469`): shared `~Q`/`~W`, `{energy: c}` targets, the heater's D16 duty on a connected
  port, the `check_specification` split. Signals, probes and specification sinks exist.
- `heat_ports` is empty in `std/__init__.py:135`. The `heat_direction` check, `heat_curve` and Q5.A12 are the NEXT work order (F6-WO7d).

**Task.** Checkpoints, one commit each: (i) sigma as one function, validation waiver (S1.1, S1.2); (ii) the compile path and Jacobian
structure (S1.3, S1.4), re-pin; (iii) solves HD-a, HD-a-rev, CR-1 (S1.5 to S1.7) with the verifier reading `~Q` through its own
statement of sigma (S1.12 names compile, starts and reports; `verify/` must not import the compiler's); (iv) targets and probes (S1.8 to
S1.10); (v) gates. At the budget: commit, write where you stopped, end.

**Acceptance (judged on this alone):**
1. S1.1 to S1.12, each its own test or tests named after it, tolerances as registered, with every mutation control the assertion names.
   S1.7's `heat_direction` clause waits for F6-WO7d.
2. The verifier: a certificate with the by-port reading planted in the solver (receiver 280 K) is not `VERIFIED`. This is the silent
   error HD-a is registered for.
3. No `construct_unavailable(energy:...)` remains on the compiled route; the tests that pinned it move, each named.
4. Replay of HD-a: `MATCH`. A dormant side of an energy connection: say what happens (typed refusal, or a solve), with a test.
5. complete `tests/f4`, `tests/f5`, `tests/f6`, `tests/w3`, `tests/x08`, the surface suites (`tests/test_t07_*.py
   tests/test_t08_w2_*.py tests/test_m07a_surface_chain.py`), `tests/test_f2*.py`, `tests/test_msg_*.py`,
   `tests/test_package_imports.py`, `tests/test_f1_builtin_identity.py`, `tests/test_perf2_reconstruct.py`, F0;
   `scripts/msg_catalogue.py check`, `scripts/registry_builtin.py --check`, `scripts/doc_pages.py --check`,
   `scripts/coverage_matrix.py --check`; mypy on touched modules; whole-tree `ruff check .` and `ruff format --check .`. **Name
   every failing test id**, also one you believe is inherited, and show that it fails at your base.
   `compiler_sha256` and the v2 `model_version`s it feeds are re-pinned with cause; no `builtin-sha256` moves. No other case moves (a
   moved case is a STOP).
6. `/home/eajfpeters/Code/OpenFlowsheet/.venv-codehealth/bin/codehealth diff --base 064bb3bd --head HEAD`: no file rises without a logged reason. Quote the summary line.

**Report (at most 300 words):** head SHA; items 1-6 with numbers; pins (old -> new, cause); test counts and failing ids; DECISIONs; what
F6-WO7d starts from.
