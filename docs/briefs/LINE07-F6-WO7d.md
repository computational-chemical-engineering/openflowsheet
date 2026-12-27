# LINE07-F6-WO7d: `heat_ports`, `heat_curve` and the `heat_direction` check (ADR 0065 D11, Q5.A12)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read first:
Pre-1.0 policy, Code health, Before any push, Host runs). Worktree
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f6wo7`, branch `wp/F6-WO7`, from f5a20438 (the branch's head). No push. **Never use `git stash`.**
Commit named paths only, trailers `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>` and `Claude-Session:
https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`. Log choices as `DECISION F6-WO7d-n` in `docs/F6_DECISIONS.md` (new section at the end). Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`, `OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
OPENBLAS_NUM_THREADS=1`. Temporary files only in `~/.cache/line07/f6wo7d/`. Several agents work at the same time, each in its own
worktree: touch no other worktree.

**Hard budget 110k context.** Read by function or section with `sed -n`/`grep -n`, never a whole large file or log. Commit at
each step. **Wide run:** once, at the final code head, only through `~/.cache/line07/wide.sh <tag> <test dirs and files>`, started
in the background from your worktree: it waits for one of two shared slots, runs two parallel parts plus F0 and prints one line
(details in `~/.cache/line07/<tag>/`). Before it, run only the test files you touch, one process.

**Authority:** ADR 0065 D11 (`docs/adr/0065-F6-unit-model-framework.md`, "### D11"), E-F6-18; Q5.R10 and Q5.A12 (a) to (f)
(`docs/roadmap/foundation-rulings.md`, grep `Q5.A12`), closed forms and tolerance as written there (3.4e-6 K, words exact); S1.7's last clause
(`docs/derivations/scripts/l07_spec1_reference.json` on this branch: CR-1 value -130 K, pass, not flagged). Nothing there is open.

**Facts established** (section F6-WO7c of `docs/F6_DECISIONS.md`): the verifier has the connections as written in `V2Evidence.energies` and reads
heat inputs by `verify/v2_energy.py` without importing the compiler; `_Verifier.heats` gives them per unit. `heat_ports` is `[]` and `heat_curve`
`None` in `std/__init__.py:135-136`: filling a manifest member may move `builtin-sha256` and the registry digest: that re-pin, once, with cause, is
expected here. HD-a and CR-1 fixtures are in `tests/f6/test_energy_connections.py`.

**Task.** (i) `heat_ports` for the `std.*` units that exchange heat with a process side (interval inlet to outlet), admission of the member's shape.
(ii) The verifier's judged check `heat_direction`, its direction from the sign of Q read by `verify/v2_energy.py`, words `pass`, `fail`,
`not_applicable(no_heat_flow)`, `not_applicable(zero_flow)`, `near_threshold` as D11 and Q5.A12 define them; the T values from the verifier's own
points. It is a check row, never a residual. (iii) `heat_curve` as the post-solve projection D11 describes, never in identity. (iv) gates.

**Not in scope:** the verifier's reading of probes (F6-WO7e, running in its own worktree f6wo7e in parallel: do not touch how signals are read).

**Acceptance (judged on this alone):**
1. Q5.A12 (a) to (f), each its own test with value and word; the mutation "sign of Q ignored" passes (f) and is caught.
2. CR-1: `heat_direction` value -130 K within 3.4e-6 K, `pass`, not flagged; a failed `heat_direction` makes the run not `VERIFIED`.
3. `heat_curve`: T and cumulative Q at `points` points on HD-a (linear) and CR-1 (with the latent plateau) against closed forms; no identity moves
   with it.
4. An energy connection to a unit without `heat_ports` for that port, and `work-v1`: no `heat_direction` row (say which word or absence D11 gives).
5. complete `tests/f4`, `tests/f5`, `tests/f6`, `tests/w3`, `tests/x08`, the surface suites (`tests/test_t07_*.py
   tests/test_t08_w2_*.py tests/test_m07a_surface_chain.py`), `tests/test_f2*.py`, `tests/test_f8_*.py`, `tests/test_msg_*.py`,
   `tests/test_package_imports.py`, `tests/test_f1_builtin_identity.py`, `tests/test_perf2_reconstruct.py`, F0;
   `scripts/msg_catalogue.py check`, `scripts/registry_builtin.py --check`, `scripts/doc_pages.py --check`,
   `scripts/coverage_matrix.py --check`; mypy on touched modules; whole-tree `ruff check .` and `ruff format --check .`. **Name
   every failing test id**, also one you believe is inherited, and show that it fails at your base.
   Every re-pin with cause and the proof that only digests moved. No other case moves (a moved case is a STOP).
6. `/home/eajfpeters/Code/OpenFlowsheet/.venv-codehealth/bin/codehealth diff --base f5a20438 --head HEAD`: no file rises without a logged reason. Quote the summary line.

**Report (at most 250 words):** head SHA; items 1-6 with numbers; pins (old -> new, cause); test counts and failing ids; DECISIONs.
