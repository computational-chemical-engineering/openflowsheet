# LINE07-F6-WO9a: F6's last builds: GAP-3 (TH-R1's tear), E-F6-1, E-F6-19, the preview refusals

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read first:
Pre-1.0 policy, Code health, Before any push, Host runs). Worktree
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f6wo7`, branch `wp/F6-WO7`, from 4b87cf7c (the branch's head). No push. **Never use `git stash`.**
Commit named paths only, trailers `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>` and `Claude-Session:
https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`. Log choices as `DECISION F6-WO9a-n` in `docs/F6_DECISIONS.md` (new section at the end). Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`, `OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
OPENBLAS_NUM_THREADS=1`. Temporary files only in `~/.cache/line07/f6wo9a/`. Several agents work at the same time, each in its own
worktree: touch no other worktree.

**Hard budget 110k context.** Read by function or section with `sed -n`/`grep -n`, never a whole large file or log. Commit at
each step. **Wide run:** once, at the final code head, only through `~/.cache/line07/wide.sh <tag> <test dirs and files>`, started
in the background from your worktree: it waits for one of two shared slots, runs two parallel parts plus F0 and prints one line
(details in `~/.cache/line07/<tag>/`). Before it, run only the test files you touch, one process.

Read by section only: `docs/derivations/L07-SPEC1-rulings.md` in `/home/eajfpeters/Code/OpenFlowsheet` (§2.4 G4.1 to G4.4; §3.3 the slot table; §3.4
FR.1, FR.2; O-FR-2), `docs/reviews/F6WO6-review.md` there (S3, and "GAP-3" in its ruling on the gaps), ADR 0065 "## Exit tests" E-F6-1, -5, -6, -10, -19 and
Amendment 10. Commit each part on its own.

**Task.**
(i) **GAP-3.** TH-R1's std leg is refused `initializer:cycle`, because `scripts/f6_equivalence.py` drops the tear hint the v1 document has not got. The
ruling: the map declares a tear on the recycle connection where the legacy route tears, seeded by the legacy route's own tear-start rule **from
document data, never from the legacy run's solution**. No change under `src/`: automatic tear selection stays a user-level gap. Both checks (step 1,
step 2) then run on TH-R1. If the std leg does not converge from that start or is not equivalent, report the numbers: that is a result, not a
reason to tune the start. The sentence ADR 0065 Amendment 10 needs goes in your log (you do not edit the ADR).
(ii) **E-F6-1**: the AST test (`tests/f6/`), with a planted import as its control; imports inside functions and `importlib` calls count.
(iii) **E-F6-19**: a script or test support that logs, over every `VERIFIED` `h_mass` run of E-F6-4 and E-F6-6, min, median and max of
c_p,eff = 1/(dT/dh) at flowing one-phase points, and each run's energy-check margin; the table committed under `benchmarks/f6/`. No verdict attaches.
(iv) **FR.1, FR.2, O-FR-2**: one fixture or test per row of §3.3 with the code and construct named there; reuse what exists (name it), add what is
missing. Rows 2 and 7 are confirmed (F4-WO4d on wp/F4-WO4b, F6-WO8). Row 2's admitted shape lives on wp/F4-WO4b, not here: write "at the merge" for
it. O-FR-2: if a derived-quantity `expression` or `candidates` list is refused nowhere, add the registration refusal the ruling names.

**Not in scope:** the manifest (F6-WO9, after the review), slot shapes, E-F6-15, GP-M2 (GAP-4).

**Acceptance (judged on this alone):**
1. `scripts/f6_equivalence.py` over the 9 frozen ids: each case's status, corpus 87, compared 9, pending 78, skipped 0; TH-R1 with both legs'
   outcomes, the ratios of steps 1 and 2 and the tolerance; the document digests as frozen (corpus sha256 7dd98273). G4.2's mutated-record test.
2. E-F6-10 (a): the split points of TH-R1 route bitwise as legacy, or what differs. S3 of the review (branch order by the map) still holds.
3. E-F6-1's test passes, its control fails.
4. E-F6-19's table: number of runs and points, the three values, the smallest margin and its run.
5. FR.2's table: row, fixture or test, code and construct, new or existing. A fixture that admits a preview slot fails the test.
6. complete `tests/f4`, `tests/f5`, `tests/f6`, `tests/w3`, `tests/x08`, the surface suites (`tests/test_t07_*.py
   tests/test_t08_w2_*.py tests/test_m07a_surface_chain.py`), `tests/test_f2*.py`, `tests/test_f8_*.py`, `tests/test_msg_*.py`,
   `tests/test_package_imports.py`, `tests/test_f1_builtin_identity.py`, `tests/test_perf2_reconstruct.py`, F0;
   `scripts/msg_catalogue.py check`, `scripts/registry_builtin.py --check`, `scripts/doc_pages.py --check`,
   `scripts/coverage_matrix.py --check`; mypy on touched modules; whole-tree `ruff check .` and `ruff format --check .`. **Name
   every failing test id**, also one you believe is inherited, and show that it fails at your base. No case moves outside TH-R1 (a moved case is a STOP); every re-pin with cause and proof.
7. `/home/eajfpeters/Code/OpenFlowsheet/.venv-codehealth/bin/codehealth diff --base 4b87cf7c --head HEAD`: no file rises without a logged reason. Quote the summary line.

**Report (at most 250 words):** head SHA; items 1-7 with numbers; pins; test counts and failing ids; DECISIONs; the ADR sentence owed.
