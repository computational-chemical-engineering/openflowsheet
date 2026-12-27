# LINE07-F6-INTEG2: the undeclared-parameter refusal and the small items

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read first: Pre-1.0
policy, Code health, Before any push, Cores, Host runs). Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f6int`, branch `wp/F6-INT`,
from 1ead665f. No push. **Never use `git stash`.** Commit named paths only, trailers `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`. Log in `docs/F6_DECISIONS.md` (new section "F6-INTEG2" at the end; read the section
"F6-INTEG" first). Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`, `OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
OPENBLAS_NUM_THREADS=1`. Temporary files only in `~/.cache/line07/f6integ2/` (no file there named like a package). Touch no other worktree.

**Hard budget 110k context** (the first F6-INTEG engineer used 270k: read by function with `sed -n`/`grep -n`, never a whole large file or log). Commit per
part. At the budget: commit, write where you stopped, report, end. No job of yours may still run when you report.

Facts: the seven package heads are merged at 1ead665f, judged PASS. 56 of 56 `VERIFIED`, E-F6-5 8 + 1 of 9, E-F6-6 4 of 4, no table moved. Red on purpose
until F6-INTEG3: `COMPILER_SHA256_PIN` (`tests/f6/test_structure_v2.py`) and the certificate digests of `tests/test_perf2_reconstruct.py`. The orchestrator
runs all test files on 1ead665f in another worktree; its result is in the log or comes with the next brief.

## Task

**B. Refuse an undeclared instance parameter** (new). Today an instance of a `std.*` or plugin unit with a parameter its type does not declare is accepted in
silence. `validate` and the compiled route refuse it with the registered refusal form used for unknown names there (`grep` F6-PUB's refusals of `law: p` in
`units_v2`); reuse an existing code if one fits, else add one with its catalogue entry. Negative test per route, and the whole committed `benchmarks/` and
`examples/` sets still validate; a committed document that carries an undeclared parameter is a finding to list, not to edit silently.

**C. Small items.** (1) A public stream-table test of the heat-recovery plant in `tests/test_heat_recovery_example.py`: expected T 330.08 K and 330.00 K, duty
-2258.8 W and +2258.8 W; find the tolerance in the example's own test. (2) `docs/releases` or wherever REL070-NOTES put its text: E-F6-15 is **met** (compile slope
0.564, iteration slope 1.261 against 1.3, N = 100 `VERIFIED` by the second start), no longer a miss; add: a bundle does not say which start was used. (3) `sink_rows_missing`
and `sink_unread` get their section in the refusals page (`tests/test_msg_docs.py`, two tests). (4) SCALE-A raised the code-health debt of `v2_compiled_run.py`
44 -> 45: bring the file to or under its value at 221dc180b by moving code, results bitwise.

(5) A row in `tests/f6/test_preview_slots.py` for FR.1 row 2 (per-instance `overrides`), which is now admitted.
C3's two tests already pass since merge 2: confirm and say so. Do not move a pin.

## Acceptance (judged on this alone)

1. B's negative test on each route (`validate`, compiled), failing without the change; the list of committed `benchmarks/` and `examples/` documents checked, with every finding.
2. C1, C2, C4 (health of `v2_compiled_run.py` against 221dc180b, quoted) and C5; `tests/f6/test_public_constructs.py`, `tests/f6/test_binding.py`, `tests/test_msg_docs.py` and
   every test file you touch pass.
3. `scripts/coverage_matrix.py --check` and `scripts/f6_equivalence.py` as in the facts above; `scripts/msg_catalogue.py check`, `scripts/doc_pages.py --check`.
4. Whole-tree `ruff check .`, `ruff format --check .`, `mypy`; `codehealth diff --base 1ead665f --head HEAD` (path in the rules), quoted.

**Report (at most 250 words):** head SHA; the four items; findings; DECISIONs.
