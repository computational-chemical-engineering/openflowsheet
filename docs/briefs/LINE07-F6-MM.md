# LINE07-F6-MM: templates merged into the F6 branch, tested together with energy connections and probes

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read first:
Pre-1.0 policy, Code health, Before any push, Host runs). Worktree
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f6wo7`, branch `wp/F6-WO7`, from f4cd81de (the branch's head). No push. **Never use `git stash`.**
Commit named paths only, trailers `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>` and `Claude-Session:
https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`. Log choices as `DECISION F6-MM-n` in `docs/F6_DECISIONS.md` (new section at the end). Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`, `OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
OPENBLAS_NUM_THREADS=1`. Temporary files only in `~/.cache/line07/f6mm/`. Several agents work at the same time, each in its own
worktree: touch no other worktree.

**Hard budget 110k context.** Read by function or section with `sed -n`/`grep -n`, never a whole large file or log. Commit at
each step. **Wide run:** once, at the final code head, only through `~/.cache/line07/wide.sh <tag> <test dirs and files>`, started
in the background from your worktree: it waits for one of two shared slots, runs two parallel parts plus F0 and prints one line
(details in `~/.cache/line07/<tag>/`). Before it, run only the test files you touch, one process.

**Facts established.** wp/F6-WO7 holds F6-WO7b, -7c (energy connections), -7d (`heat_direction`), -7e (the verifier reads probes), -3b. wp/F6-WO8 at
99d867f3 holds F6-WO8 (templates, `units_v2/templates.py`) and F6-WO8b (scaling script). Both start from b8b45106. Another engineer is working on
wp/F6-WO8 after 99d867f3 (`numerics/linear.py`, F6-WO8c): merge **exactly 99d867f3**, not the branch name. `git merge-tree` finds conflicts in
`units_v2/compile.py`, `tests/f6/test_binding.py`, `tests/f6/test_structure_v2.py`, `tests/test_f8_fr1.py`, `tests/test_perf2_reconstruct.py`, two
`message_entry` fixtures (catalogue sha) and `docs/F6_DECISIONS.md` (keep both sections). The sections F6-WO7c to -7e and F6-WO8 of
`docs/F6_DECISIONS.md` say what each side meant. The model for a re-pin with two causes is section "F5-MM" of `docs/F5_DECISIONS.md` in
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f5w3`.

**Task.** (i) `git merge --no-ff 99d867f3` (merge commit, both meanings kept). (ii) Re-pin `compiler_sha256` and what follows from it once, with both
causes; prove that with the old digest forced the old pins pass. (iii) **What neither side could test:** a template that holds an energy connection,
a probe on it, and a heat specification `{energy: c}`; an outer energy connection onto a template's exposed `duty` or `work` port. The verifier's
`energies`, `signals` and `heat_ports` readings must see the flattened document (ids `<outer>/<inner>`), and `VariableId` of an energy or signal
connection must take an owner path as material connections do (F6-WO8-1). A defect found here is fixed in this WO when it is plain wiring;
anything that needs a semantic choice is a STOP on that item.

**Acceptance (judged on this alone):**
1. HD-a and PR-1 (`tests/f6/test_energy_connections.py`) wrapped in a template, one with the energy connection inside and one with it outside onto
   exposed ports: VERIFIED, x bitwise equal to the flat twins, `heat_direction` and `signal` rows present with the prefixed ids and the same values.
2. The planted faults of F6-WO7c (by-port reading) and F6-WO7e (negated probe) inside a template: not `VERIFIED`, the failing row names the
   prefixed connection. A controller (`std.pid`, one Q5.A11 case) inside a template: same regime sequence and x as flat.
3. The pin table (old both sides -> new, cause) and the forced-digest proof. x and counts equal: `counts_equal` on F1, F4, F5D.
4. complete `tests/f4`, `tests/f5`, `tests/f6`, `tests/w3`, `tests/x08`, the surface suites (`tests/test_t07_*.py
   tests/test_t08_w2_*.py tests/test_m07a_surface_chain.py`), `tests/test_f2*.py`, `tests/test_f8_*.py`, `tests/test_msg_*.py`,
   `tests/test_package_imports.py`, `tests/test_f1_builtin_identity.py`, `tests/test_perf2_reconstruct.py`, F0;
   `scripts/msg_catalogue.py check`, `scripts/registry_builtin.py --check`, `scripts/doc_pages.py --check`,
   `scripts/coverage_matrix.py --check`; mypy on touched modules; whole-tree `ruff check .` and `ruff format --check .`. **Name
   every failing test id**, also one you believe is inherited, and show that it fails at your base, with `tests/test_t05_factorize_guard.py`. No failure is inherited: the three `tests/test_f8_fr1.py` ids are fixed on this branch.
   No other case moves (a moved case is a STOP).
5. `/home/eajfpeters/Code/OpenFlowsheet/.venv-codehealth/bin/codehealth diff --base f4cd81de --head HEAD`: no file rises without a logged reason. Quote the summary line.

**Report (at most 250 words):** head SHA; items 1-5 with numbers; how each conflict was resolved; pins; test counts and failing ids; DECISIONs.
