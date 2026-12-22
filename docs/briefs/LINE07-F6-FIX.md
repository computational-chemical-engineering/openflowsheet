# LINE07-F6-FIX: the must-fixes M1 to M3 of the F6 review, and S1, S3, S4, S5

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read first:
Pre-1.0 policy, Code health, Before any push, Host runs). Worktree
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f6rev`, branch `wp/F6-FIX`, from 8cc0d633 (the branch's head: 4b87cf7c plus the review). No push. **Never use `git stash`.**
Commit named paths only, trailers `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>` and `Claude-Session:
https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`. Log choices as `DECISION F6-FIX-n` in `docs/F6_DECISIONS.md` (new section at the end). Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`, `OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
OPENBLAS_NUM_THREADS=1`. Temporary files only in `~/.cache/line07/f6fix/`. Several agents work at the same time, each in its own
worktree: touch no other worktree.

**Hard budget 130k context.** Read by function or section with `sed -n`/`grep -n`, never a whole large file or log. Commit at
each step. **Wide run:** once, at the final code head, only through `~/.cache/line07/wide.sh <tag> <test dirs and files>`, started
in the background from your worktree: it waits for one of two shared slots, runs two parallel parts plus F0 and prints one line
(details in `~/.cache/line07/<tag>/`). Before it, run only the test files you touch, one process.

**The specification is `docs/reviews/F6-review.md` on this branch**: "Must fix" M1, M2, M3 and "Should fix" S1, S3, S4, S5. The reviewer's probes are in
`~/.cache/line07/f6review/` (read, copy what you need, do not change them). Another engineer works on wp/F6-WO7 from the same base (F6-WO9a:
equivalence harness, tests; no semantics): touch no other worktree. **One commit per item, each revertible alone.**
- **M1** `verify/specification_check.py`, `verify/v2_signal.py`: (i) r/J is taken out only when |r/J| <= 1e-6 K (`KIND_TOLERANCE["temperature"]`; a stated 1e-6
  for a vapour fraction); above it the row fails. (ii) A `{derived}` specification is compared with the verifier's own X of the stream the
  revision names, as the review words it. A passing row keeps its value and tolerance.
- **M2** `verify/v2_controller.py`: under `tracking`, `_check` also fails when |signed_error| exceeds tau_pv.
- **M3** a row `sink.<c>` per parameter sink, by the review's second compile without `sunk`. No run without a parameter sink changes by a byte.
- **S1** `phase/contract.py`: a move of one controller clears the others' `visited`; a repeated **joint** regime ends the search
  (`ACTIVE_SET_CYCLING`). Runs with one loop or none: attempt sequences unchanged. A test on the full route with two interacting loops
  whose rest point the old rule missed (search with the review's simulation, then build it with two `std.pid`); if no such route case is found
  in reasonable time, a contract-level test with the review's three gain matrices, and say so.
- **S3** `units_v2/binding.py`: `port_multiplicity_unsupported(<c>, <port>)` for every port of multiplicity 1, at admission.
- **S4** `application/v2_controllers.py`: every derived probe on a dormant stream is refused `inactive_phase_read`, with or without a controller.
- **S5** `phase/stability.py:262`: a `LinAlgError` becomes the point's typed refusal. Reproduce it first from FINDING F6-WO7e-F1's case; if it does not
  reproduce, guard the call and test it with a planted error.
**Not in scope (0.8, stated limits):** S2, Q-F6-WO7b-E, the beta = 1 start, a verifier of the flattening, templates in bundles.
If a must-fix cannot be done as the review words it, STOP on that item, report the numbers, finish the others.

**Acceptance (judged on this alone):**
1. M1: the swapped-stream fault (T(S6) 443.15 K for 515.15 K) is not `VERIFIED`; the k = 1e-7 case and the k = 1e-4 case with the scaled row are not
   `VERIFIED`; k = 1e-4 without a fault stays `VERIFIED`. The same swap for a `vapor_fraction` specification and for a routed drum outlet.
2. M2: the shifted setpoint row, alone and inside a template on a heat connection, is not `VERIFIED`; a saturated run and Q5.A11 (a) to (d)
   unchanged.
3. M3: the halved sink is not `VERIFIED`, the failing row names the connection; every existing run with a parameter sink stays as it was
   but for the new row; one sink inside a template.
4. S1, S3, S4, S5: one test each with the code; the numbers of the two-loop case.
5. **No existing run changes status or x.** Certificates of runs without signals, controllers or derived specifications are byte-equal to
   4b87cf7c's (one quoted); a digest that moves is re-pinned once with cause and proof. A moved case is a STOP.
6. complete `tests/f4`, `tests/f5`, `tests/f6`, `tests/w3`, `tests/x08`, the surface suites (`tests/test_t07_*.py
   tests/test_t08_w2_*.py tests/test_m07a_surface_chain.py`), `tests/test_f2*.py`, `tests/test_f8_*.py`, `tests/test_msg_*.py`,
   `tests/test_package_imports.py`, `tests/test_f1_builtin_identity.py`, `tests/test_perf2_reconstruct.py`, F0;
   `scripts/msg_catalogue.py check`, `scripts/registry_builtin.py --check`, `scripts/doc_pages.py --check`,
   `scripts/coverage_matrix.py --check`; mypy on touched modules; whole-tree `ruff check .` and `ruff format --check .`. **Name
   every failing test id**, also one you believe is inherited, and show that it fails at your base, with `tests/test_t03*.py tests/test_t05_*.py tests/test_t06_*.py`.
7. `/home/eajfpeters/Code/OpenFlowsheet/.venv-codehealth/bin/codehealth diff --base 4b87cf7c --head HEAD`: no file rises without a logged reason. Quote the summary line.

**Report (at most 300 words):** head SHA; items 1-7 with numbers; pins (old -> new, cause); test counts and failing ids; DECISIONs; any ADR
sentence of the review that no longer matches what you built.
