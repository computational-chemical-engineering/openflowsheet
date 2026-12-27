# LINE07-F6-WO3b: `expression_kind_mismatch` (L07-SPEC1 §6, EX.1 to EX.5)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read first:
Pre-1.0 policy, Code health, Before any push, Host runs). Worktree
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f6wo3b`, branch `wp/F6-WO3b`, from b8b45106 (wp/F6-WO7's head). No push. **Never use `git stash`.**
Commit named paths only, trailers `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>` and `Claude-Session:
https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`. Log choices as `DECISION F6-WO3b-n` in `docs/F6_DECISIONS.md` (new section at the end). Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`, `OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
OPENBLAS_NUM_THREADS=1`. Temporary files only in `~/.cache/line07/f6wo3b/`. Several agents work at the same time, each in its own
worktree: touch no other worktree.

**Hard budget 80k context.** Read by function or section with `sed -n`/`grep -n`, never a whole large file or log. Commit at
each step. **Wide run:** once, at the final code head, only through `~/.cache/line07/wide.sh <tag> <test dirs and files>`, started
in the background from your worktree: it waits for one of two shared slots, runs two parallel parts plus F0 and prints one line
(details in `~/.cache/line07/<tag>/`). Before it, run only the test files you touch, one process.

**Task.** Refuse in an expression document exactly ADR 0001 D1.3's two undefined temperature operations. The specification is
`/home/eajfpeters/Code/OpenFlowsheet/docs/derivations/L07-SPEC1-rulings.md` §6 (:493-558), EX-R1 to EX-R4 and assertions EX.1 to
EX.5, accepted by the user (card `ofs-line07-spec1` A; the ADR text is on main 2430ff47, not on this branch: do not copy it).
Places: `src/openflowsheet/expressions/dimensions.py` (`_combined`, `neg`), the message catalogue, `tests/f6/test_expressions.py`.

**Acceptance (judged on this alone):**
1. EX.1 to EX.5, each its own test with the exact code, pointer and kinds. `neg(temperature)` has no kind.
2. EX.3: the `document_sha256` values and the value and Jacobian checks of the existing fixtures are unchanged.
3. A mutation control: `expression_dimension_mismatch` cases still give their own code, and the refusal removed fails EX.1.
4. complete `tests/f4`, `tests/f5`, `tests/f6`, `tests/w3`, `tests/x08`, the surface suites (`tests/test_t07_*.py
   tests/test_t08_w2_*.py tests/test_m07a_surface_chain.py`), `tests/test_f2*.py`, `tests/test_msg_*.py`,
   `tests/test_package_imports.py`, `tests/test_f1_builtin_identity.py`, `tests/test_perf2_reconstruct.py`, F0;
   `scripts/msg_catalogue.py check`, `scripts/registry_builtin.py --check`, `scripts/doc_pages.py --check`,
   `scripts/coverage_matrix.py --check`; mypy on touched modules; whole-tree `ruff check .` and `ruff format --check .`. **Name
   every failing test id**, also one you believe is inherited, and show that it fails at your base.
   The catalogue gains one code; its sha is re-pinned once with cause. No existing case moves (a moved case is a STOP).
5. `/home/eajfpeters/Code/OpenFlowsheet/.venv-codehealth/bin/codehealth diff --base b8b45106 --head HEAD`: no file rises. Quote the summary line.

**Report (at most 200 words):** head SHA; items 1-5; pins; test counts and failing ids; DECISIONs.
