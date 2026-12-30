# LINE08-CH08-B: code health, order B (`verify/tpd_search.py`, `phase/stability.py`, `phase/contract.py`)

Build lane, `opus-engineer`. Read first `docs/briefs/LINE08-CH08-A.md` whole: the plan of CH08 (why these files, why not others), its "Not allowed", "Stop and report" and "Runs" hold here word for word, with `ch08b` for `ch08a` in the log folder.
Rules: `docs/LINE08_RULES.md` and, through it, `docs/LINE07_RULES.md`. Worktree `.claude/worktrees/ch08b`, branch `wp/CH08-B`, base db7d1e626 (the code of order A, whose closing checks still run in worktree `ch08`; do not touch its three files). Do not spawn sub-agents yourself. Do not push.
**Budget.** 150k tokens planned, 300k hard stop: at the stop commit what is complete, write where you stopped, end.

**Task.** Restructure three files so that each function says one thing; structure only, one file per commit. Debt at the base and the worst functions:
- `verify/tpd_search.py` 74.9: `_judge` 22.0 (cognitive and seven parameters over), `_job` 21.9, `scan` 14.0, `_jobs`, `tpd_search` 5.0 each. This is the **independent verifier's** search: it must not come to share code with `phase/`, which it judges.
- `phase/stability.py` 46.3: `tangent_plane` 18.3, `_claim_v2` 15.0, `stability` 11.0.
- `phase/contract.py` 21.1: `_reopen` (cognitive 19, nesting 3), `solve` (18, 81 lines), `_Run.converged` (17), `_Run.attempt_problem` (17). TX changed this file last; what a run in time relies on (what is kept between attempts, the order of the attempt record) stays as it is.

**Facts.** `stability` and `solve` are on the hot path, unlike A's files: an object made per iteration costs. Whether a file feeds `compiler_sha256` or another digest: check, list the red pin tests by name. **Do not make the identity commit:** F7-WO11 and W3-VCKEY come between, and the pins are re-taken once after them.
None of the three is in F0's frozen set (`scripts/codehealth_frozen.py`; check again).

**Acceptance.**
1. **No result moves.** Record at the base, compare at the head, bit for bit, with counts: (a) inputs, outputs and refusals of every call of `tpd_search`, `scan`, `stability`, `tangent_plane`, `solve` during the test files that reach them (`tests/f5`, `tests/f6`, `tests/f7`, `tests/tx` and the `tests/test_*` that import the modules), the whole attempt record of `solve` included, wall-clock members masked by name;
   (b) the run hashes of `tests/tx` and `tests/f7` against `~/.cache/line07/txend/out` (`cmp.py` of `~/.cache/line07/txwo14/`). One planted change per file shows that the comparison sees it.
2. F0 PASS.
3. Every test file that reads one of the three modules, and the surface suites, by exit code; reds only those of the pins.
4. mypy, whole-tree ruff and ruff format.
5. `codehealth diff --base db7d1e626 --head HEAD`: the three files fall from 142.3 to at most 50, no other file rises, the sum of the cognitive numbers does not rise. `codehealth scan`: health before and after; the plan expects about 9.03 after both orders. If it stays at or below 9.0, say what is honestly left; do not hunt for points.
6. Time of one `stability`, one `tpd_search` and one flash `solve`, before and after, best of 10, alternating: ratio at most 1.03.

**Log:** `docs/CH08_DECISIONS.md`, part CH08-B (order A writes its own part of that file on its branch; the orchestrator joins them). Commits prefixed `CH08-B`, by named path. No em dashes.
**Report (at most 250 words):** as order A's.
