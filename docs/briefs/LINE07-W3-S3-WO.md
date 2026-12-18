# LINE07-W3-S3-WO: the separator's four delegating rows `limitation` on `flash:PBETA` (W3 rulings §21)

Build lane, `sonnet-implementer`. **Do not spawn sub-agents yourself.** Rules:
`/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read it first). Worktree
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3`, branch `wp/W3`, head **1959da81** (or later docs-only).
Commit named paths only (never `git add -A`), trailers `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. No push. **Never use `git stash`.** Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`, `OMP_NUM_THREADS=1
MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`; at most 3 parallel pytest processes; long runs (F0, suites over a few
minutes) through `.claude/skills/line07/run.sh NAME cmd...` (one summary line; log `~/.cache/line07/NAME.log`; read
it only on failure with `grep`/`tail`; stop a withdrawn job with `jobrun --cancel NAME`, not `kill`). Budget about
150k context: commit after each step; at 130k write where you stopped under `## W3-S3-WO` in `docs/W3_DECISIONS.md` and
end.

**The task.** Implement work order W3-S3-WO exactly as specified in `docs/derivations/W3-round1-rulings.md` §21.7
(line ~2143 to ~2180; read §21.2, §21.3 and §21.5 for context, nothing else of the rulings). Step 1 (files and
assertions W3S3.A1 to A8) is one commit; step 2 (W3S3.A9, `docs/derivations/scripts/x10g_reference.py` and its `.json`)
is a second commit; both messages start "W3-S3-WO". Run the four mutations (i) to (iv) of §21.7 once each, uncommitted,
revert each with `git checkout -- <paths>`, and log their failing assertions.

**Facts (measured):** at 2cdd8a8c `coverage_matrix --check` FAILs with 1 problem (the four separator cases), 58
admitted; F0 PASS with M1 50/50, M2 61/61, M3 61/61, M4 61/61, M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42;
`registry_builtin --check` clean, 97 descriptors. The specifier's prototype measured `registry_sha256` eb5b3805 ->
c598e6c5 and `COMPILER_SHA256_PIN` 9facce4f -> dfaf133d, F0 rows unchanged. ADR 0062 D2 already fixes the `flash`
space as `TP, PH, PS, TV, PBETA, TBETA` (no ADR change is yours to write). The next free register id is R-1122 unless
`wp/W3` or `main` already uses it (check both with `git grep`).

**Corrigendum (orchestrator, 12-18 19:50Z, DECISION LINE07-W3-S3-WO-1, after STOP 6ad7c35b).** The prototype's
`registry_sha256` (c598e6c5) and `compiler_sha256` (dfaf133d) are not binding: both hash source bytes (comments and
docstrings included), and §21.5 says the WO re-measures them at its own head. Binding instead: the `methods` and `std`
table digests equal the prototype's (382c4147, 2b645c81: measured equal at the STOP), no other table digest moves,
and F0's rows are unchanged. Re-pin `tests/fixtures/registry/builtin-sha256.txt` and `COMPILER_SHA256_PIN` to the values
measured at your final step-1 tree (old -> new in the commit message); the STOP's 980abd24 / 49205291 are expected if
the source text stays as it is. Continue from the uncommitted tree at 6ad7c35b.

**Rules that bind you.** Every count pin moves only to the value §21.7 A7 derives; any other number, any F0 row change, any
other of the 156 matrix rows changing, or a digest other than the `methods`/`std` tables and `registry_sha256` moving,
is a **STOP**: commit nothing more, log it under `## W3-S3-WO` in `docs/W3_DECISIONS.md` with the measured value, and
end. Do not touch FINDING W3-WO3b-F1 or W3-S3-F1 (`material/model.py`); they are separate items. Code-health rule: no
touched file's `codehealth` debt rises without a logged reason. Before ending: whole-tree `ruff check .` and
`ruff format --check .` clean (DECISION LINE07-PUSH-LINT-1).

**Acceptance (report each):** W3S3.A1 to A9 met with their numbers; the four mutations' failing assertions; the
suites of A8 (pass/skip/xfail/fail counts for tests/f5, tests/f6 + tests/w3 + the f1 identity/legacy tests, tests/x09 +
tests/x08, the surface suites); F0 PASS with the rows above; `registry_builtin --check`, `zero_flow_coverage --check`,
`doc_pages --check`, `coverage_matrix --check`, `x10g_reference.py --check`; codehealth vs 1959da81; both commit SHAs.
Log `DECISION W3-S3-WO-n` for any choice you make under `## W3-S3-WO` in `docs/W3_DECISIONS.md`.

Report in 200-300 words.
