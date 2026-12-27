# LINE07-F6-SATB: ruling F6-SAT built (a unit inlet on a phase boundary), D17's parity record, F6-SAT-F2

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read first:
Pre-1.0 policy, Code health, Before any push, Host runs). Worktree
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f6int`, branch `wp/F6-INT`, from dffbc547 (F6-FIX, F6-WO9a and F6-SAT merged). No push. **Never use `git stash`.**
Commit named paths only, trailers `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>` and `Claude-Session:
https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`. Log choices as `DECISION F6-SATB-n` in `docs/F6_DECISIONS.md` (new section at the end). Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`, `OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
OPENBLAS_NUM_THREADS=1`. Temporary files only in `~/.cache/line07/f6satb/`. Several agents work at the same time, each in its own
worktree: touch no other worktree.

**Hard budget 130k context.** Read by function or section with `sed -n`/`grep -n`, never a whole large file or log. Commit at
each step. **Wide run:** once, at the final code head, only through `~/.cache/line07/wide.sh <tag> <test dirs and files>`, started
in the background from your worktree: it waits for one of two shared slots, runs two parallel parts plus F0 and prints one line
(details in `~/.cache/line07/<tag>/`). Before it, run only the test files you touch, one process.

**The specification is `docs/derivations/F6-SAT-rulings.md` on this branch.** Read sections 2, 5, 6, 7, 8 and 9; its prototype `docs/derivations/scripts/f6_sat_probe.py` patches the same functions. One commit per part.

**Task.**
1. **Ruling 1**, items 1 to 4, at the places it names. The contract (`phase/contract.py`) has F6-FIX's S1 in the same function: controllers' rule first, unchanged. `orchestrator/phase_contract.py` is not edited.
2. **F6-SAT-F2, ruled by the orchestrator as section 9 proposes:** the sign check `bounds_and_domain.<unit>.work` takes the tolerance of the unit's own work row. First measure what the ruling asks: which `std.*` units and which registered methods give a work that is zero by the
   method, and the tolerance each work row has (a table). The check still fails a wrong sign above that tolerance, and a value inside it is flagged `near_threshold`. If any row's tolerance would hide a real work (more than 1e-6 of the smallest non-zero work in the registered cases), STOP on this part.
3. **Ruling 2:** `scripts/f6_parity.py` and `parity.json` as section 8 says (`thermal`: `parity: false`, the named blockers; nothing closes). `test_e_f6_20_...` passes again without a weaker assertion.
4. **The records re-taken:** `scripts/f6_equivalence.py --write` (E-F6-5, E-F6-6).
5. **Proposed ADR text** as files edited in place, status *Proposed*: ADR 0064 Amendment 11 (section 7, with F2's sentence where it belongs), the ADR 0065 D17 sentence and Amendment 10's tear sentence (section F6-WO9a of the log). The user accepts them by card; nothing merges before.

**Acceptance (judged on this alone):**
1. SAT.A1 to the last assertion of section 5: each with its number. FP1 joins SAT.A4 once F2 is built: 9 of 9.
2. **E-F6-6 is 4 of 4**; E-F6-5 is 8 `equivalent` + 1 `legacy_refused` of 9; corpus 87, compared 9, pending 78, skipped 0.
3. The mutation controls: SAT.A5 (a real vapour fraction at a pump inlet still FAILED), T03's PHS-05 still refused, a work of the wrong sign FAILED.
4. **What moves is what section 6 registers, nothing else.** A run that converged before keeps its attempts, x and status bitwise; show it on FB-04, HD-a, Q5.A11 (a) to (d), the coverage matrix cases and PERF-2's counts. Any other move is a STOP.
5. The integration itself: the tests of F6-FIX, F6-WO9a and F6-MM pass on this branch.
6. Narrow tests only, no wide run (the orchestrator runs one on the final head): `tests/f5 tests/f6` split into parts through `jobrun` (each part one core, at most 2 at a time), `tests/test_t03*.py tests/test_t05_*.py tests/test_perf2_reconstruct.py tests/test_f8_*.py
   tests/test_msg_*.py tests/test_f1_builtin_identity.py tests/w3 -k "not vcm"`, F0. Short scripts through `~/.cache/line07/light.sh`. Re-pins once, with cause and proof. Whole-tree ruff check and format, `mypy`.
7. `/home/eajfpeters/Code/OpenFlowsheet/.venv-codehealth/bin/codehealth diff --base dffbc547 --head HEAD`. Quote the summary line.

**Report (at most 300 words):** head SHA; items 1-7 with numbers; F2's table in short; pins; failing ids; DECISIONs; what the card must say.
