# LINE07 SM-R1-WO: implement ruling SM-R1 (opus-engineer)

Rules: `docs/LINE07_RULES.md`. Do not spawn sub-agents yourself. Do not push.

## Task

Implement `docs/reviews/SM-R1-v17c3-records-ruling.md` (committed on main at bc79c26e) exactly: §3.1 (the three
policy-literal guards: R-939-style registration of the 30 v17-c3 `store-export.json` records by path and SHA-256,
checked against `runs/v17-c3.SHA256SUMS`, plus the new module `tests/test_sm_r1_archived_records.py`), §3.2
(E-X06-7: golden pinned at aa5822ac's 303 requests; test 5 restated per the ruling), §3.3 (replace f9a5dfff's
assertion by the committed-runs-tree SHA-256 map before/after the dry run, with `_tree_sha256` and its control).
Assertions SM-R1-A1 to A10 in §4 are the specification; §8 is the checklist. Three commits (§3.1, §3.2, §3.3), test
and test-helper files only, each message citing SM-R1; a fourth commit with the register entry (§7.2; next free id
R-1083 in `docs/decision-register.md`).

## Where

Worktree `.claude/worktrees/sm-r1` on branch `wp/SM-R1`, created by the orchestrator from main bc79c26e. Work and
commit only there (named paths, never `git add -A`). Interpreter: `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH
PYTHONPATH=src` (worktrees have no .venv; without PYTHONPATH=src the main checkout's src is imported).

## Facts established

- Full gate at f9a5dfff: 5 failed (the ruling's tests 1-5), 22902 passed; log `~/.cache/line07/sm/gate-f9a5dfff.log`.
- `tests/test_m07a_harvest.py::test_m07a_a50_...` fails locally only on an ignored artifact under
  `evidence/M06/W27/artifacts/` (untracked); not yours, ignore it.
- The ruling's measured counts: 42 + 30 exempt; 33 exports, 30 carrying, 66 entries (58/5/3); golden 303 (78/225),
  sha `6cdd663c…10cc9` (full value in the ruling); 370 current sources, 23 named; 799 files under runs/.

## Stops

A measured count differs from the ruling's table: stop and report, do not fit (ruling §7). Any change that would
move F0, a released number or a record under `benchmarks/t07/v17/runs`: stop.

## Acceptance (report each)

1. Ruling §8 item 2: the named test files pass; the surface suites (`tests/test_t07_*.py`, `tests/test_t08_w2_*.py`,
   `tests/test_m07a_surface_chain.py`) pass; `scripts/corpus_identity.py --check` F0 9/9.
2. §8 item 3: `git diff --quiet f9a5dfff -- benchmarks/f0 benchmarks/t07/v17/runs tests/fixtures/x06` exits 0.
3. Each of A1-A10 met with the ruling's number (state the measured value).
4. Worktree clean; four commits; nothing pushed.

Report: 200 to 300 words, commits with one line each, the acceptance results, any DECISION you took (log it in
`docs/V17C3_DECISIONS.md` in the fourth commit).
